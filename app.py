import os
import streamlit as st
from dotenv import load_dotenv
import google.generativeai as gpt
from functions import*

# Load environment variables
load_dotenv()

# Configure Streamlit page settings
st.set_page_config(
    page_title="Linux Lab Generator",
    page_icon=":robot_face:",  # Favicon emoji
    layout="wide",  # Page layout option
)

API_KEY = os.getenv("GOOGLE_API_KEY")

# Set up Google Gemini-Pro AI model
gpt.configure(api_key=API_KEY)
model = gpt.GenerativeModel('gemini-pro')

# Initialize chat session in Streamlit if not already present
if "chat_session" not in st.session_state:
    st.session_state.chat_session = model.start_chat(history=[])

# Display the chatbot's title on the page
st.title("🤖 Linux Lab Generator")


linux_distros = ["Debian", "Arch", "Kali", "Ubuntu", "Fedora", "CentOS"]
selected_distro = st.selectbox("Select a Linux Distibution", linux_distros)

lab_query = st.text_input("Generate Lab Query: ")

# Display the chat history
for msg in st.session_state.chat_session.history:
    with st.chat_message(map_role(msg["role"])):
        st.markdown(msg["content"])


if st.button("Generate Lab"):
    if lab_query:
        prompt = f"Please create a linux lab manual for {selected_distro} with respect to {lab_query} using detailed commands, options, and explainations step by step. "

        lab_response = fetch_gemini_response(prompt)


        st.markdown("### Generated Lab")
        st.markdown(lab_response)

        st.session_state.chat_session.history.append({"role": "model", "content": lab_response })


for msg in st.session_state.chat_session.history:
    with st.chat_message(map_role(msg["role"])):
        st.markdown(msg["content"])

user_input = st.chat_input("Ask about the lab...")

if user_input:
    st.chat_message("user").markdown(user_input)

    gemini_response = fetch_gemini_response(user_input)


    # Display Gemini's response
    with st.chat_message("assistant"):
        st.markdown(gemini_response)

    # Add user and assistant messages to the chat history
    st.session_state.chat_session.history.append({"role": "user", "content": user_input})
    st.session_state.chat_session.history.append({"role": "model", "content": gemini_response})





