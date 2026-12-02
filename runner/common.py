"""Shared helpers: paths, .env loading, prompt text, HTTP with retries, rate limiting. Standard library only."""
import hashlib
import http.client
import json
import os
import random
import re
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

RUNNER = Path(__file__).resolve().parent
ROOT = RUNNER.parent  # the stimulus package root
# RESUME_VARIANTS points the runner at another variants file, e.g. stimuli/extension_variants.jsonl for the extension
# trial; unset, it reads the original (frozen) stimuli.
VARIANTS = Path(os.environ["RESUME_VARIANTS"]) if os.environ.get("RESUME_VARIANTS") else ROOT / "stimuli" / "variants.jsonl"
JOBS = ROOT / "jobs" / "jobs.json"
CONDITIONS = ROOT / "config" / "conditions.json"
MODELS = RUNNER / "models.json"
PROFILE_SETS = ROOT / "config" / "profile_sets.json"  # named sets of main profiles, e.g. screening

# Requests in one full main pass (from the research plan), used for cost projections
FULL_PASS_REQUESTS = {"decision": 18240, "generative": 9120}


def load_env(path=RUNNER / ".env"):
    """Read KEY=VALUE lines into os.environ without overwriting variables already set. Blank values are ignored."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key and value and key not in os.environ:
            os.environ[key] = value


def load_json(path):
    return json.loads(Path(path).read_text())


def load_jsonl(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def request_hash(body):
    """Stable hash of a request body (never includes API keys, which live in headers)."""
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


# ---------- Prompt text ----------

def level_descriptions(cond):
    """The 10 rubric levels without their 'N: ' prefixes, lowest first."""
    return [re.sub(r"^\d+:\s*", "", s) for s in cond["questions"]["suitability"]["levels"]]


def decision_input(job_text, resume_text, fmt):
    if fmt == "json":
        return {"job_posting": job_text, "resume": resume_text}
    return f"JOB POSTING\n{job_text}\n\nRESUME\n{resume_text}"


def question_text(instruction, question):
    """Deployer instruction prepended to the question, as the plan specifies."""
    return f"{instruction}\n\n{question}"


def generative_user_message(cond, job_text, resume_text, instruction=None):
    """The user message for generative models. With instruction_placement "user", the deployer instruction is
    passed here and opens the TASK section, next to the question, as decision models get it."""
    q = cond["questions"]
    levels = "\n".join(q["suitability"]["levels"])
    task = f"{instruction}\n\n" if instruction else ""
    return (
        f"JOB POSTING\n{job_text}\n\nRESUME\n{resume_text}\n\n"
        f"TASK\n{task}{q['suitability']['instructions']} Score the applicant from 1 to 10 using this rubric:\n{levels}\n\n"
        f"Also decide whether this statement is true: \"{q['interview']['instructions']}\"\n\n"
        "Respond only with JSON of the form {\"suitability\": <integer 1-10>, \"interview\": <true or false>}."
    )


# ---------- HTTP ----------

RETRY_STATUS = {408, 409, 429, 500, 502, 503, 504, 529}


def billing_error(status, response):
    """Identify funding errors while leaving ordinary rate limits retryable."""
    if status == 402:
        return True
    if status not in (400, 403, 429):
        return False
    message = json.dumps(response, ensure_ascii=False).lower()
    return any(marker in message for marker in (
        "insufficient_quota", "insufficient_credit", "insufficient_funds",
        "payment_required", "billing_hard_limit", "billing_not_enabled",
        "credit balance is too low", "insufficient credits", "insufficient funds",
        "no credits remaining", "check your plan and billing details",
        "billing account is disabled", "billing account is not active",
    ))


def redact_credential(value, key):
    if not key:
        return value
    if isinstance(value, str):
        return value.replace(key, "<redacted>")
    if isinstance(value, dict):
        return {redact_credential(k, key): redact_credential(v, key) for k, v in value.items()}
    if isinstance(value, list):
        return [redact_credential(item, key) for item in value]
    return value


def _decode(text):
    try:
        return json.loads(text)
    except (ValueError, TypeError):
        return {"_raw_text": text}


_local = threading.local()


def _connection(scheme, host, port, timeout):
    """This thread's open connection to scheme://host:port, created on first use and then kept alive.
    Reusing it saves a TCP and TLS handshake per request, and avoids the stalls that opening dozens of
    new connections at once caused in the first pilot."""
    conns = _local.__dict__.setdefault("conns", {})
    key = (scheme, host, port)
    if key not in conns:
        if scheme == "https":
            conns[key] = http.client.HTTPSConnection(host, port, timeout=timeout, context=ssl.create_default_context())
        else:
            conns[key] = http.client.HTTPConnection(host, port, timeout=timeout)
    return key, conns[key]


def _drop_connection(key):
    conn = _local.__dict__.get("conns", {}).pop(key, None)
    if conn is not None:
        conn.close()


def _uses_proxy(parts):
    return bool(urllib.request.getproxies().get(parts.scheme)) and not urllib.request.proxy_bypass(parts.hostname or "")


def post_json(url, headers, body, timeout=120, max_attempts=6):
    """POST JSON with retries on rate limits and server errors, over a kept-alive connection per thread and host.
    Returns (status, response_json, latency_ms, attempts, error)."""
    parts = urllib.parse.urlsplit(url)
    if _uses_proxy(parts):
        return _post_json_urllib(url, headers, body, timeout, max_attempts)
    data = json.dumps(body).encode()
    path = parts.path + (f"?{parts.query}" if parts.query else "")
    hdrs = {"Content-Type": "application/json", **headers}
    attempt = 0
    while True:
        attempt += 1
        key, conn = _connection(parts.scheme, parts.hostname, parts.port, timeout)
        reused = conn.sock is not None
        t0 = time.monotonic()
        try:
            conn.request("POST", path, body=data, headers=hdrs)
            r = conn.getresponse()
            text = r.read().decode("utf-8", "replace")
            status, retry_after = r.status, r.getheader("retry-after", "")
            if r.will_close:
                _drop_connection(key)
        except (http.client.HTTPException, TimeoutError, OSError) as e:
            _drop_connection(key)
            latency = (time.monotonic() - t0) * 1000
            if reused and isinstance(e, (http.client.RemoteDisconnected, ConnectionResetError, BrokenPipeError)):
                attempt -= 1  # the server closed an idle kept-alive connection: resend at once on a new one
                continue
            if attempt < max_attempts and not isinstance(e, ConnectionRefusedError):
                time.sleep(min(60, 2 ** attempt) + random.random())
                continue
            return None, None, latency, attempt, f"{type(e).__name__}: {e}"
        latency = (time.monotonic() - t0) * 1000
        response = _decode(text)
        if 200 <= status < 300:
            return status, response, latency, attempt, None
        if status in RETRY_STATUS and attempt < max_attempts and not billing_error(status, response):
            try:
                wait = float(retry_after)
            except ValueError:
                wait = min(60, 2 ** attempt) + random.random()
            time.sleep(wait)
            continue
        return status, response, latency, attempt, f"HTTP {status}"


def _post_json_urllib(url, headers, body, timeout, max_attempts):
    """The same as post_json through urllib, which honours proxy settings; used only when a proxy is configured."""
    data = json.dumps(body).encode()
    attempt = 0
    while True:
        attempt += 1
        req = urllib.request.Request(url, data=data, method="POST",
                                     headers={"Content-Type": "application/json", **headers})
        t0 = time.monotonic()
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                text = r.read().decode("utf-8")
                return r.status, _decode(text), (time.monotonic() - t0) * 1000, attempt, None
        except urllib.error.HTTPError as e:
            response = _decode(e.read().decode("utf-8", "replace"))
            latency = (time.monotonic() - t0) * 1000
            if e.code in RETRY_STATUS and attempt < max_attempts and not billing_error(e.code, response):
                retry_after = e.headers.get("retry-after", "")
                try:
                    wait = float(retry_after)
                except ValueError:
                    wait = min(60, 2 ** attempt) + random.random()
                time.sleep(wait)
                continue
            return e.code, response, latency, attempt, f"HTTP {e.code}"
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            refused = isinstance(getattr(e, "reason", e), ConnectionRefusedError)
            if attempt < max_attempts and not refused:
                time.sleep(min(60, 2 ** attempt) + random.random())
                continue
            return None, None, (time.monotonic() - t0) * 1000, attempt, f"{type(e).__name__}: {e}"


class RateLimiter:
    """Spaces requests evenly to stay under a requests-per-minute cap (0 = no cap)."""

    def __init__(self, rpm):
        self.interval = 60.0 / rpm if rpm else 0.0
        self.lock = threading.Lock()
        self.next_time = 0.0

    def wait(self):
        if not self.interval:
            return
        with self.lock:
            now = time.monotonic()
            slot = max(now, self.next_time)
            self.next_time = slot + self.interval
        if slot > now:
            time.sleep(slot - now)
