from pydantic import BaseModel
from models.goal_models import GoalPlannerOutput
from models.track_models import TrackAgentOutput


class SetPlanResponse(BaseModel):
    plan_id: str
    financial_analysis: str
    goal_plan: GoalPlannerOutput



class TrackProgressResponse(BaseModel):
    progress: TrackAgentOutput