# SkillLens
Local resume self-review for applicants. Upload an English PDF or DOCX, choose General review or Job match, inspect the evidence and download the PDF. The sample link runs a real synthetic file through FastAPI. Scores do not predict hiring.

## Start on this workstation
Use PowerShell 7 in D:\SkillLens. Run each block in its own terminal. Keep the windows open. All project caches, the Python runtime and the PostgreSQL data directory live under this folder. The launcher pointed to a missing C:\Python312\python.exe so this workspace uses a managed CPython 3.12.16 on D.

1. Optional accounts. The dedicated cluster is already initialized. Skip this block for guest-only use.
```powershell
.\postgres.ps1
```
2. API. For a fresh database only, after PostgreSQL reports ready, run `.\.venv\Scripts\python -m backend.initdb` and `.\.venv\Scripts\python -m alembic upgrade head` after sourcing local.ps1, before starting FastAPI.
```powershell
. .\local.ps1
.\.venv\Scripts\python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8100 --no-access-log
```
3. UI
```powershell
. .\local.ps1
Set-Location frontend
npm.cmd run dev
```
Open http://127.0.0.1:3200 (use this exact host). The API schema is at http://127.0.0.1:8100/openapi.json. PostgreSQL binds to 127.0.0.1:55434. Stop web and API with Ctrl+C. Stop PostgreSQL from the root with `& '.\.local\pg\node_modules\@embedded-postgres\windows-x64\native\bin\pg_ctl.exe' -D .local/db -m fast stop` after sourcing local.ps1.

## Saved jobs
For an existing database on revision 001 or 002, start PostgreSQL, source local.ps1 and run `.\.venv\Scripts\python -m alembic upgrade head` before starting the API. Revision 002 adds jobs and their versions. Revision 003 adds profile and resume metadata.

## Review history and privacy
In Account, search by title, resume name or job text. Older reviews adds ten more matches. Rename review changes only the title. Profile settings lets you set or clear your display name.

In the analyzer, Save review stores findings and the job snapshot. To group versions, also select Track resume versions and enter or choose a name. Reuse the exact name for future uploads. Identical file bytes reuse a version across jobs. Exporting a file again may change its bytes. No original file, filename or extracted resume text is saved.

Privacy and data lets you forget a named resume and its fingerprints while keeping reviews. Deleting one review leaves tracked metadata in place. Clear history removes all reviews and tracked metadata but preserves saved jobs. Delete account removes both libraries, profile and sessions. Remove downloads and backups separately.

Sign in and open Account → Saved jobs. Enter a title (100 characters maximum) and description (6000 maximum). Save job creates version 1. Edit job opens the latest version. Save version keeps earlier text available through Previous version and Next version. Use job or Use saved version copies saved text into Job match. Unsaved edits stay out of that copy. Reload after a conflicting edit.

Delete job removes every version. Each saved review keeps its own job text until you delete the review or account. Account deletion removes both libraries. Avoid sensitive job text on shared devices.

## Account controls
Open Account to change your password. Enter the current password and a different password of 12-128 characters. Sign in again after the change. All existing sessions are revoked. Previously displayed content can remain in open tabs until refreshed.

Under My reviews, expand Saved findings on a job match and choose Reuse job description. Edit the copy before analyzing. Saving a new review is optional. Deleting a review removes its stored job description with it.

## Rebuild dependencies only if missing
Use an existing Python 3.12 interpreter with -B -m venv .venv after creating .local, .tmp and .cache under the project and sourcing local.ps1. Install with `.\.venv\Scripts\python -m pip install -r backend/requirements.lock`. This particular uv-created venv uses `.\.local\bootstrap\bin\uv.exe pip sync backend/requirements.lock` instead. In frontend use npm.cmd ci and .\node_modules\.bin\playwright.cmd install chromium --only-shell. Node 20.18 ran the tests here. Prefer Node 22 for a clean setup. postgres.ps1 downloads local PostgreSQL binaries on first run if missing. Never commit .local or secrets.

## Verification
Run from root with services up. Database tests create and remove synthetic accounts. No real data is required.
```powershell
. .\local.ps1
.\.venv\Scripts\python -m pytest backend/tests -q
Set-Location frontend
.\node_modules\.bin\eslint.cmd src tests
npm.cmd run build
.\node_modules\.bin\playwright.cmd test
```
The production build runs locally with npm.cmd run start after stopping dev. Container packaging is optional and unverified. docker-compose.yml builds a guest-only pair with loopback host bindings. No public deployment, credentials or volume mounts. Docker is absent here. Use only on a host with project-local Docker storage. Before any shared environment, isolate parsing, require TLS and secure cookies, review retention, authentication and dependencies, and test resource limits.

See [architecture](docs/ARCHITECTURE.md), [API](docs/API_DOCUMENTATION.md), [database](docs/DATABASE_SCHEMA.md), [scoring](docs/SCORING_METHODOLOGY.md), [progress](docs/DEVELOPMENT_PROGRESS.md), [test results](docs/TEST_RESULTS.md), [limits](docs/KNOWN_ISSUES.md) and [next steps](docs/NEXT_STEPS.md).

## Offline English OCR

PyMuPDF provides Tesseract. The optional English file is installed locally and ignored by Git. To reproduce from the project root, download the official Apache-2.0 tessdata_fast English file. No document content is sent.

~~~powershell
. ./local.ps1
New-Item -ItemType Directory -Force .local/tessdata | Out-Null
curl.exe -fsSL https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/eng.traineddata -o .local/tessdata/eng.traineddata
.venv/Scripts/python -m pytest backend/tests/test_quality.py -k scan
~~~

The worker checks SHA-256 against ENGLISH in backend/app/parser.py. Review any upstream changes before updating the pin. No automatic downloads. Blank pages or image pages with insufficient text trigger full-page OCR at 150 dpi. Limits are three OCR pages per PDF, 3 million rendered pixels and 3500 pixels per side per page within the 768 MiB worker and 15 second timeout. Each OCR page needs at least 12 English word matches and at most 2% replacement characters. This can miss recognition errors. Inspect the preview and prefer text exports for sparse pages.

## Synthetic password recovery

With PostgreSQL running, source local.ps1 and run `.\.venv\Scripts\python -m alembic upgrade head` for revision 004. In the API terminal explicitly source `. .\recovery-dev.ps1` before the usual uvicorn command to enable recovery. Use the same setup in the Playwright terminal to include the recovery test. A fresh shell with local.ps1 alone leaves it off.

Use Forgot password on /account for an @example.test account. The private .local/recovery mailbox contains a file named by SHA-256 of the lowercase email (UTF-8). Open the newest matching file privately, paste its contents into the masked code field within ten minutes and delete the file. Avoid shared clipboard history and recordings. No mail is sent. Old messages can remain on disk until removed or replaced, even after expiry. Only use on a trusted single-user workstation.

## Optional semantic duty hints

Run from the project root after sourcing local.ps1. The workstation already has the optional libraries in .venv and both pinned artifacts in .cache. For a fresh setup use backend/requirements-semantic.txt alongside the base dependencies and provision the two files listed in [scoring](docs/SCORING_METHODOLOGY.md). Run .venv/Scripts/python -m backend.probe_embeddings to verify locally. No runtime downloads or remote inference. Set $env:SKILLLENS_MINILM="0" before API startup to disable. For a demo use graduate.docx and enter "Required: Python. Develop Python APIs." in Job match. Set $env:TEST_MINILM="1" when running Playwright to require the live model.
