import os
import io
import base64
import httpx
import soundfile as sf
import re
from dotenv import load_dotenv

load_dotenv()

SARVAM_API_KEY = os.getenv("SARVAM_API_KEY")
TTS_URL = "https://api.sarvam.ai/text-to-speech"

async def generate_tts_for_sentence(sentence: str, client: httpx.AsyncClient):
    """
    Generate audio for a single sentence to enable chunked/sentence-level playback.
    Returns (raw_audio, sample_rate) or None.
    """
    try:
        response = await client.post(
            TTS_URL,
            headers={"api-subscription-key": SARVAM_API_KEY},
            json={
                "inputs": [sentence],
                "target_language_code": "en-IN",
                "speaker": "kavya",
                "model": "bulbul:v3",
                "speech_rate": 1.2
            }
        )
        if response.status_code == 200:
            audio_b64 = response.json()["audios"][0]
            raw_audio, sr = sf.read(io.BytesIO(base64.b64decode(audio_b64)), dtype="int16")
            return raw_audio, sr
        else:
            print(f"❌ TTS Error: {response.text}")
    except Exception as e:
        print(f"❌ TTS Exception: {e}")
    return None

def split_into_sentences(text: str):
    """Split text into sentences to stream TTS playback."""
    return [s.strip() for s in re.split(r'(?<=[.!?]) +', text) if s.strip()]