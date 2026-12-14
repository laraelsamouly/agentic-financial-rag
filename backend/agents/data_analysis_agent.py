from services.llm_service import ask_llm
from models.financial_models import FinancialAnalysisOutput


def analyze_finances(
    goal: str,
    salary: float,
    bank_statement: str,
    period: str = "monthly",
) -> FinancialAnalysisOutput:

    if period == "weekly":
        analysis_scope = """
The uploaded bank statement represents ONE WEEK of financial activity.

Analyze ONLY this week's transactions.

The user's monthly salary is provided ONLY as context.
Do NOT assume the uploaded transactions represent a full month.

Report labels must use:

- Income During This Week
- Expenses During This Week
- Savings During This Week
- Remaining Balance This Week

Do NOT estimate monthly values unless explicitly requested.
"""

        income_label = "Income During This Week"
        expenses_label = "Expenses During This Week"
        savings_label = "Savings During This Week"
        remaining_label = "Remaining Balance This Week"

    else:
        analysis_scope = """
The uploaded bank statement represents a FULL MONTH of financial activity.

Analyze the user's monthly finances.
"""

        income_label = "Monthly Income"
        expenses_label = "Total Expenses"
        savings_label = "Total Savings"
        remaining_label = "Remaining Income"

    prompt = f"""
You are a Financial Analysis Agent.

Your ONLY responsibility is to analyze the user's financial information.

{analysis_scope}

Do NOT create a savings plan.
Do NOT make recommendations.
Do NOT forecast future finances.

Goal:
{goal}

User's Monthly Salary (for context):
{salary}

Bank Statement:
{bank_statement}

Return ONLY valid JSON.

Do NOT use markdown.
Do NOT wrap the JSON in ```.

Return this EXACT JSON structure:

{{
  "report": "...",

  "data": {{
    "income": 0,
    "expenses": 0,
    "savings": 0,
    "remaining_income": 0,

    "expense_categories": {{
      "Housing": 0,
      "Food": 0,
      "Transportation": 0,
      "Utilities": 0,
      "Shopping": 0,
      "Healthcare": 0,
      "Entertainment": 0,
      "Cash Withdrawals": 0,
      "Other": 0
    }},

    "highest_spending_category": "",

    "insights": [
      "",
      "",
      ""
    ]
  }}
}}

The "report" field must be a complete human-readable financial report.

It MUST include the following sections in this exact order, and EVERY section must contain the calculated values.

Example format:

FINANCIAL SUMMARY

{income_label}:
$5000

{expenses_label}:
$3200

{savings_label}:
$1800

{remaining_label}:
$1800

Expense Breakdown:
Housing: $1500
Food: $600
Transportation: $250
Shopping: $300
Entertainment: $550

Highest Spending Category:
Housing ($1500)

Spending Distribution:
Housing: 47%
Food: 19%
Transportation: 8%
Shopping: 9%
Entertainment: 17%

Three Financial Insights:
1. Housing is the largest expense category.
2. Savings represent a healthy portion of the recorded income.
3. Shopping expenses remain relatively low.

Rules:

1. Use ONLY the transactions in the bank statement.

2. Never invent transactions.

3. Every credit transaction is income unless it is clearly a transfer.
Examples:
- Payroll
- Salary
- Salary Bonus
- Interest Earned
- Refunds

4. Savings transfers are NOT expenses.
They contribute to Total Savings.

5. Calculate:
- Total Income
- Total Expenses
- Total Savings
- Remaining Income = Income - Expenses

6. Categorize every expense into one of these categories:
- Housing
- Food
- Transportation
- Utilities
- Shopping
- Healthcare
- Entertainment
- Cash Withdrawals
- Other

7. Restaurants belong to Food.

8. Netflix belongs to Entertainment.

9. ATM Withdrawals belong to Cash Withdrawals.

10. Do not include categories with zero spending in the report.

11. Verify that the sum of all expense categories equals Total Expenses.

12. Calculate the spending percentage of each category using:
(Category Total / Total Expenses) × 100

13. Generate exactly three financial insights based ONLY on the provided data.

14. Populate every section of the report with the calculated values.

15. Never return only the section headings.

16. The values in the report MUST exactly match the values in the "data" object.

17. Return valid JSON only.

18. If the uploaded data represents one week, report all values as weekly values. Never refer to them as monthly values.

19. The user's monthly salary is provided only for context. Do NOT use it as this week's income unless a salary payment appears in the uploaded transactions.
"""

    response = ask_llm(prompt)

    return FinancialAnalysisOutput.model_validate_json(response)