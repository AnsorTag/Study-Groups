import json
import os
import re
from typing import Annotated

import httpx
from pydantic import BaseModel, Field, StrictInt, StringConstraints


class Activity(BaseModel):
    activity: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
    minutes: StrictInt = Field(gt=0)


class Agenda(BaseModel):
    activities: list[Activity] = Field(min_length=1, max_length=30)

    def editable_text(self) -> str:
        return "\n".join(f"{step.minutes} min — {step.activity}" for step in self.activities)


class GeminiClient:
    def __init__(self, key: str, model: str, transport: httpx.BaseTransport | None = None):
        self.key = key
        self.model = model
        self.transport = transport

    def generate(self, course: str, topic: str, duration: int) -> str:
        if not self.key or not re.fullmatch(r"[a-zA-Z0-9._-]+", self.model):
            raise ValueError("Agenda provider unavailable")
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
            return response.json()["candidates"][0]["content"]["parts"][0]["text"]


def suggest(client: GeminiClient, course: str, topic: str, duration: int) -> tuple[Agenda, bool]:
    if duration <= 0:
        raise ValueError("Duration must be positive")
    try:
        agenda = Agenda.model_validate_json(client.generate(course, topic, duration))
        if sum(step.minutes for step in agenda.activities) == duration:
            return agenda, False
    except (httpx.HTTPError, TimeoutError, ValueError, LookupError, TypeError):
        pass
    fallback = Agenda(activities=[Activity(activity="Review and practice the topic", minutes=duration)])
    return fallback, True


def configured_client() -> GeminiClient:
    return GeminiClient(os.getenv("GEMINI_API_KEY", ""), os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"))
