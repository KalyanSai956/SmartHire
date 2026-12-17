import { useState, useEffect } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ArrowRight,
  UploadCloud,
  Check,
  FileText,
  LoaderCircle,
  ShieldCheck,
  Download,
  Trash2,
  ChevronRight,
  History as Clock,
  FileCheck2,
  Info,
  ArrowLeft,
} from "lucide-react";
import { api } from "../services/api";
import { date, Empty, ErrorNote } from "../components/Shared";

import "../CSS/Optimize.css";
const stages = [
  ["Reading resume", "Reading your resume"],
  ["Parsing job", "Parsing the job description"],
  ["Finding evidence", "Finding relevant experience"],
  ["Rewriting", "Tailoring your resume"],
  ["Checking", "Checking changes against your original"],
  ["Scoring", "Checking grammar and scoring both versions"],
  ["Recommendations", "Prioritizing improvements"],
  ["Saving", "Saving your result"],
];

function Progress({ stage, times }) {
  const done = stages.filter(([k]) => times[k] != null).length;
  const percent = Math.round((done * 100) / stages.length);
  return (
    <section className="rv-progress">
      <div
        className="rv-ring"
        role="progressbar"
        aria-label="Completed stages"
        aria-valuenow={percent}
        style={{ "--fill": percent + "%" }}
      >
        <strong>{percent}%</strong>
        <small>
          {done} of {stages.length} stages
        </small>
      </div>
      <h1 aria-live="polite">
        {stages.find(([key]) => key === stage)?.[1] || stage}
      </h1>
      <p>Keep this tab open. Each check marks a completed step.</p>
      <ol>
        {stages.map(([key, label]) => {
          const active = stage === key,
            ms = times[key];
          return (
            <li
              key={key}
              className={active ? "active" : ms != null ? "complete" : ""}
            >
              <span>
                {active ? (
                  <LoaderCircle className="spin" />
                ) : ms != null ? (
                  <Check />
                ) : null}
              </span>
              {label}
              <small>
                {active
                  ? "Running"
                  : ms == null
                    ? ""
                    : ms < 1
                      ? "<1 ms"
                      : ms < 1000
                        ? Math.round(ms) + " ms"
                        : (ms / 1000).toFixed(2) + " s"}
              </small>
            </li>
          );
        })}
      </ol>
    </section>
  );
}

function Questions({ draft, answers, answer, step, go, back, submit, error }) {
  const items = Object.entries(draft.questions).sort(
    (a, b) => a[1].order - b[1].order,
  );
  const [preview, setPreview] = useState(null);
  const [previewError, setPreviewError] = useState("");
  const reviewing = step === items.length;
  const hasAnswers = Object.values(answers).some(Boolean);
  useEffect(() => {
    if (!reviewing || !hasAnswers) return;
    let active = true;
    setPreviewError("");
    api("/runs/" + draft.id + "/preview", "POST", answers)
      .then((lines) => {
        if (active) setPreview(lines);
      })
      .catch((e) => {
        if (active) setPreviewError(e.message);
      });
    return () => {
      active = false;
      setPreview(null);
    };
  }, [reviewing, answers, draft.id, hasAnswers]);
  const [id, q] = items[step] || [];
  const value = answers[id] || "";
  function skip() {
    answer({ ...answers, [id]: "" });
    go(step + 1);
  }
  return (
    <div className="rv-flow">
      <button className="plain" onClick={() => (step ? go(step - 1) : back())}>
        <ArrowLeft />
        {step ? "Back" : "Back to upload"}
      </button>
      {q ? (
        <form
          className="card rv-question"
          key={id}
          onSubmit={(e) => {
            e.preventDefault();
            if (value) go(step + 1);
            else skip();
          }}
        >
          <div className="row">
            <progress max={items.length} value={step + 1} />
            <small>
              {step + 1} of {items.length}
            </small>
          </div>
          <div className="overline">{q.context || "Optional detail"}</div>
          <h1>
            <label htmlFor="metric">{q.question}</label>
          </h1>
          <blockquote>{q.source}</blockquote>
          <p>
            Only enter a figure you can confirm for this line. Skip if you are
            unsure.
          </p>
          <div className="rv-answer">
            <input
              id="metric"
              autoFocus
              autoComplete="off"
              inputMode={q.percent ? "decimal" : "numeric"}
              pattern={
                q.percent
                  ? "(?:100(?:[.]0{1,3})?|[0-9]{1,2}(?:[.][0-9]{1,3})?)%?"
                  : "(?:[1-9][0-9]{0,11}|[1-9][0-9]{0,2}(?:,[0-9]{3}){1,3})"
              }
              title={
                q.percent
                  ? "Enter 0 to 100 with up to three decimal places"
                  : "Enter a positive whole number"
              }
              placeholder={q.percent ? "Measured percentage" : "Whole number"}
              value={value}
              onChange={(e) =>
                answer({ ...answers, [id]: e.target.value.trim() })
              }
            />
            <b>{q.percent ? "%" : q.label.replace("Number of ", "")}</b>
          </div>
          <div className="actions">
            <button className="primary large" disabled={!value}>
              Continue <ArrowRight />
            </button>
            <button type="button" className="plain" onClick={skip}>
              Skip this question
            </button>
          </div>
        </form>
      ) : (
        <form className="card rv-question" onSubmit={submit}>
          <div className="overline">Review your answers</div>
          <h1>
            {Object.values(answers).some(Boolean)
              ? "Confirm your numbers"
              : "Continue without extra numbers"}
          </h1>
          <p>
            Preview how your numbers fit into each line. Select a detail to
            change it. Final wording may vary.
          </p>
          {items.map(([key, item], i) => (
            <button
              key={key}
              type="button"
              className="rv-review"
              onClick={() => go(i)}
            >
              <span>
                {item.label}
                <small>{preview?.[key] || item.source}</small>
              </span>
              <b>{answers[key] || "Skipped"}</b>
              <ChevronRight />
            </button>
          ))}
          <ErrorNote message={error} />
          <ErrorNote message={previewError} />
          <button className="primary large" disabled={hasAnswers && !preview}>
            Optimize resume <ArrowRight />
          </button>
        </form>
      )}
      {q && items.length > 1 && (
        <button
          className="plain rv-skip"
          onClick={() => {
            answer(
              Object.fromEntries(
                items.slice(0, step).map(([k]) => [k, answers[k] || ""]),
              ),
            );
            go(items.length);
          }}
        >
          {step ? "Skip remaining questions" : "Skip all questions"}
          <ArrowRight />
        </button>
      )}
    </div>
  );
}

export function Workspace({ quota, refresh, onComplete }) {
  const [file, attach] = useState(null),
    [jd, write] = useState(""),
    [stage, setStage] = useState(""),
    [times, setTimes] = useState({}),
    [step, go] = useState(0),
    [draft, setDraft] = useState(null),
    [error, fail] = useState(""),
    [drag, setDrag] = useState(false),
    [answers, answer] = useState({});
  const navigate = useNavigate();
  function progress(next, completed) {
    if (completed)
      setTimes((old) => ({ ...old, [completed.stage]: completed.ms }));
    if (next) setStage(next);
  }
  function choose(f) {
    if (!f) return;
    if (!/\.(pdf|docx)$/i.test(f.name) || f.size > 5242880 || !f.size) {
      fail("Choose a PDF or DOCX up to 5 MB.");
      attach(null);
      return;
    }
    fail("");
    attach(f);
  }
  async function submit(e) {
    e.preventDefault();
    if (stage) return;
    if (!file || !jd.trim())
      return fail("Add your resume and a job description to continue.");
    fail("");
    let finished = false;
    try {
      let d = draft;
      if (!d) {
        const form = new FormData();
        form.set("file", file);
        form.set("jd", jd);
        setTimes({});
        progress("Uploading resume");
        d = await api("/runs", "POST", form, progress);
        if (Object.keys(d.questions).length) {
          setDraft(d);
          return;
        }
      }
      setTimes((old) =>
        Object.fromEntries(stages.slice(0, 3).map(([key]) => [key, old[key]])),
      );
      progress("Submitting for review");
      const done = await api("/runs/" + d.id, "POST", answers, progress);
      onComplete(done);
      navigate("/history/" + done.id);
      finished = true;
    } catch (e) {
      fail(e.message);
    } finally {
      // Keep the progress view until navigation commits. Remounting the
      // questions here would request a preview of an already completed run.
      if (!finished) setStage("");
      if (finished || draft) refresh();
    }
  }
  if (stage) return <Progress stage={stage} times={times} />;
  if (quota?.left === 0)
    return (
      <section className="card process">
        <span className="tile">
          <Clock />
        </span>
        <h2>You’ve used both optimizations</h2>
        <p>
          Your next two are available on {date(quota.reset)} IST. You can still
          review, edit and download saved resumes.
        </p>
        <Link to="/history" className="button primary">
          Open history <ArrowRight />
        </Link>
      </section>
    );
  if (draft)
    return (
      <Questions
        draft={draft}
        step={step}
        answers={answers}
        answer={answer}
        error={error}
        go={(i) => {
          go(i);
          fail("");
        }}
        submit={submit}
        back={() => {
          setDraft(null);
          answer({});
          fail("");
          go(0);
        }}
      />
    );
  return (
    <form onSubmit={submit}>
      <div className="overline">Resume studio</div>
      <h1>Tailor your resume</h1>
      <p>Start with your experience and the job you want.</p>
      <div className="inputs">
        <section className="card input-card">
          <div className="row">
            <span className="number">1</span>
            <h3>Your resume</h3>
          </div>
          <label
            className={"drop " + (drag ? "drag" : "") + (file ? " ready" : "")}
            onDragOver={(e) => {
              e.preventDefault();
              setDrag(true);
            }}
            onDragLeave={() => setDrag(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDrag(false);
              choose(e.dataTransfer.files[0]);
            }}
          >
            <span className="tile">
              {file ? <FileCheck2 /> : <UploadCloud />}
            </span>
            <b>{file ? file.name : "Drop your resume here"}</b>
            <small>
              {file
                ? Math.ceil(file.size / 1024) + " KB · Ready to upload"
                : "PDF or DOCX, up to 5 MB"}
            </small>
            <span className="button">
              {file ? "Replace file" : "Browse files"}
            </span>
            <input
              aria-label="Choose resume"
              type="file"
              accept=".pdf,.docx"
              onChange={(e) => choose(e.target.files[0])}
            />
          </label>
          <small className="hint">
            <Info />
            Use a document with selectable text.
          </small>
        </section>
        <section className="card input-card">
          <label className="row" htmlFor="jd">
            <span className="number">2</span>
            <h3>Job description</h3>
          </label>
          <textarea
            id="jd"
            rows="10"
            value={jd}
            onChange={(e) => write(e.target.value)}
            maxLength={16000}
            placeholder="Paste the responsibilities, requirements and skills from the job post…"
          />
          <div className="row">
            <small>{jd.length.toLocaleString()} / 16,000</small>
            {jd && (
              <button
                type="button"
                className="plain push"
                onClick={() => write("")}
              >
                Clear text
              </button>
            )}
          </div>
        </section>
      </div>
      <ErrorNote message={error} />
      <aside className="submit-bar row">
        <ShieldCheck />
        <div>
          <b>Review before you download</b>
          <small>Unchanged results, edits and downloads are free.</small>
        </div>
        <button className="primary large push" disabled={!file || !jd.trim()}>
          Continue <ArrowRight />
        </button>
      </aside>
      <small className="consent">
        Groq may process relevant resume lines, job details and confirmed
        metrics. <Link to="/privacy">Privacy details</Link>
      </small>
    </form>
  );
}
export function History({ refreshUsage }) {
  const [rows, set] = useState(),
    [attempt, retry] = useState(0),
    [error, fail] = useState("");
  useEffect(() => {
    let active = true;
    api("/history")
      .then((items) => {
        if (active) set(items);
      })
      .catch((e) => {
        if (active) fail("Couldn’t load saved resumes. " + e.message);
      });
    return () => { active = false; };
  }, [attempt]);
  return (
    <section>
      <div className="overline">Workspace</div>
      <div className="row">
        <h1>Resume history</h1>
        <Link className="button primary push" to="/rewrite">
          New resume <ArrowRight />
        </Link>
      </div>
      <p>Reopen a result or download your latest saved wording.</p>
      <ErrorNote message={error} />
      {error && !rows && (
        <button className="button" onClick={() => {
          fail("");
          retry((n) => n + 1);
          refreshUsage();
        }}>Retry history</button>
      )}
      {!rows && !error ? (
        <p>Loading…</p>
      ) : rows?.length ? (
        <div className="card list">
          {rows.map((r) => (
            <article className="history-row" key={r.id}>
              <span className="tile">
                <FileText />
              </span>
              <Link to={"/history/" + r.id}>
                <strong>{r.name}</strong>
                <small>
                  {date(r.date)}
                  {r.previous_method ? " - Previous scoring method" : ""}
                  {r.charged === false ? " · No credit used" : ""}
                </small>
              </Link>
              <div className="history-score">
                {r.before != null && (
                  <>
                    {r.before} <ArrowRight />
                  </>
                )}
                <b>{r.score}</b>
              </div>
              <div className="actions">
                <button
                  title="Download PDF"
                  aria-label="Download PDF"
                  onClick={() =>
                    api("/runs/" + r.id + "/pdf").catch((e) => fail(e.message))
                  }
                >
                  <Download />
                </button>
                <button
                  aria-label="Delete result"
                  title="Delete result"
                  onClick={async () => {
                    if (
                      confirm(
                        "Delete this result? Your remaining quota will stay the same.",
                      )
                    )
                      try {
                        await api("/runs/" + r.id, "DELETE");
                        set(rows.filter((x) => x !== r));
                      } catch (e) {
                        fail(e.message);
                      }
                  }}
                >
                  <Trash2 />
                </button>
                <Link aria-label="Open result" to={"/history/" + r.id}>
                  <ChevronRight />
                </Link>
              </div>
            </article>
          ))}
        </div>
      ) : (
        !error && <Empty />
      )}
    </section>
  );
}
