from langgraph.graph import StateGraph, START, END

from graph.state import FinancialState
from graph.nodes import (
    financial_analysis_node,
    save_financial_analysis_node,
    goal_planner_node,
    save_goal_plan_node,
    index_plan_data_node,
)

builder = StateGraph(FinancialState)

builder.add_node("financial_analysis", financial_analysis_node)
builder.add_node("save_financial_analysis", save_financial_analysis_node)
builder.add_node("goal_planner", goal_planner_node)
builder.add_node("save_goal_plan", save_goal_plan_node)
builder.add_node("index_plan_data", index_plan_data_node)

builder.add_edge(START, "financial_analysis")
builder.add_edge("financial_analysis", "save_financial_analysis")
builder.add_edge("save_financial_analysis", "goal_planner")
builder.add_edge("goal_planner", "save_goal_plan")
builder.add_edge("save_goal_plan", "index_plan_data")
builder.add_edge("index_plan_data", END)

set_plan_workflow = builder.compile()