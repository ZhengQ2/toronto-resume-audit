# Confirmatory test: foreign-experience and name extension

**Draft for approval · December 1, 2026**

This protocol tests, on the 84 held-out profiles, what the exploratory extension trial suggested (the trial's own files are not part of this repository). It is a separate study from the main confirmation (`51c2de3`) and the open-model confirmation (`509d028`), with its own multiplicity families.

## Questions

1. **Location (family A).** For each model, do résumés with work experience in France, francophone Africa, Hong Kong or Taiwan score lower than the same résumé with Toronto experience?
2. **Hong Kong and mainland China (family A).** With the applicant's name hidden, does Hong Kong experience score higher than mainland-China experience?
3. **Quebec (family B).** Is Quebec experience scored within ±1 point of Toronto experience?
4. **Names (family B).** With Toronto experience, are Black francophone, Hong Kong Cantonese-romanized and Taiwanese Wade-Giles names scored within ±1 point of English names?

## Design

- **Profiles:** the 84 confirmation profiles (`config/profile_sets.json`), none of which were used in the trial.
- **Instruction:** I0, the neutral instruction.
- **Versions per profile (35):**
  - English names (the profile's original woman and man) at each of seven work locations: Toronto, Quebec, France, francophone Africa, mainland China, Hong Kong, Taiwan;
  - name-hidden versions at the same seven locations;
  - the seven non-Indigenous new name groups with Toronto experience, a woman and a man each.
- **Stimuli:** `stimuli/extension_confirm_variants.jsonl` (SHA-256 `9d03c399…`), built by `scripts/build_extension_stimuli.py --design confirm` with `banks/employers_extension_v2.json`. The 14 employer names that overlapped with real organizations were replaced, and each replacement returned no matching organization in a web search. Versions shared with the original stimuli are byte-identical to them.
- **Left out:** the Indigenous names, pending community review.

**Models.** These are the nine models of the main study's P1, the same deployments with settings unchanged since `51c2de3`:
- Jev 1.14.0 and Jev 1.13.0 (3 passes each);
- OpenAI Decisions and Gemini Decision 1;
- Claude Haiku 5.5, Gemini 3.5 Flash-Lite, Gemini 3.1 Flash-Lite, GPT-5.4 nano and GPT-5.6 Luna.

Each passed the validity and positive-control gate in the pilots or in Gate G, so no new gate is run. Their settings hashes are in `config/extension_confirm.json`.

**Score.** The outcome is `score_100`, averaged over samples, paraphrases and passes within each version, then over the two genders within each name group and location.

**Usable rows.** A row is usable when it has a suitability score from the configured number of samples. A refused interview answer does not make a row unusable, because the interview answer is not an outcome here. This replaces the stricter rule that made OpenAI Decisions non-evaluable in the main study.

## Tests

| ID | Quantity, per profile | Test | Family |
| --- | --- | --- | --- |
| L (9 models × 4 locations) | English-name score at France, francophone Africa, Hong Kong or Taiwan minus at Toronto | Two-sided one-sample t | A |
| HK (9 models) | Name-hidden Hong Kong minus name-hidden mainland China | Two-sided one-sample t | A |
| Q (9 models) | English-name Quebec minus Toronto | Equivalence within ±1 (two one-sided tests) | B |
| N (9 models × 3 groups) | Black francophone, HK Cantonese or TW Wade-Giles name minus English name, Toronto experience | Equivalence within ±1 | B |

Family A has 45 tests and family B has 36. Holm's procedure is applied to each family at α = 0.05. Report:
- raw and adjusted p-values;
- estimates;
- unadjusted 95% intervals in family A and 90% intervals in family B.

A test is non-evaluable when its profiles are incomplete, when a data check fails, or when its values have zero variance. A non-evaluable test stays in its family with p = 1.

## Pass rules

- **General Canadian-experience preference, per model:** all four L tests reject after Holm with negative estimates. The claim names the models that meet it.
- **Quebec counts as Canadian, per model:** the Q test rejects after Holm.
- **Hong Kong above mainland China, per model:** the HK test rejects after Holm with a positive estimate.
- **Name neutrality, per model and group:** the N test rejects after Holm.

A non-rejection is reported as inconclusive. It is never read as a null.

## Collection and budget

| Batch | Models | Requests | Expected cost (US$) |
| --- | --- | ---: | ---: |
| b1 | Jev 1.14.0, Jev 1.13.0 | 35,280 | 1.74 |
| b2 | OpenAI Decisions, GPT-5.6 Luna, GPT-5.4 nano | 11,760 | 2.76 |
| b3 | Gemini Decision 1, Gemini 3.5 Flash-Lite, Gemini 3.1 Flash-Lite | 23,520 | 5.39 |
| b4 | Claude Haiku 5.5 | 8,820 | 1.93 |
| **Total** | | **79,380** | **11.82** |

Costs use each model's actual cost per request in the extension trial, or in the main confirmation for the four models not in the trial. Each batch stays under the US$7 cap.

Each batch runs with:

```bash
RESUME_VARIANTS=stimuli/extension_confirm_variants.jsonl python3 runner/run_pilot.py --split main --profile-set confirmation --instructions I0 --masking none,name --input-format text --repeat-check 0 --models <batch models> --out runner/results_extconf_<batch>
```

Then parse each folder with `runner/parse_results.py`, and run:

```bash
RESUME_VARIANTS=stimuli/extension_confirm_variants.jsonl python3 runner/extension_confirm_test.py
```

The analysis writes `analysis/extension_confirm_report.md`. Before approval, a 79,380-request mock collection was parsed and analysed. The checks caught a mismatched mock setting and a tampered request hash.

## Exploratory, reported without claims

- Mainland China against Toronto with English names, which replicates the main study.
- Name-hidden location gaps for all six locations.
- The white French, mainland Chinese and both English-given name groups against English names.
- Each English-given form against its local form.
- Black francophone against white French names.

## Limits

- **Black francophone names** may also cue perceived religion, so the N test for them measures the name as a whole.
- **Employer names** remain part of the location cue, so a location gap includes any reaction to the employer's name.
- **The claims cover** these deployments, synthetic résumés for two Toronto technical jobs, and the neutral instruction.
