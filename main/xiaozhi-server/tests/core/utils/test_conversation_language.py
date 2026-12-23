import unittest

from core.utils.conversation_language import (
    KOKORO_LANGUAGES,
    detect_script_language,
    language_code_from_asr,
    parse_language_command,
    resolve_automatic_language,
    supported_language_list,
)


class ConversationLanguageTests(unittest.TestCase):
    def test_all_nine_verified_languages_are_exposed(self):
        languages = supported_language_list()
        self.assertEqual({item["code"] for item in languages}, set("abefhijpz"))
        self.assertEqual(len(languages), 9)
        for item in languages:
            self.assertEqual(item["voice"], KOKORO_LANGUAGES[item["code"]]["voice"])

    def test_asr_language_tags_map_to_kokoro_codes(self):
        cases = {
            "en": "a",
            "en-US": "a",
            "es": "e",
            "fr-FR": "f",
            "hi-IN": "h",
            "it": "i",
            "ja-JP": "j",
            "pt-BR": "p",
            "zh-CN": "z",
        }
        for tag, expected in cases.items():
            with self.subTest(tag=tag):
                self.assertEqual(language_code_from_asr(tag), expected)

    def test_asr_metadata_takes_priority_over_script_fallback(self):
        result = resolve_automatic_language("es", "नमस्ते")
        self.assertEqual(result["code"], "e")
        self.assertEqual(result["voice"], "ef_dora")

    def test_script_fallback_handles_hindi_japanese_and_chinese(self):
        self.assertEqual(detect_script_language("नमस्ते दुनिया"), "h")
        self.assertEqual(detect_script_language("こんにちは"), "j")
        self.assertEqual(detect_script_language("你好世界"), "z")

    def test_latin_text_without_asr_metadata_uses_safe_default(self):
        self.assertEqual(resolve_automatic_language(None, "Hola mundo")["code"], "a")

    def test_unknown_asr_language_uses_configured_valid_default(self):
        self.assertEqual(resolve_automatic_language("xx", "hello", "z")["code"], "z")
        self.assertEqual(resolve_automatic_language("xx", "hello", "invalid")["code"], "a")

    def test_manual_english_and_british_english(self):
        self.assertEqual(parse_language_command("switch to English")["code"], "a")
        self.assertEqual(parse_language_command("switch to British English")["code"], "b")

    def test_manual_non_english_language_commands(self):
        cases = {
            "speak in Spanish": "e",
            "change language to French": "f",
            "please speak Hindi": "h",
            "reply in Italian": "i",
            "speak in Japanese": "j",
            "switch to Portuguese": "p",
            "answer in Mandarin": "z",
            "हिंदी में बोलो": "h",
            "用中文": "z",
            "日本語で": "j",
        }
        for command, expected in cases.items():
            with self.subTest(command=command):
                self.assertEqual(parse_language_command(command)["code"], expected)

    def test_auto_mode_reset_command(self):
        self.assertEqual(parse_language_command("switch to automatic mode"), {"mode": "auto"})
        self.assertEqual(parse_language_command("detect my language"), {"mode": "auto"})

    def test_unrelated_language_mentions_are_not_switch_commands(self):
        self.assertIsNone(parse_language_command("I studied Hindi last year"))
        self.assertIsNone(parse_language_command("What languages do you support?"))


if __name__ == "__main__":
    unittest.main()
