import Link from "next/link";
import { notFound } from "next/navigation";
const pages = {
  about: [
    "About SkillLens",
    "Use SkillLens to review a resume before applying. The checker reads English PDF and DOCX files, looks for common headings and compares distinct skills with a job description.",
    "Review the extracted text first. A missed heading or unusual layout can change the result. The score breakdown shows how much each active check contributes.",
  ],
  privacy: [
    "Privacy",
    "The browser sends your document and optional job text to the analysis server. Guest files are processed in memory. No external AI or tracking service receives your content.",
    "Signing up stores your email, password hash and session record in PostgreSQL when accounts are enabled. Save review stores findings, detected skills and job text. Your display name is optional. Tracking versions also saves a resume name and private file fingerprint. Original files and extracted text are discarded. Account → Privacy and data lets you forget versions, clear reviews or delete the account. Saved jobs are separate from review snapshots. Downloads and database backups require separate removal. Only use this instance on a trusted device.",
  ],
  terms: [
    "Terms of use",
    "Only upload documents you have permission to process. Use the results for your own writing and career development. Do not use them for candidate screening or employment decisions.",
    "Scores reflect limited, configurable rules. They cannot guarantee interviews or reproduce an employer’s screening process. Check the text, examples and advice against your own experience before applying.",
  ],
};
export function generateStaticParams() {
  return Object.keys(pages).map((info) => ({ info }));
}
export default async function Info({
  params,
}: {
  params: Promise<{ info: string }>;
}) {
  const { info } = await params;
  if (!Object.hasOwn(pages, info)) notFound();
  const [title, ...paragraphs] = pages[info as keyof typeof pages];
  return (
    <div className="shell">
      <main className="max-w-2xl">
        <Link className="link" href="/">
          ← SkillLens
        </Link>
        <h1>{title}</h1>
        {paragraphs.map((p) => (
          <p key={p} className="lead my-6">
            {p}
          </p>
        ))}
      </main>
    </div>
  );
}
