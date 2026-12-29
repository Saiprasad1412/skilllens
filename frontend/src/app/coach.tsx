"use client";
import { useState } from "react";
type Evidence = {
  skills: string[];
  sections: Record<string, string>;
  required: string[];
  preferred: string[];
};
const roles: Record<string, string[]> = {
  "Data analyst": ["SQL", "Tableau", "Power BI", "Excel", "Data Analysis"],
  "Backend developer": ["SQL", "PostgreSQL", "FastAPI", "Node.js", "Django"],
  "Frontend developer": ["React", "TypeScript", "CSS", "JavaScript"],
  "Machine learning engineer": [
    "Machine Learning",
    "PyTorch",
    "TensorFlow",
    "Natural Language Processing",
  ],
  "Marketing specialist": [
    "SEO",
    "Digital Marketing",
    "Content Marketing",
    "Google Analytics",
  ],
  "HR coordinator": ["Recruitment", "Human Resources", "Payroll", "Onboarding"],
  "Finance analyst": [
    "Budgeting",
    "Forecasting",
    "Accounting",
    "Financial Modeling",
  ],
};
export default function Coach({ r }: { r: Evidence }) {
  const lines = [
    r.sections.Experience,
    r.sections.Projects,
    r.sections.Achievements,
  ]
    .filter(Boolean)
    .join("\n")
    .split("\n")
    .filter(Boolean);
  const [index, select] = useState(0);
  const source = lines[index] || "";
  const rewrite = source
    .replace(
      /^responsible for (manag|creat|improv|implement|design|develop|test|maintain)ing\b/i,
      (_, v: string) => v[0].toUpperCase() + v.slice(1) + "ed",
    )
    .replace(/^responsible for building\b/i, "Built");
  const matches = Object.entries(roles)
    .map(([name, s]) => ({ name, hits: s.filter((t) => r.skills.includes(t)) }))
    .filter((x) => x.hits.length >= 2)
    .sort((a, b) => b.hits.length - a.hits.length)
    .slice(0, 2);
  return (
    <details className="card">
      <summary>Writing & interview practice</summary>
      <p>
        Local templates based on your text. Verify every fact and replace
        brackets before using.
      </p>
      {r.skills.length > 0 && (
        <>
          <h3>Summary starter</h3>
          <p>
            Skills include {r.skills.slice(0, 4).join(", ")}.{" "}
            {source || "[Add one verified example of your work.]"}
          </p>
        </>
      )}
      {source && (
        <>
          <h3>Work example</h3>
          <select
            className="w-full my-3 rounded border p-2"
            aria-label="Work example"
            value={index}
            onChange={(e) => select(Number(e.target.value))}
          >
            {lines.map((l, i) => (
              <option key={i} value={i}>
                {l.slice(0, 90)}
              </option>
            ))}
          </select>
          <p>
            {rewrite.replace(/[.]$/, "")} — [add a verified result or scope].
          </p>
          <h3>Interview question</h3>
          <p>
            For “{source}”, what did you own, what trade-off did you make and
            how did you check the result?
          </p>
        </>
      )}
      {matches.length > 0 && (
        <>
          <h3>Roles to explore</h3>
          {matches.map((m) => (
            <p key={m.name}>
              {m.name} · shared skills: {m.hits.join(", ")}
            </p>
          ))}
        </>
      )}
      {[...r.required, ...r.preferred].slice(0, 3).map((t) => (
        <p key={t}>
          <b>{t}</b> · If this is new to you, complete a beginner exercise and
          document the result. Add it only after you can explain what you did.
        </p>
      ))}
    </details>
  );
}
