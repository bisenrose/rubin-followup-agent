# Scoreboard

Updated 2026-12-24 19:40 UTC. 8 nights logged; 0 candidates now have a TNS class.

| Policy | Nights | Picks | Picks brighter than 20 mag | Picks later classified | Rare classes found |
| --- | --- | --- | --- | --- | --- |
| brightest | 8 | 40 | 35 | 0 | 0 |
| llm | 8 | 25 | 6 | 0 | 0 |
| random | 8 | 40 | 5 | 0 | 0 |
| rising | 8 | 31 | 0 | 0 | 0 |

## LLM beliefs: picked vs skipped objects

`beliefs` come from a separate call that only classifies; `beliefs_joint` are stated in the same call that picks.

Belief variety: share of distinct probability vectors (1.00 = every object judged separately; low = one default answer reused). Averaged over nights.

| Beliefs | Variety, picked | Variety, skipped | Brier, picked (on-path) | Brier, skipped (off-path) |
| --- | --- | --- | --- | --- |
| beliefs | 0.75 (n=4) | 0.34 (n=7) | not enough data yet | not enough data yet |
| beliefs_joint | 0.60 (n=5) | 0.28 (n=5) | not enough data yet | not enough data yet |

Brier score: lower is better; computed only for objects that TNS has since classified.
