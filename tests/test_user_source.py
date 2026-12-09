"""Nhạc gốc người dùng tự tải (2026-12-10): bỏ bước tool tự tìm/tải nhạc,
các bước sau (lời, tempo, Suno…) vẫn chạy."""
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from sqlmodel import Session, SQLModel, create_engine, select

from backend import batch_service
from backend.cover import nct_jobs, user_source
from backend.models import Project, SourceSong
from backend.video import config as vconfig
from tests.test_cover_singles_batch import NoStartThread


class _Env:
    """DB + thư mục media + vùng tạm riêng cho từng test (không đụng dữ liệu thật)."""

    def __init__(self, case: unittest.TestCase):
        tmp = TemporaryDirectory(prefix="user-source-test-")
        case.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.engine = create_engine(f"sqlite:///{self.root / 's.sqlite'}")
        SQLModel.metadata.create_all(self.engine)
        case.addCleanup(self.engine.dispose)
        self.media = self.root / "media"
        self.data = self.root / "data"
        for target, attr, value in (
                (vconfig, "MEDIA_ROOT", self.media),
                (user_source, "DATA_DIR", self.data),
                (nct_jobs, "engine", self.engine),
                (batch_service, "engine", self.engine)):
            p = mock.patch.object(target, attr, value)
            p.start()
            case.addCleanup(p.stop)

    def audio(self, name="bai.mp3", data=b"ID3fake-audio") -> Path:
        p = self.root / "upload" / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        return p

    def source(self, **kw) -> tuple[int, int]:
        with Session(self.engine) as s:
            project = Project(name="Thu Nghiem")
            s.add(project)
            s.flush()
            src = SourceSong(project_id=project.id, position=1,
                             query=kw.pop("query", "Chiếc Lá Mùa Đông - Bằng Kiều"), **kw)
            s.add(src)
            s.commit()
            return project.id, src.id


class ParseMapTests(unittest.TestCase):
    def test_parse(self):
        raw = json.dumps([{"line": "  Bai  A - Ca Si ", "index": 1}, {"line": "B - C", "index": 0}])
        self.assertEqual({"Bai A - Ca Si": 1, "B - C": 0}, user_source.parse_audio_map(raw, 2))
        self.assertEqual({}, user_source.parse_audio_map("", 0))

    def test_rejects_bad(self):
        for raw, n in (("{x", 1), (json.dumps({"a": 1}), 1),
                       (json.dumps([{"line": "A - B", "index": 3}]), 1),
                       (json.dumps([{"line": "A - B", "index": 0},
                                    {"line": "C - D", "index": 0}]), 1)):
            with self.assertRaises(ValueError, msg=raw):
                user_source.parse_audio_map(raw, n)

    def test_check_ext(self):
        self.assertEqual(".flac", user_source.check_ext("Bài.FLAC"))
        with self.assertRaises(user_source.UserAudioError):
            user_source.check_ext("bai.txt")


class AttachTests(unittest.TestCase):
    def test_attach_sets_fields_and_parks_old_file(self):
        env = _Env(self)
        pid, sid = env.source()
        with Session(env.engine) as s:
            src = s.get(SourceSong, sid)
            folder = nct_jobs.source_dir(pid, "Thu Nghiem")
            folder.mkdir(parents=True)
            old = folder / "Sai Bai - Ca Si Khac.mp3"
            old.write_bytes(b"old")
            src.file_path, src.quality, src.nct_url = str(old), "high", "https://x/y"
            src.lyrics_text, src.suno_song_ids = "câu 1\ncâu 2", "abc"
            dest = user_source.attach(src, "Thu Nghiem", env.audio(), "Đúng bài.mp3")
            s.add(src)
            s.commit()
            s.refresh(src)
            self.assertTrue(dest.is_file())
            self.assertEqual(folder.resolve(), dest.parent.resolve())
            self.assertTrue(src.user_audio)
            self.assertEqual(("user", "Chiếc Lá Mùa Đông", "Bằng Kiều", ""),
                             (src.quality, src.title, src.artist, src.nct_url))
            self.assertEqual("câu 1\ncâu 2", src.lyrics_text)       # giữ lời
            self.assertEqual(("", ""), (src.suno_song_ids, src.tempo_file_path))
            self.assertFalse(old.exists())                          # cất, không xoá
            self.assertTrue((folder / user_source.REPLACED_DIR / old.name).is_file())

    def test_attach_rejects_empty_file(self):
        env = _Env(self)
        _, sid = env.source()
        with Session(env.engine) as s:
            src = s.get(SourceSong, sid)
            with self.assertRaises(user_source.UserAudioError):
                user_source.attach(src, "Thu Nghiem", env.audio(data=b""), "a.mp3")


class ProcessTests(unittest.TestCase):
    def _no_search(self):
        boom = AssertionError("không được tự tìm/tải nhạc")
        for target, attr in ((nct_jobs.nct, "find_and_open"),
                             (nct_jobs.audio_sources, "download_fallback"),
                             (nct_jobs.nct, "download")):
            p = mock.patch.object(target, attr, side_effect=boom)
            p.start()
            self.addCleanup(p.stop)

    def _attached(self, env, lyrics=""):
        pid, sid = env.source(lyrics_text=lyrics)
        with Session(env.engine) as s:
            src = s.get(SourceSong, sid)
            user_source.attach(src, "Thu Nghiem", env.audio(), "x.mp3")
            s.add(src)
            s.commit()
        return sid

    def test_skips_search_and_exports_tempo(self):
        env = _Env(self)
        self._no_search()
        sid = self._attached(env, lyrics="câu một\ncâu hai")
        self.assertFalse(nct_jobs._needs_browser(sid))
        with mock.patch.object(nct_jobs, "_ensure_tempo_export",
                               return_value=Path("t.wav")) as tempo_export:
            nct_jobs._process(sid, None, None)
        tempo_export.assert_called_once()
        with Session(env.engine) as s:
            src = s.get(SourceSong, sid)
            self.assertEqual(("done", None), (src.status, src.error))
            self.assertEqual(("Chiếc Lá Mùa Đông", "Bằng Kiều"), (src.title, src.artist))
            self.assertTrue(src.user_audio and Path(src.file_path).is_file())

    def test_finds_lyrics_without_downloading(self):
        env = _Env(self)
        self._no_search()
        sid = self._attached(env)
        self.assertTrue(nct_jobs._needs_browser(sid))     # thiếu lời → cần trình duyệt
        got = {"lyrics": "câu một\ncâu hai", "lyrics_source": "web"}
        with mock.patch.object(nct_jobs, "_web_lyrics", return_value=got) as web, \
                mock.patch("backend.cover.align.expand_source_lyrics_from_audio",
                           side_effect=lambda p, text, log=None: text), \
                mock.patch.object(nct_jobs, "_ensure_tempo_export", return_value=None):
            nct_jobs._process(sid, object(), None)
        web.assert_called_once()
        self.assertEqual("", web.call_args.args[1]["url"])
        with Session(env.engine) as s:
            src = s.get(SourceSong, sid)
            self.assertEqual("done", src.status)
            self.assertEqual("câu một\ncâu hai", src.lyrics_text)
            self.assertEqual("", src.nct_url)

    def test_no_lyrics_skips_but_keeps_file(self):
        env = _Env(self)
        self._no_search()
        sid = self._attached(env)
        with mock.patch.object(nct_jobs, "_web_lyrics", return_value={}):
            nct_jobs._process(sid, object(), None)
        with Session(env.engine) as s:
            src = s.get(SourceSong, sid)
            self.assertEqual("skipped_no_lyrics", src.status)
            self.assertTrue(src.user_audio and Path(src.file_path).is_file())

    def test_missing_file_fails_clearly(self):
        env = _Env(self)
        self._no_search()
        sid = self._attached(env, lyrics="câu")
        with Session(env.engine) as s:
            Path(s.get(SourceSong, sid).file_path).unlink()
        nct_jobs._process(sid, None, None)
        with Session(env.engine) as s:
            src = s.get(SourceSong, sid)
            self.assertEqual(("failed", nct_jobs.USER_FILE_MISSING), (src.status, src.error))


class CreateBatchTests(unittest.TestCase):
    def test_mixset_attaches_files_before_worker(self):
        env = _Env(self)
        staged = env.audio("0.flac")
        with mock.patch.object(batch_service.threading, "Thread", NoStartThread):
            result = batch_service.create_cover_mixset(
                name="Mix Thu", song_lines=["Bai A - Ca Si", "Bai B - Ca Si"],
                music_style="Ballad", video_style="real",
                audio_files={"Bai B - Ca Si": (staged, "Bài B đúng.flac")})
        batch_service._threads.pop(result["batch_key"], None)
        batch_service._cancel_flags.pop(result["batch_key"], None)
        with Session(env.engine) as s:
            a, b = s.exec(select(SourceSong).order_by(SourceSong.position)).all()
            self.assertFalse(a.user_audio)
            self.assertEqual("", a.file_path)
            self.assertTrue(b.user_audio)
            self.assertTrue(Path(b.file_path).is_file())
            self.assertTrue(b.file_path.endswith(".flac"))
            self.assertEqual("queued", b.status)
        self.assertFalse(staged.exists())                 # đã chuyển vào nhac_goc


class ApiTests(unittest.TestCase):
    def setUp(self):
        from fastapi.testclient import TestClient

        from backend.database import get_session
        from backend.main import app

        self.env = _Env(self)
        self.submit = mock.patch.object(nct_jobs, "submit", return_value=1).start()
        self.addCleanup(mock.patch.stopall)

        def _session():
            with Session(self.env.engine) as s:
                yield s

        app.dependency_overrides[get_session] = _session
        self.addCleanup(app.dependency_overrides.pop, get_session, None)
        self.client = TestClient(app)

    def test_upload_original_then_rename_keeps_file(self):
        _, sid = self.env.source()
        r = self.client.post(f"/api/sources/{sid}/original",
                             files={"file": ("Đúng bài.mp3", b"ID3audio", "audio/mpeg")},
                             data={"start": "true"})
        self.assertEqual(200, r.status_code, r.text)
        out = r.json()
        self.assertTrue(out["user_audio"])
        self.assertTrue(out["has_file"])
        self.assertEqual("user", out["quality"])
        self.submit.assert_called_once_with([sid])
        r = self.client.put(f"/api/sources/{sid}", json={"query": "Chiếc Lá Mùa Đông - Thanh Lam"})
        self.assertEqual(200, r.status_code, r.text)
        out2 = r.json()
        self.assertTrue(out2["user_audio"] and out2["has_file"])
        self.assertEqual("Thanh Lam", out2["artist"])
        self.assertEqual(1, self.submit.call_count)          # không tìm/tải lại
        # Tạm thời staging đã được dọn
        staging = self.env.data / user_source.STAGING_ROOT
        self.assertEqual([], list(staging.iterdir()) if staging.exists() else [])

    def test_upload_rejects_non_audio(self):
        _, sid = self.env.source()
        r = self.client.post(f"/api/sources/{sid}/original",
                             files={"file": ("loi.txt", b"abc", "text/plain")})
        self.assertEqual(400, r.status_code)

    def test_remove_original(self):
        _, sid = self.env.source()
        self.client.post(f"/api/sources/{sid}/original",
                         files={"file": ("a.mp3", b"ID3audio", "audio/mpeg")},
                         data={"start": "false"})
        self.submit.assert_not_called()
        r = self.client.delete(f"/api/sources/{sid}/original")
        self.assertEqual(200, r.status_code, r.text)
        self.assertFalse(r.json()["user_audio"])
        self.assertFalse(r.json()["has_file"])

    def test_from_list_with_own_audio(self):
        listing = "Bai A - Ca Si\nBai B - Ca Si\n".encode("utf-8")
        r = self.client.post(
            "/api/projects/from-list",
            files=[("file", ("ds.txt", listing, "text/plain")),
                   ("audio_files", ("b.m4a", b"audio-b", "audio/mp4"))],
            data={"kind": "mixset", "name": "Mix Tu Tai", "music_style": "Ballad",
                  "source_audio_map": json.dumps([{"line": "Bai B - Ca Si", "index": 0}])})
        self.assertEqual(200, r.status_code, r.text)
        self.assertEqual(1, r.json()["own_audio"])
        with Session(self.env.engine) as s:
            rows = s.exec(select(SourceSong).order_by(SourceSong.position)).all()
            self.assertEqual([False, True], [x.user_audio for x in rows])
            self.assertEqual("stopped", rows[1].status)
            self.assertTrue(Path(rows[1].file_path).is_file())

    def test_from_list_rejects_bad_map(self):
        r = self.client.post(
            "/api/projects/from-list",
            files=[("file", ("ds.txt", b"Bai A - Ca Si\n", "text/plain"))],
            data={"kind": "mixset", "name": "X", "music_style": "Ballad",
                  "source_audio_map": json.dumps([{"line": "Bai A - Ca Si", "index": 0}])})
        self.assertEqual(422, r.status_code)


class MigrationTests(unittest.TestCase):
    def test_column_added(self):
        import sqlite3

        from backend import migrations
        with TemporaryDirectory() as tmp:
            db = Path(tmp) / "m.sqlite"
            conn = sqlite3.connect(str(db))
            conn.execute("CREATE TABLE sourcesong (id INTEGER PRIMARY KEY, query TEXT)")
            conn.commit()
            conn.close()
            with mock.patch.object(migrations, "DB_PATH", db):
                migrations.migrate_add_sourcesong_user_audio()
                migrations.migrate_add_sourcesong_user_audio()      # chạy lại an toàn
            conn = sqlite3.connect(str(db))
            cols = [r[1] for r in conn.execute("PRAGMA table_info(sourcesong)")]
            conn.close()
            self.assertIn("user_audio", cols)

if __name__ == "__main__":
    unittest.main()
