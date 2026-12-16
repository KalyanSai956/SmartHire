import { useState } from "react";
import {
  ArrowRight,
  CheckCircle2,
  ChevronDown,
  CircleAlert,
  Download,
  Search,
} from "lucide-react";
import { Tags } from "./Shared";
import "../CSS/AtsReport.css";

function Sources({ ids, blocks }) {
  return ids.map((id) => (
    <blockquote key={id}>
      <b>{blocks[id].section || "Resume"}</b>
      {blocks[id].current}
    </blockquote>
  ));
}

function Evidence({ after, before, blocks }) {
  const [selected, pick] = useState("");
  const [query, search] = useState("");
  const lost = before.matched.filter((t) => after.missing.includes(t));
  const gained = after.matched.filter((t) => before.missing.includes(t));
  const groups = [
    ["Shown in work or projects", after.evidence, "shown"],
    ["Mentioned only", after.listed, "listed"],
    ["Missing from the resume", after.missing, "absent"],
  ];
  const matches = (t) => t.toLowerCase().includes(query.trim().toLowerCase());
  return (
    <section className="card term-map">
      <div className="row">
        <h3>Job term evidence</h3>
        <b className="push">
          {after.matched.length} of{" "}
          {after.matched.length + after.missing.length} matched
        </b>
      </div>
      <p>
        Select a matched term to see its source. A mention alone cannot
        establish proficiency.
      </p>
      {!!lost.length && (
        <p className="notice">
          No longer matched after edits · {lost.join(", ")}
        </p>
      )}
      {!!gained.length && <p>New matches · {gained.join(", ")}</p>}
      <label className="term-search">
        <Search />
        <input
          aria-label="Filter job terms"
          placeholder="Filter job terms"
          value={query}
          onChange={(e) => {
            search(e.target.value);
            pick("");
          }}
        />
      </label>
      {groups.map(([title, words, kind]) => {
        const items = words.filter(matches);
        if (query && !items.length) return null;
        return (
          <div className={kind} key={kind}>
            <h4>
              {title} <span>{items.length}</span>
            </h4>
            {kind === "absent" ? (
              <Tags items={items} missing />
            ) : (
              <div className="tags">
                {items.length === 0 ? (
                  <small>None</small>
                ) : (
                  items.map((t) => (
                    <button
                      key={t}
                      aria-pressed={selected === t}
                      onClick={() => pick(selected === t ? "" : t)}
                    >
                      {t}
                    </button>
                  ))
                )}
              </div>
            )}
            {items.includes(selected) && (
              <Sources ids={after.sources[selected]} blocks={blocks} />
            )}
          </div>
        );
      })}
      {!groups.some(([, terms]) => terms.some(matches)) && (
        <small>No job terms match this filter.</small>
      )}
    </section>
  );
}
export default function AtsReport({ data, download, busy }) {
  const { before, after, blocks } = data;
  return (
    <div className="breakdown ats-report">
      <section className="card">
        <div className="row">
          <div>
            <div className="overline">Before and after</div>
            <h2>ATS report</h2>
          </div>
          <button className="push" onClick={download} disabled={busy}>
            <Download /> Download report PDF
          </button>
        </div>
        <p>
          {after.track} scoring assigns {100 - after.alignment_cap} points to
          resume quality and {after.alignment_cap} to job description (JD) match. Both
          percentages below use their own 100-point scale. Employer methods vary.
        </p>
        <div className="report-pair">
          {[
            ["Resume Score", "resume_quality"],
            ["JD Score", "job_match"],
          ].map(([label, key]) => (
            <div key={key}>
              <span>{label}</span>
              <strong>{before[key]}% <ArrowRight size={16} /> {after[key]}%</strong>
            </div>
          ))}
        </div>
        {after.categories[0].name === "Evidence relevance" && (
          <p className="notice">{after.categories[0].detail}</p>
        )}
        {after.categories.map((c, i) => {
          const start = before.categories[i].points;
          return (
            <details className="report-metric" key={c.name}>
              <summary>
                <div>
                  <div className="row">
                    <b>{c.name}</b>
                    <span className="push">
                      {start} <ArrowRight /> <strong>{c.points}</strong> /{" "}
                      {c.max}
                    </span>
                  </div>
                  <div className="track">
                    <div style={{ width: (100 * c.points) / c.max + "%" }} />
                  </div>
                </div>
                <ChevronDown />
              </summary>
              <p>{c.detail}</p>
              {before.categories[i].detail !== c.detail && (
                <small>Originally · {before.categories[i].detail}</small>
              )}
            </details>
          );
        })}
        <details className="method">
          <summary>
            How we score <ChevronDown />
          </summary>
          <p>
            The original resume sets the weights for both versions. A work
            entry or example under Experience gives work 15 points and projects
            10. Otherwise projects carry 20 points. Required terms count twice
            in keyword, skill and section coverage. Repeating a term earns no
            extra credit.
          </p>
          <p>
            Relevance measures how closely retained examples relate to job
            requirements. A related example alone cannot mark a skill as matched.
            Skill evidence splits credit equally between mentions and examples.
          </p>
          <p>
            Content quality rewards action verbs (40%), clear sentences of up
            to 25 words (30%) and measured impact (30%). Formatting covers
            four parsing checks, three populated sections and bullet usage.
          </p>
        </details>
      </section>
      <section className="card findings">
        <h3>What’s working</h3>
        {after.strengths.length ? (
          after.strengths.map((s) => (
            <div className="signal" key={s}>
              <CheckCircle2 />
              {s}
            </div>
          ))
        ) : (
          <p>Review the extracted text and section headings first.</p>
        )}
        <h3>Grammar and spelling</h3>
        <p>
          {data.language_flags
            ? "Checked with LanguageTool"
            : "Basic pattern checks only"}
        </p>
        {after.grammar?.length ? (
          after.grammar.map(({ id, phrase, message }, i) => (
            <details key={i}>
              <summary>
                {phrase}
                <ChevronDown className="push" />
              </summary>
              <p>{message}</p>
              <Sources blocks={blocks} ids={[id]} />
            </details>
          ))
        ) : (
          <p>No common issues flagged. Proofread before submitting.</p>
        )}
        {data.profile && (
          <>
            <h3>Job priorities</h3>
            <p>
              These groups follow the posting's headings and wording. Up to 40
              distinct terms contribute to the score.
            </p>
            {[
              ["required", "Required"],
              ["responsibilities", "Responsibilities"],
              ["preferred", "Preferred"],
            ].map(([key, label]) => {
              const terms = data.profile[key] || [];
              const missing = terms.filter((t) => after.missing.includes(t));
              return terms.length ? (
                <details key={key} open={key === "required"}>
                  <summary>
                    {label} &middot; {terms.length - missing.length} of{" "}
                    {terms.length} matched
                    <ChevronDown className="push" />
                  </summary>
                  <Tags items={terms.filter((t) => !missing.includes(t))} />
                  {!!missing.length && (
                    <>
                      <p>Missing</p>
                      <Tags items={missing} missing />
                    </>
                  )}
                </details>
              ) : null;
            })}
          </>
        )}
        <h3>What to improve</h3>
        {data.recommendations?.length > 0 && (
          <p>
            Groq selected source-specific suggestions. The score is calculated
            independently.
          </p>
        )}
        {after.actions.length ? (
          after.actions.map(({ title, body, ids }, i) => (
            <details key={title} open={i === 0}>
              <summary>
                <span className="number">{i + 1}</span>
                {title}
                <ChevronDown className="push" />
              </summary>
              <p>{body}</p>
              <Sources blocks={blocks} ids={ids} />
            </details>
          ))
        ) : (
          <p>
            No priority issues detected. Check the facts and links before
            applying.
          </p>
        )}
      </section>
      <Evidence after={after} before={before} blocks={blocks} />
      <section className="card checks">
        <h3>Parsing checks</h3>
        <p>
          These checks use the extracted text. Review the PDF for any layout or
          reading order issues.
        </p>
        {after.checks.map((c) => (
          <div
            className={"signal " + (c.passed ? "" : "attention")}
            key={c.name}
          >
            {c.passed ? <CheckCircle2 /> : <CircleAlert />}
            {c.name}
            <b className="push">{c.passed ? "Pass" : "Review"}</b>
          </div>
        ))}
      </section>
    </div>
  );
}
