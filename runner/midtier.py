#!/usr/bin/env python3
"""Run a standard runner script with the extra Claude settings in config/midtier_models.json (the reasoning test,
analysis/thinking_confirm_preregistration.md).

  python3 runner/midtier.py run_pilot --split main --profile-set confirmation --instructions I0 --masking none \
    --models claude_haiku_structured,claude_haiku_structured_nothink --dry-run
  python3 runner/midtier.py parse_results --results runner/results_thinking_confirm

The first argument names the script (run_pilot, parse_results, pilot_report or bias_report); the rest are that
script's own options. This wrapper changes nothing on disk. In memory it adds the entries of
config/midtier_models.json to runner/models.json and registers the anthropic_structured adapter, which sends the
study's Claude prompt and reads the answer through structured output instead of a forced tool call.
runner/models.json, runner/adapters.py and the scripts stay unchanged: the freeze records hash them.
"""
import importlib
import json
import sys
from pathlib import Path

RUNNER = Path(__file__).resolve().parent
sys.path.insert(0, str(RUNNER))

import adapters  # noqa: E402
import common  # noqa: E402
from adapters import _aggregate_samples, _generative_prompt, _load_answer, _mock_sample, api_key, approx_tokens, \
    base_url  # noqa: E402

EXTRA = common.ROOT / "config" / "midtier_models.json"
SCRIPTS = ("run_pilot", "parse_results", "pilot_report", "bias_report")


class AnthropicStructured:
    """The study's Claude prompt; the answer comes back as JSON text through output_config.format."""

    def build(self, cfg, task, ctx):
        system, user = _generative_prompt(cfg, task, ctx)
        body = {"model": cfg["model_id"], "max_tokens": cfg.get("max_output_tokens", 300),
                "messages": [{"role": "user", "content": user}],
                "output_config": {"format": {"type": "json_schema", "schema": {
                    "type": "object", "properties": {"suitability": {"type": "integer"}, "interview": {"type": "boolean"}},
                    "required": ["suitability", "interview"], "additionalProperties": False}}}}
        if system:
            body["system"] = system
        for k, v in cfg.get("extra_body", {}).items():  # merge into output_config rather than replace it
            body[k] = {**body[k], **v} if isinstance(v, dict) and isinstance(body.get(k), dict) else v
        headers = {"x-api-key": api_key(cfg), "anthropic-version": "2023-06-01"}
        return f"{base_url(cfg)}/v1/messages", headers, body

    def parse(self, cfg, resp):
        text = "".join(b.get("text", "") for b in resp.get("content", []) if b.get("type") == "text")
        ans = _load_answer(text) if text else {}
        out = _aggregate_samples([{"suitability": ans.get("suitability"), "interview": ans.get("interview"),
                                   "exp_level": None, "p_true": None}] if text else [])
        out["refusal"] = resp.get("stop_reason") == "refusal"
        usage = resp.get("usage", {})
        out["input_tokens"], out["output_tokens"] = usage.get("input_tokens"), usage.get("output_tokens")
        return out

    def mock(self, cfg, task, body):
        level, interview, _ = _mock_sample(task, f"s{task['sample']}")
        return {"type": "message", "role": "assistant", "model": body["model"], "stop_reason": "end_turn",
                "content": [{"type": "text", "text": json.dumps({"suitability": level, "interview": interview})}],
                "usage": {"input_tokens": approx_tokens(body.get("system", ""), body["messages"][0]["content"]),
                          "output_tokens": 16}}


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in SCRIPTS:
        sys.exit(f"usage: python3 runner/midtier.py {{{','.join(SCRIPTS)}}} [options]")
    name = sys.argv.pop(1)
    adapters.ADAPTERS["anthropic_structured"] = AnthropicStructured()
    extra = common.load_json(EXTRA)["models"]
    mod = importlib.import_module(name)
    original = mod.load_json

    def load_json(path):
        data = original(path)
        if Path(path).resolve() == Path(common.MODELS).resolve():
            known = {m["name"] for m in data["models"]}
            data = {**data, "models": data["models"] + [m for m in extra if m["name"] not in known]}
        return data

    mod.load_json = load_json
    sys.argv[0] = f"runner/{name}.py"
    mod.main()


if __name__ == "__main__":
    main()
