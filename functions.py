import streamlit as st
from pymongo import MongoClient
import os
from dotenv import load_dotenv

# MongoDB Connection Configuration
MONGODB_URI = "mongodb+srv://dbAdmin:admin1@cluster0.iwwoeb1.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0"

# Load environment variables
load_dotenv()

def get_database():
    client = MongoClient(MONGODB_URI)
    return client['linux_lab_db']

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
    db = get_database()
    sessions_collection = db['sessions']
    
    # Update if exists, insert if not
    sessions_collection.update_one(
        {"session_name": session_name},
        {"$set": {
            "session_name": session_name,
            "chat_history": chat_history
        }},
        upsert=True
    )

def load_session(session_name, model):
    db = get_database()
    sessions_collection = db['sessions']
    
    session = sessions_collection.find_one({"session_name": session_name})
    history = session['chat_history'] if session else []
    chat = model.start_chat(history=[])
    return chat, history

def get_saved_sessions():
    db = get_database()
    sessions_collection = db['sessions']
    
    sessions = sessions_collection.find({}, {"session_name": 1})
    return [session['session_name'] for session in sessions]

def delete_session(session_name):
    db = get_database()
    sessions_collection = db['sessions']
    
    result = sessions_collection.delete_one({"session_name": session_name})
    return result.deleted_count > 0
