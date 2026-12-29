"use client";
import { createContext, useContext, useEffect, useState } from "react";
import Link from "next/link";

const hosted = process.env.NEXT_PUBLIC_HOSTED === "1";
const Accounts = createContext<boolean | null>(hosted ? null : true);
export const useAccounts = () => useContext(Accounts);

export function Capabilities({ children }: { children: React.ReactNode }) {
  const [enabled, setEnabled] = useState<boolean | null>(null);
  useEffect(() => {
    if (!hosted) return;
    fetch("/api/v1/capabilities", {
      cache: "no-store",
      signal: AbortSignal.timeout(20000),
    })
      .then(async (r) => setEnabled(r.ok && (await r.json()).accounts === true))
      .catch(() => setEnabled(false));
  }, []);
  if (!hosted) return children;
  return <Accounts.Provider value={enabled}>{children}</Accounts.Provider>;
}

export function AccountRequired({ children }: { children: React.ReactNode }) {
  const enabled = useAccounts();
  return enabled ? (
    children
  ) : (
    <main>
      <p role="status">
        {enabled === null
          ? "Checking account availability…"
          : "Accounts are temporarily unavailable. Guest reviews still work."}
      </p>
      <Link className="link" href="/">
        Return to guest review
      </Link>
    </main>
  );
}
