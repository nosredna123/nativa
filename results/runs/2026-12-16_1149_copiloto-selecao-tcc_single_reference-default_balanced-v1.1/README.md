# NATIVA single-repo classification: copiloto-selecao-tcc (2026-12-16 11:49 -03)

Run `2026-12-16_1149_copiloto-selecao-tcc_single_reference-default_balanced-v1.1` classified
https://github.com/Luccasoli/copiloto-selecao-tcc at tag `v1.0-defesa`,
pinned commit `fb295a5fc566628347140159a63f47704b1c0bac`, under the current
reference default configuration (balanced v1.1).

- Verdict: **llm_based**, confidence 0.9213, judge agreement 0.9474,
  2 material disputes (KNOW-02, FAM-TOOL). No primary family
  (`family_status: not_applicable` for non-LLM-native paradigms); highest
  family score is governance_critical 0.6103.
- Evidence: 87 items from 58 files, ~40114 estimated tokens;
  tier counts {'runtime_code': 85, 'tests': 2}.
- Cost: USD 0.193116925 under the USD 0.50 cap (OpenRouter key usage
  8.851852846 -> 9.044969771; batch responses do not return per-call cost).
  Tokens: 144721 input / 13759 output / 6469 reasoning.
- Evidence source: pinned tree reconstructed file-by-file through the GitHub
  API/raw content with blob-hash verification (730 text files); repository
  code was never executed. Extraction, prompts, judges and scoring are the
  reference pipeline.
- All artifacts are under `copiloto-selecao-tcc/`: evidence,
  judge/adjudicator answers, batch states, per-call
  prompt/request/response/raw response, metrics, normalization, manifest,
  report and verdict.
- Interpretation: see `docs/analysis-copiloto-selecao-tcc-2026-12-16.md`.
  In particular, this taxonomy classification alone does not prove
  overengineering.
