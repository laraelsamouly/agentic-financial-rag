# How the AI Financial Planner Works (Methodology)

This document describes how the application analyses finances, builds plans, and evaluates progress, so that answers about the application's numbers can be explained.

## Creating a Plan
When a user creates a plan, they provide a goal, a target amount, a deadline, their monthly income, a bank statement CSV (Date, Description, Debit, Credit, Balance) and a transaction history CSV (Date, Description, Category, Amount).
1. The **Financial Analysis Agent** computes income, expenses, savings, remaining income (income − expenses), totals per category, the highest spending category and three insights. Savings transfers are counted as savings, not expenses.
2. The **Goal Planner Agent** produces a goal summary, estimated timeline, monthly savings target, maximum monthly spending, spending adjustments, a monthly checklist, risk warnings and success indicators.

## Weekly Tracking
Each week the user uploads that week's statement and transactions. The week's data is analysed as **one week only**: weekly values are never presented as monthly values, and the absence of a salary credit during a week does not mean income is zero.

## Goal Progress
Goal progress is **cumulative**:
Goal progress (%) = (previous accumulated savings + this week's savings) ÷ target amount × 100.
A week without savings does not reset progress to zero; progress only decreases if savings are withdrawn.

## Status and Risk Labels
- Overall status is one of: **On Track**, **Slightly Behind**, **Behind Schedule**, **At Risk**.
- Risk level is one of: **Low**, **Medium**, **High**.
Status compares weekly savings and spending with the original analysis and goal plan; risk reflects how likely the user is to reach the target by the deadline.

## The Agentic Advisor
The Advisor chat answers questions using two knowledge sources: this general personal-finance knowledge base and the user's own plan data (analyses, goal plan and weekly reports). Answers cite their sources. Changes to a plan (for example, a new monthly savings target or deadline) are only applied after the user explicitly approves them.

## Limitations
The application relies on the accuracy of uploaded CSV files, does not connect to banks directly, and provides educational guidance rather than licensed financial advice.
