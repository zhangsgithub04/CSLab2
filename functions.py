import streamlit as st
import json
import os
from datetime import datetime

# Function to translate roles between Gemini and Streamlit terminology
def map_role(role):
    if role == "model":
        return "assistant"
    else:
        return role

def fetch_gemini_response(user_query):
    # Use the session's model to generate a response
    response = st.session_state.chat_session.model.generate_content(user_query)
    print(f"Gemini's Response: {response}")
    return response.parts[0].text

def save_session(session_name, chat_history):
    if not os.path.exists('saved_sessions'):
        os.makedirs('saved_sessions')
    
    filename = f"saved_sessions/{session_name}.json"
    with open(filename, 'w') as f:
        json.dump(chat_history, f)

def load_session(session_name, model):
    filename = f"saved_sessions/{session_name}.json"
    if os.path.exists(filename):
        with open(filename, 'r') as f:
            history = json.load(f)
            # Create a new chat session with the model
            chat = model.start_chat(history=[])
            # Manually set the history for display purposes
            return chat, history
    return model.start_chat(history=[]), []

def get_saved_sessions():
    if not os.path.exists('saved_sessions'):
        return []
    sessions = [f.replace('.json', '') for f in os.listdir('saved_sessions') if f.endswith('.json')]
    return sessions

def delete_session(session_name):
    filename = f"saved_sessions/{session_name}.json"
    if os.path.exists(filename):
        os.remove(filename)
        return True
    return False
