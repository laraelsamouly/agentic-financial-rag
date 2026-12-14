import { Badge } from "react-bootstrap";
import { ROUTE_META, pct } from "./nodeMeta";

export default function RunSummary({ run }) {
  if (!run) return null;
  const route = ROUTE_META[run.route] || { label: run.route, variant: "secondary", source: "" };
  const ev = run.evaluation || {};

  const statusBadge =
    run.status === "interrupted" ? (
      <Badge bg="warning" text="dark">⏸ Paused – waiting for you</Badge>
    ) : run.status === "completed" ? (
      <Badge bg="success">✔ Completed</Badge>
    ) : (
      <Badge bg="secondary">{run.status}</Badge>
    );

  return (
    <div className="run-summary">
      <div className="d-flex flex-wrap gap-2 align-items-center mb-2">
        {statusBadge}
        <Badge bg={route.variant} text={route.variant === "warning" ? "dark" : undefined}>
          {route.label}
        </Badge>
        <Badge bg="light" text="dark" className="border">
          Source: {route.source}
        </Badge>
        {run.complexity && (
          <Badge bg="light" text="dark" className="border">
            {run.complexity}
          </Badge>
        )}
      </div>
      {run.route_reason && <div className="small text-muted mb-2">{run.route_reason}</div>}
      <div className="metric-grid">
        <div>
          <span>Retrievals</span>
          <strong>{run.retrieval_attempts}</strong>
        </div>
        <div>
          <span>Generations</span>
          <strong>{run.generation_attempts}</strong>
        </div>
        <div>
          <span>Groundedness</span>
          <strong>{pct(ev.groundedness)}</strong>
        </div>
        <div>
          <span>Relevance</span>
          <strong>{pct(ev.answer_relevance)}</strong>
        </div>
        <div>
          <span>Latency</span>
          <strong>
            {run.latency_ms ? `${(run.latency_ms / 1000).toFixed(1)}s` : "–"}
          </strong>
        </div>
      </div>
      {run.query_history && run.query_history.length > 1 && (
        <div className="small mt-2">
          <strong>Query refinements:</strong>
          <ol className="mb-0 ps-3">
            {run.query_history.map((q, i) => (
              <li key={i}>{q}</li>
            ))}
          </ol>
        </div>
      )}
    </div>
  );
}
