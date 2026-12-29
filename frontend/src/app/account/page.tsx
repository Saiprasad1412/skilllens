"use client";
import { AccountRequired } from "../capabilities";
import { useEffectEvent, useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import Link from "next/link";

type Login = { email: string; password: string };
type Item = {
  id: number;
  label: string;
  resume_name: string | null;
  resume_version: number | null;
  job: string;
  created_at: string;
  findings: {
    score: number;
    version: string;
    skillEvidence?: {
      examples: Record<string, string[]>;
      mentionedOnly: string[];
    };
    categories: {
      name: string;
      percent: number;
      evidence: string;
      action: string;
    }[];
  };
};
async function request(
  path: string,
  method = "GET",
  body?: Record<string, string>,
) {
  const res = await fetch(
    (process.env.NEXT_PUBLIC_HOSTED === "1" ? "" : "http://127.0.0.1:8100") +
      "/api/v1/" +
      path,
    {
      credentials: "include",
      method,
      headers: { "X-SkillLens": "1", "Content-Type": "application/json" },
      body: body ? JSON.stringify(body) : undefined,
    },
  );
  const data = await res.json();
  if (!res.ok) throw Error(data.detail);
  return data;
}
export default function AccountPage() {
  return (
    <AccountRequired>
      <Account />
    </AccountRequired>
  );
}
function Account() {
  const { register, handleSubmit, reset } = useForm<Login>();
  const [signup, setSignup] = useState(false),
    [email, user] = useState(""),
    [error, warn] = useState(""),
    [busy, setBusy] = useState(true);
  const [history, items] = useState<Item[]>([]),
    [selected, pick] = useState<number[]>([]);
  const [name, setName] = useState(""),
    [query, setQuery] = useState(""),
    [more, setMore] = useState(false);
  const [resumes, setResumes] = useState<
    { id: number; name: string; latest: number }[]
  >([]);
  async function load(q: string, previous: Item[] = []) {
    const params = new URLSearchParams({ q, limit: "11" });
    if (previous.length) params.set("before", String(previous.at(-1)!.id));
    const rows: Item[] = await request("history?" + params);
    setMore(rows.length > 10);
    items([...previous, ...rows.slice(0, 10)]);
    setQuery(q);
    if (!previous.length) pick([]);
  }
  async function act(fn: () => Promise<void>) {
    setBusy(true);
    warn("");
    try {
      await fn();
    } catch (e) {
      warn((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function refresh(q: string) {
    await populate(q, await request("me"));
  }
  async function populate(
    q: string,
    data: { email: string; display_name: string },
  ) {
    user(data.email);
    setName(data.display_name);
    setResumes(await request("resumes"));
    await load(q);
  }
  const initialLoad = useEffectEvent(
    (data: { email: string; display_name: string }) => populate("", data),
  );
  useEffect(() => {
    request("me")
      .then((data) => initialLoad(data))
      .catch((e: Error) => {
        if (e.message !== "Sign in first.") warn(e.message);
      })
      .finally(() => setBusy(false));
  }, []);
  const pair = selected
    .map((id) => history.find((h) => h.id === id)!)
    .filter(Boolean);
  return (
    <div className="shell">
      <main className="max-w-2xl">
        <Link className="link" href="/">
          ← Back to analyzer
        </Link>
        {error && <p role="alert">{error}</p>}
        {busy ? (
          <p>Connecting…</p>
        ) : email ? (
          <>
            <section className="card my-5">
              <h2>My reviews</h2>
              <p className="break-all">
                {name && <strong>{name} · </strong>}
                {email}
              </p>
              <div className="flex gap-4 flex-wrap">
                <Link href="/" className="primary">
                  Analyze a resume
                </Link>
                <Link className="link" href="/jobs">
                  Saved jobs
                </Link>
                <button
                  onClick={() =>
                    act(async () => {
                      await request("logout", "DELETE");
                      location.reload();
                    })
                  }
                >
                  Sign out
                </button>
              </div>
            </section>
            <details className="card my-5">
              <summary>Profile settings</summary>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  const display_name = String(
                    new FormData(e.currentTarget).get("name"),
                  );
                  void act(async () =>
                    setName(
                      (await request("me", "POST", { display_name }))
                        .display_name,
                    ),
                  );
                }}
              >
                <label>
                  Display name
                  <input name="name" maxLength={60} defaultValue={name} />
                </label>
                <button className="primary mt-3">Save profile</button>
              </form>
            </details>
            <details className="card my-5">
              <summary>Privacy and data</summary>
              <p>
                Reviews include scores, skills, findings and job text. Version
                tracking is optional. Forgetting a resume removes its name and
                fingerprints from all versions and keeps your reviews.
              </p>
              {resumes.map((r) => (
                <p className="break-words my-3" key={r.id}>
                  {r.name} · v{r.latest}{" "}
                  <button
                    className="link"
                    onClick={() =>
                      confirm("Forget all versions of " + r.name + "?") &&
                      act(async () => {
                        await request("resumes/" + r.id, "DELETE");
                        await refresh(query);
                      })
                    }
                  >
                    Forget versions
                  </button>
                </p>
              ))}
              <p>
                Clear history removes all reviews, job snapshots and version
                metadata. Your profile and saved jobs stay. Delete account also
                removes saved jobs, profile and sessions. Downloads and backups
                remain separate.
              </p>
              <div className="flex flex-wrap gap-5 mt-4">
                <button
                  className="Critical"
                  onClick={() =>
                    confirm(
                      "Permanently clear all reviews and resume versions?",
                    ) &&
                    act(async () => {
                      await request("history", "DELETE");
                      await refresh("");
                    })
                  }
                >
                  Clear history
                </button>
                <button
                  className="Critical"
                  onClick={() =>
                    confirm(
                      "Permanently delete this account, saved jobs and all reviews?",
                    ) &&
                    act(async () => {
                      await request("me", "DELETE");
                      location.reload();
                    })
                  }
                >
                  Delete account
                </button>
              </div>
            </details>
            <details className="card my-5">
              <summary>Change password</summary>
              <form
                onSubmit={(event) => {
                  event.preventDefault();
                  const fields = new FormData(event.currentTarget);
                  void act(async () => {
                    await request("password", "POST", {
                      current_password: String(fields.get("current")),
                      new_password: String(fields.get("next")),
                    });
                    location.reload();
                  });
                }}
              >
                <p>
                  Changing your password signs you out on all devices. Sign in
                  again with your new password.
                </p>
                <label>
                  Current password
                  <input
                    type="password"
                    name="current"
                    autoComplete="current-password"
                    minLength={12}
                    maxLength={128}
                    required
                  />
                </label>
                <label>
                  New password (12-128 characters)
                  <input
                    type="password"
                    name="next"
                    autoComplete="new-password"
                    minLength={12}
                    maxLength={128}
                    required
                  />
                </label>
                <button className="primary my-5">
                  Change password and sign out
                </button>
              </form>
            </details>
            <form
              className="flex gap-3 items-end mb-4 flex-wrap"
              onSubmit={(e) => {
                e.preventDefault();
                const q = String(new FormData(e.currentTarget).get("q")).trim();
                void act(() => load(q));
              }}
            >
              <label className="flex-1">
                Search reviews
                <input
                  type="search"
                  name="q"
                  defaultValue={query}
                  maxLength={100}
                  placeholder="Title, resume or job text"
                />
              </label>
              <button className="primary">Search</button>
              {query && (
                <button
                  type="button"
                  className="link"
                  onClick={() => act(() => load(""))}
                >
                  Reset
                </button>
              )}
            </form>
            <p>
              {history.length
                ? "Select two reviews of the same type to compare. Use the same job for a meaningful comparison."
                : query
                  ? "No matching reviews."
                  : "No reviews yet. Select Save review when analyzing to keep a copy here."}
            </p>
            {pair.length === 2 && (
              <section className="card">
                <h3>
                  Comparison · #{pair[0].id} → #{pair[1].id}
                </h3>
                {pair[0].job !== pair[1].job ||
                pair[0].findings.version !== pair[1].findings.version ? (
                  <p>These reviews use different criteria.</p>
                ) : (
                  <>
                    <b>
                      {pair[0].findings.score} → {pair[1].findings.score} / 100
                    </b>
                    {pair[0].findings.categories.map((c) => (
                      <p key={c.name}>
                        {c.name} · {c.percent}% →{" "}
                        {
                          pair[1].findings.categories.find(
                            (t) => t.name === c.name,
                          )?.percent
                        }
                        %
                      </p>
                    ))}
                  </>
                )}
              </section>
            )}
            {history.map((h) => (
              <section className="card my-4" key={h.id}>
                <h3 className="break-words">
                  #{h.id} · {h.label} · {h.findings.score}/100
                </h3>
                <p>{new Date(h.created_at).toLocaleString()}</p>
                {h.resume_name && (
                  <p className="break-words">
                    {h.resume_name} · v{h.resume_version}
                  </p>
                )}
                <details>
                  <summary>Rename review</summary>
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      const label = String(
                        new FormData(e.currentTarget).get("label"),
                      );
                      void act(async () => {
                        await request("history/" + h.id, "POST", { label });
                        await load(query);
                      });
                    }}
                  >
                    <label>
                      Review title
                      <input
                        required
                        maxLength={100}
                        name="label"
                        defaultValue={h.label}
                      />
                    </label>
                    <button className="primary my-3">Save title</button>
                  </form>
                </details>
                <div className="flex gap-5">
                  <button
                    className="link"
                    onClick={() =>
                      pick(
                        selected.includes(h.id)
                          ? selected.filter((n) => n !== h.id)
                          : [...selected.slice(-1), h.id],
                      )
                    }
                  >
                    {selected.includes(h.id) ? "Deselect" : "Compare"}
                  </button>
                  <button
                    onClick={() =>
                      confirm("Delete this saved review?") &&
                      act(async () => {
                        await request("history/" + h.id, "DELETE");
                        pick([]);
                        await refresh(query);
                      })
                    }
                  >
                    Delete review
                  </button>
                </div>
                <details>
                  <summary>Saved findings</summary>
                  {h.job && (
                    <a className="link" href={"/?review=" + h.id}>
                      Reuse job description
                    </a>
                  )}
                  <p className="whitespace-pre-wrap break-words">{h.job}</p>
                  {h.findings.skillEvidence && (
                    <div className="my-4">
                      <h3>Skill evidence</h3>
                      <p>
                        Action examples detected:{" "}
                        {Object.keys(h.findings.skillEvidence.examples).join(
                          ", ",
                        ) || "None detected"}
                      </p>
                      <p>
                        Mentioned only:{" "}
                        {h.findings.skillEvidence.mentionedOnly.join(", ") ||
                          "None detected"}
                      </p>
                    </div>
                  )}
                  {h.findings.categories.map((c) => (
                    <article key={c.name}>
                      <b>
                        {c.name} · {c.percent}%
                      </b>
                      <p>{c.evidence}</p>
                      {c.action}
                    </article>
                  ))}
                </details>
              </section>
            ))}
            {more && (
              <button onClick={() => act(() => load(query, history))}>
                Older reviews
              </button>
            )}
          </>
        ) : (
          <form
            className="card max-w-md mx-auto my-10"
            onSubmit={handleSubmit((data) =>
              act(async () => {
                if (signup) await request("register", "POST", data);
                await request("login", "POST", data);
                reset();
                await refresh("");
              }),
            )}
          >
            <h2>{signup ? "Create account" : "Sign in"}</h2>
            <p>
              {process.env.NEXT_PUBLIC_HOSTED === "1"
                ? "Save and compare reviews in your account."
                : "Save and compare reviews on this computer."}
            </p>
            <label>
              Email
              <input
                type="email"
                required
                autoComplete="email"
                {...register("email")}
              />
            </label>
            <label>
              Password
              <input
                type="password"
                minLength={12}
                maxLength={128}
                required
                autoComplete={signup ? "new-password" : "current-password"}
                {...register("password")}
              />
            </label>
            <small>
              12–128 characters. Use a unique password. No email is sent.
            </small>
            {!signup && process.env.NEXT_PUBLIC_HOSTED !== "1" && (
              <Link className="link block mt-3" href="/forgot-password">
                Forgot password?
              </Link>
            )}
            <button className="primary w-full my-5">
              {signup ? "Register" : "Sign in"}
            </button>
            <button
              type="button"
              className="link"
              onClick={() => {
                warn("");
                setSignup(!signup);
              }}
            >
              {signup ? "Already registered? Sign in" : "Create account"}
            </button>
          </form>
        )}
      </main>
    </div>
  );
}
