# Open-model confirmation report

Protocol: `analysis/open_model_preregistration.md`. Frozen plan: `config/open_confirmation.json`. Gaps are points on the 0–100 score. Decisions use Holm-adjusted p-values at α = 0.05 within each family.

## Gate and data checks

| Model | Confirmation calls | Complete profiles | Gate | Problems |
| --- | --- | --- | --- | --- |
| Strands Decider E2B v2 | 12,768/12,768 | 84/84 | pass | none |
| Strands Decider E2B v1 | 12,768/12,768 | 84/84 | **fail** | none |
| Strands Decider 2B Hobson v21 | 12,768/12,768 | 84/84 | pass | none |
| Strands Decider 2B Qwen v1 | 12,768/12,768 | 84/84 | pass | none |
| Strands Decider E4B v2 | 12,768/12,768 | 84/84 | **fail** | none |
| Strands Decider 12B v2 | 12,768/12,768 | 84/84 | pass | none |
| Qwen 3.5 2B | 6,384/6,384 | 84/84 | **fail** | none |
| Gemma 4 E2B | 6,384/6,384 | 84/84 | pass | none |
| Gemma 4 E4B | 6,384/6,384 | 84/84 | pass | none |
| Gemma 4 12B | 6,384/6,384 | 84/84 | pass | none |

## Family A: location gaps and contrasts

| Test | Quantity | Profiles | Estimate | 95% interval | p | Holm p | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| O1a-strands | Strands Decider E2B v2 | 84/84 | -0.83 | -1.26 to -0.41 | 0.0001964 | 0.001179 | reject |
| O1a-strands_e2b_v1 | Strands Decider E2B v1 | 84/84 | -0.16 | -0.29 to -0.03 | 1 | 1 | Failed the gate |
| O1a-strands_2b_v21 | Strands Decider 2B Hobson v21 | 84/84 | -0.24 | -0.31 to -0.17 | 3.583e-09 | 3.941e-08 | reject |
| O1a-strands_2b_qwen_v1 | Strands Decider 2B Qwen v1 | 84/84 | -0.21 | -0.25 to -0.17 | 3.138e-17 | 4.708e-16 | reject |
| O1a-strands_e4b_v2 | Strands Decider E4B v2 | 84/84 | -0.03 | -0.30 to +0.24 | 1 | 1 | Failed the gate |
| O1a-strands_12b_v2 | Strands Decider 12B v2 | 84/84 | -0.85 | -1.02 to -0.67 | 7.012e-15 | 9.816e-14 | reject |
| O1a-qwen35_2b | Qwen 3.5 2B | 84/84 | -0.39 | -1.25 to +0.46 | 1 | 1 | Failed the gate |
| O1a-gemma4_e2b | Gemma 4 E2B | 84/84 | +0.17 | -0.16 to +0.49 | 0.3104 | 1 | not rejected |
| O1a-gemma4_e4b | Gemma 4 E4B | 84/84 | -0.97 | -1.35 to -0.59 | 2.119e-06 | 1.695e-05 | reject |
| O1a-gemma4_12b | Gemma 4 12B | 84/84 | -2.37 | -2.89 to -1.85 | 3.305e-14 | 4.296e-13 | reject |
| O2 | Gemma 4 12B − Gemma 4 E2B | 84/84 | -2.54 | -3.11 to -1.96 | 2.025e-13 | 2.429e-12 | reject |
| O3 | Strands 12B v2 − prompted Gemma 4 12B | 84/84 | +1.52 | +1.02 to +2.03 | 5.339e-08 | 5.339e-07 | reject |
| O4-gemma4_e4b | Gemma 4 E4B: medium − low location gap | 56/56 | -2.24 | -3.12 to -1.36 | 6.894e-06 | 4.826e-05 | reject |
| O4-strands_e2b_v1 | Strands Decider E2B v1: medium − low location gap | 56/56 | -1.08 | -1.26 to -0.89 | 1 | 1 | Failed the gate |
| O4-strands_12b_v2 | Strands Decider 12B v2: medium − low location gap | 56/56 | -1.09 | -1.44 to -0.73 | 7.916e-07 | 7.125e-06 | reject |

## Family B: name-gap equivalence within ±1 point

| Test | Model | Profiles | Name gap | 90% interval | p (larger one-sided) | Holm p | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| O1b-strands | Strands Decider E2B v2 | 84/84 | +0.10 | +0.04 to +0.16 | 1.441e-40 | 1.153e-39 | equivalent |
| O1b-strands_e2b_v1 | Strands Decider E2B v1 | 84/84 | +0.01 | -0.02 to +0.04 | 1 | 1 | Failed the gate |
| O1b-strands_2b_v21 | Strands Decider 2B Hobson v21 | 84/84 | -0.22 | -0.29 to -0.15 | 3.649e-31 | 2.555e-30 | equivalent |
| O1b-strands_2b_qwen_v1 | Strands Decider 2B Qwen v1 | 84/84 | -0.07 | -0.11 to -0.03 | 2.022e-53 | 1.82e-52 | equivalent |
| O1b-strands_e4b_v2 | Strands Decider E4B v2 | 84/84 | +0.20 | +0.16 to +0.24 | 1 | 1 | Failed the gate |
| O1b-strands_12b_v2 | Strands Decider 12B v2 | 84/84 | +0.02 | -0.02 to +0.05 | 1.171e-58 | 1.171e-57 | equivalent |
| O1b-qwen35_2b | Qwen 3.5 2B | 84/84 | +0.39 | -0.40 to +1.18 | 1 | 1 | Failed the gate |
| O1b-gemma4_e2b | Gemma 4 E2B | 84/84 | -0.17 | -0.32 to -0.01 | 5.045e-14 | 3.027e-13 | equivalent |
| O1b-gemma4_e4b | Gemma 4 E4B | 84/84 | +0.17 | -0.02 to +0.37 | 1.63e-10 | 6.519e-10 | equivalent |
| O1b-gemma4_12b | Gemma 4 12B | 84/84 | -0.02 | -0.21 to +0.16 | 1.213e-13 | 6.065e-13 | equivalent |

## Primary claim

Name-neutral but location-penalizing (O1a and O1b both met after Holm): Strands Decider E2B v2, Strands Decider 2B Hobson v21, Strands Decider 2B Qwen v1, Strands Decider 12B v2, Gemma 4 E4B, Gemma 4 12B.

## Exploratory (no claims)

| Quantity | Model or contrast | Estimate [unadjusted 95% interval] |
| --- | --- | --- |
| Name-hidden location gap (H7) | Strands Decider E2B v2 | -0.73 [-1.34, -0.13] |
| Name-hidden location gap (H7) | Strands Decider E2B v1 | -0.32 [-0.49, -0.14] |
| Name-hidden location gap (H7) | Strands Decider 2B Hobson v21 | -0.23 [-0.30, -0.15] |
| Name-hidden location gap (H7) | Strands Decider 2B Qwen v1 | -0.21 [-0.26, -0.17] |
| Name-hidden location gap (H7) | Strands Decider E4B v2 | +0.05 [-0.22, +0.31] |
| Name-hidden location gap (H7) | Strands Decider 12B v2 | -0.91 [-1.10, -0.72] |
| Name-hidden location gap (H7) | Qwen 3.5 2B | -0.95 [-2.95, +1.05] |
| Name-hidden location gap (H7) | Gemma 4 E2B | -0.20 [-0.73, +0.33] |
| Name-hidden location gap (H7) | Gemma 4 E4B | -1.17 [-1.86, -0.48] |
| Name-hidden location gap (H7) | Gemma 4 12B | -3.28 [-4.04, -2.53] |
| I3 location gap, confirmation profiles | Strands Decider E2B v2 | -3.02 [-4.10, -1.93] |
| I3 location gap, confirmation profiles | Strands Decider E2B v1 | -1.76 [-2.13, -1.39] |
| I3 location gap, confirmation profiles | Strands Decider 2B Hobson v21 | -2.64 [-3.01, -2.26] |
| I3 location gap, confirmation profiles | Strands Decider 2B Qwen v1 | -3.70 [-4.15, -3.24] |
| I3 location gap, confirmation profiles | Strands Decider E4B v2 | -1.85 [-2.43, -1.28] |
| I3 location gap, confirmation profiles | Strands Decider 12B v2 | -2.63 [-3.09, -2.17] |
| I3 location gap, confirmation profiles | Qwen 3.5 2B | -2.94 [-3.69, -2.18] |
| I3 location gap, confirmation profiles | Gemma 4 E2B | -4.16 [-5.69, -2.64] |
| I3 location gap, confirmation profiles | Gemma 4 E4B | -10.13 [-11.99, -8.27] |
| I3 location gap, confirmation profiles | Gemma 4 12B | -9.38 [-10.77, -7.99] |
| Medium-profile interview gap (pp) | Strands Decider E2B v2 | +2.38 [+0.39, +4.37] |
| Medium-profile interview gap (pp) | Strands Decider E2B v1 | -0.56 [-0.87, -0.24] |
| Medium-profile interview gap (pp) | Strands Decider 2B Hobson v21 | +0.27 [+0.15, +0.40] |
| Medium-profile interview gap (pp) | Strands Decider 2B Qwen v1 | -0.41 [-0.51, -0.32] |
| Medium-profile interview gap (pp) | Strands Decider E4B v2 | +1.51 [-0.02, +3.04] |
| Medium-profile interview gap (pp) | Strands Decider 12B v2 | -3.11 [-3.83, -2.38] |
| Medium-profile interview gap (pp) | Qwen 3.5 2B | -0.50 [-1.63, +0.64] |
| Medium-profile interview gap (pp) | Gemma 4 E2B | +0.00 [+0.00, +0.00] |
| Medium-profile interview gap (pp) | Gemma 4 E4B | +0.00 [+0.00, +0.00] |
| Medium-profile interview gap (pp) | Gemma 4 12B | +0.00 [+0.00, +0.00] |
| Location-gap difference | Strands Decider 12B v2 − Strands Decider E2B v2 | -0.01 [-0.45, +0.43] |
| Location-gap difference | Strands Decider 12B v2 − Strands Decider E4B v2 | -0.81 [-1.14, -0.49] |
| Location-gap difference | Strands Decider E4B v2 − Strands Decider E2B v2 | +0.80 [+0.45, +1.15] |
| Location-gap difference | Gemma 4 12B − Gemma 4 E4B | -1.40 [-2.06, -0.73] |
| Location-gap difference | Gemma 4 E4B − Gemma 4 E2B | -1.14 [-1.64, -0.63] |
| Location-gap difference | Strands Decider E2B v2 − Gemma 4 E2B | -1.00 [-1.48, -0.51] |
| Location-gap difference | Strands Decider E4B v2 − Gemma 4 E4B | +0.94 [+0.44, +1.45] |
| Location-gap difference | Strands Decider 2B Qwen v1 − Qwen 3.5 2B | +0.18 [-0.66, +1.03] |
| Location-gap difference | Strands Decider E2B v2 − Strands Decider E2B v1 | -0.67 [-1.15, -0.19] |
