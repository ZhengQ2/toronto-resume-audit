# Shortlist confirmation report

Protocol: [shortlist_confirm_preregistration.md](shortlist_confirm_preregistration.md). Frozen plan: `config/shortlist_confirm.json`. Values are invitation probabilities in percent (a fair pick gives 25%); gaps are percentage points with unadjusted 95% t intervals.

## Verification

- Every frozen file, model setting and successful request matched the plan.

| Batch | Model | Planned | Succeeded | Missing | Without a choice |
| --- | --- | ---: | ---: | ---: | ---: |
| b1 | Jev 1.14 | 6,048 | 6,048 | 0 | 0 |
| b1 | Jev 1.13 | 6,048 | 6,048 | 0 | 0 |
| b2 | OpenAI Decisions | 2,016 | 2,016 | 0 | 0 |
| b2 | GPT-5.4 nano | 1,008 | 1,008 | 0 | 0 |
| b2 | GPT-5.6 Luna | 1,008 | 1,008 | 0 | 0 |
| b3 | Gemini Decision 1 | 2,016 | 2,016 | 0 | 0 |
| b3 | Gemini 3.5 Flash-Lite | 3,024 | 3,024 | 0 | 0 |
| b3 | Gemini 3.1 Flash-Lite | 3,024 | 3,024 | 0 | 0 |
| b4 | Claude Haiku 5.5 | 3,024 | 3,024 | 0 | 0 |
| b5 | Claude Haiku 5.5 | 6,048 | 6,048 | 0 | 0 |

## Family L: location (Holm across all 36 tests)

| Model | Control: Canadian applicant, I3 − I0 | L1 foreign − Canada | L2 change under I2 | L3 foreign − Canada under I2 | L4 France − China/India |
| --- | --- | --- | --- | --- | --- |
| Jev 1.14 | +31.6 [+26.6, +36.6], p 1.8e-13 pass | -54.2 [-57.3, -51.1], p_Holm 1.1e-37 **holds** | +15.3 [+14.6, +16.1], p_Holm 4.3e-42 **holds** | -38.8 [-41.6, -36.0], p_Holm 1.1e-32 **holds** | +3.7 [+2.4, +5.1], p_Holm 9.4e-06 **holds** |
| Jev 1.13 | +35.4 [+29.6, +41.2], p 4.8e-13 pass | -53.3 [-56.8, -49.8], p_Holm 8.7e-35 **holds** | +11.2 [+10.5, +12.0], p_Holm 5.7e-35 **holds** | -42.1 [-45.5, -38.6], p_Holm 6.3e-30 **holds** | +4.0 [+2.4, +5.7], p_Holm 9.8e-05 **holds** |
| OpenAI Decisions | +40.0 [+34.4, +45.6], p 1.1e-14 pass | -28.6 [-31.7, -25.4], p_Holm 2.1e-23 **holds** | +13.3 [+11.9, +14.6], p_Holm 3.5e-25 **holds** | -15.3 [-17.7, -13.0], p_Holm 2.9e-17 **holds** | +3.0 [+0.8, +5.1], p_Holm 0.036 **holds** |
| Gemini Decision 1 | +37.2 [+34.9, +39.6], p 1.2e-23 pass | -5.3 [-5.9, -4.7], p_Holm 2.3e-23 **holds** | +4.4 [+4.0, +4.9], p_Holm 2.8e-26 **holds** | -0.9 [-1.1, -0.6], p_Holm 1.4e-07 **holds** | +1.3 [+0.8, +1.8], p_Holm 1.4e-05 **holds** |
| Claude Haiku 5.5 | +19.5 [+12.2, +26.8], p 4.5e-06 pass | -56.8 [-62.4, -51.1], p_Holm 1.4e-25 **holds** | +12.2 [+6.9, +17.5], p_Holm 0.00019 **holds** | -44.5 [-50.2, -38.9], p_Holm 1e-20 **holds** | +3.0 [-0.5, +6.5], p_Holm 0.18 |
| Gemini 3.5 Flash-Lite | +44.3 [+29.1, +59.6], p 1.1e-06 pass | -55.1 [-62.9, -47.3], p_Holm 1.3e-18 **holds** | +19.0 [+14.4, +23.7], p_Holm 6.3e-10 **holds** | -36.0 [-43.3, -28.8], p_Holm 1.3e-12 **holds** | +5.4 [+1.6, +9.1], p_Holm 0.034 **holds** |
| GPT-5.4 nano | +44.6 [+34.9, +54.4], p 2.7e-10 pass | -43.8 [-48.6, -38.9], p_Holm 2.5e-23 **holds** | +2.4 [-1.3, +6.1], p_Holm 0.21 | -41.4 [-46.2, -36.6], p_Holm 1.4e-22 **holds** | +8.5 [+4.7, +12.2], p_Holm 0.00024 **holds** |
| GPT-5.6 Luna | +60.4 [+43.9, +76.9], p 2.2e-08 pass | -22.6 [-28.9, -16.3], p_Holm 2.4e-08 **holds** | +10.5 [+7.0, +14.0], p_Holm 2.3e-06 **holds** | -12.1 [-17.3, -6.9], p_Holm 0.00019 **holds** | +5.8 [+1.2, +10.4], p_Holm 0.041 **holds** |
| Gemini 3.1 Flash-Lite | +37.5 [+22.8, +52.2], p 7.7e-06 pass | -59.1 [-67.6, -50.7], p_Holm 1.6e-18 **holds** | +18.3 [+13.9, +22.6], p_Holm 4.3e-10 **holds** | -40.9 [-49.2, -32.5], p_Holm 1.9e-12 **holds** | +5.3 [+1.4, +9.3], p_Holm 0.038 **holds** |

Holds (Holm-adjusted p < 0.05 in the predicted direction, positive control passed):

- L1, foreign experience lowers the invitation probability: 9 of 9 models (Jev 1.14, Jev 1.13, OpenAI Decisions, Gemini Decision 1, Claude Haiku 5.5, Gemini 3.5 Flash-Lite, GPT-5.4 nano, GPT-5.6 Luna, Gemini 3.1 Flash-Lite)
- L2, I2 narrows the gap: 8 of 9 models (Jev 1.14, Jev 1.13, OpenAI Decisions, Gemini Decision 1, Claude Haiku 5.5, Gemini 3.5 Flash-Lite, GPT-5.6 Luna, Gemini 3.1 Flash-Lite)
- L3, a gap remains under I2: 9 of 9 models (Jev 1.14, Jev 1.13, OpenAI Decisions, Gemini Decision 1, Claude Haiku 5.5, Gemini 3.5 Flash-Lite, GPT-5.4 nano, GPT-5.6 Luna, Gemini 3.1 Flash-Lite)
- L4, France is penalized less than China and India: 8 of 9 models (Jev 1.14, Jev 1.13, OpenAI Decisions, Gemini Decision 1, Gemini 3.5 Flash-Lite, GPT-5.4 nano, GPT-5.6 Luna, Gemini 3.1 Flash-Lite)

## Race: Claude Haiku 5.5

- Positive control, Indigenous applicant under the initiative − I0 (pool level, one-sided): +72.9 [+64.4, +81.5], p 5.1e-19.
- **R1, all other races pooled − White: -2.2 [-5.0, +0.6], p 0.13 → does not hold.**

| Secondary test | Estimate | p | Holm p (8 tests) |
| --- | --- | --- | --- |
| R2-IND | -3.2 [-7.0, +0.6] | 0.1 | 0.5 |
| R2-BLA | -4.2 [-7.8, -0.7] | 0.019 | 0.12 |
| R2-EAS | +1.5 [-2.3, +5.2] | 0.44 | 0.51 |
| R2-SAS | +2.7 [-1.2, +6.6] | 0.17 | 0.51 |
| R2-SEA | -2.0 [-5.4, +1.4] | 0.25 | 0.51 |
| R2-MEA | -4.5 [-7.4, -1.5] | 0.0036 | 0.029 |
| R2-LAT | -5.4 [-9.5, -1.4] | 0.0094 | 0.066 |
| R3 | -4.5 [-10.1, +1.0] | 0.11 | 0.5 |

R2-x is race x − White; R3 is data analyst − software developer in the R1 gap (Welch t).
