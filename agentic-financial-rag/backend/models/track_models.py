from datetime import datetime
from pydantic import BaseModel

from models.financial_models import FinancialData
from models.goal_models import GoalPlannerOutput


class TrackAgentInput(BaseModel):
    goal: str
    target_amount: float
    deadline: datetime
    goal_plan: GoalPlannerOutput
    original_financial_data: FinancialData
    current_financial_data: FinancialData


class TrackAgentOutput(BaseModel):
    overall_status: str
    goal_progress: float
    risk_level: str
    recommendations: list[str]
    warnings: list[str]