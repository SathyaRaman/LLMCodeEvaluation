Rubrics:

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

Judge:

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

Readout:

Overall, this judge seems good enough to help with triage, but not good enough to fully replace humans. Using the five rubrics (correctness, robustness, readability, efficiency, and code quality), it can reliably spot obviously bad solutions (e.g., clearly incorrect or unreadable code) and clearly strong ones. That makes it useful for ranking pairs and filtering out the worst responses.

However, it struggles more on borderline cases where both models are “okay” but trade off on different dimensions (for example, one is slightly more correct but the other is cleaner or more efficient). In those situations, the scores can be noisy and the winner can flip. So I would use this judge to assist and triage (surface likely winners, flag likely bad code), but still rely on human review for close calls and high-stakes decisions.