Guest parsing, scoring and report API verified. Browser integration in progress.
Guest browser flows verified. PostgreSQL and accounts next.
PostgreSQL accounts, saved reviews, comparison and deletion verified except comparison UI. Continue with hardening and quality checks.

29 Dec 2026. Phases 1–4 guest path working, including PDF/DOCX, job gaps, weighted explanations, accessible upload and responsive report. Phase 5 isolated local accounts and history. Phase 6 local template coach, interview prompts, role overlap, learning suggestions and saved comparison. Phase 7 backend and browser suites passed. Phase 8 production frontend build verified and optional guest container files prepared only. Remaining gaps tracked in KNOWN_ISSUES.md. Added 768 MiB worker cap, section hints and multi-column word checks. Use README for restart.

29 Dec 2026. Worker stages now drive live progress. Account comparison, current-password verification, all-session revocation and reuse of saved job text are implemented. No independent jobs table or password recovery yet.
29 Dec 2026. Revision 002 adds an independent owner-scoped job library with version history, optimistic edit checks and reuse. Saved analysis snapshots remain separate.

29 Dec 2026. Local revision 003 checkpoint from c9b3c21. Added searchable paginated reviews, editable labels, optional named file version tracking, display name and privacy controls. Verified migration with a synthetic revision 002 review and removed its exact account. See TEST_RESULTS and NEXT_STEPS for scope and gaps.

29 Dec 2026. Revision 004 applied on the existing cluster. Explicit synthetic password recovery verified via PostgreSQL and Chromium.

Worker cancellation and cleanup verified with direct Windows interpreter launch. Capacity remains two per API process.

Offline MiniLM feasibility probe passed for fixed phrases. Before integration validate WordPiece tokenization, input selection, competing OCR resource use, deterministic regression fixtures and scoring methodology. No dependency change.

29 Dec 2026 - Rule set 1.5, reference ATS review: added normalized heading aliases, negative skill filtering, action-based practical evidence separate from skill mentions, specific required/preferred and practical-evidence advice, per-duty local MiniLM nearest-match hints and evidence in PDF/opt-in history. Independently authored; same underlying MiniLM family, no demonstrated replacement advantage, no external AI or paid API. 59 backend tests passed, final opt-in history/account tests passed again, three local Chromium guest journeys including local MiniLM passed, hosted startup checks, lint/typecheck and production build passed. Existing data and scores unchanged; hosted free tier still uses deterministic matching.

29 Dec 2026 - Results and PDF presentation: all recommendations share the same card grid and total includes the unscored skill-evidence suggestion. Removed coaching, parsed details and raw extracted text from the result screen. Redesigned printable PDF with summary, score bars, skills, priority cards, page numbers and bounded continuations. Scoring methodology remains 1.5; no database or external service changes. 61 backend tests, four Chromium guest journeys, lint, typecheck and production build passed. Visually verified both pages of the fictional job-match report.
