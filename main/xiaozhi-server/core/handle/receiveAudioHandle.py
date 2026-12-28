import time
import json
import asyncio
import uuid
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler
from core.utils.util import audio_to_conn_data
from core.handle.abortHandle import handleAbortMessage
from core.handle.intentHandler import handle_user_intent
from core.utils.output_counter import check_device_output_limit
from core.handle.sendAudioHandle import send_stt_message, SentenceType
from core.utils.deepgram_flux_catalogue import DEEPGRAM_FLUX_LANGUAGES
from core.utils.language_support import (
    detect_language,
    load_device_preference,
    parse_language_command,
    parse_voice_command,
    normalize_voice,
    profile_for_language,
    save_device_preference,
)

TAG = __name__


async def handleAudioMessage(conn: "ConnectionHandler", pcm_frame):
    # Does the current clip speak?
    have_voice = conn.vad.is_vad(conn, pcm_frame)
    # If the device has just been awakened, it will be ignored.VADTest
    if hasattr(conn, "just_woken_up") and conn.just_woken_up:
        have_voice = False
        # Set a short delay to recoverVADTest
        if not hasattr(conn, "vad_resume_task") or conn.vad_resume_task.done():
            conn.vad_resume_task = asyncio.create_task(resume_vad_detection(conn))
        return
    # ServiceAECThe function needs to trigger a break in real time.
    if conn.client_aec and have_voice:
        if conn.client_is_speaking and conn.client_listen_mode != "manual":
            # Service-based on current VAD Trigger, no delay in device message, skip residual determination
            await handleAbortMessage(conn, from_device=False)
    # Equipment for long free detectionsay goodbye
    await no_voice_close_connect(conn, have_voice)
    # Receive Audio
    await conn.asr.receive_audio(conn, pcm_frame, have_voice)


async def resume_vad_detection(conn: "ConnectionHandler"):
    # Wait2Resume in secondsVADTest
    await asyncio.sleep(2)
    conn.just_woken_up = False


async def startToChat(conn: "ConnectionHandler", text, speaker=None):
    """speaker: This wheeled voice-printed identity snapshot, passed along the call chain."""
    # Check if input isJSONFormat (includes speaking person information)
    speaker_name = None
    actual_text = text
    language_detection_text = text
    detected_language = None

    try:
        # Try Parsing JSON input (speaker identity and ASR language metadata).
        if isinstance(text, str) and text.strip().startswith("{") and text.strip().endswith("}"):
            data = json.loads(text)
            if isinstance(data, dict):
                detected_language = data.get("language") or data.get("lang")
                if "speaker" in data and "content" in data:
                    speaker_name = data["speaker"]
                    actual_content = data["content"]
                    language_detection_text = actual_content
                    conn.logger.bind(tag=TAG).info(f"Received speaker information: {speaker_name}")

                    # Send the speaker JSON only on first introduction so the model
                    # receives identity context once; language detection still uses
                    # the actual recognized utterance rather than the JSON wrapper.
                    if speaker_name not in conn.introduced_speakers:
                        conn.introduced_speakers.add(speaker_name)
                        actual_text = text
                    else:
                        actual_text = actual_content
                elif "content" in data:
                    # FunASR and Whisper verbose_json return content plus language metadata.
                    actual_text = data["content"]
                    language_detection_text = actual_text
    except (json.JSONDecodeError, KeyError, TypeError):
        # Continue with original text if parsing failed.
        pass

    # Resolve response language before intent handling and LLM generation.
    # Manual preferences are loaded per device; automatic mode follows each
    # utterance's ASR language metadata (with a conservative text fallback).
    device_id = getattr(conn, "device_id", None)
    tts_catalog = getattr(conn.tts, "voice_catalog", "kokoro")
    language_provider = "deepgram_flux" if tts_catalog == "deepgram_flux" else None
    language_provider_kwargs = (
        {"provider": language_provider} if language_provider else {}
    )
    preference = getattr(
        conn, "language_preference",
        {"mode": "auto", "language": "", "voice": ""},
    )
    if device_id:
        preference = load_device_preference(device_id, **language_provider_kwargs)
    # Keep the preference on this connection for per-device Groq Whisper hints.
    conn.language_preference = preference
    language_command = parse_language_command(
        language_detection_text, provider=language_provider
    )
    if language_command:
        mode, selected_language = language_command
        preference = {
            **preference,
            "mode": mode,
            "language": selected_language or "",
        }
        conn.language_preference = preference
        try:
            if preference.get("voice"):
                save_device_preference(
                    device_id, mode, selected_language, preference["voice"],
                    **language_provider_kwargs,
                )
            else:
                save_device_preference(
                    device_id, mode, selected_language, **language_provider_kwargs
                )
        except Exception as exc:
            conn.logger.bind(tag=TAG).warning(f"Could not persist device language preference: {exc}")

    voice_command = parse_voice_command(language_detection_text, provider=tts_catalog)
    if voice_command:
        # Voice choice is independent from language mode. It is applied only
        # when the selected voice supports the language of a particular turn.
        preference = {**preference, "voice": voice_command}
        conn.language_preference = preference
        try:
            save_device_preference(
                device_id,
                preference.get("mode", "auto"),
                preference.get("language") or None,
                voice_command,
                **language_provider_kwargs,
            )
        except Exception as exc:
            conn.logger.bind(tag=TAG).warning(
                f"Could not persist device voice preference: {exc}"
            )

    configured_language = (
        conn.config.get("TTS", {})
        .get(conn.config.get("selected_module", {}).get("TTS", ""), {})
        .get("language")
        or "English"
    )
    if preference.get("mode") == "manual" and preference.get("language"):
        language_key = preference["language"]
    else:
        language_key = detect_language(
            language_detection_text,
            detected_language,
            configured_language,
            provider=language_provider,
        )
    language_profile = profile_for_language(language_key)
    deepgram_language = (
        DEEPGRAM_FLUX_LANGUAGES.get(language_key)
        if tts_catalog == "deepgram_flux"
        else None
    )
    response_language = (
        language_profile["prompt_name"]
        if language_profile
        else deepgram_language["name"]
        if deepgram_language
        else configured_language
    )
    selected_voice = normalize_voice(
        preference.get("voice"),
        language_key,
        provider=tts_catalog,
    )
    conn.current_turn_language = language_key
    conn.current_turn_voice = selected_voice

    # Speecher ' s name for introduction; voice-printed identity Move! speaker Quickshot, no connection.
    conn.current_speaker = speaker_name

    if conn.need_bind:
        await check_bind_device(conn)
        return

    # If the number of output words is greater than the number of words in the day
    if conn.max_output_size > 0:
        if check_device_output_limit(
            conn.headers.get("device-id"), conn.max_output_size
        ):
            await max_out_size(conn)
            return

    # manual Do not interrupt content playing in mode
    if conn.client_is_speaking and conn.client_listen_mode != "manual":
        # For barge-in, sentence_id has not advanced yet, so residual audio would otherwise be attributed to the previous sentence.
        await handleAbortMessage(conn, from_device=False)

    # Apply the turn language to the system prompt. The cache key includes
    # response_language, so one device's prompt cannot reuse another language.
    try:
        enhanced_prompt = conn.prompt_manager.build_enhanced_prompt(
            conn.config.get("prompt", ""),
            device_id,
            conn.client_ip,
            emoji_enabled=(conn.features or {}).get("emoji", True),
            response_language=response_language,
            language_mode=preference.get("mode", "auto"),
        )
        if enhanced_prompt:
            conn.change_system_prompt(enhanced_prompt)
    except Exception as exc:
        conn.logger.bind(tag=TAG).warning(f"Could not update response language prompt: {exc}")

    # Language-switch commands are handled locally; do not let an unrelated
    # intent plugin intercept them.
    intent_handled = False if (language_command or voice_command) else await handle_user_intent(
        conn, actual_text, speaker=speaker
    )

    if intent_handled:
        # If the intention is taken care of, we don't talk. days
        return

    # Intent not processed, continue regular chat processes, use actual text content
    await send_stt_message(conn, language_detection_text)

    # Ready to start a new session
    # Set the wheel before submission and avoid a linear pool scheduling order in which the old request will cover the new wheel.
    sentence_id = uuid.uuid4().hex
    conn.sentence_id = sentence_id
    conn.client_abort = False
    if conn.tts is not None and hasattr(conn.tts, "set_turn_language"):
        conn.tts.set_turn_language(sentence_id, language_key, selected_voice)
    conn.executor.submit(
        conn.chat, actual_text, depth=0, speaker=speaker,
        current_sentence_id=sentence_id,
    )


async def no_voice_close_connect(conn: "ConnectionHandler", have_voice):
    if have_voice:
        conn.last_activity_time = time.time() * 1000
        return
    # Timeout check only if initialized
    if conn.last_activity_time > 0.0:
        no_voice_time = time.time() * 1000 - conn.last_activity_time
        close_connection_no_voice_time = int(
            conn.config.get("close_connection_no_voice_time", 120)
        )
        if (
            not conn.close_after_chat
            and no_voice_time > 1000 * close_connection_no_voice_time
        ):
            conn.close_after_chat = True
            conn.client_abort = False
            end_prompt = conn.config.get("end_prompt", {})
            if end_prompt and end_prompt.get("enable", True) is False:
                conn.logger.bind(tag=TAG).info("Closing the dialogue without sending a closing message")
                await conn.close()
                return
            prompt = end_prompt.get("prompt")
            if not prompt:
                prompt = "Please.```Time travels fast.```In the future, let's end this conversation with emotion and perseverance."
            await startToChat(conn, prompt)


async def max_out_size(conn: "ConnectionHandler"):
    # Plays a hint that exceeds the maximum number of output words
    conn.client_abort = False
    text = "I'm sorry, I'm busy. We'll talk about it tomorrow at this time. See you tomorrow. Bye!"
    await send_stt_message(conn, text)
    file_path = "config/assets/max_output_size.wav"
    audio_packets = await audio_to_conn_data(conn, file_path)
    conn.tts.tts_audio_queue.put((SentenceType.LAST, audio_packets, text))
    conn.close_after_chat = True


async def check_bind_device(conn: "ConnectionHandler"):
    if conn.bind_code:
        # Ensurebind_codeYes.6bits
        if len(conn.bind_code) != 6:
            conn.logger.bind(tag=TAG).error(f"Invalid binding code format: {conn.bind_code}")
            text = ", check the configuration."
            await send_stt_message(conn, text)
            return

        text = f"Log in to the control panel and enter {conn.bind_code} to bind the device."
        await send_stt_message(conn, text)

        # Play tone
        music_path = "config/assets/bind_code.wav"
        audio_packets = await audio_to_conn_data(conn, music_path)
        conn.tts.tts_audio_queue.put((SentenceType.FIRST, audio_packets, text))

        # Play numbers one by one
        for i in range(6):  #Make sure only play6bits
            try:
                digit = conn.bind_code[i]
                num_path = f"config/assets/bind_code/{digit}.wav"
                num_packets = await audio_to_conn_data(conn, num_path)
                conn.tts.tts_audio_queue.put((SentenceType.MIDDLE, num_packets, None))
            except Exception as e:
                conn.logger.bind(tag=TAG).error(f"Failed to play digital audio: {e}")
                continue
        conn.tts.tts_audio_queue.put((SentenceType.LAST, [], None))
    else:
        # Play unbound hint
        conn.client_abort = False
        text = f"Device version not found. Configure the OTA address correctly and rebuild the firmware."
        await send_stt_message(conn, text)
        music_path = "config/assets/bind_not_found.wav"
        audio_packets = await audio_to_conn_data(conn, music_path)
        conn.tts.tts_audio_queue.put((SentenceType.LAST, audio_packets, text))
