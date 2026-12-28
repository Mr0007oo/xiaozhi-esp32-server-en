# Deepgram Flux STT and TTS

This integration adds separate ASR and TTS providers. It does not replace Groq ASR or the existing Kokoro/custom TTS provider; both Deepgram model rows are enabled but non-default.

## Endpoints and models

- Flux streaming ASR: wss://api.deepgram.com/v2/listen
- Multilingual ASR model: flux-general-multi-v1.5
- Flux streaming TTS: wss://api.deepgram.com/v2/speak
- TTS model IDs are voice-specific (for example, flux-ajay-hi).

Audio is exchanged as mono 16 kHz linear16 PCM. TTS PCM is wrapped as WAV for the existing server audio conversion pipeline.

## Voice catalogue

Hindi:
- Ajay — flux-ajay-hi
- Anjali — flux-anjali-hi
- Shreya — flux-shreya-hi

American English:
- Sienna — flux-sienna-en (default)
- Jordan — flux-jordan-en
- Jess — flux-jess-en
- Heather — flux-heather-en
- Cole — flux-cole-en
- Hannah — flux-hannah-en
- Cliff — flux-cliff-en

The default Hindi voice is Ajay. The default American English voice is Sienna. A voice preference is only applied when its language matches the response language.

## Language switching

Flux ASR stays connected for the device session. In automatic mode it leaves language_hints empty and lets the multilingual model identify the language. When the user explicitly switches to Hindi or English, the provider sends a live Configure message with the matching hint and waits for ConfigureSuccess. Returning to automatic mode sends an empty hint list.

A final Flux TurnInfo event with EndOfTurn is passed through the existing ASR turn handler, including the detected language. The existing language command and per-device preference logic remains in place.

Flux TTS reuses its WebSocket while the selected voice remains the same. When the response language or selected voice changes, the provider opens the new voice model at the next sentence boundary; already queued audio is not interrupted.

Voice commands include “use Ajay voice”, “use Anjali voice”, “use Shreya voice”, their Hindi-name equivalents (अजय, अंजलि, श्रेया with an explicit voice/आवाज़ request), and the supported American English names. The system prompt lists the voice catalogue belonging to the currently selected TTS provider, so Kokoro and Deepgram voices are not mixed. Existing Kokoro voice IDs remain scoped to Kokoro so they are never sent to a Deepgram model, and vice versa.

## Credentials

Do not store the API key in ai_model_config. Configure either:
- a read-only mounted secret at /run/secrets/deepgram-api-key, or
- the DEEPGRAM_API_KEY environment variable.

The database migration stores only the secret path and environment-variable name.

## Official references

- Flux STT quickstart: https://developers.deepgram.com/docs/flux/quickstart
- Flux STT configuration: https://developers.deepgram.com/docs/flux/configure
- Flux language prompting: https://developers.deepgram.com/docs/flux/language-prompting
- Flux TTS quickstart: https://developers.deepgram.com/docs/flux-tts/quickstart
- Flux TTS client messages: https://developers.deepgram.com/docs/flux-tts/client-messages
- Flux TTS voices: https://developers.deepgram.com/docs/flux-tts/voices

## Validation

Provider-level tests cover Flux STT model, audio parameters, manual/automatic language hints, live Configure updates, TTS voice selection, language scoping, and 16 kHz mono WAV output. Live API verification has also been performed with Hindi and English sample audio. The running container was validated with direct Deepgram WebSocket requests and the server provider factories. A full client/device session remains a separate end-to-end validation.
