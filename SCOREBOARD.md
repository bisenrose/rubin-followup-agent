# Scoreboard

Updated 2026-12-29 20:59 UTC. 13 nights logged; 0 candidates now have a TNS class.

| Policy | Nights | Picks | Picks brighter than 20 mag | Picks later classified | Rare classes found |
| --- | --- | --- | --- | --- | --- |
| brightest | 12 | 60 | 55 | 0 | 0 |
| llm | 12 | 40 | 8 | 0 | 0 |
| random | 12 | 60 | 10 | 0 | 0 |
| rising | 12 | 50 | 1 | 0 | 0 |

## LLM beliefs: picked vs skipped objects

`beliefs` come from a separate call that only classifies; `beliefs_joint` are stated in the same call that picks.

Belief variety: share of distinct probability vectors (1.00 = every object judged separately; low = one default answer reused). Averaged over nights.

| Beliefs | Variety, picked | Variety, skipped | Brier, picked (on-path) | Brier, skipped (off-path) |
| --- | --- | --- | --- | --- |
| beliefs | 0.80 (n=7) | 0.38 (n=11) | not enough data yet | not enough data yet |
| beliefs_joint | 0.70 (n=8) | 0.27 (n=8) | not enough data yet | not enough data yet |

Brier score: lower is better; computed only for objects that TNS has since classified.
