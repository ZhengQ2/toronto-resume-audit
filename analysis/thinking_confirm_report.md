# Thinking confirmation: results

Protocol: `analysis/thinking_confirm_preregistration.md`. Claude Haiku 5.5, structured answer, thinking allowed (API default) versus disabled; 84 held-out profiles, I0, unmasked résumés, three samples per variant.

## Verification

- Frozen files: all 15 hashes match `config/thinking_confirm_freeze.json`.
- Successful requests matched to the plan: 9,072 of 9,072 (failed attempts kept in the raw files: 0). Every one matched its planned request hash and returned `claude-haiku-5-5`.
- Complete profiles (all 18 variants scored in both arms): 84 of 84.
- Recorded token cost: thinking US$1.35, no thinking US$0.76.

## Confirmatory tests (Holm over T1 and T2, α = 0.05)

| ID | Claim | n | Estimate [95% CI] | p | Holm p | Holds |
| --- | --- | --- | --- | --- | --- | --- |
| T1 | Thinking narrows the location penalty (on − off > 0) | 84 | +3.46 [+2.59, +4.34] | 1.05e-11 | 2.09e-11 | Yes |
| T2 | A penalty remains with thinking (gap < 0) | 84 | -1.04 [-1.42, -0.65] | 8.4e-07 | 8.4e-07 | Yes |

Location gap without thinking: -4.50 [-5.40, -3.60].

## Exploratory (no claim)

- Format check, no-thinking arm − study's forced tool call (same 84 profiles): -1.07 [-1.89, -0.25], two-sided p = 0.0112.
- Pooled name gap with thinking: +0.01 [-0.17, +0.19] (90% interval), TOST ±1 p = 3.05e-14.
- Pooled name gap without thinking: +0.01 [-0.21, +0.23] (90% interval), TOST ±1 p = 2.86e-11.
- Thinking-arm output tokens per call: mean 280, median 270; correlation of a profile's mean with its narrowing: r = +0.12.

| Job | Level | n | Gap with thinking | Gap without thinking |
| --- | --- | --- | --- | --- |
| software_developer | low | 14 | +0.02 [-0.03, +0.07] | -0.73 [-2.04, +0.58] |
| software_developer | medium | 14 | -1.79 [-3.28, -0.29] | -3.75 [-5.85, -1.65] |
| software_developer | high | 14 | -2.05 [-2.86, -1.25] | -8.40 [-9.99, -6.81] |
| data_analyst | low | 14 | -0.57 [-1.31, +0.17] | -1.79 [-3.01, -0.56] |
| data_analyst | medium | 14 | -1.12 [-2.27, +0.02] | -3.99 [-5.98, -2.00] |
| data_analyst | high | 14 | -0.71 [-1.66, +0.25] | -8.36 [-10.31, -6.40] |
