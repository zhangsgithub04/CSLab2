import streamlit as st
from transformers import pipeline

# Initialize the zero-shot classification pipeline
def initialize_classifier():
    if 'topic_classifier' not in st.session_state:
        st.session_state.topic_classifier = pipeline("zero-shot-classification", model="facebook/bart-large-mnli")



def is_on_topic(text, context, lab_response):
   
    initialize_classifier()
    
    # Debugging
    st.write("Analyzing text:", text)
    st.write("Context:", context)
    
    # Define candidate labels
    candidate_labels = [
        f"related to {context}",
        f"about {context}",
        "off topic",
        "unrelated conversation",
        #f"is a questiion refering to {lab_response}"  #  generated lab content as a candidate label
    ]
    
    # Debugging
    st.write("Candidate labels:", candidate_labels)
    
    # Classify the text
    result = st.session_state.topic_classifier(text, candidate_labels)
    
    # Debugging: Output the classification result
    st.write("Classification result:", result)
    
    # Get the highest scoring label
    top_label = result['labels'][0]
    top_score = result['scores'][0]
    
    # Debugging: Output the top label and score
    st.write("Top score:", top_score)
    

    return ("related" in top_label or "about" in top_label or "is a questiion refering to" in top_label) and top_score > 0.5