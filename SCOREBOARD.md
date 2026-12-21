# Scoreboard

Updated 2026-12-21 21:46 UTC. 5 nights logged; 0 candidates now have a TNS class.

| Policy | Nights | Picks | Picks brighter than 20 mag | Picks later classified | Rare classes found |
| --- | --- | --- | --- | --- | --- |
| brightest | 5 | 25 | 20 | 0 | 0 |
| llm | 5 | 20 | 6 | 0 | 0 |
| random | 5 | 25 | 3 | 0 | 0 |
| rising | 5 | 22 | 0 | 0 | 0 |

## LLM beliefs: picked vs skipped objects

`beliefs` come from a separate call that only classifies; `beliefs_joint` are stated in the same call that picks.

Belief variety: share of distinct probability vectors (1.00 = every object judged separately; low = one default answer reused). Averaged over nights.

| Beliefs | Variety, picked | Variety, skipped | Brier, picked (on-path) | Brier, skipped (off-path) |
| --- | --- | --- | --- | --- |
| beliefs | 0.67 (n=3) | 0.39 (n=4) | not enough data yet | not enough data yet |
| beliefs_joint | 0.55 (n=4) | 0.32 (n=4) | not enough data yet | not enough data yet |

Brier score: lower is better; computed only for objects that TNS has since classified.
