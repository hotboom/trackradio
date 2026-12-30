"""Offline regression tests. No network or audio downloads."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from mutagen.id3 import ID3, TIT2, TPE1, APIC

import radio


class TestRadio(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.track = Path(directory.name) / "01. Группа — Моя_песня.aac"
        self.track.touch()

    def test_filename(self):
        self.assertEqual(radio.metadata(self.track)[:2], ("Группа", "Моя песня"))

    def test_tags_take_priority(self):
        tags = ID3()
        tags.add(TPE1(encoding=3, text="Band"))
        tags.add(TIT2(encoding=3, text="Song"))
        tags.save(self.track)
        self.assertEqual(radio.metadata(self.track)[:2], ("Band", "Song"))

    def test_phrase_rotation(self):
        phrase = radio.radio_phrase()
        self.assertTrue(radio.is_radio_phrase(phrase))
        self.assertNotEqual(radio.radio_phrase(phrase), phrase)

    def test_progress_count(self):
        self.assertIsNone(radio.progress_count('Ищу в YouTube Music…'))
        self.assertEqual(radio.progress_count('Мотаем кассеты…  ·  1 из 50'), 1)
        self.assertEqual(radio.progress_count('Мотаем кассеты…  ·  50 из 50'), 50)

    def test_embedded_artwork(self):
        self.assertIsNone(radio.artwork(self.track))
        tags = ID3()
        tags.add(APIC(mime='image/png', type=3, data=b'local cover'))
        tags.save(self.track)
        self.assertEqual(radio.artwork(self.track), b'local cover')

    @patch("ytmusicapi.YTMusic")
    def test_playlist(self, factory):
        yt = factory.return_value
        seed = "a0000000000"
        yt.search.return_value = [{"title": "Моя песня", "artists": [{"name": "Группа"}],
                                   "videoId": seed}]
        yt.get_watch_playlist.return_value = {"tracks": [
            {"videoId": seed}, {"videoId": "invalid"},
            {"videoId": "unavailable", "isAvailable": False},
            *[{"videoId": f"a{i:010d}"} for i in range(60)]
        ]}
        updates = []
        url, count = radio.build(self.track, lambda *args: updates.append(args))
        self.assertEqual(count, 50)
        self.assertEqual(url, "https://www.youtube.com/watch_videos?video_ids=" +
                         ",".join(f"a{i:010d}" for i in range(50)))
        yt.get_watch_playlist.assert_called_once_with(videoId=seed, radio=True, limit=50)
        self.assertTrue(radio.is_radio_phrase(updates[0][0]))
        self.assertEqual(radio.progress_count(updates[-1][0]), 50)

    @patch("ytmusicapi.YTMusic")
    def test_empty_search(self, factory):
        factory.return_value.search.return_value = []
        with self.assertRaises(radio.Problem):
            radio.build(self.track, lambda *_: None)


if __name__ == "__main__":
    unittest.main()
