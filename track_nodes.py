from graph.state import FinancialState
from models.track_models import TrackAgentInput
from agents.data_analysis_agent import analyze_finances
from agents.track_agent import track_progress
from models.financial_models import FinancialData
from database.database import SessionLocal
from models.goal_models import GoalPlannerOutput

from database.repositories import (
    PlanRepository,
    FinancialAnalysisRepository,
    GoalPlanRepository,
    ProgressReportRepository,
)


def load_plan_node(state: FinancialState):
    """
    Loads the user's original financial plan from the database.
    """

    db = SessionLocal()

    try:
        plan = PlanRepository.get_by_id(
            db=db,
            plan_id=state["plan_id"],
        )

        if plan is None:
            raise ValueError("Plan not found.")

        state["goal"] = plan.goal
        state["target_amount"] = plan.target_amount
        state["deadline"] = plan.deadline
        state["monthly_income"] = plan.monthly_income

    finally:
        db.close()

    return state


def load_financial_analysis_node(state: FinancialState):
    """
    Loads the original financial analysis from the database.
    """

    db = SessionLocal()

    try:
        analysis = FinancialAnalysisRepository.get_initial_by_plan_id(
            db=db,
            plan_id=state["plan_id"],
        )

        if analysis is None:
            raise ValueError("Original financial analysis not found.")

        state["original_financial_data"] = FinancialData(
            income=analysis.income,
            expenses=analysis.expenses,
            savings=analysis.savings,
            remaining_income=analysis.remaining_income,
            expense_categories=analysis.expense_categories,
            highest_spending_category=analysis.highest_spending_category,
            insights=analysis.insights,
        )

    finally:
        db.close()

    return state




def load_goal_plan_node(state: FinancialState):
    """
    Loads the user's original goal plan from the database.
    """

    db = SessionLocal()

    try:
        goal_plan = GoalPlanRepository.get_by_plan_id(
            db=db,
            plan_id=state["plan_id"],
        )

        if goal_plan is None:
            raise ValueError("Goal plan not found.")

        state["goal_plan"] = GoalPlannerOutput(
            goal_summary=goal_plan.goal_summary,
            estimated_timeline=goal_plan.estimated_timeline,
            monthly_savings_target=goal_plan.monthly_savings_target,
            maximum_monthly_spending=goal_plan.maximum_monthly_spending,
            spending_adjustments=goal_plan.spending_adjustments,
            monthly_checklist=goal_plan.monthly_checklist,
            risk_warnings=goal_plan.risk_warnings,
            success_indicators=goal_plan.success_indicators,
        )

    finally:
        db.close()

    return state

def financial_analysis_node(state: FinancialState):
    """
    Runs the Financial Analysis Agent.
    """

    
    result: FinancialAnalysisOutput = analyze_finances(
    goal=state["goal"],
    salary=state["monthly_income"],
    bank_statement=state["bank_statement"],
    period="weekly",
    )

    state["financial_analysis"] = result.report
    state["financial_data"] = result.data

    return state



def track_progress_node(state: FinancialState):
    """
    Runs the Track Progress Agent.
    """
    print("\n===== ORIGINAL FINANCIAL DATA =====")
    print(state["original_financial_data"])

    print("\n===== CURRENT FINANCIAL DATA =====")
    print(state["financial_data"])

    state["progress"] = track_progress(
        TrackAgentInput(
            goal=state["goal"],
            target_amount=state["target_amount"],
            deadline=state["deadline"],
            goal_plan=state["goal_plan"],
            original_financial_data=state["original_financial_data"],
            current_financial_data=state["financial_data"],
        )
    )

    return state


def save_progress_report_node(state: FinancialState):
    """
    Saves the generated progress report to the database.
    """

    db = SessionLocal()

    try:
        progress = state["progress"]

        ProgressReportRepository.create(
            db=db,
            plan_id=state["plan_id"],
            upload_id=state["tracking_upload_id"],
            analysis_id=state["tracking_analysis_id"],
            overall_status=progress.overall_status,
            goal_progress=progress.goal_progress,
            risk_level=progress.risk_level,
            recommendations=progress.recommendations,
            warnings=progress.warnings,
        )

    finally:
        db.close()

    return state


def save_tracking_financial_analysis_node(state: FinancialState):
    """
    Saves the financial analysis generated from the tracking upload.
    """

    db = SessionLocal()

    try:
        analysis = FinancialAnalysisRepository.create(
            db=db,
            plan_id=state["plan_id"],
            upload_id=state["tracking_upload_id"],
            analysis_type="tracking",
            income=state["financial_data"].income,
            expenses=state["financial_data"].expenses,
            savings=state["financial_data"].savings,
            remaining_income=state["financial_data"].remaining_income,
            expense_categories=state["financial_data"].expense_categories,
            highest_spending_category=state["financial_data"].highest_spending_category,
            insights=state["financial_data"].insights,
        )

        state["tracking_analysis_id"] = analysis.id

    finally:
        db.close()

    return state