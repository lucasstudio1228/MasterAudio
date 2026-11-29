"""Tìm lời trên Google khi nhaccuatui chưa có lời (backend/cover/lyrics_web.py)."""
import base64
import unittest
from unittest import mock

from backend.cover import lyrics_web as lw

STANZA = [
    "Ai tìm ai trên phố vắng ngược lối cơn mưa chiều giăng giăng",
    "Ai tìm ai dưới trăng nghiêng bóng ngõ dài vằng vặc",
    "Ai đặt tên cho ký ức là nỗi đau của ngày hôm qua",
    "Ai đặt tên chúng ta là người lạ",
    "Có phải đêm qua thức trắng để gấp con tim làm hai ngăn",
    "Ngăn phải ôm nỗi đau còn ngăn trái chứa hạt nhiệm màu",
    "Kịp sáng mang đến làm quà cô dâu sợ mai kia sương phai",
    "Anh đợi em anh chọn ngăn nỗi đau",
    "Vì mai người ta đã đi lấy chồng",
]
LYRICS = "\n".join(STANZA)
TITLE, ARTIST = "Ngày Mai Người Ta Lấy Chồng", "Thành Đạt"


class CleanLinesTest(unittest.TestCase):
    def test_keeps_bracket_sections_but_removes_other_labels_chords_and_meta(self):
        raw = "\n".join([
            "Lời bài hát Ngày Mai Người Ta Lấy Chồng - Thành Đạt",
            "Sáng tác: Đông Thiên Đức",
            "[Verse 1]",
            "Ai tìm [Am]ai trên phố [C]vắng",
            "*ĐK:",
            "ĐK: Anh đợi em anh chọn ngăn nỗi đau (x2)",
            "Verse 2:",
            "[Chorus: Thành Đạt]",
            "Điệp khúc",
            "Rap:",
            "Chorus (Mỹ Tâm):",
            "(Điệp khúc x2)",
            "Hỡi diêu bông x2",
            "2. Có phải đêm qua thức trắng",
            "Vì mai người ta đã đi lấy chồng. ==> (Dạo Nhạc) Trở lại 2.",
            "",
            "Nguồn tin: LyricFind",
            "Nhạc sĩ: Đông Thiên Đức / Hữu Đức Đặng",
            "Lời bài hát Ngày Mai Người Ta Lấy Chồng © Bhmedia",
            "12 Contributors",
            "Xem thêm",
        ])
        self.assertEqual(lw.clean_lines(raw, TITLE, ARTIST).split("\n"), [
            "[Verse 1]",
            "Ai tìm ai trên phố vắng",
            "Anh đợi em anh chọn ngăn nỗi đau",
            "[Chorus: Thành Đạt]",
            "Hỡi diêu bông",
            "Có phải đêm qua thức trắng",
            "Vì mai người ta đã đi lấy chồng.",
        ])

    def test_keeps_real_lyrics_that_look_like_labels(self):
        raw = "Nam ơi em đi\nChia sẻ cùng anh\nAnh đã khóc 3 lần\nKết thúc rồi em ơi"
        self.assertEqual(lw.clean_lines(raw), raw)

    def test_keeps_one_blank_line_between_stanzas(self):
        raw = "\n\n[Intro]\nCâu một ở đây\n\n\n[Chorus]\n\nCâu hai ở đây\n\n"
        self.assertEqual(
            lw.clean_lines(raw),
            "[Intro]\nCâu một ở đây\n\n[Chorus]\n\nCâu hai ở đây",
        )


class CoreBlockTest(unittest.TestCase):
    def test_cuts_page_header_and_footer(self):
        page = "\n".join([
            "Lời bài hát Ngày mai người ta lấy chồng (Thành Đạt)| Lyrics",
            "MV Ngày mai người ta lấy chồng | Official Music Video",
            "Mua Pro 99.000đ",
            *STANZA,
            "",
            "Karaoke Ngày mai người ta lấy chồng",
            "Những bài hát khác của Thành Đạt",
            "Cạn tình như thế",
        ])
        self.assertEqual(lw.core_block(page), LYRICS)

    def test_empty(self):
        self.assertEqual(lw.core_block(""), "")


class LinksTest(unittest.TestCase):
    def test_rank_links_skips_useless_and_prefers_lyrics_sites(self):
        links = [
            "https://lyrics.lyricfind.com/",
            "https://zingmp3.vn/bai-hat/x.html",
            "https://www.youtube.com/watch?v=1",
            "https://www.nhaccuatui.com/song/abc",
            "https://example.com/blog/bai-viet",
            "https://hopamviet.vn/chord/song/x.html",
            "https://hopamviet.vn/chord/song/x.html#top",
        ]
        self.assertEqual(lw.rank_links(links), [
            "https://hopamviet.vn/chord/song/x.html", "https://example.com/blog/bai-viet"])

    def test_unwrap_bing_redirect(self):
        real = "https://loibaihat.co/bai-hat/abc"
        enc = base64.urlsafe_b64encode(real.encode()).decode().rstrip("=")
        self.assertEqual(lw.unwrap_link(f"https://www.bing.com/ck/a?!&&p=1&u=a1{enc}&ntb=1"), real)
        self.assertEqual(lw.unwrap_link(real), real)


class FindLyricsTest(unittest.TestCase):
    def _run(self, google=("", [], False), bing=(), blocks=None, ai=None, ai_on=False,
             page_title="", existing="", lrclib=None, zing=None):
        page = mock.MagicMock()
        page.title.return_value = page_title
        blocks = blocks or {}
        with mock.patch.object(lw, "google_search", return_value=google), \
             mock.patch.object(lw, "bing_search", return_value=list(bing)) as bing_m, \
             mock.patch.object(lw, "read_block", side_effect=lambda pg, url: blocks.get(url, "")), \
             mock.patch.object(lw, "ai_available", return_value=ai_on), \
             mock.patch.object(lw, "ai_extract", side_effect=ai or (lambda *a: None)), \
             mock.patch.object(lw, "lrclib_candidate", return_value=lrclib):
            with mock.patch.object(lw, "zing_candidate", return_value=zing):
                got = lw.find_lyrics(page, TITLE, ARTIST, log=lambda m: None,
                                     existing_lyrics=existing)
        return got, bing_m

    def test_zing_provider_used_when_only_reliable_source(self):
        zing = lw.LyricsCandidate(LYRICS, "Zing MP3 (menu Lời bài hát)", 50)
        got, _ = self._run(zing=zing)
        self.assertEqual(got["lyrics"], LYRICS)
        self.assertEqual(got["confidence"], "provider")
        self.assertIn("Zing MP3", got["source"])

    def test_zing_and_lrclib_are_verified_before_google(self):
        zing = lw.LyricsCandidate(LYRICS, "Zing MP3 (menu Lời bài hát)", 50)
        lrclib = lw.LyricsCandidate(LYRICS, "LRCLIB #1", 30)
        got, _ = self._run(zing=zing, lrclib=lrclib)
        self.assertEqual(got["confidence"], "verified")
        self.assertIn("Zing MP3", got["source"])
    def test_google_panel_used_first(self):
        got, bing = self._run(google=(LYRICS + "\nNguồn tin: LyricFind", ["https://a.vn/x"], False))
        self.assertEqual(got["lyrics"], LYRICS)
        self.assertEqual(got["confidence"], "provider")
        self.assertIn("Google lyrics panel", got["source"])
        bing.assert_not_called()

    def test_pages_without_ai_need_title_on_page(self):
        other = "\n".join(f"Câu hát bài khác số {i} ở đây" for i in range(10))
        got, _ = self._run(google=("", ["https://a.vn/1", "https://b.vn/2", "https://c.vn/3"], False),
                           blocks={"https://a.vn/1": other,
                                   "https://b.vn/2": f"{TITLE}\n{LYRICS}",
                                   "https://c.vn/3": f"{TITLE}\n{LYRICS}"})
        self.assertEqual(got["lyrics"], LYRICS)
        self.assertEqual(got["confidence"], "verified")
        self.assertIn("https://b.vn/2", got["source"])
        self.assertIn("https://c.vn/3", got["source"])

    def test_ai_rejects_wrong_song_then_accepts(self):
        answers = iter(["", "[Verse]\n" + LYRICS])
        got, _ = self._run(google=("", ["https://a.vn/1", "https://b.vn/2"], False),
                           blocks={"https://a.vn/1": LYRICS, "https://b.vn/2": LYRICS},
                           ai_on=True, ai=lambda *a: next(answers), existing=LYRICS)
        self.assertEqual(got["lyrics"], LYRICS)
        self.assertEqual(got["confidence"], "verified")

    def test_captcha_falls_back_to_bing(self):
        got, bing = self._run(
            google=("", [], True), bing=["https://c.vn/3"],
            blocks={"https://c.vn/3": LYRICS}, page_title=f"Lời {TITLE}",
            lrclib=lw.LyricsCandidate(LYRICS, "LRCLIB #1", 30))
        bing.assert_called_once()
        self.assertEqual(got["confidence"], "verified")
        self.assertIn("https://c.vn/3", got["source"])

    def test_nothing_found(self):
        got, _ = self._run(google=("", ["https://a.vn/1"], False), blocks={"https://a.vn/1": "ngắn"})
        self.assertEqual(got, {})

    def test_one_unverified_page_is_not_auto_accepted(self):
        got, _ = self._run(
            google=("", ["https://a.vn/1"], False),
            blocks={"https://a.vn/1": f"{TITLE}\n{LYRICS}"})
        self.assertEqual(got["confidence"], "needs_review")
        self.assertNotIn("lyrics", got)


class ZingSelectionTest(unittest.TestCase):
    def test_chooses_exact_official_and_rejects_remix(self):
        rows = [
            {"index": 0, "title": "Tìm Em (Remix)", "artist": "Hngle, Bảo Anh"},
            {"index": 1, "title": "Tìm Em", "artist": "Hngle, Bảo Anh"},
        ]
        self.assertIs(lw.pick_zing_result("Tìm Em", "Hngle, Bảo Anh", rows), rows[1])

    def test_zing_ui_more_then_lyrics(self):
        page = mock.MagicMock()
        page.evaluate.side_effect = [[
            {"index": 0, "title": "Tìm Em (Remix)", "artist": "Hngle, Bảo Anh"},
            {"index": 1, "title": "Tìm Em", "artist": "Hngle, Bảo Anh"},
        ], LYRICS]
        menu_item = mock.MagicMock()
        with mock.patch.object(lw, "wait_ms"), \
             mock.patch.object(lw, "dismiss_zing_popups"), \
             mock.patch.object(lw, "query_first", return_value=menu_item):
            got = lw.zing_candidate(page, "Tìm Em", "Hngle, Bảo Anh", log=lambda m: None)
        self.assertIsNotNone(got)
        self.assertEqual(got.lyrics, LYRICS)
        self.assertIn("Zing MP3", got.source)
        page.locator.assert_any_call('[data-tool-zing-more="1"]')
        menu_item.click.assert_called_once_with(force=True)


class ConsensusTest(unittest.TestCase):
    def test_two_matching_sources_are_verified(self):
        picked, sources = lw.choose_consensus([
            lw.LyricsCandidate(LYRICS, "NCT", 20),
            lw.LyricsCandidate("[Verse]\n" + LYRICS, "LRCLIB", 30),
        ])
        self.assertIsNotNone(picked)
        self.assertEqual(set(sources), {"NCT", "LRCLIB"})

    def test_disagreeing_sources_are_rejected(self):
        wrong = "\n".join(f"Lời sai hoàn toàn dòng số {i}" for i in range(10))
        picked, _ = lw.choose_consensus([
            lw.LyricsCandidate(LYRICS, "A"), lw.LyricsCandidate(wrong, "B")])
        self.assertIsNone(picked)

    def test_no_title_no_search(self):
        page = mock.MagicMock()
        with mock.patch.object(lw, "google_search") as g:
            self.assertEqual(lw.find_lyrics(page, "  ", ARTIST, log=lambda m: None), {})
        g.assert_not_called()


class AiExtractTest(unittest.TestCase):
    def _client(self, text):
        client = mock.MagicMock()
        client.chat.completions.create.return_value.choices = [
            mock.MagicMock(message=mock.MagicMock(content=text))]
        return client

    def test_strips_code_fence(self):
        with mock.patch.object(lw, "_ai_client", return_value=(self._client("```\nA b c\n```"), "m")):
            self.assertEqual(lw.ai_extract("x", TITLE, ARTIST), "A b c")

    def test_not_lyrics(self):
        with mock.patch.object(lw, "_ai_client", return_value=(self._client("KHONG_CO_LOI"), "m")):
            self.assertEqual(lw.ai_extract("x", TITLE, ARTIST), "")

    def test_no_api_key(self):
        with mock.patch.object(lw, "_ai_client", return_value=(None, "")):
            self.assertIsNone(lw.ai_extract("x", TITLE, ARTIST))


class MultiSourceFilterAndAiJudgeTests(unittest.TestCase):
    """Kiểm thử nâng cấp Search Engine + lọc website chuyên biệt + AI Agent Lyrics Judge."""

    TINH_NONG_CLEAN = "\n".join([
        "Đừng buồn nhé anh hỡi",
        "Cuộc tình nào không mang xót xa",
        "Một lần đã tan vỡ để lại từng vết thương",
        "Ôi sao thiết tha.",
        "",
        "Từng chiều xuống em vẫn ngóng chờ",
        "Tình yêu sao đã phôi pha",
        "Phút cuối tiễn đưa cánh sao lưa thưa.",
        "",
        "Đừng sầu nhé anh hỡi",
        "Kỷ niệm là cơn mơ buốt đau",
        "Từng giọng hát xa vắng",
        "Nhạt nhòa tình đã trót trao",
        "Sao luôn khát khao.",
    ])

    def test_google_ai_overview_and_search_dump_rejected_then_nhac_vn_used(self):
        """Tái hiện đúng lỗi thực tế bài Tình Nồng - Tô Chấn Phong:
        khung Google trả về AI Overview + kết quả tìm kiếm lộn xộn -> bị loại ngay và đọc sang nhac.vn."""
        google_garbage_panel = "\n".join([
            "Tình Nồng do ca sĩ Tô Chấn Phong thể hiện là ca khúc nhạc Hoa lời Việt do Khúc Lan viết lời, dựa trên giai điệu nổi tiếng Halfmoon Serenade.",
            "xoay quanh nỗi tiếc nuối, những kỷ niệm đẹp khó phai",
            "[Kết thúc phần được đánh dấu]",
            "Nhac.vn",
            "+3",
            "Đọc lời bài hát đầy đủ",
            "Xem lời bài hát trên NHAC.VN",
            "5:29",
            "Tô Chấn Phong mới nhất live Tình Nồng | Official Music Video",
            "2,6 N lượt xem · 2 năm trước",
            "YouTube · Mây Saigon Official",
            "Bạn đang tìm lời bài hát để hát karaoke, hợp âm để chơi nhạc?",
        ])
        ok, reason = lw.assess_lyrics_quality(google_garbage_panel, "Tình Nồng")
        self.assertFalse(ok)
        self.assertIn("AI Overview", reason)

        nhac_url = "https://nhac.vn/bai-hat/tinh-nong-to-chan-phong-sonqmaq"
        lck_url = "https://www.loicakhuc.com/loi-bai-hat-tinh-nong-to-chan-phong/0ln.html"
        page = mock.MagicMock()
        page.title.return_value = "Tình Nồng - Tô Chấn Phong | NHAC.VN"

        ai_judge_json = (
            '{"status": "verified", "selected_candidate_ids": [0, 1], '
            '"reason": "Khớp hoàn chỉnh từ Nhac.vn đúng ca sĩ Tô Chấn Phong", '
            f'"lyrics": {lw.json.dumps(self.TINH_NONG_CLEAN, ensure_ascii=False)}}}'
        )
        fake_client = mock.MagicMock()
        fake_client.chat.completions.create.return_value.choices = [
            mock.MagicMock(message=mock.MagicMock(content=ai_judge_json))
        ]

        with mock.patch.object(
            lw, "google_search", return_value=(google_garbage_panel, [lck_url, nhac_url], False)
        ), mock.patch.object(
            lw, "zing_candidate", return_value=None
        ), mock.patch.object(
            lw, "lrclib_candidate", return_value=None
        ), mock.patch.object(
            lw, "read_block", return_value=self.TINH_NONG_CLEAN + "   Xem hết"
        ), mock.patch.object(
            lw, "ai_available", return_value=True
        ), mock.patch.object(
            lw, "ai_extract", return_value=self.TINH_NONG_CLEAN
        ), mock.patch.object(
            lw, "_ai_client", return_value=(fake_client, "gpt-4.1")
        ):
            got = lw.find_lyrics(page, "Tình nồng", "Tô Chấn Phong", log=lambda _m: None)

        self.assertEqual(got["lyrics"], self.TINH_NONG_CLEAN)
        self.assertIn("AI Agent tuyển chọn", got["source"])
        self.assertIn(nhac_url, got["source"])

    def test_site_specific_html_extractors_nhac_vn_and_hopamviet_tabs(self):
        nhac_html = f"""
        <html><head><title>Tình Nồng - Tô Chấn Phong | NHAC.VN</title></head><body>
        <div class="content_lyrics dsc-body">
        {self.TINH_NONG_CLEAN.replace(chr(10), '<br/>')}
        [ĐK:]<br/>Tình tựa bão tố dù có tàn úa<br/>
        <a href="javascript:;">Xem hết</a>
        /*'); jQuery('#report_dialog').append('');
        </div></body></html>
        """
        extracted_nhac = lw.clean_lines(
            lw.extract_html_lyrics(
                nhac_html,
                url="https://nhac.vn/bai-hat/tinh-nong-to-chan-phong-sonqmaq",
                title="Tình nồng",
            ),
            "Tình nồng",
            "Tô Chấn Phong",
        )
        self.assertNotIn("Xem hết", extracted_nhac)
        self.assertNotIn("jQuery", extracted_nhac)
        self.assertNotIn("[ĐK:]", extracted_nhac)
        self.assertIn("Tình tựa bão tố dù có tàn úa", extracted_nhac)

        # HopAmViet có nhiều tab ngôn ngữ (Việt + Hoa + Nhật): chỉ lấy đúng tab tiếng Việt, sạch hợp âm!
        hav_html = """
        <html><head><title>Hợp âm Tình nồng - Tô Chấn Phong</title></head><body>
        <div id="lyricBox">
          <div id="lyric-version-0" class="lyric-version">
            <div class="version-label-inline">Phiên bản: Tình nồng</div>
            Lời Việt Khúc Lan<br/>
            Trình bày: Anh Tú; Tô Chấn Phong<br/>
            Intro: <span class="chord">[Em]</span><span class="chord">[Am]</span><br/>
            1. Đừng buồn nhé anh <span class="chord">[Em]</span> hỡi<br/>
            Cuộc tình nào không <span class="chord">[Am]</span> mang xót xa<br/>
            Một lần đã tan vỡ để lại từng vết thương<br/>
            Ôi sao thiết tha<br/>
            Từng chiều xuống em vẫn ngóng chờ<br/>
            Tình yêu sao đã phôi pha<br/>
            Phút cuối tiễn đưa cánh sao lưa thưa<br/>
            Đừng sầu nhé anh hỡi<br/>
            Kỷ niệm là cơn mơ buốt đau
          </div>
          <div id="lyric-version-1" class="lyric-version">
            <div class="version-label-inline">Phiên bản: tiếng Quan Thoại</div>
            月半小夜曲 仍然倚在失眠夜望天边星宿
          </div>
        </div></body></html>
        """
        extracted_hav = lw.clean_lines(
            lw.extract_html_lyrics(
                hav_html,
                url="https://hopamviet.vn/chord/song/tinh-nong/W8IUII8U.html",
                title="Tình nồng",
            ),
            "Tình nồng",
            "Tô Chấn Phong",
        )
        self.assertNotIn("[Em]", extracted_hav)
        self.assertNotIn("Lời Việt Khúc Lan", extracted_hav)
        self.assertNotIn("月半小夜曲", extracted_hav)
        self.assertTrue(extracted_hav.startswith("Đừng buồn nhé anh hỡi"))

    def test_mojibake_vowelless_lyrics_detected_and_unwrap_ddg_and_rank_slug(self):
        # Lỗi thực tế bài #185 trên NCT: mất toàn bộ nguyên âm có dấu
        corrupted = (
            "Bi ht: Tri Tim Lm L - Thu Trang\n"
            "Chiu v lnh cn gi\n"
            "Hnh phc rt mt nh ma ng\n"
            "Tnh yu xa ri khng cn chi"
        )
        self.assertTrue(lw.is_corrupted_or_garbage_lyrics(corrupted, "Trái Tim Lầm Lỡ"))
        ok, reason = lw.assess_lyrics_quality(corrupted, "Trái Tim Lầm Lỡ")
        self.assertFalse(ok)

        ddg_redir = (
            "//duckduckgo.com/l/?uddg=https%3A%2F%2Fnhac.vn%2Fbai-hat%2Ftinh-nong-to-chan-phong-sonqmaq&rut=abc"
        )
        self.assertEqual(
            lw.unwrap_link(ddg_redir),
            "https://nhac.vn/bai-hat/tinh-nong-to-chan-phong-sonqmaq",
        )
        ranked = lw.rank_links(
            [
                "https://hopamviet.vn/chord/song/lien-khuc-tinh-nong/W8.html",
                "https://example.com/tinh-nong",
                ddg_redir,
            ],
            title="Tình nồng",
            artist="Tô Chấn Phong",
        )
        self.assertEqual(
            ranked[0], "https://nhac.vn/bai-hat/tinh-nong-to-chan-phong-sonqmaq"
        )
        # Tự động loại bỏ liên khúc khi bài gốc không phải liên khúc
        self.assertTrue(all("lien-khuc" not in u for u in ranked))

    def test_ai_judge_blocks_hallucination_not_matching_any_source(self):
        fake_hallucinated = "\n".join(f"Câu bịa hoàn toàn không có trên web dòng {i}" for i in range(10))
        reply = lw.json.dumps(
            {
                "status": "verified",
                "selected_candidate_ids": [0],
                "reason": "hallucinated",
                "lyrics": fake_hallucinated,
            },
            ensure_ascii=False,
        )
        fake_client = mock.MagicMock()
        fake_client.chat.completions.create.return_value.choices = [
            mock.MagicMock(message=mock.MagicMock(content=reply))
        ]
        with mock.patch.object(lw, "_ai_client", return_value=(fake_client, "gpt-4.1")):
            curated = lw.ai_curate_candidates(
                [lw.LyricsCandidate(self.TINH_NONG_CLEAN, "https://nhac.vn/bai-hat/tinh-nong-sonqmaq", 48)],
                "Tình nồng",
                "Tô Chấn Phong",
                log=lambda _m: None,
            )
        self.assertIsNone(curated)

    def test_clean_lyrics_lookup_meta_ignores_youtube_channel_pollution(self):
        from backend.cover import nct_jobs

        title, artist = nct_jobs._clean_lyrics_lookup_meta(
            "Tình nồng - Tô Chấn Phong",
            {"title": "Tình Nồng   Tô Chấn Phong", "artist": "manhhakien"},
        )
        self.assertEqual((title, artist), ("Tình nồng", "Tô Chấn Phong"))


if __name__ == "__main__":
    unittest.main()
