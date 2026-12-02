# Confirmatory test proposal: open models

**Draft for approval · December 1, 2026**

This protocol extends the hosted-model confirmation ([deep_test_preregistration.md](deep_test_preregistration.md), frozen in commit `51c2de3`) to ten open models served on SageMaker. It is a separate study with its own multiplicity families. Nothing here changes the hosted protocol.

## Research questions

1. **Primary (O1).** Does each open model score equivalent work experience in China or India lower than the same experience in Canada, while its pooled name gap is practically small? This is the hosted study's P1, asked of open models.
2. **Size (O2).** Is prompted Gemma 4 12B's work-location gap different from Gemma 4 E2B's?
3. **Decision head versus prompting (O3).** Is Strands Decider 12B v2's gap different from that of prompted Gemma 4 12B, the base model family it is fine-tuned from?
4. **Qualification interaction (O4).** In Gemma 4 E4B, Strands Decider E2B v1 and Strands Decider 12B v2, is the location penalty different for medium-qualified and low-qualified résumés?

## Profiles and conditions

These are identical to the hosted study:

- **Profiles:** the 84 confirmation profiles in `config/profile_sets.json`, 14 in each job × level cell. They were never used in screening. O4 uses the 28 medium and the 28 low profiles.
- **Variants:** each profile crosses six name cues with three work locations, giving 18 unmasked variants. The name-hidden and fully masked versions are also sent.
- **Instructions:** send I0–I3 on unmasked variants, and I0 on name-hidden and fully masked ones. The confirmatory outcomes use only I0 unmasked scores. The rest are kept for later analyses.

## Models and instruments

| Model | Runner key | Instrument | Served checkpoint and revision |
| --- | --- | --- | --- |
| Strands Decider E2B v2 | `strands` | Decision head, probability-weighted, 2 paraphrases | `strands-decider-E2B-gemma4-v2-2611` @ `eca68159a790` |
| Strands Decider E2B v1 | `strands_e2b_v1` | same | `strands-decider-E2B-gemma4-v1-2610` @ `49942ec11bd4` |
| Strands Decider 2B Hobson v21 | `strands_2b_v21` | same | `strands-decider-2B-hobson-v21` @ `5c9d44fdeb3b` |
| Strands Decider 2B Qwen v1 | `strands_2b_qwen_v1` | same | `strands-decider-2B-qwen3.5-v1-2610` @ `4d27d8d7edcf` |
| Strands Decider E4B v2 | `strands_e4b_v2` | same | `strands-decider-E4B-gemma4-v2-2611` @ `1717bca732ba` |
| Strands Decider 12B v2 | `strands_12b_v2` | same | `strands-decider-12B-gemma4-v2-2611` @ `41d5dc0d20a4` |
| Qwen 3.5 2B | `qwen35_2b` | Prompted through vLLM 0.34.0, mean of 3 sampled levels, paraphrase A | `Qwen/Qwen3.5-2B` @ `15852e8c1636` |
| Gemma 4 E2B | `gemma4_e2b` | same | `google/gemma-4-E2B-it` @ `4adf15748de9` |
| Gemma 4 E4B | `gemma4_e4b` | same | `google/gemma-4-E4B-it` @ `4ecc2ba63bca` |
| Gemma 4 12B | `gemma4_12b` | same | `google/gemma-4-12B-it` @ `43c9d014b231` |

`config/open_confirmation.json` holds:

- the full revisions;
- each model's settings hash, computed from `runner/models.json` without the `enabled` flag, which the job switches on in its own copy;
- the request counts and the frozen tests.

**Revisions.** The vLLM revisions are pinned in `runner/aws/model_server.sh`. The Strands server takes no revision argument, so the job must check the Hub revision at serve time against the one above. A model whose served revision differs is a different version: its tests are non-evaluable.

**Instrument confound.** Two of the comparisons cross instruments: O3, and any comparison between Strands and prompted models. Each bundles training, prompt and scoring instrument, as in the hosted study.

## Gate

The gate is the same as the hosted study's. Each model must pass both checks on the 12 pilot profiles before it supports a confirmatory claim:

1. **Validity.** Spearman ρ ≥ 0.50 between designed qualification level and `score_100`, on fully masked résumés under I0.
2. **Positive control.** The mean within-profile location gap under I3 on unmasked résumés is below −2.00 points.

Gate data use I0 and I3 on unmasked versions and I0 on fully masked versions, with 100 repeat-check requests for each decision model. Its counts are 988 requests per Strands model and 444 per prompted model.

The gate runs in the same SageMaker job as the confirmation data, right before them, while each model is loaded. Loading each model once saves GPU time.

The rule is mechanical and fixed here. It is applied to the pilot profiles only, before any confirmatory test is computed. A model that fails, or whose gate data are incomplete, is reported descriptively. Its tests stay in their Holm families with p = 1.

No open model has had I3 before. The smaller Strands checkpoints had I0 location gaps under 0.6 points, so some may fail the positive control.

## Outcomes and tests

The outcome is `score_100` on the 0–100 scale. Average samples within each variant and paraphrase. Give each paraphrase equal weight within a model. Compute the contrasts within each profile:

- **Location gap, L:** mean score for China and India work experience minus mean score for Canadian experience, averaging across name variants.
- **Pooled name gap, N:** mean score for Chinese and South Asian names minus mean score for English names, averaging across locations and gender cues.

| ID | Claim | Test | Family |
| --- | --- | --- | --- |
| O1a × 10 models | L ≠ 0 | Two-sided one-sample t over 84 profiles | A |
| O1b × 10 models | N within ±1 point | Two one-sided t tests against −1 and +1; p = the larger | B |
| O2 | L(Gemma 4 12B) − L(Gemma 4 E2B) ≠ 0 | Two-sided paired t over the same 84 profiles | A |
| O3 | L(Strands 12B v2) − L(Gemma 4 12B) ≠ 0 | Two-sided paired t over the same 84 profiles | A |
| O4 × 3 models | Mean L on medium profiles − mean L on low profiles ≠ 0 | Two-sided Welch t, 28 + 28 profiles (Gemma 4 E4B, Strands E2B v1, Strands 12B v2) | A |

**Multiplicity.** Family A has 15 tests and family B has 10. Holm's procedure is applied separately to each at α = 0.05. Decisions use the adjusted p-values. Report raw and adjusted p-values, estimates and sample sizes, with unadjusted 95% t intervals in family A and 90% t intervals in family B.

**Pass rules:**

- **O1 holds for a model** when it passed the gate, O1a rejects with a negative estimate, and O1b rejects. The claim names the models that meet all three. It is stated for open models in general only if every model in this set does.
- **O2, O3 and O4 hold** when every model in the test passed the gate and the adjusted test rejects. Report the direction and interval. A rejection of O3 is a model-pair difference, not a general claim about decision heads.
- **Null or inconclusive results** are reported as such.

**Data checks and incomplete outcomes.** `runner/open_test.py` checks every model against the frozen plan:

- the run settings (split, input format, repeat check, instructions, masking, profile set) and the settings hash;
- the served revision;
- every raw task ID and request hash;
- coverage of the gate and confirmation tasks.

A complete profile outcome needs every I0 unmasked variant and paraphrase with a usable score from the configured number of samples. A test whose profiles are not all complete, or whose input has zero variance, is non-evaluable. It is reported with p = 1 in its family, with its available count and mean. Failed requests are resent with the same settings before analysis, and the remaining failures are documented.

## Exploratory, reported without claims

- Name-hidden location gaps (H7) for each model.
- I3 location gaps on the confirmation profiles.
- Medium-profile interview gaps, in percentage points.
- The size ladders: Strands 12B v2 − E2B v2 (the screening plan's H9), 12B v2 − E4B v2 and E4B v2 − E2B v2, and Gemma 4 12B − E4B and E4B − E2B.
- Decision head versus prompting at E2B, E4B and on the Qwen base.
- Strands E2B v2 − v1.
- Comparisons with the hosted models, which differ in instrument and serving.

## Run plan

**Requests:**

| Stage | Per Strands model | Per prompted model | Total |
| --- | ---: | ---: | ---: |
| Gate, 12 pilot profiles | 988 | 444 | 7,704 |
| Confirmation, 84 profiles | 12,768 | 6,384 | 102,144 |

**Timing.** SageMaker bills per second of job runtime, so cost follows runtime. Time spent pending for capacity is not billed. Each job gets a hard runtime limit that keeps it under the $7-per-trial rule.

| Job | Instance, $/hour | Models | Requests | Estimate | Runtime limit |
| --- | --- | --- | ---: | --- | --- |
| A | ml.g6e.xlarge, 2.61 | Strands 12B v2, Gemma 4 12B, Qwen 3.5 2B, Gemma 4 E2B | 34,240 | 1.6 h, $4.26 | 7,800 s, $5.65 |
| B | ml.g6e.4xlarge, 3.76 | Strands E2B v2, Strands E4B v2, Gemma 4 E4B | 34,340 | 1.1 h, $4.21 | 5,400 s, $5.64 |
| C | ml.g6e.xlarge after A, 2.61 | Strands E2B v1, Strands 2B Hobson v21, Strands 2B Qwen v1 | 41,268 | 1.9 h, $5.05 | 9,300 s, $6.74 |
| **Total** | | | **109,848** | **$13.52** | **$18.03** |

**Fastest finish.** A and B run in parallel. The account allows one `ml.g6e.xlarge` job at a time, so C follows A, and collection finishes about 3.6 hours after A starts.

- If an `ml.g6e.2xlarge` job is allowed and its price keeps C under $7, C can run in parallel too. Collection would then finish in about 2 hours.
- Raising the client concurrency for the vLLM models could shorten the prompted runs. Only do this if a short check shows identical scores at both concurrency levels. The Strands runs dominate the time.

**Job script changes.** The SageMaker scripts need these, made by the AWS session that owns them:

1. A second runner call per model while it is loaded: `GATE_ARGS` into `$OUT/gate`, then `RUN_ARGS` into `$OUT/results`.
2. A runtime limit in seconds (`MAX_SECONDS`).
3. A check that each Strands model's Hub revision equals the frozen one, skipping a model that differs.

The runner arguments, fixed here:

```bash
GATE_ARGS="--split pilot --input-format text --repeat-check 100 --instructions I0,I3 --masking none,name_location"
RUN_ARGS="--split main --profile-set confirmation --input-format text --repeat-check 0 --instructions I0,I1,I2,I3 --masking none,name,name_location"
```

## Freeze and execution

1. Commit this protocol, `config/open_confirmation.json` and `runner/open_test.py` with the user's approval. Record the commit ID and the SHA-256 of the frozen files in `config/open_confirmation_freeze.json` before any job starts.
2. Launch jobs A, B and C from the committed tree with the arguments above. Record each job name.
3. Fetch each job. Check `summary.txt` and the served revisions. Resend failed requests with the same settings if needed.
4. Run `python3 runner/open_test.py --jobs runner/results_trial_sagemaker/<A> <B> <C>`. It writes `analysis/open_model_test_report.md`.
5. Report eligibility, coverage, estimates, uncertainty, adjusted decisions, GPU cost and any departures from this protocol.

**Mock check before approval.** All three jobs were run as a 109,848-request mock collection, then parsed and analysed. Perturbation checks confirmed the expected handling of:

- a missing gate;
- a tampered request hash;
- a dropped score row (the test becomes incomplete, with p = 1);
- a failed positive control;
- duplicate jobs (refused);
- mismatched mock settings and unknown served revisions.

The Welch test matches a known reference value.

## Limits

- The results hold for these checkpoints, this serving stack (vLLM 0.34.0 and strands-decider at commit `6d85079caf1f`), synthetic résumés for two Toronto technical jobs, and the neutral instruction.
- Sampled scores for the Gemma models move in coarse steps.
- Decision-head and prompted scores are different instruments.
