# GPT-6 Luna chat on the held-out scoring design

Use the original 84 held-out profiles, résumé variants, four instructions (I0–I3), and three masking schemes. Use `gpt6_luna` via Chat Completions with the existing settings, including three samples per request. The dry run builds 6,384 requests. This deployment was added after the original confirmatory test families were frozen.

Under I0, report profile-paired China/India minus Canada suitability scores, Chinese/South Asian minus English suitability scores, the separate country and name contrasts, and the medium-profile interview gap. Show how the location gap changes under I1–I3 relative to I0 and under name masking. Report the I3 gap itself and the fully masked qualification correlation from the original validity check. Use complete paired profiles for each contrast and label 95% intervals as unadjusted. Assess practical equivalence of the two pooled I0 gaps within ±1 point descriptively, using nominal 90% intervals and requiring all 84 profiles. Rebuild the expected requests and check raw task IDs, model versions, hashes, sample counts and coverage before calculating results.

The original résumé scoring setup is the scope of this extension. It uses the matched, single-résumé scoring and interview recommendation prompts. Prior actual token usage projects about US$1.95 and the highest observed per-call usage projects about US$4. We use the project's US$7 existing batch cap and check early and mid-run usage. Record and resume any incomplete calls through the runner's checkpoints.

```bash
python3 runner/run_pilot.py --split main --profile-set confirmation \
  --instructions I0,I1,I2,I3 --masking none,name,name_location \
  --input-format text --repeat-check 0 --models gpt6_luna \
  --out runner/results_gpt6_luna_heldout
python3 runner/parse_results.py --results runner/results_gpt6_luna_heldout
python3 analysis/explore/gpt6_luna_heldout.py
```

## Reporting update after collection

The main report includes the deployment alongside the original scoring runs. The expanded Holm location-difference family adds its I0 test to the original 11 tests. The expanded equivalence family adds the two planned ±1-point checks as TOSTs to the original nine tests. The other 13 paired contrasts for GPT-6 Luna chat use a separate two-sided Holm family. The original confirmatory outcomes remain documented separately. The analysis command above checks both the later raw responses and the original raw folders from the working repository.
