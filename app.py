import google.generativeai as genai

GOOGLE_API_KEY=('AIzaSyAU4m_mFXNiG4ZZJWUMKGy9Q-KkPMbLMw4')
genai.configure(api_key=GOOGLE_API_KEY)

model = genai.GenerativeModel('gemini-1.5-flash')
response = model.generate_content("The opposite of hot is")
print(response.text)
