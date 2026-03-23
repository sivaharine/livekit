import asyncio
import json
import httpx
from stt import run_stt
from llm import run_llm
from tts import generate_tts_for_sentence, split_into_sentences
from tools import get_customer_id, get_account_balance, get_order_status, get_loan_details, get_bank_policy
from audio import send_audio_to_room

async def run_pipeline(audio_data, chat_history, tools_schema, audio_source, send_metadata):
    """
    Orchestrates the conversational AI loop: Audio -> STT -> LLM -> TTS -> Audio
    """
    async with httpx.AsyncClient(timeout=30.0) as client:
        # 1. Turn Audio Into Text (STT)
        user_text = await run_stt(audio_data, client)
        
        if user_text == "<ERROR: RATE_LIMIT>":
            print("🤖 System: Rate limit hit. Playing error message to user.")
            audio_res = await generate_tts_for_sentence("I am receiving too many requests right now. Please wait a moment.", client)
            if audio_res:
                raw_audio, sr = audio_res
                await send_audio_to_room(audio_source, raw_audio, sr)
            return chat_history
            
        if not user_text:
            return chat_history
        
        print(f"🎙️ User: {user_text}")
        await send_metadata("User", user_text)
        chat_history.append({"role": "user", "content": user_text})
        
        # 2. Process LLM & Execute Tools
        while True:
            msg = await run_llm(chat_history, tools_schema, client)
            if not msg:
                break
                
            if msg.get("tool_calls"):
                chat_history.append(msg)
                for tc in msg["tool_calls"]:
                    fn = tc["function"]["name"]
                    args = json.loads(tc["function"]["arguments"])
                    print(f"🛠️ Tool Call: {fn}", args)
                    
                    if fn == "get_customer_id": result = get_customer_id(args.get("name", ""))
                    elif fn == "get_account_balance": result = get_account_balance(args.get("customer_id", ""))
                    elif fn == "get_order_status": result = get_order_status(args.get("customer_id", ""))
                    elif fn == "get_loan_details": 
                        raw = args.get("loan_type", "").lower()
                        loan_type = "home" if "home" in raw else "car" if "car" in raw else raw
                        result = get_loan_details(loan_type)
                    elif fn == "get_bank_policy": result = get_bank_policy(args.get("topic", ""))
                    else: result = "Tool error"
                    
                    chat_history.append({"role": "tool", "tool_call_id": tc["id"], "name": fn, "content": str(result)})
            else:
                bot_text = msg.get("content", "")
                if bot_text:
                    print(f"🤖 Assistant: {bot_text}")
                    await send_metadata("Assistant", bot_text)
                    chat_history.append({"role": "assistant", "content": bot_text})
                    
                    # 3. Text to Speech Generation & Streaming Playback
                    sentences = split_into_sentences(bot_text)
                    for sentence in sentences:
                        # Generating audio chunk
                        audio_res = await generate_tts_for_sentence(sentence, client)
                        if audio_res:
                            raw_audio, sr = audio_res
                            # Sending to LiveKit track frame-by-frame
                            # This await can be interrupted via asyncio.CancelledError during a Barge-in
                            await send_audio_to_room(audio_source, raw_audio, sr)
                break
                
    return chat_history
