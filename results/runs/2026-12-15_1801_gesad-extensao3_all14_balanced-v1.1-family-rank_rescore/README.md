# Balanced v1.1 family-rank rescore

Offline rescore of saved all-14 answers; no new LLM calls. Paradigms unchanged.
Family rule: LLM-native only; primary is top family when dominance >=2 and
score >=0.40; secondary only after primary, dominance >=2, score >=0.35, and
gap from top <=0.12; otherwise LLM-native family_status is undetermined or
diffuse_multi_family.

Result: Bulicoso primary rag_centric; Synapse primary rag_centric; SoFiA
primary tool_heavy; SmartFlow LLM-native undetermined family. No secondary
families. Non-LLM-native repositories receive no primary family.
