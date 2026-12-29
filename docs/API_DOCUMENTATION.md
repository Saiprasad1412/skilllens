Loopback http://127.0.0.1:8100/api/v1. Schema /openapi.json. Use Origin http://127.0.0.1:3200. Errors use detail.
POST /analyze/pdf or /analyze/docx accepts raw body [UTF-8 job][file] with X-Job-Bytes byte length (0 default, max 24000). Returns score, categories, version, excluded, text, sections, skills, matched, required and preferred gaps, pdf (base64). X-SkillLens save with session explicitly persists a review.
POST /register then /login with email and password JSON. GET /me, GET /history?before=id (30 newest), DELETE /history/{id}, DELETE /logout or /me. Supply X-SkillLens 1 for account mutations. Include credentials. Session cookie HTTP-only, SameSite Strict, loopback HTTP only. Limit 30 mutations/min per process. No sensitive query parameters.


Send a fresh crypto.randomUUID() as X-Progress-ID on analyze. Poll GET /progress/{id} with the same cookies. Only fixed stage labels are returned. Missing, finished or different-session requests return a null stage. Guest IDs are bearer capabilities. Use one API process and disable access logs.

POST /password takes current_password and new_password with the account mutation header. Success invalidates every session for that owner and clears the caller cookie. GET /history/{id}/job returns the saved job for the signed-in owner or 404 for unavailable entries.
