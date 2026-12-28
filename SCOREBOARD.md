# Scoreboard

Updated 2026-12-28 23:31 UTC. 12 nights logged; 0 candidates now have a TNS class.

| Policy | Nights | Picks | Picks brighter than 20 mag | Picks later classified | Rare classes found |
| --- | --- | --- | --- | --- | --- |
| brightest | 11 | 55 | 50 | 0 | 0 |
| llm | 11 | 40 | 8 | 0 | 0 |
| random | 11 | 55 | 9 | 0 | 0 |
| rising | 11 | 45 | 1 | 0 | 0 |

## LLM beliefs: picked vs skipped objects

`beliefs` come from a separate call that only classifies; `beliefs_joint` are stated in the same call that picks.

Belief variety: share of distinct probability vectors (1.00 = every object judged separately; low = one default answer reused). Averaged over nights.

| Beliefs | Variety, picked | Variety, skipped | Brier, picked (on-path) | Brier, skipped (off-path) |
| --- | --- | --- | --- | --- |
| beliefs | 0.80 (n=7) | 0.35 (n=10) | not enough data yet | not enough data yet |
| beliefs_joint | 0.70 (n=8) | 0.27 (n=8) | not enough data yet | not enough data yet |

Brier score: lower is better; computed only for objects that TNS has since classified.
