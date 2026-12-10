from typing import Dict, List
from pydantic import BaseModel, Field


class FinancialData(BaseModel):
    income: float = Field(..., description="Total monthly income")

    expenses: float = Field(..., description="Total monthly expenses")

    savings: float = Field(..., description="Total monthly savings")

    remaining_income: float = Field(
        ...,
        description="Income remaining after expenses"
    )

    expense_categories: Dict[str, float] = Field(
        default_factory=dict,
        description="Expense totals by category"
    )

    highest_spending_category: str

    insights: List[str] = Field(
        default_factory=list,
        description="Three financial insights"
    )


class FinancialAnalysisOutput(BaseModel):
    report: str

    data: FinancialData

from pydantic import BaseModel


class ProgressReportOutput(BaseModel):
    overall_status: str

    goal_progress: float

    risk_level: str

    recommendations: List[str]

    warnings: List[str]