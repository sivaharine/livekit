import numpy as np
import torch
import asyncio
from livekit import rtc

# Load Silero VAD
from silero_vad import load_silero_vad, get_speech_timestamps
vad_model = load_silero_vad()

# Load DeepFilterNet
try:
    from df.enhance import init_df, enhance
    df_model, df_state, _ = init_df()
    HAS_DF = True
    print("✅ DeepFilterNet initialized successfully")
except Exception as e:
    HAS_DF = False
    print("⚠️ DeepFilterNet disabled:", e)

def process_vad(audio_buffer, input_sr=16000, threshold=0.4):
    """
    Check if speech is present in the latest audio buffer frames.
    """
    recent = np.concatenate(audio_buffer[-30:]) if len(audio_buffer) >= 30 else np.concatenate(audio_buffer)
    speech_detected = get_speech_timestamps(recent, vad_model, sampling_rate=input_sr, threshold=threshold)
    return bool(speech_detected)

def enhance_audio(raw_data, input_sr=16000):
    """
    Apply DeepFilterNet to remove noise from speech.
    (Disabled by default for Sarvam STT: STT models are trained on raw audio and 
    often hallucinate if audio is algorithmically 'denoised' due to missing frequencies).
    """
    # Force bypass DeepFilterNet to give Sarvam STT the raw, unadulterated phonetic data.
    return raw_data
        
    # CRITICAL FIX: DeepFilterNet's state carries temporal information. 
    # Because we are processing separated VAD chunks and not a continuous stream, 
    # we MUST zero out the hidden states to prevent severe robotic artifacts/echoes 
    # that cause the STT model to hallucinate "What time are you?".
    if df_state is not None:
        if isinstance(df_state, (list, tuple)):
            for s in df_state:
                if hasattr(s, "zero_"): s.zero_()
                
    norm_audio = raw_data.astype(np.float32) / 32768.0
    audio_tensor = torch.from_numpy(norm_audio).unsqueeze(0)
    enhanced_tensor = enhance(df_model, df_state, audio_tensor)
    enhanced = enhanced_tensor.squeeze(0).cpu().numpy()
    
    peak = np.max(np.abs(enhanced))
    if peak > 0.001:
        enhanced = enhanced * (0.95 / peak)
        
    return (enhanced * 32767).astype(np.int16)

async def send_audio_to_room(audio_source, pcm_data, current_sr, output_sr=24000, channels=1):
    """
    Convert sample rate and send PCM audio to room track.
    Yields via asyncio.sleep(0) to allow pipeline cancellation during playback.
    """
    if pcm_data.dtype != np.int16:
        pcm_data = (pcm_data * 32767).astype(np.int16)

    if current_sr != output_sr:
        duration = len(pcm_data) / current_sr
        pcm_data = np.interp(
            np.linspace(0, duration, int(duration * output_sr)),
            np.linspace(0, duration, len(pcm_data)),
            pcm_data
        ).astype(np.int16)

    frame_size = int(output_sr * 0.02)
    for i in range(0, len(pcm_data), frame_size):
        try:
            chunk = pcm_data[i:i + frame_size]
            if len(chunk) < frame_size:
                chunk = np.pad(chunk, (0, frame_size - len(chunk)))

            frame = rtc.AudioFrame.create(output_sr, channels, len(chunk))
            np.copyto(np.frombuffer(frame.data, dtype=np.int16), chunk)
            await audio_source.capture_frame(frame)
            await asyncio.sleep(0)  # Yield to event loop, handles barge-in interrupts
        except Exception as e:
            print("❌ Playback Error:", e)
            break
