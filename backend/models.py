from pydantic import BaseModel


class StoryRequest(BaseModel):
    text: str
    history: list[str] = []
    voice: str = "hi-IN-MadhurNeural"
    speed: str = "+0%"
    mood: str = "adventure"
    language: str = "hindi"
    audio_input: str | None = None
    audio_mime: str = "audio/webm"


class CompanionRequest(BaseModel):
    text: str
    history: list[dict] = []
    voice: str = "en-US-JennyNeural"
    speed: str = "+0%"
    feeling: str = "open"
    language: str = "hindi"
    audio_input: str | None = None
    audio_mime: str = "audio/webm"
