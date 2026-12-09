"""Chạy được trên Windows / macOS (Intel + chip Apple) / Linux (2026-12-10)."""
import copy
import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend import platform_utils as pu  # noqa: E402

# Bản chỉ-audio (Cover Audio Tool) không có phần thumbnail.
HAS_THUMB = importlib.util.find_spec("backend.video.thumbnail") is not None


def _touch(folder: Path, name: str) -> str:
    p = folder / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b"font")
    return str(p)


class OpenFolderTests(unittest.TestCase):
    def test_mac_reveal_and_open(self):
        with patch.object(pu.subprocess, "Popen") as popen:
            pu.open_in_file_manager("/Users/a/x/final.mp4", select=True, platform="darwin")
            pu.open_in_file_manager("/Users/a/x", platform="darwin")
        args = [c.args[0] for c in popen.call_args_list]
        self.assertEqual(args[0][:2], ["open", "-R"])
        self.assertEqual(args[1][0], "open")
        self.assertNotIn("-R", args[1])

    def test_windows_explorer_select(self):
        with patch.object(pu.subprocess, "Popen") as popen:
            pu.open_in_file_manager("C:/x/final.mp4", select=True, platform="win32")
        self.assertEqual(popen.call_args.args[0][:2], ["explorer", "/select,"])

    def test_windows_open_folder_uses_startfile(self):
        with patch("os.startfile", create=True) as startfile:
            pu.open_in_file_manager("C:/x", platform="win32")
        startfile.assert_called_once_with(os.path.normpath("C:/x"))

    def test_linux_xdg_open(self):
        with patch.object(pu.subprocess, "Popen") as popen:
            pu.open_in_file_manager("/home/a/x", platform="linux")
        self.assertEqual(popen.call_args.args[0][0], "xdg-open")


class FontTests(unittest.TestCase):
    def setUp(self):
        pu._font_index.cache_clear()
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.arial_bold = _touch(self.dir, "Supplemental/Arial Bold.ttf")
        self.georgia = _touch(self.dir, "Supplemental/Georgia.ttf")
        self.arial = _touch(self.dir, "Arial.ttf")
        self.pingfang = _touch(self.dir, "PingFang.ttc")
        self.segoe = _touch(self.dir, "SEGOESCB.TTF")      # người dùng tự cài

    def tearDown(self):
        pu._font_index.cache_clear()
        self.tmp.cleanup()

    def test_windows_keeps_path(self):
        p = "C:/Windows/Fonts/arialbd.ttf"
        self.assertEqual(pu.resolve_font(p, "win32", [self.dir]), p)
        self.assertEqual(pu.portable_fonts([p], "bold", "win32", [self.dir]), [p])
        self.assertEqual(pu.fallback_fonts("bold", "win32", [self.dir]), [])

    def test_mac_same_file_name_case_insensitive(self):
        got = pu.resolve_font("C:/Windows/Fonts/segoescb.ttf", "darwin", [self.dir])
        self.assertEqual(got, self.segoe)

    def test_mac_equivalent_family(self):
        got = pu.resolve_font("C:/Windows/Fonts/arialbd.ttf", "darwin", [self.dir])
        self.assertEqual(got, self.arial_bold)
        got = pu.resolve_font("C:/Windows/Fonts/georgia.ttf", "darwin", [self.dir])
        self.assertEqual(got, self.georgia)

    def test_mac_unknown_font_left_missing(self):
        p = "C:/Windows/Fonts/RAGE.TTF"
        self.assertEqual(pu.resolve_font(p, "darwin", [self.dir]), p)

    def test_portable_fonts_adds_fallbacks_without_duplicates(self):
        out = pu.portable_fonts(["C:/Windows/Fonts/segoeuib.ttf",
                                 "C:/Windows/Fonts/arialbd.ttf"], "bold", "darwin", [self.dir])
        self.assertEqual(out[0], self.arial_bold)
        self.assertEqual(len(out), len(set(out)))
        self.assertIn(self.arial_bold, out)

    def test_cjk_fallback(self):
        self.assertEqual(pu.fallback_fonts("cjk", "darwin", [self.dir]), [self.pingfang])

    @unittest.skipUnless(HAS_THUMB, "không có thumbnail")
    def test_thumbnail_catalog_remap_on_mac(self):
        from backend.video import thumbnail as th
        saved = (copy.deepcopy(th.FONT_CATALOG), dict(th.SUB_FONTS), list(th._TITLE_FONTS),
                 list(th._SUBTITLE_FONTS), list(th._WIDE_FONTS), list(th._SEAL_FONTS))
        try:
            th._apply_platform_fonts("darwin", [self.dir])
            seg = th.font_entry("segoe_script_bold")
            self.assertEqual(seg["file"], self.segoe)
            self.assertEqual(th.SUB_FONTS["georgia"], self.georgia)
            self.assertIn(self.arial_bold, th._TITLE_FONTS)
            self.assertIn(self.arial, th._SUBTITLE_FONTS)
            self.assertIn(self.pingfang, th._SEAL_FONTS)
            # Có ít nhất 1 font đọc được → không rơi về font mặc định xấu.
            self.assertTrue(any(Path(p).exists() for p in th._TITLE_FONTS))
        finally:
            th.FONT_CATALOG[:] = saved[0]
            th.SUB_FONTS.clear()
            th.SUB_FONTS.update(saved[1])
            (th._TITLE_FONTS, th._SUBTITLE_FONTS, th._WIDE_FONTS, th._SEAL_FONTS) = saved[2:]

    @unittest.skipUnless(HAS_THUMB, "không có thumbnail")
    def test_thumbnail_windows_unchanged(self):
        from backend.video import thumbnail as th
        before = list(th._TITLE_FONTS)
        th._apply_platform_fonts("win32", [self.dir])
        self.assertEqual(th._TITLE_FONTS, before)


class BrowserPathTests(unittest.TestCase):
    def test_mac_candidates_are_app_bundles(self):
        self.assertTrue(all(".app/Contents/MacOS/" in p.replace("\\", "/")
                            for p in pu.chrome_candidates("darwin")))
        self.assertTrue(all(".app/Contents/MacOS/" in p.replace("\\", "/")
                            for p in pu.coccoc_candidates("darwin")))

    def test_windows_candidates_unchanged(self):
        self.assertEqual(pu.coccoc_candidates("win32")[0],
                         r"C:\Program Files\CocCoc\Browser\Application\browser.exe")
        self.assertEqual(pu.chrome_candidates("win32")[0],
                         r"C:\Program Files\Google\Chrome\Application\chrome.exe")

    def test_first_existing(self):
        with tempfile.TemporaryDirectory() as d:
            real = _touch(Path(d), "chrome")
            self.assertEqual(pu.first_existing(["/nope/x", real]), real)
            self.assertIsNone(pu.first_existing(["/nope/x"]))

    @unittest.skipUnless(sys.platform == "win32", "giá trị Windows")
    def test_config_on_windows_same_as_before(self):
        from backend.video import config
        self.assertEqual(config.SITE_BROWSER["suno"],
                         r"C:\Program Files\Google\Chrome\Application\chrome.exe")
        self.assertIn(r"C:\Program Files\CocCoc\Browser\Application\browser.exe",
                      config.COCCOC_CANDIDATES)


class KeepAwakeMacTests(unittest.TestCase):
    def test_caffeinate_started_and_stopped(self):
        from backend import keep_awake as ka
        proc = MagicMock()
        with patch.object(ka.sys, "platform", "darwin"), \
                patch.object(pu, "start_caffeinate", return_value=proc):
            with ka.keep_awake() as ok:
                self.assertTrue(ok)
                proc.terminate.assert_not_called()
        proc.terminate.assert_called_once()

    def test_start_caffeinate_noop_off_mac(self):
        with patch.object(pu.sys, "platform", "win32"):
            self.assertIsNone(pu.start_caffeinate())


if __name__ == "__main__":
    unittest.main()
