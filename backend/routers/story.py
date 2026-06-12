import os

from fastapi import APIRouter

from config import client
from models import StoryRequest
from prompts import MOOD_PROMPTS
from helpers import sanitize_speed, text_to_speech, build_contents_with_audio

router = APIRouter()


@router.post("/story")
async def generate_story(req: StoryRequest):
    history_text = "\n".join(req.history)
    mood_instruction = MOOD_PROMPTS.get(req.mood.lower(), "Create an engaging story.")

    audio_instruction = (
        "\nThe user has also provided a voice message above. "
        "Use the spoken content as their latest story input — treat it as if they typed it."
        if req.audio_input else ""
    )

    language_instruction = "Strictly give the story in Hindi." if req.language == "hindi" else "Give the story in English."

    prompt = f"""You are an expert storyteller.

Mood Instructions:
{mood_instruction}

Story So Far:
{history_text}

Latest User Input:
{req.text}{audio_instruction}

Continue the story naturally. {language_instruction}

Requirements:
- Stay consistent with previous events.
- Make the story immersive.
- Do not explain anything.
- Return only the story text."""

    contents = build_contents_with_audio(prompt, req.audio_input, req.audio_mime)

    response = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL"),
        contents=contents
    )

    story_text = response.text
    speed = sanitize_speed(req.speed)
    try:
        audio_base64 = await text_to_speech(story_text, req.voice, speed)
    except Exception:
        audio_base64 = None

    return {
        "story": story_text,
        "audio": audio_base64,
        "voice": req.voice,
        "speed": speed,
        "mood": req.mood
    }
