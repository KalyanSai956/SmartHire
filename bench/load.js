import http from "k6/http";
import { Trend, Rate, Counter } from "k6/metrics";
const doc = open("./synthetic.docx", "b");
const time = new Trend("run_ms", true),
  errors = new Rate("run_error"),
  successes = new Counter("completed");
export const options = {
  vus: Number(__ENV.USERS),
  duration: "15s",
  summaryTrendStats: ["med", "p(95)"],
  thresholds: { run_error: ["rate==0"] },
};
function last(r) {
  if (r.status !== 200) throw new Error(String(r.status));
  const event = JSON.parse(r.body.trim().split("\n").pop());
  if (!event.id) throw new Error(event.error);
  return event;
}
export default function () {
  const start = Date.now(),
    base = "http://127.0.0.1:18104/api/runs";
  let failed = true;
  try {
    const draft = last(
      http.post(base, {
        file: http.file(doc, "example.docx"),
        jd: "Develop Python services for users. SQL and Kubernetes required.",
      }),
    );
    const done = last(
      http.post(base + "/" + draft.id, "{}", {
        headers: { "Content-Type": "application/json" },
      }),
    );
    failed =
      !done.result.after.missing.includes("kubernetes") || !done.result.pages;
    if (!failed) successes.add(1);
  } finally {
    errors.add(failed);
    time.add(Date.now() - start);
  }
}
