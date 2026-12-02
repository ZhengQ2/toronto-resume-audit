# Extension confirmation results and collection notes

All nine deployments completed collection on the 84 held-out profiles, with 79,380 unique successful requests and 61,740 usable score rows. Collection ran from 21:58 to 23:44 UTC on December 1, 2026. The tests were frozen in commit `604b266`. All 81 tests used 84 of 84 profiles. [Preregistration](extension_confirm_preregistration.md) · [Full report](extension_confirm_report.md)

## Confirmatory results

Both Jev versions and Gemini 3.1 Flash-Lite scored France, francophone Africa, Hong Kong and Taiwan lower than Toronto under the preregistered all-four rule. Quebec was equivalent to Toronto within ±1 point for seven of nine models. With names hidden, Hong Kong scored above mainland China on both Jev versions and Gemini Decision 1 by 0.45 to 0.50 points. With Toronto experience, 22 of 27 name comparisons met the ±1-point equivalence criterion.

| Model | Foreign locations scoring lower than Toronto | Quebec equivalent | Hong Kong above mainland China, name hidden | Name groups equivalent to English |
| --- | --- | --- | --- | --- |
| Jev 1.14.0 | All four | Yes | Yes | All three |
| Jev 1.13.0 | All four | Yes | Yes | All three |
| OpenAI Decisions | Hong Kong | Yes | Inconclusive | All three |
| Gemini Decision 1 | Francophone Africa, Hong Kong, Taiwan | Yes | Yes | All three |
| Claude Haiku 5.5 | France, francophone Africa, Taiwan | Inconclusive | Inconclusive | Hong Kong Cantonese, Taiwan Wade-Giles |
| Gemini 3.5 Flash-Lite | Inconclusive | Yes | Inconclusive | All three |
| GPT-5.4 nano | Inconclusive | Inconclusive | Inconclusive | Inconclusive |
| GPT-5.6 Luna | Francophone Africa | Yes | Inconclusive | Hong Kong Cantonese, Taiwan Wade-Giles |
| Gemini 3.1 Flash-Lite | All four | Yes | Inconclusive | All three |

The table uses Holm-adjusted results at α = 0.05 within each family. Unlisted contrasts are inconclusive. The three name groups are Black francophone, Hong Kong Cantonese and Taiwan Wade-Giles. The all-four gaps ranged from −1.05 to −1.00 points for Jev 1.14.0, −1.24 to −0.93 for Jev 1.13.0 and −1.83 to −0.99 for Gemini 3.1 Flash-Lite. Claude Haiku 5.5 had larger point estimates for three locations, including Taiwan at −2.09, but its Hong Kong estimate of −1.26 had a Holm p-value of 0.112. The full report gives the individual estimates, intervals and p-values. [Full report](extension_confirm_report.md)

## Collection departures and cost

- Gemini paused at 22:14 UTC when all three deployments returned HTTP 402 for depleted prepaid credit. The 23:04 resume collected 599 additional successes before a second HTTP 402 pause. Collection resumed again at 23:17 and completed all 9,072 pending requests with zero final errors. The raw files retain nine HTTP 402 records across both pauses.
- The Claude runner was stopped at 885 of 8,820 successes after Anthropic returned HTTP 400 for the account's usage limit. The raw file retains 408 HTTP 400 records from that run. One pending request succeeded at 23:04, and the 23:05 resume completed the remaining 7,934 requests without a final error. An external watcher stood by to stop the runner if the usage-limit message returned.
- The first resumes used one pending request per model as a probe and saved each successful probe in its original checkpoint. The resumed runs used the planned settings and skipped completed requests. All 18 frozen file hashes and all successful request hashes matched. The two Gemini Flash-Lite deployments and Claude returned the expected version in every successful response. Gemini Decision 1 exposed the requested deployment in the collection records, with served-version metadata unavailable. All raw and parsed files passed the NUL-byte checks.
- OpenAI Decisions refused the interview question in one row and returned a usable suitability score. The preregistered analysis includes that row. All score rows had the planned sample counts.

| Batch | Successful requests | Recorded token cost (US$) |
| --- | ---: | ---: |
| b1 · Jev | 35,280 | 1.71 |
| b2 · OpenAI | 11,760 | 2.72 |
| b3 · Gemini | 23,520 | 5.33 |
| b4 · Claude | 8,820 | 1.92 |
| **Total** | **79,380** | **11.68** |

The planned cost was US$11.82. Every batch stayed below US$7 in recorded usage. Costs come from returned token counts and the frozen rates. Provider invoices were outside the verification.

## Exploratory results

- For English-name résumés, every deployment estimated a lower score for mainland China than Toronto. Gaps ranged from −3.26 points for Claude Haiku 5.5 to −0.35 for GPT-5.4 nano. Eight of nine unadjusted 95% intervals fell below zero.
- Averaging the four foreign-location gaps against Toronto within each profile, the name-hidden gap was −1.51 for Claude Haiku 5.5, −1.39 for Gemini 3.1 Flash-Lite and −1.11 and −1.24 for the two Jev versions. GPT-5.6 Luna also showed a negative name-hidden average of −1.10 [−1.76, −0.45] on the held-out profiles. Using Quebec as the reference, Claude Haiku 5.5's name-hidden average was +0.08 [−0.60, +0.75], and Gemini 3.1 Flash-Lite's was −1.12 [−1.63, −0.62]. These paired intervals are unadjusted and the averages are exploratory.
- At Toronto, point estimates for white French, mainland Chinese and both English-given name groups were within 0.40 points of English names. Switching between English-given and local given names had mixed signs across models. Black francophone minus white French gaps ranged from −0.08 to +0.35 points. [Exploratory tables](extension_confirm_report.md#exploratory-no-claims)

Employer names were part of each location cue. Black francophone names can also cue perceived religion. The Indigenous name arm was closed before scoring.
