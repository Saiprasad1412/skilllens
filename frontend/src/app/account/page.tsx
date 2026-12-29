"use client";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import Link from "next/link";

type Login = { email: string; password: string };
type Item = {
  id: number;
  label: string;
  job: string;
  created_at: string;
  findings: {
    score: number;
    version: string;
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
  const res = await fetch("http://127.0.0.1:8100/api/v1/" + path, {
    credentials: "include",
    method,
    headers: { "X-SkillLens": "1", "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await res.json();
  if (!res.ok) throw Error(data.detail);
  return data;
}
export default function Account() {
  const { register, handleSubmit, reset } = useForm<Login>();
  const [signup, setSignup] = useState(false),
    [email, user] = useState(""),
    [error, warn] = useState(""),
    [busy, setBusy] = useState(true);
  const [history, items] = useState<Item[]>([]),
    [selected, pick] = useState<number[]>([]);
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
  async function refresh() {
    const data = await request("me");
    user(data.email);
    items(await request("history"));
  }
  useEffect(() => {
    request("me")
      .then((data) => {
        user(data.email);
        return request("history");
      })
      .then(items)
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
              <p className="break-all">{email}</p>
              <div className="flex gap-4 flex-wrap">
                <Link href="/" className="primary">
                  New review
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
            </section>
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
            <p>
              {history.length
                ? "Select two reviews of the same type to compare. Use the same job for a meaningful comparison."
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
                <h3>
                  #{h.id} · {h.label} · {h.findings.score}/100
                </h3>
                <p>{new Date(h.created_at).toLocaleString()}</p>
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
                        await refresh();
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
            {history.length > 0 && history.length % 30 === 0 && (
              <button
                onClick={() =>
                  act(async () => {
                    const more = await request(
                      "history?before=" + history.at(-1)?.id,
                    );
                    if (!more.length) warn("End of history.");
                    items([...history, ...more]);
                  })
                }
              >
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
                await refresh();
              }),
            )}
          >
            <h2>{signup ? "Create account" : "Sign in"}</h2>
            <p>Save and compare reviews on this computer.</p>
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
              12–128 characters. Use a unique password. No email recovery is
              configured.
            </small>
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
