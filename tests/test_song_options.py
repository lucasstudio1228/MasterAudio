"""Cài đặt riêng từng bài khi tạo Mix Set / Track lẻ (2026-11-29)."""
import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from sqlmodel import Session, select

from backend import batch_service
from backend.models import CoverSettings, Project, SourceSong
from backend.song_options import effective, parse_song_options, source_fields
from tests.test_cover_singles_batch import NoStartThread, _Db


class ParseTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual({}, parse_song_options(""))
        self.assertEqual({}, parse_song_options(None))

    def test_keeps_only_songs_with_options(self):
        raw = json.dumps([
            {"line": "  Bai  Mot - Ca Si ", "music_style": "Deep House", "cover_style": "Remix"},
            {"line": "Bai Hai - Ca Si"},
            {"line": "Bai Ba - Ca Si", "featured_instrument": ""},
            {"line": "Bai Bon - Ca Si", "featured_instrument": None, "theme": "mưa  đêm"},
        ])
        out = parse_song_options(raw)
        self.assertEqual({
            "Bai Mot - Ca Si": {"music_style": "Deep House", "cover_style": "remix"},
            "Bai Ba - Ca Si": {"featured_instrument": ""},
            "Bai Bon - Ca Si": {"theme": "mưa đêm"},
        }, out)

    def test_rejects_bad_data(self):
        for raw in ("{bad", json.dumps({"a": 1}), json.dumps(["x"]),
                    json.dumps([{"line": "A - B", "cover_style": "rock"}]),
                    json.dumps([{"line": "A - B", "theme": "a\nb"}]),
                    json.dumps([{"line": "A - B", "music_style": "x" * 61}])):
            with self.assertRaises(ValueError, msg=raw):
                parse_song_options(raw)

    def test_source_fields_and_effective(self):
        f = source_fields(None, "__no_creative_instrument__")
        self.assertEqual("__no_creative_instrument__", f["featured_instrument"])
        self.assertEqual("", f["song_music_style"])
        f = source_fields({"featured_instrument": "Saxophone", "music_style": "Lofi"}, "")
        self.assertEqual(("Saxophone", "Lofi"), (f["featured_instrument"], f["song_music_style"]))
        src = SimpleNamespace(song_music_style="Lofi", song_theme="", song_cover_style="acoustic")
        self.assertEqual(("Lofi", "chung", "acoustic"), effective(src, "Ballad", "chung", "ballad"))
        self.assertEqual(("Ballad", "chung", "ballad"),
                         effective(SimpleNamespace(), "Ballad", "chung", "ballad"))


class CreateWithOptionsTests(unittest.TestCase):
    def _cleanup(self, result):
        batch_service._threads.pop(result["batch_key"], None)
        batch_service._cancel_flags.pop(result["batch_key"], None)

    def test_singles_apply_per_song(self):
        opts = parse_song_options(json.dumps([
            {"line": "Bai Mot - Ca Si", "music_style": "Deep House", "cover_style": "remix",
             "featured_instrument": "Saxophone", "theme": "mưa đêm"},
        ]))
        with _Db() as db, patch.object(batch_service, "engine", db.engine), \
                patch.object(batch_service.threading, "Thread", NoStartThread):
            result = batch_service.create_cover_singles(
                song_lines=["Bai Mot - Ca Si", "Bai Hai - Ca Si"],
                music_style="Ballad", video_style="real", song_options=opts)
            self._cleanup(result)
            with Session(db.engine) as s:
                p1, p2 = s.exec(select(Project).order_by(Project.id)).all()
                self.assertEqual(("Deep House", "Ballad"), (p1.music_style, p2.music_style))
                src1 = s.exec(select(SourceSong).where(SourceSong.project_id == p1.id)).one()
                src2 = s.exec(select(SourceSong).where(SourceSong.project_id == p2.id)).one()
                self.assertEqual(("Saxophone", "remix", "mưa đêm"),
                                 (src1.featured_instrument, src1.song_cover_style, src1.song_theme))
                self.assertEqual("", src2.song_music_style)
                cs = s.exec(select(CoverSettings).where(CoverSettings.project_id == p1.id)).one()
                self.assertEqual("remix", cs.cover_style)
                self.assertIsNone(s.exec(select(CoverSettings).where(
                    CoverSettings.project_id == p2.id)).first())

    def test_mixset_stores_on_source(self):
        opts = parse_song_options(json.dumps([
            {"line": "Bai Hai - Ca Si", "music_style": "Lofi", "featured_instrument": "Piano"},
        ]))
        with _Db() as db, patch.object(batch_service, "engine", db.engine), \
                patch.object(batch_service.threading, "Thread", NoStartThread):
            result = batch_service.create_cover_mixset(
                name="Mix Thu", song_lines=["Bai Mot - Ca Si", "Bai Hai - Ca Si"],
                music_style="Ballad", video_style="real", song_options=opts)
            self._cleanup(result)
            with Session(db.engine) as s:
                rows = {r.query: r for r in s.exec(select(SourceSong)).all()}
                self.assertEqual(("Lofi", "Piano"), (rows["Bai Hai - Ca Si"].song_music_style,
                                                      rows["Bai Hai - Ca Si"].featured_instrument))
                self.assertEqual("", rows["Bai Mot - Ca Si"].song_music_style)


if __name__ == "__main__":
    unittest.main()
