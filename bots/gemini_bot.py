
import os
import requests
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

class GeminiBot:
    def __init__(self, model_name, use_search=False):
        self.model_name = model_name
        self.use_search = use_search
        self.api_key = os.getenv("GEMINI_API_KEY")
        
        # Configure SDK for non-search (standard) usage
        if not self.use_search:
            genai.configure(api_key=self.api_key)
            self.model = genai.GenerativeModel(self.model_name)

    def generate_response(self, prompt):
        """Generates a response, using search if configured."""
        try:
            if self.use_search:
                return self._generate_with_search_rest(prompt)
            else:
                return self._generate_standard_sdk(prompt)
        except Exception as e:
            return f"Error generation response: {str(e)}"

    def _generate_standard_sdk(self, prompt):
        response = self.model.generate_content(prompt)
        return response.text

    def _generate_with_search_rest(self, prompt):
        """
        Uses raw REST API to bypass SDK version limitations for Google Search tool.
        """
        url = f"https://generativelanguage.googleapis.com/v1beta/{self.model_name}:generateContent?key={self.api_key}"
        headers = {'Content-Type': 'application/json'}
        
        # Construct payload with google_search tool
        data = {
            "contents": [{
                "parts": [{"text": prompt}]
            }],
            "tools": [{
                "google_search": {}
            }]
        }
        
        response = requests.post(url, headers=headers, json=data)
        
        if response.status_code == 200:
            res_json = response.json()
            # Extract text from the candidate
            try:
                # Typically response structure: candidates[0].content.parts[0].text
                # If search was used, groundingMetadata is in candidates[0]
                text = res_json['candidates'][0]['content']['parts'][0]['text']
                
                # We could append a note if search was used, but for now just return text
                # metadata = res_json['candidates'][0].get('groundingMetadata')
                return text
            except (KeyError, IndexError):
                return "Error parsing API response."
        else:
            return f"API Error: {response.status_code} - {response.text}"
