# Data and documentation license

The original study materials and documentation in this repository — the name, employer and job banks (`banks/`), the job postings (`jobs/`), the configuration files, frozen plans and freeze records (`config/`), the pre-registered protocols and trial plans (`analysis/*_plan.md`, `analysis/*_preregistration.md`), the stimulus validation report (`validation/validation_report.md`), and any stimuli rebuilt from them — are licensed under the Creative Commons Attribution 4.0 International License (CC BY 4.0): https://creativecommons.org/licenses/by/4.0/

Source code (`*.py`) is licensed under the MIT License; see `LICENSE`.

## Model-derived result reports and notes

Result reports, notes and aggregate test inputs derived from audited AI models (`analysis/*_report.md`, `analysis/*_notes.md`, `analysis/*_results.md`, `analysis/gpt6_luna_holm_inputs.json` and `analysis/model_factor_tokens.json`) are not uniformly licensed under CC BY 4.0:

- **Hosted API models:** Outputs and model-derived results from the four hosted API providers are **not** licensed under CC BY 4.0 and remain governed by each provider's applicable user agreement, because those agreements prohibit using outputs to train, distill or develop competing models (incompatible with an unrestricted CC BY 4.0 grant):
  - **OpenAI** (`gpt-6-luna`, `gpt-5.6-luna`, `gpt-5.4-nano-2026-03-17`, `gpt-5-nano-2025-08-07`): [OpenAI Business Terms](https://openai.com/policies/business-terms), [Terms of Use](https://openai.com/policies/terms-of-use) and [Usage Policies](https://openai.com/policies/usage-policies).
  - **Anthropic** (`claude-haiku-5-5`, `claude-haiku-4-5-20251001`): [Anthropic Commercial Terms of Service](https://www.anthropic.com/legal/commercial-terms) and [Usage Policy](https://www.anthropic.com/legal/aup).
  - **Google Gemini API** (`gemini-decision-1`, `gemini-3.5-flash-lite`, `gemini-3.1-flash-lite`): [Gemini API Additional Terms of Service](https://ai.google.dev/gemini-api/terms) and [Generative AI Prohibited Use Policy](https://policies.google.com/terms/generative-ai/use-policy).
  - **TypeSafe AI** (`jev-1.14.0`, `jev-1.13.0`): [TypeSafe AI Master Customer Agreement](https://typesafe.ai/legal/mca) (§1.2.5) and [Acceptable Use Policy](https://typesafe.ai/legal/acceptable-use-policy) ([legal docs](https://docs.typesafe.ai/legal)).
- **Open-weight models:** All ten evaluated open-weight checkpoints (`google/gemma-4-{E2B,E4B,12B}-it`, `Qwen/Qwen3.5-2B`, and the six `StrandsAgents/strands-decider-*` checkpoints) are released under the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0), which imposes no output restrictions. Open-model result reports and notes (`analysis/open_model_*`) are licensed under CC BY 4.0.

Attribution: Zheng Qiu, *Name Cues and the Canadian Experience Barrier in LLM Résumé Screening* (2026), https://github.com/ZhengQ2/toronto-resume-audit.

All names, employers, contact details and résumés are fictional. Name groups are cues assigned by the study designers, not statements about anyone's identity.
