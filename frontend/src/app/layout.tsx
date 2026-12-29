import { Capabilities } from "./capabilities";
import "./globals.css";
export const metadata = {
  title: "SkillLens · Resume review",
  description: "Resume feedback",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <Capabilities>{children}</Capabilities>
      </body>
    </html>
  );
}
