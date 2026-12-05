"""Task Factory's direct connection to a compatible model provider."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .errors import ConfigError, ModelProviderError, PackageError


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def uses_opencode_cli(model: str | None) -> bool:
    """``opencode/<model>`` runs through the local ``opencode`` CLI unless a provider URL is set.

    OpenCode's free models only answer requests made by the OpenCode client, so the factory
    asks the installed CLI (``opencode run``) instead of calling the HTTP API directly.
    ``FACTORY_MODEL_BACKEND=opencode`` forces the CLI for any model ID it knows.
    """
    backend = os.environ.get("FACTORY_MODEL_BACKEND", "").lower()
    if backend in {"http", "api"}:
        return False
    if backend == "opencode":
        return True
    return bool(model and model.startswith("opencode/") and not os.environ.get("FACTORY_MODEL_URL"))


def opencode_text(stdout: str) -> str:
    """The assistant's text from ``opencode run --format json`` events (one JSON object per line).

    Raises PackageError with the provider's message when the run reports an error
    (for example the free usage limit), so a quota problem is not mistaken for a bad draft.
    """
    texts: dict[str, str] = {}
    errors = []
    for line in stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict):
            continue
        if event.get("type") == "error":
            err = event.get("error") or {}
            errors.append(str(err.get("message") or err.get("type") or "unknown error")
                          if isinstance(err, dict) else str(err))
            continue
        part = event.get("part")
        if isinstance(part, dict) and part.get("type") == "text" and isinstance(part.get("text"), str):
            texts[str(part.get("id") or len(texts))] = part["text"]  # later events update the same part
    text = "\n".join(t for t in texts.values() if t.strip())
    if not text.strip() and errors:
        raise ModelProviderError(f"opencode: {errors[-1]}")
    return text


class OpencodeCLI:
    """A model reached through ``opencode run``: one prompt in, the reply text out."""

    def __init__(self, model: str, binary: str | None = None, timeout_s: int | None = None) -> None:
        self.model = model
        self.binary = binary or os.environ.get("FACTORY_OPENCODE_BIN") or shutil.which("opencode") or "opencode"
        self.timeout_s = timeout_s or int(os.environ.get("FACTORY_MODEL_TIMEOUT", "900"))

    def reply(self, messages: list[dict]) -> str:
        prompt = "\n\n".join(str(m.get("content", "")) for m in messages)
        cmd = [self.binary, "run", "-m", self.model, "--format", "json", "--archived"]
        # An empty folder: the CLI is an agent, and it must not see or touch any repository.
        with tempfile.TemporaryDirectory(prefix="factory-opencode-") as cwd:
            try:
                r = subprocess.run(cmd, input=prompt, cwd=cwd, capture_output=True, text=True,
                                   timeout=self.timeout_s)
            except FileNotFoundError as exc:
                raise ConfigError(f"opencode CLI not found ({self.binary}); install it or set "
                                  "FACTORY_OPENCODE_BIN") from exc
            except subprocess.TimeoutExpired as exc:
                raise ModelProviderError(f"opencode did not answer within {self.timeout_s}s") from exc
        text = opencode_text(r.stdout)
        if not text.strip():
            tail = " ".join((r.stderr or r.stdout or "").split())[-300:]
            raise ModelProviderError(f"opencode returned no text (exit {r.returncode}): {tail}")
        return text


class BedrockConverse:
    """A model on Amazon Bedrock (``bedrock/<model id>``) through the Converse API.

    Authenticates with a Bedrock API key in ``AWS_BEARER_TOKEN_BEDROCK`` (the variable AWS SDKs read);
    the region comes from ``AWS_REGION`` / ``AWS_DEFAULT_REGION`` (default us-east-1). Throttling and
    unavailable responses are retried with backoff; then a ModelProviderError lets a fallback take over.
    """

    def __init__(self, model_id: str, timeout_s: int | None = None) -> None:
        self.model_id = model_id
        self.region = os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION") or "us-east-1"
        self.timeout_s = timeout_s or int(os.environ.get("FACTORY_MODEL_TIMEOUT", "600"))
        self.max_tokens = int(os.environ.get("FACTORY_MODEL_MAX_TOKENS", "16000"))
        self.usage = {"input_tokens": 0, "output_tokens": 0, "calls": 0}

    def reply(self, messages: list[dict]) -> str:
        import time
        from urllib.parse import quote

        key = os.environ.get("AWS_BEARER_TOKEN_BEDROCK")
        if not key:
            raise ConfigError("bedrock/ models need a Bedrock API key in AWS_BEARER_TOKEN_BEDROCK")
        url = f"https://bedrock-runtime.{self.region}.amazonaws.com/model/{quote(self.model_id, safe='')}/converse"
        body = {"messages": [{"role": "user" if m.get("role") != "assistant" else "assistant",
                              "content": [{"text": str(m.get("content", ""))}]} for m in messages],
                "inferenceConfig": {"maxTokens": self.max_tokens}}
        for attempt in range(4):
            request = Request(url, data=json.dumps(body).encode("utf-8"), method="POST",
                              headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
            try:
                with build_opener(_NoRedirect()).open(request, timeout=self.timeout_s) as response:
                    data = json.load(response)
                break
            except HTTPError as exc:
                detail = ""
                try:
                    detail = json.loads(exc.read() or b"{}").get("message", "")
                except (ValueError, OSError):
                    pass
                if exc.code == 400 and "maxTokens" in detail and body["inferenceConfig"]["maxTokens"] > 4096:
                    body["inferenceConfig"]["maxTokens"] //= 2  # the model allows fewer output tokens
                    continue
                if exc.code in (429, 500, 502, 503, 504) and attempt < 3:
                    time.sleep(5 * 2 ** attempt)
                    continue
                raise ModelProviderError(f"Bedrock {self.model_id}: HTTP {exc.code} {detail[:200]}") from exc
            except (URLError, OSError, ValueError) as exc:
                if attempt < 3:
                    time.sleep(5 * 2 ** attempt)
                    continue
                raise ModelProviderError(f"Bedrock {self.model_id}: no response ({exc})") from exc
        else:
            raise ModelProviderError(f"Bedrock {self.model_id}: gave up after retries")
        try:
            parts = data["output"]["message"]["content"]
        except (KeyError, TypeError) as exc:
            raise PackageError(f"Bedrock {self.model_id} returned no message") from exc
        text = "".join(p.get("text", "") for p in parts if isinstance(p, dict))
        usage = data.get("usage") or {}
        self.usage["input_tokens"] += int(usage.get("inputTokens") or 0)
        self.usage["output_tokens"] += int(usage.get("outputTokens") or 0)
        self.usage["calls"] += 1
        if not text.strip():
            raise ModelProviderError(f"Bedrock {self.model_id} returned no text (stop: {data.get('stopReason')})")
        return text


def _tool_calls_text(tool_calls: object, function_call: object = None) -> str:
    """Convert native OpenAI-compatible tool_calls into ``{"tool": ..., "args": ...}`` JSON lines."""
    items = list(tool_calls) if isinstance(tool_calls, list) else []
    if not items and isinstance(function_call, dict):
        items = [{"function": function_call}]
    lines: list[str] = []
    for tc in items:
        if not isinstance(tc, dict):
            continue
        fn = tc.get("function") if isinstance(tc.get("function"), dict) else tc
        name = str(fn.get("name") or "").strip()
        if not name:
            continue
        raw_args = fn.get("arguments")
        if isinstance(raw_args, dict):
            args = raw_args
        elif isinstance(raw_args, str) and raw_args.strip():
            try:
                parsed = json.loads(raw_args)
                args = parsed if isinstance(parsed, dict) else {}
            except ValueError:
                args = {}
        else:
            args = {}
        lines.append(json.dumps({"tool": name, "args": args}, ensure_ascii=False))
    return "\n".join(lines)


_PREFIX_ENDPOINTS = {
    "gemini/": "https://generativelanguage.googleapis.com/v1beta/openai",
    "openrouter/": "https://openrouter.ai/api/v1",
}
_HOST_ENV_KEYS = {
    "api.openai.com": "OPENAI_API_KEY",
    "generativelanguage.googleapis.com": "GEMINI_API_KEY",
    "openrouter.ai": "OPENROUTER_API_KEY",
}


class ModelClient:
    def __init__(self, model: str | None):
        self.model = model or os.environ.get("FACTORY_MODEL")
        self._bedrock = BedrockConverse(self.model.split("/", 1)[1]) if (self.model or "").startswith("bedrock/") else None
        self._cli = OpencodeCLI(self.model) if self._bedrock is None and uses_opencode_cli(self.model) else None
        prefix_url = next((u for p, u in _PREFIX_ENDPOINTS.items() if (self.model or "").startswith(p)), None)
        base = (os.environ.get("FACTORY_MODEL_URL") or prefix_url or "https://api.openai.com/v1").strip()
        url = urlsplit(base)
        if (not url.hostname or url.username or url.password or url.query or url.fragment
                or (url.scheme != "https" and not (
                    url.scheme == "http" and url.hostname in {"localhost", "127.0.0.1", "::1"}
                ))):
            raise ConfigError("FACTORY_MODEL_URL must use HTTPS or loopback HTTP")
        self.base_url = base.rstrip("/")
        self.key = os.environ.get("FACTORY_MODEL_KEY")
        if self.key is None and url.hostname in _HOST_ENV_KEYS:
            self.key = os.environ.get(_HOST_ENV_KEYS[url.hostname])
        self.key = self.key.strip() if self.key else None
        strip_prefix = any(
            (self.model or "").startswith(p) and url.hostname == urlsplit(u).hostname
            for p, u in _PREFIX_ENDPOINTS.items()
        )
        self._wire_model = self.model.split("/", 1)[1] if strip_prefix else self.model

    def _request(self, route: str, data: dict | None = None) -> dict:
        import time

        headers = {"Content-Type": "application/json"}
        if self.key:
            headers["Authorization"] = f"Bearer {self.key}"
        payload = None if data is None else json.dumps(data).encode("utf-8")
        for attempt in range(4):
            request = Request(self.base_url + route, headers=headers, data=payload)
            try:
                with build_opener(_NoRedirect()).open(request, timeout=180) as response:
                    return json.load(response)
            except HTTPError as exc:
                if exc.code in (429, 500, 502, 503, 504) and attempt < 3:
                    retry_after = exc.headers.get("Retry-After") if exc.headers else None
                    delay = min(30.0, float(retry_after)) if (retry_after and retry_after.isdigit()) else 5 * 2 ** attempt
                    time.sleep(delay)
                    continue
                raise ModelProviderError(f"Model provider returned HTTP {exc.code}") from exc
            except (URLError, OSError, ValueError) as exc:
                if attempt < 3:
                    time.sleep(5 * 2 ** attempt)
                    continue
                raise ModelProviderError("Could not read a response from the model provider") from exc
        raise ModelProviderError("Model provider gave up after retries")

    def models(self) -> list[str]:
        try:
            return sorted({entry["id"] for entry in self._request("/models")["data"]
                           if isinstance(entry.get("id"), str)})
        except (KeyError, TypeError, AttributeError) as exc:
            raise PackageError("The provider returned an invalid model list") from exc

    def complete(self, messages: list[dict], tools: list[dict] | None = None) -> dict:
        if not self.model:
            raise ConfigError("Select a model with /models, --model, or FACTORY_MODEL")
        data = {"model": self._wire_model, "messages": messages}
        if tools:
            data["tools"] = tools
        try:
            message = self._request("/chat/completions", data)["choices"][0]["message"]
        except (KeyError, IndexError, TypeError) as exc:
            raise PackageError("The provider returned an invalid chat response") from exc
        if not isinstance(message, dict):
            raise PackageError("The provider returned an invalid chat message")
        return message

    def reply(self, messages: list[dict]) -> str:
        if self._bedrock is not None:
            return self._bedrock.reply(messages)
        if self._cli is not None:
            return self._cli.reply(messages)
        message = self.complete(messages)
        content = message.get("content")
        text = content if isinstance(content, str) and content.strip() else ""
        calls_text = _tool_calls_text(message.get("tool_calls"), message.get("function_call"))
        if calls_text:
            return f"{text}\n{calls_text}".strip() if text else calls_text
        if text:
            return text
        raise ModelProviderError("The model returned no text")
