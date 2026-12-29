import "./globals.css";
export const metadata = {
  title: "SkillLens · Resume review",
  description: "Private local resume feedback",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
