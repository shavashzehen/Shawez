from __future__ import annotations

import asyncio

import pyttsx3
import speech_recognition as sr


class VoiceEngine:
    def __init__(self) -> None:
        self.engine = pyttsx3.init()
        self.recognizer = sr.Recognizer()
        self._set_female_voice()

    def _set_female_voice(self) -> None:
        voices = self.engine.getProperty("voices")
        preferred = ["female", "zira", "hazel", "susan"]
        for voice in voices:
            name = voice.name.lower()
            if any(key in name for key in preferred):
                self.engine.setProperty("voice", voice.id)
                break
        self.engine.setProperty("rate", 178)

    def speak(self, text: str) -> None:
        self.engine.say(text)
        self.engine.runAndWait()

    def listen_once(self, timeout: int = 5, phrase_time_limit: int = 8) -> str:
        with sr.Microphone() as source:
            self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = self.recognizer.listen(
                source, timeout=timeout, phrase_time_limit=phrase_time_limit
            )
        return self.recognizer.recognize_google(audio)

    def continuous_listen(self, callback) -> None:
        while True:
            try:
                text = self.listen_once()
                callback(text)
            except Exception:
                # Continue running in noisy environments.
                continue


async def speak_edge_tts_fallback(text: str) -> str:
    await asyncio.sleep(0)
    return f"EDGE_TTS_STUB:{text}"
