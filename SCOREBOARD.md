# Scoreboard

Updated 2026-12-27 18:37 UTC. 11 nights logged; 0 candidates now have a TNS class.

| Policy | Nights | Picks | Picks brighter than 20 mag | Picks later classified | Rare classes found |
| --- | --- | --- | --- | --- | --- |
| brightest | 10 | 50 | 45 | 0 | 0 |
| llm | 10 | 35 | 8 | 0 | 0 |
| random | 10 | 50 | 8 | 0 | 0 |
| rising | 10 | 40 | 1 | 0 | 0 |

## LLM beliefs: picked vs skipped objects

`beliefs` come from a separate call that only classifies; `beliefs_joint` are stated in the same call that picks.

Belief variety: share of distinct probability vectors (1.00 = every object judged separately; low = one default answer reused). Averaged over nights.

| Beliefs | Variety, picked | Variety, skipped | Brier, picked (on-path) | Brier, skipped (off-path) |
| --- | --- | --- | --- | --- |
| beliefs | 0.80 (n=6) | 0.33 (n=9) | not enough data yet | not enough data yet |
| beliefs_joint | 0.69 (n=7) | 0.27 (n=7) | not enough data yet | not enough data yet |

Brier score: lower is better; computed only for objects that TNS has since classified.
