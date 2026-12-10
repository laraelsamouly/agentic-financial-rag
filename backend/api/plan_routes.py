"""
Original planning / tracking endpoints (multi-agent LangGraph workflows).
After each workflow the plan is indexed into the vector store (see graph/nodes.py).
"""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from core.config import settings
from database.database import get_db
from database.repositories import (
    FinancialAnalysisRepository,
    GoalPlanRepository,
    PlanRepository,
    ProgressReportRepository,
    TrackingUploadRepository,
)
from graph.set_plan_workflow import set_plan_workflow
from graph.track_workflow import track_workflow
from services.csv_parser import CSVParser
from services.csv_validator import CSVValidator
from services.file_service import FileService

router = APIRouter(tags=["plans"])


def _save_and_parse(bank_statement: UploadFile, transaction_history: UploadFile):
    bank_statement_path = FileService.save_bank_statement(bank_statement)
    transaction_history_path = FileService.save_transaction_history(transaction_history)

    try:
        CSVValidator.validate_bank_statement(bank_statement_path)
        CSVValidator.validate_transaction_history(transaction_history_path)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return (
        bank_statement_path,
        transaction_history_path,
        CSVParser.parse_bank_statement(bank_statement_path),
        CSVParser.parse_transaction_history(transaction_history_path),
    )


@router.post("/set-plan")
def set_plan(
    goal: str = Form(...),
    target_amount: float = Form(...),
    deadline: datetime = Form(...),
    monthly_income: float = Form(...),
    bank_statement: UploadFile = File(...),
    transaction_history: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    bs_path, th_path, bs_data, th_data = _save_and_parse(bank_statement, transaction_history)

    plan = PlanRepository.create(
        db=db,
        user_id=settings.default_user_id,
        goal=goal,
        target_amount=target_amount,
        deadline=deadline,
        monthly_income=monthly_income,
        bank_statement_path=bs_path,
        transaction_history_path=th_path,
    )

    result = set_plan_workflow.invoke(
        {
            "plan_id": str(plan.id),
            "goal": goal,
            "target_amount": target_amount,
            "deadline": deadline,
            "monthly_income": monthly_income,
            "bank_statement": bs_data,
            "transaction_history": th_data,
        }
    )

    return {
        "message": "Plan created successfully",
        "plan_id": str(plan.id),
        "financial_analysis": result["financial_analysis"],
        "goal_plan": result["goal_plan"],
    }


@router.post("/track-progress")
def track_progress(
    plan_id: str = Form(...),
    week_number: int = Form(...),
    bank_statement: UploadFile = File(...),
    transaction_history: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    bs_path, th_path, bs_data, th_data = _save_and_parse(bank_statement, transaction_history)

    tracking_upload = TrackingUploadRepository.create(
        db=db,
        plan_id=plan_id,
        week_number=week_number,
        bank_statement_path=bs_path,
        transaction_history_path=th_path,
    )

    result = track_workflow.invoke(
        {
            "plan_id": plan_id,
            "tracking_upload_id": str(tracking_upload.id),
            "bank_statement": bs_data,
            "transaction_history": th_data,
        }
    )

    return {
        "message": "Progress tracked successfully",
        "progress": result["progress"],
    }


@router.get("/plans")
def get_all_plans(db: Session = Depends(get_db)):
    return [
        {
            "id": str(plan.id),
            "goal": plan.goal,
            "target_amount": plan.target_amount,
            "monthly_income": plan.monthly_income,
            "deadline": plan.deadline,
            "created_at": plan.created_at,
        }
        for plan in PlanRepository.get_all(db)
    ]


@router.get("/plans/{plan_id}")
def get_plan(plan_id: UUID, db: Session = Depends(get_db)):
    plan = PlanRepository.get_by_id(db, plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan not found")

    return {
        "plan": plan,
        "financial_analysis": FinancialAnalysisRepository.get_initial_by_plan_id(db, plan_id),
        "goal_plan": GoalPlanRepository.get_by_plan_id(db, plan_id),
    }


@router.get("/plans/{plan_id}/progress-reports")
def get_progress_reports(plan_id: UUID, db: Session = Depends(get_db)):
    reports = []
    for upload in TrackingUploadRepository.get_by_plan_id(db, plan_id):
        report = ProgressReportRepository.get_by_upload_id(db, upload.id)
        if report is None:
            continue
        reports.append(
            {
                "report_id": str(report.id),
                "week_number": upload.week_number,
                "overall_status": report.overall_status,
                "goal_progress": report.goal_progress,
                "risk_level": report.risk_level,
                "created_at": report.created_at,
            }
        )
    return reports


@router.get("/progress-reports/{report_id}")
def get_progress_report(report_id: UUID, db: Session = Depends(get_db)):
    report = ProgressReportRepository.get_by_id(db, report_id)
    if report is None:
        raise HTTPException(404, "Report not found")

    upload = TrackingUploadRepository.get_by_id(db, report.upload_id)
    analysis = FinancialAnalysisRepository.get_by_id(db, report.analysis_id)

    return {
        "week_number": upload.week_number,
        "overall_status": report.overall_status,
        "goal_progress": report.goal_progress,
        "risk_level": report.risk_level,
        "recommendations": report.recommendations,
        "warnings": report.warnings,
        "analysis": {
            "income": analysis.income,
            "expenses": analysis.expenses,
            "savings": analysis.savings,
            "remaining_income": analysis.remaining_income,
            "expense_categories": analysis.expense_categories,
            "insights": analysis.insights,
        },
    }
