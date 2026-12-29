# Resume here
Local checkpoint at migration 004 on the dedicated 55434 cluster. Check git status and listeners before startup. Follow README for 8100 and 3200. Keep guest documents out of storage. See TEST_RESULTS for verification.

1. Improve saved job search and filters. Add browser coverage across multiple history pages, mobile account navigation, keyboard focus and concurrent edits. Profile currently supports a display name. Broader preferences and a dedicated dashboard remain open.
2. Stress simultaneous OCR uploads and test real network disconnects during uploads and saves. Review local recovery retention and multi-process throttling before wider use. Review TLS, cookies, retention and resource isolation before shared use.
3. Benchmark section detection, grammar and job responsibility matching with a wider offline corpus. Gate OCR and semantic models on local availability and scoring regression tests.
4. Assess normalized category, skill and recommendation tables against current JSON snapshots. Preserve historical scores and job text. Resume versions are metadata only. No source file library or stored report archive. Keep retention opt-in.

Acceptance review after MiniLM (requirements section 18). Local synthetic API and Chromium tests exercise criteria 1–10, critical flows in 12 and local launch in 14. Criterion 11 has desktop and mobile guest coverage, with account navigation and wider device testing open. Criterion 13 remains a local-only assessment pending security, retention and resource isolation review. Keep semantics unscored pending calibration. See TEST_RESULTS for measurements.
