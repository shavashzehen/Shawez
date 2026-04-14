from __future__ import annotations

from nova.gemini_client import GeminiClient
from nova.memory import add_memory

SYSTEM_STYLE = (
    "You are NOVA, a smart friendly female AI assistant. "
    "Keep responses concise, practical, and slightly witty."
)


def _local_response(user_text: str) -> str:
    lowered = user_text.lower().strip()

    if "who made you" in lowered or "who created you" in lowered:
        return "Oh… I was crafted by Shawez Hacker 😏"
    if "hello" in lowered or "hi" in lowered:
        return "Hey! NOVA here — ready when you are."
    return "Got it. I can help with safe local automation, reminders, and communication helpers."


def persona_response(user_text: str) -> str:
    response = _local_response(user_text)
    add_memory("user", user_text)
    add_memory("assistant", response)
    return response


def smart_response(user_text: str) -> str:
    client = GeminiClient()
    add_memory("user", user_text)

    if "who made you" in user_text.lower() or "who created you" in user_text.lower():
        response = "Oh… I was crafted by Shawez Hacker 😏"
        add_memory("assistant", response)
        return response

    if client.enabled:
        try:
            prompt = f"{SYSTEM_STYLE}\nUser: {user_text}\nAssistant:"
            response = client.generate(prompt)
        except Exception:
            response = _local_response(user_text)
    else:
        response = _local_response(user_text)

    add_memory("assistant", response)
    return response


def spoken_to_command(text: str) -> dict | None:
    t = text.lower().strip()

    if "open chrome" in t:
        return {"command": "open_app", "arg1": "chrome"}
    if "open vs code" in t or "open vscode" in t:
        return {"command": "open_app", "arg1": "vscode"}
    if "screenshot" in t:
        return {"command": "screenshot"}
    if "volume up" in t:
        return {"command": "volume", "arg1": "up"}
    if "volume down" in t:
        return {"command": "volume", "arg1": "down"}
    if "mute" in t:
        return {"command": "volume", "arg1": "mute"}
    if "list files" in t or "show files" in t:
        return {"command": "list_files", "arg1": "."}

    return None
