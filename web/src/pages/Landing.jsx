import { useState } from "react";
import {
  ArrowRight,
  ArrowDown,
  Check,
  ShieldCheck,
  FileText,
  SlidersHorizontal,
  FileDown,
  ScanLine,
  CheckCheck,
  Braces,
  ChartNoAxesColumn,
  PenTool,
  ChevronDown,
} from "lucide-react";
const demos = [
  {
    role: "Data analyst",
    icon: ChartNoAxesColumn,
    job: "Report weekly sales trends using SQL and Power BI.",
    before:
      "I utilized SQL and Power BI in order to report sales trends on a weekly basis.",
    after: "Used SQL and Power BI to report sales trends weekly.",
    skills: ["SQL", "Power BI", "Sales trends"],
  },
  {
    role: "Software engineer",
    icon: Braces,
    job: "Build and maintain REST APIs using Python.",
    before:
      "I developed REST APIs using Python. Maintained the internal reporting service.",
    after:
      "Using Python, developed REST APIs. Maintained the internal reporting service.",
    skills: ["REST APIs", "Python"],
  },
  {
    role: "Product designer",
    icon: PenTool,
    job: "Collaborate with researchers on user testing and prototypes.",
    before:
      "Worked together with researchers on user testing as well as prototypes.",
    after: "Collaborated with researchers on user testing and prototypes.",
    skills: ["User testing", "Prototypes"],
  },
];
const steps = [
  [
    FileText,
    "Bring your resume",
    "Upload a text-based PDF or DOCX and paste the job description.",
  ],
  [
    SlidersHorizontal,
    "Review the difference",
    "Answer optional questions, compare the wording and choose what to keep.",
  ],
  [
    FileDown,
    "Download your PDF",
    "Check the page count and download a single-column resume with clickable links.",
  ],
];
const faq = [
  [
    "How is the match score calculated?",
    "RoleVellum uses the same formula on both versions. Job match measures skills, keywords and relevant examples. Projects carry more weight when no work experience is detected. Resume quality measures writing and formatting. The score is an estimate. An employer’s system may assess different things.",
  ],
  [
    "What if I’m missing a skill?",
    "Missing skills stay visible in your report. RoleVellum checks proposed edits against your resume and any answers you confirm. If it can’t verify a change, the original wording stays.",
  ],
  [
    "What counts toward my monthly limit?",
    "You get two optimizations each calendar month, resetting at midnight in India. Failed runs and results without wording changes are free. A changed resume can have the same score. Editing and downloading a saved result are always free.",
  ],
  [
    "Who can see my resume?",
    "Your results are private to your account. Supabase stores extracted content and Groq may process relevant resume lines, job requirements and confirmed details. You can remove individual results from History or delete your account and data.",
  ],
];
export default function Landing({ start }) {
  const [selected, choose] = useState(0),
    [version, setVersion] = useState("After");
  const d = demos[selected];
  return (
    <div className="landing">
      <section className="hero">
        <div className="wrap hero-grid">
          <div>
            <span className="eyebrow">
              <span className="beacon" /> Resume tailoring for job seekers
            </span>
            <h1>
              Your experience.
              <br />
              <em>A sharper fit.</em>
            </h1>
            <p>
              Turn your resume into a clear match for the role. See which skills
              line up, review every edit and keep your facts intact.
            </p>
            <div className="actions">
              <button className="primary large" onClick={start}>
                Tailor my resume <ArrowRight />
              </button>
              <a href="#example" className="button large">
                See an example <ArrowDown />
              </a>
            </div>
            <div className="footnote">
              <Check />
              Two free optimizations a month <i /> No card required
            </div>
          </div>
          <div className="visual">
            <div className="ghost" />
            <div className="sheet">
              <div className="row">
                <span className="avatar">AM</span>
                <div>
                  <strong>Alex Morgan</strong>
                  <p>Data Analyst</p>
                </div>
                <span className="example-label">EXAMPLE</span>
              </div>
              <hr />
              <div className="mini-title">EXPERIENCE</div>
              <div className="row">
                <b>Reporting Analyst</b>
                <small className="push">2023 – Present</small>
              </div>
              <div className="sample-line">
                {version === "After" ? (
                  <>
                    Used <mark>SQL</mark> and <mark>Power BI</mark> to report
                    sales trends weekly.
                  </>
                ) : (
                  demos[0].before
                )}
              </div>
              <div className="skeleton" />
              <div className="skeleton short" />
              <div className="mini-title">SKILLS</div>
              <div className="tags">
                <span>SQL</span>
                <span>Power BI</span>
                <span>Excel</span>
              </div>
            </div>
            <div className="float score-float">
              <span className="mini-ring">
                <CheckCheck />
              </span>
              <div>
                <b>3 of 3</b>
                <small>Terms matched</small>
              </div>
            </div>
            <div className="float fact-float">
              <ShieldCheck />
              <span>Source checked</span>
            </div>
            <div className="switch">
              {["Before", "After"].map((v) => (
                <button
                  key={v}
                  aria-pressed={v === version}
                  onClick={() => setVersion(v)}
                >
                  {v}
                </button>
              ))}
            </div>
          </div>
        </div>
      </section>
      <section className="wrap marketing" id="example">
        <div className="center">
          <div className="overline">Interactive example</div>
          <h2>What changes in a rewrite?</h2>
          <p>
            Pick a role to see how the same experience can read more clearly.
          </p>
        </div>
        <div className="roles">
          {demos.map(({ role, icon: Icon }, i) => (
            <button
              key={role}
              aria-pressed={i === selected}
              onClick={() => choose(i)}
            >
              <Icon />
              {role}
            </button>
          ))}
        </div>
        <article className="demo card" aria-live="polite">
          <div className="job-line">
            <ScanLine />
            <b>Job requirement</b>
            <span>{d.job}</span>
          </div>
          <div className="pair">
            <div>
              <div className="mini-title">ORIGINAL</div>
              <p>{d.before}</p>
            </div>
            <div className="suggestion">
              <div className="mini-title">TAILORED</div>
              <p>{d.after}</p>
              <div className="tags">
                {d.skills.map((t) => (
                  <span key={t}>
                    <Check />
                    {t}
                  </span>
                ))}
              </div>
            </div>
          </div>
        </article>
      </section>
      <section className="steps" id="how">
        <div className="wrap marketing">
          <div className="overline">How it works</div>
          <h2>From job post to finished PDF</h2>
          <div className="three">
            {steps.map(([Icon, title, body], i) => (
              <div key={title}>
                <div className="row">
                  <span className="tile">
                    <Icon />
                  </span>
                  <span className="step-index">0{i + 1}</span>
                </div>
                <h3>{title}</h3>
                <p>{body}</p>
              </div>
            ))}
          </div>
        </div>
      </section>
      <section className="wrap marketing questions" id="faq">
        <div>
          <div className="overline">FAQ</div>
          <h2>Good to know</h2>
        </div>
        <div>
          {faq.map(([q, a]) => (
            <details key={q}>
              <summary>
                {q}
                <ChevronDown />
              </summary>
              <p>{a}</p>
            </details>
          ))}
        </div>
      </section>
      <section className="wrap">
        <div className="closing">
          <h2>Found a role you like?</h2>
          <button onClick={start} className="large">
            Tailor my resume <ArrowRight />
          </button>
        </div>
      </section>
    </div>
  );
}
