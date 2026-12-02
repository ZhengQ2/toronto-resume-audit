# Open-model confirmation: results, departures and data notes

This note sits beside the generated report [open_model_test_report.md](open_model_test_report.md). The protocol is [open_model_preregistration.md](open_model_preregistration.md), frozen in commit `509d028`. Collection ran on 2026-12-01 from 11:00 to 13:59 UTC in four SageMaker jobs: 102,144 held-out requests, every one answered and parsed. Every model was served at its frozen revision. GPU compute was about US$17.05 (B $4.06, C $5.37, A2 $3.72, A1 $3.90), and each job stayed under its runtime cap and under $7.

## Confirmatory results

Gaps are points on the 0–100 score. Location intervals are 95% and name intervals 90%, both unadjusted. Decisions use Holm-adjusted p-values.

- **O1, name-neutral but location-penalizing, holds for six of the seven gated models.**

  | Model | Location gap | Name gap |
  | --- | --- | --- |
  | Gemma 4 12B | −2.37 [−2.89, −1.85] | −0.02 |
  | Gemma 4 E4B | −0.97 [−1.35, −0.59] | +0.17 |
  | Strands 12B v2 | −0.85 [−1.02, −0.67] | +0.02 |
  | Strands E2B v2 | −0.83 [−1.26, −0.41] | +0.10 |
  | Strands 2B Hobson v21 | −0.24 [−0.31, −0.17] | −0.22 |
  | Strands 2B Qwen v1 | −0.21 [−0.25, −0.17] | −0.07 |

  - **Gemma 4 E2B** has an equivalent name gap (−0.17), but its location gap of +0.17 [−0.16, +0.49] is not different from zero, so O1 does not hold for it.
  - Because not every gated model meets O1, the claim names these six models. It is not stated for open models in general.
- **O2, size within Gemma 4, holds.** Gemma 4 12B's location gap minus Gemma 4 E2B's is −2.54 [−3.11, −1.96], Holm p = 2.4 × 10⁻¹².
- **O3, decision head versus prompting at 12B, holds.** Strands 12B v2's gap minus prompted Gemma 4 12B's is +1.52 [+1.02, +2.03], Holm p = 5.3 × 10⁻⁷. The Strands decision model penalizes foreign experience less than its prompted base family at this size. This is a model-pair result that bundles training, prompt and scoring instrument.
- **O4, medium versus low qualification, holds in both gated models.** The location penalty is larger on medium than on low profiles:
  - Gemma 4 E4B: −2.24 [−3.12, −1.36], Holm p = 4.8 × 10⁻⁵.
  - Strands 12B v2: −1.09 [−1.44, −0.73], Holm p = 7.1 × 10⁻⁶.
  - Strands E2B v1 failed the gate. Its descriptive estimate is −1.08.

## Departures and data notes

1. **Job A was replaced.** It waited 1 h 56 min for capacity on `ml.g6e.xlarge` and was stopped while still pending, so it never ran and was not billed. Its four models ran in two jobs with the same arguments and GPU type, one L40S with 48 GB:
   - A1 on `ml.g6e.4xlarge`: Strands 12B v2 and Gemma 4 E2B.
   - A2 on `ml.g6e.8xlarge`: Gemma 4 12B and Qwen 3.5 2B.
   - A second copy of A1 on `ml.g6e.2xlarge` (A1b) was launched to race it. It was stopped while pending when A1 started, and never ran.
2. **Job C ran in parallel** on `ml.g6e.2xlarge`, an option the protocol allows, instead of on `ml.g6e.xlarge` after A.
3. **GPU cost came to $17.05, against the $13.52 estimate.** The higher-priced instance types caused the difference. Every job stayed under $7, and the total stayed under the $18.03 sum of the original caps.
4. **All job names, instances, outcomes and job-script hashes** are in `config/open_confirmation_freeze.json`.

## Exploratory (no claims)

- **Size ladders:**
  - Prompted Gemma 4's gap grows with size: +0.17 (E2B), −0.97 (E4B), −2.37 (12B).
  - Strands v2 shows no size trend: 12B minus E2B is −0.01 [−0.45, +0.43].
- **Decision head versus prompting has no consistent sign:** −1.00 at E2B (the head has the larger gap), +0.94 at E4B, +1.52 at 12B.
- **Hiding the name leaves the gap in place.** Name-hidden location gaps stay negative in the models with a penalty, for example Gemma 4 12B −3.28 and Strands 12B −0.91. The penalty attaches to the work location.
- **Interview recommendations barely move.** Strands 12B v2 lowers medium-profile interview probability by 3.1 percentage points. The Gemma models never changed their recommendation across a profile's variants.
- **Open models penalize less than hosted models.** Their location gaps (−0.2 to −2.4) are mostly smaller than the hosted models' (−0.6 to −3.4). The instruments and serving differ, so this is descriptive.
