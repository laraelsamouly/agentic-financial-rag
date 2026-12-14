import { NODE_META, WORKFLOW_ROWS } from "./nodeMeta";

/**
 * Static map of the LangGraph workflow. Visited nodes are highlighted,
 * the node that is currently running pulses, and a paused HITL node is orange.
 */
export default function WorkflowMap({ trace, runningNode, pausedNode }) {
  const counts = {};
  (trace || []).forEach((t) => {
    counts[t.node] = (counts[t.node] || 0) + 1;
  });

  const stateClass = (node) => {
    if (node === pausedNode) return "wf-node paused";
    if (node === runningNode) return "wf-node running";
    if (counts[node]) return "wf-node visited";
    return "wf-node";
  };

  return (
    <div className="workflow-map">
      {WORKFLOW_ROWS.map((row, i) => (
        <div className="wf-row" key={i}>
          {row.map((node) => (
            <div
              key={node}
              className={`${stateClass(node)} group-${NODE_META[node].group}`}
              title={node}
            >
              <span className="me-1">{NODE_META[node].icon}</span>
              {NODE_META[node].label}
              {counts[node] > 1 && <span className="wf-count">×{counts[node]}</span>}
            </div>
          ))}
        </div>
      ))}
      <div className="wf-legend small text-muted mt-2">
        <span className="legend-dot visited" /> visited
        <span className="legend-dot running ms-3" /> running
        <span className="legend-dot paused ms-3" /> paused for human
        <span className="ms-3">×n = loop iterations</span>
      </div>
    </div>
  );
}
