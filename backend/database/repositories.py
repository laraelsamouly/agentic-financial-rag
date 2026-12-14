from sqlalchemy.orm import Session
from datetime import datetime

from database.models import (
    User,
    Plan,
    FinancialAnalysis,
    GoalPlan,
    TrackingUpload,
    ProgressReport,
)


class PlanRepository:

    @staticmethod
    def create(
       db: Session,
       user_id: str,
       goal: str,
       target_amount: float,
       deadline: datetime,
       monthly_income: float,
       bank_statement_path: str,
       transaction_history_path: str,
    ) -> Plan:

        plan = Plan(
            user_id=user_id,
            goal=goal,
            target_amount=target_amount,
            deadline=deadline,
            monthly_income=monthly_income,
            bank_statement_path=bank_statement_path,
            transaction_history_path=transaction_history_path,
        )

        db.add(plan)
        db.commit()
        db.refresh(plan)

        return plan

    @staticmethod
    def get_by_id(db: Session, plan_id):
        return db.get(Plan, plan_id)
    @staticmethod
    def get_all(db: Session):
        return (
            db.query(Plan)
            .order_by(Plan.created_at.desc())
            .all()
        )

    @staticmethod
    def update_fields(db: Session, plan_id, **fields) -> Plan | None:
        plan = db.get(Plan, plan_id)
        if plan is None:
            return None
        for key, value in fields.items():
            setattr(plan, key, value)
        db.commit()
        db.refresh(plan)
        return plan

class UserRepository:

    @staticmethod
    def create(
        db: Session,
        name: str,
        email: str,
        password_hash: str,
    ) -> User:

        user = User(
            name=name,
            email=email,
            password_hash=password_hash,
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        return user

    @staticmethod
    def get_by_id(db: Session, user_id) -> User:
        return db.get(User, user_id)

    @staticmethod
    def get_by_email(db: Session, email: str) -> User:
        return db.query(User).filter(User.email == email).first()



class FinancialAnalysisRepository:

    @staticmethod
    def get_by_plan_id(db: Session, plan_id):
        return (
            db.query(FinancialAnalysis)
            .filter(FinancialAnalysis.plan_id == plan_id)
            .order_by(FinancialAnalysis.created_at.asc())
            .all()
        )


    @staticmethod
    def create(
        db: Session,
        plan_id,
        analysis_type,
        income,
        expenses,
        savings,
        remaining_income,
        expense_categories,
        highest_spending_category,
        insights,
        upload_id=None,
    ) -> FinancialAnalysis:

        analysis = FinancialAnalysis(
            plan_id=plan_id,
            upload_id=upload_id,
            analysis_type=analysis_type,
            income=income,
            expenses=expenses,
            savings=savings,
            remaining_income=remaining_income,
            expense_categories=expense_categories,
            highest_spending_category=highest_spending_category,
            insights=insights,
        )

        db.add(analysis)
        db.commit()
        db.refresh(analysis)

        return analysis

    @staticmethod
    def get_by_id(db: Session, analysis_id):
        return db.get(FinancialAnalysis, analysis_id)
    @staticmethod
    def get_initial_by_plan_id(db: Session, plan_id):
       return (
          db.query(FinancialAnalysis)
          .filter(
            FinancialAnalysis.plan_id == plan_id,
            FinancialAnalysis.analysis_type == "initial",
         )
         .first()
     )


class GoalPlanRepository:

    @staticmethod
    def create(
        db: Session,
        plan_id,
        goal_summary,
        estimated_timeline,
        monthly_savings_target,
        maximum_monthly_spending,
        spending_adjustments,
        monthly_checklist,
        risk_warnings,
        success_indicators,
    ) -> GoalPlan:

        goal_plan = GoalPlan(
            plan_id=plan_id,
            goal_summary=goal_summary,
            estimated_timeline=estimated_timeline,
            monthly_savings_target=monthly_savings_target,
            maximum_monthly_spending=maximum_monthly_spending,
            spending_adjustments=spending_adjustments,
            monthly_checklist=monthly_checklist,
            risk_warnings=risk_warnings,
            success_indicators=success_indicators,
        )

        db.add(goal_plan)
        db.commit()
        db.refresh(goal_plan)

        return goal_plan

    @staticmethod
    def get_by_plan_id(db: Session, plan_id):
        return (
            db.query(GoalPlan)
            .filter(GoalPlan.plan_id == plan_id)
            .first()
        )

    @staticmethod
    def update_fields(db: Session, plan_id, **fields) -> GoalPlan | None:
        goal_plan = GoalPlanRepository.get_by_plan_id(db, plan_id)
        if goal_plan is None:
            return None
        for key, value in fields.items():
            setattr(goal_plan, key, value)
        db.commit()
        db.refresh(goal_plan)
        return goal_plan


class TrackingUploadRepository:

    @staticmethod
    def create(
        db: Session,
        plan_id,
        week_number,
        bank_statement_path,
        transaction_history_path,
    ) -> TrackingUpload:

        upload = TrackingUpload(
            plan_id=plan_id,
            week_number=week_number,
            bank_statement_path=bank_statement_path,
            transaction_history_path=transaction_history_path,
        )

        db.add(upload)
        db.commit()
        db.refresh(upload)

        return upload

    @staticmethod
    def get_by_id(db: Session, upload_id):
        return db.get(TrackingUpload, upload_id)
    @staticmethod
    def get_by_plan_id(db: Session, plan_id):
        return (
        db.query(TrackingUpload)
        .filter(TrackingUpload.plan_id == plan_id)
        .order_by(TrackingUpload.week_number.asc())
        .all()
    )


class ProgressReportRepository:

    @staticmethod
    def create(
        db: Session,
        plan_id,
        upload_id,
        analysis_id,
        overall_status,
        goal_progress,
        risk_level,
        recommendations,
        warnings,
    ) -> ProgressReport:

        report = ProgressReport(
            plan_id=plan_id,
            upload_id=upload_id,
            analysis_id=analysis_id,
            overall_status=overall_status,
            goal_progress=goal_progress,
            risk_level=risk_level,
            recommendations=recommendations,
            warnings=warnings,
        )

        db.add(report)
        db.commit()
        db.refresh(report)

        return report

    @staticmethod
    def get_by_id(db: Session, report_id):
        return db.get(ProgressReport, report_id)

    @staticmethod
    def get_by_plan_id(db: Session, plan_id):
        return (
        db.query(ProgressReport)
        .filter(ProgressReport.plan_id == plan_id)
        .order_by(ProgressReport.created_at.asc())
        .all()
    )


    @staticmethod
    def get_by_upload_id(db: Session, upload_id):
        return (
        db.query(ProgressReport)
        .filter(ProgressReport.upload_id == upload_id)
        .first()
    )