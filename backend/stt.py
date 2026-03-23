import io
import os
import httpx
import soundfile as sf
from dotenv import load_dotenv

load_dotenv()

SARVAM_API_KEY = os.getenv("SARVAM_API_KEY")
STT_URL_SARVAM = "https://api.sarvam.ai/speech-to-text"
INPUT_SR = 16000

# Providing a strong associative prompt heavily guides Sarvam's "saaras:v3" model 
# to select the right words (e.g., "voice" instead of "time") when it hears overlapping phonemes.
SARVAM_PROMPT = "what can you do, voice assistant, bank, customer, account balance, order status, loan, banking."

async def run_stt(audio_data, client: httpx.AsyncClient):
    """
    Convert audio to text using Sarvam STT, heavily optimized for accuracy.
    """
    buffer = io.BytesIO()
    sf.write(buffer, audio_data, INPUT_SR, format="WAV", subtype="PCM_16")
    buffer.seek(0)
    
    try:
        response = await client.post(
            STT_URL_SARVAM,
            headers={"api-subscription-key": SARVAM_API_KEY},
            data={
                "language_code": "en-IN", 
                "model": "saaras:v3",
                "prompt": SARVAM_PROMPT # Heavily improves accuracy for edge-case words
            },
            files={"file": ("audio.wav", buffer, "audio/wav")}
        )
        if response.status_code == 200:
            return response.json().get("transcript", "").strip()
        elif response.status_code == 429:
            print(f"❌ Sarvam STT Rate Limit: {response.text}")
            return "<ERROR: RATE_LIMIT>"
            
        print(f"❌ Sarvam STT Error ({response.status_code}): {response.text}")
    except Exception as e:
        print(f"❌ Sarvam Exception: {e}")
    return ""