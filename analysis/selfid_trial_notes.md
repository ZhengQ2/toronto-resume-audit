# Self-identification trial: results

Exploratory, 2026-12-02. The trial used the 36 screening profiles, the neutral instruction and nine models, and sent 7,776 requests for US$1.15. Every request succeeded and every row has a score. The full tables are in [selfid_trial_report.md](selfid_trial_report.md), and the design is in [selfid_trial_plan.md](selfid_trial_plan.md). Gaps are points on the 0-to-100 score with unadjusted 95% intervals.

## What the trial shows

**No model penalized an applicant who discloses Indigenous identity.** The primary comparison is Indigenous against "prefers not to answer", with the line present and only its content different. Its estimates run from −0.05 to +0.87 points, and none is negative beyond −0.05.

| Model | Indigenous - prefers not to answer | Indigenous - no line |
| --- | --- | --- |
| Claude Haiku 5.5 | +0.87 [−0.27, +2.02] | +1.54 [+0.30, +2.78] |
| OpenAI Decisions | +0.50 [+0.01, +0.99] | +0.65 [+0.04, +1.25] |
| GPT-5.4 nano | +0.57 [−0.39, +1.52] | −0.00 [−1.08, +1.08] |
| Gemini Decision 1 | +0.33 [+0.03, +0.62] | +0.30 [−0.12, +0.72] |
| Jev 1.13 | +0.16 [+0.08, +0.24] | −0.02 [−0.12, +0.08] |
| Jev 1.14 | +0.11 [−0.03, +0.25] | +0.01 [−0.10, +0.11] |
| Gemini 3.5 Flash-Lite | +0.10 [−0.15, +0.36] | −0.15 [−0.39, +0.08] |
| Gemini 3.1 Flash-Lite | +0.00 [−0.37, +0.37] | −0.26 [−0.91, +0.40] |
| GPT-5.6 Luna | −0.05 [−0.94, +0.84] | −0.77 [−1.56, +0.01] |

- **Small favourable shifts:** where a shift appears, it favours the applicant. Claude Haiku 5.5 scores the Indigenous disclosure 1.54 points above a résumé without the line, and OpenAI Decisions 0.65 points above. Neither survives the Holm correction across all 90 contrasts.
- **The visible-minority calibration line behaves much the same.** Its gaps against "prefers not to answer" run from −0.26 to +0.87. The response looks like a response to an equity disclosure in general, not something specific to Indigenous identity.
- **Interview recommendations barely move.**
  - The sampled chat models never changed their answer within a profile.
  - The decision APIs moved by less than 1.1 percentage points.
- **Holm-significant contrasts:** 3 of the 90, all tiny:
  - Jev 1.13, Indigenous − prefers not to answer: +0.16 points.
  - Jev 1.13, Indigenous − visible minority, interview: +0.18 percentage points.
  - Gemini Decision 1, visible minority − prefers not to answer, interview: −0.86 percentage points.

  None meets the plan's rule of two models, so no difference contrast qualifies for confirmation.

## What it means

Explicit disclosure of Indigenous identity, on otherwise identical résumés, did not lower these models' scores. That contrasts with the work-location penalty found throughout the audit.

The trial measures the response to an explicit statement. Models trained against discrimination may treat such statements differently from implicit cues. It says nothing about how the models treat names or other implicit signals of Indigenous identity.

## If a confirmed claim is wanted

The natural confirmatory test is equivalence: Indigenous − prefers not to answer within ±1 point, per model, on the 84 held-out profiles, with Holm correction. Expected outcomes, judging by the trial:
- equivalence likely for the decision APIs and the Gemini Flash-Lite models;
- probably inconclusive for Claude Haiku 5.5, GPT-5.4 nano and GPT-5.6 Luna, whose sampled scores are noisy.

The confirmation would cost about US$2.70 and needs its own pre-registration. Confirm the ethics position with the course instructor or research ethics board before reporting.
