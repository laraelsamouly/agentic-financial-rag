// Display metadata for every node in the LangGraph workflow.
export const NODE_META = {
  router: { label: "Router", icon: "🧭", group: "routing" },
  clarify: { label: "Clarify", icon: "❓", group: "hitl" },
  general_chat: { label: "General chat", icon: "💬", group: "branch" },
  out_of_scope: { label: "Out of scope", icon: "🚫", group: "branch" },
  decompose: { label: "Decompose", icon: "🧩", group: "rag" },
  retrieve: { label: "Retrieve", icon: "🔎", group: "rag" },
  grade_documents: { label: "Grade docs", icon: "📋", group: "rag" },
  rewrite_query: { label: "Rewrite query", icon: "✏️", group: "loop" },
  generate: { label: "Generate", icon: "📝", group: "rag" },
  evaluate_answer: { label: "Evaluate", icon: "⚖️", group: "loop" },
  human_review: { label: "Human review", icon: "🧑‍⚖️", group: "hitl" },
  propose_action: { label: "Propose change", icon: "🛠️", group: "action" },
  approve_action: { label: "Approve change", icon: "✅", group: "hitl" },
  apply_action: { label: "Apply change", icon: "💾", group: "action" },
  finalize: { label: "Finalize", icon: "🏁", group: "routing" },
};

// Layout of the workflow map (rows of nodes).
export const WORKFLOW_ROWS = [
  ["router", "clarify"],
  ["general_chat", "out_of_scope", "propose_action", "approve_action", "apply_action"],
  ["decompose", "retrieve", "grade_documents", "rewrite_query"],
  ["generate", "evaluate_answer", "human_review"],
  ["finalize"],
];

export const ROUTE_META = {
  knowledge_query: { label: "Knowledge query", variant: "primary", source: "Knowledge base" },
  personal_data_query: { label: "Personal data query", variant: "info", source: "Your plan data" },
  hybrid_query: { label: "Hybrid query", variant: "dark", source: "Knowledge base + your plan" },
  plan_action: { label: "Plan change (sensitive)", variant: "warning", source: "Your plan data" },
  general_chat: { label: "General chat", variant: "success", source: "No retrieval" },
  out_of_scope: { label: "Out of scope", variant: "secondary", source: "No retrieval" },
};

export const INTERRUPT_NODE = {
  clarification: "clarify",
  answer_review: "human_review",
  action_approval: "approve_action",
};

export function pct(value) {
  if (value === null || value === undefined) return "–";
  return `${Math.round(value * 100)}%`;
}

/** One-line human readable summary of a trace entry. */
export function summarizeStep(entry) {
  const d = entry.details || {};
  switch (entry.node) {
    case "router":
      return `Route → ${d.route} · source: ${d.data_source} · ${d.complexity}${
        d.needs_clarification ? " · needs clarification" : ""
      }`;
    case "clarify":
      return `Resumed by user${d.answer ? `: "${d.answer}"` : ""}${d.plan_id ? " · plan selected" : ""}`;
    case "decompose":
      return `Sub-queries: ${(d.sub_queries || []).join(" | ")}`;
    case "retrieve":
      return `Attempt ${d.attempt} · ${(d.retrieved || []).length} chunks for: ${(d.queries || []).join(" | ")}`;
    case "grade_documents":
      return `Relevant this round: ${d.relevant_this_round}/${d.graded} · total kept: ${d.relevant_total}`;
    case "rewrite_query":
      return `"${d.old_query}" → "${d.new_query}"`;
    case "generate":
      return `Attempt ${d.attempt}${d.revision ? " (revision using feedback)" : ""} · ${d.context_docs} context chunks`;
    case "evaluate_answer":
      return d.error
        ? d.error
        : `Groundedness ${pct(d.groundedness)} · relevance ${pct(d.answer_relevance)} → ${
            d.passed ? "passed" : "failed"
          }`;
    case "human_review":
      return `Reviewer decision: ${d.decision}${d.feedback ? ` — "${d.feedback}"` : ""}`;
    case "propose_action":
      return d.valid
        ? `${d.label}: ${d.current_value} → ${d.new_value}`
        : `No valid change (${d.error || "unrecognised"})`;
    case "approve_action":
      return d.approved ? "Approved by user" : `Rejected${d.comment ? `: ${d.comment}` : ""}`;
    case "apply_action":
      return d.success ? `Saved · ${d.reindexed_docs} docs re-indexed` : `Failed: ${d.error}`;
    case "general_chat":
    case "out_of_scope":
      return "Answered without retrieval";
    case "finalize":
      return "Answer delivered";
    default:
      return "";
  }
}
