"""Pydantic schemas for structured LLM outputs used by the graph nodes."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class RouteDecision(BaseModel):
    route: Literal[
        "knowledge_query",
        "personal_data_query",
        "hybrid_query",
        "plan_action",
        "general_chat",
        "out_of_scope",
    ] = Field(description="Which path the request should take.")
    data_source: Literal["knowledge_base", "user_data", "both", "none"] = Field(
        description="Which data source is needed to answer."
    )
    complexity: Literal["simple", "complex"] = Field(
        description="complex = multi-part question that should be decomposed."
    )
    needs_clarification: bool = Field(
        description="True only if the request is too ambiguous to answer well."
    )
    clarification_question: str = Field(
        default="", description="Question to ask the user if clarification is needed."
    )
    reasoning: str = Field(description="One-sentence justification of the routing.")


class SubQueries(BaseModel):
    queries: list[str] = Field(description="2-3 focused search queries.")


class DocGrade(BaseModel):
    index: int = Field(description="Index of the document in the list (starting at 0).")
    relevant: bool
    score: float = Field(ge=0, le=1, description="Relevance score between 0 and 1.")
    reason: str = ""


class DocGrades(BaseModel):
    grades: list[DocGrade]
    missing_information: str = Field(
        default="", description="What information is still missing to answer the question."
    )


class RewrittenQuery(BaseModel):
    query: str
    reasoning: str = ""


class AnswerEvaluation(BaseModel):
    groundedness: float = Field(
        ge=0, le=1, description="Share of the answer's claims supported by the context."
    )
    answer_relevance: float = Field(
        ge=0, le=1, description="How completely the answer addresses the question."
    )
    unsupported_claims: list[str] = Field(default_factory=list)
    missing_aspects: list[str] = Field(default_factory=list)
    feedback: str = Field(default="", description="Concrete instructions to improve the answer.")


ActionType = Literal[
    "update_monthly_savings_target",
    "update_max_monthly_spending",
    "update_target_amount",
    "update_deadline",
    "update_monthly_income",
    "none",
]


class ActionProposal(BaseModel):
    action_type: ActionType
    new_value: str = Field(
        description="New value. Numbers without currency symbols; dates as YYYY-MM-DD."
    )
    rationale: str = ""
