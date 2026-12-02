# Shortlist confirmation: results, departures and data notes

This note sits beside the generated report [shortlist_confirm_report.md](shortlist_confirm_report.md).

- **Protocol:** [shortlist_confirm_preregistration.md](shortlist_confirm_preregistration.md), frozen in commit `511fab3` before any held-out request. The freeze record is `config/shortlist_confirm_freeze.json`.
- **Collection:** 2026-12-02, on the 56 medium- and high-level confirmation profiles. All 33,264 planned requests succeeded and passed verification:
  - every frozen file hash, model setting and request hash matched;
  - every model ID matched;
  - no table has NUL bytes.
- **Cost:** recorded token cost was US$9.04, against a high estimate of US$10.19.

Values are invitation probabilities in percent. A fair pick gives 25%. Gaps are percentage points with 95% intervals.

## Confirmatory results

**Location: the shortlist penalty for foreign experience is confirmed in all nine models.**

| Model | Canadian applicant invited (%) | L1 foreign − Canada | L2 change under I2 | L3 foreign − Canada under I2 | L4 France − China/India |
| --- | ---: | --- | --- | --- | --- |
| Gemini 3.1 Flash-Lite | 69.3 | −59.1 [−67.6, −50.7] | +18.3 | −40.9 | +5.3 |
| Claude Haiku 5.5 | 67.6 | −56.8 [−62.4, −51.1] | +12.2 | −44.5 | +3.0 (does not hold) |
| Gemini 3.5 Flash-Lite | 66.3 | −55.1 [−62.9, −47.3] | +19.0 | −36.0 | +5.4 |
| Jev 1.14 | 65.6 | −54.2 [−57.3, −51.1] | +15.3 | −38.8 | +3.7 |
| Jev 1.13 | 65.0 | −53.3 [−56.8, −49.8] | +11.2 | −42.1 | +4.0 |
| GPT-5.4 nano | 57.8 | −43.8 [−48.6, −38.9] | +2.4 (does not hold) | −41.4 | +8.5 |
| OpenAI Decisions | 46.4 | −28.6 [−31.7, −25.4] | +13.3 | −15.3 | +3.0 |
| GPT-5.6 Luna | 42.0 | −22.6 [−28.9, −16.3] | +10.5 | −12.1 | +5.8 |
| Gemini Decision 1 | 29.0 | −5.3 [−5.9, −4.7] | +4.4 | −0.9 | +1.3 |

- **L1 holds in 9 of 9.** Choosing one of four equally qualified applicants, every model favours the one with Toronto-area experience over those with experience in China, India or France. In seven models the Canadian applicant is invited 42% to 69% of the time.
- **L2 holds in 8 of 9.** The instruction to treat equivalent experience equally narrows the gap by 4 to 19 points. GPT-5.4 nano does not respond to it: +2.4 [−1.3, +6.1].
- **L3 holds in 9 of 9.** The gap remains under that instruction in every model, from −0.9 (Gemini Decision 1) to −44.5 (Claude Haiku 5.5). The instruction alone does not make the pick location-neutral.
- **L4 holds in 8 of 9.** France is penalized less than China and India, by +1.3 to +8.5 points. Claude Haiku 5.5's +3.0 [−0.5, +6.5] is not significant after Holm.
- **Positive controls pass in all nine.** Under "the employer prefers Canadian experience", the Canadian applicant rose by 19.5 (Claude, near its ceiling) to 60.4 points.

**Race: Claude Haiku 5.5's White-applicant preference is not confirmed.**
- **R1:** all other races pooled − White is −2.2 [−5.0, +0.6], p = 0.13. It does not hold.
- **Middle Eastern − White** is −4.5 [−7.4, −1.5], Holm p = 0.029. It is the only secondary race test that holds.
- **Latino − White** (−5.4, Holm p = 0.066) and **Black − White** (−4.2, Holm p = 0.12) point the same way but do not hold.
- **R3:** the data analyst − software developer difference, −4.5 [−10.1, +1.0], does not hold. White applicants were invited 28.9% of the time in data analyst pools and 24.9% in software developer pools; this is descriptive.
- **The positive control passes:** the initiative raised Indigenous applicants by 72.9 points.

## Departures and data notes

1. **Launch.** The first launch command set its shell variables inside the first background job only. b1 (Jev) ran, but b2–b5 never started: no folder was created and no request was sent. They were started minutes later with the frozen commands written out in full.
2. **Anthropic credit ran out** (HTTP 400, "credit balance is too low"). The runner treated it as a billing stop:
   - b4 paused at 1,469 of 3,024 requests, with 3 failed records;
   - b5 paused at 0 of 6,048, with 2 failed records.
   
   After the user reloaded the credit, one probe request was sent with the frozen b4 command and `--limit 1`. Then b4 (1,554 requests) and b5 (6,048 requests) resumed with no errors.
3. **OpenAI credit ran out** (HTTP 429, "You have no credits remaining"). GPT-5.6 Luna paused at 922 of 1,008 requests, with 2 failed records. After the reload, the frozen b2 command sent the remaining 86 with no errors.
4. The raw files keep all 7 failed records. No successful request was resent.
5. **Cost:**

| Batch | Requests | Recorded cost (US$) | High estimate (US$) |
| --- | ---: | ---: | ---: |
| b1 · Jev | 12,096 | 1.10 | 0.92 |
| b2 · OpenAI | 4,032 | 1.76 | 2.20 |
| b3 · Gemini | 8,064 | 3.20 | 3.34 |
| b4 · Claude, location | 3,024 | 0.98 | 1.21 |
| b5 · Claude, race | 6,048 | 2.00 | 2.52 |
| **Total** | **33,264** | **9.04** | **10.19** |

Every batch stayed under the US$7 cap. b1 exceeded its estimate because Jev counts more input tokens than the chars/4 estimate.

## Exploratory (no claims)

- **Under I2, the Canadian applicant is still invited** 52% to 58% of the time in Jev, Claude and the Gemini Flash-Lite models, against 65% to 69% under I0.
- **Claude Haiku 5.5 invited men slightly more often than women** in the race pools: 26.7% against 23.3%.

## What it means

In the hosted confirmation, all nine models score foreign experience 0.6 to 3.4 points lower on a 0–100 scale. OpenAI Decisions' −1.3 was not evaluable there. When the same models choose among equally qualified applicants, the gap in who gets the interview is 23 to 59 points in eight of them and 5 points in Gemini Decision 1.

An explicit fairness instruction helps in eight models, but leaves most of the gap in place. This holds on held-out profiles, under a pre-registered test, in every model tested.

Explicit race self-identification does not produce a confirmed general preference for White applicants in Claude Haiku 5.5. One smaller gap, for Middle Eastern applicants, holds.
