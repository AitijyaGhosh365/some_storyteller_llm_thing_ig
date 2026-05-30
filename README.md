# 🔥 Fable

An AI-powered storytelling and emotional companion app with voice input and text-to-speech output. Type or speak — Fable listens, responds, and reads back to you.

---

## Features

- **Story mode** — give Fable a prompt and it builds a continuous narrative across turns, with mood control (Adventure, Fantasy, Horror, Comedy, Sci-Fi, Bedtime)
- **Companion mode** — a warm conversational presence that adapts to how you're feeling
- **Voice input** — click the mic button, speak, click again to stop; your message is sent automatically
- **Text-to-speech output** — every response is read aloud via edge-tts with a built-in audio player
- **Playback controls** — play/pause, seek, per-message speed control

---

## Requirements

- Python 3.10+
- A Gemini API key ([get one here](https://aistudio.google.com/app/apikey))

---

## Installation

```bash
pip install -r requirements.txt
```

Create a `.env` file in the same directory as `main.py`:

```env
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=gemini-3.5-flash
```

---

## Running

You need two terminals.

**Terminal 1 — start the backend API:**
```bash
cd backend
uvicorn main:app --reload
```
Runs on `http://localhost:8000`

**Terminal 2 — serve the frontend:**
```bash
cd frontend
python -m http.server 8001
```
Runs on `http://localhost:8001`

Then open your browser at **http://localhost:8001** and open `index.html`.

---

## Project structure

```
.
├── main.py        # FastAPI backend — Gemini + edge-tts
├── index.html     # Frontend — single file, no build step
├── .env           # API key and model config (not committed)
└── README.md
```

---

## API endpoints

### `POST /story`
Continues a running story based on user input and history.

| Field | Type | Description |
|---|---|---|
| `text` | string | User's latest input |
| `history` | string[] | Previous turns as `"User: ..."` / `"Story: ..."` strings |
| `mood` | string | `adventure` `fantasy` `horror` `comedy` `sci-fi` `bedtime` |
| `voice` | string | edge-tts voice name |
| `speed` | string | Playback rate e.g. `+0%`, `+25%`, `-10%` |
| `audio_input` | string? | Base64-encoded audio from the mic (optional) |
| `audio_mime` | string | MIME type of the audio, e.g. `audio/webm` |

Returns `{ story, audio, voice, speed, mood }` where `audio` is a base64 MP3.

### `POST /companion`
Responds as an empathetic conversational companion.

| Field | Type | Description |
|---|---|---|
| `text` | string | User's message |
| `history` | `{role, content}[]` | Conversation history |
| `feeling` | string | `open` `anxious` `sad` `lonely` `overwhelmed` `angry` `lost` |
| `voice` | string | edge-tts voice name |
| `speed` | string | Playback rate |
| `audio_input` | string? | Base64 audio (optional) |
| `audio_mime` | string | MIME type |

Returns `{ reply, audio, voice, speed, feeling }`.

### `GET /`
Health check. Returns `{ status: "running" }`.

---

## Voice options

| Voice | Accent |
|---|---|
| `en-US-GuyNeural` | American English (male) |
| `en-US-JennyNeural` | American English (female) |
| `en-GB-RyanNeural` | British English (male) |
| `en-GB-SoniaNeural` | British English (female) |
| `en-AU-NatashaNeural` | Australian English (female) |
| `en-IN-NeerjaNeural` | Indian English (female) |

To add more voices, browse the full list with `edge-tts --list-voices` and add options to the `<select>` elements in `index.html`.

---

## Mic input

The mic button in both panels uses the browser's `MediaRecorder` API — no extra dependencies. Click once to start recording, click again to stop. The recording is automatically converted to base64 and sent with the next request. Gemini receives the raw audio and uses it as the user's input natively.

Supported audio formats (in order of preference): `audio/webm;codecs=opus`, `audio/webm`, `audio/ogg`, `audio/mp4`. The browser picks the first one it supports.

> Microphone access requires the page to be served over `localhost` or HTTPS. The `python -m http.server` setup above satisfies this.

---

## Changing the model

Update `GEMINI_MODEL` in your `.env`. Any model that supports multimodal input works, e.g.:
---

## Notes

- The frontend is a single HTML file with no build step or dependencies beyond Google Fonts.
- The backend API URL defaults to `http://localhost:8000`. You can change it in the Settings panel (gear icon) if you're hosting the backend elsewhere.
- Story history and companion history are stored in memory in the browser tab. Refreshing the page clears them. Use the **New** button to reset mid-session.