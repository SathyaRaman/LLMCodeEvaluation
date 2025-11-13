import os, json
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score
import google.generativeai as genai

# CONFIG

MODEL_NAME = "gemini-2.5-flash-preview-05-20"  

genai.configure(api_key="")
model = genai.GenerativeModel(MODEL_NAME)

# RUBRIC TEXT

RUBRICS = ["correctness", "robustness", "readability", "efficiency", "code_quality"]

def rubric_text():
    
    rubrics = {
        "correctness": """
    Rubric: FUNCTIONAL CORRECTNESS (Score 1–3)
    1 = The solution is largely incorrect or fails fundamental parts of the required functionality.
    2 = The solution is partially correct; it handles some normal cases but contains logical flaws or incomplete behavior.
    3 = The solution is fully correct for normal inputs and clearly achieves the task as described in the prompt.
    """,

        "robustness": """
    Rubric: ROBUSTNESS & EDGE-CASE HANDLING (Score 1–3)
    1 = Would fail on common edge cases (empty input, invalid types, boundary conditions).
    2 = Moderately robust; handles some edge cases but misses important ones or lacks safe fallback behaviors.
    3 = Solid robustness; handles typical edge cases and avoids unsafe or failure-prone patterns.
    """,

        "readability": """
    Rubric: READABILITY & MAINTAINABILITY (Score 1–3)
    1 = Poor readability: unclear names, inconsistent formatting, deeply nested or hard-to-follow code.
    2 = Mixed readability: understandable but needs refactoring, inconsistent style, or minor clarity issues.
    3 = Clear and maintainable: good names, simple structure, consistent formatting, and easy-to-understand logic.
    """,

        "efficiency": """
    Rubric: EFFICIENCY & ALGORITHMIC QUALITY (Score 1–3)
    1 = Inefficient or unscalable solution; uses obviously suboptimal algorithms or unnecessary repeated work.
    2 = Acceptable efficiency for typical input sizes, though with room for optimization.
    3 = Efficient and scalable solution; uses appropriate data structures, avoids redundant computation, and follows good algorithmic choices.
    """,

        "code_quality": """
    Rubric: CODE QUALITY & BEST PRACTICES (Score 1–3)
    1 = Violates common best practices: uses duplicated code, unclear control flow, or hard-to-follow design choices.
    2 = Mixed quality: mostly acceptable code but includes minor issues (style inconsistencies).
    3 = Code is modular, efficient, and clear. It exhibits a clean control flow and is easy to read and maintain.
    """
    }

    #Concatenate all rubric descriptions in a stable order
    parts = []
    for r in RUBRICS:
        parts.append(f"{r.upper()}:\n{rubrics[r].strip()}")
    return "\n\n".join(parts)


# BUILD JUDGE PROMPT

def build_prompt(prompt_text, code_a, code_b):
    return f"""

Programming prompt:
{prompt_text}

Model A:
{code_a}

Model B:
{code_b}

Rubrics (Score 1–3):

{rubric_text()}

Instructions:
You are a code judge. You will compare two code solutions, Model A and Model B,
for the SAME programming prompt. You must evaluate BOTH solutions on ALL rubrics, assign 1–3 scores
for each rubric, then decide which model you prefer overall based on the sum of scores across all rubrics.

Scores:
1 = bad / mostly missing / clearly misaligned on that rubric
2 = partially OK / some issues / incomplete
3 = good / clearly satisfies that rubric for normal cases

You MUST:
- score ALL rubrics for BOTH Model A and Model B
- compute total_score_A and total_score_B as the sum across rubrics
- choose a single overall winner: "A", "B", or "tie"
- return ONLY valid JSON in the requested format.

Return ONLY JSON:
{{
  "scores": {{
    "correctness": {{"score_A": 1-3, "score_B": 1-3}},
    "robustness":  {{"score_A": 1-3, "score_B": 1-3}},
    "readability": {{"score_A": 1-3, "score_B": 1-3}},
    "efficiency":  {{"score_A": 1-3, "score_B": 1-3}},
    "code_quality":{{"score_A": 1-3, "score_B": 1-3}}
  }},
  "total_score_A": <integer>,
  "total_score_B": <integer>,
  "winner": "A"|"B"|"tie",
  "justification": "short natural-language explanation"
}}
"""

# GEMINI CALL

def judge_once(prompt_text, code_a, code_b):
    prompt = build_prompt(prompt_text, code_a, code_b)
    response = model.generate_content(prompt)
    txt = response.text.strip()

    try:
        return json.loads(txt)
    except:
        s = txt.find("{")
        e = txt.rfind("}") + 1
        return json.loads(txt[s:e])

# JUDGE ENTIRE DATASET

def judge_dataset(df):
    rows = []

    for _, row in df.iterrows():
        prompt_t = str(row["prompt"])
        code_a = str(row["model_a"])
        code_b = str(row["model_b"])

        res = judge_once(prompt_t, code_a, code_b)

        rows.append({
            "task_id": row["task_id"],
            "judge_choice": res["winner"],        
            "judge_rationale": res["justification"]  
        })

    return pd.DataFrame(rows)

# ACCURACY

from sklearn.metrics import cohen_kappa_score, confusion_matrix, accuracy_score


def train_accuracy(train_df: pd.DataFrame, judged_df: pd.DataFrame) -> float:
    """
    train_df: has columns ["task_id", "human_choice", ...]
    judged_df: has columns ["task_id", "judge_choice", ...]
    """
    merged = train_df.merge(judged_df, on="task_id")

    y_true = merged["human_choice"]
    y_pred = merged["judge_choice"]

    # Binary accuracy ignoring ties (A vs B)
    mask = (y_true != "tie") & (y_pred != "tie")
    if not mask.any():
        print("No non-tie examples to compute accuracy on.")
        return float("nan")

    accuracy = (y_true[mask] == y_pred[mask]).mean()

    # 2-class confusion matrix (A vs B)
    print("\n=== CONFUSION MATRIX (2-class, ties removed) ===")
    labels_2 = [1, 0]   # 1 = A, 0 = B
    cm_2 = confusion_matrix(yt, yp, labels=labels_2)
    print(pd.DataFrame(cm_2, index=["A_true", "B_true"], columns=["A_pred", "B_pred"]))

    acc = accuracy_score(yt, yp)
    print("\nBinary accuracy (no ties):", acc)

    # How much did the judge agree with humans AFTER correcting for chance agreement?
    # 3-class Cohen's kappa (A, B, tie)
    kappa_all = cohen_kappa_score(y_true, y_pred)
    print("Cohen's kappa (all):", kappa_all)

    # Cohen's kappa excluding ties
    mask_nt = (y_true != "tie") & (y_pred != "tie")
    kappa_nt = cohen_kappa_score(y_true[mask_nt], y_pred[mask_nt])
    print("Cohen's kappa (no ties):", kappa_nt)

    return acc

# MAIN

def main():
    #run multiple times and print out accuracy metrics
    #try with different and same LLMs to understand interjudge agreement

    train = pd.read_csv("data/pref_train.csv")
    hold = pd.read_csv("data/pref_holdout_unlabeled.csv")

    # Run judge over training (has human_choice)
    train_j = judge_dataset(train)
    train_j.to_csv("train_judged.csv", index=False)

    # Run judge over holdout
    hold_j = judge_dataset(hold)
    hold_j.to_csv("holdout_judged.csv", index=False)

    # If you want to see agreement with humans on train:
    acc = train_accuracy(train, train_j)
    print("Binary accuracy vs human (non-ties):", acc)

    print("DONE (judge_choice + judge_rationale saved)")


if __name__ == "__main__":
    main()