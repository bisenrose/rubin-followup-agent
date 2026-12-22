# Scoreboard

Updated 2026-12-22 20:00 UTC. 6 nights logged; 0 candidates now have a TNS class.

| Policy | Nights | Picks | Picks brighter than 20 mag | Picks later classified | Rare classes found |
| --- | --- | --- | --- | --- | --- |
| brightest | 6 | 30 | 25 | 0 | 0 |
| llm | 6 | 20 | 6 | 0 | 0 |
| random | 6 | 30 | 3 | 0 | 0 |
| rising | 6 | 27 | 0 | 0 | 0 |

## LLM beliefs: picked vs skipped objects

`beliefs` come from a separate call that only classifies; `beliefs_joint` are stated in the same call that picks.

Belief variety: share of distinct probability vectors (1.00 = every object judged separately; low = one default answer reused). Averaged over nights.

| Beliefs | Variety, picked | Variety, skipped | Brier, picked (on-path) | Brier, skipped (off-path) |
| --- | --- | --- | --- | --- |
| beliefs | 0.67 (n=3) | 0.38 (n=5) | not enough data yet | not enough data yet |
| beliefs_joint | 0.55 (n=4) | 0.32 (n=4) | not enough data yet | not enough data yet |

Brier score: lower is better; computed only for objects that TNS has since classified.
