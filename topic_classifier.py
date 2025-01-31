import streamlit as st
from transformers import pipeline

# Initialize the zero-shot classification pipeline
def initialize_classifier():
    if 'topic_classifier' not in st.session_state:
        st.session_state.topic_classifier = pipeline("zero-shot-classification", model="facebook/bart-large-mnli")


#ZERO SHOT IMPLEMENTATION
def is_on_topic(text, context, lab_response):
   
    initialize_classifier()
    
    # Debugging
    st.write("Analyzing text:", text)
    st.write("Context:", context)
    
    # Define candidate labels
    candidate_labels = [
        f"related to {context}",
        f"about {context}",
        f"discussing {context}",
        f"asking questions about {context}",
        f"requesting help with {context}",
        f"seeking clarification about {context}",
        f"troubleshooting {context}",
        "linux related question",
        "linux command question",
        "linux system administration",
        "off topic",
        "unrelated conversation",
        "non-technical discussion",
        f"referencing the lab content about {context}",
        f"referencing content: {lab_response[:50]}..."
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
    

    is_related = ("related" in top_label.lower() or 
                     "discussing" in top_label.lower() or 
                     "about" in top_label.lower() or
                     "related to" in top_label.lower() or
                     "asking questions about" in top_label.lower() or
                     "requesting help with" in top_label.lower() or
                     "seeking clarification about}" in top_label.lower() or
                     "troubleshooting" in top_label.lower() or
                     "linux related question" in top_label.lower() or
                     "linux command question" in top_label.lower() or
                     "linux system administration" in top_label.lower() or
                     "referencing the lab content about" in top_label.lower() or
                     "referencing content:" in top_label.lower() )
        
    return is_related and top_score > 0.65 