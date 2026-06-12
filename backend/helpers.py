import re
import os
import base64
import tempfile

import edge_tts
from google.genai import types


def sanitize_speed(speed: str) -> str:
    return speed if re.match(r'^[+-]\d+%$', speed) else "+0%"


async def text_to_speech(text: str, voice: str, speed: str) -> str:
    temp_file = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False)
    try:
        communicate = edge_tts.Communicate(text=text, voice=voice, rate=speed)
        await communicate.save(temp_file.name)
        with open(temp_file.name, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")
    finally:
        temp_file.close()
        if os.path.exists(temp_file.name):
            os.remove(temp_file.name)


def build_contents_with_audio(text_prompt: str, audio_b64: str | None, audio_mime: str) -> list:
    if not audio_b64:
        return [text_prompt]

    return [
        types.Part(
            inline_data=types.Blob(
                mime_type=audio_mime,
                data=base64.b64decode(audio_b64)
            )
        ),
        types.Part(text=text_prompt)
    ]
