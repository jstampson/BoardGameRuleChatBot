
import json
import os
import time
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import google.generativeai as genai
from dotenv import load_dotenv

# Load Env
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=api_key)

# Files
INPUT_JSON = 'data/test_results_v2.json'
OUTPUT_PLOT = 'data/evaluation_plot.png'
# Use 1.5 Flash for judging to avoid shared rate limit with 2.5 Flash (and it's good enough for judging)
JUDGE_MODEL_NAME = "models/gemini-flash-latest"

def get_judge_score(ground_truth, answer):
    """
    Uses Gemini 2.5 to score the answer against the ground truth.
    Returns: 0, 1, or 2.
    """
    if "Error" in answer and "parsing API" in answer:
        return 0
        
    model = genai.GenerativeModel(JUDGE_MODEL_NAME)
    
    prompt = f"""
    You are an impartial judge evaluating the correctness of an AI bot's answer compared to a Ground Truth answer for a board game rule question.
    
    Ground Truth: "{ground_truth}"
    Bot Answer: "{answer}"
    
    Your task:
    Assign a score based on the following scale:
    0 = Wrong (The answer contradicts the ground truth or provides incorrect information).
    1 = Partly Right (The answer is somewhat correct but misses key details or includes irrelevant/confusing info that dilutes the correctness).
    2 = Exactly Right (The answer is accurate, complete, and aligns perfectly with the ground truth).
    
    Output ONLY the distinct integer score (0, 1, or 2). Do not output any other text.
    """
    
    try:
        # Simple retry loop for 429s
        for _ in range(3):
            try:
                response = model.generate_content(prompt)
                score_text = response.text.strip()
                # Clean up if model was chatty (e.g. "Score: 2")
                if "Score:" in score_text:
                    score_text = score_text.replace("Score:", "").strip()
                return int(score_text)
            except Exception as e:
                if "429" in str(e):
                    print("    [429] Rate limit hit during judging. Sleeping 20s...")
                    time.sleep(20)
                    continue
                else:
                    print(f"Error judging: {e}")
                    return 0 # Default to 0 on error
        return 0
    except:
        return 0

def main():
    print(f"Loading results from {INPUT_JSON}...")
    with open(INPUT_JSON, 'r', encoding='utf-8') as f:
        results = json.load(f)
        
    evaluation_data = []
    
    print("Starting evaluation...")
    for item in results:
        qid = item['id']
        question = item['question']
        gt = item['ground_truth']
        ans_no_search = item['response_no_search']
        ans_with_search = item['response_with_search']
        
        print(f"Judging Q{qid}...")
        
        # Judge No Search
        score_no = get_judge_score(gt, ans_no_search)
        print(f"  - No Search Score: {score_no}")
        time.sleep(15) # Wait 15s (4 requests/min max)
        
        # Judge With Search
        score_search = get_judge_score(gt, ans_with_search)
        print(f"  - With Search Score: {score_search}")
        time.sleep(15)
        
        evaluation_data.append({
            "Question ID": f"Q{qid}",
            "Model": "No Search",
            "Score": score_no
        })
        evaluation_data.append({
            "Question ID": f"Q{qid}",
            "Model": "With Search",
            "Score": score_search
        })

    # Prepare DataFrame
    df = pd.DataFrame(evaluation_data)
    
    # Pivot for Heatmap: Index=Question, Columns=Model, Values=Score
    heatmap_data = df.pivot(index="Question ID", columns="Model", values="Score")
    
    # Plotting
    print(f"Generating plot to {OUTPUT_PLOT}...")
    plt.figure(figsize=(8, 6))
    
    # Custom color map: Red (0), Yellow (1), Green (2)
    # But seaborn heatmap uses a gradient. We can define a simplified one or just use a standard standard suitable cmap (e.g. 'RdYlGn')
    sns.set_context("notebook")
    ax = sns.heatmap(heatmap_data, annot=True, cmap="RdYlGn", vmin=0, vmax=2, square=True,
                     linewidths=.5, cbar_kws={"ticks": [0, 1, 2], "label": "Score (0-2)"})
    
    plt.title("LLM Judge Evaluation: Gemini 2.5 Flash\n(0=Wrong, 1=Partly, 2=Exact)")
    plt.tight_layout()
    plt.savefig(OUTPUT_PLOT, dpi=300)
    print("Done!")

if __name__ == "__main__":
    main()
