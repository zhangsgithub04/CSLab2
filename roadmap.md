##Base Goal,
-Develop an educational AI platform for Linux and Cybersecurity Learners. The platfrom is a linux lab generator that provides useful lab manuels for the user to practice with.

##Road Map

#Develop Basic ui and Lab generation
-using streamlit and Google Gemini API made a simple UI to interact and display generated labs

#Add chat feature to chat about the generated lab

#Add session history with MongoDB to hold generated lab and chat history, and other important session states for our platform

#Added user authentication and registration to handle mutiple users on the platform
- logged in users can only see thier own labs

#Public labs
-Share button to upload your generated lab to be displayed in the Public labs section
- Added a new MongoDB collection to hold public labs

#Mutimodal Approach 
-Introduced 3 ways to context check the users chat query, prompt engineering, one-shot embedding, vectorized database query


----------

##CURRENT FEATURE(s) BEING WORKED ON

#PDF generation and document upload
-added fucntionality to convert saved lab to a downloadable pdf
-TRIED but failed to implement uploading pdf to be displayed as a lab
-Switching focus to upload the document to give the LLM more information when queried, also known as RAG. No longer focusing on displaying the uploaded document