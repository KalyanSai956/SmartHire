import { supabase } from "../context/AuthContext";
const base = (import.meta.env.VITE_API_BASE_URL || "/api")
  .replace(/\/$/, "")
  .replace(/^(https?:\/\/[^/]+)$/, "$1/api");
export async function api(path, method = "GET", body, progress) {
  const {
    data: { session },
  } = await supabase.auth.getSession();
  if (!session) throw Error("Sign in again.");
  const headers = { Authorization: "Bearer " + session.access_token };
  if (body && !(body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(body);
  }
  const res = await fetch(base + path, {
    method,
    body,
    headers,
    cache: "no-store",
  });
  if (!res.ok) {
    const e = await res.json().catch(() => ({}));
    throw Error(
      typeof e.detail === "string"
        ? e.detail
        : "Request failed. Please try again.",
    );
  }
  if (path.split("?")[0].endsWith("/pdf")) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(await res.blob());
    a.download = path.endsWith("/report/pdf")
      ? "rolevellum-ats-report.pdf"
      : path.includes("original=true")
        ? "original-text.pdf"
        : "resume.pdf";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 30000);
    return;
  }
  if (!progress) return res.json();
  const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "",
    result;
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += value;
    const lines = buffer.split("\n");
    buffer = lines.pop();
    for (const line of lines) {
      if (!line.trim()) continue;
      const event = JSON.parse(line);
      if (event.error) throw Error(event.error);
      progress(event.stage || "", event.completed);
      if (!event.stage) result = event;
    }
  }
  if (!result)
    throw Error("Connection interrupted. Check history before retrying.");
  return result;
}
