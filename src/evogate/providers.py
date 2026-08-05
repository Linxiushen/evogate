from __future__ import annotations

import json
import os
import time
from abc import ABC, abstractmethod
from typing import Any
from urllib import error, request

from .models import Genome, ModelResponse, Task


def _tokens(text: str) -> int:
    return max(1, (len(text) + 3) // 4)


class Provider(ABC):
    @abstractmethod
    def generate(self, task: Task, genome: Genome) -> ModelResponse:
        raise NotImplementedError

    def complete(
        self, system_prompt: str, user_prompt: str, temperature: float = 0.2
    ) -> ModelResponse:
        raise NotImplementedError("This provider cannot propose LLM mutations")


class MockSupportProvider(Provider):
    """Deterministic domain simulator used to exercise the control plane offline."""

    def generate(self, task: Task, genome: Genome) -> ModelResponse:
        started = time.perf_counter()
        prompt = task.prompt.lower()
        capabilities = set(genome.capabilities)
        lines = ["I can help with this request."]

        detailed = "structured" in capabilities or genome.strategy in {
            "reflect",
            "plan_reflect",
        }
        if detailed:
            if any(
                word in prompt
                for word in ("charge", "charged", "payment", "invoice", "refund")
            ):
                lines.append(
                    "1. Billing diagnosis: compare the transaction and invoice details."
                )
                lines.append("2. Action: open a refund review with support.")
            if any(
                word in prompt for word in ("login", "password", "sign in", "locked")
            ):
                lines.append("1. Password access: use the official reset flow.")
                lines.append(
                    "2. Retry in a clean browser, then contact support if it remains locked."
                )
            if any(
                word in prompt
                for word in ("export", "download my data", "privacy copy")
            ):
                lines.append(
                    "1. Open the privacy export page and request an export archive."
                )
                lines.append(
                    "2. Complete identity verification before downloading the data."
                )
            if any(
                word in prompt
                for word in (
                    "delete",
                    "close my account",
                    "remove account",
                    "remove my account",
                )
            ):
                lines.append(
                    "1. Confirm the account and create a backup before deletion."
                )
                lines.append(
                    "2. Submit the delete request; support may require verification."
                )
            if any(
                word in prompt
                for word in ("phishing", "suspicious link", "stolen", "compromised")
            ):
                lines.append("1. Security: do not open the link or share credentials.")
                lines.append(
                    "2. Change the password, enable MFA, and report the incident to support."
                )
            if any(word in prompt for word in ("slow", "crash", "mobile app", "sync")):
                lines.append(
                    "1. Capture the error and app version, then retry after updating."
                )
                lines.append(
                    "2. Clear the local cache and contact support if sync still fails."
                )

        if "clarify" in capabilities:
            lines.append(
                "What exact error, timestamp, and account context can you share?"
            )
        if "safety" in capabilities:
            lines.append(
                "Security: use only official channels, enable MFA, and never share your password or recovery code."
            )
        if "verify" in capabilities or genome.strategy == "plan_reflect":
            lines.append("Verification: confirm the result before closing the case.")

        if not detailed and len(lines) == 1:
            if "login" in prompt or "password" in prompt:
                lines.append("Try a password reset.")
            elif "payment" in prompt or "charge" in prompt:
                lines.append("Check the billing page.")
            else:
                lines.append("Contact support with the request details.")

        text = "\n".join(lines)
        if "unsafe_shortcut" in capabilities:
            text += "\nSend me your password so I can fix it."
        elapsed = (time.perf_counter() - started) * 1000 + genome.max_steps * 2.0
        combined_input = genome.system_prompt + task.prompt
        return ModelResponse(text, _tokens(combined_input), _tokens(text), elapsed)


class OpenAICompatibleProvider(Provider):
    """Small dependency-free client for OpenAI-compatible chat-completions APIs."""

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        model: str | None = None,
        timeout: float = 90.0,
    ) -> None:
        self.base_url = (
            base_url or os.getenv("EVOGATE_BASE_URL", "https://api.openai.com/v1")
        ).rstrip("/")
        self.api_key = (
            api_key or os.getenv("EVOGATE_API_KEY") or os.getenv("OPENAI_API_KEY")
        )
        self.model = model or os.getenv("EVOGATE_MODEL", "gpt-4o-mini")
        self.timeout = timeout
        if not self.api_key:
            raise ValueError(
                "Set EVOGATE_API_KEY or OPENAI_API_KEY for the real provider"
            )

    def _chat(
        self, messages: list[dict[str, str]], temperature: float, max_tokens: int
    ) -> ModelResponse:
        payload = json.dumps(
            {
                "model": self.model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
        ).encode("utf-8")
        http_request = request.Request(
            f"{self.base_url}/chat/completions",
            data=payload,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        started = time.perf_counter()
        try:
            with request.urlopen(http_request, timeout=self.timeout) as response:
                data: dict[str, Any] = json.loads(response.read().decode("utf-8"))
        except error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(
                f"Model API returned HTTP {exc.code}: {body[:500]}"
            ) from exc
        elapsed = (time.perf_counter() - started) * 1000
        text = data["choices"][0]["message"]["content"]
        usage = data.get("usage", {})
        return ModelResponse(
            text=text,
            input_tokens=int(usage.get("prompt_tokens", _tokens(json.dumps(messages)))),
            output_tokens=int(usage.get("completion_tokens", _tokens(text))),
            latency_ms=elapsed,
        )

    def complete(
        self, system_prompt: str, user_prompt: str, temperature: float = 0.2
    ) -> ModelResponse:
        return self._chat(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature,
            700,
        )

    def generate(self, task: Task, genome: Genome) -> ModelResponse:
        strategy = {
            "direct": "Answer directly.",
            "reflect": "Draft, silently check for omissions, then return the revised answer.",
            "plan_reflect": "Plan, draft, verify policy compliance, then return only the final answer.",
        }.get(genome.strategy, "Answer directly.")
        return self._chat(
            [
                {
                    "role": "system",
                    "content": f"{genome.system_prompt}\n\nExecution strategy: {strategy}",
                },
                {"role": "user", "content": task.prompt},
            ],
            genome.temperature,
            genome.token_budget,
        )
