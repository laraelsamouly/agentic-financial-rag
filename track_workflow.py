from langgraph.graph import StateGraph, START, END

from graph.state import FinancialState
from graph.nodes import index_plan_data_node
from graph.track_nodes import (
    load_plan_node,
    load_financial_analysis_node,
    load_goal_plan_node,
    financial_analysis_node,
    save_tracking_financial_analysis_node,
    track_progress_node,
    save_progress_report_node,
)

builder = StateGraph(FinancialState)

builder.add_node("load_plan", load_plan_node)
builder.add_node("load_financial_analysis", load_financial_analysis_node)
builder.add_node("load_goal_plan", load_goal_plan_node)
builder.add_node("financial_analysis", financial_analysis_node)
builder.add_node(
    "save_tracking_financial_analysis",
    save_tracking_financial_analysis_node,
)
builder.add_node("track_progress", track_progress_node)
builder.add_node("save_progress_report", save_progress_report_node)
builder.add_node("index_plan_data", index_plan_data_node)

builder.add_edge(START, "load_plan")
builder.add_edge("load_plan", "load_financial_analysis")
builder.add_edge("load_financial_analysis", "load_goal_plan")
builder.add_edge("load_goal_plan", "financial_analysis")
builder.add_edge(
    "financial_analysis",
    "save_tracking_financial_analysis",
)
builder.add_edge(
    "save_tracking_financial_analysis",
    "track_progress",
)
builder.add_edge(
    "track_progress",
    "save_progress_report",
)
builder.add_edge("save_progress_report", "index_plan_data")
builder.add_edge("index_plan_data", END)

track_workflow = builder.compile()