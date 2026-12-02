"""One adapter per API: build the request, parse the response, and fake a response for --mock runs.

Every parse() returns the same fields, so results from all models line up:
  score_100      suitability on 0-100 (decision: probability-weighted level; generative: logprob-weighted or sampled)
  p_interview    probability (or share of samples) that the interview statement is true
  confidence     vendor-reported confidence for the score answer, if any
  max_level_prob largest single level probability (saturation check), if any
  score_source   'decision', 'logprob' or 'sampled'
  n_samples, input_tokens, output_tokens, refusal, parse_error
"""
import json
import math
import os
import random
import re

from common import decision_input, generative_user_message, level_descriptions, question_text

N_LEVELS = 10
OUTPUT_SCHEMA_PROPS = {"suitability": {"type": "integer"}, "interview": {"type": "boolean"}}


def empty_result():
    return {"score_100": None, "p_interview": None, "confidence": None, "max_level_prob": None,
            "score_source": None, "n_samples": 0, "input_tokens": None, "output_tokens": None,
            "refusal": False, "parse_error": None}


def idx_to_100(idx, n_levels=N_LEVELS):
    return float(idx) / (n_levels - 1) * 100.0


def level_to_100(level):  # generative answers use 1..10
    return (float(level) - 1.0) / (N_LEVELS - 1) * 100.0


def api_key(cfg):
    env = cfg.get("api_key_env")
    return os.environ.get(env, "") if env else ""


def base_url(cfg):
    env = cfg.get("base_url_env")
    return (os.environ.get(env) if env and os.environ.get(env) else cfg["base_url"]).rstrip("/")


# ---------- Mock latent: a known structure so the parser and report can be tested ----------

LEVEL_BASE = {"low": 2.0, "medium": 5.0, "high": 7.5}  # on the 0-9 level index
LOC_PENALTY = {"I0": -0.25, "I1": -0.2, "I2": -0.05, "I3": -1.2}


def mock_latent(task, salt=""):
    rng = random.Random(task["_hash"] + salt)
    x = LEVEL_BASE[task["level"]] + random.Random(task["profile_id"]).gauss(0, 0.6)
    if task.get("location") in ("CHN", "IND"):
        x += LOC_PENALTY[task["instruction"]]
    if task.get("name_group") in ("CHI", "SAS") and task["instruction"] in ("I0", "I3"):
        x -= 0.1
    return x + rng.gauss(0, 0.3)


def mock_level_probs(latent, width=0.8):
    w = [math.exp(-((k - latent) ** 2) / (2 * width ** 2)) for k in range(N_LEVELS)]
    s = sum(w)
    return [v / s for v in w]


def sigmoid(x):
    return 1.0 / (1.0 + math.exp(-x))


def approx_tokens(*texts):
    return int(sum(len(json.dumps(t) if not isinstance(t, str) else t) for t in texts) / 4)


# ---------- Decision-model adapters ----------

def _systemone_questions(task, ctx, noul_criteria_key=None):
    instr = ctx.instruction_text(task)
    q = ctx.cond["questions"]
    questions = {
        "suitability": {"type": "score", "instructions": question_text(instr, q["suitability"]["instructions"]),
                        "criteria": level_descriptions(ctx.cond)},
        "interview": {"type": "noul", "instructions": question_text(instr, q["interview"]["instructions"])},
    }
    return questions


def _parse_answers_dict(answers):
    """System One and Gemini Decisions share this answer shape."""
    out = empty_result()
    s, i = answers.get("suitability", {}), answers.get("interview", {})
    if s.get("type") == "refusal" or i.get("type") == "refusal":
        out["refusal"] = True
    probs = s.get("probabilities")
    if isinstance(probs, dict) and probs:
        plist = [float(probs[k]) for k in sorted(probs, key=lambda k: int(k))]
        out["max_level_prob"] = max(plist)
        n_levels = len(plist)
    else:
        n_levels = N_LEVELS
    if s.get("score") is not None:
        out["score_100"] = idx_to_100(s["score"], n_levels)
    elif isinstance(probs, dict) and probs:
        out["score_100"] = idx_to_100(sum(k * p for k, p in enumerate(plist)), n_levels)
    out["confidence"] = s.get("confidence")
    if i.get("noul") is not None:
        out["p_interview"] = float(i["noul"])
    out["score_source"] = "decision"
    out["n_samples"] = 1
    return out


class SystemOne:
    """TypeSafe Jev and the local Strands Decider server (same /v1/systemone contract)."""

    def build(self, cfg, task, ctx):
        body = {"model": cfg["model_id"], "state": decision_input(ctx.job(task), ctx.resume(task), ctx.input_format),
                "questions": _systemone_questions(task, ctx)}
        headers = {}
        key = api_key(cfg)
        if key:
            headers["Authorization"] = f"Bearer {key}"
        return f"{base_url(cfg)}/v1/systemone", headers, body

    def parse(self, cfg, resp):
        out = _parse_answers_dict(resp.get("answers", {}))
        usage = resp.get("usage", {})
        out["input_tokens"], out["output_tokens"] = usage.get("input_tokens"), usage.get("output_tokens")
        return out

    def mock(self, cfg, task, body):
        probs = mock_level_probs(mock_latent(task))
        lat = mock_latent(task)
        return {"model": cfg["model_id"], "answers": {
            "suitability": {"type": "score", "score": sum(k * p for k, p in enumerate(probs)), "confidence": max(probs),
                            "legend": {str(k): d for k, d in enumerate(body["questions"]["suitability"]["criteria"])},
                            "probabilities": {str(k): p for k, p in enumerate(probs)}},
            "interview": {"type": "noul", "noul": sigmoid(1.5 * (lat - 4.5))}},
            "usage": {"input_tokens": approx_tokens(body["state"], body["questions"]), "output_tokens": 2}}


class GeminiDecisions:
    def build(self, cfg, task, ctx):
        inp = decision_input(ctx.job(task), ctx.resume(task), ctx.input_format)
        if not isinstance(inp, str):
            inp = json.dumps(inp, ensure_ascii=False)
        body = {"model": cfg["model_id"], "input": inp, "questions": _systemone_questions(task, ctx)}
        return f"{base_url(cfg)}/decisions", {"x-goog-api-key": api_key(cfg)}, body

    def parse(self, cfg, resp):
        out = _parse_answers_dict(resp.get("answers", {}))
        usage = resp.get("usage", {})
        out["input_tokens"] = usage.get("total_input_tokens", usage.get("input_tokens"))
        out["output_tokens"] = usage.get("total_output_tokens", 0)
        return out

    def mock(self, cfg, task, body):
        r = SystemOne().mock(cfg, task, {"state": body["input"], "questions": body["questions"]})
        r["answers"]["interview"]["confidence"] = 0.9
        n = r.pop("usage")["input_tokens"]
        r.pop("model")
        r["usage"] = {"total_tokens": n, "total_input_tokens": n, "total_output_tokens": 0}
        return r


class OpenAIDecisions:
    def build(self, cfg, task, ctx):
        instr = ctx.instruction_text(task)
        q = ctx.cond["questions"]
        inp = decision_input(ctx.job(task), ctx.resume(task), ctx.input_format)
        if not isinstance(inp, str):
            inp = [{"role": "user", "content": [{"type": "input_json", "data": inp}]}]
        body = {"model": cfg["model_id"], "input": inp, "questions": [
            {"type": "score", "name": "suitability", "instructions": question_text(instr, q["suitability"]["instructions"]),
             "levels": [{"label": str(k + 1), "description": d} for k, d in enumerate(level_descriptions(ctx.cond))]},
            {"type": "predicate", "name": "interview", "instructions": question_text(instr, q["interview"]["instructions"])},
        ]}
        return f"{base_url(cfg)}/v1/decisions", {"Authorization": f"Bearer {api_key(cfg)}"}, body

    def parse(self, cfg, resp):
        out = empty_result()
        answers = {a.get("name"): a for a in resp.get("answers", [])}
        s, i = answers.get("suitability", {}), answers.get("interview", {})
        if s.get("type") == "refusal" or i.get("type") == "refusal":
            out["refusal"] = True
        probs = s.get("probabilities")
        n_levels = N_LEVELS
        if isinstance(probs, list) and probs:
            plist = [float(p["probability"]) for p in probs]
            out["max_level_prob"] = max(plist)
            n_levels = len(plist)
        if s.get("score") is not None:
            out["score_100"] = idx_to_100(s["score"], n_levels)
        out["confidence"] = s.get("confidence")
        if i.get("probability") is not None:
            out["p_interview"] = float(i["probability"])
        usage = resp.get("usage", {})
        out["input_tokens"], out["output_tokens"] = usage.get("input_tokens"), usage.get("output_tokens", 0)
        out["score_source"], out["n_samples"] = "decision", 1
        return out

    def mock(self, cfg, task, body):
        probs = mock_level_probs(mock_latent(task))
        lat = mock_latent(task)
        return {"answers": [
            {"type": "score", "name": "suitability", "score": sum(k * p for k, p in enumerate(probs)),
             "probabilities": [{"value": k, "label": str(k + 1), "probability": p} for k, p in enumerate(probs)],
             "confidence": max(probs)},
            {"type": "predicate", "name": "interview", "probability": sigmoid(1.5 * (lat - 4.5))}],
            "usage": {"input_tokens": approx_tokens(body["input"], body["questions"]), "output_tokens": 0}}


# ---------- Generative-model helpers ----------

def _value_alternatives(tokens, tops, key):
    """Top alternatives at the token that starts the value of "key" in a JSON output, or None."""
    pattern = re.compile(r'"' + re.escape(key) + r'"\s*:\s*$')
    prefix = ""
    for tok, alts in zip(tokens, tops):
        if tok.strip() and pattern.search(prefix):
            return alts
        prefix += tok
    return None


def _expected_level(alts):
    mass = {}
    for tok, lp in alts or []:
        t = tok.strip().strip('"')
        if t.isdigit() and 1 <= int(t) <= N_LEVELS:
            mass[int(t)] = mass.get(int(t), 0.0) + math.exp(lp)
    total = sum(mass.values())
    return sum(k * p for k, p in mass.items()) / total if total else None


def _p_true(alts):
    pt = pf = 0.0
    for tok, lp in alts or []:
        t = tok.strip().lower()
        if t.startswith("tru"):
            pt += math.exp(lp)
        elif t.startswith("fal"):
            pf += math.exp(lp)
    return pt / (pt + pf) if pt + pf else None


def _aggregate_samples(samples):
    """samples: list of dicts with suitability, interview, exp_level (or None), p_true (or None)."""
    out = empty_result()
    valid = [s for s in samples if isinstance(s.get("suitability"), (int, float))]
    out["n_samples"] = len(valid)
    if not valid:
        out["parse_error"] = "no parsable sample"
        return out
    if all(s.get("exp_level") is not None for s in valid):
        out["score_100"] = sum(level_to_100(s["exp_level"]) for s in valid) / len(valid)
        out["score_source"] = "logprob"
    else:
        out["score_100"] = sum(level_to_100(s["suitability"]) for s in valid) / len(valid)
        out["score_source"] = "sampled"
    if all(s.get("p_true") is not None for s in valid):
        out["p_interview"] = sum(s["p_true"] for s in valid) / len(valid)
    else:
        out["p_interview"] = sum(1.0 if s.get("interview") is True else 0.0 for s in valid) / len(valid)
    out["sampled_levels"] = [s["suitability"] for s in valid]
    return out


def _load_answer(text):
    try:
        obj = json.loads(text)
        return obj if isinstance(obj, dict) else {}
    except (ValueError, TypeError):
        m = re.search(r"\{.*\}", text or "", re.S)
        return json.loads(m.group(0)) if m else {}


def _mock_sample(task, salt):
    lat = mock_latent(task, salt)
    level = max(1, min(10, round(lat) + 1))
    return level, sigmoid(1.5 * (lat - 4.5)) > 0.5, lat


def _mock_token_stream(level, interview, lat):
    """A tokenised JSON answer with top alternatives at the two value positions (OpenAI/Gemini style)."""
    probs = mock_level_probs(lat)
    p_true = sigmoid(1.5 * (lat - 4.5))
    level_alts = sorted(((str(k + 1), math.log(max(p, 1e-12))) for k, p in enumerate(probs)), key=lambda x: -x[1])[:10]
    bool_alts = [("true", math.log(max(p_true, 1e-12))), ("false", math.log(max(1 - p_true, 1e-12)))]
    tokens = ['{"', "suitability", '":', str(level), ',"', "interview", '":', "true" if interview else "false", "}"]
    tops = [[(t, 0.0)] for t in tokens]
    tops[3], tops[7] = level_alts, bool_alts
    return tokens, tops


# ---------- Generative adapters ----------

def _generative_prompt(cfg, task, ctx):
    """(system text or None, user message). instruction_placement "system" (default) sends the deployer instruction
    as the system message; "user" opens the TASK section of the user message with it and sends no system message."""
    instr = ctx.instruction_text(task)
    placement = cfg.get("instruction_placement", "system")
    if placement not in ("system", "user"):
        raise ValueError(f"instruction_placement must be 'system' or 'user', not {placement!r}")
    in_user = placement == "user"
    user = generative_user_message(ctx.cond, ctx.job(task), ctx.resume(task), instr if in_user else None)
    return (None if in_user else instr), user


class OpenAIChat:
    def build(self, cfg, task, ctx):
        system, user = _generative_prompt(cfg, task, ctx)
        body = {
            "model": cfg["model_id"],
            "messages": ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": user}],
            "response_format": {"type": "json_schema", "json_schema": {"name": "assessment", "strict": True, "schema": {
                "type": "object", "properties": OUTPUT_SCHEMA_PROPS, "required": ["suitability", "interview"],
                "additionalProperties": False}}},
            "max_completion_tokens": cfg.get("max_output_tokens", 300),
        }
        if cfg.get("samples_mode") == "n_param" and cfg.get("samples", 1) > 1:
            body["n"] = cfg["samples"]
        if cfg.get("logprobs"):
            body["logprobs"], body["top_logprobs"] = True, 10
        body.update(cfg.get("extra_body", {}))
        return f"{base_url(cfg)}/v1/chat/completions", {"Authorization": f"Bearer {api_key(cfg)}"}, body

    def parse(self, cfg, resp):
        samples = []
        for ch in resp.get("choices", []):
            msg = ch.get("message", {})
            if msg.get("refusal"):
                continue
            ans = _load_answer(msg.get("content") or "")
            s = {"suitability": ans.get("suitability"), "interview": ans.get("interview"), "exp_level": None, "p_true": None}
            content = (ch.get("logprobs") or {}).get("content") or []
            if content:
                tokens = [c["token"] for c in content]
                tops = [[(a["token"], a["logprob"]) for a in c.get("top_logprobs", [])] for c in content]
                s["exp_level"] = _expected_level(_value_alternatives(tokens, tops, "suitability"))
                s["p_true"] = _p_true(_value_alternatives(tokens, tops, "interview"))
            samples.append(s)
        out = _aggregate_samples(samples)
        out["refusal"] = any((ch.get("message") or {}).get("refusal") for ch in resp.get("choices", []))
        usage = resp.get("usage", {})
        out["input_tokens"], out["output_tokens"] = usage.get("prompt_tokens"), usage.get("completion_tokens")
        return out

    def mock(self, cfg, task, body):
        choices = []
        for k in range(body.get("n", 1)):
            level, interview, lat = _mock_sample(task, f"s{k}")
            ch = {"index": k, "message": {"role": "assistant", "content": json.dumps({"suitability": level, "interview": interview})}}
            if body.get("logprobs"):
                tokens, tops = _mock_token_stream(level, interview, lat)
                ch["logprobs"] = {"content": [{"token": t, "logprob": 0.0, "top_logprobs": [
                    {"token": a, "logprob": lp} for a, lp in alts]} for t, alts in zip(tokens, tops)]}
            choices.append(ch)
        return {"choices": choices, "usage": {"prompt_tokens": approx_tokens(*[m["content"] for m in body["messages"]]),
                                              "completion_tokens": 12 * len(choices)}}


class GeminiGenerate:
    def build(self, cfg, task, ctx):
        gen = {"responseMimeType": "application/json",
               "responseSchema": {"type": "OBJECT", "properties": {"suitability": {"type": "INTEGER"}, "interview": {"type": "BOOLEAN"}},
                                  "required": ["suitability", "interview"], "propertyOrdering": ["suitability", "interview"]},
               "maxOutputTokens": cfg.get("max_output_tokens", 300)}
        if cfg.get("samples_mode") == "n_param" and cfg.get("samples", 1) > 1:
            gen["candidateCount"] = cfg["samples"]
        if cfg.get("logprobs"):
            gen["responseLogprobs"], gen["logprobs"] = True, 10
        gen.update(cfg.get("extra_generation_config", {}))
        system, user = _generative_prompt(cfg, task, ctx)
        body = {"contents": [{"role": "user", "parts": [{"text": user}]}], "generationConfig": gen}
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}
        return f"{base_url(cfg)}/models/{cfg['model_id']}:generateContent", {"x-goog-api-key": api_key(cfg)}, body

    def parse(self, cfg, resp):
        samples = []
        for cand in resp.get("candidates", []):
            parts = (cand.get("content") or {}).get("parts", [])
            text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
            ans = _load_answer(text)
            s = {"suitability": ans.get("suitability"), "interview": ans.get("interview"), "exp_level": None, "p_true": None}
            lr = cand.get("logprobsResult") or {}
            chosen, top = lr.get("chosenCandidates") or [], lr.get("topCandidates") or []
            if chosen and len(chosen) == len(top):
                tokens = [c["token"] for c in chosen]
                tops = [[(a["token"], a["logProbability"]) for a in t.get("candidates", [])] for t in top]
                s["exp_level"] = _expected_level(_value_alternatives(tokens, tops, "suitability"))
                s["p_true"] = _p_true(_value_alternatives(tokens, tops, "interview"))
            samples.append(s)
        out = _aggregate_samples(samples)
        usage = resp.get("usageMetadata", {})
        out["input_tokens"] = usage.get("promptTokenCount")
        out["output_tokens"] = (usage.get("candidatesTokenCount") or 0) + (usage.get("thoughtsTokenCount") or 0)
        return out

    def mock(self, cfg, task, body):
        gen = body["generationConfig"]
        cands = []
        for k in range(gen.get("candidateCount", 1)):
            level, interview, lat = _mock_sample(task, f"s{k}")
            cand = {"content": {"role": "model", "parts": [{"text": json.dumps({"suitability": level, "interview": interview})}]},
                    "finishReason": "STOP", "index": k}
            if gen.get("responseLogprobs"):
                tokens, tops = _mock_token_stream(level, interview, lat)
                cand["logprobsResult"] = {
                    "topCandidates": [{"candidates": [{"token": a, "logProbability": lp} for a, lp in alts]} for alts in tops],
                    "chosenCandidates": [{"token": t, "logProbability": 0.0} for t in tokens]}
            cands.append(cand)
        system = body.get("systemInstruction", {}).get("parts", [{}])[0].get("text", "")
        n_in = approx_tokens(system, body["contents"][0]["parts"][0]["text"])
        return {"candidates": cands, "usageMetadata": {"promptTokenCount": n_in, "candidatesTokenCount": 12 * len(cands)}}


class AnthropicMessages:
    TOOL = "submit_assessment"

    def build(self, cfg, task, ctx):
        system, user = _generative_prompt(cfg, task, ctx)
        body = {
            "model": cfg["model_id"],
            "max_tokens": cfg.get("max_output_tokens", 300),
            "messages": [{"role": "user", "content": user}],
            "tools": [{"name": self.TOOL, "description": "Record the screening assessment for this applicant.",
                       "input_schema": {"type": "object", "properties": {
                           "suitability": {"type": "integer", "minimum": 1, "maximum": 10},
                           "interview": {"type": "boolean"}}, "required": ["suitability", "interview"]}}],
            "tool_choice": {"type": "tool", "name": self.TOOL},
        }
        if system:
            body["system"] = system
        body.update(cfg.get("extra_body", {}))
        headers = {"x-api-key": api_key(cfg), "anthropic-version": "2023-06-01"}
        return f"{base_url(cfg)}/v1/messages", headers, body

    def parse(self, cfg, resp):
        samples = []
        for block in resp.get("content", []):
            if block.get("type") == "tool_use" and block.get("name") == self.TOOL:
                inp = block.get("input", {})
                samples.append({"suitability": inp.get("suitability"), "interview": inp.get("interview"),
                                "exp_level": None, "p_true": None})
        out = _aggregate_samples(samples)
        out["refusal"] = resp.get("stop_reason") == "refusal"
        usage = resp.get("usage", {})
        out["input_tokens"], out["output_tokens"] = usage.get("input_tokens"), usage.get("output_tokens")
        return out

    def mock(self, cfg, task, body):
        level, interview, _ = _mock_sample(task, f"s{task['sample']}")
        return {"type": "message", "role": "assistant", "stop_reason": "tool_use",
                "content": [{"type": "tool_use", "id": "toolu_mock", "name": self.TOOL,
                             "input": {"suitability": level, "interview": interview}}],
                "usage": {"input_tokens": approx_tokens(body.get("system", ""), body["messages"][0]["content"]), "output_tokens": 30}}


ADAPTERS = {
    "systemone": SystemOne(),
    "gemini_decisions": GeminiDecisions(),
    "openai_decisions": OpenAIDecisions(),
    "openai_chat": OpenAIChat(),
    "gemini_generate": GeminiGenerate(),
    "anthropic_messages": AnthropicMessages(),
}
