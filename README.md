# SkillLens
Run from D:\SkillLens in two PowerShell windows, each starting with `. .\local.ps1`.
1. `.\.venv\Scripts\python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8100 --no-access-log`
2. `Set-Location frontend` then `npm.cmd run dev`
Visit http://127.0.0.1:3200. Use synthetic data in data/sample-resumes. For a fresh setup use Python 3.12 venv with backend/requirements.txt and npm ci in frontend after sourcing local.ps1. Local development only.

