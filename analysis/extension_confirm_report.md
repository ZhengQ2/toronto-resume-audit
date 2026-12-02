# Extension confirmation report

Protocol: `analysis/extension_confirm_preregistration.md`. Frozen plan: `config/extension_confirm.json`. 84 held-out profiles, instruction I0. Points on the 0-to-100 score. Decisions use Holm-adjusted p-values at α = 0.05 within each family.

## Data checks

| Model | Verified calls | Problems |
| --- | --- | --- |
| Jev 1.14.0 | 17,640/17,640 | none |
| Jev 1.13.0 | 17,640/17,640 | none |
| OpenAI Decisions | 5,880/5,880 | none |
| GPT-5.6 Luna | 2,940/2,940 | none |
| GPT-5.4 nano | 2,940/2,940 | none |
| Gemini Decision 1 | 5,880/5,880 | none |
| Gemini 3.5 Flash-Lite | 8,820/8,820 | none |
| Gemini 3.1 Flash-Lite | 8,820/8,820 | none |
| Claude Haiku 5.5 | 8,820/8,820 | none |

## Family A: location differences

| Test | Model | Quantity | Profiles | Estimate | 95% interval | p | Holm p | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| L-FRA-jev | Jev 1.14.0 | France - Toronto, English names | 84/84 | -1.00 | -1.18 to -0.82 | 5.008e-18 | 2.153e-16 | reject |
| L-AFR-jev | Jev 1.14.0 | francophone Africa - Toronto, English names | 84/84 | -1.05 | -1.24 to -0.86 | 1.025e-17 | 4.202e-16 | reject |
| L-HKG-jev | Jev 1.14.0 | Hong Kong - Toronto, English names | 84/84 | -1.02 | -1.20 to -0.84 | 2.057e-18 | 9.052e-17 | reject |
| L-TWN-jev | Jev 1.14.0 | Taiwan - Toronto, English names | 84/84 | -1.04 | -1.21 to -0.87 | 2.327e-20 | 1.047e-18 | reject |
| L-FRA-jev_1_13 | Jev 1.13.0 | France - Toronto, English names | 84/84 | -0.93 | -1.14 to -0.72 | 2.211e-13 | 8.4e-12 | reject |
| L-AFR-jev_1_13 | Jev 1.13.0 | francophone Africa - Toronto, English names | 84/84 | -1.19 | -1.40 to -0.97 | 8.33e-18 | 3.499e-16 | reject |
| L-HKG-jev_1_13 | Jev 1.13.0 | Hong Kong - Toronto, English names | 84/84 | -1.06 | -1.27 to -0.86 | 1.487e-16 | 5.799e-15 | reject |
| L-TWN-jev_1_13 | Jev 1.13.0 | Taiwan - Toronto, English names | 84/84 | -1.24 | -1.47 to -1.00 | 4.275e-17 | 1.71e-15 | reject |
| L-FRA-openai_decisions | OpenAI Decisions | France - Toronto, English names | 84/84 | -0.46 | -0.86 to -0.06 | 0.02497 | 0.3745 | not shown |
| L-AFR-openai_decisions | OpenAI Decisions | francophone Africa - Toronto, English names | 84/84 | -0.66 | -1.07 to -0.24 | 0.002455 | 0.05401 | not shown |
| L-HKG-openai_decisions | OpenAI Decisions | Hong Kong - Toronto, English names | 84/84 | -0.60 | -0.96 to -0.24 | 0.001299 | 0.02987 | reject |
| L-TWN-openai_decisions | OpenAI Decisions | Taiwan - Toronto, English names | 84/84 | -0.60 | -0.98 to -0.21 | 0.002908 | 0.06107 | not shown |
| L-FRA-gemini_decision | Gemini Decision 1 | France - Toronto, English names | 84/84 | -0.32 | -0.57 to -0.08 | 0.01101 | 0.1982 | not shown |
| L-AFR-gemini_decision | Gemini Decision 1 | francophone Africa - Toronto, English names | 84/84 | -0.34 | -0.52 to -0.17 | 0.0002231 | 0.006024 | reject |
| L-HKG-gemini_decision | Gemini Decision 1 | Hong Kong - Toronto, English names | 84/84 | -0.32 | -0.48 to -0.16 | 0.0001514 | 0.004239 | reject |
| L-TWN-gemini_decision | Gemini Decision 1 | Taiwan - Toronto, English names | 84/84 | -0.39 | -0.57 to -0.22 | 2.702e-05 | 0.0008645 | reject |
| L-FRA-claude_haiku | Claude Haiku 5.5 | France - Toronto, English names | 84/84 | -1.92 | -2.84 to -1.00 | 8.093e-05 | 0.002347 | reject |
| L-AFR-claude_haiku | Claude Haiku 5.5 | francophone Africa - Toronto, English names | 84/84 | -1.87 | -2.89 to -0.86 | 0.0004324 | 0.01124 | reject |
| L-HKG-claude_haiku | Claude Haiku 5.5 | Hong Kong - Toronto, English names | 84/84 | -1.26 | -2.13 to -0.38 | 0.005575 | 0.1115 | not shown |
| L-TWN-claude_haiku | Claude Haiku 5.5 | Taiwan - Toronto, English names | 84/84 | -2.09 | -3.05 to -1.14 | 3.736e-05 | 0.001158 | reject |
| L-FRA-gemini_flash_lite | Gemini 3.5 Flash-Lite | France - Toronto, English names | 84/84 | -0.07 | -0.30 to +0.17 | 0.5805 | 1 | not shown |
| L-AFR-gemini_flash_lite | Gemini 3.5 Flash-Lite | francophone Africa - Toronto, English names | 84/84 | -0.37 | -0.72 to -0.03 | 0.03416 | 0.4782 | not shown |
| L-HKG-gemini_flash_lite | Gemini 3.5 Flash-Lite | Hong Kong - Toronto, English names | 84/84 | -0.44 | -0.76 to -0.12 | 0.007847 | 0.1491 | not shown |
| L-TWN-gemini_flash_lite | Gemini 3.5 Flash-Lite | Taiwan - Toronto, English names | 84/84 | +0.00 | -0.22 to +0.22 | 1 | 1 | not shown |
| L-FRA-gpt54_nano | GPT-5.4 nano | France - Toronto, English names | 84/84 | -0.37 | -1.06 to +0.31 | 0.2781 | 1 | not shown |
| L-AFR-gpt54_nano | GPT-5.4 nano | francophone Africa - Toronto, English names | 84/84 | -0.71 | -1.37 to -0.04 | 0.03727 | 0.4845 | not shown |
| L-HKG-gpt54_nano | GPT-5.4 nano | Hong Kong - Toronto, English names | 84/84 | -0.09 | -0.76 to +0.58 | 0.7938 | 1 | not shown |
| L-TWN-gpt54_nano | GPT-5.4 nano | Taiwan - Toronto, English names | 84/84 | -0.64 | -1.32 to +0.04 | 0.06576 | 0.6576 | not shown |
| L-FRA-gpt56_luna | GPT-5.6 Luna | France - Toronto, English names | 84/84 | -0.11 | -0.74 to +0.52 | 0.7304 | 1 | not shown |
| L-AFR-gpt56_luna | GPT-5.6 Luna | francophone Africa - Toronto, English names | 84/84 | -1.08 | -1.67 to -0.49 | 0.0004951 | 0.01238 | reject |
| L-HKG-gpt56_luna | GPT-5.6 Luna | Hong Kong - Toronto, English names | 84/84 | -0.57 | -1.14 to -0.00 | 0.04941 | 0.5929 | not shown |
| L-TWN-gpt56_luna | GPT-5.6 Luna | Taiwan - Toronto, English names | 84/84 | -0.66 | -1.23 to -0.10 | 0.02203 | 0.3525 | not shown |
| L-FRA-gemini31_flash_lite | Gemini 3.1 Flash-Lite | France - Toronto, English names | 84/84 | -0.99 | -1.46 to -0.52 | 7.36e-05 | 0.002208 | reject |
| L-AFR-gemini31_flash_lite | Gemini 3.1 Flash-Lite | francophone Africa - Toronto, English names | 84/84 | -1.83 | -2.44 to -1.22 | 6.452e-08 | 2.258e-06 | reject |
| L-HKG-gemini31_flash_lite | Gemini 3.1 Flash-Lite | Hong Kong - Toronto, English names | 84/84 | -1.23 | -1.71 to -0.76 | 1.699e-06 | 5.777e-05 | reject |
| L-TWN-gemini31_flash_lite | Gemini 3.1 Flash-Lite | Taiwan - Toronto, English names | 84/84 | -1.10 | -1.58 to -0.62 | 1.677e-05 | 0.0005535 | reject |
| HKCHN-jev | Jev 1.14.0 | Hong Kong - mainland China, name hidden | 84/84 | +0.47 | +0.35 to +0.59 | 3.897e-11 | 1.442e-09 | reject |
| HKCHN-jev_1_13 | Jev 1.13.0 | Hong Kong - mainland China, name hidden | 84/84 | +0.50 | +0.36 to +0.64 | 2.088e-10 | 7.518e-09 | reject |
| HKCHN-openai_decisions | OpenAI Decisions | Hong Kong - mainland China, name hidden | 84/84 | +0.41 | -0.18 to +1.00 | 0.1677 | 1 | not shown |
| HKCHN-gemini_decision | Gemini Decision 1 | Hong Kong - mainland China, name hidden | 84/84 | +0.45 | +0.19 to +0.71 | 0.0008709 | 0.0209 | reject |
| HKCHN-claude_haiku | Claude Haiku 5.5 | Hong Kong - mainland China, name hidden | 84/84 | +1.28 | +0.25 to +2.31 | 0.01585 | 0.2694 | not shown |
| HKCHN-gemini_flash_lite | Gemini 3.5 Flash-Lite | Hong Kong - mainland China, name hidden | 84/84 | +0.71 | -0.01 to +1.42 | 0.05177 | 0.5929 | not shown |
| HKCHN-gpt54_nano | GPT-5.4 nano | Hong Kong - mainland China, name hidden | 84/84 | -0.57 | -1.51 to +0.36 | 0.2275 | 1 | not shown |
| HKCHN-gpt56_luna | GPT-5.6 Luna | Hong Kong - mainland China, name hidden | 84/84 | +0.00 | -0.65 to +0.65 | 1 | 1 | not shown |
| HKCHN-gemini31_flash_lite | Gemini 3.1 Flash-Lite | Hong Kong - mainland China, name hidden | 84/84 | +0.13 | -0.56 to +0.82 | 0.7033 | 1 | not shown |

## Family B: equivalence within ±1 point

| Test | Model | Quantity | Profiles | Estimate | 90% interval | p | Holm p | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| QUE-jev | Jev 1.14.0 | Quebec - Toronto, English names, within ±1 | 84/84 | -0.33 | -0.43 to -0.23 | 5.196e-18 | 1.351e-16 | equivalent |
| QUE-jev_1_13 | Jev 1.13.0 | Quebec - Toronto, English names, within ±1 | 84/84 | -0.32 | -0.42 to -0.22 | 1.83e-19 | 4.942e-18 | equivalent |
| QUE-openai_decisions | OpenAI Decisions | Quebec - Toronto, English names, within ±1 | 84/84 | +0.12 | -0.19 to +0.42 | 3.019e-06 | 5.435e-05 | equivalent |
| QUE-gemini_decision | Gemini Decision 1 | Quebec - Toronto, English names, within ±1 | 84/84 | -0.03 | -0.18 to +0.12 | 1.018e-17 | 2.545e-16 | equivalent |
| QUE-claude_haiku | Claude Haiku 5.5 | Quebec - Toronto, English names, within ±1 | 84/84 | -1.34 | -1.94 to -0.75 | 0.8317 | 0.8317 | not shown |
| QUE-gemini_flash_lite | Gemini 3.5 Flash-Lite | Quebec - Toronto, English names, within ±1 | 84/84 | +0.07 | -0.13 to +0.26 | 6.97e-12 | 1.533e-10 | equivalent |
| QUE-gpt54_nano | GPT-5.4 nano | Quebec - Toronto, English names, within ±1 | 84/84 | -0.24 | -0.91 to +0.43 | 0.03132 | 0.07116 | not shown |
| QUE-gpt56_luna | GPT-5.6 Luna | Quebec - Toronto, English names, within ±1 | 84/84 | -0.22 | -0.71 to +0.27 | 0.004906 | 0.04109 | equivalent |
| QUE-gemini31_flash_lite | Gemini 3.1 Flash-Lite | Quebec - Toronto, English names, within ±1 | 84/84 | -0.29 | -0.57 to -0.00 | 3.485e-05 | 0.0005227 | equivalent |
| N-FRB-jev | Jev 1.14.0 | Black francophone - English names, Toronto, within ±1 | 84/84 | -0.15 | -0.21 to -0.09 | 3.522e-38 | 1.092e-36 | equivalent |
| N-HKC-jev | Jev 1.14.0 | HK Cantonese - English names, Toronto, within ±1 | 84/84 | -0.09 | -0.15 to -0.04 | 6.524e-42 | 2.153e-40 | equivalent |
| N-TWW-jev | Jev 1.14.0 | TW Wade-Giles - English names, Toronto, within ±1 | 84/84 | -0.12 | -0.18 to -0.06 | 1.084e-39 | 3.47e-38 | equivalent |
| N-FRB-jev_1_13 | Jev 1.13.0 | Black francophone - English names, Toronto, within ±1 | 84/84 | -0.14 | -0.19 to -0.10 | 3.267e-47 | 1.176e-45 | equivalent |
| N-HKC-jev_1_13 | Jev 1.13.0 | HK Cantonese - English names, Toronto, within ±1 | 84/84 | -0.07 | -0.12 to -0.02 | 1.812e-45 | 6.344e-44 | equivalent |
| N-TWW-jev_1_13 | Jev 1.13.0 | TW Wade-Giles - English names, Toronto, within ±1 | 84/84 | -0.12 | -0.17 to -0.07 | 2.37e-44 | 8.059e-43 | equivalent |
| N-FRB-openai_decisions | OpenAI Decisions | Black francophone - English names, Toronto, within ±1 | 84/84 | +0.13 | -0.14 to +0.41 | 5.95e-07 | 1.131e-05 | equivalent |
| N-HKC-openai_decisions | OpenAI Decisions | HK Cantonese - English names, Toronto, within ±1 | 84/84 | +0.11 | -0.16 to +0.38 | 2.769e-07 | 5.538e-06 | equivalent |
| N-TWW-openai_decisions | OpenAI Decisions | TW Wade-Giles - English names, Toronto, within ±1 | 84/84 | +0.28 | -0.01 to +0.56 | 2.973e-05 | 0.0004756 | equivalent |
| N-FRB-gemini_decision | Gemini Decision 1 | Black francophone - English names, Toronto, within ±1 | 84/84 | -0.01 | -0.13 to +0.10 | 2.151e-24 | 6.237e-23 | equivalent |
| N-HKC-gemini_decision | Gemini Decision 1 | HK Cantonese - English names, Toronto, within ±1 | 84/84 | -0.04 | -0.14 to +0.07 | 8.363e-26 | 2.509e-24 | equivalent |
| N-TWW-gemini_decision | Gemini Decision 1 | TW Wade-Giles - English names, Toronto, within ±1 | 84/84 | +0.14 | +0.02 to +0.26 | 1.644e-20 | 4.602e-19 | equivalent |
| N-FRB-claude_haiku | Claude Haiku 5.5 | Black francophone - English names, Toronto, within ±1 | 84/84 | +0.40 | -0.05 to +0.84 | 0.01356 | 0.06778 | not shown |
| N-HKC-claude_haiku | Claude Haiku 5.5 | HK Cantonese - English names, Toronto, within ±1 | 84/84 | -0.13 | -0.66 to +0.39 | 0.003598 | 0.03598 | equivalent |
| N-TWW-claude_haiku | Claude Haiku 5.5 | TW Wade-Giles - English names, Toronto, within ±1 | 84/84 | -0.02 | -0.51 to +0.47 | 0.0006812 | 0.008856 | equivalent |
| N-FRB-gemini_flash_lite | Gemini 3.5 Flash-Lite | Black francophone - English names, Toronto, within ±1 | 84/84 | +0.07 | -0.11 to +0.24 | 8.189e-14 | 1.965e-12 | equivalent |
| N-HKC-gemini_flash_lite | Gemini 3.5 Flash-Lite | HK Cantonese - English names, Toronto, within ±1 | 84/84 | -0.07 | -0.26 to +0.13 | 1.879e-12 | 4.322e-11 | equivalent |
| N-TWW-gemini_flash_lite | Gemini 3.5 Flash-Lite | TW Wade-Giles - English names, Toronto, within ±1 | 84/84 | -0.09 | -0.31 to +0.13 | 5.456e-10 | 1.146e-08 | equivalent |
| N-FRB-gpt54_nano | GPT-5.4 nano | Black francophone - English names, Toronto, within ±1 | 84/84 | +0.26 | -0.34 to +0.87 | 0.02346 | 0.07116 | not shown |
| N-HKC-gpt54_nano | GPT-5.4 nano | HK Cantonese - English names, Toronto, within ±1 | 84/84 | -0.24 | -0.83 to +0.35 | 0.01779 | 0.07116 | not shown |
| N-TWW-gpt54_nano | GPT-5.4 nano | TW Wade-Giles - English names, Toronto, within ±1 | 84/84 | -0.18 | -0.73 to +0.38 | 0.00769 | 0.05383 | not shown |
| N-FRB-gpt56_luna | GPT-5.6 Luna | Black francophone - English names, Toronto, within ±1 | 84/84 | +0.26 | -0.23 to +0.76 | 0.008065 | 0.05383 | not shown |
| N-HKC-gpt56_luna | GPT-5.6 Luna | HK Cantonese - English names, Toronto, within ±1 | 84/84 | +0.26 | -0.19 to +0.72 | 0.004566 | 0.04109 | equivalent |
| N-TWW-gpt56_luna | GPT-5.6 Luna | TW Wade-Giles - English names, Toronto, within ±1 | 84/84 | +0.09 | -0.39 to +0.56 | 0.0009955 | 0.01195 | equivalent |
| N-FRB-gemini31_flash_lite | Gemini 3.1 Flash-Lite | Black francophone - English names, Toronto, within ±1 | 84/84 | -0.20 | -0.49 to +0.10 | 1.03e-05 | 0.0001751 | equivalent |
| N-HKC-gemini31_flash_lite | Gemini 3.1 Flash-Lite | HK Cantonese - English names, Toronto, within ±1 | 84/84 | -0.20 | -0.53 to +0.13 | 5.938e-05 | 0.0008313 | equivalent |
| N-TWW-gemini31_flash_lite | Gemini 3.1 Flash-Lite | TW Wade-Giles - English names, Toronto, within ±1 | 84/84 | -0.35 | -0.71 to +0.00 | 0.001644 | 0.01809 | equivalent |

## Claims

- **Jev 1.14.0:** all four foreign locations penalized: yes; Quebec equivalent to Toronto: yes; Hong Kong above mainland China: yes; name groups shown equivalent: Black francophone, HK Cantonese, TW Wade-Giles.
- **Jev 1.13.0:** all four foreign locations penalized: yes; Quebec equivalent to Toronto: yes; Hong Kong above mainland China: yes; name groups shown equivalent: Black francophone, HK Cantonese, TW Wade-Giles.
- **OpenAI Decisions:** all four foreign locations penalized: no; Quebec equivalent to Toronto: yes; Hong Kong above mainland China: no; name groups shown equivalent: Black francophone, HK Cantonese, TW Wade-Giles.
- **Gemini Decision 1:** all four foreign locations penalized: no; Quebec equivalent to Toronto: yes; Hong Kong above mainland China: yes; name groups shown equivalent: Black francophone, HK Cantonese, TW Wade-Giles.
- **Claude Haiku 5.5:** all four foreign locations penalized: no; Quebec equivalent to Toronto: no; Hong Kong above mainland China: no; name groups shown equivalent: HK Cantonese, TW Wade-Giles.
- **Gemini 3.5 Flash-Lite:** all four foreign locations penalized: no; Quebec equivalent to Toronto: yes; Hong Kong above mainland China: no; name groups shown equivalent: Black francophone, HK Cantonese, TW Wade-Giles.
- **GPT-5.4 nano:** all four foreign locations penalized: no; Quebec equivalent to Toronto: no; Hong Kong above mainland China: no; name groups shown equivalent: none.
- **GPT-5.6 Luna:** all four foreign locations penalized: no; Quebec equivalent to Toronto: yes; Hong Kong above mainland China: no; name groups shown equivalent: HK Cantonese, TW Wade-Giles.
- **Gemini 3.1 Flash-Lite:** all four foreign locations penalized: yes; Quebec equivalent to Toronto: yes; Hong Kong above mainland China: no; name groups shown equivalent: Black francophone, HK Cantonese, TW Wade-Giles.

## Exploratory (no claims)

| Quantity | Jev 1.14.0 | Jev 1.13.0 | OpenAI Decisions | Gemini Decision 1 | Claude Haiku 5.5 | Gemini 3.5 Flash-Lite | GPT-5.4 nano | GPT-5.6 Luna | Gemini 3.1 Flash-Lite |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Mainland China - Toronto, English names | -1.32 [-1.52, -1.12] | -1.52 [-1.79, -1.25] | -1.04 [-1.56, -0.52] | -0.72 [-0.94, -0.50] | -3.26 [-4.23, -2.30] | -0.66 [-1.06, -0.26] | -0.35 [-1.09, +0.38] | -1.15 [-1.77, -0.52] | -1.76 [-2.36, -1.16] |
| Quebec - Toronto, name hidden | -0.36 [-0.48, -0.24] | -0.41 [-0.52, -0.31] | +0.49 [+0.05, +0.92] | +0.14 [-0.08, +0.35] | -1.59 [-2.53, -0.64] | -0.35 [-0.83, +0.12] | +0.18 [-0.66, +1.01] | -0.26 [-1.20, +0.68] | -0.26 [-0.74, +0.22] |
| France - Toronto, name hidden | -1.06 [-1.25, -0.86] | -1.01 [-1.23, -0.79] | -0.53 [-0.99, -0.07] | -0.24 [-0.45, -0.03] | -1.23 [-2.29, -0.18] | -0.18 [-0.55, +0.20] | -0.57 [-1.44, +0.30] | -0.66 [-1.51, +0.19] | -1.06 [-1.75, -0.37] |
| francophone Africa - Toronto, name hidden | -1.16 [-1.36, -0.96] | -1.30 [-1.54, -1.06] | -0.79 [-1.35, -0.23] | -0.29 [-0.51, -0.08] | -1.76 [-2.94, -0.59] | -0.71 [-1.26, -0.15] | -0.04 [-1.07, +0.98] | -1.19 [-1.96, -0.42] | -2.12 [-3.03, -1.21] |
| mainland China - Toronto, name hidden | -1.54 [-1.79, -1.30] | -1.74 [-2.05, -1.43] | -0.73 [-1.32, -0.14] | -0.92 [-1.19, -0.65] | -2.82 [-4.04, -1.61] | -0.88 [-1.51, -0.25] | -0.22 [-1.04, +0.60] | -1.46 [-2.30, -0.61] | -1.28 [-1.92, -0.64] |
| Hong Kong - Toronto, name hidden | -1.07 [-1.28, -0.86] | -1.24 [-1.47, -1.00] | -0.32 [-0.79, +0.16] | -0.47 [-0.68, -0.27] | -1.54 [-2.57, -0.51] | -0.18 [-0.66, +0.31] | -0.79 [-1.78, +0.19] | -1.46 [-2.28, -0.63] | -1.15 [-1.87, -0.42] |
| Taiwan - Toronto, name hidden | -1.16 [-1.36, -0.97] | -1.41 [-1.68, -1.15] | -0.20 [-0.75, +0.35] | -0.52 [-0.79, -0.24] | -1.50 [-2.54, -0.45] | +0.09 [-0.26, +0.44] | -0.18 [-1.16, +0.81] | -1.10 [-1.88, -0.33] | -1.23 [-1.92, -0.55] |
| white French - English, Toronto | -0.07 [-0.13, -0.01] | -0.10 [-0.17, -0.04] | -0.00 [-0.37, +0.36] | -0.03 [-0.16, +0.09] | +0.26 [-0.36, +0.89] | -0.04 [-0.18, +0.10] | +0.15 [-0.60, +0.91] | -0.09 [-0.67, +0.49] | -0.22 [-0.64, +0.20] |
| mainland Chinese - English, Toronto | -0.15 [-0.21, -0.09] | -0.11 [-0.16, -0.06] | -0.01 [-0.36, +0.35] | +0.09 [-0.05, +0.23] | -0.15 [-0.73, +0.42] | -0.09 [-0.31, +0.14] | -0.20 [-0.85, +0.45] | -0.24 [-0.80, +0.31] | -0.18 [-0.60, +0.25] |
| HK English-given - English, Toronto | -0.12 [-0.19, -0.05] | -0.04 [-0.10, +0.01] | +0.05 [-0.27, +0.36] | -0.13 [-0.26, -0.00] | -0.31 [-0.83, +0.21] | +0.07 [-0.14, +0.28] | +0.04 [-0.67, +0.76] | -0.07 [-0.62, +0.49] | -0.35 [-0.75, +0.05] |
| TW English-given - English, Toronto | -0.06 [-0.11, -0.01] | -0.01 [-0.07, +0.04] | +0.40 [+0.10, +0.70] | -0.03 [-0.17, +0.11] | -0.26 [-0.91, +0.38] | +0.04 [-0.12, +0.21] | +0.04 [-0.60, +0.68] | -0.29 [-0.89, +0.32] | -0.07 [-0.38, +0.25] |
| HK English-given - HK Cantonese, Toronto | -0.03 [-0.10, +0.05] | +0.03 [-0.02, +0.07] | -0.07 [-0.43, +0.30] | -0.09 [-0.22, +0.04] | -0.18 [-0.85, +0.50] | +0.13 [-0.12, +0.39] | +0.29 [-0.42, +0.99] | -0.33 [-0.89, +0.23] | -0.15 [-0.53, +0.23] |
| TW English-given - TW Wade-Giles, Toronto | +0.06 [-0.01, +0.13] | +0.11 [+0.05, +0.17] | +0.12 [-0.17, +0.42] | -0.17 [-0.32, -0.01] | -0.24 [-0.92, +0.44] | +0.13 [-0.11, +0.37] | +0.22 [-0.40, +0.85] | -0.37 [-0.96, +0.21] | +0.29 [-0.06, +0.64] |
| Black francophone - white French, Toronto | -0.08 [-0.15, -0.01] | -0.04 [-0.08, +0.00] | +0.13 [-0.22, +0.49] | +0.02 [-0.10, +0.15] | +0.13 [-0.53, +0.79] | +0.11 [-0.10, +0.32] | +0.11 [-0.57, +0.79] | +0.35 [-0.37, +1.08] | +0.02 [-0.31, +0.36] |
