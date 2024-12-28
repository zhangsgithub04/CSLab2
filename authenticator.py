import streamlit as st
from pymongo import MongoClient
from dotenv import load_dotenv
import os

load_dotenv()

MONGODB_URI = "mongodb+srv://dbAdmin:admin1@cluster0.iwwoeb1.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0"


def get_database():
    client = MongoClient(MONGODB_URI)
    return client['linux_lab_db']

def register_user(username, password):
    db = get_database()
    users_collection = db['users']
    if users_collection.find_one({"username": username}):
        st.error("Username already exists. Please choose a different one.")
        return False
    users_collection.insert_one({"username": username, "password": password})
    st.success("User registered successfully!")
    return True

def login_user(username, password):
    db = get_database()
    users_collection = db['users']
    user = users_collection.find_one({"username": username, "password": password})
    if user:
        st.session_state['username'] = username
        st.success("Logged in successfully!")
        return True
    else:
        st.error("Invalid username or password.")
        return False

def logout_user():
    if 'username' in st.session_state:
        del st.session_state['username']
        st.success("Logged out successfully!")

def authenticator():
    if 'username' in st.session_state:
        st.sidebar.subheader(f"Welcome, {st.session_state['username']}")
        if st.sidebar.button("Logout"):
            logout_user()
    else:
        st.sidebar.subheader("Login / Register")
        tab1, tab2 = st.tabs(["Login", "Register"])

        with tab1:
            username = st.text_input("Username")
            password = st.text_input("Password", type='password')
            if st.button("Login"):
                login_user(username, password)

        with tab2:
            new_username = st.text_input("New Username")
            new_password = st.text_input("New Password", type='password')
            if st.button("Register"):
                register_user(new_username, new_password)