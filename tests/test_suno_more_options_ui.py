"""Khung More Options của Suno đổi giao diện (LIVE 2026-12-15).

Lỗi gặp: cả 2 bài dừng với «Không thấy hàng 'Max Mode' trong More Options».
Nguyên nhân: Suno chuyển sang Base UI —
  * Max Mode Off/On và Duration Custom/Auto là <label> bọc <input type=radio>
    ẩn (trước là <button data-selected>);
  * thanh Weirdness/Style Influence/Variety là <input type=range> ẩn trong núm
    kéo (không còn role=slider) → tool tưởng khung chưa mở, bấm tiêu đề lần nữa
    và ĐÓNG khung;
  * tiêu đề More Options là DIV role=button có aria-expanded.
"""
from pathlib import Path
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.cover import suno_cover
from backend.video import suno_driver
from backend.video.suno_driver import SunoDriver, slider_css


# Markup rút gọn từ form Create thật (2026-12-15).
_NEW_FORM = """
<div class=card>
  <div tabindex=0 role=button aria-expanded="{expanded}"><span><svg></svg></span>
    <span>More Options</span></div>
  <div class=row><div class=lbl><span id=g>Vocal Gender</span><button aria-label="More information about Vocal Gender"></button></div>
    <fieldset aria-labelledby=g>
      <button type=button aria-pressed=false data-selected=false>Male</button>
      <button type=button aria-pressed=false data-selected=false>Female</button>
    </fieldset></div>
  <div class=row><div class=lbl><span id=d>Duration</span><button aria-label="More information about Duration"></button></div>
    <fieldset aria-labelledby=d>
      <span class=contents><label class="hxc-btn-variant-tertiary-legacy"><input class=sr-only type=radio value=custom name=dur {custom}><span>Custom</span></label></span>
      <span class=contents><label class="hxc-btn-variant-standard-legacy"><input class=sr-only type=radio value=auto name=dur {auto}><span>Auto</span></label></span>
    </fieldset></div>
  <div class=row><div class=lbl><span id=m>Max Mode</span><button aria-label="More information about Max Mode"></button></div>
    <fieldset aria-labelledby=m>
      <span class=contents><label class="hxc-btn-variant-standard-legacy"><input class=sr-only type=radio value=off name=mm checked><span>Off</span></label></span>
      <span class=contents><label class="hxc-btn-variant-tertiary-legacy"><input class=sr-only type=radio value=on name=mm><span>On</span></label></span>
    </fieldset></div>
  <div class=row><div class=lbl><span>Weirdness</span></div>
    <div role=group style="position:relative;width:200px;height:28px">
      <div style="position:absolute;left:50%;top:50%;translate:-50% -50%;width:10px;height:28px">
        <input aria-label="Weirdness" aria-valuenow="50" max="100" min="0" step="1" type="range" value="50"
          style="clip-path: inset(50%); position: fixed; top: 0; left: 0; width: 100%; height: 100%;">
      </div>
    </div>
    <label><input type=text inputmode=numeric aria-label="Weirdness" value="50"></label>
  </div>
</div>"""

# Đời cũ (2026-10..11): nút <button data-selected> + DIV role=slider.
_OLD_FORM = """
<div>
  <div><div><span>Duration</span></div><div>
    <button data-selected=false>Custom</button><button data-selected=true>Auto</button></div></div>
  <div><span>Max Mode</span><div>
    <button data-selected=false>Off</button><button data-selected=true>On</button></div></div>
  <div role=slider aria-label="Weirdness" aria-valuenow="30" aria-valuemin="0"
       aria-valuemax="100" style="width:200px;height:20px"></div>
</div>"""


def _new(expanded="true", custom="", auto="checked"):
    return _NEW_FORM.format(expanded=expanded, custom=custom, auto=auto)


class LiveMarkupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
            cls._pw = sync_playwright().start()
            cls._browser = cls._pw.chromium.launch()
        except Exception as e:                      # máy không có Chromium
            raise unittest.SkipTest(f"Không chạy được Chromium: {e}")
        cls.page = cls._browser.new_page()

    @classmethod
    def tearDownClass(cls):
        cls._browser.close()
        cls._pw.stop()

    def test_max_mode_radio_labels_found_and_state_read(self):
        self.page.set_content(_new())
        st = self.page.evaluate(SunoDriver._JS_TOGGLE_ROW, ["Max Mode", True])
        self.assertEqual(st, {"on": False, "off": True})
        marked = self.page.locator("[data-tool-toggle='1']")
        self.assertEqual(marked.inner_text().strip(), "On")
        marked.click()                              # bấm label → radio On được chọn
        st = self.page.evaluate(SunoDriver._JS_TOGGLE_ROW, ["Max Mode", False])
        self.assertEqual(st, {"on": True, "off": False})

    def test_max_mode_old_buttons_still_work(self):
        self.page.set_content(_OLD_FORM)
        st = self.page.evaluate(SunoDriver._JS_TOGGLE_ROW, ["Max Mode", True])
        self.assertEqual(st, {"on": True, "off": False})

    def test_duration_radio_labels(self):
        self.page.set_content(_new())
        self.assertEqual(self.page.evaluate(suno_driver._JS_DURATION_STATE), "auto")
        self.page.set_content(_new(custom="checked", auto=""))
        self.assertEqual(self.page.evaluate(suno_driver._JS_DURATION_STATE), "custom")

    def test_duration_old_buttons(self):
        self.page.set_content(_OLD_FORM.replace(
            '<div role=slider aria-label="Weirdness"', '<div aria-label="Weirdness"'))
        self.assertEqual(self.page.evaluate(suno_driver._JS_DURATION_STATE), "auto")

    def test_more_options_expanded_flag(self):
        self.page.set_content(_new(expanded="false"))
        self.assertEqual(self.page.evaluate(SunoDriver._JS_MORE_OPTIONS_EXPANDED), "false")
        self.page.set_content(_new(expanded="true"))
        self.assertEqual(self.page.evaluate(SunoDriver._JS_MORE_OPTIONS_EXPANDED), "true")
        self.page.set_content(_OLD_FORM)
        self.assertIsNone(self.page.evaluate(SunoDriver._JS_MORE_OPTIONS_EXPANDED))

    def test_header_selector_matches_new_div(self):
        self.page.set_content(_new(expanded="false"))
        sel = suno_driver.config.get_selectors("suno")["more_options"][0]
        self.assertEqual(self.page.locator(sel).count(), 1)

    def test_slider_css_matches_range_not_number_box(self):
        self.page.set_content(_new())
        loc = self.page.locator(slider_css("Weirdness"))
        self.assertEqual(loc.count(), 1)
        self.assertEqual(loc.get_attribute("type"), "range")
        self.page.set_content(_OLD_FORM)
        self.assertEqual(self.page.locator(slider_css("Weirdness")).count(), 1)

    def test_config_slider_selectors_match_new_markup(self):
        self.page.set_content(_new())
        sel = suno_driver.config.get_selectors("suno")["slider_weirdness"]
        self.assertEqual(self.page.locator(sel[0]).count(), 1)

    def test_driver_reads_range_value_and_bounds(self):
        self.page.set_content(_new())
        drv = SunoDriver(self.page, dry_run=True, selectors={})
        loc = drv._slider("weirdness")
        self.assertEqual(drv._read_now(loc), 50)
        self.assertEqual(drv._attr_int(loc, "aria-valuemax", 7), 100)
        self.assertEqual(drv._attr_int(loc, "aria-valuemin", 7), 0)

    def test_slider_state_measures_track_not_hidden_input(self):
        self.page.set_content(_new())
        loc = self.page.locator(slider_css("Weirdness"))
        st = loc.evaluate(SunoDriver._JS_SLIDER_STATE)
        self.assertAlmostEqual(st["w"], 200, delta=1)


class OptionsOpenTests(unittest.TestCase):
    def _driver(self, expanded):
        drv = suno_cover.CoverDriver(mock.MagicMock(), dry_run=True, selectors={})
        drv.more_options_expanded = mock.MagicMock(return_value=expanded)
        return drv

    def test_trusts_aria_expanded(self):
        self.assertTrue(self._driver(True).options_open())
        self.assertFalse(self._driver(False).options_open())

    def test_open_more_options_skips_click_when_expanded(self):
        drv = SunoDriver(mock.MagicMock(), dry_run=True, selectors={})
        drv.more_options_expanded = mock.MagicMock(return_value=True)
        drv._find = mock.MagicMock()
        drv.open_more_options()
        drv._find.assert_not_called()


if __name__ == "__main__":
    unittest.main()
