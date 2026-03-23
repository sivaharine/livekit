import os
import json
import httpx
from dotenv import load_dotenv

load_dotenv()

SARVAM_API_KEY = os.getenv("SARVAM_API_KEY")
LLM_URL = "https://api.sarvam.ai/v1/chat/completions"

async def run_llm(chat_history, tools_schema, client: httpx.AsyncClient):
    """
    Run LLM inference. Returns the full message dictionary (which could contain tool_calls or content).
    """
    try:
        res = await client.post(
            LLM_URL,
            headers={"api-subscription-key": SARVAM_API_KEY},
            json={
                "model": "sarvam-30b",
                "messages": chat_history,
                "tools": tools_schema
            }
        )
        if res.status_code == 200:
            return res.json()["choices"][0]["message"]
        print(f"❌ LLM Error: {res.text}")
    except Exception as e:
        print(f"❌ LLM Exception: {e}")
    return {}