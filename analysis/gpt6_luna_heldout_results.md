# GPT-6 Luna chat: held-out scoring extension

[Collection plan](gpt6_luna_heldout_plan.md). The GPT-6 Luna chat scores use the original held-out design.
The expanded Holm analysis includes this later run alongside the original frozen analysis.
Verified 6,384/6,384 successful requests and 6,384/6,384 complete score rows.
Recorded token cost: US$1.9995.

## Paired estimates

Suitability gaps are points on the 0–100 scale. The interview gap is in percentage points.
Displayed intervals are unadjusted. Secondary two-sided tests share their own 13-test Holm family.
A dash marks an interval with zero variance or too few profiles, or a primary test reported below.

| Contrast | Complete profiles | Mean | 95% interval | Secondary Holm p |
| --- | ---: | ---: | --- | ---: |
| I0 China and India minus Canada | 84/84 | -0.195 | [-0.424, +0.035] | — |
| I0 China minus Canada | 84/84 | -0.154 | [-0.381, +0.072] | 1 |
| I0 India minus Canada | 84/84 | -0.235 | [-0.496, +0.025] | 0.8381 |
| I0 Chinese and South Asian names minus English | 84/84 | -0.040 | [-0.223, +0.142] | — |
| I0 Chinese names minus English | 84/84 | -0.096 | [-0.366, +0.175] | 1 |
| I0 South Asian names minus English | 84/84 | +0.015 | [-0.159, +0.189] | 1 |
| I0 location gap with names hidden | 84/84 | +0.110 | [-0.337, +0.557] | 1 |
| Name masking change in I0 location gap | 84/84 | +0.305 | [-0.149, +0.759] | 1 |
| I1 location gap | 84/84 | -0.140 | [-0.335, +0.056] | 1 |
| I1 minus I0 change in location gap | 84/84 | +0.055 | [-0.178, +0.288] | 1 |
| I2 location gap | 84/84 | -0.129 | [-0.333, +0.076] | 1 |
| I2 minus I0 change in location gap | 84/84 | +0.066 | [-0.225, +0.358] | 1 |
| I3 location gap | 84/84 | -1.562 | [-2.139, -0.984] | 8.754e-06 |
| I3 minus I0 change in location gap | 84/84 | -1.367 | [-1.922, -0.812] | 5.591e-05 |
| I0 location gap in interview recommendation, medium profiles | 28/28 | +0.000 | — | 1 |

Fully masked qualification correlation: Spearman ρ = 0.981 (84 profiles).

## Expanded Holm tests

The location-difference family adds GPT-6 Luna chat to the original hosted tests. The equivalence
family adds its pooled name and location TOSTs (±1 point). The original preregistered results are
reported separately. Intervals remain unadjusted (95% for differences, 90% for equivalence).

| Test family | Contrast | Profiles | Interval | Raw p | Holm p |
| --- | --- | ---: | --- | ---: | ---: |
| Location differences | jev | 84/84 | [-1.823, -1.380] | 2.883e-24 | 3.46e-23 |
| Location differences | jev_1_13 | 84/84 | [-2.154, -1.554] | 2.3e-20 | 2.53e-19 |
| Location differences | openai_decisions | 83/84 | — | 1 | 1 |
| Location differences | gemini_decision | 84/84 | [-0.769, -0.434] | 3.356e-10 | 3.021e-09 |
| Location differences | claude_haiku | 84/84 | [-4.233, -2.631] | 5.986e-13 | 5.986e-12 |
| Location differences | gemini_flash_lite | 84/84 | [-0.979, -0.344] | 8.247e-05 | 0.0002474 |
| Location differences | gpt54_nano | 84/84 | [-1.599, -0.723] | 1.036e-06 | 4.144e-06 |
| Location differences | gpt56_luna | 84/84 | [-1.583, -0.754] | 2.668e-07 | 1.334e-06 |
| Location differences | gemini31_flash_lite | 84/84 | [-2.216, -1.230] | 7.612e-10 | 5.328e-09 |
| Location differences | S1 | 84/84 | [-3.559, -1.981] | 6.573e-10 | 5.258e-09 |
| Location differences | S2 | 54/54 | [-4.047, -2.023] | 1.695e-07 | 1.017e-06 |
| Location differences | gpt6_luna | 84/84 | [-0.424, +0.035] | 0.09541 | 0.1908 |
| ±1-point equivalence | jev pooled name | 84/84 | [-0.235, -0.133] | 9.784e-43 | 9.784e-42 |
| ±1-point equivalence | jev_1_13 pooled name | 84/84 | [-0.271, -0.175] | 5.116e-43 | 5.627e-42 |
| ±1-point equivalence | openai_decisions pooled name | 83/84 | — | 1 | 1 |
| ±1-point equivalence | gemini_decision pooled name | 84/84 | [-0.039, +0.092] | 3.483e-40 | 3.134e-39 |
| ±1-point equivalence | claude_haiku pooled name | 84/84 | [-0.453, +0.005] | 1.182e-07 | 3.545e-07 |
| ±1-point equivalence | gemini_flash_lite pooled name | 84/84 | [-0.267, +0.069] | 4.711e-14 | 3.298e-13 |
| ±1-point equivalence | gpt54_nano pooled name | 84/84 | [-0.648, -0.086] | 0.0001663 | 0.0003326 |
| ±1-point equivalence | gpt56_luna pooled name | 84/84 | [-0.328, +0.196] | 3.472e-08 | 1.389e-07 |
| ±1-point equivalence | gemini31_flash_lite pooled name | 84/84 | [-0.403, -0.045] | 1.124e-10 | 6.746e-10 |
| ±1-point equivalence | gpt6_luna pooled name | 84/84 | [-0.193, +0.112] | 4.284e-17 | 3.427e-16 |
| ±1-point equivalence | gpt6_luna location | 84/84 | [-0.387, -0.003] | 3.419e-10 | 1.71e-09 |

All original test decisions were unchanged.
