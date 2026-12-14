"""
LLM access layer.

* `ask_llm`            – plain prompt -> text (used by the original planning agents).
* `get_chat_model`     – LangChain ChatGroq instance (used by the agentic RAG graph).
* `structured_call`    – prompt -> validated Pydantic object, with a JSON fallback
                         for models / providers where tool-calling is flaky.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from typing import Type, TypeVar

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from pydantic import BaseModel, ValidationError

from core.config import settings

T = TypeVar("T", bound=BaseModel)


@lru_cache(maxsize=8)
def get_chat_model(fast: bool = False, temperature: float | None = None) -> ChatGroq:
    if not settings.groq_api_key:
        raise RuntimeError(
            "GROQ_API_KEY is not set. Copy backend/.env.example to backend/.env "
            "and add your key."
        )
    return ChatGroq(
        model=settings.fast_llm_model if fast else settings.llm_model,
        temperature=settings.llm_temperature if temperature is None else temperature,
        api_key=settings.groq_api_key,
        max_retries=2,
    )


def strip_code_fences(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def extract_json(text: str) -> str:
    """Return the first top-level JSON object found in `text`."""
    text = strip_code_fences(text)
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError(f"No JSON object found in LLM output: {text[:200]}")
    return text[start : end + 1]


def ask_llm(prompt: str, fast: bool = False) -> str:
    """Single-turn prompt used by the plan / tracking agents."""
    model = get_chat_model(fast=fast, temperature=0.3)
    response = model.invoke([HumanMessage(content=prompt)])
    return strip_code_fences(str(response.content))


def structured_call(
    schema: Type[T],
    system_prompt: str,
    user_prompt: str,
    fast: bool = True,
) -> T:
    """
    Ask the model for an object matching `schema`.

    1. Try native structured output (tool calling).
    2. Fall back to "reply with JSON" + manual validation.
    """
    model = get_chat_model(fast=fast)
    messages = [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]

    try:
        result = model.with_structured_output(schema).invoke(messages)
        if isinstance(result, schema):
            return result
        if isinstance(result, dict):
            return schema.model_validate(result)
    except Exception:  # noqa: BLE001 - fall through to JSON mode
        pass

    json_instructions = (
        "\n\nRespond with ONLY a JSON object (no markdown) that matches this JSON schema:\n"
        + json.dumps(schema.model_json_schema())
    )
    messages = [
        SystemMessage(content=system_prompt + json_instructions),
        HumanMessage(content=user_prompt),
    ]
    raw = str(model.invoke(messages).content)
    try:
        return schema.model_validate_json(extract_json(raw))
    except (ValidationError, ValueError) as exc:
        raise RuntimeError(f"Could not parse structured LLM output: {exc}") from exc


def text_call(system_prompt: str, user_prompt: str, fast: bool = False) -> str:
    model = get_chat_model(fast=fast)
    response = model.invoke(
        [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]
    )
    return str(response.content).strip()
