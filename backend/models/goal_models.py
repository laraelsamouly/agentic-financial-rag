from datetime import datetime

from pydantic import BaseModel
from typing import List

from models.financial_models import FinancialData


class GoalPlannerInput(BaseModel):
    goal: str
    target_amount: float
    deadline: datetime
    monthly_income: float
    financial_data: FinancialData


class GoalPlannerOutput(BaseModel):
    goal_summary: str
    estimated_timeline: str
    monthly_savings_target: float
    maximum_monthly_spending: float

    spending_adjustments: List[str]

    monthly_checklist: List[str]

    risk_warnings: List[str]

    success_indicators: List[str]