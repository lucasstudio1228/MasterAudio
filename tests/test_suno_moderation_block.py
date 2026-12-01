"""Suno chặn lời SAU khi Create (moderation_failure) → asset 404 (LIVE 2026-12-01).

Bài «Chiếc Lá Mùa Đông»: người dùng sửa lời tay và Create, Suno vẫn tạo 2 bản
trong thư viện nhưng đánh dấu ``error_type = moderation_failure`` → không có nhạc.
Tool phải nhận ra ngay (không tải lại 4 lượt), báo rõ và giữ bài chờ xử lý tay.
"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from backend.cover import suno_jobs
from backend.video.suno_driver import SunoGenerationFailed

ID1 = "5a5b9695-09d3-4ba7-b601-a8a94521be5e"
ID2 = "dbd238bd-7dee-4bd2-adfa-7b641631fefc"


def _song_html(song_id: str, blocked: bool) -> str:
    # Dạng dữ liệu RSC thật của trang suno.com/song/<id> (dấu " bị escape).
    err = (r'\"error_type\":\"moderation_failure\",\"error_message\":\"Your lyrics '
           r'contain copyrighted material. Please change it and try again.\",'
           if blocked else r'\"error_type\":null,')
    return (r'<script>self.__next_f.push([1,"{\"is_verified\":false,\"id\":\"'
            + song_id + r'\",\"audio_url\":\"https://studio-api.prod.suno.com/api/forbidden\",'
            r'\"metadata\":{\"tags\":\"Blues\",\"is_max_mode\":true,' + err
            + r'\"task\":\"cover\"}}"])</script>')


class _Page:
    def __init__(self, blocked: bool):
        self.blocked = blocked
        self.url = "https://suno.com/create"
        self.gotos: list[str] = []

    def goto(self, url, **_kw):
        self.gotos.append(url)
        self.url = url

    def content(self):
        sid = self.url.rsplit("/", 1)[-1]
        return _song_html(sid, self.blocked)


class _Drv:
    def __init__(self, blocked: bool):
        self.page = _Page(blocked)
        self.waits: list[int] = []
        self.calls: list[str] = []

    def download_asset_wav(self, song_id, dest):
        self.calls.append(song_id)
        raise RuntimeError("HTTP Error 404: Not Found")

    def _wait(self, ms):
        self.waits.append(ms)

    def close_extra_tabs(self):
        pass


class ModerationBlockTests(unittest.TestCase):
    def test_parse_blocked_and_normal_clip(self):
        self.assertIn("bản quyền", suno_jobs.clip_error_from_html(_song_html(ID1, True), ID1))
        self.assertEqual(suno_jobs.clip_error_from_html(_song_html(ID1, False), ID1), "")
        # Lỗi của bài KHÁC trên trang không được gán nhầm cho ID này
        self.assertEqual(suno_jobs.clip_error_from_html(_song_html(ID2, True), ID1), "")

    def test_blocked_clips_fail_fast_with_clear_message(self):
        drv = _Drv(blocked=True)
        logs: list[str] = []
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(SunoGenerationFailed) as cm:
                suno_jobs._download_all(drv, [ID1, ID2], Path(d), "Chiếc Lá Mùa Đông",
                                        logs.append)
        self.assertIn("bản quyền", str(cm.exception))
        self.assertIn("ký tự ẩn", str(cm.exception))
        self.assertEqual(drv.calls, [ID1, ID2])    # mỗi ID chỉ thử 1 lần
        self.assertEqual(drv.waits, [])            # không chờ 60 giây tải lại
        self.assertTrue(any("không có nhạc để tải" in m for m in logs))

    def test_plain_404_without_error_still_retries(self):
        drv = _Drv(blocked=False)
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(RuntimeError) as cm:
                suno_jobs._download_all(drv, [ID1], Path(d), "Bài", lambda _m: None)
        self.assertNotIsInstance(cm.exception, SunoGenerationFailed)
        self.assertEqual(len(drv.calls), suno_jobs.DOWNLOAD_PASSES)


if __name__ == "__main__":
    unittest.main()
