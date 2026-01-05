from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import google.generativeai as genai
import os
from dotenv import load_dotenv
from PIL import Image # Naya Import: Photo process karne ke liye
import io
import base64

# 1. API Key load karna
load_dotenv()
KEY = os.getenv("GEMINI_API_KEY")

print("--------------------------------------------------")
print(f"Meri API Key Check: {KEY[:5]}... (Last ke words chupa diye)")
print("--------------------------------------------------")

# 2. Gemini Setup
genai.configure(api_key=KEY)

# CHANGE: '1.5-flash' use kar rahe hain jo Images bhi dekhta hai aur Quota bhi zyada deta hai
model = genai.GenerativeModel('gemini-flash-latest')

# Multi-Chat Memory
chat_sessions = {} 

# 3. Server Start
app = FastAPI()

# Naya Model: Text + Chat ID + Optional Image
class Question(BaseModel):
    text: str
    chat_id: str
    image_base64: str = None # Ye naya hai: Photo ho bhi sakti hai, nahi bhi

@app.get("/")
def home():
    return {"message": "Server Vision Mode On! 👁️ Ready to see."}

@app.post("/chat")
def chat_with_ai(question: Question):
    global chat_sessions
    try:
        current_id = question.chat_id
        
        # Session check karo
        if current_id not in chat_sessions:
            chat_sessions[current_id] = model.start_chat(history=[])
            print(f"New Session Created for ID: {current_id}")

        # LOGIC: Photo hai ya nahi?
        if question.image_base64:
            print(f">>> Photo Received for ID {current_id}! Processing... 📸")
            try:
                # 1. Base64 text ko wapis Image mein convert karo
                image_data = base64.b64decode(question.image_base64)
                image = Image.open(io.BytesIO(image_data))
                
                # 2. Gemini ko Photo + Text dono bhejo
                response = chat_sessions[current_id].send_message([question.text, image])
            except Exception as img_error:
                return {"reply": f"Image Error: {str(img_error)}"}
        else:
            # Sirf Text bhejo (Normal Chat)
            response = chat_sessions[current_id].send_message(question.text)

        return {"reply": response.text}

    except Exception as e:
        return {"reply": f"Error: {str(e)}"}

@app.post("/reset_chat")
def reset_chat_history(question: Question):
    global chat_sessions
    try:
        current_id = question.chat_id
        
        # Sirf us specific ID ki history delete/renew karo
        chat_sessions[current_id] = model.start_chat(history=[])
        
        print(f">>> Chat ID {current_id} ki history delete kar di gayi. <<<")
        return {"message": "Specific chat memory cleared!"}
    
    except Exception as e:
        return {"error": str(e)}