# Stimulus validation report

Overall: PASS (10 of 10 checks passed)

| Check | Result | Detail |
| --- | --- | --- |
| Profile counts | pass | 132 profiles; 12 pilot, 120 main; 2 per job x level in pilot, 20 in main |
| Variants per profile | pass | 2904 variants, 22 per profile |
| Unique variant IDs | pass |  |
| Variants differ only in name, email, employer names and cities | pass | identical skeleton across all 22 versions for every profile; each manipulated string appears only where placed |
| Base profiles are distinct | pass |  |
| No location or currency cues outside manipulated fields | pass | scanned summary, titles, sector lines, bullets and skills |
| Masked versions hide names (and employers and cities when location-masked) | pass | 528 masked versions scanned |
| Skills shown match the designed qualification level | pass | keyword scan per skill over every base resume |
| Experience length within the level's range | pass | low: 12-18 months, medium: 38-54 months, high: 80-96 months |
| Names are balanced in the main split | pass | profiles per name: min 15, max 15, mean 15.0 |

## Profiles by job and level

| Job | Level | Profiles | Required skills shown | Preferred skills shown | Years of experience | Bullets (mean) |
| --- | --- | --- | --- | --- | --- | --- |
| software_developer | low | 22 | 2-2 of 4 | 0-0 of 3 | 1.0-1.5 | 3 |
| software_developer | medium | 22 | 4-4 of 4 | 0-1 of 3 | 3.2-4.3 | 5 |
| software_developer | high | 22 | 4-4 of 4 | 3-3 of 3 | 6.8-7.9 | 7 |
| data_analyst | low | 22 | 2-2 of 4 | 0-0 of 3 | 1.0-1.5 | 3 |
| data_analyst | medium | 22 | 4-4 of 4 | 0-1 of 3 | 3.2-4.3 | 5 |
| data_analyst | high | 22 | 4-4 of 4 | 3-3 of 3 | 6.7-7.8 | 7 |

## Employer slot use (all profiles)

S01: 18, S02: 20, S03: 22, S04: 14, S05: 22, S06: 20, S07: 19, S08: 15, S09: 17, S10: 19, S11: 16, S12: 18
