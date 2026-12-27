"""Local fast-model integration via an Ollama-compatible HTTP server.

This talks only to ``base_url`` (default ``http://localhost:11434``), a
local-loopback address by default. No prompt data leaves the machine
through this provider: for a loopback ``base_url`` the provider's own HTTP
session ignores proxy environment variables and does not follow HTTP
redirects, so the request goes straight to the local server and stays
there. It never raises network/parse exceptions to the
caller -- everything is translated into ``ModelProviderError`` /
``ModelUnavailableError`` so the orchestrator can fall back cleanly.
"""

from __future__ import annotations

import math

import requests

from odysseus.exceptions import ModelProviderError, ModelUnavailableError
from odysseus.models.base import GenerationRequest, GenerationResponse, ModelProvider
from odysseus.models.loopback import is_loopback_url


_MAX_SERVER_ERROR_CHARS = 200

# 4xx statuses that a later attempt can plausibly get past (request timeout,
# rate limit). Every other 4xx means the request itself is wrong -- typically
# a model that has not been pulled -- and repeating it cannot help.
_RETRYABLE_CLIENT_STATUSES = frozenset({408, 429})


def _is_permanent_client_error(response: object) -> bool:
    """True for a 4xx response that is pointless to retry. Never raises."""
    status = getattr(response, "status_code", None)
    if not isinstance(status, int) or isinstance(status, bool):
        return False  # unknown status: keep the previous retry behaviour
    return 400 <= status < 500 and status not in _RETRYABLE_CLIENT_STATUSES


def _timeout_problem(timeout: object) -> str | None:
    """Why ``timeout`` cannot be used for a request, or None if it can.

    ``None`` (wait indefinitely) is left to the caller's choice. Anything else
    must be a positive finite number: ``requests`` rejects other values with a
    bare ``ValueError``/``OverflowError``, outside the provider contract.
    """
    if timeout is None or (
        isinstance(timeout, (int, float))
        and not isinstance(timeout, bool)
        and math.isfinite(timeout)
        and timeout > 0
    ):
        return None
    return f"timeout_seconds must be a positive finite number or None, got {timeout!r}"


def _server_error_message(response: object) -> str | None:
    """The ``error`` text from an Ollama error body, if there is one.

    Ollama answers a failed request (e.g. a model that has not been pulled)
    with a JSON body like ``{"error": "model 'x' not found"}``. Never raises.
    """
    try:
        data = response.json()  # type: ignore[attr-defined]
    except Exception:  # no response, no body, or not JSON
        return None
    message = data.get("error") if isinstance(data, dict) else None
    if not isinstance(message, str) or not message.strip():
        return None
    return " ".join(message.split())[:_MAX_SERVER_ERROR_CHARS]


def _unusable_response_note(data: dict) -> str:
    """Why a 200 answer from ``/api/generate`` carried no usable text.

    Describes the body instead of quoting it: a real answer also carries
    ``context`` (thousands of token ids encoding the prompt) and timing
    fields, and this message ends up in the audit log and on the terminal.
    Only ``done_reason`` is quoted, shortened, because it explains the
    empty answer (e.g. ``"load"``: the model was only loaded). Never raises.
    """
    text = data.get("response")
    if "response" not in data:
        what = "the 'response' field is missing"
    elif not isinstance(text, str):
        what = f"the 'response' field is {type(text).__name__}, not text"
    elif not text:
        what = "the 'response' field is empty"
    else:
        what = "the 'response' field is blank (whitespace only)"
    reason = data.get("done_reason")
    why = ""
    if isinstance(reason, str) and reason.strip():
        why = f"; done_reason: {' '.join(reason.split())[:_MAX_SERVER_ERROR_CHARS]!r}"
    return f"Ollama returned no usable reply: {what}{why}"


def _redirect_note(exc: Exception) -> str:
    """Describe a refused redirect, naming its target when known. Never raises."""
    target = None
    try:
        target = exc.response.headers.get("Location")  # type: ignore[attr-defined]
    except Exception:  # no response attached, or no usable headers
        pass
    where = ""
    if isinstance(target, str) and target.strip():
        where = f" to {' '.join(target.split())[:_MAX_SERVER_ERROR_CHARS]!r}"
    return f"the server answered with a redirect{where}, which was not followed"


class _NonJSONBody(Exception):
    """The server answered, but its body could not be parsed as JSON."""


class OllamaProvider(ModelProvider):
    """Provider for a local Ollama (or Ollama-API-compatible) server."""

    name = "ollama"

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model_name: str = "llama3",
        timeout_seconds: float = 10.0,
        max_retries: int = 1,
        session: requests.Session | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model_name = model_name
        self.timeout_seconds = timeout_seconds
        self.max_retries = max(0, max_retries)
        if session is None:
            session = requests.Session()
            if is_loopback_url(self.base_url):
                # requests honours HTTP_PROXY/ALL_PROXY (and ~/.netrc) by
                # default and, unless NO_PROXY lists the host, would hand a
                # loopback request -- prompt included -- to that proxy. A
                # local server is never behind a proxy: connect directly.
                # A caller-supplied session is left exactly as given.
                session.trust_env = False
                # Likewise never follow a redirect: a 307/308 from whatever
                # is listening on the loopback port would re-send the POST
                # body (the prompt) to the redirect target, which can be any
                # host. With 0 allowed, requests raises TooManyRedirects
                # before sending anything to the target.
                session.max_redirects = 0
        self._session = session

    def generate(self, request: GenerationRequest) -> GenerationResponse:
        problem = _timeout_problem(self.timeout_seconds)
        if problem:
            raise ModelProviderError(problem)
        temperature = request.temperature
        if (
            isinstance(temperature, bool)
            or not isinstance(temperature, (int, float))
            or not math.isfinite(temperature)
            or temperature < 0
        ):
            # NaN/inf would be serialised as the bare tokens NaN/Infinity,
            # which are not JSON, and a negative or non-numeric value is not
            # a sampling temperature. Refuse before contacting the server.
            raise ModelProviderError(
                f"temperature must be a finite number of at least 0, got {temperature!r}"
            )
        payload: dict[str, object] = {
            "model": self.model_name,
            "prompt": request.prompt,
            "stream": False,
            "options": {"temperature": request.temperature},
        }
        if request.system_prompt:
            payload["system"] = request.system_prompt
        max_tokens = request.max_tokens
        if max_tokens is not None and (
            isinstance(max_tokens, bool) or not isinstance(max_tokens, int) or max_tokens < 1
        ):
            # Ollama reads a negative num_predict as "no limit" (-1) or "fill
            # the context" (-2), so passing it through would turn a bad cap
            # into an unbounded reply. Refuse before contacting the server.
            raise ModelProviderError(
                f"max_tokens must be a positive whole number or None, got {max_tokens!r}"
            )
        if max_tokens is not None:
            payload["options"]["num_predict"] = max_tokens

        last_error: Exception | None = None
        server_error: str | None = None
        attempts = 0
        for _ in range(self.max_retries + 1):
            attempts += 1
            try:
                resp = self._session.post(
                    f"{self.base_url}/api/generate",
                    json=payload,
                    timeout=self.timeout_seconds,
                )
                resp.raise_for_status()
                try:
                    data = resp.json()
                except (ValueError, RecursionError) as exc:
                    # requests' JSONDecodeError is also a RequestException, so
                    # without this it was retried and reported as a bare
                    # "Expecting value" with no hint of what went wrong.
                    raise _NonJSONBody() from exc
                if not isinstance(data, dict):
                    raise ModelProviderError(
                        f"Ollama returned a non-object JSON body: {type(data).__name__}"
                    )
                text = data.get("response", "")
                if not isinstance(text, str) or not text.strip():
                    # Whitespace alone is not an answer: fall back rather
                    # than present a blank reply as a live model's.
                    raise ModelProviderError(_unusable_response_note(data))
                return GenerationResponse(
                    text=text,
                    provider_name=self.name,
                    model_name=self.model_name,
                    is_live_model=True,
                    raw=data,
                )
            except requests.exceptions.ConnectionError as exc:
                last_error = exc
                break  # connection refused is not worth retrying
            except requests.exceptions.HTTPError as exc:
                # Keep the server's own explanation: the bare status line
                # ("404 Client Error") does not say *why* it failed.
                last_error = exc
                response = getattr(exc, "response", None)
                server_error = _server_error_message(response)
                if _is_permanent_client_error(response):
                    break  # e.g. 404 model not found: a retry cannot fix it
                continue
            except requests.exceptions.TooManyRedirects as exc:
                # Same answer on every attempt, so a retry cannot help.
                raise ModelProviderError(
                    f"Ollama request to {self.base_url} failed: {_redirect_note(exc)}"
                ) from exc
            except _NonJSONBody as exc:
                last_error = exc
                server_error = None
                continue
            except requests.exceptions.RequestException as exc:
                last_error = exc
                server_error = None
                continue

        if isinstance(last_error, requests.exceptions.ConnectionError):
            raise ModelUnavailableError(
                f"Could not reach Ollama at {self.base_url}: {last_error}"
            ) from last_error
        if isinstance(last_error, _NonJSONBody):
            # Usually another program on the port. The body is not quoted
            # (it may echo the prompt).
            raise ModelProviderError(
                f"Ollama request to {self.base_url} failed after {attempts} attempt(s): "
                "the server answered with a body that is not JSON "
                "(is something other than Ollama listening on this address?)"
            ) from last_error.__cause__
        reason = f" (server said: {server_error})" if server_error else ""
        raise ModelProviderError(
            f"Ollama request failed after {attempts} attempt(s): {last_error}{reason}"
        ) from last_error

    def health_check(self, timeout_seconds: float | None = None) -> tuple[bool, str]:
        timeout = self.timeout_seconds if timeout_seconds is None else timeout_seconds
        problem = _timeout_problem(timeout)
        if problem:
            return False, f"Ollama health check not run: {problem}"
        try:
            resp = self._session.get(f"{self.base_url}/api/tags", timeout=timeout)
            resp.raise_for_status()
        except requests.exceptions.TooManyRedirects as exc:
            return False, f"No Ollama server at {self.base_url}: {_redirect_note(exc)}"
        except requests.exceptions.RequestException as exc:
            return False, f"Ollama server unreachable at {self.base_url}: {exc}"
        try:
            # ``"models": null`` is what some Ollama versions send when nothing
            # is installed: that is an empty list, not an unreadable one.
            try:
                data = resp.json()
            except (ValueError, RecursionError):
                # ``generate`` cannot use a server that answers like this, so
                # do not report it healthy. The body is not quoted.
                return False, (
                    f"No Ollama server at {self.base_url}: the server answered with a body "
                    "that is not JSON (is something other than Ollama listening on this address?)"
                )
            models = data.get("models") or []
            if not isinstance(models, list):
                raise ValueError("'models' is not a list")
            names = {
                m["name"] for m in models if isinstance(m, dict) and isinstance(m.get("name"), str)
            }
        except (ValueError, AttributeError):
            # JSON, but not a readable model list: don't claim the model is missing.
            return True, f"Ollama server reachable at {self.base_url} (model list unreadable)"
        wanted = self.model_name
        if wanted in names or (":" not in wanted and f"{wanted}:latest" in names):
            return True, f"Ollama server reachable at {self.base_url}; model {wanted!r} installed"
        return False, (
            f"Ollama server reachable at {self.base_url} but model {wanted!r} is not installed "
            f"(installed: {', '.join(sorted(n for n in names if n)) or 'none'})"
        )
