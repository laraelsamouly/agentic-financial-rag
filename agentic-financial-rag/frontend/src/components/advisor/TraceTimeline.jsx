import { useState } from "react";
import { Badge } from "react-bootstrap";
import { NODE_META, summarizeStep } from "./nodeMeta";

function StepDetails({ entry }) {
  const d = entry.details || {};

  if (entry.node === "retrieve" && d.retrieved) {
    return (
      <ul className="small mb-0 ps-3">
        {d.retrieved.map((doc, i) => (
          <li key={i}>
            {doc.title}{" "}
            <span className="text-muted">
              ({doc.source_type === "user_data" ? "your data" : "knowledge base"}, sim {doc.score})
            </span>
          </li>
        ))}
      </ul>
    );
  }

  if (entry.node === "grade_documents" && d.grades) {
    return (
      <div className="small">
        <ul className="mb-1 ps-3">
          {d.grades.map((g, i) => (
            <li key={i}>
              {g.relevant ? "✅" : "❌"} {g.title} <span className="text-muted">({g.score})</span>
            </li>
          ))}
        </ul>
        {d.missing_information && (
          <div className="text-muted">Missing: {d.missing_information}</div>
        )}
      </div>
    );
  }

  if (entry.node === "router") {
    return <div className="small text-muted">Reasoning: {d.reasoning} ({d.method})</div>;
  }

  if (entry.node === "rewrite_query" || entry.node === "evaluate_answer") {
    const text = entry.node === "rewrite_query" ? d.reasoning : d.feedback;
    return text ? <div className="small text-muted">{text}</div> : null;
  }

  return null;
}

export default function TraceTimeline({ trace }) {
  const [open, setOpen] = useState({});

  if (!trace || trace.length === 0) {
    return <div className="text-muted small">Ask a question to see the agent's steps.</div>;
  }

  return (
    <ol className="trace-timeline">
      {trace.map((entry, i) => {
        const meta = NODE_META[entry.node] || { label: entry.node, icon: "•", group: "" };
        const isHitl = entry.details && entry.details.hitl;
        const isLoop = meta.group === "loop";
        return (
          <li
            key={i}
            className={`trace-step group-${meta.group}`}
            onClick={() => setOpen({ ...open, [i]: !open[i] })}
          >
            <div className="d-flex justify-content-between align-items-start">
              <div>
                <strong>
                  {meta.icon} {meta.label}
                </strong>{" "}
                {isHitl && <Badge bg="warning" text="dark">HITL resumed</Badge>}{" "}
                {isLoop && <Badge bg="danger">self-correction</Badge>}
                <div className="small">{summarizeStep(entry)}</div>
              </div>
              <span className="small text-muted text-nowrap ms-2">
                {entry.duration_ms >= 1000
                  ? `${(entry.duration_ms / 1000).toFixed(1)}s`
                  : `${Math.round(entry.duration_ms)}ms`}
              </span>
            </div>
            {open[i] && <StepDetails entry={entry} />}
          </li>
        );
      })}
    </ol>
  );
}
