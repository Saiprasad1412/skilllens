Loopback http://127.0.0.1:8100/api/v1. Schema /openapi.json. Use Origin http://127.0.0.1:3200. Errors use detail.
POST /analyze/pdf or /analyze/docx accepts raw body [UTF-8 job][file] with X-Job-Bytes byte length (0 default, max 24000). Returns score, categories, version, excluded, text, sections, skills, matched, required and preferred gaps, pdf (base64). X-SkillLens save with session explicitly persists a review.
POST /register then /login with email and password JSON. GET /me, GET /history?before=id (30 newest), DELETE /history/{id}, DELETE /logout or /me. Supply X-SkillLens 1 for account mutations. Include credentials. Session cookie HTTP-only, SameSite Strict, loopback HTTP only. Limit 30 mutations/min per process. No sensitive query parameters.


Send a fresh crypto.randomUUID() as X-Progress-ID on analyze. Poll GET /progress/{id} with the same cookies. Only fixed stage labels are returned. Missing, finished or different-session requests return a null stage. Guest IDs are bearer capabilities. Use one API process and disable access logs.

POST /password takes current_password and new_password with the account mutation header. Success invalidates every session for that owner and clears the caller cookie. GET /history/{id}/job returns the saved job for the signed-in owner or 404 for unavailable entries.

Authenticated jobs under /api/v1 use the same account mutation header and rate limit. GET /jobs lists 30 summaries by descending id, optionally with ?before=id. POST /jobs accepts title and job. POST /jobs/{id} also requires the current integer version and returns 409 on conflict. Both return id and version. Only these job writes allow up to 40000 bytes of JSON. GET /jobs/{id} returns the latest description or ?version=n with title and timestamps. DELETE /jobs/{id} removes all versions. Missing and foreign jobs return 404.

Account additions under /api/v1 require the current session. Use X-SkillLens 1 on mutations except analysis. GET /me includes display_name. POST /me takes display_name (up to 60 characters, empty clears). GET /history accepts q (literal case-insensitive title, resume name or job substring up to 100 characters), exclusive before ID and limit (1 to 30, default 30). POST /history/{id} takes label (1 to 100 characters). DELETE /history clears reviews and resume metadata, preserving independent jobs.

Only analysis requests with X-SkillLens save and a percent-encoded X-Resume-Name (1 to 60 decoded characters) track versions. History returns nullable resume_name, resume_version and version_id alongside the original findings.version scoring identifier. GET /resumes lists id, name and latest version number. DELETE /resumes/{id} forgets all its versions and leaves reviews unlinked. Foreign and missing IDs return 404.
