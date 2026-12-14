from graph.state import FinancialState

from agents.data_analysis_agent import analyze_finances
from agents.goal_planner_agent import create_goal_plan

from database.database import SessionLocal
from database.repositories import (
    FinancialAnalysisRepository,
    GoalPlanRepository,
)

from models.financial_models import FinancialAnalysisOutput


def financial_analysis_node(state: FinancialState):
    """
    Runs the Financial Analysis Agent.
    """

    result: FinancialAnalysisOutput = analyze_finances(
        state["goal"],
        state["monthly_income"],
        state["bank_statement"],
    )

    state["financial_analysis"] = result.report
    state["financial_data"] = result.data

    return state


def save_financial_analysis_node(state: FinancialState):
    """
    Saves the financial analysis to the database.
    """

    db = SessionLocal()

    try:
        FinancialAnalysisRepository.create(
            db=db,
            plan_id=state["plan_id"],
            analysis_type="initial",
            income=state["financial_data"].income,
            expenses=state["financial_data"].expenses,
            savings=state["financial_data"].savings,
            remaining_income=state["financial_data"].remaining_income,
            expense_categories=state["financial_data"].expense_categories,
            highest_spending_category=state["financial_data"].highest_spending_category,
            insights=state["financial_data"].insights,
        )

    finally:
        db.close()

    return state


def goal_planner_node(state: FinancialState):
    """
    Runs the Goal Planner Agent.
    """

    state["goal_plan"] = create_goal_plan(
        goal=state["goal"],
        target_amount=state["target_amount"],
        deadline=state["deadline"],
        monthly_income=state["monthly_income"],
        financial_data=state["financial_data"],
    )

    return state


def save_goal_plan_node(state: FinancialState):
    """
    Saves the generated goal plan to the database.
    """

    db = SessionLocal()

    try:
        goal_plan = state["goal_plan"]

        GoalPlanRepository.create(
            db=db,
            plan_id=state["plan_id"],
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

def index_plan_data_node(state: FinancialState):
    """
    Indexes the plan's analyses / goal plan / reports into the vector store
    so the Agentic RAG advisor can retrieve them.
    """
    from rag.user_data_indexer import safe_index_plan

    safe_index_plan(state["plan_id"])

    return state
