import os
import streamlit as st
from dotenv import load_dotenv
import google.generativeai as gpt
from functions import *
from authenticator import authenticator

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



def main():
    st.markdown(
        """
        <style>
        .header {
            background-color: #CC0025;
            padding: 10px;
            text-align: center;
            color: white;
            font-size: 24px;
            font-weight: bold;
        }
        </style>
        <div class="header">
            SUNY Oneonta Commands Generator
        </div>
        """,
        unsafe_allow_html=True
    )

    authenticator(model)
    
    # Check if the user is logged in
    if 'username' not in st.session_state:
        st.warning("Please log in to access the Linux Lab Generator.")
        return  # Exit the main function if not logged in

    # Initialize or retrieve existing chat session from Streamlit's session state
    initialize_chat_session(model)

    # Create a dropdown menu for chat generation modes
    st.sidebar.subheader("Select Chat Generation Mode")
    chat_mode = st.sidebar.selectbox(
        "Choose a mode:",
        ["Prompt Engineering", "Zero-shot Context Comparison", "Vectorized Database"],
        index=0  # Set default to "Prompt Engineering"
    )

    # Store the selected mode in session state
    st.session_state.chat_mode = chat_mode

    # Display the selected mode for debugging purposes
    st.write("Selected Chat Generation Mode:", st.session_state.chat_mode)

    # Main application title display
    st.title("🤖 Linux Lab Generator")
    with st.sidebar:
        st.title("Lab Sessions")
        manage_sessions(model)
    # Create tabs for different functionalities

    initialize_display_history()
    create_lab_generation_form()
    display_generated_lab_info()
    display_chat_history()
    handle_user_input()
    # if 'generated_lab' in st.session_state and st.session_state['generated_lab']:
    #     st.subheader("Generated Lab11111:")
    #     st.markdown(st.session_state['generated_lab'])

    # st.subheader("Session State Debugging")
    # for key, value in st.session_state.items():
    #     st.write(f"{key}: {value}")

if __name__ == "__main__":
    main()
