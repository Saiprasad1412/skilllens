import "./globals.css";
export const metadata = {
  title: "SkillLens · Resume review",
  description: "Resume feedback",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        {process.env.NEXT_PUBLIC_HOSTED === "1" && (
          <aside
            style={{
              background: "#132949",
              color: "white",
              padding: "12px",
              textAlign: "center",
            }}
          >
            Hosted demo · Use synthetic data only. Files and job text are
            processed on the server. Raw files are never saved. Accounts and
            saving are disabled unless a database is configured. No password
            recovery.
          </aside>
        )}
        {children}
      </body>
    </html>
  );
}
