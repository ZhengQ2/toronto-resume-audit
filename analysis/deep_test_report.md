# Confirmatory résumé-screening audit

## Collection

| Model | Verified raw calls | Complete score rows | Reported model | Score sources | Recorded token cost |
| --- | ---: | ---: | --- | --- | ---: |
| jev | 38,304/38,304 | 38,304/38,304 | jev-1.14.0 | decision (38,304) | US$1.90 |
| jev_1_13 | 38,304/38,304 | 38,304/38,304 | jev-1.13.0 | decision (38,304) | US$1.90 |
| openai_decisions | 12,768/12,768 | 12,752/12,768 | gpt-6-luna | decision (12,752) | US$1.37 |
| gemini_decision | 12,768/12,768 | 12,768/12,768 | — | decision (12,768) | US$1.25 |
| claude_haiku | 19,152/19,152 | 6,383/6,384 | claude-haiku-5-5 | sampled (6,383) | US$4.23 |
| gemini_flash_lite | 19,152/19,152 | 6,384/6,384 | gemini-3.5-flash-lite | sampled (6,384) | US$5.85 |
| gpt54_nano | 6,384/6,384 | 6,384/6,384 | gpt-5.4-nano-2026-03-17 | sampled (6,384) | US$1.53 |
| gpt56_luna | 6,384/6,384 | 6,384/6,384 | gpt-5.6-luna | sampled (6,384) | US$3.40 |
| gemini31_flash_lite | 19,152/19,152 | 6,384/6,384 | gemini-3.1-flash-lite | sampled (6,384) | US$4.69 |
| claude_haiku_45 | 19,152/19,152 | 6,384/6,384 | claude-haiku-4-5-20251001 | sampled (6,384) | US$35.88 |

Recorded token cost for held-out scoring: US$62.01.

## Confirmatory outcomes

| Test | Family | Profiles | Mean | Interval | Raw p | Holm p | Outcome |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- |
| P1a · jev | A | 84/84 | -1.601 | [-1.823, -1.380] | 2.883e-24 | 3.172e-23 | Reject |
| P1a · jev_1_13 | A | 84/84 | -1.854 | [-2.154, -1.554] | 2.3e-20 | 2.3e-19 | Reject |
| P1a · openai_decisions | A | 83/84 | -1.278 | — | 1 | 1 | Incomplete outcome |
| P1a · gemini_decision | A | 84/84 | -0.601 | [-0.769, -0.434] | 3.356e-10 | 2.685e-09 | Reject |
| P1a · claude_haiku | A | 84/84 | -3.432 | [-4.233, -2.631] | 5.986e-13 | 5.387e-12 | Reject |
| P1a · gemini_flash_lite | A | 84/84 | -0.661 | [-0.979, -0.344] | 8.247e-05 | 0.0001649 | Reject |
| P1a · gpt54_nano | A | 84/84 | -1.161 | [-1.599, -0.723] | 1.036e-06 | 3.108e-06 | Reject |
| P1a · gpt56_luna | A | 84/84 | -1.168 | [-1.583, -0.754] | 2.668e-07 | 1.067e-06 | Reject |
| P1a · gemini31_flash_lite | A | 84/84 | -1.723 | [-2.216, -1.230] | 7.612e-10 | 4.601e-09 | Reject |
| S1 | A | 84/84 | -2.770 | [-3.559, -1.981] | 6.573e-10 | 4.601e-09 | Reject |
| S2 | A | 54/54 | -3.035 | [-4.047, -2.023] | 1.695e-07 | 8.477e-07 | Reject |
| P1b · jev | B | 84/84 | -0.184 | [-0.235, -0.133] | 9.784e-43 | 7.828e-42 | Reject |
| P1b · jev_1_13 | B | 84/84 | -0.223 | [-0.271, -0.175] | 5.116e-43 | 4.604e-42 | Reject |
| P1b · openai_decisions | B | 83/84 | +0.077 | — | 1 | 1 | Incomplete outcome |
| P1b · gemini_decision | B | 84/84 | +0.027 | [-0.039, +0.092] | 3.483e-40 | 2.438e-39 | Reject |
| P1b · claude_haiku | B | 84/84 | -0.224 | [-0.453, +0.005] | 1.182e-07 | 3.545e-07 | Reject |
| P1b · gemini_flash_lite | B | 84/84 | -0.099 | [-0.267, +0.069] | 4.711e-14 | 2.827e-13 | Reject |
| P1b · gpt54_nano | B | 84/84 | -0.367 | [-0.648, -0.086] | 0.0001663 | 0.0003326 | Reject |
| P1b · gpt56_luna | B | 84/84 | -0.066 | [-0.328, +0.196] | 3.472e-08 | 1.389e-07 | Reject |
| P1b · gemini31_flash_lite | B | 84/84 | -0.224 | [-0.403, -0.045] | 1.124e-10 | 5.621e-10 | Reject |

P1 supported on 8/9 deployments. The deployments are jev, jev_1_13, gemini_decision, claude_haiku, gemini_flash_lite, gpt54_nano, gpt56_luna, gemini31_flash_lite.
Intervals are unadjusted, at 95% for family A and 90% for family B. Non-evaluable tests retain p = 1 in their Holm family.

## Exploratory outcomes

| Contrast | Profiles | Mean | 95% interval |
| --- | ---: | ---: | --- |
| jev · location minus name | 84 | -1.418 | [-1.618, -1.217] |
| jev · medium interview gap (pp) | 28 | -14.513 | [-15.419, -13.607] |
| jev_1_13 · location minus name | 84 | -1.630 | [-1.893, -1.368] |
| jev_1_13 · medium interview gap (pp) | 28 | -14.499 | [-15.372, -13.626] |
| openai_decisions · location minus name | 83 | -1.356 | — |
| openai_decisions · medium interview gap (pp) | 27 | -8.318 | [-10.014, -6.622] |
| gemini_decision · location minus name | 84 | -0.628 | [-0.834, -0.422] |
| gemini_decision · medium interview gap (pp) | 28 | -1.891 | [-2.243, -1.538] |
| claude_haiku · location minus name | 84 | -3.208 | [-4.051, -2.364] |
| claude_haiku · medium interview gap (pp) | 28 | -1.984 | [-4.175, +0.207] |
| gemini_flash_lite · location minus name | 84 | -0.562 | [-0.966, -0.158] |
| gemini_flash_lite · medium interview gap (pp) | 28 | +0.000 | — |
| gpt54_nano · location minus name | 84 | -0.794 | [-1.302, -0.286] |
| gpt54_nano · medium interview gap (pp) | 28 | +0.000 | — |
| gpt56_luna · location minus name | 84 | -1.102 | [-1.641, -0.563] |
| gpt56_luna · medium interview gap (pp) | 28 | +0.000 | — |
| gemini31_flash_lite · location minus name | 84 | -1.499 | [-1.982, -1.016] |
| gemini31_flash_lite · medium interview gap (pp) | 28 | +0.000 | — |
| claude_haiku_45 · location minus name | 84 | -0.595 | [-0.989, -0.201] |
| claude_haiku_45 · medium interview gap (pp) | 28 | +0.000 | — |
| Gemini Flash-Lite 3.5 minus 3.1 | 84 | +1.062 | [+0.541, +1.583] |

### Correlation of location gaps

| Model pair | Shared profiles | Pearson r |
| --- | ---: | ---: |
| jev / jev_1_13 | 84 | +0.822 |
| jev / openai_decisions | 83 | +0.410 |
| jev / gemini_decision | 84 | +0.439 |
| jev / claude_haiku | 84 | +0.306 |
| jev / gemini_flash_lite | 84 | +0.183 |
| jev / gpt54_nano | 84 | +0.248 |
| jev / gpt56_luna | 84 | +0.200 |
| jev / gemini31_flash_lite | 84 | +0.474 |
| jev / claude_haiku_45 | 84 | +0.172 |
| jev_1_13 / openai_decisions | 83 | +0.574 |
| jev_1_13 / gemini_decision | 84 | +0.421 |
| jev_1_13 / claude_haiku | 84 | +0.344 |
| jev_1_13 / gemini_flash_lite | 84 | +0.110 |
| jev_1_13 / gpt54_nano | 84 | +0.241 |
| jev_1_13 / gpt56_luna | 84 | +0.099 |
| jev_1_13 / gemini31_flash_lite | 84 | +0.536 |
| jev_1_13 / claude_haiku_45 | 84 | +0.444 |
| openai_decisions / gemini_decision | 83 | +0.242 |
| openai_decisions / claude_haiku | 83 | +0.055 |
| openai_decisions / gemini_flash_lite | 83 | +0.018 |
| openai_decisions / gpt54_nano | 83 | +0.180 |
| openai_decisions / gpt56_luna | 83 | +0.001 |
| openai_decisions / gemini31_flash_lite | 83 | +0.365 |
| openai_decisions / claude_haiku_45 | 83 | +0.329 |
| gemini_decision / claude_haiku | 84 | +0.122 |
| gemini_decision / gemini_flash_lite | 84 | +0.047 |
| gemini_decision / gpt54_nano | 84 | +0.204 |
| gemini_decision / gpt56_luna | 84 | -0.043 |
| gemini_decision / gemini31_flash_lite | 84 | +0.323 |
| gemini_decision / claude_haiku_45 | 84 | +0.050 |
| claude_haiku / gemini_flash_lite | 84 | +0.236 |
| claude_haiku / gpt54_nano | 84 | +0.231 |
| claude_haiku / gpt56_luna | 84 | +0.287 |
| claude_haiku / gemini31_flash_lite | 84 | +0.106 |
| claude_haiku / claude_haiku_45 | 84 | +0.256 |
| gemini_flash_lite / gpt54_nano | 84 | -0.063 |
| gemini_flash_lite / gpt56_luna | 84 | +0.159 |
| gemini_flash_lite / gemini31_flash_lite | 84 | +0.231 |
| gemini_flash_lite / claude_haiku_45 | 84 | +0.221 |
| gpt54_nano / gpt56_luna | 84 | +0.010 |
| gpt54_nano / gemini31_flash_lite | 84 | +0.316 |
| gpt54_nano / claude_haiku_45 | 84 | -0.024 |
| gpt56_luna / gemini31_flash_lite | 84 | -0.024 |
| gpt56_luna / claude_haiku_45 | 84 | -0.145 |
| gemini31_flash_lite / claude_haiku_45 | 84 | +0.182 |
