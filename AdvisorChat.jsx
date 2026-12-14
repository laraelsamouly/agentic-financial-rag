import { useEffect, useRef, useState } from "react";
import {
  Alert,
  Badge,
  Button,
  Card,
  Col,
  Container,
  Form,
  Row,
  Spinner,
} from "react-bootstrap";

import HitlPanel from "../components/advisor/HitlPanel";
import RunSummary from "../components/advisor/RunSummary";
import TraceTimeline from "../components/advisor/TraceTimeline";
import WorkflowMap from "../components/advisor/WorkflowMap";
import { INTERRUPT_NODE, ROUTE_META } from "../components/advisor/nodeMeta";
import {
  fetchPlans,
  rebuildKnowledgeBase,
  streamChat,
  streamResume,
} from "../services/advisorApi";
import "../components/advisor/advisor.css";

const SAMPLE_QUERIES = [
  { label: "Knowledge (RAG)", text: "What is the 50/30/20 budgeting rule?" },
  { label: "Knowledge (RAG)", text: "Should I pay off debt with the avalanche or snowball method?" },
  { label: "Personal data", text: "How much did I spend on food in my baseline analysis?" },
  {
    label: "Hybrid / complex",
    text: "Based on my spending, how can I reach my goal faster, and how big should my emergency fund be?",
  },
  { label: "Plan change (HITL)", text: "Change my monthly savings target to 1500" },
  { label: "Clarification (HITL)", text: "help me with money" },
  { label: "General chat", text: "Hi! What can you help me with?" },
  { label: "Out of scope", text: "Write me a Python function that sorts a list" },
];

const REVIEW_MODES = [
  { value: "auto", label: "Auto – review only if quality checks fail" },
  { value: "always", label: "Always – approve every answer" },
  { value: "off", label: "Off – no answer review" },
];

export default function AdvisorChat() {
  const [plans, setPlans] = useState([]);
  const [planId, setPlanId] = useState("");
  const [reviewMode, setReviewMode] = useState("auto");

  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]);
  const [run, setRun] = useState(null);
  const [liveTrace, setLiveTrace] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");

  const bottomRef = useRef(null);

  useEffect(() => {
    fetchPlans()
      .then(setPlans)
      .catch(() => setPlans([]));
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, run, liveTrace.length]);

  const handleEvent = (evt) => {
    if (evt.type === "node") {
      setLiveTrace((prev) => [...prev, evt.entry]);
    } else if (evt.type === "result") {
      const result = evt.result;
      setRun(result);
      setLiveTrace(result.trace || []);
      if (result.plan_id && !planId) setPlanId(result.plan_id);
      if (result.status === "completed") {
        setMessages((prev) => [
          ...prev,
          { role: "assistant", content: result.final_answer, run: result },
        ]);
      }
    } else if (evt.type === "error") {
      setError(evt.message);
    }
  };

  const ask = async (text) => {
    const q = (text ?? question).trim();
    if (!q || busy) return;

    const history = messages
      .slice(-6)
      .map((m) => ({ role: m.role, content: m.content }));

    setMessages((prev) => [...prev, { role: "user", content: q }]);
    setQuestion("");
    setRun(null);
    setLiveTrace([]);
    setError("");
    setBusy(true);
    try {
      await streamChat(
        { question: q, planId, reviewMode, chatHistory: history },
        handleEvent
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const resume = async (value) => {
    if (!run) return;
    setError("");
    setBusy(true);
    try {
      await streamResume(run.thread_id, value, handleEvent);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const rebuild = async () => {
    setInfo("Rebuilding vector store…");
    try {
      const res = await rebuildKnowledgeBase(true);
      setInfo(
        `Indexed ${res.knowledge_base_chunks} knowledge-base chunks and ${res.plans_indexed ?? 0} plans.`
      );
    } catch (err) {
      setInfo(`Rebuild failed: ${err.message}`);
    }
  };

  const paused = run && run.status === "interrupted";
  const pausedNode = paused ? INTERRUPT_NODE[run.interrupt?.type] : null;
  const runningNode = busy && liveTrace.length ? liveTrace[liveTrace.length - 1].node : null;

  return (
    <Container fluid className="advisor-page py-4 px-lg-5">
      <Row className="mb-3 align-items-end g-2">
        <Col lg={5}>
          <h2 className="mb-0">🤖 Agentic Financial Advisor</h2>
          <div className="text-muted small">
            LangGraph agent with conditional routing, self-correcting retrieval and human-in-the-loop checkpoints.
          </div>
        </Col>
        <Col md={4} lg={3}>
          <Form.Label className="small mb-1">Plan (scopes your personal data)</Form.Label>
          <Form.Select value={planId} onChange={(e) => setPlanId(e.target.value)}>
            <option value="">No plan – general knowledge only</option>
            {plans.map((p) => (
              <option key={p.id} value={p.id}>
                {p.goal} (target {p.target_amount})
              </option>
            ))}
          </Form.Select>
        </Col>
        <Col md={5} lg={3}>
          <Form.Label className="small mb-1">Answer review (HITL)</Form.Label>
          <Form.Select value={reviewMode} onChange={(e) => setReviewMode(e.target.value)}>
            {REVIEW_MODES.map((m) => (
              <option key={m.value} value={m.value}>
                {m.label}
              </option>
            ))}
          </Form.Select>
        </Col>
        <Col md={3} lg={1}>
          <Button variant="outline-secondary" size="sm" className="w-100" onClick={rebuild}>
            Re-index
          </Button>
        </Col>
      </Row>

      {info && (
        <Alert variant="info" dismissible onClose={() => setInfo("")} className="py-2 small">
          {info}
        </Alert>
      )}

      <Row className="g-4">
        {/* ---------------- Conversation ---------------- */}
        <Col lg={7}>
          <Card className="shadow-sm chat-card">
            <Card.Body className="chat-body">
              {messages.length === 0 && (
                <div className="text-center text-muted my-4">
                  <p>Try a sample query — each one exercises a different branch of the graph:</p>
                  <div className="d-flex flex-wrap gap-2 justify-content-center">
                    {SAMPLE_QUERIES.map((s) => (
                      <Button
                        key={s.text}
                        size="sm"
                        variant="outline-primary"
                        onClick={() => ask(s.text)}
                        title={s.text}
                      >
                        <Badge bg="primary" className="me-1">{s.label}</Badge>
                        {s.text.length > 42 ? `${s.text.slice(0, 42)}…` : s.text}
                      </Button>
                    ))}
                  </div>
                </div>
              )}

              {messages.map((m, i) => (
                <div key={i} className={`bubble-row ${m.role}`}>
                  <div className={`bubble ${m.role}`}>
                    {m.role === "assistant" && m.run && (
                      <div className="mb-1">
                        <Badge
                          bg={ROUTE_META[m.run.route]?.variant || "secondary"}
                          text={m.run.route === "plan_action" ? "dark" : undefined}
                        >
                          {ROUTE_META[m.run.route]?.label || m.run.route}
                        </Badge>
                        {m.run.review_decision && (
                          <Badge bg="warning" text="dark" className="ms-1">
                            reviewer: {m.run.review_decision}
                          </Badge>
                        )}
                      </div>
                    )}
                    <div className="bubble-text">{m.content}</div>
                    {m.run && m.run.sources && m.run.sources.length > 0 && (
                      <div className="sources small mt-2">
                        {m.run.sources.map((s) => (
                          <span key={s.tag} className="source-chip" title={s.source}>
                            [{s.tag}] {s.title}
                            {s.source_type === "user_data" ? " · your data" : ""}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              ))}

              {paused && (
                <HitlPanel
                  key={`${run.thread_id}-${run.trace.length}`}
                  payload={run.interrupt}
                  plans={plans}
                  disabled={busy}
                  onResume={resume}
                />
              )}

              {busy && (
                <div className="text-muted small my-2">
                  <Spinner size="sm" animation="border" className="me-2" />
                  Agent working… {runningNode ? `(last step: ${runningNode})` : ""}
                </div>
              )}

              {error && <Alert variant="danger" className="mt-2">{error}</Alert>}
              <div ref={bottomRef} />
            </Card.Body>

            <Card.Footer className="bg-white">
              <Form
                onSubmit={(e) => {
                  e.preventDefault();
                  ask();
                }}
                className="d-flex gap-2"
              >
                <Form.Control
                  placeholder={
                    paused
                      ? "Answer the paused step above first…"
                      : "Ask about budgeting, saving, debt, or your plan…"
                  }
                  value={question}
                  disabled={busy || paused}
                  onChange={(e) => setQuestion(e.target.value)}
                />
                <Button type="submit" disabled={busy || paused || !question.trim()}>
                  Send
                </Button>
              </Form>
            </Card.Footer>
          </Card>
        </Col>

        {/* ---------------- Agent internals ---------------- */}
        <Col lg={5}>
          <Card className="shadow-sm mb-3">
            <Card.Header className="bg-white fw-semibold">Workflow</Card.Header>
            <Card.Body>
              <WorkflowMap trace={liveTrace} runningNode={runningNode} pausedNode={pausedNode} />
            </Card.Body>
          </Card>

          {run && (
            <Card className="shadow-sm mb-3">
              <Card.Header className="bg-white fw-semibold">Routing & quality</Card.Header>
              <Card.Body>
                <RunSummary run={run} />
              </Card.Body>
            </Card>
          )}

          <Card className="shadow-sm">
            <Card.Header className="bg-white fw-semibold">
              Execution trace <span className="text-muted small">(click a step for details)</span>
            </Card.Header>
            <Card.Body className="trace-body">
              <TraceTimeline trace={liveTrace} />
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </Container>
  );
}
