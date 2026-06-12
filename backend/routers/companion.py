import os

from fastapi import APIRouter

from config import client
from models import CompanionRequest
from prompts import FEELING_PROMPTS
from helpers import sanitize_speed, text_to_speech, build_contents_with_audio

router = APIRouter()


@router.post("/companion")
async def companion_chat(req: CompanionRequest):
    system_prompt = FEELING_PROMPTS.get(req.feeling.lower(), FEELING_PROMPTS["open"])

    history_text = "\n".join(
        f"{'Person' if m['role'] == 'user' else 'Companion'}: {m['content']}"
        for m in req.history
    )

    audio_instruction = (
        "\nThe person has sent a voice message above. "
        "Use what they said in the audio as their message — respond to it warmly and naturally."
        if req.audio_input else ""
    )

    prompt = f"""{system_prompt}

Conversation so far:
{history_text}

Person: {req.text}{audio_instruction}

Respond as the Companion. Rules:
- Be warm, human, and concise (2-4 sentences).
- No bullet points or lists.
- Do not start with "I understand" or "That makes sense".
- Do not give unsolicited advice.
- Strictly respond in {'Hindi' if req.language == 'hindi' else 'English'}.
- Return only your response, nothing else."""

    contents = build_contents_with_audio(prompt, req.audio_input, req.audio_mime)

    response = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL"),
        contents=contents
    )

    reply_text = response.text.strip()
    speed = sanitize_speed(req.speed)
    try:
        audio_base64 = await text_to_speech(reply_text, req.voice, speed)
    except Exception:
        audio_base64 = None

    return {
        "reply": reply_text,
        "audio": audio_base64,
        "voice": req.voice,
        "speed": speed,
        "feeling": req.feeling
    }
