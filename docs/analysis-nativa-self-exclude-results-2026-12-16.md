# NATIVA classifying itself, excluding `results/`: blacklist rerun (2026-12-16)

Run `2026-12-16_0733_nativa_single_exclude-results_reference-default_balanced-v1.1`
reran the recursive self-classification with subject policy
`exclude-results-v1` (`exclude_prefixes = ["results/"]`) against NATIVA at
pinned commit `a76a3ee`, current default balanced v1.1. Cost USD 0.1521
under a USD 0.50 cap.

## The fix

Previously `exclude_prefixes` was applied as a post-filter in
`apply_subject_metadata_policies`: evidence was selected first, then
blacklisted items were removed, shrinking the pack without refilling the
budget. Now prefixes are enforced in `inventory()` before candidate
selection (`include_prefixes` as whitelist, `exclude_prefixes` as
blacklist), threaded through `build_evidence_pack(subject_policy=...)`
and both CLI paths (`classify --subject-policy`, `evidence
--subject-policy`). The evidence pack records the subject policy
name/version/source/hash/prefixes and `subject_excluded_files`; the
evidence schema was extended accordingly. Tests cover blacklist,
whitelist, and budget refill with eligible source files.

## Comparison with the 0712 self-run

| | 0712 (no blacklist) | 0733 (exclude `results/`) |
|---|---|---|
| Target commit | `327343b` | `a76a3ee` |
| Evidence items | 6 | 43 |
| Files selected | 6 | 29 |
| Runtime-code items | 1 | 16 |
| `results/` items | 4 | 0 |
| Estimated evidence tokens | ~42,937 | 23,657 |
| Unknown questions | 24/38 | 0/38 |
| Material disputes | 5 (all gates) | 7 |
| Judge agreement | 0.8684 | 0.8158 |
| Verdict | insufficient_evidence | **llm_based** |
| Confidence | 0.5232 | 0.8982 |
| Cost | USD 0.2924 | USD 0.1521 |

Evidence composition (0733): runtime_code 16, runtime_config 10, tests 8,
architecture_doc 6, readme 2, package_metadata 1. No evidence item path
starts with `results/` (verified programmatically before submission and
in the saved pack).

## Verdict reading

**llm_based**, confidence 0.8982, no primary family (family labels only
attach to llm_native). Top family scores: rag_centric 0.585
(dominance 2), governance_critical 0.4422, workflow_centric 0.2594,
memory_intensive 0.175, tool_heavy 0.1672, agentic 0.1517. Dimensions:
knowledge_integration 0.667, observability_provenance 0.556, governance
0.444, orchestration 0.333, adaptivity 0.111, tool_use / context_memory /
multimodality 0. Both judges answered every question present/absent
(19/19 each); 7 material disputes (GATE-07, GATE-08, ORCH-02, KNOW-01,
KNOW-02, FAM-RAG, FAM-WORKFLOW) went to the adjudicator.

This matches the construction expectation from the 0712 analysis:
NATIVA is a governed LLM-judge pipeline — deterministic extraction,
stochastic judging, deterministic scoring — i.e. LLM-based rather than
LLM-native: no runtime tool use, memory, adaptivity or multimodality in
the application itself, and orchestration is a fixed pipeline, not
model-directed control flow. The rag_centric family score reflects
evidence retrieval/selection over repositories, read by Judge A as
knowledge integration and disputed by Judge B; it should not be read as
NATIVA being a RAG application in the usual sense.

## Caveats

1. **Still recursive.** The repository contains the rubric, prompts and
   judge code, and judges could read them. This remains a stress test,
   not external validation.
2. **Evidence source.** Direct clone is TLS-blocked in the execution
   environment, so the pinned commit's non-`results/` tree was
   reconstructed file-by-file through the GitHub API; the `results/`
   tree was omitted from that reconstruction and additionally
   blacklisted by policy (hence `subject_excluded_files: 0` in the
   pack). The blacklist mechanism itself is covered by unit tests,
   including budget refill.
3. **One fresh run.** Judge variation is real (agreement 0.8158 here vs
   0.8684 in 0712, on a much larger pack). Stability of the llm_based
   verdict would need repeat runs, as with the all-14 corpus.

## Paper-safe claims

- Safe: subject-policy blacklists must apply during inventory/evidence
  selection, not as a post-filter, or the evidence budget silently
  shrinks; with `results/` excluded, self-classification moved from
  insufficient_evidence (6 polluted items) to llm_based at 0.8982
  confidence (43 items, 16 runtime-code), matching the system's
  construction; committed experiment artifacts are an evidence-pollution
  hazard for any repository that stores them.
- Unsafe: treating the llm_based verdict as external validation of the
  taxonomy, or the rag_centric score as a family assignment.
