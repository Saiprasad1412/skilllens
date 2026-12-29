"use client";
import Link from "next/link";
import { useState, type FormEvent } from "react";

export default function Recovery() {
  return process.env.NEXT_PUBLIC_HOSTED === "1" ? (
    <p>Password recovery is unavailable.</p>
  ) : (
    <DevelopmentRecovery />
  );
}
function DevelopmentRecovery() {
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [done, setDone] = useState(false);
  async function submit(
    event: FormEvent<HTMLFormElement>,
    action: "request" | "reset",
  ) {
    event.preventDefault();
    const form = event.currentTarget;
    const body = JSON.stringify(Object.fromEntries(new FormData(form)));
    form.reset();
    setBusy(true);
    setMessage("");
    try {
      const response = await fetch(
        (process.env.NEXT_PUBLIC_HOSTED === "1"
          ? ""
          : "http://127.0.0.1:8100") +
          "/api/v1/recovery/" +
          action,
        {
          method: "POST",
          credentials: "include",
          headers: { "Content-Type": "application/json", "X-SkillLens": "1" },
          body,
        },
      );
      if (!response.ok) {
        setMessage((await response.json()).detail);
        return;
      }
      setDone(action === "reset");
      setMessage(
        action === "request"
          ? "If eligible, your code is in the private local mailbox. Use the latest code within ten minutes."
          : "Password updated. All sessions ended. Sign in again.",
      );
    } catch {
      setMessage("Cannot reach the local service. Try again.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="shell">
      <main className="max-w-lg">
        <Link className="link" href="/account">
          ← Back to sign in
        </Link>
        <section className="card my-5">
          <h2>Reset password</h2>
          <p>
            Local development only. Use a synthetic @example.test account. No
            email is sent.
          </p>
          {!done && (
            <form method="post" onSubmit={(e) => submit(e, "request")}>
              <label>
                Email
                <input required type="email" name="email" maxLength={254} />
              </label>
              <button disabled={busy} className="primary my-3">
                Request code
              </button>
            </form>
          )}
          <p role="status">{message}</p>
          {!done && (
            <form
              method="post"
              className="mt-5"
              onSubmit={(e) => submit(e, "reset")}
            >
              <label>
                Recovery code
                <input
                  required
                  type="password"
                  autoComplete="off"
                  name="token"
                  maxLength={128}
                />
              </label>
              <label>
                New password
                <input
                  required
                  type="password"
                  autoComplete="new-password"
                  name="password"
                  minLength={12}
                  maxLength={128}
                />
              </label>
              <small>Choose a different password of 12–128 characters.</small>
              <button disabled={busy} className="primary w-full mt-4">
                Update password
              </button>
            </form>
          )}
        </section>
      </main>
    </div>
  );
}
