# Resume here
Local checkpoint at migration 004 on the dedicated 55434 cluster. Check git status and listeners before startup. Follow README for 8100 and 3200. Keep guest documents out of storage. See TEST_RESULTS for verification.

1. Improve saved job search and filters. Add browser coverage across multiple history pages, mobile account navigation, keyboard focus and concurrent edits. Profile currently supports a display name. Broader preferences and a dedicated dashboard remain open.
2. Stress simultaneous OCR uploads and test real network disconnects during uploads and saves. Review local recovery retention and multi-process throttling before wider use. Review TLS, cookies, retention and resource isolation before shared use.
3. Benchmark section detection, grammar and job responsibility matching with a wider offline corpus. Gate OCR and semantic models on local availability and scoring regression tests.
4. Assess normalized category, skill and recommendation tables against current JSON snapshots. Preserve historical scores and job text. Resume versions are metadata only. No source file library or stored report archive. Keep retention opt-in.
