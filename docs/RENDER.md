# SkillLens on Render

Use the root render.yaml from the reviewed commit on main. Confirm the Blueprint lists one free Docker web service and zero databases. Keep automatic deploys off. Render supplies PORT and RENDER_EXTERNAL_URL. Use the assigned HTTPS onrender.com domain only. Leave DATABASE_URL, SKILLLENS_APP_KEY and SKILLLENS_INIT_EMPTY_DB unset for the guest demo. Never copy workstation secrets, database files, model caches or recovery settings.

The build exports Next.js with NEXT_PUBLIC_HOSTED=1. Only the export enters the Python runtime. Keep this flag and SKILLLENS_HOSTED unset for the normal Windows scripts. The API serves the export and /api/v1 on one origin. GET /healthz checks process availability. After startup, open the homepage, run Analyze synthetic sample, download its report and verify that account actions are unavailable. Use synthetic documents only.

The free service shares 750 monthly hours. Allow for cold starts. Budget for 512 MiB and 0.1 CPU with one Uvicorn worker, one analysis at a time, a 256 MiB parser address space cap, 15 seconds each for upload and parsing, and 30 mutations per minute across clients. OCR and embeddings are disabled. Prefer small English text PDFs or DOCX. Guest content is processed in memory. The application does not save original files. Provider request metadata may still be logged.

## Optional dedicated database

Only use a new empty Render PostgreSQL database (Postgres 15+). Free databases expire after 30 days. Keep the public demo guest-only unless storage and retention have been arranged. Set the internal DATABASE_URL and a stable, randomly generated SKILLLENS_APP_KEY of at least 32 characters as runtime secrets. Set SKILLLENS_INIT_EMPTY_DB=1 for first boot, then remove that flag. Startup runs Alembic only on an empty database with explicit opt-in. Subsequent starts require the current revision. Accounts use secure cookies. Saved results, job text and optional version metadata persist. Password recovery is unavailable.

## Local checks

From frontend with dependencies installed, set NEXT_PUBLIC_HOSTED=1 for npm run build -- --webpack. From the repository root with DATABASE_URL unset, run python -m backend.smoke in the project venv. Repeat with SKILLLENS_HOSTED=1 and RENDER_EXTERNAL_URL=https://skilllens-test.onrender.com in the process environment. The checks use TestClient and synthetic files. Clear hosted flags before local development. On a Linux Docker host verify docker build -t skilllens . and test the container with the same simulated Render URL, a matching Host header and the free memory and CPU limits before release.
