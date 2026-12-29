"use client";
import { AccountRequired } from "../capabilities";
import Link from "next/link";
import { useEffect, useState } from "react";

type Summary = {
  id: number;
  title: string;
  version: number;
  updated_at: string;
};
type Draft = { title: string; job: string; id?: number; version?: number };
const blank: Draft = { title: "", job: "" };
async function request(path = "", method = "GET", body?: Draft) {
  const response = await fetch(
    (process.env.NEXT_PUBLIC_HOSTED === "1" ? "" : "http://127.0.0.1:8100") +
      "/api/v1/jobs" +
      path,
    {
      credentials: "include",
      method,
      headers: { "Content-Type": "application/json", "X-SkillLens": "1" },
      body: body && JSON.stringify(body),
    },
  );
  const result = await response.json();
  if (!response.ok) throw Error(result.detail);
  return result;
}

export default function JobsPage() {
  return (
    <AccountRequired>
      <Jobs />
    </AccountRequired>
  );
}
function Jobs() {
  const [rows, setRows] = useState<Summary[]>([]);
  const [draft, setDraft] = useState<Draft>(blank);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");
  const [more, setMore] = useState(false);
  async function run(action: () => Promise<void>) {
    setBusy(true);
    setError("");
    try {
      await action();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  function display(batch: Summary[], previous: Summary[] = []) {
    setRows([...previous, ...batch]);
    setMore(batch.length === 30);
  }
  useEffect(() => {
    let live = true;
    request()
      .then((batch) => {
        if (live) display(batch);
      })
      .catch((e) => {
        if (live) setError(e.message);
      })
      .finally(() => {
        if (live) setBusy(false);
      });
    return () => {
      live = false;
    };
  }, []);
  const latest = rows.find((row) => row.id === draft.id)?.version;
  const historical = latest !== draft.version;
  return (
    <div className="shell">
      <main className="max-w-2xl">
        <Link className="link" href="/account">
          ← Account
        </Link>
        <h1>Saved jobs</h1>
        <p>Each edit saves a new version. Reviews keep their own copy.</p>
        {error && <p role="alert">{error}</p>}
        <fieldset disabled={busy}>
          <form
            className="card my-5 space-y-3"
            onSubmit={(event) => {
              event.preventDefault();
              run(async () => {
                const { id, title, job, version } = draft;
                await request(id ? "/" + id : "", "POST", {
                  title,
                  job,
                  version,
                });
                setDraft(blank);
                display(await request());
              });
            }}
          >
            <h2>
              {draft.id
                ? "Version " + draft.version + " of " + latest
                : "New job"}
            </h2>
            <label className="block">
              Job title
              <input
                className="block w-full border rounded-lg p-2"
                required
                maxLength={100}
                readOnly={historical}
                value={draft.title}
                onChange={(e) => setDraft({ ...draft, title: e.target.value })}
              />
            </label>
            <label className="block">
              Job description
              <textarea
                required
                maxLength={6000}
                rows={7}
                readOnly={historical}
                value={draft.job}
                onChange={(e) => setDraft({ ...draft, job: e.target.value })}
              />
            </label>
            <div className="flex flex-wrap gap-4">
              {!historical && (
                <button
                  className="primary"
                  disabled={!draft.title.trim() || !draft.job.trim()}
                >
                  {draft.id ? "Save version" : "Save job"}
                </button>
              )}
              {draft.id && (
                <>
                  <button type="button" onClick={() => setDraft(blank)}>
                    Close
                  </button>
                  {[-1, 1].map((delta) => {
                    const v = (draft.version || 1) + delta;
                    return (
                      v > 0 &&
                      v <= (latest || 1) && (
                        <button
                          key={delta}
                          type="button"
                          onClick={() =>
                            run(async () =>
                              setDraft(
                                await request("/" + draft.id + "?version=" + v),
                              ),
                            )
                          }
                        >
                          {delta < 0 ? "Previous version" : "Next version"}
                        </button>
                      )
                    );
                  })}
                  <Link
                    className="link"
                    href={"/?job=" + draft.id + "&version=" + draft.version}
                  >
                    Use saved version
                  </Link>
                </>
              )}
            </div>
          </form>
          {rows.map((row) => (
            <section className="card my-4" key={row.id}>
              <h2 className="break-words">{row.title}</h2>
              <p>
                Version {row.version} ·{" "}
                {new Date(row.updated_at).toLocaleString()}
              </p>
              <div className="flex flex-wrap gap-4">
                <Link
                  className="link"
                  href={"/?job=" + row.id + "&version=" + row.version}
                >
                  Use job
                </Link>
                <button
                  onClick={() =>
                    run(async () => {
                      setDraft(await request("/" + row.id));
                      window.scrollTo(0, 0);
                    })
                  }
                >
                  Edit job
                </button>
                <button
                  className="Critical"
                  onClick={() =>
                    confirm(
                      "Delete this job and all its versions? Saved reviews will stay.",
                    ) &&
                    run(async () => {
                      await request("/" + row.id, "DELETE");
                      if (draft.id === row.id) setDraft(blank);
                      setRows(rows.filter((r) => r.id !== row.id));
                    })
                  }
                >
                  Delete job
                </button>
              </div>
            </section>
          ))}
          {more && (
            <button
              onClick={() =>
                run(async () =>
                  display(
                    await request(
                      "?before=" + (rows.at(-1)?.id || Number.MAX_SAFE_INTEGER),
                    ),
                    rows,
                  ),
                )
              }
            >
              Older jobs
            </button>
          )}
        </fieldset>
      </main>
    </div>
  );
}
