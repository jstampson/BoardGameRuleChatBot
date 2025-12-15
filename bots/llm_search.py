import os
import google.generativeai as genai
from google.generativeai import protos
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    # Try to calculate path if running from subdir
    if os.path.exists("../.env"):
        load_dotenv("../.env")
        api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    print("Error: GEMINI_API_KEY not found.")
    exit(1)

genai.configure(api_key=api_key)

# Configure the tool using the protobuf directly
# Passing an empty dict often works for empty message fields in proto-plus
tool = protos.Tool(google_search={})
tools = [tool]

import time

# Using gemini-2.0-flash-exp
model = genai.GenerativeModel('gemini-2.0-flash-exp', tools=tools)

def ask_with_search(prompt):
    print(f"Asking: {prompt}")
    max_retries = 3
    for attempt in range(max_retries):
        try:
            response = model.generate_content(prompt)
            print("\nResponse:")
            print(response.text)
            
            # Check for any grounding metadata
            if response.candidates and response.candidates[0].grounding_metadata:
                 print("\n[Grounding Metadata Found]")
                 # Only print relevant parts to avoid clutter, or check simply if search_entry_point exists
                 gm = response.candidates[0].grounding_metadata
                 if gm.search_entry_point:
                     print(f"Search Entry Point: {gm.search_entry_point.rendered_content}")
                 if gm.grounding_chunks:
                     print(f"Number of grounding chunks: {len(gm.grounding_chunks)}")
            else:
                 print("\n[No Grounding Metadata Found]")
            return # Success
                 
        except Exception as e:
            if "429" in str(e):
                print(f"Quota exceeded (429). Waiting 20 seconds before retry {attempt + 1}/{max_retries}...")
                time.sleep(20)
            else:
                print(f"Error: {e}")
                break

if __name__ == "__main__":
    ask_with_search("What is the current price of Bitcoin in USD? Please provide the timestamp of your source.")
