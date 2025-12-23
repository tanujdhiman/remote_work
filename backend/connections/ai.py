#type: ignore
import os
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '.env'))

API_KEY = os.getenv("GEMINI_API_KEY")
AI_MODEL = os.getenv("AI_MODEL")
if not API_KEY:
    raise ValueError("GEMINI_API_KEY not found in .env file")

genai.configure(api_key=API_KEY)
model = genai.GenerativeModel(AI_MODEL)

try:
    response = model.generate_content("Hello Gemini! Reply with 'Connection successful'.")
    print("Connection successful!")
    print("Response:", response.text)
except Exception as e:
    print("Gemini connection failed:", e)