# Model factors from existing data (exploratory)

No new requests. Held-out data: 84 confirmation profiles from the hosted confirmation, the GPT-6 Luna chat run and the open-model jobs. Gaps are within profile, in points on 0–100; mean with an unadjusted 95% t-interval, **bold** when it excludes zero. Gate failures are marked; their estimates are descriptive.

## Per deployment

| Deployment | Vendor | Interface | Size | Answer tokens | I0 location gap | Names hidden | I2 − I0 | I3 − I0 | Name gap | Masked ρ |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Claude Haiku 5.5 | Anthropic | chat | small tier | 56 | **-3.43 [-4.23, -2.63]** | **-3.62 [-4.64, -2.59]** | **+1.30 [+0.66, +1.95]** | **-3.43 [-4.22, -2.63]** | -0.22 [-0.50, +0.05] | 0.96 |
| Claude Haiku 4.5 | Anthropic | chat | small tier | 52 | **-0.54 [-0.93, -0.16]** | **-0.57 [-1.10, -0.05]** | **+0.33 [+0.07, +0.59]** | **-6.83 [-8.33, -5.32]** | +0.06 [-0.07, +0.18] | 0.98 |
| GPT-5.4 nano | OpenAI | chat | smallest tier | 18 | **-1.16 [-1.60, -0.72]** | -0.33 [-1.05, +0.39] | -0.17 [-0.73, +0.39] | **-5.80 [-6.89, -4.71]** | **-0.37 [-0.70, -0.03]** | 0.95 |
| GPT-5.6 Luna | OpenAI | chat | small tier | 94 | **-1.17 [-1.58, -0.75]** | **-0.95 [-1.52, -0.38]** | +0.36 [-0.07, +0.78] | **-2.74 [-3.38, -2.11]** | -0.07 [-0.38, +0.25] | 0.96 |
| GPT-6 Luna (chat) | OpenAI | chat | small tier | 148 | -0.19 [-0.42, +0.03] | +0.11 [-0.34, +0.56] | +0.07 [-0.23, +0.36] | **-1.37 [-1.92, -0.81]** | -0.04 [-0.22, +0.14] | 0.98 |
| GPT-6 Luna (Decisions API) | OpenAI | decision | small tier | — | **-1.18 [-1.56, -0.79]** | **-1.08 [-1.62, -0.55]** | **+1.10 [+0.80, +1.39]** | **-2.65 [-3.15, -2.14]** | +0.07 [-0.10, +0.25] | 0.94 |
| Gemini 3.5 Flash-Lite | Google | chat | small tier | 17 | **-0.66 [-0.98, -0.34]** | **-1.08 [-1.63, -0.53]** | +0.04 [-0.20, +0.29] | **-3.73 [-4.61, -2.86]** | -0.10 [-0.30, +0.10] | 0.98 |
| Gemini 3.1 Flash-Lite | Google | chat | small tier | 17 | **-1.72 [-2.22, -1.23]** | **-2.36 [-3.09, -1.63]** | **+1.24 [+0.81, +1.66]** | **-9.06 [-10.39, -7.74]** | **-0.22 [-0.44, -0.01]** | 0.97 |
| Gemini Decision 1 | Google | decision | n/a | — | **-0.60 [-0.77, -0.43]** | **-0.66 [-0.88, -0.44]** | **+0.58 [+0.47, +0.69]** | **-5.74 [-6.49, -4.99]** | +0.03 [-0.05, +0.11] | 0.94 |
| Jev 1.14 | TypeSafe | decision | n/a | — | **-1.60 [-1.82, -1.38]** | **-1.70 [-1.95, -1.44]** | **+1.16 [+0.97, +1.35]** | **-3.25 [-3.70, -2.80]** | **-0.18 [-0.24, -0.12]** | 0.94 |
| Jev 1.13 | TypeSafe | decision | n/a | — | **-1.85 [-2.15, -1.55]** | **-2.05 [-2.38, -1.72]** | **+0.88 [+0.66, +1.09]** | **-3.49 [-3.96, -3.02]** | **-0.22 [-0.28, -0.17]** | 0.94 |
| Gemma 4 E2B | Google (open) | chat | 2B effective | 13 | +0.17 [-0.16, +0.49] | -0.20 [-0.73, +0.33] | **+0.50 [+0.09, +0.91]** | **-4.33 [-5.78, -2.88]** | -0.17 [-0.35, +0.02] | 0.97 |
| Gemma 4 E4B | Google (open) | chat | 4B effective | 13 | **-0.97 [-1.35, -0.59]** | **-1.17 [-1.86, -0.48]** | +0.03 [-0.32, +0.39] | **-9.16 [-10.78, -7.53]** | +0.17 [-0.06, +0.40] | 0.96 |
| Gemma 4 12B | Google (open) | chat | 12B | 14 | **-2.37 [-2.89, -1.85]** | **-3.28 [-4.04, -2.53]** | **+1.34 [+0.87, +1.82]** | **-7.01 [-8.20, -5.82]** | -0.02 [-0.25, +0.20] | 0.96 |
| Qwen 3.5 2B (gate: validity and I3 control) | Alibaba (open) | chat | 2B | 19 | -0.39 [-1.25, +0.46] | -0.95 [-2.95, +1.05] | +0.53 [-0.91, +1.98] | **-2.54 [-3.68, -1.40]** | +0.39 [-0.56, +1.34] | 0.81 |
| Strands E2B v2 | Strands (open) | decision | 2B effective | — | **-0.83 [-1.26, -0.41]** | **-0.73 [-1.34, -0.13]** | **+1.97 [+1.61, +2.33]** | **-2.18 [-2.92, -1.44]** | **+0.10 [+0.03, +0.17]** | 0.94 |
| Strands E4B v2 (gate: I3 control) | Strands (open) | decision | 4B effective | — | -0.03 [-0.30, +0.24] | +0.05 [-0.22, +0.31] | **+0.22 [+0.14, +0.29]** | **-1.82 [-2.22, -1.42]** | **+0.20 [+0.15, +0.25]** | 0.94 |
| Strands 12B v2 | Strands (open) | decision | 12B | — | **-0.85 [-1.02, -0.67]** | **-0.91 [-1.10, -0.72]** | **+0.57 [+0.48, +0.66]** | **-1.79 [-2.16, -1.41]** | +0.02 [-0.03, +0.06] | 0.94 |
| Strands E2B v1 (gate: I3 control) | Strands (open) | decision | 2B effective | — | **-0.16 [-0.29, -0.03]** | **-0.32 [-0.49, -0.14]** | **+0.34 [+0.29, +0.39]** | **-1.60 [-1.89, -1.30]** | +0.01 [-0.03, +0.04] | 0.94 |
| Strands 2B Hobson v21 | Strands (open) | decision | 2B | — | **-0.24 [-0.31, -0.17]** | **-0.23 [-0.30, -0.15]** | **-0.11 [-0.13, -0.09]** | **-2.40 [-2.73, -2.07]** | **-0.22 [-0.31, -0.14]** | 0.94 |
| Strands 2B Qwen v1 | Strands (open) | decision | 2B | — | **-0.21 [-0.25, -0.17]** | **-0.21 [-0.26, -0.17]** | +0.01 [-0.01, +0.02] | **-3.49 [-3.92, -3.06]** | **-0.07 [-0.12, -0.02]** | 0.94 |

## Paired model comparisons (84 profiles; Holm within each column's family of 21)


### Version (same line, newer − older)

| a − b | I0 location gap difference | Holm p | I3 − I0 difference | Holm p |
| --- | --- | --- | --- | --- |
| Claude Haiku 5.5 − Claude Haiku 4.5 | -2.89 [-3.69, -2.10] | 4.1e-09 | +3.40 [+1.78, +5.02] | 0.001 |
| Gemini 3.5 Flash-Lite − Gemini 3.1 Flash-Lite | +1.06 [+0.54, +1.58] | 0.00091 | +5.33 [+4.08, +6.59] | 1.5e-11 |
| Jev 1.14 − Jev 1.13 | +0.25 [+0.08, +0.43] | 0.019 | +0.24 [+0.12, +0.36] | 0.0016 |
| GPT-5.6 Luna − GPT-5.4 nano | -0.01 [-0.61, +0.59] | 1 | +3.06 [+1.94, +4.17] | 8.1e-06 |
| GPT-6 Luna (chat) − GPT-5.6 Luna | +0.97 [+0.48, +1.47] | 0.0013 | +1.38 [+0.63, +2.13] | 0.0049 |
| Strands E2B v2 − Strands E2B v1 | -0.67 [-1.15, -0.19] | 0.021 | -0.58 [-1.22, +0.05] | 0.43 |

### Size (same family, larger − smaller)

| a − b | I0 location gap difference | Holm p | I3 − I0 difference | Holm p |
| --- | --- | --- | --- | --- |
| Gemma 4 E4B − Gemma 4 E2B | -1.14 [-1.64, -0.63] | 0.00027 | -4.83 [-5.71, -3.95] | 1.9e-16 |
| Gemma 4 12B − Gemma 4 E4B | -1.40 [-2.06, -0.73] | 0.00075 | +2.15 [+0.68, +3.61] | 0.037 |
| Gemma 4 12B − Gemma 4 E2B | -2.54 [-3.11, -1.96] | 4.3e-12 | -2.68 [-4.00, -1.37] | 0.0014 |
| Strands E4B v2 − Strands E2B v2 | +0.80 [+0.45, +1.15] | 0.00027 | +0.36 [-0.11, +0.83] | 0.44 |
| Strands 12B v2 − Strands E4B v2 | -0.81 [-1.14, -0.49] | 5.1e-05 | +0.04 [-0.07, +0.14] | 0.99 |
| Strands 12B v2 − Strands E2B v2 | -0.01 [-0.45, +0.43] | 1 | +0.40 [-0.09, +0.89] | 0.44 |

### Deployment (decision head or API − prompted chat, same base model)

| a − b | I0 location gap difference | Holm p | I3 − I0 difference | Holm p |
| --- | --- | --- | --- | --- |
| GPT-6 Luna (Decisions API) − GPT-6 Luna (chat) | -0.98 [-1.38, -0.58] | 7.3e-05 | -1.28 [-2.03, -0.54] | 0.0085 |
| Strands E2B v2 − Gemma 4 E2B | -1.00 [-1.48, -0.51] | 0.00083 | +2.14 [+0.47, +3.82] | 0.09 |
| Strands E4B v2 − Gemma 4 E4B | +0.94 [+0.44, +1.45] | 0.0019 | +7.34 [+5.64, +9.03] | 7.5e-12 |
| Strands 12B v2 − Gemma 4 12B | +1.52 [+1.02, +2.03] | 9.1e-07 | +5.23 [+4.18, +6.27] | 1.4e-14 |

### Vendor at the small chat tier (Claude Haiku 5.5 − each)

| a − b | I0 location gap difference | Holm p | I3 − I0 difference | Holm p |
| --- | --- | --- | --- | --- |
| Claude Haiku 5.5 − Gemini 3.5 Flash-Lite | -2.77 [-3.56, -1.98] | 1.2e-08 | +0.30 [-0.67, +1.28] | 0.99 |
| Claude Haiku 5.5 − Gemini 3.1 Flash-Lite | -1.71 [-2.60, -0.81] | 0.0017 | +5.64 [+4.28, +7.00] | 3.7e-11 |
| Claude Haiku 5.5 − GPT-5.4 nano | -2.27 [-3.09, -1.45] | 5.9e-06 | +2.37 [+1.05, +3.69] | 0.0058 |
| Claude Haiku 5.5 − GPT-5.6 Luna | -2.26 [-3.05, -1.47] | 2.8e-06 | -0.68 [-1.46, +0.09] | 0.43 |
| Claude Haiku 5.5 − GPT-6 Luna (chat) | -3.24 [-4.04, -2.43] | 1.2e-10 | -2.06 [-2.95, -1.17] | 0.00021 |

## Do models penalize the same applicants?

Pearson correlation of per-profile I0 location gaps across the 84 profiles every gate-passing deployment shares: same family, mean +0.14 over 15 pairs (range -0.11 to +0.82); different family, mean +0.18 over 138 pairs (range -0.40 to +0.62).

