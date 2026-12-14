from services.llm_service import ask_llm
from models.financial_models import FinancialData
import json

from models.goal_models import GoalPlannerOutput

from datetime import datetime

def create_goal_plan(
    goal: str,
    target_amount: float,
    deadline: datetime,
    monthly_income: float,
    financial_data: FinancialData,
):

    prompt = f"""
You are a Certified Financial Planner (CFP) with expertise in personal finance and goal-based financial planning.

Your task is to create a personalized financial action plan that helps the user achieve their financial goal based on their current financial situation.

You are NOT writing generic financial advice.
You are creating a practical, realistic, and measurable monthly plan tailored to the user's finances.

Use ONLY the provided financial data. Do not make assumptions or invent information.

User Goal:
{goal}

Target Amount:
${target_amount}

Goal Deadline:
{deadline}

Financial Data:

Monthly Income:
${monthly_income}

Total Income:
{financial_data.income}

Total Expenses:
{financial_data.expenses}

Total Savings:
{financial_data.savings}

Remaining Income:
{financial_data.remaining_income}

Expense Categories:
{financial_data.expense_categories}

Highest Spending Category:
{financial_data.highest_spending_category}

Financial Insights:
{financial_data.insights}

Return ONLY valid JSON matching this schema:

{{
  "goal_summary": "...",
  "estimated_timeline": "...",
  "monthly_savings_target": 0,
  "maximum_monthly_spending": 0,
  "spending_adjustments": [
    "..."
  ],
  "monthly_checklist": [
    "..."
  ],
  "risk_warnings": [
    "..."
  ],
  "success_indicators": [
    "..."
  ]
}}

Guidelines:

1. Use the provided target amount exactly.
   Never estimate or assume the cost of the user's goal.

2. Use the provided deadline to determine whether the goal is achievable.

3. Calculate a realistic monthly savings target based on:
   - Target Amount
   - Deadline
   - Remaining Income
   - Current Savings
   - Current Expenses

4. If the target amount cannot realistically be reached by the deadline,
   explain why and suggest:
   - increasing monthly savings, or
   - extending the deadline.

5. The maximum monthly spending should leave enough money to meet the monthly savings target.

6. Recommend spending adjustments based on the user's highest spending categories.

7. Every recommendation must be measurable and actionable.

8. Never invent financial values.

9. Never assume the price of the user's goal.

10. Base every recommendation only on the information provided.
"""

    
    response = ask_llm(prompt)

    response = response.replace("```json", "")
    response = response.replace("```", "").strip()
    return GoalPlannerOutput.model_validate_json(response)