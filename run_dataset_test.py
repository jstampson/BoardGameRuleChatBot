import json
import os
import time
import re
from bots.gemini_bot import GeminiBot

# Configuration
DATASET_PATH = 'data/dataset.json'
OUTPUT_JSON_PATH = 'data/test_results_v2.json'
OUTPUT_MD_PATH = 'data/test_results_v2.md'
MODEL_NAME = "models/gemini-2.5-flash-preview-09-2025"

# Rate Limiting Settings
# Adjust this based on your tier (Free vs Paid)
# For Free tier, 2-15 RPM is common. 
# 20s delay ensures we stay under 3 RPM per bot instance safely.
REQUEST_DELAY_SECONDS = 20 

def safe_generate(bot_func, prompt, max_retries=5):
    """Executes a bot generation with retry logic for 429 Rate Limits."""
    for attempt in range(max_retries):
        response = bot_func(prompt)
        
        # Check for 429 or ResourceExhausted in string response
        resp_str = str(response)
        
        # Pattern match for rate limit indicators
        # "429" is the HTTP status code
        # "ResourceExhausted" is the gRPC error code
        # "quota" is often in the message
        is_rate_limit = (
            "429" in resp_str or 
            "ResourceExhausted" in resp_str or 
            "quota" in resp_str.lower() or
            "too many requests" in resp_str.lower()
        )

        if is_rate_limit:
            # Try to parse "Please retry in X s"
            match = re.search(r"retry in (\d+(\.\d+)?)s", resp_str)
            if match:
                delay = float(match.group(1)) + 5 # Add larger buffer
                print(f"    [Rate Limit Hit] API requested wait of {delay:.2f}s...")
            else:
                delay = 60 # Default to 60s (full minute reset) if we can't parse
                print(f"    [Rate Limit Hit] Waiting {delay}s (default) before retry ({attempt+1}/{max_retries})...")
            
            time.sleep(delay)
            continue
            
        return response
    return "Error: Failed after max retries due to rate limiting."

def run_tests():
    # 1. Load Dataset
    if not os.path.exists(DATASET_PATH):
        print(f"Error: Dataset file not found at {DATASET_PATH}")
        return

    print(f"Loading dataset from {DATASET_PATH}...")
    with open(DATASET_PATH, 'r', encoding='utf-8') as f:
        dataset = json.load(f)

    # 2. Initialize Bots
    print("Initializing Bots...")
    print(f"Model: {MODEL_NAME}")
    try:
        bot_with_search = GeminiBot(model_name=MODEL_NAME, use_search=True)
        bot_no_search = GeminiBot(model_name=MODEL_NAME, use_search=False)
    except Exception as e:
        print(f"Failed to initialize bots: {e}")
        return

    results = []

    print(f"Starting test run on {len(dataset)} items...")
    print(f"Delay between requests set to: {REQUEST_DELAY_SECONDS}s")
    
    # 3. Iterate and Query
    for i, item in enumerate(dataset):
        print(f"\n[{i+1}/{len(dataset)}] Processing QID {item['id']}: {item['question']}")
        
        # Get Ground Truth
        ground_truth = item.get('answer', 'N/A')
        
        # --- Query Bot NO Search ---
        print("  - Querying Bot WITHOUT Search...")
        # Pre-request delay
        time.sleep(REQUEST_DELAY_SECONDS) 
        
        start_time = time.time()
        resp_no_search = safe_generate(bot_no_search.generate_response, item['question'])
        time_no_search = time.time() - start_time
        
        # --- Query Bot WITH Search ---
        print("  - Querying Bot WITH Search...")
        # Pre-request delay
        time.sleep(REQUEST_DELAY_SECONDS)
        
        start_time = time.time()
        resp_with_search = safe_generate(bot_with_search.generate_response, item['question'])
        time_with_search = time.time() - start_time

        result_entry = {
            "id": item['id'],
            "game": item['game'],
            "question": item['question'],
            "ground_truth": ground_truth,
            "response_no_search": resp_no_search,
            "time_no_search": round(time_no_search, 2),
            "response_with_search": resp_with_search,
            "time_with_search": round(time_with_search, 2)
        }
        results.append(result_entry)
        
        # Save validation checkpoint (optional, but good practice for long runs)
        if (i + 1) % 5 == 0:
            print(f"    ...Checkpoint saving ({i+1} done)...")
            with open(OUTPUT_JSON_PATH, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=4, ensure_ascii=False)

    # 4. Save Final Results to JSON
    print(f"\nSaving final detailed JSON results to {OUTPUT_JSON_PATH}...")
    with open(OUTPUT_JSON_PATH, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=4, ensure_ascii=False)

    # 5. Save Results to Markdown (Readable Report)
    print(f"Saving readable report to {OUTPUT_MD_PATH}...")
    with open(OUTPUT_MD_PATH, 'w', encoding='utf-8') as f:
        f.write(f"# Dataset Test Results\n")
        f.write(f"**Model:** {MODEL_NAME}\n")
        f.write(f"**Date:** {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"**Delay Setting:** {REQUEST_DELAY_SECONDS}s\n\n")
        
        for res in results:
            f.write(f"## Q{res['id']} ({res['game']}): {res['question']}\n\n")
            
            f.write(f"**Ground Truth:**\n> {res['ground_truth']}\n\n")
            
            f.write(f"### 🤖 Without Search ({res['time_no_search']}s)\n")
            f.write(f"{res['response_no_search']}\n\n")
            
            f.write(f"### 🌍 With Search ({res['time_with_search']}s)\n")
            f.write(f"{res['response_with_search']}\n\n")
            
            f.write(f"---\n\n")

    print("\nDone!")

if __name__ == "__main__":
    run_tests()
