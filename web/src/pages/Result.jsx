import AtsReport from "../components/AtsReport";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ArrowLeft,
  ArrowRight,
  Check,
  Download,
  Pencil,
  X,
  Scissors,
  FileText,
  ChevronDown,
  CheckCircle2,
} from "lucide-react";
import { api } from "../services/api";
import { Tags, Score, ErrorNote } from "../components/Shared";

function Resume({ blocks, original }) {
  return (
    <article className="paper">
      {blocks.map((b) => {
        const text = original ? b.text : b.current;
        if (!text) return null;
        const parts = [];
        let rest = text;
        for (const [label, url] of b.links || []) {
          const pos = rest.indexOf(label);
          if (pos < 0 || !/^(https?:\/\/|mailto:|tel:)/i.test(url)) continue;
          parts.push(
            rest.slice(0, pos),
            <a
              key={parts.length}
              href={url}
              target="_blank"
              rel="noopener noreferrer"
            >
              {label}
            </a>,
          );
          rest = rest.slice(pos + label.length);
        }
        return (
          <div
            key={b.idx}
            className={
              !original && b.as_bullet && b.current !== b.text
                ? "bullet"
                : b.kind
            }
          >
            {parts}
            {rest}
          </div>
        );
      })}
    </article>
  );
}
function Change({ b, save, busy }) {
  const [editing, edit] = useState(false),
    [line, type] = useState(b.current || b.text);
  const accepted = b.current === b.proposal,
    rejected = b.current === b.text;
  return (
    <article className="card change">
      <div className="row">
        <b>{b.section || "Resume"}</b>
        <span className="push status">
          {!b.current
            ? "Removed"
            : accepted
              ? "Applied"
              : rejected
                ? "Original kept"
                : "Edited"}
        </span>
      </div>
      {b.reason && <small>{b.reason}</small>}
      <div className="pair">
        <div>
          <div className="mini-title">ORIGINAL</div>
          <p>{b.text}</p>
        </div>
        <div className="suggestion">
          <div className="mini-title">
            {accepted ? "APPLIED" : "SUGGESTION"}
          </div>
          <p>
            {b.as_bullet ? "\u2022 " : ""}
            {b.proposal}
          </p>
        </div>
      </div>
      {!accepted && !rejected && (
        <p>Saved version · {b.current || "Removed by you"}</p>
      )}
      {b.focus?.length > 0 && <Tags items={b.focus.slice(0, 5)} />}
      <fieldset disabled={busy} className="actions">
        <button
          aria-pressed={accepted}
          onClick={() => save({ [b.idx]: b.proposal })}
        >
          <Check />
          Accept
        </button>
        <button
          aria-pressed={rejected}
          onClick={() => save({ [b.idx]: b.text })}
        >
          <X />
          Reject
        </button>
        <button
          onClick={() => {
            type(b.current || b.text);
            edit(!editing);
          }}
        >
          <Pencil />
          Edit
        </button>
      </fieldset>
      {editing && (
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            if (await save({ [b.idx]: line })) edit(false);
          }}
        >
          <p>
            Choose a verified option or adjust the phrasing. Keep the source
            facts and their order.
          </p>
          {b.alternatives
            ?.filter((s) => s !== line && s !== b.text)
            .map((s) => (
              <button
                type="button"
                className="option"
                key={s}
                onClick={() => type(s)}
              >
                {s}
              </button>
            ))}
          <textarea
            rows={4}
            aria-label="Edit wording"
            value={line}
            onChange={(e) => type(e.target.value)}
            required
          />
          <button disabled={busy} className="primary">
            Save edit
          </button>
        </form>
      )}
    </article>
  );
}
export default function Result({ initialResult }) {
  const { id } = useParams(),
    url = "/runs/" + id;
  const [data, set] = useState(initialResult),
    [tab, select] = useState("Resume"),
    [original, show] = useState(false),
    [error, fail] = useState(""),
    [busy, lock] = useState(false),
    [short, preview] = useState(false),
    [keep, retain] = useState(false);
  useEffect(() => {
    if (data) return;
    let active = true;
    api(url)
      .then((d) => {
        if (active) set(d);
      })
      .catch((e) => fail(e.message));
    return () => {
      active = false;
    };
  }, [url, data]);
  async function save(edits) {
    lock(true);
    fail("");
    try {
      set(await api(url, "PATCH", { edits }));
      preview(false);
      retain(false);
      show(false);
      return true;
    } catch (e) {
      fail(e.message);
      return false;
    } finally {
      lock(false);
    }
  }
  if (!data)
    return error ? <ErrorNote message={error} /> : <p>Loading result…</p>;
  const { blocks, before, after, pages, cuts } = data;
  const diffs = blocks.filter(
    (b) => b.text !== b.proposal || b.text !== b.current,
  );
  const delta = after.score - before.score;
  const currentOriginal = tab === "Resume" && original;
  return (
    <div className="result">
      <Link className="back" to="/history">
        <ArrowLeft />
        History
      </Link>
      <div className="row result-top">
        <div>
          <h1>Your resume review</h1>
          <small>{data.name}</small>
        </div>
        <button
          className="primary large push"
          disabled={busy}
          onClick={() =>
            api(url + "/pdf" + (currentOriginal ? "?original=true" : "")).catch(
              (e) => fail(e.message),
            )
          }
        >
          <Download />
          {currentOriginal ? "Download original text" : "Download PDF"}
        </button>
      </div>
      {data.previous_score != null && (
        <p className="notice">
          Your saved score was {data.previous_score}/100. This report uses the
          updated formula with your saved job terms. Recalculating is free.
        </p>
      )}
      <div className="review-grid">
        <aside className="summary">
          <section className="card">
            <div className="overline">Estimated ATS score</div>
            <div className="scoreline">
              <Score value={after.score} />
              <div>
                <small>Before → After</small>
                <strong>
                  {before.score} <ArrowRight /> {after.score}
                </strong>
                <span className={delta > 0 ? "positive" : "neutral"}>
                  {delta > 0
                    ? "+" + delta + (delta === 1 ? " point" : " points")
                    : delta === 0
                      ? "No change"
                      : delta + " points"}
                </span>
              </div>
            </div>
            <div className="report-subscore">
              <span>Resume Score <b>{after.resume_quality}%</b></span>
              <span>JD Score <b>{after.job_match}%</b></span>
            </div>
            <p>
              {delta > 0
                ? "Your current wording scores higher."
                : "The score did not improve."}{" "}
              {data.charged === false ? "No monthly credit was used." : ""}
            </p>
            {data.compared > 1 && (
              <small>
                Compared {data.compared} verified versions before your edits.
              </small>
            )}
            <div className="rv-deltas">
              {after.categories.map((category, i) => {
                const gain = category.points - before.categories[i].points;
                return gain !== 0 ? (
                  <div key={category.name}>
                    {category.name}{" "}
                    <b>
                      {gain > 0 ? "+" : ""}
                      {gain}
                    </b>
                  </div>
                ) : null;
              })}
            </div>
            {after.missing.length > 0 &&
              before.missing.length === after.missing.length && (
                <p>
                  {after.missing.length} job terms still lack supporting text.
                  Rewording alone cannot establish new experience.
                </p>
              )}
            <button
              className="inline"
              onClick={() => {
                select("Score Breakdown");
                requestAnimationFrame(() =>
                  document
                    .querySelector(".tabs")
                    ?.scrollIntoView({ block: "start" }),
                );
              }}
            >
              View breakdown <ArrowRight />
            </button>
          </section>
          <section className="card">
            <h3>Job terms</h3>
            <b className="tag-caption">{after.matched.length} matched</b>
            <Tags items={after.matched.slice(0, 8)} />
            <b className="tag-caption">{after.missing.length} missing</b>
            <Tags items={after.missing.slice(0, 6)} missing />
            {(after.matched.length > 8 || after.missing.length > 6) && (
              <small>Showing a selection. See the breakdown for all terms.</small>
            )}
            <button
              className="inline"
              onClick={() => {
                select("Score Breakdown");
                requestAnimationFrame(() =>
                  document
                    .querySelector(".tabs")
                    ?.scrollIntoView({ block: "start" }),
                );
              }}
            >
              See all terms <ArrowRight />
            </button>
          </section>
          <section className="card tips">
            <b>
              <FileText /> Review notes
            </b>
            <p>
              {diffs.length
                ? diffs.length +
                  (diffs.length === 1 ? " change" : " changes") +
                  " to review. Suggestions are applied until you reject or edit them."
                : "No verified wording changes were available for this job."}
            </p>
            {data.semantic_version && (
              <p>
                {data.embedding_model ? "MiniLM matching" : "Keyword matching"}{" "}
                &middot;{" "}
                {data.engine === "local"
                  ? "Local wording"
                  : "Verified Groq wording"}
              </p>
            )}
            {data.warnings.length > 0 && (
              <details>
                <summary>
                  Extraction and checks <ChevronDown />
                </summary>
                {data.warnings.map((w, i) => (
                  <p key={i}>{w}</p>
                ))}
              </details>
            )}
          </section>
        </aside>
        <section className="document">
          <div className="tabs">
            {["Resume", "What Changed", "Score Breakdown"].map((t) => (
              <button
                key={t}
                aria-pressed={tab === t}
                onClick={() => select(t)}
              >
                {t}
                {t === "What Changed" && <span>{diffs.length}</span>}
              </button>
            ))}
          </div>
          {error && (
            <div className="sticky-error">
              <ErrorNote message={error} />
            </div>
          )}
          {pages > 1 && !keep && !currentOriginal && (
            <article className="notice">
              <b>Your PDF is {pages} pages long.</b>
              <div className="actions">
                {!!cuts.length && (
                  <button onClick={() => preview(!short)}>
                    <Scissors />
                    Shorten
                  </button>
                )}
                <button
                  onClick={() => {
                    preview(false);
                    retain(true);
                  }}
                >
                  Keep {pages} pages
                </button>
              </div>
              {short && (
                <>
                  <p>
                    Only these bullets will be removed. The PDF may still exceed
                    one page.
                  </p>
                  {cuts.map((i) => (
                    <blockquote key={i}>{blocks[i].current}</blockquote>
                  ))}
                  <button
                    disabled={busy}
                    onClick={() =>
                      save(Object.fromEntries(cuts.map((i) => [i, ""])))
                    }
                  >
                    Confirm cuts
                  </button>
                </>
              )}
            </article>
          )}
          {tab === "Resume" ? (
            <>
              <div className="row paper-toolbar">
                <div className="switch">
                  {["Original", "Tailored"].map((t, i) => (
                    <button
                      key={t}
                      aria-pressed={original === (i === 0)}
                      onClick={() => show(i === 0)}
                    >
                      {t}
                    </button>
                  ))}
                </div>
                <small className="push">
                  {original
                    ? "Extracted text · standard layout"
                    : pages + " page" + (pages === 1 ? "" : "s") + " in PDF"}
                </small>
              </div>
              <Resume blocks={blocks} original={original} />
            </>
          ) : tab === "What Changed" ? (
            diffs.length ? (
              diffs.map((b) => (
                <Change key={b.idx} b={b} save={save} busy={busy} />
              ))
            ) : (
              <div className="card empty center">
                <CheckCircle2 />
                <h3>Original wording retained</h3>
                <p>
                  No supported changes were found. See the score breakdown to
                  review the job terms.
                </p>
              </div>
            )
          ) : (
            <AtsReport
              data={data}
              busy={busy}
              download={() =>
                api(url + "/report/pdf").catch((e) => fail(e.message))
              }
            />
          )}
        </section>
      </div>
    </div>
  );
}
