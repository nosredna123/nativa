# Results runs

Experiment runs are immutable and stored under `results/runs/` with IDs
`YYYY-MM-DD_HHMM_<corpus>_<scope>_<config>_<variant>` using America/Sao_Paulo local time; add seconds or a sequence suffix if two runs start in the same minute. A new rule/config creates a
new run; never overwrite a committed run. Rescore-only runs state that no new
LLM calls were made. Each run README records purpose, config, cost, conclusion,
and paper-candidate status. Paper writing should cite run IDs.
