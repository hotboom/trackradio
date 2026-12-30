# SPDX-License-Identifier: GPL-2.0-or-later
"""Russian and English UI text; the language is saved during installation."""
import locale
import sys
from pathlib import Path


def settings_path():
    if sys.platform == 'darwin':
        return Path.home() / 'Library/Application Support/TrackRadio/language.txt'
    return Path(__file__).resolve().with_name('language.txt')


def saved_language():
    try:
        value = settings_path().read_text(encoding='utf-8-sig').strip()
        return value if value in ('ru', 'en') else None
    except OSError:
        return None


def system_language():
    try:
        if sys.platform == 'win32':
            import ctypes
            return 'ru' if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3ff == 0x19 else 'en'
        if sys.platform == 'darwin':
            from Foundation import NSLocale
            preferred = NSLocale.preferredLanguages()
            return 'ru' if preferred and str(preferred[0]).startswith('ru') else 'en'
        return 'ru' if (locale.getlocale()[0] or '').startswith('ru') else 'en'
    except (ValueError, ImportError, AttributeError):
        return 'en'


LANGUAGE = saved_language() or system_language()


def set_language(language, persist=False):
    global LANGUAGE
    if language not in ('ru', 'en'):
        raise ValueError('Unsupported language: ' + language)
    if persist:
        path = settings_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(language + '\n', encoding='utf-8')
    LANGUAGE = language


def tr(text, **values):
    return (ENGLISH[text] if LANGUAGE == 'en' else text).format(**values)


ENGLISH = {
    '{count} из 50': '{count} of 50',
    'Читаю теги трека…': 'Reading track tags…',
    'Не удалось прочитать название трека. Проверьте теги или имя файла.': 'Could not read the track title. Check its tags or filename.',
    'Файл недоступен. Проверьте путь и подключение к диску.': 'The file is unavailable. Check its path and drive connection.',
    'В YouTube Music ничего не найдено. Проверьте теги.\n\n': 'No matches found on YouTube Music. Check the tags.\n\n',
    'YouTube Music не вернул радио. Попробуйте другой трек или повторите позже.': 'YouTube Music did not return a radio mix. Try another track or try again later.',
    'Выберите трек правой кнопкой мыши в Проводнике.': 'Right-click a track in File Explorer to create a radio mix.',
    'Не удалось получить подборку. Проверьте доступ к music.youtube.com и повторите попытку.\n\n': 'Could not create the mix. Check access to music.youtube.com and try again.\n\n',
    'Получено {count} из 50 треков. Открыть эту подборку?': 'Found {count} of 50 tracks. Open this mix?',
    'Не удалось открыть ссылку. Проверьте браузер по умолчанию в параметрах Windows.': 'Could not open the link. Check the default browser in Windows Settings.',
    'Обложка трека': 'Track artwork',
    'Создать радио из трека': 'Create radio from a track',
    'Выберите MP3, FLAC, M4A или AAC, в том числе на подключённом NAS.': 'Choose an MP3, FLAC, M4A or AAC file, including from a connected NAS.',
    'Выбрать трек…': 'Choose a track…',
    'Открыть': 'Open',
    'Отмена': 'Cancel',
    'Подборка уже собирается. Дождитесь завершения.': 'A mix is already being created. Please wait until it finishes.',
    'Выберите один аудиофайл для создания радио.': 'Select one audio file to create a radio mix.',
    'Поддерживаются MP3, FLAC, M4A и AAC.': 'Supported formats: MP3, FLAC, M4A and AAC.',
    'Не удалось собрать радио': 'Could not create the radio mix',
    'Выберите другой трек или повторите попытку.': 'Choose another track or try again.',
    'Радио готово': 'Your radio mix is ready',
    'Собрано треков: {count}.': 'Tracks collected: {count}.',
    'Не удалось открыть ссылку. Проверьте браузер по умолчанию.': 'Could not open the link. Check the default browser.',
    'Завершить Track Radio': 'Quit Track Radio',
}
