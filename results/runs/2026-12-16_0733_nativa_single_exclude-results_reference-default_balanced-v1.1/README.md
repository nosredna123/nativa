# NATIVA self-classification excluding `results/` (2026-12-16 07:33 -03)

Run `2026-12-16_0733_nativa_single_exclude-results_reference-default_balanced-v1.1` classified NATIVA at pinned commit
`a76a3eeb71f94314b381b9abc238a918ad1fd556` under the current default
configuration (balanced v1.1) with subject policy `exclude-results-v1`
(`exclude_prefixes = ["results/"]`, see
`examples/specs/subject-policy-exclude-results.toml`).

- Verdict: **llm_based**, confidence 0.8982,
  judge agreement 0.8158, 7 material disputes.
- Evidence: 43 items from 29 files,
  ~23657 estimated tokens;
  **0 items from `results/`**. Tier counts: {'runtime_code': 16, 'architecture_doc': 6, 'tests': 8, 'runtime_config': 10, 'readme': 2, 'package_metadata': 1}.
- Cost: USD 0.152095664 under the USD 0.50 cap (OpenRouter key usage
  8.699757182 -> 8.851852846; batch responses do not return per-call cost).
  Tokens: 84237 input /
  15339 output /
  7771 reasoning.
- Evidence source: the pinned commit's non-`results/` tree reconstructed
  file-by-file through the GitHub API (direct clone is TLS-blocked in the
  execution environment); the `results/` tree was omitted from that
  reconstruction and additionally blacklisted by the subject policy, which
  is why `subject_excluded_files` is 0 in the pack. Extraction, prompts,
  judges and scoring are the reference pipeline; the blacklist itself is
  enforced during inventory (see analysis doc).
- All artifacts are under `nativa/`: evidence, judge/adjudicator answers,
  batch states, per-call prompt/request/response/raw response, metrics,
  normalization, manifest, report and verdict.
