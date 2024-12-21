import os
import streamlit as st
from dotenv import load_dotenv
import google.generativeai as gpt
from functions import *

# Load environment variables from .env file for secure API key storage
load_dotenv()

# Configure Streamlit page settings for better user interface
st.set_page_config(
    page_title="Linux Lab Generator",
    page_icon=":robot_face:",  # Favicon emoji for browser tab
    layout="wide",  # Uses full screen width for better content display
)

# Retrieve API key from environment variables for security
API_KEY = os.getenv("GOOGLE_API_KEY")

# Initialize Google's Gemini-Pro AI model with API key
gpt.configure(api_key=API_KEY)
model = gpt.GenerativeModel('gemini-pro')

# Initialize or retrieve existing chat session from Streamlit's session state
# This maintains conversation context between interactions
if "chat_session" not in st.session_state:
    st.session_state.chat_session = model.start_chat(history=[])


# Main application title display
st.title("🤖 Linux Lab Generator")

# Sidebar implementation for session management
with st.sidebar:
    st.title("Lab Sessions")
    
    # New Session button - Resets all session-related states
    if st.button("Start New Session"):
        st.session_state.chat_session = model.start_chat(history=[])
        st.session_state.display_history = []
        st.session_state.current_session = None
        st.session_state.lab_generated = False
        st.session_state.generated_lab = None
        if 'lab_query' in st.session_state:
            del st.session_state.lab_query
        st.rerun()

    # Create tabs for View and Delete modes
    view_tab, delete_tab = st.tabs(["View History", "Delete History"])
    
    saved_sessions = get_saved_sessions()

    # View History Tab
    with view_tab:
        st.subheader("History")
        for session in saved_sessions:
            if st.button(session, key=f"view_{session}"):
                new_chat, history = load_session(session, model)
                st.session_state.chat_session = new_chat
                st.session_state.display_history = history
                st.session_state.current_session = session
                st.rerun()

    # Delete History Tab
    with delete_tab:
        st.subheader("Select Sessions to Delete")
        for session in saved_sessions:
            col1, col2 = st.columns([4, 1])
            with col1:
                st.text(session)
            with col2:
                if st.button("❌", key=f"delete_{session}"):
                    delete_session(session)
                    st.rerun()

# Initialize display history for chat messages if not present
if "display_history" not in st.session_state:
    st.session_state.display_history = []

# Initialize lab generation state
if "lab_generated" not in st.session_state:
    st.session_state.lab_generated = False

# Add this with the other session state initializations (around line 64)
if "generated_lab" not in st.session_state:
    st.session_state.generated_lab = None

# Create form for lab generation
with st.form(key='lab_generation_form'):
    st.subheader("Lab Configuration")
    
    # Linux distribution selection
    linux_distros = ["Debian", "Arch", "Kali", "Ubuntu", "Fedora", "CentOS"]
    selected_distro = st.selectbox("Select a Linux Distribution", linux_distros)
    
    # Lab query input
    lab_query = st.text_input("Generate Lab Query")
    
    # Submit button
    submit_button = st.form_submit_button("Generate Lab")

# Handle form submission
if submit_button and lab_query:
    # Create prompt for lab generation
    prompt = f"Please create a linux lab manual for {selected_distro} with respect to {lab_query} using detailed commands, options, and explanations step by step."
    
    # Get response from Gemini AI
    lab_response = fetch_gemini_response(prompt)
    
    # Store the generated lab in session state
    st.session_state.generated_lab = lab_response
    
    # Update chat history and save session
    st.session_state.chat_session.history.append({"role": "model", "content": lab_response})
    save_session(lab_query, st.session_state.chat_session.history)
    st.session_state.current_session = lab_query
    st.session_state.lab_generated = True
    st.session_state.display_history = [{"role": "model", "content": lab_response}]
    
    # Force a rerun to update the sidebar with new session
    st.rerun()

# # Display generated lab if it exists
# if st.session_state.generated_lab:
#     st.markdown("### Generated Lab")
#     st.markdown(st.session_state.generated_lab)

# Display chat history
for msg in st.session_state.display_history:
    with st.chat_message(map_role(msg["role"])):
        st.markdown(msg["content"])

# Chat interface for follow-up questions
user_input = st.chat_input("Ask about the lab...")

# Handle user input and generate responses
if user_input:
    # Display user message
    st.chat_message("user").markdown(user_input)

    # Get and display AI response
    gemini_response = fetch_gemini_response(user_input)
    with st.chat_message("assistant"):
        st.markdown(gemini_response)

    # Update chat history with new messages
    st.session_state.display_history.append({"role": "user", "content": user_input})
    st.session_state.display_history.append({"role": "model", "content": gemini_response})
    
    # Save session if active
    if hasattr(st.session_state, 'current_session') and st.session_state.current_session:
        save_session(st.session_state.current_session, st.session_state.display_history)





