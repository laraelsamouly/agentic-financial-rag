import uuid

from sqlalchemy import (
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)

from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from database.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    name = Column(String(100), nullable=False)

    email = Column(String(255), unique=True, nullable=False)

    password_hash = Column(Text, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    plans = relationship("Plan", back_populates="user")


class Plan(Base):
    __tablename__ = "plans"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False
    )

    goal = Column(Text, nullable=False)

    target_amount = Column(Float, nullable=False)

    deadline = Column(DateTime(timezone=True), nullable=False)

    monthly_income = Column(Float, nullable=False)

    bank_statement_path = Column(Text, nullable=False)

    transaction_history_path = Column(Text, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    user = relationship("User", back_populates="plans")

    financial_analyses = relationship(
        "FinancialAnalysis",
        back_populates="plan"
    )

    goal_plan = relationship(
        "GoalPlan",
        back_populates="plan",
        uselist=False
    )

    tracking_uploads = relationship(
        "TrackingUpload",
        back_populates="plan"
    )

    progress_reports = relationship(
        "ProgressReport",
        back_populates="plan"
    )



class FinancialAnalysis(Base):
    __tablename__ = "financial_analyses"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    plan_id = Column(
        UUID(as_uuid=True),
        ForeignKey("plans.id"),
        nullable=False
    )

    analysis_type = Column(String(20), nullable=False)

    income = Column(Float, nullable=False)

    expenses = Column(Float, nullable=False)

    savings = Column(Float, nullable=False)

    remaining_income = Column(Float, nullable=False)

    expense_categories = Column(JSONB, nullable=False)

    highest_spending_category = Column(String(100), nullable=False)

    insights = Column(JSONB, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    plan = relationship(
        "Plan",
        back_populates="financial_analyses"
    )
    upload_id = Column(
    UUID(as_uuid=True),
    ForeignKey("tracking_uploads.id"),
    nullable=True
    )


class GoalPlan(Base):
    __tablename__ = "goal_plans"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    plan_id = Column(
        UUID(as_uuid=True),
        ForeignKey("plans.id"),
        nullable=False,
        unique=True
    )

    goal_summary = Column(Text, nullable=False)

    estimated_timeline = Column(String(100), nullable=False)

    monthly_savings_target = Column(Float, nullable=False)

    maximum_monthly_spending = Column(Float, nullable=False)

    spending_adjustments = Column(JSONB, nullable=False)

    monthly_checklist = Column(JSONB, nullable=False)

    risk_warnings = Column(JSONB, nullable=False)

    success_indicators = Column(JSONB, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    plan = relationship(
        "Plan",
        back_populates="goal_plan"
    )


class TrackingUpload(Base):
    __tablename__ = "tracking_uploads"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    plan_id = Column(
        UUID(as_uuid=True),
        ForeignKey("plans.id"),
        nullable=False
    )

    week_number = Column(Integer, nullable=False)

    bank_statement_path = Column(Text, nullable=False)

    transaction_history_path = Column(Text, nullable=False)

    uploaded_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    plan = relationship(
        "Plan",
        back_populates="tracking_uploads"
    )

    progress_reports = relationship(
        "ProgressReport",
        back_populates="tracking_upload"
    )


class ProgressReport(Base):
    __tablename__ = "progress_reports"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    plan_id = Column(
        UUID(as_uuid=True),
        ForeignKey("plans.id"),
        nullable=False
    )

    upload_id = Column(
        UUID(as_uuid=True),
        ForeignKey("tracking_uploads.id"),
        nullable=False
    )

    analysis_id = Column(
        UUID(as_uuid=True),
        ForeignKey("financial_analyses.id"),
        nullable=False
    )

    overall_status = Column(String(50), nullable=False)

    goal_progress = Column(Float, nullable=False)

    risk_level = Column(String(50), nullable=False)

    recommendations = Column(JSONB, nullable=False)

    warnings = Column(JSONB, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    plan = relationship(
        "Plan",
        back_populates="progress_reports"
    )

    tracking_upload = relationship(
        "TrackingUpload",
        back_populates="progress_reports"
    )

    financial_analysis = relationship(
        "FinancialAnalysis"
    )