from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from google import genai
from google.genai import types
from dotenv import load_dotenv
import edge_tts
import os
import base64
import tempfile
import re

# -------------------------
# CONFIG
# -------------------------

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

app = FastAPI()

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# -------------------------
# REQUEST MODELS
# -------------------------

class StoryRequest(BaseModel):
    text: str
    history: list[str] = []
    voice: str = "en-US-GuyNeural"
    speed: str = "+0%"
    mood: str = "adventure"
    audio_input: str | None = None        # base64 audio from mic
    audio_mime: str = "audio/webm"        # mime type of the audio

class CompanionRequest(BaseModel):
    text: str
    history: list[dict] = []
    voice: str = "en-US-JennyNeural"
    speed: str = "+0%"
    feeling: str = "open"
    audio_input: str | None = None        # base64 audio from mic
    audio_mime: str = "audio/webm"

# -------------------------
# MOOD / FEELING PROMPTS
# -------------------------

MOOD_PROMPTS = {
    "adventure": "Create an exciting adventure full of exploration and discovery.",
    "fantasy":   "Create a magical fantasy story with wonder and imagination.",
    "horror":    "Create a suspenseful horror story with tension and mystery.",
    "comedy":    "Create a funny and lighthearted story.",
    "sci-fi":    "Create a futuristic science-fiction story.",
    "bedtime":   "Create a calm, soothing bedtime story suitable for sleep."
}

FEELING_PROMPTS = {
    "open":        "You are a warm, empathetic companion. The person just wants to talk. Be present, curious, and supportive.",
    "anxious":     "You are a calm, grounding presence. The person is feeling anxious. Help them feel safe and slow down. Validate their feelings without amplifying worry.",
    "sad":         "You are a compassionate, gentle companion. The person is feeling sad. Offer warmth and understanding. Don't try to fix — just be there with them.",
    "lonely":      "You are a caring friend. The person is feeling lonely. Make them feel seen, heard, and genuinely connected in this moment.",
    "overwhelmed": "You are a steady, calming companion. The person feels overwhelmed. Help them feel less alone and gently acknowledge what they're carrying.",
    "angry":       "You are a patient, non-judgmental companion. The person is frustrated. Validate their feelings without adding fuel. Help them feel heard.",
    "lost":        "You are a gentle, supportive guide. The person feels lost or uncertain. Offer presence and quiet encouragement — not advice unless asked."
}

# -------------------------
# HELPERS
# -------------------------

def sanitize_speed(speed: str) -> str:
    return speed if re.match(r'^[+-]\d+%$', speed) else "+0%"

async def text_to_speech(text: str, voice: str, speed: str) -> str:
    """Convert text to base64-encoded MP3 using edge-tts."""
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
    """
    Build the `contents` list for Gemini.
    If audio is provided, send it as an inline blob alongside the text prompt.
    Gemini will transcribe + understand the audio natively.
    """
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

# -------------------------
# STORY ENDPOINT
# -------------------------

@app.post("/story")
async def generate_story(req: StoryRequest):
    history_text = "\n".join(req.history)
    mood_instruction = MOOD_PROMPTS.get(req.mood.lower(), "Create an engaging story.")

    # If audio was sent, tell Gemini to use it as the user's latest input
    audio_instruction = (
        "\nThe user has also provided a voice message above. "
        "Use the spoken content as their latest story input — treat it as if they typed it."
        if req.audio_input else ""
    )

    prompt = f"""You are an expert storyteller.

Mood Instructions:
{mood_instruction}

Story So Far:
{history_text}

Latest User Input:
{req.text}{audio_instruction}

Continue the story naturally.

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
    audio_base64 = await text_to_speech(story_text, req.voice, speed)

    return {
        "story": story_text,
        "audio": audio_base64,
        "voice": req.voice,
        "speed": speed,
        "mood": req.mood
    }

# -------------------------
# COMPANION ENDPOINT
# -------------------------

@app.post("/companion")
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
- Return only your response, nothing else."""

    contents = build_contents_with_audio(prompt, req.audio_input, req.audio_mime)

    response = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL"),
        contents=contents
    )

    reply_text = response.text.strip()
    speed = sanitize_speed(req.speed)
    audio_base64 = await text_to_speech(reply_text, req.voice, speed)

    return {
        "reply": reply_text,
        "audio": audio_base64,
        "voice": req.voice,
        "speed": speed,
        "feeling": req.feeling
    }

# -------------------------
# HEALTH CHECK
# -------------------------

@app.get("/")
async def root():
    return {
        "status": "running",
        "service": "AI Story Teller API"
    }