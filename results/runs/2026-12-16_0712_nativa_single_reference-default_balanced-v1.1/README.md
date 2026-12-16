# NATIVA self-classification run 2026-12-16_0712

Single-repository recursive run: NATIVA classifying its own repository
(`nosredna123/nativa`) under the current default configuration
(`nativa-reference-v1`, builtin `balanced` = balanced v1.1 family-rank),
batch judge panel Kimi K3.1 Pro / Claude Sonnet 5.5 / GPT-6.1 Sol.

- Target commit: `327343b0ce4b6f53f279a2f00cfe9e4e815f06d6` (main, verified
  via GitHub API; no open PRs at start).
- Evidence source: verified local clone at the exact pinned SHA. Direct
  `git fetch` from the execution environment was TLS-blocked
  (`gnutls_handshake() failed`), so acquisition used the already-verified
  clone instead of a fresh fetch; evidence extraction, prompts, judges,
  adjudication and scoring were otherwise unchanged.
- Authorized cap: USD 0.50. Actual cost: **USD 0.292359156**
  (OpenRouter key usage 8.498823026 → 8.791182182; batch responses do not
  return per-call cost, so cost is the key-usage delta).
- Tokens: 114,732 input / 19,515 output / 11,739 reasoning.
- Verdict: **insufficient_evidence**, confidence 0.5232, judge agreement
  0.8684, 5 material disputes (all gate questions, adjudicated), no primary
  family (`family_status: not_applicable`).

All artifacts are preserved exactly as in previous runs: evidence pack,
judge/adjudicator answers, batch states, per-call prompt/request/response/
raw envelope under `nativa/calls/`, metrics, normalization, manifest,
report, verdict, summary.json/csv. Analysis:
`docs/analysis-nativa-self-2026-12-16.md`.
