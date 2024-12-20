import os
import streamlit as st
from dotenv import load_dotenv
import google.generativeai as gpt
from functions import*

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
        st.session_state.chat_session = model.start_chat(history=[])  # Reset chat
        st.session_state.display_history = []  # Clear message history
        st.session_state.current_session = None  # Clear session identifier
        st.session_state.lab_generated = False  # Reset lab generation flag
        if 'lab_query' in st.session_state:
            del st.session_state.lab_query  # Clear previous query
        st.rerun()  # Refresh the page

    # History section - Displays and loads saved sessions
    st.subheader("History")
    saved_sessions = get_saved_sessions()
    
    # Create buttons for each saved session
    for session in saved_sessions:
        if st.sidebar.button(session):
            new_chat, history = load_session(session, model)
            st.session_state.chat_session = new_chat
            st.session_state.display_history = history
            st.session_state.current_session = session
            st.rerun()

# Initialize display history for chat messages if not present
if "display_history" not in st.session_state:
    st.session_state.display_history = []

# Initialize lab generation state
if "lab_generated" not in st.session_state:
    st.session_state.lab_generated = False

# Dropdown for selecting Linux distribution
linux_distros = ["Debian", "Arch", "Kali", "Ubuntu", "Fedora", "CentOS"]
selected_distro = st.selectbox("Select a Linux Distibution", linux_distros)

# Input field for lab generation query
lab_query = st.text_input("Generate Lab Query: ")

# Display chat history using Streamlit's chat message components
for msg in st.session_state.display_history:
    with st.chat_message(map_role(msg["role"])):
        st.markdown(msg["content"])

# Lab generation logic - Only shows if lab hasn't been generated yet
if not st.session_state.lab_generated:
    if st.button("Generate Lab"):
        if lab_query:
            # Create prompt for lab generation
            prompt = f"Please create a linux lab manual for {selected_distro} with respect to {lab_query} using detailed commands, options, and explainations step by step. "

            # Get response from Gemini AI
            lab_response = fetch_gemini_response(prompt)

            # Display generated lab
            st.markdown("### Generated Lab")
            st.markdown(lab_response)

            # Update chat history and save session
            st.session_state.chat_session.history.append({"role": "model", "content": lab_response })
            save_session(lab_query, st.session_state.chat_session.history)
            st.session_state.current_session = lab_query
            st.session_state.lab_generated = True
            st.rerun()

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





