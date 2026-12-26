# Scoreboard

Updated 2026-12-26 18:17 UTC. 10 nights logged; 0 candidates now have a TNS class.

| Policy | Nights | Picks | Picks brighter than 20 mag | Picks later classified | Rare classes found |
| --- | --- | --- | --- | --- | --- |
| brightest | 9 | 45 | 40 | 0 | 0 |
| llm | 9 | 30 | 8 | 0 | 0 |
| random | 9 | 45 | 7 | 0 | 0 |
| rising | 9 | 35 | 1 | 0 | 0 |

## LLM beliefs: picked vs skipped objects

`beliefs` come from a separate call that only classifies; `beliefs_joint` are stated in the same call that picks.

Belief variety: share of distinct probability vectors (1.00 = every object judged separately; low = one default answer reused). Averaged over nights.

| Beliefs | Variety, picked | Variety, skipped | Brier, picked (on-path) | Brier, skipped (off-path) |
| --- | --- | --- | --- | --- |
| beliefs | 0.80 (n=5) | 0.35 (n=8) | not enough data yet | not enough data yet |
| beliefs_joint | 0.67 (n=6) | 0.27 (n=6) | not enough data yet | not enough data yet |

Brier score: lower is better; computed only for objects that TNS has since classified.
