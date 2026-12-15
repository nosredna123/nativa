"""OpenRouter sync and batch transport.

No request is made unless classify execution is explicitly invoked with an API key.
"""

import json
import os
import urllib.error
import urllib.request
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

BASE_URL = "https://openrouter.ai/api/v1"
Transport = Callable[[str, str, dict | None], dict]


class OpenRouterError(RuntimeError):
    pass


@dataclass(frozen=True)
class Completion:
    document: dict
    provider: str | None
    usage: dict
    cost_usd: float | None
    generation_id: str | None
    metadata: dict | None = None
    latency_ms: float | None = None
    raw_response: dict | None = None


def _http_transport(api_key: str) -> Transport:
    def transport(method: str, path: str, payload: dict | None) -> dict:
        request = urllib.request.Request(
            BASE_URL + path,
            method=method,
            data=json.dumps(payload).encode() if payload is not None else None,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://github.com/nosredna123/nativa",
                "X-Title": "NATIVA",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=300) as response:
                return json.loads(response.read().decode())
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode(errors="ignore")[:1000]
            raise OpenRouterError(f"OpenRouter HTTP {exc.code}: {detail}") from exc
        except OSError as exc:
            raise OpenRouterError(str(exc)) from exc

    return transport


def provider_safe_schema(value):
    """Return a conservative structured-output schema for provider routing.

    Some OpenRouter providers reject conditional JSON Schema keywords even when
    structured outputs are listed. NATIVA keeps the full schema for local
    validation and sends only widely supported constraints to providers.
    """
    if isinstance(value, list):
        return [provider_safe_schema(item) for item in value]
    if not isinstance(value, dict):
        return value
    unsupported = {
        "$schema", "$id", "title", "allOf", "anyOf", "oneOf", "not",
        "if", "then", "else", "pattern", "uniqueItems", "minLength",
        "maxLength", "minItems", "maxItems", "format",
    }
    result = {}
    for key, item in value.items():
        if key in unsupported:
            continue
        if key == "const":
            result["enum"] = [item]
        else:
            result[key] = provider_safe_schema(item)
    if result.get("type") == "object" and isinstance(result.get("properties"), dict):
        # OpenAI strict structured outputs require every property to be listed.
        result["required"] = list(result["properties"])
        result["additionalProperties"] = False
    return result


def _schema(name: str) -> dict:
    path = Path(__file__).resolve().parents[2] / "schemas" / name
    schema = json.loads(path.read_text(encoding="utf-8"))
    return provider_safe_schema(schema)


OFFICIAL_PROVIDERS = {
    "moonshotai": "moonshotai",
    "anthropic": "anthropic",
    "openai": "openai",
}


def provider_routing(model: str, panel=None) -> dict:
    """Pin approved model families to official providers with a price guard."""
    family = model.removesuffix(":batch").split("/", 1)[0]
    provider = OFFICIAL_PROVIDERS.get(family)
    overrides = getattr(panel, "provider_overrides", {}) or {}
    provider = overrides.get(model, overrides.get(f"{family}:batch" if model.endswith(":batch") else family, provider))
    routing = {
        "require_parameters": True,
        "allow_fallbacks": bool(getattr(panel, "allow_provider_fallbacks", False)),
        "max_price": {
            "prompt": float(getattr(panel, "provider_max_price_prompt", 2.5)),
            "completion": float(getattr(panel, "provider_max_price_completion", 12.5)),
        },
    }
    if provider:
        routing["only"] = [provider]
    return routing


def request_body(model: str, messages: list[dict], schema_name: str, temperature: float, panel=None, schema: dict | None = None) -> dict:
    body = {
        "model": model,
        "messages": messages,
        "max_tokens": int(getattr(panel, "max_tokens", 12000)),
        "reasoning": {"effort": getattr(panel, "reasoning_effort", "medium"), "exclude": True},
        "provider": provider_routing(model, panel),
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": schema_name.removesuffix(".schema.json").replace("-", "_"),
                "strict": True,
                "schema": provider_safe_schema(schema) if schema is not None else _schema(schema_name),
            },
        },
    }
    # Anthropic and OpenAI official endpoints do not list temperature support;
    # require_parameters would otherwise reject every routed endpoint.
    if model.removesuffix(":batch").split("/", 1)[0] not in {"anthropic", "openai"}:
        body["temperature"] = temperature
    return body


def parse_completion(response: dict) -> Completion:
    try:
        content = response["choices"][0]["message"]["content"]
        document = json.loads(content)
    except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
        raise OpenRouterError("model response did not contain valid JSON content") from exc
    usage = response.get("usage") or {}
    choice = (response.get("choices") or [{}])[0]
    message = choice.get("message") or {}
    metadata = {
        "response_id": response.get("id"),
        "response_model": response.get("model"),
        "provider": response.get("provider"),
        "created": response.get("created"),
        "object": response.get("object"),
        "finish_reason": choice.get("finish_reason"),
        "native_finish_reason": choice.get("native_finish_reason"),
        "message_role": message.get("role"),
        "content_chars": len(message.get("content") or ""),
        "usage": usage,
        "error": response.get("error"),
    }
    return Completion(
        document=document,
        provider=response.get("provider"),
        usage=usage,
        cost_usd=usage.get("cost"),
        generation_id=response.get("id"),
        metadata=metadata,
        raw_response=response,
    )


class OpenRouterClient:
    def __init__(self, api_key: str | None = None, transport: Transport | None = None):
        if transport is None:
            api_key = api_key or os.environ.get("OPENROUTER_API_KEY")
            if not api_key:
                raise OpenRouterError("OPENROUTER_API_KEY is required for judge execution")
            transport = _http_transport(api_key)
        self.transport = transport

    def sync(self, body: dict) -> Completion:
        started = time.perf_counter()
        completion = parse_completion(self.transport("POST", "/chat/completions", body))
        return Completion(
            completion.document, completion.provider, completion.usage,
            completion.cost_usd, completion.generation_id, completion.metadata,
            round((time.perf_counter() - started) * 1000, 3), completion.raw_response,
        )

    def submit_batch(self, model: str, custom_id: str, body: dict) -> str:
        if not model.endswith(":batch"):
            raise OpenRouterError("batch execution requires a :batch model variant")
        body = dict(body)
        body["provider"] = {
            key: value for key, value in body.get("provider", {}).items()
            if key in {"only", "order", "allow_fallbacks"}
        }
        # Field order matters: endpoint/model/provider precede requests.
        payload: dict[str, Any] = {
            "endpoint": "/v1/chat/completions",
            "model": model,
            # Batch provider object accepts routing selection, not sync-only
            # require_parameters/max_price guards.
            "provider": {
                key: value for key, value in body.get("provider", {}).items()
                if key in {"only", "order", "allow_fallbacks"}
            },
            "requests": [{"custom_id": custom_id[:64], "body": body}],
        }
        response = self.transport("POST", "/batches", payload)
        batch_id = response.get("id")
        if not batch_id:
            raise OpenRouterError("batch submission did not return an id")
        return str(batch_id)

    def poll_batch(self, batch_id: str, custom_id: str) -> Completion | None:
        started = time.perf_counter()
        response = self.transport("GET", f"/batches/{batch_id}", None)
        status = response.get("status")
        if status in {"pending", "in_progress", "processing", "validating", "finalizing"}:
            return None
        if status != "completed":
            raise OpenRouterError(f"batch {batch_id} ended with status {status}")
        for result in response.get("results") or []:
            if result.get("custom_id") != custom_id[:64]:
                continue
            if result.get("error"):
                raise OpenRouterError(f"batch request failed: {result['error']}")
            body = (result.get("response") or {}).get("body") or result.get("response")
            if not body:
                raise OpenRouterError("batch result had no response body")
            completion = parse_completion(body)
            metadata = dict(completion.metadata or {})
            metadata.update({
                "batch_id": batch_id,
                "batch_status": status,
                "batch_custom_id": result.get("custom_id"),
                "batch_result_error": result.get("error"),
            })
            return Completion(
                completion.document, completion.provider, completion.usage,
                completion.cost_usd, completion.generation_id, metadata,
                round((time.perf_counter() - started) * 1000, 3), completion.raw_response,
            )
        raise OpenRouterError("batch result custom_id not found")
