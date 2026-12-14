import { useState } from "react";
import { Alert, Badge, Button, Form, Table } from "react-bootstrap";
import { pct } from "./nodeMeta";

function ClarificationForm({ payload, plans, disabled, onSubmit }) {
  const [answer, setAnswer] = useState("");
  const [planId, setPlanId] = useState("");
  const planOptions = payload.plans && payload.plans.length ? payload.plans : plans;

  return (
    <>
      <p className="mb-2">{payload.question}</p>
      {payload.needs_plan && (
        <Form.Select
          className="mb-2"
          value={planId}
          onChange={(e) => setPlanId(e.target.value)}
        >
          <option value="">Select a plan…</option>
          {planOptions.map((p) => (
            <option key={p.id} value={p.id}>
              {p.goal} (target {p.target_amount})
            </option>
          ))}
        </Form.Select>
      )}
      <Form.Control
        className="mb-2"
        placeholder="Your answer / extra details (optional if you selected a plan)"
        value={answer}
        onChange={(e) => setAnswer(e.target.value)}
      />
      <Button
        disabled={disabled || (payload.needs_plan ? !planId : !answer.trim())}
        onClick={() => onSubmit({ answer, plan_id: planId || null })}
      >
        ▶ Continue
      </Button>
    </>
  );
}

function AnswerReviewForm({ payload, disabled, onSubmit }) {
  const [mode, setMode] = useState("view"); // view | edit | reject
  const [edited, setEdited] = useState(payload.answer);
  const [feedback, setFeedback] = useState("");
  const ev = payload.evaluation || {};

  return (
    <>
      <div className="small mb-2">
        {payload.reason}{" "}
        <Badge bg={payload.quality_passed ? "success" : "danger"}>
          groundedness {pct(ev.groundedness)} · relevance {pct(ev.answer_relevance)}
        </Badge>{" "}
        <Badge bg="light" text="dark" className="border">
          {payload.retrieval_attempts} retrievals · {payload.generation_attempts} generations
        </Badge>
      </div>

      {mode === "edit" ? (
        <Form.Control
          as="textarea"
          rows={8}
          className="mb-2"
          value={edited}
          onChange={(e) => setEdited(e.target.value)}
        />
      ) : (
        <div className="draft-answer mb-2">{payload.answer}</div>
      )}

      {ev.unsupported_claims && ev.unsupported_claims.length > 0 && (
        <Alert variant="danger" className="small py-2">
          <strong>Unsupported claims:</strong> {ev.unsupported_claims.join("; ")}
        </Alert>
      )}

      {payload.sources && payload.sources.length > 0 && (
        <div className="small text-muted mb-2">
          Sources:{" "}
          {payload.sources.map((s) => `[${s.tag}] ${s.title}`).join(" · ")}
        </div>
      )}

      {mode === "reject" && (
        <Form.Control
          as="textarea"
          rows={2}
          className="mb-2"
          placeholder="What should be improved?"
          value={feedback}
          onChange={(e) => setFeedback(e.target.value)}
        />
      )}

      <div className="d-flex flex-wrap gap-2">
        {mode === "view" && (
          <>
            <Button variant="success" disabled={disabled} onClick={() => onSubmit({ action: "approve" })}>
              ✔ Approve
            </Button>
            <Button variant="outline-primary" disabled={disabled} onClick={() => setMode("edit")}>
              ✏️ Edit
            </Button>
            <Button variant="outline-danger" disabled={disabled} onClick={() => setMode("reject")}>
              ✖ Reject & regenerate
            </Button>
          </>
        )}
        {mode === "edit" && (
          <>
            <Button
              disabled={disabled || !edited.trim()}
              onClick={() => onSubmit({ action: "edit", edited_answer: edited })}
            >
              Save edited answer
            </Button>
            <Button variant="link" onClick={() => setMode("view")}>Cancel</Button>
          </>
        )}
        {mode === "reject" && (
          <>
            <Button
              variant="danger"
              disabled={disabled || !feedback.trim()}
              onClick={() => onSubmit({ action: "reject", feedback })}
            >
              Send feedback
            </Button>
            <Button variant="link" onClick={() => setMode("view")}>Cancel</Button>
          </>
        )}
      </div>
    </>
  );
}

function ActionApprovalForm({ payload, disabled, onSubmit }) {
  const action = payload.action || {};
  const [override, setOverride] = useState("");

  return (
    <>
      <p className="mb-2">
        The assistant wants to <strong>modify your saved plan</strong>
        {action.plan_goal ? ` "${action.plan_goal}"` : ""}. Nothing changes unless you approve.
      </p>
      <Table size="sm" bordered className="bg-white mb-2">
        <tbody>
          <tr>
            <th>Field</th>
            <td>{action.label}</td>
          </tr>
          <tr>
            <th>Current value</th>
            <td>{String(action.current_value ?? "–")}</td>
          </tr>
          <tr>
            <th>Proposed value</th>
            <td>
              <strong>{String(action.new_value)}</strong>
            </td>
          </tr>
          {action.rationale && (
            <tr>
              <th>Reason</th>
              <td>{action.rationale}</td>
            </tr>
          )}
        </tbody>
      </Table>
      <Form.Control
        className="mb-2"
        placeholder={`Optional: use a different value (${action.kind === "date" ? "YYYY-MM-DD" : "number"})`}
        value={override}
        onChange={(e) => setOverride(e.target.value)}
      />
      <div className="d-flex gap-2">
        <Button
          variant="success"
          disabled={disabled}
          onClick={() => onSubmit({ approved: true, new_value: override || null })}
        >
          ✔ Approve change
        </Button>
        <Button
          variant="outline-danger"
          disabled={disabled}
          onClick={() => onSubmit({ approved: false, comment: "Rejected by user" })}
        >
          ✖ Reject
        </Button>
      </div>
    </>
  );
}

const TITLES = {
  clarification: "Clarification needed before retrieval",
  answer_review: "Review the answer before it is delivered",
  action_approval: "Approve a sensitive plan change",
};

export default function HitlPanel({ payload, plans, disabled, onResume }) {
  if (!payload) return null;

  return (
    <div className="hitl-panel">
      <div className="hitl-title">
        ⏸ Graph paused (human-in-the-loop) — {TITLES[payload.type] || payload.type}
      </div>
      {payload.type === "clarification" && (
        <ClarificationForm payload={payload} plans={plans} disabled={disabled} onSubmit={onResume} />
      )}
      {payload.type === "answer_review" && (
        <AnswerReviewForm payload={payload} disabled={disabled} onSubmit={onResume} />
      )}
      {payload.type === "action_approval" && (
        <ActionApprovalForm payload={payload} disabled={disabled} onSubmit={onResume} />
      )}
    </div>
  );
}
