import os
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    print("Error: GEMINI_API_KEY not found in environment variables. Please create a .env file with your API key.")
else:
    try:
        genai.configure(api_key=api_key)
        
        print("Listing available models...")
        for m in genai.list_models():
            if 'generateContent' in m.supported_generation_methods:
                print(m.name)
        
        print("\nAttempting to generate content with 'gemini-flash-latest'...")
        model = genai.GenerativeModel('gemini-flash-latest')
        response = model.generate_content("Hello, can you verify that you are working?")
        print("Success! Gemini API responded:")
        print(response.text)
    except Exception as e:
        print(f"An error occurred: {e}")
