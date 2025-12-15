
from flask import Flask, render_template, request, jsonify
from bots.gemini_bot import GeminiBot

app = Flask(__name__)

# Model Configuration
MODEL_NAME = "models/gemini-2.5-flash-preview-09-2025"

# Initialize Bots
# 1. Bot with Web Search (using REST workaround)
bot_with_search = GeminiBot(model_name=MODEL_NAME, use_search=True)

# 2. Bot WITHOUT Web Search (using SDK)
bot_no_search = GeminiBot(model_name=MODEL_NAME, use_search=False)

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/chat', methods=['POST'])
def chat():
    """Default chat endpoint (uses search if available/requested, or default bot)"""
    # For now, let's default to the SEARCH bot as per "versuche... anfrage... mit web search"
    # But maybe we want the user to choose?
    # Let's check a flag in the request
    user_input = request.json.get('message')
    use_search_flag = request.json.get('use_search', False) # Default to false unless UI sends it

    if not user_input:
        return jsonify({'error': 'No message provided'}), 400

    if use_search_flag:
        response_text = bot_with_search.generate_response(user_input)
    else:
        response_text = bot_no_search.generate_response(user_input)
    
    return jsonify({
        'response': response_text
    })

if __name__ == '__main__':
    app.run(debug=True)
