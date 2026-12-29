"use client";
import { useAccounts } from "./capabilities";
import Link from "next/link";
import { useState, useRef, useEffect } from "react";
import {
  ScanSearch,
  ArrowRight,
  CloudUpload,
  FileText,
  LockKeyhole,
  Moon,
  Sun,
  Check,
  Download,
  Target,
  ChartNoAxesColumn,
  ShieldCheck,
  X,
  LoaderCircle,
} from "lucide-react";
import { motion } from "framer-motion";
import { z } from "zod";

const api =
  (process.env.NEXT_PUBLIC_HOSTED === "1" ? "" : "http://127.0.0.1:8100") +
  "/api/v1";
type Row = {
  name: string;
  percent: number;
  weight: number;
  evidence: string;
  action: string;
  location: string;
  priority: string;
};
type Report = {
  details: Record<string, string>;
  mode: string;
  version: string;
  score: number;
  dutyHint?: string;
  skillEvidence?: {
    examples: Record<string, string[]>;
    mentionedOnly: string[];
  };
  categories: Row[];
  skills: string[];
  matched: string[];
  required: string[];
  preferred: string[];
  sections: Record<string, string>;
  excluded: string[];
  text: string;
  pdf: string;
};
const steps = [
  [
    FileText,
    "Upload your resume",
    "Choose a PDF or Word document with selectable text.",
  ],
  [
    Target,
    "Choose your focus",
    "Review the basics or add a job description to find gaps.",
  ],
  [
    ChartNoAxesColumn,
    "Use your feedback",
    "Inspect each deduction and download a personal action list.",
  ],
] as const;
function Tags({ label, list }: { label: string; list: string[] }) {
  return (
    <div className="my-5">
      <h3>{label}</h3>
      {list.length ? (
        list.map((t) => (
          <span className="tag" key={t}>
            {t}
          </span>
        ))
      ) : (
        <small>None detected</small>
      )}
    </div>
  );
}
function Results({ r, reset }: { r: Report; reset: () => void }) {
  const job = r.mode === "job";
  const weakSkills = r.skillEvidence?.mentionedOnly || [];
  const recommendationCount =
    r.categories.filter((c) => c.action).length + Number(weakSkills.length > 0);
  const priorityOrder: Record<string, number> = {
    Critical: 0,
    Important: 1,
    Optional: 2,
  };
  const actions = r.categories
    .filter((c) => c.action)
    .sort(
      (a, b) =>
        (priorityOrder[a.priority] ?? 3) - (priorityOrder[b.priority] ?? 3) ||
        (100 - b.percent) * b.weight - (100 - a.percent) * a.weight,
    );
  return (
    <motion.main initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
      <div className="flex justify-between flex-wrap items-center gap-4 mb-6">
        <h2>{job ? "Job match" : "Resume review"}</h2>
        <div className="flex gap-3 flex-wrap">
          <button onClick={reset}>Re-analyze</button>
          <a
            className="primary"
            download="SkillLens.pdf"
            href={"data:application/pdf;base64," + r.pdf}
          >
            <Download size={17} /> Download PDF
          </a>
        </div>
      </div>
      <div className="grid md:grid-cols-[2fr_3fr] gap-5">
        <section className="card text-center">
          <div
            className="ringScore"
            style={{
              background:
                "conic-gradient(#4655ee " + r.score + "%,var(--line) 0)",
            }}
          >
            <div>
              <b>{r.score}</b>
              <br />
              out of 100
            </div>
          </div>
          {r.dutyHint && <p role="note">{r.dutyHint}</p>}
          <h3>{job ? "Estimated match" : "Resume score"}</h3>
          <p>
            Applicant self-help estimate only. No employer ATS simulation or
            hiring prediction.
          </p>
        </section>
        <section className="card">
          <h3>Score breakdown</h3>
          {r.categories.map((c) => (
            <div key={c.name} className="mt-4 text-sm font-medium">
              {c.name}
              <strong className="float-right">{c.percent}%</strong>
              <div className="bar">
                <div style={{ width: c.percent + "%" }} />
              </div>
            </div>
          ))}
          <details>
            <summary>How scoring works</summary>Version {r.version} averages
            percentages by active weight, rounded to the nearest point. Excluded
            (unavailable or inapplicable): {r.excluded.join(", ")}. Only
            recognized resume sections count toward skills. The Skills score
            uses the same distinct skills shown in the report; section presence
            is checked separately in Completeness. Repeated aliases count once.
            {r.categories.map((c) => (
              <p key={c.name}>
                <b>
                  {c.name} × {c.weight}
                </b>{" "}
                · {c.evidence}
              </p>
            ))}
          </details>
        </section>
        <section className="card skills-panel">
          <h2>Skills</h2>
          <div className="skills-grid">
            {job && (
              <>
                <Tags label="Matched" list={r.matched} />
                <Tags label="Missing required" list={r.required} />
                <Tags label="Missing preferred" list={r.preferred} />
              </>
            )}
            <Tags label="Recognized in resume" list={r.skills} />
            <Tags label="Detected sections" list={Object.keys(r.sections)} />
            {r.skillEvidence && (
              <>
                <Tags
                  label="Skills with work or project examples"
                  list={Object.keys(r.skillEvidence.examples)}
                />
                <Tags
                  label="Mentioned but no action example detected"
                  list={r.skillEvidence.mentionedOnly}
                />
              </>
            )}
          </div>
          {r.skillEvidence && (
            <p className="text-sm mt-3">
              Examples are detected from wording in experience, projects or
              achievements. They are not independent verification of your
              skills.
            </p>
          )}
        </section>
        <section
          className="card improvements"
          aria-labelledby="improvements-title"
        >
          <div className="improvements-heading">
            <div>
              <span className="eyebrow">YOUR ACTION PLAN</span>
              <h2 id="improvements-title">Recommended Improvements</h2>
              <p>
                Start with the highest-priority items. Each recommendation is
                based on your resume analysis.
              </p>
            </div>
            <span className="improvements-count">
              {recommendationCount}{" "}
              {recommendationCount === 1 ? "recommendation" : "recommendations"}
            </span>
          </div>
          {!recommendationCount && (
            <div className="improvement-empty">
              <Check size={22} aria-hidden="true" />
              <div>
                <h3>No improvements flagged</h3>
                <p>
                  All active checks passed. Review your resume for accuracy
                  before applying.
                </p>
              </div>
            </div>
          )}
          <div className="improvements-list">
            {actions.map((c) => (
              <article className="improvement-item" key={c.name}>
                <div className="improvement-meta">
                  <span className={"priority-badge " + c.priority}>
                    {c.priority} priority
                  </span>
                  <span className="improvement-score">{c.percent}% score</span>
                </div>
                <h3>{c.name}</h3>
                <small>{c.location}</small>
                <div className="improvement-evidence">
                  <span>What we found</span>
                  <p>{c.evidence}</p>
                </div>
                <div className="improvement-action">
                  <span>What to improve</span>
                  <p>{c.action}</p>
                  {c.name === "Skill match" && r.required.length > 0 && (
                    <p>Missing required skills: {r.required.join(", ")}.</p>
                  )}
                </div>
              </article>
            ))}
            {weakSkills.length > 0 && (
              <article className="improvement-item">
                <div className="improvement-meta">
                  <span className="priority-badge Optional">
                    Additional suggestion
                  </span>
                  <span className="improvement-score">Not scored</span>
                </div>
                <h3>Strengthen your skill evidence</h3>
                <small>Experience and Projects</small>
                <div className="improvement-evidence">
                  <span>What we found</span>
                  <p>
                    These skills were mentioned, but no action example was
                    detected: {weakSkills.join(", ")}.
                  </p>
                </div>
                <div className="improvement-action">
                  <span>What to improve</span>
                  <p>
                    If you actually used these skills, describe the task, tool
                    and real result. Example: Built [project] using [skill] to
                    achieve [verified result].
                  </p>
                </div>
              </article>
            )}
          </div>
          <p className="improvement-note">
            Only add accurate, verifiable skills and achievements. These
            suggestions are not hiring predictions.
          </p>
        </section>
      </div>
    </motion.main>
  );
}
export default function Home() {
  const [dark, theme] = useState(false),
    [file, setFile] = useState<File>(),
    [job, mode] = useState(false),
    [jd, edit] = useState(""),
    [error, warn] = useState(""),
    [busy, status] = useState(""),
    [report, show] = useState<Report>(),
    [drag, hover] = useState(false);
  const accounts = useAccounts();
  const [signed, sign] = useState(false),
    [save, keep] = useState(false),
    [tracking, track] = useState(false),
    [resume, nameResume] = useState(""),
    [names, setNames] = useState<string[]>([]);
  useEffect(() => {
    if (!accounts) return;
    const query = new URLSearchParams(location.search);
    const review = query.get("review");
    const jobId = query.get("job");
    const version = query.get("version");
    const controller = new AbortController();
    const options = {
      credentials: "include" as const,
      signal: controller.signal,
    };
    fetch(api + "/me", options)
      .then(async (r) => {
        sign(r.ok);
        if (r.ok)
          void fetch(api + "/resumes", options)
            .then(async (response) => {
              if (response.ok)
                setNames(
                  (await response.json()).map((r: { name: string }) => r.name),
                );
            })
            .catch(() => {});
        if (!review && !jobId) return;
        if (
          !/^\d+$/.test(review || jobId || "") ||
          (version && !/^\d+$/.test(version))
        )
          throw Error();
        if (!r.ok) throw Error();
        const path = review
          ? "/history/" + review + "/job"
          : "/jobs/" + jobId + (version ? "?version=" + version : "");
        const saved = await fetch(api + path, options);
        if (!saved.ok) throw Error();
        const data = await saved.json();
        edit(data.job);
        mode(true);
        history.replaceState(null, "", "/");
      })
      .catch(() => {
        if ((review || jobId) && !controller.signal.aborted)
          warn("Cannot load this saved job. Check your account and review.");
      });
    return () => controller.abort();
  }, [accounts]);
  const input = useRef<HTMLInputElement>(null);
  function choose(f?: File) {
    warn("");
    setFile(undefined);
    if (!f) return;
    if (!/\.(pdf|docx)$/i.test(f.name) || !f.size || f.size > 10485760)
      return warn("Choose a nonempty PDF or DOCX up to 10 MB.");
    setFile(f);
  }
  async function run() {
    let timer: number | undefined;
    const controller = new AbortController();
    warn("");
    try {
      status("Preparing document…");
      const f = file;
      if (!f) throw Error("Choose your resume first.");
      const description = job ? jd.trim() : "";
      if (job && !z.string().min(2).safeParse(description).success)
        throw Error("Add a job description.");
      const bytes = new TextEncoder().encode(description);
      const token = crypto.randomUUID();
      status("Sending to analyzer…");
      timer = window.setInterval(async () => {
        try {
          const response = await fetch(api + "/progress/" + token, {
            credentials: "include",
            signal: controller.signal,
            cache: "no-store",
          });
          const { stage } = await response.json();
          if (stage && !controller.signal.aborted) status(stage + "…");
        } catch {
          /* The analysis response remains authoritative. */
        }
      }, 400);
      const res = await fetch(
        api + "/analyze/" + f.name.split(".").pop()?.toLowerCase(),
        {
          method: "POST",
          credentials: "include",
          headers: {
            ...(save && tracking
              ? { "X-Resume-Name": encodeURIComponent(resume.trim()) }
              : {}),
            "X-SkillLens": save ? "save" : "guest",
            "X-Progress-ID": token,
            "X-Job-Bytes": String(bytes.length),
          },
          body: new Blob([bytes, f]),
        },
      );
      const data = await res.json();
      if (!res.ok)
        throw Error(
          typeof data.detail === "string"
            ? data.detail
            : "Check the file and job description.",
        );
      show(data);
      window.scrollTo(0, 0);
    } catch (e) {
      warn(
        e instanceof TypeError
          ? "Cannot reach the analysis service. Retry when it is running."
          : (e as Error).message,
      );
    } finally {
      controller.abort();
      window.clearInterval(timer);
      status("");
    }
  }
  return (
    <div className={dark ? "dark shell" : "shell"}>
      <header>
        <nav>
          <button
            className="brand"
            onClick={() => {
              show(undefined);
              window.scrollTo(0, 0);
            }}
          >
            <ScanSearch />
            SkillLens
          </button>
          {!report && (
            <>
              <a className="hidden sm:block" href="#how">
                How it works
              </a>
              <a className="hidden sm:block" href="#faq">
                FAQ
              </a>
            </>
          )}
          {accounts && <Link href="/account">Account</Link>}
          <button aria-label="Toggle theme" onClick={() => theme(!dark)}>
            {dark ? <Sun /> : <Moon />}
          </button>
        </nav>
      </header>
      {report ? (
        <Results
          r={report}
          reset={() => {
            show(undefined);
            window.scrollTo(0, 0);
          }}
        />
      ) : (
        <main>
          <div className="hero">
            <div>
              <div className="eyebrow">
                <ShieldCheck size={16} /> PRIVATE RESUME CHECKER
              </div>
              <h1>
                See your resume
                <br />
                through a <em>clearer lens.</em>
              </h1>
              <p className="lead">
                Find formatting issues, spot missing skills and see how your
                experience lines up with a job. Get a score you can explain.
              </p>
              <div className="flex flex-wrap gap-5 my-6 text-sm font-medium">
                {["No sign-up", "Free PDF report"].map((x) => (
                  <span className="flex gap-2" key={x}>
                    <Check size={19} color="#10986c" />
                    {x}
                  </span>
                ))}
              </div>
            </div>
            <section className="card upload" id="analyzer">
              <h2>Analyze your resume</h2>
              <div className="tabs">
                {["General review", "Job match"].map((t, i) => (
                  <button
                    key={t}
                    aria-pressed={job === !!i}
                    onClick={() => mode(!!i)}
                  >
                    {t}
                  </button>
                ))}
              </div>
              <input
                hidden
                ref={input}
                type="file"
                accept=".docx,.pdf"
                onChange={(e) => {
                  choose(e.target.files?.[0]);
                  e.target.value = "";
                }}
              />
              <button
                className={"drop " + (drag ? "drag" : "")}
                onClick={() => input.current?.click()}
                onDragOver={(e) => {
                  e.preventDefault();
                  hover(true);
                }}
                onDragLeave={() => hover(false)}
                onDrop={(e) => {
                  e.preventDefault();
                  hover(false);
                  choose(e.dataTransfer.files[0]);
                }}
              >
                {file ? <FileText /> : <CloudUpload />}
                <strong className="break-all">
                  {file ? file.name : "Drop your resume here"}
                </strong>
                <span>
                  {file
                    ? Math.ceil(file.size / 1024) + " KB · Replace file"
                    : "or click to browse"}
                </span>
                <small>PDF or DOCX · Up to 10 MB</small>
              </button>
              {file && (
                <button className="mt-2" onClick={() => choose()}>
                  <X size={16} /> Remove
                </button>
              )}
              {job && (
                <label className="block mt-4">
                  Job description
                  <textarea
                    maxLength={6000}
                    value={jd}
                    onChange={(e) => edit(e.target.value)}
                    placeholder="Paste responsibilities and required skills…"
                  />
                </label>
              )}
              {signed && (
                <label className="flex items-center text-sm gap-2 mt-4">
                  <input
                    type="checkbox"
                    style={{ width: "auto" }}
                    checked={save}
                    onChange={(e) => {
                      keep(e.target.checked);
                      track(false);
                    }}
                  />
                  Save review and job text to my account
                </label>
              )}
              {signed && save && (
                <div className="mt-3">
                  <label className="flex items-center gap-2 text-sm">
                    <input
                      type="checkbox"
                      style={{ width: "auto" }}
                      checked={tracking}
                      onChange={(e) => track(e.target.checked)}
                    />
                    Track resume versions
                  </label>
                  {tracking && (
                    <>
                      <label>
                        Resume name
                        <input
                          list="resumes"
                          maxLength={60}
                          value={resume}
                          onChange={(e) => nameResume(e.target.value)}
                          placeholder="Choose or enter a name"
                        />
                      </label>
                      <datalist id="resumes">
                        {names.map((n) => (
                          <option key={n} value={n} />
                        ))}
                      </datalist>
                      <small>
                        Use the same name to group revisions. We keep a private
                        file fingerprint, never the file. Different bytes create
                        a new version.
                      </small>
                    </>
                  )}
                </div>
              )}
              {error && <p role="alert">{error}</p>}
              <button
                className="primary w-full mt-5"
                disabled={!!busy || (save && tracking && !resume.trim())}
                onClick={() => run()}
              >
                {busy ? (
                  <>
                    <LoaderCircle className="animate-spin" />
                    <span role="status">{busy}</span>
                  </>
                ) : (
                  <>
                    Analyze resume <ArrowRight size={19} />
                  </>
                )}
              </button>
              <small className="upload-privacy">
                <LockKeyhole size={14} aria-hidden="true" />
                <span>
                  {process.env.NEXT_PUBLIC_HOSTED === "1"
                    ? "Processed on the server. Original files are not saved."
                    : "Processed locally. Original files are not saved."}{" "}
                  <Link className="link" href="/privacy">
                    Privacy
                  </Link>
                </span>
              </small>
              {accounts === false && (
                <small className="block text-center mt-2">
                  Account saving is temporarily unavailable.
                </small>
              )}
            </section>
          </div>
          <section id="how">
            <h2>How it works</h2>
            <div className="grid md:grid-cols-3 gap-7 mt-7">
              {steps.map(([Icon, title, desc], i) => (
                <div key={title}>
                  <div className="flex items-center justify-between mb-4">
                    <Icon className="accent" />
                    <small>0{i + 1}</small>
                  </div>
                  <h3>{title}</h3>
                  <p>{desc}</p>
                </div>
              ))}
            </div>
          </section>
          <section id="faq">
            <h2>Frequently asked questions</h2>
            <details>
              <summary>What does my score mean?</summary>A weighted estimate for
              your own review. It cannot predict hiring outcomes or reproduce an
              employer’s ATS.
            </details>
            <details>
              <summary>Which files work best?</summary>Use English text,
              standard headings and one column.{" "}
              {process.env.NEXT_PUBLIC_HOSTED === "1" ? (
                "Use text PDFs or DOCX. OCR and semantic comparisons are unavailable. Job hints use keyword matching only."
              ) : (
                <>
                  Local English OCR can read up to three scanned pages when
                  installed. Grammar and spelling hints use limited rules. Job
                  duty hints are unscored. Local MiniLM compares filtered work
                  phrases when available. The PDF and saved reviews retain
                  lexical findings only.
                </>
              )}
            </details>
            <details>
              <summary>Where does my data go?</summary>
              {process.env.NEXT_PUBLIC_HOSTED === "1"
                ? "To this hosted server for in-memory analysis."
                : "Only to the local API."}
              Close the tab to discard guest results. Downloaded reports stay on
              your device.
            </details>
          </section>
        </main>
      )}
      <footer className="flex gap-6 flex-wrap">
        SkillLens · Personal resume feedback only{" "}
        <Link href="/about">About</Link>
        <Link href="/privacy">Privacy</Link>
        <Link href="/terms">Terms</Link>
      </footer>
    </div>
  );
}
