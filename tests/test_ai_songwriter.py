"""Kiểu làm nhạc «Sáng tác bằng ChatGPT» (2026-11-29): ChatGPT lên ý tưởng +
viết lời có vần, Suno Create bài mới từ đầu (không Cover/Editor/bài gốc)."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from sqlmodel import Session, SQLModel, create_engine, select

from backend import batch_service
from backend.cover import ai_songwriter, nct_jobs, suno_cover, suno_jobs
from backend.models import BatchRun, Project, SourceSong

LYRICS = "\n".join([
    "[Verse 1]", "Chiều mưa rơi trên phố vắng", "Em đi qua ô cửa xanh",
    "Gió mang theo câu hát nhẹ", "Anh đứng chờ bên hiên tranh",
    "[Pre-Chorus]", "Lòng ơi sao còn bối rối", "Tim ơi sao mãi mong chờ",
    "[Chorus]", "Mưa ơi xin đừng vội tạnh", "Cho anh giữ lại bóng hình",
    "Mưa ơi xin đừng vội tạnh", "Cho em ở lại bên mình",
    "[Verse 2]", "Ly cà phê đã nguội lạnh", "Trang thư cũ vẫn chưa gần",
    "[Outro]", "Mưa ơi đừng tạnh",
])


def _resp(obj):
    msg = SimpleNamespace(content=json.dumps(obj, ensure_ascii=False))
    return SimpleNamespace(choices=[SimpleNamespace(message=msg)])


class FakeClient:
    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kw):
        self.calls.append(kw)
        return _resp(self.replies.pop(0))


CFG = SimpleNamespace(api_key="test-key", model="gpt-4o-mini")


class SongwriterTests(unittest.TestCase):
    def test_uses_chatgpt_web_not_api_key(self):
        # Phần Suno dùng ChatGPT WEB (2026-11-30): không cần API key, không mở trình
        # duyệt khi chưa hỏi.
        from backend.cover.chatgpt_web import ChatGPTWebSession
        client, model = ai_songwriter._client_and_model(SimpleNamespace(api_key=""))
        self.assertIsInstance(client, ChatGPTWebSession)
        self.assertEqual("chatgpt-web", model)
        self.assertIsNone(client._pool)
        client.close()

    def test_web_reply_parsed_and_web_error_is_clear(self):
        from backend.cover.chatgpt_web import ChatGPTWebError

        class Web:
            def __init__(self, reply=None, exc=None):
                self.reply, self.exc, self.prompts, self.closed = reply, exc, [], 0

            def ask(self, prompt):
                self.prompts.append(prompt)
                if self.exc:
                    raise self.exc
                return self.reply

            def close(self):
                self.closed += 1

        web = Web('```json\n{"songs": [{"title": "Mưa Phố", "concept": "a", '
                  '"vocal_gender": "female"}]}\n```')
        with mock.patch.object(ai_songwriter, "_client_and_model",
                               return_value=(web, "chatgpt-web")):
            out = ai_songwriter.plan_concepts(1, "mưa", music_style="Ballad")
        self.assertEqual(("Mưa Phố", "female"), (out[0]["title"], out[0]["vocal_gender"]))
        self.assertIn("theme", web.prompts[0])
        self.assertEqual(1, web.closed)                  # đóng cửa sổ ChatGPT sau khi xong
        bad = Web(exc=ChatGPTWebError("Chưa đăng nhập"))
        with mock.patch.object(ai_songwriter, "_client_and_model",
                               return_value=(bad, "chatgpt-web")):
            with self.assertRaisesRegex(ai_songwriter.SongwriterError,
                                        ai_songwriter.WEB_UNAVAILABLE):
                ai_songwriter.write_song({"title": "X"})
        self.assertEqual(1, bad.closed)

    def test_plan_concepts_dedupes_and_fills_count(self):
        fake = FakeClient([{"songs": [
            {"title": "Mưa Đừng Tạnh", "concept": "a", "vocal_gender": "nam"},
            {"title": "mưa đừng tạnh", "concept": "trùng"},
        ]}])
        with mock.patch.object(ai_songwriter, "_client_and_model",
                               return_value=(fake, "m")):
            out = ai_songwriter.plan_concepts(2, "mưa chiều", music_style="Ballad",
                                              api_config=CFG)
        self.assertEqual(2, len(out))
        self.assertEqual("male", out[0]["vocal_gender"])
        self.assertNotEqual(out[0]["title"].casefold(), out[1]["title"].casefold())
        self.assertIn("theme", fake.calls[0]["messages"][1]["content"])

    def test_write_song_drafts_then_revises(self):
        fake = FakeClient([
            {"title": "Nháp", "lyrics": "[Verse 1]\nmột câu", "vocal_gender": "male"},
            {"title": "Mưa Đừng Tạnh", "lyrics": LYRICS, "vocal_gender": "male",
             "rhyme_scheme": "ABAB", "hook": "Mưa ơi xin đừng vội tạnh"},
        ])
        with mock.patch.object(ai_songwriter, "_client_and_model",
                               return_value=(fake, "m")):
            song = ai_songwriter.write_song({"title": "Mưa", "concept": "x"},
                                            music_style="Ballad", api_config=CFG)
        self.assertEqual("Mưa Đừng Tạnh", song["title"])
        self.assertEqual("male", song["vocal_gender"])
        self.assertIn("[Chorus]", song["lyrics"])
        self.assertIn("Mưa ơi xin đừng vội tạnh", song["lyrics"])   # dấu cách tự nhiên
        self.assertNotIn("_", song["lyrics"])
        # lượt 2 là bước tự soát, có gửi lỗi kiểm tra cục bộ của bản nháp
        review_payload = json.loads(fake.calls[1]["messages"][1]["content"])
        self.assertTrue(review_payload["local_check_errors"])
        self.assertIn("vần", fake.calls[0]["messages"][0]["content"])

    def test_write_song_rejects_unusable_lyrics(self):
        bad = {"title": "X", "lyrics": "[Verse 1]\nmột câu"}
        fake = FakeClient([bad, bad])
        with mock.patch.object(ai_songwriter, "_client_and_model",
                               return_value=(fake, "m")):
            with self.assertRaisesRegex(ai_songwriter.SongwriterError, "Chorus"):
                ai_songwriter.write_song({"title": "X"}, api_config=CFG)

    def test_validate_lyrics_ok(self):
        self.assertEqual([], ai_songwriter.validate_lyrics(LYRICS))

    def test_odd_tags_are_canonicalized(self):
        raw = "[Final Chorus]\nA b\n[Verse 1 - Soft]\nc\n[Spoken]\nd\n[Pre-Chorus 2]\ne"
        out = ai_songwriter._normalize_lyrics(raw)
        self.assertIn("[Chorus]", out)
        self.assertIn("[Verse 1]", out)
        self.assertIn("[Pre-Chorus]", out)
        self.assertNotIn("Final", out)
        self.assertNotIn("Soft", out)
        self.assertNotIn("[Spoken]", out)
        self.assertIn("d", out.split("\n"))

    def test_final_chorus_tag_is_not_counted_as_sung_words(self):
        # Lỗi thật 29/11: «[Final Chorus]» bị coi là lời → Director báo lệch từ 3 lần.
        from backend.cover.music_director import clean_raw_lyrics_for_director
        clean = clean_raw_lyrics_for_director("[Chorus]\nTôi hát say\n[Final Chorus]\nNhững dư âm")
        self.assertNotIn("final", clean.lower())
        self.assertNotIn("chorus", clean.lower())


class PrepareOriginalTests(unittest.TestCase):
    def _drv(self):
        page = SimpleNamespace(url="https://suno.com/create", evaluate=lambda *a: None)
        drv = suno_cover.CoverDriver(page, dry_run=True, selectors={})
        for name in ("open_create_page", "read_credits", "_prepare_create_form",
                     "select_model", "fill_styles", "fill_title", "fill_song_lyrics",
                     "ensure_more_options", "fill_exclusions", "set_vocal_gender",
                     "set_max_mode", "set_creative_sliders", "check_rejection",
                     "cover_ready", "save_debug", "prepare_editor_source",
                     "_remix_cover_from_library"):
            setattr(drv, name, mock.MagicMock())
        drv.read_credits.return_value = 80
        drv.cover_ready.return_value = False
        return drv

    def test_fills_form_without_upload_or_cover(self):
        drv = self._drv()
        credits = drv.prepare_original(
            "Mưa Đừng Tạnh", LYRICS, "male", 20, styles="Vietnamese Ballad",
            exclusions="rap", sliders={"weirdness": 30, "audio_influence": 90},
            max_mode=False)
        self.assertEqual(80, credits)
        drv.prepare_editor_source.assert_not_called()
        drv._remix_cover_from_library.assert_not_called()
        drv.fill_song_lyrics.assert_called_once_with(LYRICS, natural=True)
        drv.fill_title.assert_called_once_with("Mưa Đừng Tạnh")
        drv.fill_exclusions.assert_called_once_with("rap")
        drv.set_vocal_gender.assert_called_once_with("male")
        drv.set_max_mode.assert_called_once_with(False)
        sliders = drv.set_creative_sliders.call_args[0][0]
        self.assertNotIn("audio_influence", sliders)
        self.assertEqual(30, sliders["weirdness"])

    def test_refuses_when_form_still_has_audio(self):
        drv = self._drv()
        drv.cover_ready.return_value = True
        drv._ui_changed = lambda msg, tag: suno_cover.SunoUIChanged(msg)
        with self.assertRaises(suno_cover.SunoUIChanged):
            drv.prepare_original("T", LYRICS, "male", 20, styles="Ballad")
        drv.fill_song_lyrics.assert_not_called()

    def test_low_credits_stop_before_form(self):
        from backend.video.suno_driver import SunoBudgetError
        drv = self._drv()
        drv.read_credits.return_value = 5
        with self.assertRaises(SunoBudgetError):
            drv.prepare_original("T", LYRICS, "male", 20, styles="Ballad")

    def test_natural_lyrics_keep_spaces(self):
        state = {"text": ""}

        class Loc:
            def get_attribute(self, name): return None
            def click(self): pass
            def evaluate(self, js, text): state["text"] = text
            def inner_text(self): return state["text"]

        page = SimpleNamespace(url="https://suno.com/create",
                               keyboard=mock.MagicMock())
        drv = suno_cover.CoverDriver(page, dry_run=True, selectors={})
        drv._find = mock.MagicMock(return_value=Loc())
        drv._wait = mock.MagicMock()
        drv.fill_song_lyrics(LYRICS, natural=True)
        self.assertIn("Chiều mưa rơi trên phố vắng", state["text"])
        self.assertNotIn("_", state["text"])


class _Db:
    def __enter__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.engine = create_engine(f"sqlite:///{Path(self.tmp.name) / 'ai.sqlite'}")
        SQLModel.metadata.create_all(self.engine)
        return self

    def __exit__(self, *exc):
        self.engine.dispose()
        self.tmp.cleanup()


class NoStartThread:
    def __init__(self, *a, target=None, **kw): self.target = target
    def start(self): pass
    def is_alive(self): return False


class BatchTests(unittest.TestCase):
    def test_create_ai_songs_makes_single_projects_without_source_song(self):
        concepts = [{"title": "Mưa Đừng Tạnh", "concept": "c1", "mood": "buồn",
                     "pov": "anh", "vocal_gender": "male"},
                    {"title": "Nắng Sân Trường", "concept": "c2", "vocal_gender": "female"}]
        with _Db() as db, mock.patch.object(batch_service, "engine", db.engine), \
                mock.patch.object(batch_service.threading, "Thread", NoStartThread), \
                mock.patch.object(batch_service, "_ai_api_config", return_value=CFG), \
                mock.patch.object(ai_songwriter, "plan_concepts", return_value=concepts):
            res = batch_service.create_ai_songs(
                2, "tuổi học trò", "Ballad", "real", auto_run=False)
            key = res["batch_key"]
            self.assertIs(batch_service._threads[key].target,
                          batch_service._write_ai_lyrics_only)
            batch_service._threads.pop(key, None)
            batch_service._cancel_flags.pop(key, None)
            with Session(db.engine) as s:
                projects = s.exec(select(Project).order_by(Project.id)).all()
                self.assertEqual(["Mưa Đừng Tạnh", "Nắng Sân Trường"],
                                 [p.name for p in projects])
                self.assertEqual({"ai_lyrics"}, {p.music_source for p in projects})
                self.assertEqual({"single"}, {p.kind for p in projects})
                self.assertIn("Cảm xúc: buồn", projects[0].description)
                srcs = s.exec(select(SourceSong).order_by(SourceSong.id)).all()
                self.assertEqual({"ai_original"}, {x.status for x in srcs})
                self.assertEqual(["male", "female"], [x.vocal_gender for x in srcs])
                self.assertEqual({""}, {x.file_path for x in srcs})
                run = s.exec(select(BatchRun)).first()
                params = json.loads(run.params_json)
                self.assertEqual("cover_singles", params["kind"])
                self.assertTrue(params["ai_lyrics"])

    def test_create_requires_theme(self):
        with self.assertRaisesRegex(RuntimeError, "chủ đề"):
            batch_service.create_ai_songs(1, "  ", "Ballad", "real")

    def test_ensure_ai_lyrics_writes_and_renames(self):
        with _Db() as db, mock.patch.object(batch_service, "engine", db.engine), \
                mock.patch.object(batch_service, "_ai_api_config", return_value=CFG):
            with Session(db.engine) as s:
                p = Project(name="Ý tưởng", description="concept", music_source="ai_lyrics",
                            kind="single", music_style="Ballad")
                s.add(p)
                s.flush()
                s.add(SourceSong(project_id=p.id, position=1, query="Ý tưởng",
                                 title="Ý tưởng", status="ai_original"))
                s.commit()
                pid = p.id
            song = {"title": "Mưa Đừng Tạnh", "lyrics": LYRICS, "vocal_gender": "male",
                    "notes": {"rhyme_scheme": "ABAB"}}
            with mock.patch.object(ai_songwriter, "write_song", return_value=song) as ws:
                self.assertTrue(batch_service._ensure_ai_lyrics(pid))
                self.assertTrue(batch_service._ensure_ai_lyrics(pid))   # đã có lời
            ws.assert_called_once()
            with Session(db.engine) as s:
                src = s.exec(select(SourceSong)).first()
                self.assertEqual(LYRICS, src.lyrics_text)
                self.assertEqual("male", src.vocal_gender)
                self.assertEqual("Mưa Đừng Tạnh", s.get(Project, pid).name)

    def test_cover_project_is_not_ai(self):
        with _Db() as db, mock.patch.object(batch_service, "engine", db.engine):
            with Session(db.engine) as s:
                p = Project(name="Cover", description="")
                s.add(p)
                s.commit()
                pid = p.id
            self.assertFalse(batch_service._ensure_ai_lyrics(pid))

    def test_missing_api_key_stops_whole_batch(self):
        with _Db() as db, mock.patch.object(batch_service, "engine", db.engine), \
                mock.patch.object(batch_service, "_ai_api_config",
                                  return_value=SimpleNamespace(api_key="")):
            with Session(db.engine) as s:
                p = Project(name="X", description="c", music_source="ai_lyrics")
                s.add(p)
                s.flush()
                s.add(SourceSong(project_id=p.id, position=1, query="X",
                                 status="ai_original"))
                s.commit()
                pid = p.id
            with self.assertRaises(batch_service._StopAll):
                batch_service._ensure_ai_lyrics(pid)

    def test_nct_never_queues_ai_song(self):
        with _Db() as db, mock.patch.object(nct_jobs, "engine", db.engine):
            with Session(db.engine) as s:
                p = Project(name="X", description="")
                s.add(p)
                s.flush()
                src = SourceSong(project_id=p.id, position=1, query="X",
                                 status="ai_original")
                s.add(src)
                s.commit()
                sid = src.id
            self.assertEqual(0, nct_jobs.submit([sid]))
            with Session(db.engine) as s:
                self.assertEqual("ai_original", s.get(SourceSong, sid).status)


class ProcessOriginalTests(unittest.TestCase):
    """_process với project «ai_lyrics»: không cần file gốc/tempo, gọi
    prepare_original thay vì prepare_cover, rồi Create/tải như thường."""

    def test_original_mode_uses_prepare_original(self):
        from backend.cover import music_director
        from backend.video import config as vconfig

        calls = []

        class Drv:
            def __init__(self, page, **kw):
                self.page, self.debug_dir = page, None

            def prepare_original(self, title, lyrics, gender, credits, **kw):
                calls.append(("original", title, gender, kw.get("styles")))

            def prepare_cover(self, *a, **kw):
                calls.append("cover")

            def save_debug(self, tag):
                return None

        director = SimpleNamespace(
            lyrics=LYRICS, style="Vietnamese Ballad, 70 BPM", exclude_styles="rap",
            vocal_gender="male", sliders={"weirdness": 20}, max_mode=True,
            source="ai", raw_package={"suno": {}})
        with _Db() as db, tempfile.TemporaryDirectory() as media:
            with Session(db.engine) as s:
                p = Project(name="Mưa Đừng Tạnh", description="c",
                            music_source="ai_lyrics", kind="single",
                            music_style="Ballad")
                s.add(p)
                s.flush()
                src = SourceSong(project_id=p.id, position=1, query="Mưa Đừng Tạnh",
                                 title="Mưa Đừng Tạnh", status="ai_original",
                                 lyrics_text=LYRICS, vocal_gender="male")
                s.add(src)
                s.commit()
                sid = src.id
            with mock.patch.object(suno_jobs, "engine", db.engine), \
                    mock.patch.object(vconfig, "MEDIA_ROOT", Path(media)), \
                    mock.patch.object(suno_jobs, "CoverDriver", Drv), \
                    mock.patch.object(suno_jobs, "run_music_director",
                                      return_value=director) as rmd, \
                    mock.patch.object(suno_jobs, "LOGIN_FILE", Path(media) / "l.json"):
                suno_jobs._process(sid, page=object(), dry=True)
            self.assertEqual([("original", "Mưa Đừng Tạnh", "male",
                               "Vietnamese Ballad, 70 BPM")], calls)
            self.assertFalse(rmd.call_args.kwargs["underscore_formatting"])
            with Session(db.engine) as s:
                got = s.get(SourceSong, sid)
                self.assertEqual("tested", got.suno_status, got.suno_error)
        self.assertTrue(music_director)  # import giữ nguyên module


if __name__ == "__main__":
    unittest.main()
