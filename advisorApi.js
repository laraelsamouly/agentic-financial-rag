import api, { API_BASE_URL } from "./api";

/**
 * POST to a Server-Sent-Events endpoint and call `onEvent` for every event.
 * Events: {type:"start"} | {type:"node", node, entry} | {type:"result", result} | {type:"error", message}
 */
async function streamRequest(path, body, onEvent) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

  if (!response.ok || !response.body) {
    let detail = `Request failed (${response.status})`;
    try {
      const data = await response.json();
      detail = data.detail || detail;
    } catch {
      /* not JSON */
    }
    throw new Error(detail);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    let separator;
    while ((separator = buffer.indexOf("\n\n")) !== -1) {
      const raw = buffer.slice(0, separator).trim();
      buffer = buffer.slice(separator + 2);
      if (raw.startsWith("data:")) {
        onEvent(JSON.parse(raw.slice(5).trim()));
      }
    }
  }
}

export function streamChat({ question, planId, reviewMode, chatHistory }, onEvent) {
  return streamRequest(
    "/advisor/chat/stream",
    {
      question,
      plan_id: planId || null,
      review_mode: reviewMode,
      chat_history: chatHistory,
    },
    onEvent
  );
}

export function streamResume(threadId, resume, onEvent) {
  return streamRequest(
    "/advisor/resume/stream",
    { thread_id: threadId, resume },
    onEvent
  );
}

export async function fetchPlans() {
  const { data } = await api.get("/plans");
  return data;
}

export async function rebuildKnowledgeBase(includePlans = true) {
  const { data } = await api.post("/advisor/ingest", { include_plans: includePlans });
  return data;
}
