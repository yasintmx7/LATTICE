"""Small official-API adapters. Transport never decides entitlement, tools or budgets."""

import json
import math
import re
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import ROUND_CEILING, Decimal, InvalidOperation
from email.utils import parsedate_to_datetime
from urllib.parse import quote

import httpx

from .schemas import Generation, ModelInfo, StreamDelta, ToolCall, Usage


@dataclass(frozen=True)
class ProviderSpec:
    id: str
    name: str
    origin: str
    wire: str = "openai"
    cost_status: str = "unknown"
    limitation: str = "Account and model eligibility require verification"


SPECS = {
    s.id: s
    for s in [
        ProviderSpec(
            "gemini",
            "Google Gemini",
            "https://generativelanguage.googleapis.com/v1beta",
            "gemini",
            "free_candidates",
            "Free tier may use submitted content; review region and data policy",
        ),
        ProviderSpec("groq", "Groq", "https://api.groq.com/openai/v1", cost_status="free_candidates"),
        ProviderSpec(
            "nvidia",
            "NVIDIA hosted NIM",
            "https://integrate.api.nvidia.com/v1",
            cost_status="development_only",
            limitation="Hosted free prototyping is not free production entitlement",
        ),
        ProviderSpec(
            "openrouter",
            "OpenRouter",
            "https://openrouter.ai/api/v1",
            cost_status="free_candidates",
            limitation="Exact :free model and zero-priced downstream route required",
        ),
        ProviderSpec(
            "cerebras",
            "Cerebras",
            "https://api.cerebras.ai/v1",
            cost_status="trial",
            limitation="Payment-method-verified $5/30-day trial; excluded from recurring-free routing",
        ),
        ProviderSpec(
            "github",
            "GitHub Models",
            "",
            "retired",
            "unavailable",
            "Retired July 30, 2026; no catalog or inference endpoint",
        ),
        ProviderSpec(
            "huggingface",
            "Hugging Face",
            "https://router.huggingface.co/v1",
            cost_status="paid",
            limitation="Free accounts have no included Inference Providers credits",
        ),
        ProviderSpec(
            "cloudflare",
            "Cloudflare Workers AI",
            "https://api.cloudflare.com/client/v4",
            "cloudflare",
            "free_candidates",
            "Workers Free hard stop required; paid/prepaid-only models excluded",
        ),
        ProviderSpec(
            "mistral",
            "Mistral AI",
            "https://api.mistral.ai/v1",
            cost_status="paid",
            limitation="Free Studio mode does not include API inference",
        ),
        ProviderSpec(
            "deepseek",
            "DeepSeek official",
            "https://api.deepseek.com",
            cost_status="paid",
            limitation="Official API is paid; never a zero-cost fallback",
        ),
    ]
}


class ProviderFailure(Exception):
    def __init__(self, category: str, *, retryable=False, retry_after=0):
        super().__init__(category)  # Never include provider body, key, URL query or user content.
        self.category, self.retryable, self.retry_after = category, retryable, retry_after


def retry_seconds(value):
    try:
        return max(0, min(3600, int(value)))
    except (ValueError, TypeError):
        try:
            return max(0, min(3600, int((parsedate_to_datetime(value) - datetime.now(UTC)).total_seconds())))
        except (ValueError, TypeError, OverflowError):
            return 0


def check_status(response, payload=None):
    code = response.status_code
    if 200 <= code < 300:
        return
    category = {
        401: "authentication",
        403: "permission",
        402: "billing_required",
        404: "model_unavailable",
        429: "rate_limit",
        408: "timeout",
    }.get(code, "service_failure" if code >= 500 else "invalid_request")
    error = payload.get("error") if isinstance(payload, dict) else None
    if (
        code in {400, 422}
        and isinstance(error, dict)
        and error.get("code")
        in {
            "unsupported_parameter",
            "unsupported_response_format",
            "unsupported_capability",
            "unsupported_model",
        }
    ):
        category = "unsupported_capability"
    raise ProviderFailure(
        category,
        retryable=category
        in {"rate_limit", "timeout", "service_failure", "model_unavailable", "unsupported_capability"},
        retry_after=retry_seconds(response.headers.get("retry-after")),
    )


def parse_usage(value):
    if not isinstance(value, dict) or not value:
        return Usage()

    def number(*keys):
        for key in keys:
            n = value.get(key)
            if isinstance(n, int) and not isinstance(n, bool) and n >= 0:
                return n
        return None

    cost = None
    if value.get("cost") is not None:
        try:
            dollars = Decimal(str(value["cost"]))
            if not dollars.is_finite() or dollars < 0 or dollars > 1000000:
                raise ValueError()
            cost = int((dollars * 1000000).to_integral_value(rounding=ROUND_CEILING))
        except (InvalidOperation, ValueError, OverflowError) as exc:
            raise ProviderFailure("invalid_usage", retryable=True) from exc
    result = Usage(
        input_tokens=number("prompt_tokens", "input_tokens", "promptTokenCount"),
        output_tokens=number("completion_tokens", "output_tokens", "candidatesTokenCount"),
        total_tokens=number("total_tokens", "totalTokenCount"),
        reasoning_tokens=number("thoughtsTokenCount")
        or (value.get("completion_tokens_details") or {}).get("reasoning_tokens"),
        reported_cost_microusd=cost,
        source="reported",
    )
    if all(
        getattr(result, k) is None
        for k in (
            "input_tokens",
            "output_tokens",
            "total_tokens",
            "reasoning_tokens",
            "reported_cost_microusd",
        )
    ):
        return Usage()
    return result


def family(name):
    return next(
        (f for f in ("deepseek", "gemini", "qwen", "llama", "mistral", "gemma") if f in name.lower()), None
    )


async def sse_objects(response):
    buffer = b""
    fields = []
    total = 0
    async for chunk in response.aiter_bytes():
        total += len(chunk)
        if total > 1024 * 1024:
            raise ProviderFailure("response_limit")
        buffer += chunk
        if len(buffer) > 65536:
            raise ProviderFailure("stream_event_limit")
        while b"\n" in buffer:
            line, buffer = buffer.split(b"\n", 1)
            line = line.rstrip(b"\r")
            if line.startswith(b"data:"):
                fields.append(line[5:].lstrip(b" "))
                if sum(map(len, fields)) > 65536:
                    raise ProviderFailure("stream_event_limit")
            elif not line and fields:
                raw = b"\n".join(fields)
                fields = []
                if raw == b"[DONE]":
                    yield {"_lattice_done": True}
                    return
                value = json.loads(raw)
                if not isinstance(value, dict):
                    raise ProviderFailure("invalid_response", retryable=True)
                yield value
    if buffer or fields:
        raise ProviderFailure("incomplete_stream", retryable=True)


class Adapter:
    def __init__(self, provider: str, api_key: str, account_id: str | None = None, *, transport=None):
        self.spec = SPECS[provider]
        self.key, self.account_id, self.transport = api_key, account_id, transport
        if provider == "cloudflare" and not re.fullmatch(r"[a-f0-9]{32}", account_id or ""):
            raise ProviderFailure("account_id_required")
        if self.spec.wire == "retired":
            raise ProviderFailure("provider_retired")

    def client(self):
        headers = (
            {"x-goog-api-key": self.key}
            if self.spec.wire == "gemini"
            else {"Authorization": "Bearer " + self.key}
        )
        return httpx.AsyncClient(
            headers=headers,
            timeout=httpx.Timeout(20, connect=5),
            follow_redirects=False,
            trust_env=False,
            transport=self.transport,
        )

    async def json_request(self, method, path, *, body=None, params=None):
        async with self.client() as client:
            try:
                async with client.stream(
                    method, self.spec.origin + path, json=body, params=params
                ) as response:
                    content = bytearray()
                    async for chunk in response.aiter_bytes():
                        content.extend(chunk)
                        if len(content) > 2 * 1024 * 1024:
                            raise ProviderFailure("response_limit")
            except httpx.TimeoutException as exc:
                raise ProviderFailure("timeout", retryable=True) from exc
            except httpx.HTTPError as exc:
                raise ProviderFailure("network", retryable=True) from exc
        try:
            value = json.loads(content)
            if not isinstance(value, dict):
                raise ValueError()
            check_status(response, value)
            return value
        except (ValueError, RecursionError) as exc:
            check_status(response)
            raise ProviderFailure("invalid_response", retryable=True) from exc

    async def discover(self) -> list[ModelInfo]:
        wire = self.spec.wire
        models = []
        page = None
        for _ in range(5):
            if wire == "gemini":
                payload = await self.json_request(
                    "GET", "/models", params={"pageSize": 100, **({"pageToken": page} if page else {})}
                )
                rows = payload.get("models", [])
            elif wire == "cloudflare":
                payload = await self.json_request(
                    "GET",
                    f"/accounts/{self.account_id}/ai/models/search",
                    params={"per_page": 100, "page": (page or 1)},
                )
                rows = payload.get("result", [])
            else:
                payload = await self.json_request("GET", "/models")
                rows = payload.get("data", [])
            if not isinstance(rows, list):
                raise ProviderFailure("invalid_response")
            for row in rows[:500]:
                if not isinstance(row, dict):
                    continue
                identifier = row.get("name") if wire in {"gemini", "cloudflare"} else row.get("id")
                if not isinstance(identifier, str) or not identifier or len(identifier) > 200:
                    continue
                caps = {}
                if wire == "gemini":
                    methods = row.get("supportedGenerationMethods", [])
                    caps = {"text": "generateContent" in methods, "embeddings": "embedContent" in methods}
                if wire == "cloudflare":
                    task = (row.get("task") or {}).get("name", "").lower()
                    caps = (
                        {"embeddings": True}
                        if "embedding" in task
                        else {"text": True}
                        if task == "text generation"
                        else {}
                    )
                params = row.get("supported_parameters")
                if isinstance(params, list):
                    caps.update(
                        {
                            "tools": "tools" in params,
                            "structured_output": "response_format" in params,
                            "reasoning": "reasoning" in params,
                        }
                    )
                model = ModelInfo(
                    id=identifier,
                    provider=self.spec.id,
                    display_name=str(row.get("displayName") or row.get("name") or identifier)[:200],
                    family=family(identifier),
                    context_window=self.positive(
                        row.get("inputTokenLimit") or row.get("context_length") or row.get("context_window")
                    ),
                    max_output_tokens=self.positive(
                        row.get("outputTokenLimit")
                        or (row.get("top_provider") or {}).get("max_completion_tokens")
                    ),
                    capabilities=caps,
                    pricing={
                        k: str(v) if v is not None else None
                        for k, v in (row.get("pricing") or {}).items()
                        if k
                        in {
                            "prompt",
                            "completion",
                            "request",
                            "image",
                            "input_cache_read",
                            "input_cache_write",
                        }
                    },
                )
                models.append(model)
            if wire == "gemini":
                page = payload.get("nextPageToken")
                if not page:
                    break
            elif wire == "cloudflare":
                info = payload.get("result_info") or {}
                if (page or 1) >= info.get("total_pages", 1):
                    break
                page = (page or 1) + 1
            else:
                break
        return models[:500]

    @staticmethod
    def positive(value):
        return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else None

    async def health(self):
        models = await self.discover()
        return {
            "authentication": "verified",
            "inference": "untested",
            "models": len(models),
            "quota_remaining": None,
        }

    def generation_request(self, model, messages, max_output, *, structured=False, stream=False, tools=None):
        wire = self.spec.wire
        if wire == "gemini":
            name = quote(model.removeprefix("models/"), safe="")
            contents = []
            for message in messages:
                if message["role"] == "system":
                    continue
                content = message["content"]
                parts = [{"text": content}] if isinstance(content, str) else content
                contents.append({"role": "user" if message["role"] == "user" else "model", "parts": parts})
            body = {
                "contents": contents,
                "systemInstruction": {
                    "parts": [{"text": "\n".join(m["content"] for m in messages if m["role"] == "system")}]
                },
                "generationConfig": {"maxOutputTokens": max_output},
            }
            if structured:
                body["generationConfig"]["responseMimeType"] = "application/json"
            if tools:
                body["tools"] = [
                    {
                        "functionDeclarations": [
                            {
                                "name": t["function"]["name"],
                                "description": t["function"]["description"],
                                "parameters": t["function"]["parameters"],
                            }
                            for t in tools
                        ]
                    }
                ]
            return f"/models/{name}:{'streamGenerateContent?alt=sse' if stream else 'generateContent'}", body
        body = {"messages": messages, "max_tokens": max_output, "stream": stream}
        if structured:
            body["response_format"] = {"type": "json_object"}
        if tools:
            body["tools"] = tools
        if wire == "cloudflare":
            return f"/accounts/{self.account_id}/ai/run/{quote(model, safe='/@')}", body
        body["model"] = model
        if self.spec.id == "openrouter":
            body["provider"] = {
                "allow_fallbacks": False,
                "require_parameters": True,
                "data_collection": "deny",
                "zdr": True,
                "max_price": {"prompt": 0, "completion": 0, "request": 0, "image": 0},
            }
        return "/chat/completions", body

    def normalize(self, model, value):
        wire = self.spec.wire
        tools = []
        finish = None
        if wire == "gemini":
            candidates = value.get("candidates") or []
            if not candidates:
                raise ProviderFailure("empty_response", retryable=True)
            parts = (candidates[0].get("content") or {}).get("parts", [])
            content = "".join(p.get("text", "") for p in parts if not p.get("thought"))
            for index, p in enumerate(parts):
                if p.get("functionCall"):
                    call = p["functionCall"]
                    tools.append(
                        ToolCall(id=f"call-{index}", name=call["name"], arguments=call.get("args", {}))
                    )
            usage = parse_usage(value.get("usageMetadata"))
            finish = candidates[0].get("finishReason")
        elif wire == "cloudflare":
            result = value.get("result", value)
            if value.get("success") is False:
                raise ProviderFailure("service_failure", retryable=True)
            content = result.get("response", "")
            usage = parse_usage(result.get("usage"))
        else:
            choices = value.get("choices") or []
            if not choices:
                raise ProviderFailure("empty_response", retryable=True)
            message = choices[0].get("message") or {}
            content = message.get("content") or ""
            finish = choices[0].get("finish_reason")
            for call in message.get("tool_calls") or []:
                function = call["function"]
                arguments = json.loads(function.get("arguments") or "{}")
                tools.append(ToolCall(id=call["id"], name=function["name"], arguments=arguments))
            usage = parse_usage(value.get("usage") or (value.get("x_groq") or {}).get("usage"))
        if finish in {"length", "MAX_TOKENS", "SAFETY", "RECITATION", "content_filter"}:
            raise ProviderFailure("incomplete_output", retryable=True)
        return Generation(
            provider=self.spec.id, model=model, text=content, tools=tools, usage=usage, finish_reason=finish
        )

    async def generate(self, model, messages, max_output, *, structured=False, tools=None):
        path, body = self.generation_request(model, messages, max_output, structured=structured, tools=tools)
        value = await self.json_request("POST", path, body=body)
        try:
            return self.normalize(model, value)
        except (ValueError, KeyError, TypeError) as exc:
            raise ProviderFailure("invalid_response", retryable=True) from exc

    async def stream(self, model, messages, max_output, *, structured=False) -> AsyncIterator[StreamDelta]:
        path, body = self.generation_request(model, messages, max_output, structured=structured, stream=True)
        completed = False
        async with self.client() as client:
            try:
                async with client.stream("POST", self.spec.origin + path, json=body) as response:
                    if not response.is_success:
                        raw = bytearray()
                        async for part in response.aiter_bytes():
                            raw.extend(part)
                            if len(raw) > 65536:
                                raise ProviderFailure("response_limit")
                        try:
                            error_payload = json.loads(raw)
                        except ValueError:
                            error_payload = None
                        check_status(response, error_payload)
                    async for value in sse_objects(response):
                        if value.get("_lattice_done"):
                            completed = True
                            break
                        if value.get("error"):
                            raise ProviderFailure("stream_error", retryable=True)
                        if self.spec.wire == "gemini":
                            choices = value.get("candidates") or [{}]
                            delta = "".join(
                                p.get("text", "")
                                for p in (choices[0].get("content") or {}).get("parts", [])
                                if not p.get("thought")
                            )
                            usage = parse_usage(value.get("usageMetadata"))
                            finish = choices[0].get("finishReason")
                        elif self.spec.wire == "cloudflare":
                            delta = value.get("response", "")
                            usage = parse_usage(value.get("usage"))
                            finish = None
                        else:
                            choices = value.get("choices") or [{}]
                            delta = (choices[0].get("delta") or {}).get("content") or ""
                            usage = parse_usage(
                                value.get("usage") or (value.get("x_groq") or {}).get("usage")
                            )
                            finish = choices[0].get("finish_reason")
                        if finish in {"length", "MAX_TOKENS", "SAFETY", "content_filter"}:
                            raise ProviderFailure("incomplete_output", retryable=True)
                        completed = (
                            completed or finish in {"stop", "STOP", "tool_calls"} or value.get("done") is True
                        )
                        if not isinstance(delta, str):
                            raise ProviderFailure("invalid_response", retryable=True)
                        yield StreamDelta(text=delta, usage=usage if usage.source == "reported" else None)
                    if not completed:
                        raise ProviderFailure("incomplete_stream", retryable=True)
            except httpx.TimeoutException as exc:
                raise ProviderFailure("timeout", retryable=True) from exc
            except httpx.HTTPError as exc:
                raise ProviderFailure("network", retryable=True) from exc
            except (ValueError, KeyError, TypeError) as exc:
                raise ProviderFailure("invalid_response", retryable=True) from exc

    async def embed(self, model, text):
        if self.spec.wire == "gemini":
            path = f"/models/{quote(model.removeprefix('models/'), safe='')}:embedContent"
            value = await self.json_request(
                "POST", path, body={"model": model, "content": {"parts": [{"text": text}]}}
            )
            vectors = [value.get("embedding", {}).get("values", [])]
        elif self.spec.wire == "cloudflare":
            value = await self.json_request(
                "POST", f"/accounts/{self.account_id}/ai/run/{quote(model, safe='/@')}", body={"text": [text]}
            )
            vectors = (value.get("result") or {}).get("data", [])
        else:
            value = await self.json_request("POST", "/embeddings", body={"model": model, "input": [text]})
            vectors = [r["embedding"] for r in value.get("data", [])]
        if (
            len(vectors) != 1
            or not 1 <= len(vectors[0]) <= 8192
            or any(not isinstance(n, (int, float)) or not math.isfinite(n) for n in vectors[0])
        ):
            raise ProviderFailure("invalid_embedding")
        return Generation(
            provider=self.spec.id,
            model=model,
            embeddings=vectors,
            usage=parse_usage(value.get("usage") or value.get("usageMetadata")),
        )
