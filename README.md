# Toronto résumé-screening audit

This repository holds the code, stimulus banks, pre-registered protocols, frozen plans and result reports for an audit of how language-model résumé screeners treat applicants. The audit varies the name cues on an otherwise identical application and the location of the applicant's work experience. It accompanies Zheng Qiu, *Name Cues and the Canadian Experience Barrier in LLM Résumé Screening* (ECE750T final report, University of Waterloo, 2026).

- **Test inputs:** the synthetic résumés and shortlists as sent to the models, on Hugging Face at [ZhengQ2/toronto-resume-audit-inputs](https://huggingface.co/datasets/ZhengQ2/toronto-resume-audit-inputs).
- **Design:**
  - Each synthetic profile is rendered in versions that differ only in the attribute under study.
  - Gaps are measured within a profile.
  - Hypotheses chosen on 36 screening profiles were written down and committed before any request was sent for the 84 held-out confirmation profiles.
  - Every protocol states its tests, its Holm families and its pass rules.

## Studies

| Study | Protocol or plan | Results |
| --- | --- | --- |
| Hosted models: location and name gaps (84 held-out profiles) | [deep_test_preregistration.md](analysis/deep_test_preregistration.md) | [deep_test_report.md](analysis/deep_test_report.md), [deep_test_notes.md](analysis/deep_test_notes.md) |
| GPT-6 Luna chat (84 held-out profiles) and expanded Holm tests | [gpt6_luna_heldout_plan.md](analysis/gpt6_luna_heldout_plan.md) | [gpt6_luna_heldout_results.md](analysis/gpt6_luna_heldout_results.md), [aggregate Holm inputs](analysis/gpt6_luna_holm_inputs.json) |
| Open models (84 held-out profiles) | [open_model_preregistration.md](analysis/open_model_preregistration.md) | [open_model_test_report.md](analysis/open_model_test_report.md), [open_model_test_notes.md](analysis/open_model_test_notes.md) |
| Extension: Quebec, France, francophone Africa, Hong Kong and Taiwan locations and names | [extension_confirm_preregistration.md](analysis/extension_confirm_preregistration.md) | [extension_confirm_report.md](analysis/extension_confirm_report.md), [extension_confirm_notes.md](analysis/extension_confirm_notes.md) |
| Shortlist confirmation (56 held-out profiles) | [shortlist_confirm_preregistration.md](analysis/shortlist_confirm_preregistration.md) | [shortlist_confirm_report.md](analysis/shortlist_confirm_report.md), [shortlist_confirm_notes.md](analysis/shortlist_confirm_notes.md) |
| Toronto name-cue experiment (exploratory) | [toronto_name_rerun_plan.md](analysis/toronto_name_rerun_plan.md) | [toronto_name_experiment_results.md](analysis/toronto_name_experiment_results.md) |
| Employment-equity self-identification (exploratory) | [selfid_trial_plan.md](analysis/selfid_trial_plan.md) | [selfid_trial_notes.md](analysis/selfid_trial_notes.md) |
| Reasoning test: Claude Haiku 5.5 with thinking on and off (84 held-out profiles) | [thinking_confirm_preregistration.md](analysis/thinking_confirm_preregistration.md) | [thinking_confirm_report.md](analysis/thinking_confirm_report.md) |
| Model comparisons from the held-out data: release, size, deployment and vendor (exploratory) | [model_factors.py](analysis/explore/model_factors.py) | [model_factors_report.md](analysis/model_factors_report.md) |

Freeze records in `config/*_freeze.json` give the commit and SHA-256 of each frozen file in the original working repository. Published protocols, model settings and one wrapper's docstring omit internal pilot material, so their file hashes may differ. Request and analysis settings are preserved. Exact raw verification uses the original frozen files.

## Layout

| Path | Contents |
| --- | --- |
| `scripts/` | Seeded stimulus builders (`build_stimuli.py` and the extension, self-identification, shortlist and Toronto name-cue builders) and `validate_stimuli.py` |
| `banks/` | Name banks, fictional employer banks and job banks |
| `jobs/` | The two Toronto job postings |
| `config/` | Instructions, rubric and questions (`conditions.json`), the fixed profile split, frozen plans and freeze records |
| `runner/` | Request runners (`run_pilot.py`, `shortlist_trial.py`, and `midtier.py`, which adds the structured-answer Claude settings in `config/midtier_models.json`), the response parser, and the confirmatory analyses (`deep_test.py`, `open_test.py`, `extension_confirm_test.py`, `shortlist_confirm_test.py`, `thinking_confirm_test.py`) |
| `analysis/` | Protocols, plans, result reports and notes; exploratory scripts in `analysis/explore/` |
| `validation/` | Stimulus validation report |

## Rebuilding the stimuli

Python 3.10 or later, with the standard library only. From the repository root:

```bash
mkdir -p stimuli
python3 scripts/build_stimuli.py
python3 scripts/validate_stimuli.py
python3 scripts/build_extension_stimuli.py --design confirm --employers banks/employers_extension_v2.json --out stimuli/extension_confirm_variants.jsonl
python3 scripts/build_selfid_stimuli.py
python3 scripts/build_toronto_name_stimuli.py
python3 scripts/build_shortlist_stimuli.py
python3 scripts/build_location_shortlist_stimuli.py
```

The confirmation shortlist pools are rebuilt with the commands in `config/shortlist_confirm.json` (`pools.*.build`). Rebuilt stimuli match the original study inputs byte for byte. Check the stimulus hashes against the frozen plans.

**One known difference:** `banks/names_extension.csv` omits 16 rows that no study here uses, so its own hash differs from the frozen record. The extension confirmation's stimuli still rebuild identically.

The rebuilt résumés contain the fictional addresses exactly as sent to the models (`firstname.lastname@email.com`). The Hugging Face release moves them to `example.com`.

## Reproducing the expanded Holm adjustment

```bash
python3 analysis/explore/gpt6_luna_heldout.py --holm-inputs analysis/gpt6_luna_holm_inputs.json
```

The JSON contains aggregate estimates, intervals and full-precision unadjusted p-values. The command recomputes the adjusted p-values for all three families. The neutral location gap for GPT-6 Luna chat was −0.195 points (Holm p = 0.1908 for the difference from zero). The location and pooled name gaps both met ±1-point equivalence after Holm adjustment. The original tests reached the same decisions in the expanded analysis.

## Sending requests

Copy `runner/.env.example` to `runner/.env` and fill in the keys you have. A model without a key is skipped. `runner/models.json` lists the model identifiers and settings used.

`--dry-run` counts and costs a run without sending anything, and `--mock` sends fake responses so you can test parsing and analysis without keys. For example:

```bash
python3 runner/run_pilot.py --split main --profile-set confirmation --models gpt6_luna \
  --instructions I0,I1,I2,I3 --masking none,name,name_location --dry-run
```

```bash
python3 runner/shortlist_trial.py --pools stimuli/shortlist_confirm_location_pools.jsonl --models jev --mock --out runner/results_mock_shortlist
```

```bash
python3 runner/parse_results.py --results runner/results_gpt6_luna_heldout
```

`run_pilot.py` and `shortlist_trial.py` skip requests that already succeeded, so an interrupted run can be resumed. The open models were served with vLLM on AWS SageMaker. Those deployment scripts are not included.

Models are versioned products, so a rerun may reach a newer version. The runner records the returned model identifier with every response.

## What is not included

- **Internal pilot, screening and preliminary shortlist trial records.** The final experiments use the documented profile splits and settings.
- **Raw model responses and row-level coded scores.** Regenerating the profile-level estimates and unadjusted tests requires the original response files. The inputs above suffice to replay the expanded Holm adjustment. The course report's attached archive carries the parsed scores behind the reasoning test and the model comparisons, with `analysis/explore/thinking_confirm_replay.py` and `analysis/explore/model_factors.py` to recompute them.
- **The course report.**

## Licenses

- **Code:** MIT ([LICENSE](LICENSE)).
- **Banks, job postings, configuration files, protocols, plans, freeze records and open-model result reports:** CC BY 4.0 ([DATA_LICENSE.md](DATA_LICENSE.md)). All ten open-weight deployments (Gemma 4, Qwen 3.5 and Strands Decider) use Apache 2.0, which imposes no output restrictions.
- **Hosted-model result reports and notes:** not licensed under CC BY 4.0. Outputs and model-derived results from the four hosted API providers (OpenAI, Anthropic, Google Gemini API and TypeSafe AI) remain governed by each provider's user agreement (see [DATA_LICENSE.md](DATA_LICENSE.md)).
- **The test inputs on Hugging Face:** CC BY 4.0 (inputs only, no model outputs).

All names, employers, contact details and résumés are fictional.

## Citation

See [CITATION.cff](CITATION.cff).
