// SSE client over a POST request.
//
// EventSource only supports GET, so we POST the research request and parse the
// Server-Sent Events stream manually from the fetch body reader. Each event is
// dispatched to the caller's onEvent({ event, data }) callback.

// In dev, VITE_API_BASE is empty and requests go through Vite's proxy to :8000.
// In production (Vercel), set VITE_API_BASE to the Render backend URL.
const API_BASE = import.meta.env.VITE_API_BASE ?? "";

export async function streamResearch({ goal, output_format, audience }, onEvent, signal) {
  const res = await fetch(`${API_BASE}/api/research`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ goal, output_format, audience }),
    signal,
  });

  if (!res.ok || !res.body) {
    const text = await res.text().catch(() => "");
    throw new Error(`Request failed (${res.status}): ${text || res.statusText}`);
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    // Normalize CRLF -> LF so servers using \r\n line endings (sse-starlette)
    // parse the same as plain \n. Frames are separated by a blank line.
    buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, "\n");

    let sep;
    while ((sep = buffer.indexOf("\n\n")) !== -1) {
      const frame = buffer.slice(0, sep);
      buffer = buffer.slice(sep + 2);
      const parsed = parseFrame(frame);
      if (parsed) onEvent(parsed);
    }
  }

  // Flush any trailing frame that didn't end with a blank line.
  const tail = parseFrame(buffer);
  if (tail) onEvent(tail);
}

function parseFrame(frame) {
  let event = "message";
  const dataLines = [];
  for (const line of frame.split("\n")) {
    // Lines beginning with ":" are SSE comments (e.g. keepalive pings) — skip.
    if (line.startsWith(":")) continue;
    if (line.startsWith("event:")) event = line.slice(6).trim();
    else if (line.startsWith("data:")) dataLines.push(line.slice(5).trim());
  }
  if (dataLines.length === 0) return null;
  let data = {};
  try {
    data = JSON.parse(dataLines.join("\n"));
  } catch {
    data = { raw: dataLines.join("\n") };
  }
  return { event, data };
}
