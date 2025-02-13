import streamlit as st
from pymongo import MongoClient
import os
from dotenv import load_dotenv
import datetime
import pandas as pd
from topic_classifier import is_on_topic
import pinecone
from sentence_transformers import SentenceTransformer
from pinecone import Pinecone, ServerlessSpec, Index
import markdown
from bs4 import BeautifulSoup
import re
import pdfplumber

#PDF gen
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, ListFlowable, ListItem
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from io import BytesIO


MONGODB_URI = "mongodb+srv://dbAdmin:admin1@cluster0.iwwoeb1.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0"
pinecone_api_key = "pcsk_BUcDV_FAztsxj8Gi37yNZsouvND8Aigh8KDgJjxzHQHrCKsEYbRhi5WVRypR28EJ2Skz9"

load_dotenv()

def get_database():
    client = MongoClient(MONGODB_URI)
    return client['linux_lab_db']

def map_role(role):
    if role == "model":
        return "assistant"
    else:
        return role

def fetch_gemini_response(user_query):
    try:
        response = st.session_state.chat_session.send_message(user_query)
        return response.text
    except Exception as e:
        st.error(f"Error generating response: {e}")
        return "I apologize, but I encountered an error generating a response. Please try again."

def save_session(session_name, chat_history):
    """
    Saves the chat session to MongoDB with proper formatting.
    The chat_history parameter can be either:
    1. A list of Content objects (from Gemini's chat session)
    2. A list of dictionaries (from our display history)
    """
    db = get_database()
    sessions_collection = db['sessions']
    
    # Get the current user's username
    username = st.session_state.get('username', 'guest')  # Default to 'guest' if not logged in
    
    # Format the history based on its type
    formatted_history = []
    
    if chat_history and isinstance(chat_history[0], dict):
        formatted_history = chat_history
    else:
        for message in chat_history:
            role = message.role
            content = message.parts[0].text
            
            formatted_history.append({
                "role": role,
                "content": content
            })
    
    # Include the generated lab in the session data
    generated_lab = st.session_state.get('generated_lab', None)
    
    try:
        sessions_collection.update_one(
            {"session_name": session_name, "username": username},  # Include username in the query
            {
                "$set": {
                    "session_name": session_name,
                    "chat_history": formatted_history,
                    "last_modified": datetime.datetime.utcnow(),
                    "username": username,  # Save the username with the session
                    "generated_lab": generated_lab  # Save the generated lab
                }
            },
            upsert=True
        )
        return True
    except Exception as e:
        st.error(f"An error occurred while saving the session: {e}")
        return False

def load_session(session_name, model):
    db = get_database()
    sessions_collection = db['sessions']
    
    # Get the current user's username
    username = st.session_state.get('username', 'guest')  # Default to 'guest' if not logged in
    
    session = sessions_collection.find_one({"session_name": session_name, "username": username})  # Include username in the query
    
    if not session:
        return model.start_chat(history=[]), [], None  # Return None for generated_lab if session not found
    
    gemini_messages = []
    for message in session['chat_history']:
        if message['role'] == 'user':
            gemini_messages.append({
                'role': 'user',
                'parts': [{'text': message['content']}]
            })
        else:
            gemini_messages.append({
                'role': 'model',
                'parts': [{'text': message['content']}]
            })
    
    chat = model.start_chat(history=gemini_messages)
    generated_lab = session.get('generated_lab', None)  # Load the generated lab from the session
    return chat, session['chat_history'], generated_lab  # Return the generated lab

def get_saved_sessions():
    db = get_database()
    sessions_collection = db['sessions']
    
    # Get the current user's username
    username = st.session_state.get('username', 'guest')  # Default to 'guest' if not logged in
    
    sessions = sessions_collection.find({"username": username}, {"session_name": 1, "last_modified": 1}).sort("last_modified", -1)
    return [session['session_name'] for session in sessions]

def get_public_labs():
    db = get_database()
    public_labs_collection = db['public_labs']
    public_labs = public_labs_collection.find().sort("shared_at", -1)  # Sort by 'shared_at' in descending order
    return [lab['lab_query'] for lab in public_labs]

def delete_session(session_name):
    db = get_database()
    sessions_collection = db['sessions']
    result = sessions_collection.delete_one({"session_name": session_name})
    return result.deleted_count > 0

def initialize_chat_session(model):
    if "chat_session" not in st.session_state:
        st.session_state.chat_session = model.start_chat(history=[])
        st.session_state.is_public_lab = False  # Initialize is_public_lab to False

def reset(model):
    st.session_state.chat_session = model.start_chat(history=[])
    st.session_state.display_history = []
    st.session_state.current_session = None
    st.session_state.lab_generated = False
    st.session_state.generated_lab = None
    st.session_state.is_public = False
    if 'lab_query' in st.session_state:
        del st.session_state.lab_query
    st.rerun()

def manage_sessions(model):
    if st.button("Start New Session"):
        reset(model)

    view_tab, delete_tab, public_tab = st.tabs(["View History", "Delete History", "Public Labs"])
    saved_sessions = get_saved_sessions()
    public_labs = get_public_labs()

    with view_tab:
        st.subheader("History")
        for session in saved_sessions:
            if st.button(session, key=f"view_{session}"):
                new_chat, history, generated_lab = load_session(session, model)
                st.session_state.chat_session = new_chat
                st.session_state.display_history = history
                st.session_state.current_session = session
                st.session_state.lab_generated = True
                st.session_state.is_public_lab = False
                st.session_state.generated_lab = generated_lab
                st.rerun()

    with delete_tab:
        st.subheader("Select Sessions to Delete")
        for session in saved_sessions:
            col1, col2 = st.columns([4, 1])
            with col1:
                st.text(session)
            with col2:
                if st.button("❌", key=f"delete_{session}_{st.session_state['username']}"):
                    delete_session(session)
                    st.rerun()

    with public_tab:
        st.subheader("Public Labs")
        for index, lab_query in enumerate(public_labs):
            if isinstance(lab_query, str) and lab_query:
                if st.button(lab_query, key=f"view_{lab_query}_{index}"):
                    load_public_session(lab_query)  # Load the public lab session
                    st.session_state.lab_generated = True
                    st.session_state.is_public_lab = True
                    st.rerun()
            else:
                st.error("Invalid lab query detected.")
        

def initialize_display_history():
    if "display_history" not in st.session_state:
        st.session_state.display_history = []
    if "selected_distro" not in st.session_state:  # Initialize selected_distro
        st.session_state.selected_distro = None  # or set a default value if needed

def create_lab_generation_form():
    if not st.session_state.get('lab_generated', False):  # Check if lab has not been generated
        with st.form(key='lab_generation_form'):
            st.subheader("Lab Configuration")
            linux_distros = ["Debian", "Arch", "Kali", "Ubuntu", "Fedora", "CentOS"]
            selected_distro = st.selectbox("Select a Linux Distribution", linux_distros)
            lab_query = st.text_input("Generate Lab Query")
            submit_button = st.form_submit_button("Generate Lab")

            if submit_button and lab_query:
                prompt = f"Please create a linux lab manual for {selected_distro} with respect to {lab_query} using detailed commands, options, and explanations step by step."
                lab_response = fetch_gemini_response(prompt)
                
                # Store in display history without including the generated lab
                st.session_state.generated_lab = lab_response
                st.session_state.lab_generated = True
                st.session_state.selected_distro = selected_distro  # Store the selected distro
                st.session_state.display_history = []  # Clear display history or keep it empty
                
                # Save the session using display history
                save_session(lab_query, st.session_state.display_history)
                st.session_state.current_session = lab_query
                username = st.session_state.get('username', 'guest')  # Default to 'guest' if not logged in

                html = markdown.markdown(lab_response)
                soup = BeautifulSoup(html, 'html.parser')
                text = soup.get_text()
                
                text = re.sub(r'\s+', ' ', text)  # Replace multiple spaces with single space
                text = re.sub(r'```.*?```', '', text, flags=re.DOTALL)  # Remove code blocks
                text = re.sub(r'`.*?`', '', text)  # Remove inline code
                text = re.sub(r'\[.*?\]|\(.*?\)', '', text)  # Remove links
                text = re.sub(r'#{1,6}\s.*?\n', '', text)  # Remove headers
                text = text.strip()

                # Upsert embeddings into Pinecone after lab generation
                texts = [text]
                embeddings = model.encode(texts)
                for i, text in enumerate(texts):
                    metadata = {"text": text, "creator": username}
                    print(f"Upserting data: ID: {lab_query}, Vector: {embeddings[i]}, Metadata: {metadata}")
                    index.upsert([(lab_query, embeddings[i], metadata)], namespace=username)  # Use lab_query as the ID
                
                st.rerun()

def display_chat_history():
    for msg in st.session_state.display_history:
        with st.chat_message(map_role(msg["role"])):
            st.markdown(msg["content"])

def handle_user_input():
    # Only show the chat input if not in public lab mode
    if st.session_state.get('lab_generated', False) and not st.session_state.get('is_public_lab', False):
        user_input = st.chat_input("Ask about the lab...")
        if user_input:
            # Check if the message is on topic
            if st.session_state.get('current_session'):
                generated_lab = st.session_state.get('generated_lab', '')
                if not generated_lab:
                    st.error("Generated lab is not available.")
                    return
            
            # Display user message
            st.chat_message("user").markdown(user_input)
            
            try:
                chat_mode = st.session_state.get('chat_mode', 'Prompt Engineering')
                
                # response based on chat_mode 
                if chat_mode == "Prompt Engineering":
                    prompt = (
                        "You are a Linux Lab Generator AI designed to help users learn and troubleshoot with the generated Linux labs. Follow these guidelines:\n\n"
                        "2. **Guide Users:**\n"
                        "   - Assist users with their Linux labs by explaining related concepts or troubleshooting steps.\n"
                        "   - Provide concise, clear instructions or code snippets relevant to their lab or Linux-related questions.\n\n"
                        "3. **Enforce Topic Relevance:**\n"
                        "   - Respond only to questions related to Linux labs, Linux administration, the current lab, the chat history or related concepts.\n"
                        "   - If a question is off-topic, respond with the following error message:\n"
                        "     - \"Error: This tool is specifically designed to assist with Linux labs and related Linux concepts. Please ask a question relevant to these topics.\"\n\n"
                        "4. **Clarify User Requests:**\n"
                        "   - If a user request is unclear or lacks detail, ask for clarification. For example:\n"
                        "     - \"Can you provide more details about the type of Linux lab you'd like to create? For example, networking, scripting, or user management?\"\n\n"
                        "5. **Maintain Professional Tone:**\n"
                        "   - Always use a professional and helpful tone to guide users.\n\n"
                        "Your primary goal is to generate Linux labs and assist with Linux-related topics efficiently while keeping the conversation focused and relevant."
                    )
                    
                    # Include the generated lab and user chat history in the prompt if they exist
                    generated_lab = st.session_state.get('generated_lab', '')
                    chat_history = "\n".join([f"User: {msg['content']}" for msg in st.session_state.display_history if msg['role'] == 'user'])
                    full_prompt = f"{prompt}\n\nUser Input: {user_input}\n\nCurrent Lab: {generated_lab}\n\nChat History:\n{chat_history}"
                    
                    response = st.session_state.chat_session.send_message(full_prompt)

                elif chat_mode == "Zero-shot Context Comparison":
                    # Use is_on_topic to check if the user input is relevant
                    if is_on_topic(user_input, st.session_state.current_session, generated_lab):
                        response = st.session_state.chat_session.send_message(user_input)
                        if response is None:
                            st.error("No response received from the chat session.")
                    else:
                        st.warning("Your message appears to be off-topic for Zero-shot Context Comparison.")
                        return
                elif chat_mode == "Vectorized Database":
                    
                    # Check if the user input is relevant
                    if query_vectorized_db(user_input):
                        response = st.session_state.chat_session.send_message(user_input)
                    else:
                        st.warning("Your message appears to be off-topic for Vectorized Database.")
                        return
                else:
                    response = st.session_state.chat_session.send_message(user_input)  # Fallback
                
                
                
                response_text = response.text
                
                # Display assistant response
                with st.chat_message("assistant"):
                    st.markdown(response_text)
                
                # Update display history without including the generated lab
                st.session_state.display_history.append({"role": "user", "content": user_input})
                st.session_state.display_history.append({"role": "model", "content": response_text})
                
                # Save the updated session
                if hasattr(st.session_state, 'current_session') and st.session_state.current_session:
                    save_session(st.session_state.current_session, st.session_state.display_history)
                    
            except Exception as e:
                st.error(f"Error processing your message: {e}")

def share_lab(lab_query, selected_distro, lab_response):
    db = get_database()
    public_labs_collection = db['public_labs']
    
    # Get the current user's username
    username = st.session_state.get('username', 'guest')  # Default to 'guest' if not logged in
    
    try:
        public_labs_collection.insert_one({
            "lab_query": lab_query,
            "selected_distro": selected_distro,  # Save the selected distribution
            "lab_response": lab_response,
            "shared_at": datetime.datetime.utcnow(),
            "shared_by": username  # Store the username of the sharer
        })
        
        st.success("Lab shared successfully!")
        st.rerun()
    except Exception as e:
        st.error(f"Error sharing the lab: {e}")

def display_generated_lab_info():
    if st.session_state.get('lab_generated', False):
        pdf_buffer = generate_pdf(st.session_state.generated_lab)
        with st.expander("Generated Lab Information", expanded=True):
            st.markdown("**Lab Query:**")
            st.markdown(f"{st.session_state.current_session}")
            st.markdown("**Selected Linux Distribution:**")
            st.markdown(f"{st.session_state.selected_distro}")
            # Display who shared the lab if it's a public lab
            if st.session_state.get('is_public_lab', True):
                st.markdown("**Shared By:**")
                st.markdown(f"{st.session_state.get('shared_by', 'Unknown')}")
            # Check if the current session is a public lab
            if not st.session_state.get('is_public_lab', False):
                if st.button("Share Lab"):
                    share_lab(st.session_state.current_session, st.session_state.selected_distro, st.session_state.generated_lab)
                
                st.download_button(
                    label="Click here to download PDF",
                    data=pdf_buffer,
                    file_name=f"{st.session_state.current_session}.pdf",
                    mime="application/pdf"
                )
                    
        
        st.markdown(f"{st.session_state.generated_lab}")
            
        
                

def load_public_session(session_name):
    db = get_database()
    public_labs_collection = db['public_labs']
    
    # Fetch the public lab session from the database
    public_lab = public_labs_collection.find_one({"lab_query": session_name})
    
    if not public_lab:
        st.error("Public lab session not found.")
        return
    
    # Clear the history session
    st.session_state['display_history'] = []
    st.session_state['current_session'] = public_lab['lab_query']
    st.session_state['selected_distro'] = public_lab.get('selected_distro', 'Unknown')
    st.session_state['generated_lab'] = public_lab['lab_response']
    st.session_state['is_public_lab'] = True
    st.session_state['shared_by'] = public_lab.get('shared_by', 'Unknown')
    
    
    
        


pc = Pinecone(api_key="pcsk_BUcDV_FAztsxj8Gi37yNZsouvND8Aigh8KDgJjxzHQHrCKsEYbRhi5WVRypR28EJ2Skz9")

# index name and embedding dimension
index_name = "cslab"  
dimension = 384  


if index_name not in pc.list_indexes().names():
    pc.create_index(
        name=index_name,
        dimension=dimension,
        metric="cosine",
        spec=ServerlessSpec(cloud="aws", region="us-east-1")
    )

# Get the host of the created index
host = pc.describe_index(index_name).host


index = pc.Index(index_name, host=host)


model = SentenceTransformer('all-MiniLM-L6-v2')

def query_vectorized_db(user_input):
    """
    Query the vectorized database to check if the user input is relevant.
    """
    print("query_vectorized_db called")  # Debugging 
    print(f"Input query: {user_input}")
    username = st.session_state.get('username', 'guest')
    print(f"Username: {username}")
    
    user_embedding = model.encode(user_input)
    print(f"Generated embedding shape: {user_embedding.shape}")

   
    results = index.query(vector=user_embedding.tolist(), top_k=3, include_metadata=True, namespace=username)
   

    matches = results.get("matches", [])
    st.write(f"\nNumber of matches found: {len(matches)}")
    
    for idx, match in enumerate(matches, 1):
        st.write(f"\nMatch #{idx}:")
        st.write(f"- Score: {match.get('score', 0):.4f}")
        st.write(f"- ID: {match.get('id', 'N/A')}")
          

    # Process results to determine relevance
    threshold = 0.5
    relevant_results = [
        res for res in results.get("matches", [])
        if res.get("score", 0) >= threshold
    ]

    if relevant_results:
        return True  # Input is relevant
    else:
        return False  # Input is not relevant

def generate_pdf(markdown_text): #Turn Generated_lab into PDF, with reportlab library

    buffer = BytesIO() #memory buffer to store pdf file
    doc = SimpleDocTemplate(buffer, pagesize=letter) #create the pdf
    styles = getSampleStyleSheet() #load styling for pdf


    #Custom styling
    
    styles.add(ParagraphStyle(name="Header1", fontSize=18, spaceAfter=10, textColor=colors.black, bold=True))
    styles.add(ParagraphStyle(name="Header2", fontSize=16, spaceAfter=8, textColor=colors.darkgray, bold=True))
    styles.add(ParagraphStyle(name="Bold", fontSize=12, spaceAfter=4, textColor=colors.black, bold=True))



    content = []

    for line in markdown_text.split("\n"):  # Process each line
        line = line.strip()
        if not line:
            continue  # Skip empty lines

        # Headers
        if line.startswith("# "):  # Markdown H1
            content.append(Paragraph(line[2:], styles["Header1"]))
        elif line.startswith("## "):  # Markdown H2
            content.append(Paragraph(line[3:], styles["Header2"]))

        # Bold and Italics
        elif "**" in line:  # Markdown bold
            line = re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", line)
            content.append(Paragraph(line, styles["Bold"]))
        elif "_" in line:  # Markdown italics
            line = re.sub(r"_(.*?)_", r"<i>\1</i>", line)
            content.append(Paragraph(line, styles["Normal"]))

        # Inline Code
        elif "`" in line:
            line = re.sub(r"`(.*?)`", r"<font face='Courier'><b>\1</b></font>", line)
            content.append(Paragraph(line, styles["Normal"]))

        # Unordered Lists
        elif line.startswith("- "):
            bullet_list = ListFlowable(
                [ListItem(Paragraph(line[2:], styles["Normal"]))],
                bulletType="bullet",
            )
            content.append(bullet_list)

        # Numbered Lists
        elif re.match(r"\d+\.", line):  # Matches "1. Item"
            numbered_list = ListFlowable(
                [ListItem(Paragraph(line[3:], styles["Normal"]))],
                bulletType="1",
            )
            content.append(numbered_list)

        else:
            content.append(Paragraph(line, styles["Normal"]))

        content.append(Spacer(1, 8))  # Add spacing
        
    doc.build(content)
    buffer.seek(0)
    return buffer

def upload_and_process_file():
    uploaded_file = st.file_uploader("Upload a PDF or text file", type=["pdf", "txt"])
    
    if uploaded_file is not None:
        # Read the content based on file type
        if uploaded_file.type == "application/pdf":
            with pdfplumber.open(uploaded_file) as pdf:
                text = ""
                for page in pdf.pages:
                    text += page.extract_text() + "\n"
        elif uploaded_file.type == "text/plain":
            text = uploaded_file.read().decode("utf-8")
        
        # Clean the text
        cleaned_text = clean_text(text)
        
        # Display cleaned text to the user
        st.write("Cleaned Text:")
        st.write(cleaned_text)
        
        # Upsert embeddings into Pinecone using SentenceTransformer
        embeddings = model.encode([cleaned_text])
        
        # Debugging: Print the generated vector
        print(f"Generated vector for '{uploaded_file.name}': {embeddings[0]}")
        print(cleaned_text)
        
        username = st.session_state.get('username', 'guest')
        # Include cleaned_text in the metadata
        index.upsert([(uploaded_file.name, embeddings[0].tolist(), {"creator": username, "text": cleaned_text})], namespace=username)
        
        # Debugging: Print the uploaded vector
        print(f"Uploaded vector for '{uploaded_file.name}' to Pinecone.")

def clean_text(text):
    # Remove extra spaces and newlines
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

def delete_all_data_from_vector_db():
    """
    Deletes all data from the vector database.
    """
    try:
        index.delete(delete_all=True, namespace=st.session_state.get('username', 'guest'))  # Use the current user's namespace
        st.success("All data in the vector database has been deleted successfully.")
    except Exception as e:
        st.error(f"Error deleting data from the vector database: {e}")
