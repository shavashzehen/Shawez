from __future__ import annotations

import os
from dataclasses import dataclass

from nova.memory import add_log

try:
    import google.generativeai as genai
except Exception:  # pragma: no cover
    genai = None


@dataclass
class GeminiConfig:
    api_key: str | None
    model: str


class GeminiClient:
    def __init__(self) -> None:
        self.config = GeminiConfig(
            api_key=os.getenv("GEMINI_API_KEY"),
            model=os.getenv("GEMINI_MODEL", "gemini-1.5-flash"),
        )
        self.enabled = bool(self.config.api_key and genai)

        if self.enabled:
            genai.configure(api_key=self.config.api_key)
            self.model = genai.GenerativeModel(self.config.model)
        else:
            self.model = None

    def generate(self, prompt: str) -> str:
        if not self.enabled or not self.model:
            raise RuntimeError("Gemini not configured")

        response = self.model.generate_content(prompt)
        text = getattr(response, "text", "").strip()
        if not text:
            text = "I couldn't generate a response right now."
        add_log("info", "Gemini response generated")
        return text
