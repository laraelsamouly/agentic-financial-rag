"""
Turns a user's structured plan data (Postgres) into text documents and indexes
them in the `user_financial_data` collection, tagged with `plan_id`.

Called automatically after a plan is created, after each weekly tracking upload
and after an approved plan change, so the advisor always retrieves fresh data.
"""

from __future__ import annotations

import os

import pandas as pd
from langchain_core.documents import Document

from database.database import SessionLocal
from database.repositories import (
    FinancialAnalysisRepository,
    GoalPlanRepository,
    PlanRepository,
    ProgressReportRepository,
    TrackingUploadRepository,
)
from rag.vectorstore import get_user_store


def _money(value) -> str:
    try:
        return f"{float(value):,.2f}"
    except (TypeError, ValueError):
        return str(value)


def _bullets(items) -> str:
    return "\n".join(f"- {item}" for item in (items or [])) or "- (none)"


def _categories(categories: dict | None) -> str:
    if not categories:
        return "- (none)"
    rows = sorted(categories.items(), key=lambda kv: -float(kv[1] or 0))
    return "\n".join(f"- {k}: {_money(v)}" for k, v in rows if float(v or 0) > 0)


def _transactions_doc(path: str, plan_id: str, label: str) -> Document | None:
    if not path or not os.path.exists(path):
        return None
    try:
        df = pd.read_csv(path)
    except Exception:  # noqa: BLE001
        return None
    if df.empty:
        return None

    lines = [f"Transaction history ({label}) for plan {plan_id}:"]
    for row in df.head(80).to_dict(orient="records"):
        lines.append(" | ".join(f"{k}: {v}" for k, v in row.items()))
    if {"Category", "Amount"}.issubset(df.columns):
        totals = df.groupby("Category")["Amount"].sum().sort_values(ascending=False)
        lines.append("\nTotals by category:")
        lines += [f"- {cat}: {_money(val)}" for cat, val in totals.items()]

    return Document(
        page_content="\n".join(lines),
        metadata={"plan_id": plan_id, "doc_type": "transactions", "title": f"Transactions ({label})"},
    )


def build_plan_documents(plan_id: str) -> list[Document]:
    db = SessionLocal()
    try:
        plan = PlanRepository.get_by_id(db, plan_id)
        if plan is None:
            return []

        pid = str(plan.id)
        docs: list[Document] = []

        docs.append(
            Document(
                page_content=(
                    f"Financial plan overview (plan {pid})\n"
                    f"Goal: {plan.goal}\n"
                    f"Target amount: {_money(plan.target_amount)}\n"
                    f"Deadline: {plan.deadline:%Y-%m-%d}\n"
                    f"Monthly income: {_money(plan.monthly_income)}\n"
                    f"Plan created: {plan.created_at:%Y-%m-%d}"
                ),
                metadata={"plan_id": pid, "doc_type": "plan", "title": "Plan overview"},
            )
        )

        goal_plan = GoalPlanRepository.get_by_plan_id(db, pid)
        if goal_plan:
            docs.append(
                Document(
                    page_content=(
                        f"Goal plan for '{plan.goal}' (plan {pid})\n"
                        f"Summary: {goal_plan.goal_summary}\n"
                        f"Estimated timeline: {goal_plan.estimated_timeline}\n"
                        f"Monthly savings target: {_money(goal_plan.monthly_savings_target)}\n"
                        f"Maximum monthly spending: {_money(goal_plan.maximum_monthly_spending)}\n"
                        f"Spending adjustments:\n{_bullets(goal_plan.spending_adjustments)}\n"
                        f"Monthly checklist:\n{_bullets(goal_plan.monthly_checklist)}\n"
                        f"Risk warnings:\n{_bullets(goal_plan.risk_warnings)}\n"
                        f"Success indicators:\n{_bullets(goal_plan.success_indicators)}"
                    ),
                    metadata={"plan_id": pid, "doc_type": "goal_plan", "title": "Goal plan"},
                )
            )

        uploads = {str(u.id): u for u in TrackingUploadRepository.get_by_plan_id(db, pid)}

        for analysis in FinancialAnalysisRepository.get_by_plan_id(db, pid):
            if analysis.analysis_type == "initial":
                label = "Initial (baseline) monthly financial analysis"
            else:
                upload = uploads.get(str(analysis.upload_id)) if analysis.upload_id else None
                week = upload.week_number if upload else "?"
                label = f"Week {week} financial analysis (one week of data)"
            docs.append(
                Document(
                    page_content=(
                        f"{label} (plan {pid})\n"
                        f"Income: {_money(analysis.income)}\n"
                        f"Expenses: {_money(analysis.expenses)}\n"
                        f"Savings: {_money(analysis.savings)}\n"
                        f"Remaining income: {_money(analysis.remaining_income)}\n"
                        f"Highest spending category: {analysis.highest_spending_category}\n"
                        f"Expenses by category:\n{_categories(analysis.expense_categories)}\n"
                        f"Insights:\n{_bullets(analysis.insights)}"
                    ),
                    metadata={"plan_id": pid, "doc_type": "financial_analysis", "title": label},
                )
            )

        for report in ProgressReportRepository.get_by_plan_id(db, pid):
            upload = uploads.get(str(report.upload_id))
            week = upload.week_number if upload else "?"
            docs.append(
                Document(
                    page_content=(
                        f"Week {week} progress report (plan {pid})\n"
                        f"Overall status: {report.overall_status}\n"
                        f"Cumulative goal progress: {report.goal_progress:.1f}%\n"
                        f"Risk level: {report.risk_level}\n"
                        f"Recommendations:\n{_bullets(report.recommendations)}\n"
                        f"Warnings:\n{_bullets(report.warnings)}"
                    ),
                    metadata={
                        "plan_id": pid,
                        "doc_type": "progress_report",
                        "title": f"Week {week} progress report",
                    },
                )
            )

        tx = _transactions_doc(plan.transaction_history_path, pid, "initial month")
        if tx:
            docs.append(tx)
        for upload in uploads.values():
            tx = _transactions_doc(
                upload.transaction_history_path, pid, f"week {upload.week_number}"
            )
            if tx:
                docs.append(tx)

        for i, doc in enumerate(docs):
            doc.metadata["source"] = f"plan:{pid}:{doc.metadata['doc_type']}:{i}"
        return docs
    finally:
        db.close()


def index_plan(plan_id: str) -> int:
    """Replace every indexed document for `plan_id` with fresh ones."""
    store = get_user_store()
    pid = str(plan_id)

    existing = store.get(where={"plan_id": pid})["ids"]
    if existing:
        store.delete(ids=existing)

    docs = build_plan_documents(pid)
    if docs:
        store.add_documents(docs, ids=[d.metadata["source"] for d in docs])
    return len(docs)


def safe_index_plan(plan_id: str) -> int:
    """Indexing must never break plan creation / tracking requests."""
    try:
        return index_plan(plan_id)
    except Exception as exc:  # noqa: BLE001
        print(f"[user_data_indexer] could not index plan {plan_id}: {exc}")
        return 0


def index_all_plans() -> int:
    db = SessionLocal()
    try:
        plan_ids = [str(p.id) for p in PlanRepository.get_all(db)]
    finally:
        db.close()
    for pid in plan_ids:
        index_plan(pid)
    return len(plan_ids)
