from datetime import datetime
from typing import TypedDict

from models.financial_models import FinancialData
from models.goal_models import GoalPlannerOutput
from models.track_models import TrackAgentOutput


class FinancialState(TypedDict):
    # ---------- User Input ----------

    goal: str
    target_amount: float
    deadline: datetime
    monthly_income: float

    # Parsed CSV data
    bank_statement: list[dict]
    transaction_history: list[dict]

    # ---------- Database ----------

    plan_id: str

    # ---------- Financial Analysis ----------

    financial_analysis: str
    financial_data: FinancialData

   # ---------- Goal Planner ----------

    goal_plan: GoalPlannerOutput

# ---------- Tracking ----------

    tracking_upload_id: str

    tracking_analysis_id: str

    original_financial_data: FinancialData

    progress: TrackAgentOutput