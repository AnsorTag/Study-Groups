import json
import logging
import os
import re
from typing import Annotated

import httpx
from pydantic import BaseModel, Field, StrictInt, StringConstraints


logger = logging.getLogger(__name__)


class ConfigurationError(ValueError):
    pass


class Activity(BaseModel):
    activity: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
    minutes: StrictInt = Field(gt=0)


class Agenda(BaseModel):
    activities: list[Activity] = Field(min_length=1, max_length=30)

    def editable_text(self) -> str:
        return "\n".join(f"{step.minutes} min — {step.activity}" for step in self.activities)


class GeminiClient:
    def __init__(self, key: str, model: str, transport: httpx.BaseTransport | None = None):
        self.key = key.strip()
        self.model = model.strip().removeprefix("models/")
        self.transport = transport

    def generate(self, course: str, topic: str, duration: int) -> str:
        if not self.key or not re.fullmatch(r"[a-zA-Z0-9._-]+", self.model):
            raise ConfigurationError("Agenda provider unavailable")
        prompt = (
            'Return JSON {"activities":[{"activity":"...", "minutes":1}]} '
            'with positive integer minutes totaling the requested duration. Study details: '
            + json.dumps({"course": course, "topic": topic, "duration": duration})
        )
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        with httpx.Client(timeout=8, transport=self.transport) as client:
            response = client.post(url, headers={"x-goog-api-key": self.key}, json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"responseMimeType": "application/json"},
            })
            response.raise_for_status()
            candidate = response.json()["candidates"][0]
            if candidate.get("finishReason", "STOP") != "STOP":
                raise ValueError("Incomplete agenda")
            parts = candidate["content"]["parts"]
            return "".join(part["text"] for part in parts if not part.get("thought"))


def suggest(client: GeminiClient, course: str, topic: str, duration: int) -> tuple[Agenda, bool]:
    if duration <= 0:
        raise ValueError("Duration must be positive")
    try:
        agenda = Agenda.model_validate_json(client.generate(course, topic, duration))
        if sum(step.minutes for step in agenda.activities) == duration:
            return agenda, False
        reason = "invalid duration total"
    except ConfigurationError:
        reason = "missing key or invalid model configuration"
    except httpx.HTTPStatusError as exc:
        reason = f"provider HTTP {exc.response.status_code}"
    except (TimeoutError, httpx.TimeoutException):
        reason = "timeout"
    except httpx.HTTPError:
        reason = "network error"
    except (ValueError, LookupError, TypeError, AttributeError):
        reason = "invalid provider response"
    logger.warning("Agenda fallback: %s", reason)
    fallback = Agenda(activities=[Activity(activity="Review and practice the topic", minutes=duration)])
    return fallback, True


def configured_client() -> GeminiClient:
    return GeminiClient(os.getenv("GEMINI_API_KEY", ""), os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"))
