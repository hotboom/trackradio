"""Offline checks for saved language, translated UI and random phrase pools."""
import ast
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import i18n
import radio


class TestLanguage(unittest.TestCase):
    def setUp(self):
        self.addCleanup(i18n.set_language, i18n.LANGUAGE)

    def test_persist_language(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'settings' / 'language.txt'
            with patch('i18n.settings_path', return_value=path):
                self.assertIsNone(i18n.saved_language())
                for language in ('en', 'ru'):
                    i18n.set_language(language, persist=True)
                    self.assertEqual(i18n.saved_language(), language)
                path.write_text('invalid', encoding='utf-8')
                self.assertIsNone(i18n.saved_language())

    def test_installer_ascii_and_utf8_bom(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'language.txt'
            with patch('i18n.settings_path', return_value=path):
                for data in (b'en', b'\xef\xbb\xbfru\r\n'):
                    path.write_bytes(data)
                    self.assertEqual(i18n.saved_language(), data.decode('utf-8-sig').strip())

    def test_phrase_language_and_rotation(self):
        for language, phrases in (('ru', radio.RUSSIAN_PHRASES), ('en', radio.ENGLISH_PHRASES)):
            with self.subTest(language=language):
                i18n.set_language(language)
                self.assertTrue(radio.is_radio_phrase(phrases[0]))
                other = radio.ENGLISH_PHRASES if language == 'ru' else radio.RUSSIAN_PHRASES
                self.assertFalse(radio.is_radio_phrase(other[0]))
                with patch('radio.random.choice', side_effect=lambda pool: pool[-1]) as choose:
                    self.assertEqual(radio.radio_phrase(phrases[-1]), phrases[-2])
                    self.assertEqual(set(choose.call_args.args[0]), set(phrases[:-1]))
                self.assertTrue(set(phrases).isdisjoint(
                    radio.ENGLISH_PHRASES if language == 'ru' else radio.RUSSIAN_PHRASES))

    def test_progress_in_both_languages(self):
        for language in ('ru', 'en'):
            i18n.set_language(language)
            status = radio.radio_phrase() + '  ·  ' + i18n.tr('{count} из 50', count=25)
            self.assertEqual(radio.progress_count(status), 25)
            self.assertIn('25 of 50' if language == 'en' else '25 из 50', status)

    def test_error_language(self):
        with tempfile.TemporaryDirectory() as directory:
            for language in ('ru', 'en'):
                i18n.set_language(language)
                with self.assertRaises(radio.Problem) as error:
                    radio.build(Path(directory) / 'missing.mp3', lambda *_: None)
                self.assertEqual(str(error.exception), i18n.tr(
                    'Файл недоступен. Проверьте путь и подключение к диску.'))

    def test_ui_translation_coverage_and_placeholders(self):
        root = Path(__file__).parent
        for filename in ('radio.py', 'windows_ui.py', 'macos/app.py'):
            tree = ast.parse((root / filename).read_text(encoding='utf-8'))
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'tr':
                    text = ast.literal_eval(node.args[0])
                    self.assertIn(text, i18n.ENGLISH, (filename, node.lineno))
                    i18n.set_language('en')
                    self.assertIsInstance(i18n.tr(text, count=25), str)


if __name__ == '__main__':
    unittest.main()
