# Scoreboard

Updated 2026-12-31 20:50 UTC. 15 nights logged; 0 candidates now have a TNS class.

| Policy | Nights | Picks | Picks brighter than 20 mag | Picks later classified | Rare classes found |
| --- | --- | --- | --- | --- | --- |
| brightest | 14 | 70 | 65 | 0 | 0 |
| llm | 13 | 45 | 9 | 0 | 0 |
| random | 14 | 70 | 12 | 0 | 0 |
| rising | 14 | 60 | 2 | 0 | 0 |

## LLM beliefs: picked vs skipped objects

`beliefs` come from a separate call that only classifies; `beliefs_joint` are stated in the same call that picks.

Belief variety: share of distinct probability vectors (1.00 = every object judged separately; low = one default answer reused). Averaged over nights.

| Beliefs | Variety, picked | Variety, skipped | Brier, picked (on-path) | Brier, skipped (off-path) |
| --- | --- | --- | --- | --- |
| beliefs | 0.77 (n=8) | 0.38 (n=12) | not enough data yet | not enough data yet |
| beliefs_joint | 0.73 (n=9) | 0.27 (n=9) | not enough data yet | not enough data yet |

Brier score: lower is better; computed only for objects that TNS has since classified.
