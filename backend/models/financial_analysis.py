from pydantic import BaseModel
from typing import Dict, List


class FinancialAnalysis(BaseModel):
    monthly_income: float
    total_expenses: float
    remaining_income: float

    expense_breakdown: Dict[str, float]

    financial_insights: List[str]