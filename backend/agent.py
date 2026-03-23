import asyncio
import json
import numpy as np
from livekit import rtc
from livekit.agents import JobContext, WorkerOptions, cli
from pipeline import run_pipeline
from audio import process_vad, enhance_audio

INPUT_SR = 16000
OUTPUT_SR = 24000
CHANNELS = 1

tools_schema = [
    {"type": "function", "function": {"name": "get_customer_id", "parameters": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}}},
    {"type": "function", "function": {"name": "get_order_status", "parameters": {"type": "object", "properties": {"customer_id": {"type": "string"}}, "required": ["customer_id"]}}},
    {"type": "function", "function": {"name": "get_account_balance", "parameters": {"type": "object", "properties": {"customer_id": {"type": "string"}}, "required": ["customer_id"]}}},
    {"type": "function", "function": {"name": "get_loan_details", "parameters": {"type": "object", "properties": {"loan_type": {"type": "string", "enum": ["home", "car", "personal", "education"]}}, "required": ["loan_type"]}}},
    {"type": "function", "function": {"name": "get_bank_policy", "parameters": {"type": "object", "properties": {"topic": {"type": "string"}}, "required": ["topic"]}}}
]

async def agent_entry(ctx: JobContext):
    print(f"--- DEBUG: Agent joined room {ctx.room.name} ---")
    await ctx.connect()

    audio_source = rtc.AudioSource(OUTPUT_SR, CHANNELS)
    bot_track = rtc.LocalAudioTrack.create_audio_track("bot-voice", audio_source)
    await ctx.room.local_participant.publish_track(bot_track)

    chat_history = [{
        "role": "system", 
        "content": (
            "You are a professional bank assistant. Always depend on tools for answering. "
            "Keep answers within 2 lines unless user asks for detailed answer. "
            "Always speak strictly in English."
        )
    }]

    async def send_metadata(sender, text):
        try:
            message = json.dumps({"sender": sender, "text": text})
            await ctx.room.local_participant.publish_data(message.encode("utf-8"), reliable=True)
        except Exception as e:
            print("❌ Metadata Error:", e)

    async def process_audio(track):
        stream = rtc.AudioStream(track, sample_rate=INPUT_SR)
        audio_buffer = []

        is_speaking = False
        silence_count = 0
        speech_frame_count = 0
        current_pipeline_task = None

        MIN_SPEECH_FRAMES = 10
        MIN_RMS_ENERGY = 0.01  # Increased threshold to act as a noise gate

        print("--- DEBUG: Starting Audio Stream Listener ---")
        async for event in stream:
            try:
                frame_data = np.frombuffer(event.frame.data, dtype=np.int16)
                audio_buffer.append(frame_data)

                if len(audio_buffer) % 15 == 0:
                    # Threshold bumped to 0.4 for aggressive noise rejection
                    speech_detected = process_vad(audio_buffer, INPUT_SR, threshold=0.4)

                    if speech_detected:
                        if not is_speaking:
                            print("🎙️ VAD: Speech Detected")
                            # --- User Barge-in Implementation ---
                            # If the user speaks while the bot is generating/speaking, we cancel the task
                            if current_pipeline_task and not current_pipeline_task.done():
                                current_pipeline_task.cancel()
                                print("🛑 Barge-in: Pipeline cancelled due to user speech.")

                        is_speaking = True
                        speech_frame_count += 15
                        silence_count = 0

                    else:
                        if is_speaking:
                            silence_count += 15

                    if is_speaking and silence_count >= 90:
                        raw_data = np.concatenate(audio_buffer)
                        duration_sec = len(raw_data) / INPUT_SR
                        rms = np.sqrt(np.mean(raw_data.astype(np.float32) ** 2))

                        if speech_frame_count < MIN_SPEECH_FRAMES or rms < MIN_RMS_ENERGY:
                            print(f"🔇 Rejected noise (dur={duration_sec:.2f}s, rms={rms:.3f})")
                            audio_buffer = []
                            is_speaking = False
                            silence_count = 0
                            speech_frame_count = 0
                            continue

                        print(f"⚡ VAD: User Finished. Processing... (dur={duration_sec:.2f}s, rms={rms:.3f})")
                        
                        data_to_process = enhance_audio(raw_data, INPUT_SR)
                        
                        # Trigger pipeline without awaiting so we can listen for next barge-in
                        current_pipeline_task = asyncio.create_task(
                            run_pipeline(data_to_process, chat_history, tools_schema, audio_source, send_metadata)
                        )

                        audio_buffer = []
                        is_speaking = False
                        silence_count = 0
                        speech_frame_count = 0

                if not is_speaking and len(audio_buffer) > 100:
                    audio_buffer = audio_buffer[-50:]

            except asyncio.CancelledError:
                break
            except Exception as e:
                print("❌ Stream Error:", e)

    @ctx.room.on("track_subscribed")
    def on_track(track, pub, participant):
        if track.kind == rtc.TrackKind.KIND_AUDIO:
            asyncio.create_task(process_audio(track))

    await asyncio.Event().wait()

if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=agent_entry))
