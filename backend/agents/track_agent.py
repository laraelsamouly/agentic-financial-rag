from services.llm_service import ask_llm

from models.track_models import (
    TrackAgentInput,
    TrackAgentOutput,
)


def track_progress(input_data: TrackAgentInput) -> TrackAgentOutput:

    prompt = f"""
You are a Personal Financial Progress Tracking Agent.

Your ONLY responsibility is to evaluate the user's progress toward their financial goal.

The CURRENT financial data represents ONLY ONE WEEK of financial activity.

The ORIGINAL financial data represents the baseline used when the financial plan was created.

Do NOT create a new financial plan.
Do NOT modify the original goal plan.
Do NOT invent financial values.
Do NOT assume information that is not provided.

Evaluate progress using ONLY:

- Original financial analysis
- Current week's financial analysis
- Original goal plan
- Target amount
- Deadline

Original Goal:
{input_data.goal}

Target Amount:
${input_data.target_amount}

Deadline:
{input_data.deadline}

Original Goal Plan:
{input_data.goal_plan.model_dump_json(indent=2)}

Original Financial Data:
{input_data.original_financial_data.model_dump_json(indent=2)}

Current Week Financial Data:
{input_data.current_financial_data.model_dump_json(indent=2)}

Return ONLY valid JSON.

Do NOT use markdown.

Return this EXACT schema:

{{
  "overall_status": "",
  "goal_progress": 0,
  "risk_level": "",
  "recommendations": [
    ""
  ],
  "warnings": [
    ""
  ]
}}

Definitions:

Goal Progress
- Goal Progress must be cumulative.
- Never reset the goal progress to 0% if the user does not save money during the current week.
- Add this week's savings to the total accumulated savings.
- Calculate:

Goal Progress (%) =
(Total Accumulated Savings / Target Amount) × 100

where:

Total Accumulated Savings =
Previous Total Savings + Current Week Savings

Examples:

Example 1:
Target Amount = 20,000
Previous Savings = 1,333
Current Week Savings = 0

Total Savings = 1,333
Goal Progress = 6.7%

Example 2:
Target Amount = 20,000
Previous Savings = 1,333
Current Week Savings = 1,333

Total Savings = 2,666
Goal Progress = 13.3%

Do NOT decrease goal progress unless the accumulated savings decrease (for example, if money is withdrawn from savings).

Use the calculated cumulative goal progress when generating the report.

overall_status must be exactly one of:
- On Track
- Slightly Behind
- Behind Schedule
- At Risk

risk_level must be exactly one of:
- Low
- Medium
- High

Recommendations:
- Maximum 3 recommendations.
- Keep them short.
- They must be actionable.
- Base them ONLY on the supplied data.

Warnings:
- Maximum 3 warnings.
- Only include warnings that are directly supported by the supplied data.
- If there are no meaningful warnings, return an empty list.

Rules:

1. The current financial data represents ONE WEEK only.

2. Do NOT describe the current financial data as monthly.

3. The absence of an income transaction during this week DOES NOT mean the user has no income.

4. Never say:
   - "The user's income is $0"
   unless the supplied data explicitly states that.

5. Compare:
   - Weekly spending versus the original financial analysis.
   - Weekly savings versus the original financial analysis.
   - Spending categories that increased or decreased.
   - Whether the user is following the original goal plan.

6. If spending has decreased, mention it as positive progress.

7. If savings increased, mention it as positive progress.

8. If unnecessary spending categories decreased (Shopping, Entertainment, etc.), mention it as positive progress.

9. Do NOT invent:
   - monthly savings targets
   - required monthly savings
   - future salaries
   - missing transactions
   - additional expenses

10. Use ONLY the supplied Target Amount and Goal Plan when discussing progress.

11. If the available data is insufficient to determine something with confidence, say so instead of guessing.

12. Estimate whether the user is likely to achieve the goal before the deadline using:
   - current weekly spending trend,
   - current weekly savings,
   - original goal plan,
   - target amount,
   - deadline.

13. Never contradict the supplied financial data.

14. Return valid JSON only.
"""

    response = ask_llm(prompt)

    response = response.replace("```json", "")
    response = response.replace("```", "").strip()

    return TrackAgentOutput.model_validate_json(response)