"""Bỏ gạch đầu dòng / số thứ tự khi dán hoặc đọc danh sách bài (2026-11-30)."""
import unittest

from backend.routers.sources import parse_lines
from backend.song_list import read_song_lines, strip_list_marker


class StripMarkerTests(unittest.TestCase):
    def test_common_formats(self):
        cases = {
            "- Nơi này có anh - Sơn Tùng M-TP": "Nơi này có anh - Sơn Tùng M-TP",
            "1. Hẹn yêu - Minh Vương M4U": "Hẹn yêu - Minh Vương M4U",
            "1.Hẹn yêu - Minh Vương M4U": "Hẹn yêu - Minh Vương M4U",
            "12) A - B": "A - B",
            "(3) A - B": "A - B",
            "1 - A - B": "A - B",
            "• A – B": "A – B",
            "Tên bài - Ca sĩ": "Tên bài - Ca sĩ",
        }
        for raw, want in cases.items():
            self.assertEqual(want, strip_list_marker(raw), raw)

    def test_keeps_numeric_titles(self):
        for raw in ("3107 - W/n", "1 2 3 4 - Chi Dân", "365 ngày - X", "1.2.3 - X"):
            self.assertEqual(raw, strip_list_marker(raw))

    def test_txt_and_textbox(self):
        text = "1. A - B\n- C - D\n\n3107 - W/n\n2.E - F\n"
        self.assertEqual(["A - B", "C - D", "3107 - W/n", "E - F"],
                         read_song_lines("danh_sach.txt", text.encode("utf-8")))
        self.assertEqual(["A - B", "C - D", "3107 - W/n", "E - F"], parse_lines(text))


if __name__ == "__main__":
    unittest.main()
