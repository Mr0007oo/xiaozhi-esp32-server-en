# Deepgram Flux STT and TTS

 This integration adds separate Flux ASR and TTS providers. Groq ASR and Kokoro/custom TTS remain available and keep their existing defaults.

 ## Endpoints

 - Flux streaming ASR: `wss://api.deepgram.com/v2/listen`, model `flux-general-multi-v1.5`.
 - Flux streaming TTS: `wss://api.deepgram.com/v2/speak`, with voice-specific model IDs.
 - Audio: mono 16 kHz linear16 PCM; TTS PCM is wrapped as WAV for the existing audio pipeline.

 ## Complete voice catalogue

 The official Flux TTS catalogue contains **47 languages and 356 voices**: 13 standard language/locale entries (including English) and 34 Early Access entries. The first available male and female voices are marked primary and sorted first; all remaining voices are optional. Where Deepgram lists only one gender, only the listed voice(s) are shown.

 - English (standard): male=flux-jordan-en, female=flux-sienna-en, 126 voices
- Dutch (standard): male=flux-bram-nl, female=flux-anouk-nl, 9 voices
- Dutch (Flemish) (standard): male=flux-dirk-nl, female=flux-lotte-nl, 4 voices
- French (standard): male=flux-arnaud-fr, female=flux-camille-fr, 12 voices
- German (standard): male=flux-benjamin-de, female=flux-janine-de, 11 voices
- German (Swiss) (standard): male=flux-yannick-de, female=flux-leonie-de, 2 voices
- Hindi (standard): male=flux-ajay-hi, female=flux-anjali-hi, 14 voices
- Italian (standard): male=flux-federico-it, female=flux-angela-it, 11 voices
- Japanese (standard): male=flux-hayato-ja, female=flux-ayumi-ja, 4 voices
- Portuguese (Brazil) (standard): male=flux-bruno-pt, female=flux-bianca-pt, 12 voices
- Portuguese (Portugal) (standard): male=flux-artur-pt, female=flux-benedita-pt, 6 voices
- Russian (standard): male=flux-andrei-ru, female=flux-natalia-ru, 9 voices
- Spanish (standard): male=flux-alfredo-es, female=flux-aina-es, 19 voices
- Bengali (early_access): male=flux-mamun-bn, female=flux-afsana-bn, 6 voices
- Bulgarian (early_access): male=—, female=flux-desislava-bg, 2 voices
- Catalan (early_access): male=flux-jordi-ca, female=flux-judit-ca, 2 voices
- Chinese (Mandarin) (early_access): male=flux-bo-zh, female=flux-lijuan-zh, 9 voices
- Chinese (Taiwanese Mandarin) (early_access): male=flux-kuanyu-zh, female=flux-chiaying-zh, 4 voices
- Chinese (Cantonese) (early_access): male=flux-manlok-zh, female=—, 1 voices
- Croatian (early_access): male=flux-dalibor-hr, female=flux-danijela-hr, 7 voices
- Czech (early_access): male=flux-jakub-cs, female=—, 1 voices
- Danish (early_access): male=flux-rasmus-da, female=flux-pernille-da, 3 voices
- Estonian (early_access): male=—, female=flux-triin-et, 1 voices
- Finnish (early_access): male=flux-teemu-fi, female=flux-kirsi-fi, 2 voices
- Greek (early_access): male=flux-kostas-el, female=—, 1 voices
- Gujarati (early_access): male=flux-jignesh-gu, female=flux-bhavna-gu, 3 voices
- Hungarian (early_access): male=flux-bence-hu, female=flux-eszter-hu, 4 voices
- Indonesian (early_access): male=flux-fajar-id, female=flux-dewi-id, 5 voices
- Kannada (early_access): male=flux-manjunath-kn, female=—, 1 voices
- Korean (early_access): male=flux-hyunwoo-ko, female=flux-eunji-ko, 6 voices
- Latvian (early_access): male=flux-edgars-lv, female=flux-agnese-lv, 2 voices
- Lithuanian (early_access): male=—, female=flux-goda-lt, 2 voices
- Malay (early_access): male=flux-haziq-ms, female=flux-izzah-ms, 2 voices
- Marathi (early_access): male=flux-pratik-mr, female=flux-pooja-mr, 3 voices
- Norwegian (early_access): male=flux-erlend-no, female=flux-ida-no, 6 voices
- Polish (early_access): male=flux-bartosz-pl, female=flux-ewa-pl, 6 voices
- Romanian (early_access): male=flux-cosmin-ro, female=flux-ioana-ro, 2 voices
- Slovak (early_access): male=flux-juraj-sk, female=flux-dominika-sk, 2 voices
- Slovenian (early_access): male=flux-gregor-sl, female=flux-katja-sl, 2 voices
- Swedish (early_access): male=flux-axel-sv, female=flux-charlotta-sv, 7 voices
- Tagalog (early_access): male=flux-jerome-tl, female=flux-liezel-tl, 5 voices
- Tamil (early_access): male=flux-gokul-ta, female=flux-kavya-ta, 4 voices
- Telugu (early_access): male=flux-pavan-te, female=flux-sravani-te, 3 voices
- Turkish (early_access): male=flux-emre-tr, female=flux-dilek-tr, 7 voices
- Ukrainian (early_access): male=flux-denys-uk, female=flux-solomiya-uk, 2 voices
- Urdu (early_access): male=flux-usman-ur, female=flux-ambreen-ur, 2 voices
- Vietnamese (early_access): male=flux-minh-vi, female=flux-hoa-vi, 2 voices

 Hindi keeps Ajay as its default male voice and Anjali as the primary female voice; Shreya remains an optional choice. American English keeps Sienna as its default and Jordan as the primary male choice. All optional voices can be selected by name or exact model ID.

 **STT caveat:** Urdu appears in the TTS catalogue but is not in Deepgram's current Flux STT v1.5 language table. Urdu voice output can be selected; the server deliberately does not send an unsupported Urdu STT hint.

 ## Language switching

 Flux ASR stays connected for the device session. Automatic mode leaves `language_hints` empty. Manual language changes send a live `Configure` message with the documented language hint and wait for `ConfigureSuccess`; returning to automatic mode clears the hints. Per-device language and voice preferences remain persistent. English regional-accent voices are interchangeable within the English language family.

 ## Credentials

 Do not store the API key in `ai_model_config`. Use a read-only mounted secret at `/run/secrets/deepgram-api-key` or the `DEEPGRAM_API_KEY` environment variable.

 ## Official references

 - [Flux STT multilingual language prompting](https://developers.deepgram.com/docs/flux/language-prompting)
 - [Flux STT configuration](https://developers.deepgram.com/docs/flux/configure)
 - [Flux STT quickstart](https://developers.deepgram.com/docs/flux/quickstart)
 - [Flux TTS quickstart](https://developers.deepgram.com/docs/flux-tts/quickstart)
 - [Flux TTS client messages](https://developers.deepgram.com/docs/flux-tts/client-messages)
 - [Flux TTS voices and languages](https://developers.deepgram.com/docs/flux-tts/voices)
