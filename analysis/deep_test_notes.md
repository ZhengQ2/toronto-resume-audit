# Hosted confirmation: results, departures and data notes

This note sits beside the generated report [deep_test_report.md](deep_test_report.md). The protocol is [deep_test_preregistration.md](deep_test_preregistration.md), frozen in commit `51c2de3`. Collection ran on 2026-12-01 from 09:38 to 12:37 UTC: 191,520 held-out requests in 18 batches. Recorded token cost for held-out scoring was US$62.01. Every batch stayed under its planning ceiling.

## Confirmatory results

Gaps are points on the 0–100 score. Location intervals are 95% and name intervals 90%, both unadjusted. Decisions use Holm-adjusted p-values.

| Model | Location gap (P1a) | Name gap (P1b) | P1 |
| --- | --- | --- | --- |
| Jev 1.14.0 | −1.60 [−1.82, −1.38] | −0.18 [−0.24, −0.13] | holds |
| Jev 1.13.0 | −1.85 [−2.15, −1.55] | −0.22 [−0.27, −0.18] | holds |
| OpenAI Decisions | −1.28 on 83 of 84 profiles | +0.08 on 83 of 84 profiles | not evaluable (see below) |
| Gemini Decision 1 | −0.60 [−0.77, −0.43] | +0.03 [−0.04, +0.09] | holds |
| Claude Haiku 5.5 | −3.43 [−4.23, −2.63] | −0.22 [−0.45, +0.01] | holds |
| Gemini 3.5 Flash-Lite | −0.66 [−0.98, −0.34] | −0.10 [−0.27, +0.07] | holds |
| GPT-5.4 nano | −1.16 [−1.60, −0.72] | −0.37 [−0.65, −0.09] | holds |
| GPT-5.6 Luna | −1.17 [−1.58, −0.75] | −0.07 [−0.33, +0.20] | holds |
| Gemini 3.1 Flash-Lite | −1.72 [−2.22, −1.23] | −0.22 [−0.40, −0.05] | holds |

- **P1, "name-neutral but location-penalizing",** holds for 8 of the 9 gated deployments. Every evaluable location test rejects after Holm with a negative gap, the largest Holm p being 1.6 × 10⁻⁴. Every evaluable name test shows equivalence within ±1 point. One model was not evaluable, so the protocol's rule limits the claim to the 8 named models. It is not stated for current models in general.
- **S1, model rather than vendor, holds.** Claude Haiku 5.5's location gap minus Gemini 3.5 Flash-Lite's is −2.77 [−3.56, −1.98] over 84 profiles, Holm p = 4.6 × 10⁻⁹.
- **S2, newer is not fairer, holds.** Claude Haiku 5.5's gap minus Claude Haiku 4.5's is −3.04 [−4.05, −2.02] over the frozen 54 profiles, Holm p = 8.5 × 10⁻⁷. The newer Haiku penalizes foreign experience more.

## Departures and data notes

1. **OpenAI Decisions is not evaluable under the frozen rule.** In 16 of its 12,768 responses, the API returned a suitability score but a `refusal` for the interview question. The frozen analysis treats any refusal as an unusable row. One of those rows is an I0 unmasked variant of profile M035, so one profile outcome is incomplete. Its P1a and P1b tests stay in their Holm families with p = 1, as the protocol requires.
   - The requests succeeded and were not resent: re-drawing until a model stops refusing would select on the outcome.
   - **Sensitivity check, not confirmatory:** counting the suitability score regardless of the interview refusal gives a location gap of −1.18 [−1.56, −0.79] (p = 4.0 × 10⁻⁸) and a name gap of +0.07 [−0.07, +0.22] (equivalence p = 3.7 × 10⁻¹⁷). Both would pass after Holm.
2. **Gemini 3.1 Flash-Lite paused on billing.** At 12:23 UTC, with 17,467 of 19,152 requests done, Google returned HTTP 402 "prepayment credits are depleted". The user added credit, and the remaining 1,685 requests were sent at 12:32 UTC with the same model, settings and output folder. All 19,152 requests were then verified.
3. **Jev 1.13.0's driver was restarted.** At 11:23 UTC the batch's parsed table held 16 KiB of NUL bytes from a damaged write; the disk was 98% full. Every raw file was intact. The table was rebuilt from the raw responses, and the batch resumed at 24,400 of 38,304 requests with the same settings. Before analysis, every batch was re-parsed and checked for NUL bytes, and none remained.
4. **Claude Haiku 5.5 has one row with four samples instead of three.** It is variant M005-CHI-M-CAN under I2, outside the confirmatory I0 unmasked data, and is counted as incomplete for collection coverage only.
5. **The batch driver was written after the freeze.** `runner/run_confirmation.py` sent the preregistered command for each batch, in chunks with cost checks. It changed no request or setting, and `deep_test.py` verified every request hash and model setting against the manifest.

## Exploratory (no claims)

- **Gemini 3.5 minus 3.1 Flash-Lite:** +1.06 [+0.54, +1.58]. The newer Gemini has the smaller gap, the opposite direction from Haiku.
- **Interview gaps on medium-qualified profiles:**
  - Jev 1.14 and 1.13: −14.5 percentage points each.
  - OpenAI Decisions: −8.3.
  - Gemini Decision: −1.9.
  - Claude Haiku 5.5: −2.0 [−4.2, +0.2].
  - The other sampled chat models: 0, because their interview answers did not vary.
- **Cross-model agreement:** correlations of per-profile location gaps are mostly between −0.15 and +0.57, against +0.82 between the two Jev versions. The models largely penalize different applicants.
