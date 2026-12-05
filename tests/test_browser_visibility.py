"""Ẩn/Hiện trình duyệt tự động + popup cần người dùng (2026-12-05)."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from backend.video import browser_visibility as bv


class _Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        p = Path(self.tmp.name) / "browser_visibility.json"
        self._patch = mock.patch.object(bv, "_state_path", return_value=p)
        self._patch.start()
        bv._state = None
        bv._attention.clear()
        self.path = p

    def tearDown(self):
        self._patch.stop()
        bv._state = None
        bv._attention.clear()
        self.tmp.cleanup()


class LaunchArgsTest(_Base):
    BASE = ["--start-maximized", "--disable-blink-features=AutomationControlled"]

    def test_default_is_hidden(self):
        self.assertTrue(bv.is_hidden())

    @unittest.skipUnless(sys.platform == "win32", "chỉ Windows")
    def test_hidden_opens_offscreen(self):
        args = bv.launch_args(self.BASE)
        self.assertNotIn("--start-maximized", args)
        pos = [a for a in args if a.startswith("--window-position=")]
        self.assertEqual(len(pos), 1)
        x = int(pos[0].split("=")[1].split(",")[0])
        import ctypes
        left = ctypes.windll.user32.GetSystemMetrics(76)   # mép trái màn hình ảo
        self.assertLessEqual(x + bv.HIDDEN_SIZE[0], left)   # nằm hẳn ngoài màn hình
        for a in bv.KEEP_AWAKE_ARGS:
            self.assertIn(a, args)
        # Không đè danh sách --disable-features của Playwright.
        self.assertFalse(any(a.startswith("--disable-features") for a in args))

    def test_shown_keeps_maximized(self):
        with mock.patch.object(bv, "apply", return_value=0):
            bv.set_hidden(False)
        args = bv.launch_args(self.BASE)
        self.assertIn("--start-maximized", args)
        self.assertFalse(any(a.startswith("--window-position=") for a in args))
        self.assertIn("--disable-blink-features=AutomationControlled", args)

    def test_choice_is_saved(self):
        with mock.patch.object(bv, "apply", return_value=0), \
                mock.patch.object(bv, "ensure_watcher"):
            bv.set_hidden(False)
            bv._state = None
            self.assertFalse(bv.is_hidden())
            bv.set_hidden(True)
            bv._state = None
            self.assertTrue(bv.is_hidden())
        self.assertTrue(self.path.exists())


class AttentionTest(_Base):
    def test_queue_and_since(self):
        a = bv.notify_attention("  Suno   cần tick captcha  ")
        b = bv.notify_attention("")
        self.assertEqual(a["message"], "Suno cần tick captcha")
        self.assertTrue(b["message"])          # thông báo mặc định
        self.assertEqual([x["id"] for x in bv.attention(a["id"])], [b["id"]])

    def test_keeps_last_20(self):
        for i in range(30):
            bv.notify_attention(f"m{i}")
        items = bv.attention()
        self.assertEqual(len(items), 20)
        self.assertEqual(items[-1]["message"], "m29")


class _FakePage:
    def bring_to_front(self):
        pass

    @property
    def context(self):
        raise RuntimeError("không có CDP")

    def evaluate(self, *_a):
        raise RuntimeError("trang đã đóng")


class RaiseWindowTest(_Base):
    @unittest.skipUnless(sys.platform == "win32", "chỉ Windows")
    def test_hidden_only_notifies(self):
        from backend.video.window_focus import raise_page_window
        with mock.patch("backend.video.window_focus._force_foreground") as ff:
            how = raise_page_window(_FakePage(), "Suno cần đăng nhập")
        self.assertEqual(how, "hidden")
        ff.assert_not_called()
        self.assertEqual(bv.attention()[-1]["message"], "Suno cần đăng nhập")

    @unittest.skipUnless(sys.platform == "win32", "chỉ Windows")
    def test_shown_behaves_as_before(self):
        from backend.video.window_focus import raise_page_window
        with mock.patch.object(bv, "apply", return_value=0):
            bv.set_hidden(False)
        self.assertEqual(raise_page_window(_FakePage(), "x"), "tab-only")
        self.assertEqual(bv.attention(), [])


class RouterTest(_Base):
    def test_state_and_toggle(self):
        from fastapi import FastAPI
        from fastapi.testclient import TestClient
        from backend.routers.browser import router
        app = FastAPI()
        app.include_router(router)
        c = TestClient(app)
        bv.notify_attention("một")
        st = c.get("/api/browser/state").json()
        self.assertTrue(st["hidden"])
        self.assertEqual([a["message"] for a in st["attention"]], ["một"])
        with mock.patch.object(bv, "apply", return_value=2):
            r = c.post("/api/browser/visibility", json={"hidden": False}).json()
        self.assertEqual(r, {"hidden": False, "windows": 2})
        self.assertFalse(c.get("/api/browser/state").json()["hidden"])


if __name__ == "__main__":
    unittest.main()
