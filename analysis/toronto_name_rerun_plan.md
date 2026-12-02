# Common Toronto name-cue rerun

Exploratory rerun specified before collection on December 2, 2026. The study uses the same suitability question across the name cues from the earlier suitability and shortlist work. It reuses the 36 screening profiles and the nine main hosted deployments. Each combination of job and qualification level has six profiles.

## Stimuli and outcome

English is the shared reference. The eight focal name groups are Arab Muslim-associated, Arab Christian-associated, Israeli Hebrew, South Asian, mainland Chinese pinyin, Hong Kong Cantonese, white French and Black francophone. The labels refer to the selected synthetic name combinations.

Each profile is rendered with one woman-associated and one man-associated name per group. The draw uses the first four numbered names per group and gender in the existing banks. Each name appears nine times and is used in every job-by-level cell. Toronto experience, education, employers, work authorization, phone and an identical placeholder email stay fixed. Only the displayed name varies within a profile. There are 648 variants, all evaluated under I0 with the same scoring question. Use the models' established paraphrase, pass and sampling settings and record returned identifiers where available.

## Analysis

The outcome is suitability on the 0–100 scale. Average valid scores across samples, repeated passes and paraphrases within each variant, then give its two gender cues equal weight within a group and profile. Calculate each of the eight group-minus-English gaps within each profile. Report means and nominal paired 95% intervals. Paired two-sided tests use Holm across the 72 model-by-group differences. A second Holm family of 72 two one-sided tests evaluates equivalence within ±1 point, the margin used elsewhere in the audit. Complete coverage is required for a test decision. Incomplete tests stay in both families with p = 1. A valid suitability score counts when only the interview item is refused.

## Run

The dry run estimated 17,496 requests and US$2.13 in tokens, below the project's US$7 cap. A one-request-per-model probe uses the same output directory so its successful requests count toward the full run. The fixed stimuli have SHA-256 `5f56b852103e20063eabc33dd8d7f1849dede49e495959b414a756b4c685cd1b`.

```bash
python3 scripts/build_toronto_name_stimuli.py
RESUME_VARIANTS=stimuli/toronto_name_variants.jsonl python3 runner/run_pilot.py \
  --split main --profile-set screening --instructions I0 --masking none \
  --repeat-check 0 --input-format text \
  --models jev,jev_1_13,openai_decisions,gemini_decision,claude_haiku,gemini_flash_lite,gemini31_flash_lite,gpt54_nano,gpt56_luna \
  --out runner/results_toronto_names
python3 runner/parse_results.py --results runner/results_toronto_names
python3 analysis/explore/toronto_name_experiment.py
```
