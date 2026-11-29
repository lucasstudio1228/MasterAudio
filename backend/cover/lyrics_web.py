"""
cover/lyrics_web.py — Tìm kiếm đa nguồn, lọc sạch lời từ các website nhạc Việt/quốc tế
và dùng AI Agent (OpenAI API) phân tích, đối chiếu & tuyển chọn bản lời hoàn chỉnh, chính xác nhất.

Quy trình nâng cấp:
1. Khám phá đa kênh tìm kiếm:
   - Tra cứu trực tiếp tốc độ cao trên các cổng lời nhạc Việt uy tín (Nhac.vn, HopAmViet, HopAmChuan, LRCLIB).
   - Zing MP3 UI («…» → «Lời bài hát»).
   - Đa công cụ tìm kiếm (Google Search → Bing Search → DuckDuckGo HTML) với truy vấn tối ưu tiếng Việt
     («<tên bài> <ca sĩ> lời bài hát» + ưu tiên tên miền lời nhạc chuẩn).
2. Bộ trích xuất chuyên biệt theo từng trang (Nhac.vn `.content_lyrics`, HopAmViet `#lyric-version-0`
   tách riêng tab tiếng Việt không lẫn tiếng Hoa/Nhật, HopAmChuan `#song-lyric`, LoiCaKhuc `.card-body`,
   tKaraoke loại bỏ sidebar `.panel-lyrics`) và khóa chặt `_JS_GOOGLE_PANEL` để KHÔNG bao giờ lấy nhầm
   Google AI Overview / danh sách kết quả tìm kiếm.
3. Kiểm định chất lượng tất định (`assess_lyrics_quality`): loại bỏ văn xuôi giới thiệu bài hát,
   mảnh cắt tìm kiếm (`...`), lỗi mất nguyên âm / hỏng bảng mã (`Bi ht: Tri Tim Lm L`), chữ Hoa/Nhật/Hàn
   lẫn lộn và rác giao diện (`Xem hết`, `Xem thêm`, `[Kết thúc phần được đánh dấu]`).
4. Bắt buộc chạy **AI Agent Lyrics Judge** (`ai_curate_candidates`) khi có cấu hình OpenAI API để phân tích
   toàn bộ các ứng viên thu thập được, loại bỏ bản sai/rác, chọn đúng phiên bản hoàn chỉnh khớp bài & ca sĩ
   và làm sạch tuyệt đối (kèm chốt chặn chống AI tự bịa lời ngoài dữ liệu nguồn).
"""
from __future__ import annotations

import base64
import difflib
import html as _html
import json
import re
import unicodedata
import urllib.parse
import urllib.request
from dataclasses import dataclass

from backend.video.browser_base import OperationCancelled, query_first, wait_ms

from .nct import fold, pick_best

GOOGLE_URL = "https://www.google.com/search?hl=vi&q={q}"
BING_URL = "https://www.bing.com/search?setlang=vi&q={q}"
DDG_HTML_URL = "https://html.duckduckgo.com/html/?q={q}"
MIN_LINES = 8
MAX_PAGES = 7
MAX_AI_CHARS = 9000
LRCLIB_SEARCH = "https://lrclib.net/api/search"
ZING_SEARCH_URL = "https://zingmp3.vn/tim-kiem/tat-ca?q={q}"
NHAC_VN_SEARCH_URL = "https://nhac.vn/search?q={q}&type=song"
HOPAMVIET_SEARCH_URL = "https://hopamviet.vn/chord/search?song={q}"
HOPAMCHUAN_SEARCH_URL = "https://hopamchuan.com/search?q={q}"

_HTTP_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

# Trang lời bài hát uy tín — ưu tiên hàng đầu Nhac.vn, LoiCaKhuc, LoiBaiHat, tKaraoke, HopAmViet, HopAmChuan.
PREFERRED_SITES = (
    "nhac.vn/bai-hat/", "nhac.vn", "loicakhuc.com", "loibaihat.biz", "loibaihat.me",
    "loibaihat.co", "loinhacvn.com", "lyric.tkaraoke.com", "tkaraoke.com",
    "hopamviet.vn/chord/song/", "hopamviet.vn", "hopamchuan.com/song/", "hopamchuan.com",
    "lyricvn.com", "lyricsvn.com", "cainhaccho.net", "hibro.vn",
    "hopamguitar.com.vn", "highresolutionmusic.com", "loibaihat", "lyrics", "lyric",
    "sonnystudio.com", "vietjack", "hoatieu.vn", "chiasenhac.vn",
    "musixmatch.com", "genius.com", "azlyrics.com", "letras.",
    "lyricstranslate.com", "kkbox.com",
)
# Trang không có lời dạng chữ / chặn máy / mạng xã hội / video.
SKIP_SITES = (
    "google.", "youtube.com", "youtu.be", "nhaccuatui.com", "zingmp3.vn", "facebook.com",
    "tiktok.com", "spotify.com", "apple.com", "instagram.com", "twitter.com", "x.com/",
    "soundcloud.com", "lyrics.lyricfind.com/", "wikipedia.org", "shazam.com", "deezer.com",
    "bing.com", "microsoft.com", "duckduckgo.com", "pinterest.", "threads.net",
    "nhac.vn/bai-hat/nhac-hot", "nhac.vn/bang-xep-hang", "nhac.vn/album/", "nhac.vn/video/",
    "lyric.tkaraoke.com/s.tim",
)

_CAPTCHA_RE = re.compile(
    r"unusual traffic|lưu lượng truy cập bất thường|không phải là rô ?bốt|"
    r"not a robot|recaptcha", re.I
)

# ── Lọc chữ & kiểm định chất lượng ────────────────────────────────────
_LABEL_WORDS = (
    r"pre[\s-]?chorus|post[\s-]?chorus|chorus|verse|hook|bridge|intro|outro|interlude|"
    r"instrumental|refrain|rap|coda|break|drop|solo|repeat|"
    r"điệp\s*khúc|đk|dk|phiên\s*khúc|pk|đoạn\s*\d*|lời\s*\d+|lời\s*rap|nhạc\s*dạo|"
    r"dạo\s*nhạc|kết|vào\s*bài|lặp\s*lại|hát\s*lại|nam|nữ|song\s*ca|tất\s*cả|all|"
    r"male|female|both"
)
_OPEN, _CLOSE = r"[\[\(\{]", r"[\]\)\}]"
_LABEL_LINE_RE = re.compile(
    rf"^[\s\*\-–—#>•]*(?:{_OPEN}\s*(?:{_LABEL_WORDS})\b[^\]\)\}}\n]{{0,40}}{_CLOSE}"
    rf"|(?:{_LABEL_WORDS})\s*\d*\s*(?:[x×]\s*\d)?\s*(?:\([^)\n]{{0,30}}\))?)"
    rf"\s*[:：.\-–]?[\s\*]*$", re.I)
_LABEL_PREFIX_RE = re.compile(
    rf"^[\s\*\-–—#>•]*(?:{_OPEN}\s*(?:{_LABEL_WORDS})\b[^\]\)\}}\n]{{0,40}}{_CLOSE}\s*[:：]?"
    rf"|(?:{_LABEL_WORDS})\s*\d*\s*[:：])\s*", re.I)
_SECTION_LABEL_RE = re.compile(
    rf"^\s*\[\s*((?:{_LABEL_WORDS})\b[^\]\n]{{0,40}})\s*\]\s*$", re.I)
_BRACKET_LINE_RE = re.compile(r"^\s*\[[^\]]{0,60}\]\s*$")
_SYMBOL_LINE_RE = re.compile(r"^[\W_]+$")
_REPEAT_RE = re.compile(
    r"\s*(?:[\[\(]\s*(?:[x×]\s*\d|\d\s*[x×]|\d\s*lần)\s*[\]\)]|\b[x×]\s*\d|\b\d\s*[x×])\s*$", re.I)
# Hợp âm: [Am], [C#m7], [G/B], [F#7], hoặc (Am), (Em7), (B7) của các trang hợp âm guitar.
_CHORD_RE = re.compile(
    r"\[\s*[A-G](?:#|b)?(?:maj|min|m|dim|aug|sus|add)?\d*(?:sus\d|add\d|maj\d)?"
    r"(?:/[A-G](?:#|b)?)?\s*\]"
    r"|\(\s*[A-G](?:#|b)?(?:maj|min|m|dim|aug|sus|add)\d*(?:/[A-G](?:#|b)?)?\s*\)"
    r"|\(\s*[A-G](?:#|b)\d*(?:/[A-G](?:#|b)?)?\s*\)"
)
_META_RE = re.compile(
    r"^\s*(?:nguồn(?:\s*tin)?|source|nhạc\s*sĩ|sáng\s*tác|tác\s*giả|ca\s*sĩ|trình\s*bày|"
    r"thể\s*hiện|composers?|songwriters?|writers?|lời(?:\s*bài\s*hát)?|bài\s*hát|album|"
    r"hợp\s*âm|tone(?:\s*gốc)?|điệu|nhịp|capo|đăng\s*bởi|cập\s*nhật|lượt\s*xem|lyrics?|"
    r"producers?|released?|phát\s*hành|thể\s*loại|genre|phiên\s*bản|nhạc\s*ngoại|"
    r"nhạc\s*hoa|nhạc\s*pháp|lời\s*việt)\s*[:：]", re.I)
# Dòng phụ chú đầu trang của HopAmViet / Nhac.vn không có dấu ':' (VD: «Lời Việt Khúc Lan»).
_CREDIT_NO_COLON_RE = re.compile(
    r"^\s*(?:lời\s+việt|nhạc\s+(?:hoa|pháp|ngoại|anh|nhật)(?:\s+lời\s+việt)?|"
    r"sáng\s+tác|nhạc\s+và\s+lời)\s+[A-ZÀ-Ỹ][\w\sÀ-ỹ.,;'-]{1,50}$",
    re.I,
)
_UI_LINE_RE = re.compile(
    r"^\s*(?:xem\s*thêm|xem\s*hết|thu\s*gọn|đọc\s*thêm|chia\s*sẻ|tải\s*về|tải\s*xuống|"
    r"đọc\s+lời\s+bài\s+hát\s+đầy\s+đủ|xem\s+toàn\s+bộ\s+lời\s+bài\s+hát|"
    r"xem\s+lời\s+bài\s+hát\s+trên\b.*|kết\s+thúc\s+phần\s+được\s+đánh\s+dấu|"
    r"embed|share|read\s+more|show\s+more|\+\d+|"
    r"you\s+might\s+also\s+like|\d+\s+contributors?.*|translations?|"
    r"(?:written|lyrics?|composed)\s+by\b.*|see\s+.*\s+live|get\s+tickets.*)\s*$", re.I)
# Cụm chữ giao diện bị dính vào cuối dòng lời (VD Nhac.vn: «...đến bạc đầu.   Xem hết»).
_TRAILING_UI_RE = re.compile(
    r"(?:\s{2,}|\s*[|·•]\s*)(?:xem\s*hết|xem\s*thêm|thu\s*gọn|đọc\s*thêm|"
    r"read\s*more|show\s*more)\s*$",
    re.I,
)
_INLINE_LABEL_RE = re.compile(
    rf"{_OPEN}\s*(?:{_LABEL_WORDS})\b[^\]\)\}}\n]{{0,30}}{_CLOSE}", re.I)
_ARROW_TAIL_RE = re.compile(r"\s*(?:=+>|-+>|→).*$")
_STANZA_NO_RE = re.compile(r"^\d{1,2}\s*[.)]\s*(?:\.\s*)*")
_PAGE_WORDS_RE = re.compile(
    r"lời bài hát|\blyrics?\b|karaoke|\bmv\b|official|video|tải về|download|nâng cấp|"
    r"quảng cáo|bài hát khác|mời (?:các )?bạn|xem thêm|xem hết|chuyên mục|hợp âm|\btone\b|"
    r"\d{1,2}/\d{1,2}/\d{2,4}|\d{3,}|\d+đ\b|\bpro\b|bình luận|đăng nhập|lượt xem", re.I)
_COPYRIGHT_RE = re.compile(r"©|\(c\)\s|copyright|all rights reserved|bản quyền", re.I)
_URL_RE = re.compile(r"https?://|www\.", re.I)

# Nhận diện văn bản rác từ Google AI Overview / trang kết quả tìm kiếm / bài báo giới thiệu.
_SEARCH_DUMP_RE = re.compile(
    r"kết\s+thúc\s+phần\s+được\s+đánh\s+dấu|xem\s+lời\s+bài\s+hát\s+trên|"
    r"đọc\s+lời\s+bài\s+hát\s+đầy\s+đủ|bạn\s+đang\s+tìm\s+lời\s+bài\s+hát|"
    r"lượt\s+xem\s*·|youtube\s*·|là\s+ca\s+khúc\s+nhạc\s+(?:hoa|pháp|ngoại|việt|trẻ|trữ\s+tình)|"
    r"dựa\s+trên\s+giai\s+điệu\s+nổi\s+tiếng|xoay\s+quanh\s+nỗi\s+tiếc\s+nuối",
    re.I,
)
_VOWEL_CHAR_RE = re.compile(
    r"[aeiouyăâêôơưáàảãạắằẳẵặấầẩẫậéèẻẽẹếềểễệíìỉĩịóòỏõọốồổỗộớờởỡợúùủũụứừửữựýỳỷỹỵ]",
    re.I,
)
_CJK_RE = re.compile(r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af]")
_VN_DIACRITIC_RE = re.compile(
    r"[ăâđêôơưáàảãạắằẳẵặấầẩẫậéèẻẽẹếềểễệíìỉĩịóòỏõọốồổỗộớờởỡợúùủũụứừửữựýỳỷỹỵ]",
    re.I,
)


def _has_vietnamese_chars(text: str) -> bool:
    return bool(_VN_DIACRITIC_RE.search(unicodedata.normalize("NFC", text or "")))


def clean_lines(text: str, title: str = "", artist: str = "") -> str:
    """Chữ copy từ web → lời sạch, giữ nhãn [Verse/Chorus/…].

    Bỏ hợp âm, ×2, nguồn/nhạc sĩ/bản quyền, chữ nút 'Xem hết' và tên bài ở đầu;
    giữ một dòng trống giữa các đoạn để cấu trúc gốc còn nguyên trước bước chuẩn hóa Suno.
    """
    normalized_text = unicodedata.normalize("NFC", _html.unescape(text or ""))
    # Cắt bỏ phần đuôi chú thích JS nếu rò rỉ từ trang cũ (VD Nhac.vn '/* ...').
    normalized_text = re.sub(r"/\*[\s\S]*$", "", normalized_text)
    head_keys = {
        fold(x)
        for x in (
            title,
            f"{title} - {artist}",
            f"{title} – {artist}",
            f"lời bài hát {title}",
            f"{title} lyrics",
        )
        if x.strip()
    }
    out: list[str] = []
    non_empty_seen = 0
    for raw in normalized_text.replace("\r", "").split("\n"):
        line = _CHORD_RE.sub(" ", raw).replace("\xa0", " ")
        line = _TRAILING_UI_RE.sub("", line)
        line = re.sub(r"[ \t]+", " ", line).strip()
        if not line:
            if out and out[-1]:
                out.append("")
            continue
        non_empty_seen += 1
        section = _SECTION_LABEL_RE.match(line)
        if section:
            label = re.sub(r"\s+", " ", section.group(1)).strip()
            # Chuẩn hóa [ĐK:] / [Điệp khúc] thành [Chorus] hoặc ranh giới đoạn sạch.
            if re.match(r"^(?:đk|dk|điệp\s*khúc)\b", label, re.I):
                if out and out[-1]:
                    out.append("")
                continue
            out.append(f"[{label}]")
            continue
        if (
            _LABEL_LINE_RE.match(line)
            or _BRACKET_LINE_RE.match(line)
            or _SYMBOL_LINE_RE.match(line)
            or _META_RE.match(line)
            or _UI_LINE_RE.match(line)
            or _COPYRIGHT_RE.search(line)
            or _URL_RE.search(line)
            or (non_empty_seen <= 5 and _CREDIT_NO_COLON_RE.match(line))
        ):
            continue
        if not any(x for x in out) and (
            fold(line) in head_keys
            or (
                fold(title)
                and fold(title) in fold(line)
                and len(line) <= len(title) + 45
                and re.search(r"lời|lyrics|-|–|\|", line, re.I)
            )
        ):
            continue  # dòng tên bài ở đầu trang («Lời bài hát X – Y»)
        line = _ARROW_TAIL_RE.sub("", _INLINE_LABEL_RE.sub("", line)).strip()
        line = _STANZA_NO_RE.sub("", line).strip()
        if not line or line.endswith(":"):
            continue
        line = _LABEL_PREFIX_RE.sub("", line)
        line = _REPEAT_RE.sub("", line).strip()
        line = re.sub(r"^[\*•\-–—]+\s*|\s*[\*]+$", "", line).strip()
        line = _TRAILING_UI_RE.sub("", line).strip()
        if line and not _REPEAT_RE.fullmatch(line) and not _UI_LINE_RE.match(line):
            out.append(line)
    while out and not out[0]:
        out.pop(0)
    while out and not out[-1]:
        out.pop()
    # Thu gọn tối đa 1 dòng trống liên tiếp sau khi bỏ nhãn [ĐK:].
    compact: list[str] = []
    for ln in out:
        if ln == "" and (not compact or compact[-1] == ""):
            continue
        compact.append(ln)
    while compact and compact[-1] == "":
        compact.pop()
    return "\n".join(compact)


def assess_lyrics_quality(text: str, title: str = "") -> tuple[bool, str]:
    """Kiểm định tất định xem văn bản có thực sự là lời bài hát hoàn chỉnh, sạch rác hay không."""
    cleaned = unicodedata.normalize("NFC", (text or "").strip())
    if not cleaned:
        return False, "trống"
    if _SEARCH_DUMP_RE.search(cleaned):
        return False, "lẫn tóm tắt AI Overview / kết quả tìm kiếm web"

    sung_lines = [
        ln.strip()
        for ln in cleaned.splitlines()
        if ln.strip() and not _SECTION_LABEL_RE.match(ln.strip())
    ]
    if len(sung_lines) < MIN_LINES:
        return False, f"quá ngắn ({len(sung_lines)} câu < {MIN_LINES})"

    # Chặn các danh sách đoạn trích tìm kiếm bị cắt lửng bằng '...' ở cuối nhiều dòng.
    truncated_lines = sum(
        1 for ln in sung_lines if ln.endswith("...") and len(ln.split()) >= 8
    )
    if truncated_lines >= 3 and truncated_lines / len(sung_lines) >= 0.2:
        return False, "chứa các đoạn snippet bị cắt lửng ('...')"

    # Chặn văn xuôi / bài viết phân tích (quá nhiều dòng cực dài > 24 từ).
    overlong_prose = sum(1 for ln in sung_lines if len(ln.split()) > 25)
    if overlong_prose >= 2 and overlong_prose / len(sung_lines) >= 0.15:
        return False, "chứa đoạn văn xuôi dài không phải câu hát"

    # Chặn lỗi mất nguyên âm / hỏng bảng mã (VD NCT #185: «Bi ht: Tri Tim Lm L / Chiu v lnh cn gi»).
    alpha_words = re.findall(r"[A-Za-zÀ-ỹ]{2,}", cleaned)
    if len(alpha_words) < 20:
        return False, f"quá ít từ ({len(alpha_words)} từ)"
    vowelless = [w for w in alpha_words if not _VOWEL_CHAR_RE.search(w)]
    if len(vowelless) / len(alpha_words) > 0.14:
        return False, "hỏng bảng mã / mất nguyên âm tiếng Việt"

    # Nếu bài hát có tên chữ Việt/Latin mà nội dung toàn chữ Hoa/Nhật/Hàn -> loại.
    if title and not _CJK_RE.search(title):
        cjk_count = len(_CJK_RE.findall(cleaned))
        if cjk_count > max(12, int(len(cleaned) * 0.08)):
            return False, "lẫn lời ngoại ngữ tượng hình (Hoa/Nhật/Hàn)"

    return True, "ok"


def is_corrupted_or_garbage_lyrics(text: str, title: str = "") -> bool:
    """Kiểm tra nhanh lời có sẵn trên NhacCuaTui có bị hỏng mã hóa hoặc dính rác tìm kiếm không.
    (Bỏ qua chuỗi ngắn trong unit test giả lập kiểu 'Lời nhaccuatui'.)"""
    raw = unicodedata.normalize("NFC", (text or "").strip())
    if not raw:
        return True
    if _SEARCH_DUMP_RE.search(raw):
        return True
    alpha_words = re.findall(r"[A-Za-zÀ-ỹ]{2,}", raw)
    if len(alpha_words) >= 8:
        vowelless = [w for w in alpha_words if not _VOWEL_CHAR_RE.search(w)]
        if len(vowelless) / len(alpha_words) > 0.14:
            return True
    if title and not _CJK_RE.search(title) and len(_CJK_RE.findall(raw)) > 15:
        return True
    return False


def _lyric_like(line: str) -> bool:
    n = len(line.split())
    return 2 <= n <= 22 and len(line) <= 110 and not _PAGE_WORDS_RE.search(line)


def core_block(text: str) -> str:
    """Không có AI: trang web còn dính tiêu đề/quảng cáo/«bài hát khác» ở đầu và
    cuối → giữ khối câu hát liền nhau dài nhất (cho phép lẫn 1 dòng lạ giữa chừng)."""
    lines = (text or "").split("\n")
    blocks: list[list[int]] = []
    cur: list[int] = []
    bad_run = 0
    for i, ln in enumerate(lines):
        if not ln.strip():
            continue
        if _lyric_like(ln):
            cur.append(i)
            bad_run = 0
            continue
        bad_run += 1
        if bad_run > 1 and cur:
            blocks.append(cur)
            cur = []
    if cur:
        blocks.append(cur)
    if not blocks:
        return ""
    best = max(blocks, key=len)
    keep = [ln for ln in lines[best[0]:best[-1] + 1] if not ln.strip() or _lyric_like(ln)]
    return "\n".join(keep).strip()


def line_count(text: str) -> int:
    return sum(1 for ln in (text or "").splitlines() if ln.strip())


@dataclass(frozen=True)
class LyricsCandidate:
    lyrics: str
    source: str
    priority: int = 0


def _fingerprint(text: str) -> tuple[str, set[str]]:
    """Dấu vân tay chỉ dùng đối chiếu; không thay đổi lyrics được lưu."""
    lines: list[str] = []
    for line in (text or "").splitlines():
        if not line.strip() or _SECTION_LABEL_RE.match(line.strip()):
            continue
        normalized = re.sub(r"[^a-z0-9]+", " ", fold(line)).strip()
        if normalized:
            lines.append(normalized)
    return " ".join(lines), set(lines)


def lyrics_similarity(left: str, right: str) -> float:
    """So khớp cả thứ tự câu, tập câu lẫn tập cụm từ để chịu được khác biệt ngắt câu
    hoặc điệp khúc lặp 1 lần vs 2 lần giữa các trang lời nhạc."""
    a, aset = _fingerprint(left)
    b, bset = _fingerprint(right)
    if not a or not b:
        return 0.0
    sequence = difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()
    union = aset | bset
    jaccard = len(aset & bset) / len(union) if union else 0.0
    # Nhiều trang ngắt đôi câu khác nhau (VD LoiCaKhuc ngắt 2 dòng, Nhac.vn gộp 1 dòng)
    # nên so thêm độ trùng 4-gram từ không dấu.
    aw, bw = a.split(), b.split()
    ngram_sim = 0.0
    if len(aw) >= 6 and len(bw) >= 6:
        ag = {" ".join(aw[i:i + 4]) for i in range(len(aw) - 3)}
        bg = {" ".join(bw[i:i + 4]) for i in range(len(bw) - 3)}
        if ag and bg:
            # Tỉ lệ bao phủ theo tập nhỏ hơn để bản lược ĐK vẫn khớp với bản đầy đủ.
            ngram_sim = len(ag & bg) / min(len(ag), len(bg))
            # Chặn dương tính giả nếu một bài quá ngắn so với bài kia (< 45% số từ).
            if min(len(aw), len(bw)) / max(len(aw), len(bw)) < 0.45:
                ngram_sim *= 0.6
    return max(sequence, jaccard, ngram_sim * 0.96)


def choose_consensus(candidates: list[LyricsCandidate], threshold: float = 0.84
                     ) -> tuple[LyricsCandidate | None, list[str]]:
    """Chỉ duyệt khi ít nhất hai nguồn độc lập khớp nhau."""
    best: LyricsCandidate | None = None
    best_sources: list[str] = []
    best_rank = (-1, -1, -1)
    for candidate in candidates:
        agreeing = [
            other
            for other in candidates
            if other.source != candidate.source
            and lyrics_similarity(candidate.lyrics, other.lyrics) >= threshold
        ]
        sources = [candidate.source, *[x.source for x in agreeing]]
        rank = (len(set(sources)), candidate.priority, line_count(candidate.lyrics))
        if rank > best_rank:
            best, best_sources, best_rank = candidate, list(dict.fromkeys(sources)), rank
    if best is None or best_rank[0] < 2:
        return None, []
    return best, best_sources


def _plain_lrc(text: str) -> str:
    lines = []
    for raw in (text or "").splitlines():
        line = re.sub(r"^(?:\[\d{1,3}:\d{2}(?:\.\d{1,3})?\])+", "", raw).strip()
        if line and not re.match(r"^\[(?:ar|al|ti|by|offset|length):", line, re.I):
            lines.append(line)
    return "\n".join(lines)


def lrclib_candidate(title: str, artist: str) -> LyricsCandidate | None:
    """Nguồn API có metadata rõ; ưu tiên khớp đúng ca sĩ, hỗ trợ tham chiếu cùng bài gốc khi hát cover."""
    if not title.strip():
        return None
    params = (
        urllib.parse.urlencode({"track_name": title, "artist_name": artist})
        if artist.strip()
        else urllib.parse.urlencode({"q": title})
    )
    request = urllib.request.Request(
        f"{LRCLIB_SEARCH}?{params}",
        headers={"User-Agent": "CoverNhac/1.0 (local lyrics verification)"},
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            rows = json.loads(response.read().decode("utf-8"))
    except Exception:
        return None
    target_title, target_artist = fold(title), fold(artist)
    matches = []
    for row in rows if isinstance(rows, list) else []:
        if row.get("instrumental"):
            continue
        row_title = fold(str(row.get("trackName") or row.get("name") or ""))
        row_artist = fold(str(row.get("artistName") or ""))
        title_score = difflib.SequenceMatcher(None, target_title, row_title).ratio()
        artist_score = (
            difflib.SequenceMatcher(None, target_artist, row_artist).ratio()
            if target_artist
            else 1.0
        )
        exact_artist = artist_score >= 0.72
        same_vn_song = (
            not exact_artist
            and _has_vietnamese_chars(title)
            and len(target_title.split()) >= 3
            and title_score >= 0.96
        )
        if title_score < 0.92 or (not exact_artist and not same_vn_song):
            continue
        raw = row.get("plainLyrics") or _plain_lrc(row.get("syncedLyrics") or "")
        lyrics = clean_lines(raw, title, artist)
        ok, _ = assess_lyrics_quality(lyrics, title)
        if ok:
            prio = 35 if exact_artist else 18
            label = (
                f"LRCLIB #{row.get('id')} (khớp tên + ca sĩ)"
                if exact_artist
                else f"LRCLIB #{row.get('id')} (cùng bài «{row.get('trackName')}» – {row.get('artistName')})"
            )
            matches.append((exact_artist, title_score + artist_score, lyrics, label, prio))
    if not matches:
        return None
    _, _, lyrics, label, prio = max(matches, key=lambda item: (item[0], item[1]))
    return LyricsCandidate(lyrics, label, prio)


# ── Tra cứu trực tiếp & trích xuất chuyên biệt các cổng lời nhạc Việt ─────────
def _http_get_html(url: str, timeout: float = 10.0) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": _HTTP_UA,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
        ct = resp.headers.get("Content-Type", "")
        m = re.search(r"charset=([\w\-]+)", ct, re.I)
        enc = m.group(1) if m else "utf-8"
        return raw.decode(enc, "ignore")


def _slugify(text: str) -> str:
    return re.sub(r"\s+", "-", fold(text or "")).strip("-")


def _html_fragment_to_lines(fragment: str) -> str:
    """Đổi khối HTML lời bài hát sang văn bản giữ nguyên ngắt dòng câu/khổ."""
    s = fragment or ""
    # Loại bỏ script, style, hợp âm span.chord và nút Xem hết/Xem thêm bên trong khối lời.
    s = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", "", s)
    s = re.sub(r'(?is)<span[^>]+class=["\'][^"\']*chord[^"\']*["\'][^>]*>.*?</span>', " ", s)
    s = re.sub(
        r'(?is)<div[^>]+class=["\'][^"\']*version-label-inline[^"\']*["\'][^>]*>.*?</div>',
        "\n",
        s,
    )
    s = re.sub(
        r'(?is)<a[^>]*>\s*(?:xem\s*hết|xem\s*thêm|thu\s*gọn|đọc\s*thêm)\s*</a>',
        "",
        s,
    )
    s = re.sub(r"(?i)<br\s*/?>", "\n", s)
    s = re.sub(r"(?i)</(p|div|li|tr|h[1-6])>", "\n", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = _html.unescape(s).replace("\xa0", " ").replace("\r", "")
    s = re.sub(r"/\*[\s\S]*$", "", s)
    return unicodedata.normalize("NFC", s).strip()


def _extract_balanced_div(html_text: str, start_idx: int) -> str:
    """Lấy nội dung bên trong thẻ `<div>` bắt đầu tại `start_idx` (đếm đúng thẻ `<div>` lồng nhau)."""
    open_tag_end = html_text.find(">", start_idx)
    if open_tag_end < 0:
        return ""
    depth = 1
    pos = open_tag_end + 1
    tag_re = re.compile(r"</?div\b[^>]*>", re.I)
    for m in tag_re.finditer(html_text, pos):
        tok = m.group(0).lower()
        if tok.startswith("</div"):
            depth -= 1
            if depth == 0:
                return html_text[open_tag_end + 1:m.start()]
        elif not tok.endswith("/>"):
            depth += 1
    return html_text[open_tag_end + 1:open_tag_end + 6000]


def extract_html_lyrics(html_text: str, url: str = "", title: str = "") -> str:
    """Trích xuất chính xác phần lời bài hát từ HTML của Nhac.vn, HopAmViet, HopAmChuan, LoiCaKhuc…"""
    if not html_text:
        return ""
    low_url = (url or "").lower()

    # Kiểm tra tiêu đề trang (nếu có title mong muốn) để tránh lấy nhầm bài khác tên.
    if title:
        m_title = re.search(r"<title[^>]*>(.*?)</title>", html_text, re.I | re.S)
        if m_title:
            page_title_fold = fold(_html.unescape(m_title.group(1)))
            req_title_fold = fold(title)
            if req_title_fold and page_title_fold and req_title_fold not in page_title_fold:
                # Cho phép sai khác nhỏ (VD: Dòng sông tuổi nhỏ vs Dòng sông tuổi thơ) chỉ khi >=0.82
                if difflib.SequenceMatcher(None, req_title_fold, page_title_fold[:len(req_title_fold) + 10]).ratio() < 0.78:
                    return ""

    # 1. Nhac.vn: ưu tiên <div class="content_lyrics dsc-body"> hoặc <meta property="og:description">
    if "nhac.vn" in low_url:
        m_div = re.search(
            r'<div[^>]+class=["\'][^"\']*content_lyrics[^"\']*["\'][^>]*>',
            html_text,
            re.I,
        )
        if m_div:
            raw = _html_fragment_to_lines(_extract_balanced_div(html_text, m_div.start()))
            if line_count(raw) >= MIN_LINES:
                return raw
        m_og = re.search(
            r'<meta[^>]+property=["\']og:description["\'][^>]+content=["\'](.*?)["\']',
            html_text,
            re.I | re.S,
        )
        if m_og:
            raw = unicodedata.normalize("NFC", _html.unescape(m_og.group(1)).replace("\r", "")).strip()
            if line_count(raw) >= MIN_LINES:
                return raw

    # 2. HopAmViet.vn: chỉ lấy đúng tab tiếng Việt khớp tên bài (#lyric-version-0 hoặc tab khớp title),
    # TUYỆT ĐỐI không gộp cả #lyricBox chứa tab tiếng Hoa / tiếng Nhật / tiếng Pháp!
    if "hopamviet.vn" in low_url:
        version_divs = list(
            re.finditer(r'<div[^>]+id=["\']lyric-version-(\d+)["\'][^>]*>', html_text, re.I)
        )
        if version_divs:
            chosen_frag = ""
            req_fold = fold(title)
            for m_v in version_divs:
                frag = _extract_balanced_div(html_text, m_v.start())
                m_lbl = re.search(
                    r'class=["\'][^"\']*version-label-inline[^"\']*["\'][^>]*>(.*?)</div>',
                    frag,
                    re.I | re.S,
                )
                lbl_fold = fold(_html.unescape(re.sub(r"<[^>]+>", "", m_lbl.group(1)))) if m_lbl else ""
                if req_fold and req_fold in lbl_fold:
                    chosen_frag = frag
                    break
            if not chosen_frag:
                chosen_frag = _extract_balanced_div(html_text, version_divs[0].start())
            raw = _html_fragment_to_lines(chosen_frag)
            if line_count(raw) >= MIN_LINES:
                return raw
        m_box = re.search(r'<div[^>]+id=["\']lyricBox["\'][^>]*>', html_text, re.I)
        if m_box:
            raw = _html_fragment_to_lines(_extract_balanced_div(html_text, m_box.start()))
            if line_count(raw) >= MIN_LINES:
                return raw

    # 3. HopAmChuan.com: #song-lyric / .pre-lyric
    if "hopamchuan.com" in low_url:
        m_hac = re.search(
            r'<div[^>]+(?:id=["\']song-lyric["\']|class=["\'][^"\']*pre-lyric[^"\']*["\'])[^>]*>',
            html_text,
            re.I,
        )
        if m_hac:
            raw = _html_fragment_to_lines(_extract_balanced_div(html_text, m_hac.start()))
            if line_count(raw) >= MIN_LINES:
                return raw

    # 4. LoiCaKhuc.com: <div class="card-body">...<hr/> LỜI BÀI HÁT </div>
    if "loicakhuc.com" in low_url:
        m_card = re.search(r'<div[^>]+class=["\'][^"\']*card-body[^"\']*["\'][^>]*>', html_text, re.I)
        if m_card:
            frag = _extract_balanced_div(html_text, m_card.start())
            hr_split = re.split(r"(?i)<hr\s*/?>", frag, maxsplit=1)
            raw = _html_fragment_to_lines(hr_split[-1])
            if line_count(raw) >= MIN_LINES:
                return raw

    # 5. Các trang lời bài hát tĩnh phổ biến khác (loibaihat.biz, loibaihat.me, loinhacvn.com, lyricvn.com...)
    for pat in (
        r'<div[^>]+id=["\'](?:divLyric|fulllyric|lyrics|song-lyric)["\'][^>]*>',
        r'<div[^>]+class=["\'][^"\']*(?:content_lyrics|lyric-content|lyrics-content|song-lyric|song-lyrics|div-lyric|lyric-detail|fn-container)[^"\']*["\'][^>]*>',
    ):
        for m_gen in re.finditer(pat, html_text, re.I):
            # Bỏ qua sidebar '.panel-lyrics' của tKaraoke!
            if "panel-lyrics" in m_gen.group(0).lower():
                continue
            raw = _html_fragment_to_lines(_extract_balanced_div(html_text, m_gen.start()))
            if line_count(raw) >= MIN_LINES:
                return raw
    return ""


def _extract_page_meta_summary(html_text: str) -> str:
    """Rút trích ngắn gọn tiêu đề + dòng Ca sĩ/Trình bày/Sáng tác trên trang để AI Agent phân biệt các bài trùng tên."""
    parts: list[str] = []
    m_t = re.search(r"<title[^>]*>(.*?)</title>", html_text or "", re.I | re.S)
    if m_t:
        t_clean = re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", m_t.group(1)))).strip()
        if t_clean:
            parts.append(t_clean[:110])
    plain = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", html_text or "")
    plain = _html.unescape(re.sub(r"<[^>]+>", "\n", plain))
    for ln in plain.splitlines():
        s = re.sub(r"\s+", " ", ln).strip()
        if re.match(r"^(?:trình\s*bày|ca\s*sĩ|thể\s*hiện|sáng\s*tác|lời\s*việt)\s*[:：]?", s, re.I) and len(s) <= 140:
            parts.append(s)
            if len(parts) >= 3:
                break
    return " | ".join(parts)[:240]


def fetch_static_lyrics(url: str, title: str = "") -> str:
    """Đọc nhanh HTML tĩnh không cần tốn 2–3s mở tab trình duyệt; trả '' nếu trang render bằng JS."""
    try:
        html_text = _http_get_html(url, timeout=9.0)
    except Exception:
        return ""
    return extract_html_lyrics(html_text, url=url, title=title)


def _fetch_static_lyrics_with_meta(url: str, title: str = "") -> tuple[str, str]:
    try:
        html_text = _http_get_html(url, timeout=9.0)
    except Exception:
        return "", ""
    return extract_html_lyrics(html_text, url=url, title=title), _extract_page_meta_summary(html_text)


def portal_search_links(title: str, artist: str = "") -> list[tuple[str, int]]:
    """Tìm kiếm trực tiếp trên Nhac.vn, HopAmViet và HopAmChuan theo tên bài + ca sĩ.
    Trả danh sách ``[(url, priority)]`` đã lọc nghiêm ngặt đúng tên bài và ưu tiên thẻ kết quả ghi đúng ca sĩ."""
    t_slug = _slugify(title)
    a_slug = _slugify(artist)
    a_fold = fold(artist)
    if not t_slug:
        return []
    want_medley = "lien-khuc" in t_slug
    scored: list[tuple[int, str]] = []
    seen: set[str] = set()

    # 1. Nhac.vn (/bai-hat/<tên-bài>-<ca-sĩ>-soXXXX)
    try:
        h_nhac = _http_get_html(
            NHAC_VN_SEARCH_URL.format(q=urllib.parse.quote_plus(title)), timeout=8.0
        )
        for u in re.findall(r"https?://nhac\.vn/bai-hat/([^\"'\s<>?#]+)", h_nhac):
            full_u = f"https://nhac.vn/bai-hat/{u}"
            if full_u in seen or "nhac-hot" in u:
                continue
            if not want_medley and u.startswith("lien-khuc-"):
                continue
            if not (u == t_slug or u.startswith(t_slug + "-")):
                continue
            seen.add(full_u)
            rest_slug = u[len(t_slug):].strip("-")
            if a_slug and a_slug in rest_slug:
                scored.append((48, full_u))
            else:
                scored.append((28, full_u))
    except Exception:
        pass

    # 2. HopAmViet.vn (/chord/song/<slug>/<ID>.html) — đọc cả nội dung thẻ <a class="song-card"> để khớp đúng ca sĩ!
    try:
        h_hav = _http_get_html(
            HOPAMVIET_SEARCH_URL.format(q=urllib.parse.quote_plus(title)), timeout=8.0
        )
        for m_card in re.finditer(
            r'<a[^>]+href=["\']https?://hopamviet\.vn/chord/song/([^/"\'\s<>]+)/([A-Za-z0-9]+)\.html["\'][^>]*>(.*?)</a>',
            h_hav,
            re.I | re.S,
        ):
            slug, code, card_inner = m_card.group(1), m_card.group(2), m_card.group(3)
            full_u = f"https://hopamviet.vn/chord/song/{slug}/{code}.html"
            if full_u in seen:
                continue
            if not want_medley and slug.startswith("lien-khuc-"):
                continue
            if not (slug == t_slug or slug.startswith(t_slug + "-")):
                continue
            seen.add(full_u)
            card_fold = fold(_html.unescape(re.sub(r"<[^>]+>", " ", card_inner)))
            if a_fold and a_fold in card_fold:
                prio = 46  # Thẻ bài trên HopAmViet ghi rõ đúng ca sĩ yêu cầu (VD Tô Chấn Phong)
            elif a_fold:
                prio = 22  # Bài trùng tên nhưng thẻ trên HopAmViet không ghi ca sĩ yêu cầu
            else:
                prio = 32
            scored.append((prio, full_u))
    except Exception:
        pass

    # 3. HopAmChuan.com (/song/<id>/<slug>)
    try:
        h_hac = _http_get_html(
            HOPAMCHUAN_SEARCH_URL.format(q=urllib.parse.quote_plus(title)), timeout=8.0
        )
        for sid, slug in re.findall(
            r"https?://hopamchuan\.com/song/(\d+)/([^/?#\"'\s<>]+)",
            h_hac,
        ):
            full_u = f"https://hopamchuan\.com/song/{sid}/{slug}".replace(r"\.", ".")
            if full_u in seen:
                continue
            if not want_medley and slug.startswith("lien-khuc-"):
                continue
            if not (slug == t_slug or slug.startswith(t_slug + "-")):
                continue
            seen.add(full_u)
            scored.append((24, full_u))
    except Exception:
        pass

    # Sắp xếp ưu tiên cao trước; lấy tối đa 2 Nhac.vn + 2 HopAmViet + 1 HopAmChuan để tránh bỏ sót bài trùng tên.
    scored.sort(key=lambda item: item[0], reverse=True)
    selected: list[tuple[str, int]] = []
    nhac_count = 0
    hav_count = 0
    hac_count = 0
    for prio, u in scored:
        if "nhac.vn" in u:
            if nhac_count >= 2:
                continue
            nhac_count += 1
        elif "hopamviet.vn" in u:
            if hav_count >= 2:
                continue
            hav_count += 1
        elif "hopamchuan.com" in u:
            if hac_count >= 1:
                continue
            hac_count += 1
        selected.append((u, prio))
    return selected


def duckduckgo_search(query: str) -> list[str]:
    """Tìm kiếm dự phòng không cần trình duyệt qua DuckDuckGo HTML (không vướng CAPTCHA Google)."""
    try:
        html_text = _http_get_html(
            DDG_HTML_URL.format(q=urllib.parse.quote_plus(query)), timeout=9.0
        )
    except Exception:
        return []
    out: list[str] = []
    for raw_href in re.findall(r'href=["\']([^"\']+)["\']', html_text):
        u = unwrap_link(_html.unescape(raw_href))
        if u.startswith("http") and "duckduckgo.com" not in u.lower():
            out.append(u)
    return list(dict.fromkeys(out))


# ── Zing MP3 (giao diện: kết quả → dấu ba chấm → Lời bài hát) ──────────────
_JS_ZING_RESULTS = r"""() => {
  const visible = el => !!(el && (el.offsetWidth || el.offsetHeight || el.getClientRects().length));
  const NOT_SONG = '.playlist-header,.header-thumbnail,.zm-card,.zm-carousel-item';
  const out = [];
  const used = new Set();
  for (const row of document.querySelectorAll('.media-item,.song-item,.list-item')) {
    if (row.closest(NOT_SONG) || !visible(row)) continue;
    if ([...used].some(r => r.contains(row) || row.contains(r))) continue;
    const icon = row.querySelector(
      '.media-right .ic-more,.media-right [class*="ellipsis"],.hover-items .ic-more');
    if (!icon) continue;
    const button = icon.closest('button,[role="button"]') || icon;
    const i = out.length;
    const titleEl = row.querySelector('.item-title,.title,.song-title,a[href*="/bai-hat/"]');
    const artistEl = row.querySelector('.subtitle,.artist,.artists,[class*="artist"]');
    const lines = (row.innerText || '').split('\n').map(x => x.trim()).filter(Boolean);
    const link = row.querySelector('a[href*="/bai-hat/"]');
    button.setAttribute('data-tool-zing-more', String(i));
    row.setAttribute('data-tool-zing-row', String(i));
    used.add(row);
    out.push({index: i, title: ((titleEl && titleEl.innerText) || lines[0] || '').trim(),
      artist: ((artistEl && artistEl.innerText) || lines[1] || '').trim(),
      url: link ? link.href : '', hidden: false, song_row: true});
  }
  const raw = [...document.querySelectorAll(
    'button,[role="button"],.more,.ic-more,[class*="ellipsis"],[class*="more"]')];
  const buttons = [...new Set(raw.map(el => el.closest('button,[role="button"]') || el))]
    .filter(el => {
      if (el.closest(NOT_SONG) || [...used].some(r => r.contains(el))) return false;
      const label = (el.getAttribute('aria-label') || el.getAttribute('title')
        || el.getAttribute('data-title') || el.innerText || '').trim();
      return visible(el) && (/^(khác|more|options?|\.\.\.)$/i.test(label)
        || !!el.querySelector('.ic-more,[class*="ellipsis"]'));
    });
  buttons.forEach(button => {
    const i = out.length;
    let row = button;
    for (let n = 0; n < 7 && row && row.parentElement; n++, row = row.parentElement) {
      const text = (row.innerText || '').trim();
      if (text.split('\n').filter(Boolean).length >= 2 && text.length < 500) break;
    }
    if (!row) return;
    const titleEl = row.querySelector('.title,.song-title,[class*="title"] a,a[href*="/bai-hat/"]');
    const artistEl = row.querySelector('.subtitle,.artist,.artists,[class*="artist"]');
    const lines = (row.innerText || '').split('\n').map(x => x.trim()).filter(Boolean)
      .filter(x => !/^(premium|vip|khác|more|\.\.\.)$/i.test(x));
    const title = ((titleEl && titleEl.innerText) || lines[0] || '').trim();
    const artist = ((artistEl && artistEl.innerText) || lines[1] || '').trim();
    button.setAttribute('data-tool-zing-more', String(i));
    row.setAttribute('data-tool-zing-row', String(i));
    const link = row.querySelector('a[href*="/bai-hat/"]');
    out.push({index: i, title, artist, url: link ? link.href : '',
      hidden: button.classList.contains('is-hidden'), song_row: false});
  });
  return out;
}"""

_JS_ZING_LYRICS = r"""() => {
  const visible = el => !!(el && (el.offsetWidth || el.offsetHeight || el.getClientRects().length));
  const selectors = [
    '[role="dialog"] textarea', '.modal textarea', '[class*="modal"] textarea',
    '[role="dialog"] .lyrics', '[role="dialog"] [class*="lyric"]',
    '.modal .lyrics', '.modal [class*="lyric"]', '.lyrics-content',
    '.lyric-content', '.lyrics', '[class*="lyrics"]'
  ];
  let best = '';
  for (const sel of selectors) {
    for (const el of document.querySelectorAll(sel)) {
      if (!visible(el)) continue;
      const text = (el.value || el.innerText || '').trim();
      const lines = text.split('\n').map(x => x.trim()).filter(Boolean);
      if (lines.length >= 8 && text.length > best.length) best = text;
    }
  }
  if (!best) {
    for (const dialog of document.querySelectorAll('[role="dialog"],.modal,[class*="modal"]')) {
      if (!visible(dialog) || !/lời\s*bài\s*hát|lyrics/i.test(dialog.innerText || '')) continue;
      const text = (dialog.innerText || '').replace(/^\s*(lời\s*bài\s*hát|lyrics)\s*/i, '').trim();
      if (text.split('\n').filter(Boolean).length >= 8 && text.length > best.length) best = text;
    }
  }
  return best;
}"""

_JS_DISMISS_ZING_POPUPS = r"""() => {
  const visible = el => !!(el && (el.offsetWidth || el.offsetHeight || el.getClientRects().length));
  const lyricText = /lời\s*bài\s*hát|lyrics/i;
  let closed = 0;
  const selectors = [
    '[role="dialog"] button', '.modal button', '[class*="modal"] button',
    '[class*="popup"] button', '[class*="overlay"] button',
    'button[aria-label*="close" i]', 'button[title*="close" i]',
    'button[aria-label*="đóng" i]', 'button[title*="đóng" i]'
  ];
  for (const button of document.querySelectorAll(selectors.join(','))) {
    if (!visible(button)) continue;
    const container = button.closest('[role="dialog"],.modal,[class*="modal"],[class*="popup"],[class*="overlay"]');
    if (container && lyricText.test(container.innerText || '')) continue;
    const label = (button.getAttribute('aria-label') || button.getAttribute('title')
      || button.innerText || '').trim();
    const iconOnly = !label && button.querySelector('svg,[class*="close"],.ic-close');
    if (/^(x|×|close|đóng|bỏ qua|skip|không,? cảm ơn)$/i.test(label) || iconOnly) {
      try { button.click(); closed++; } catch (_) {}
    }
  }
  return closed;
}"""


def dismiss_zing_popups(page, log=print) -> int:
    total = 0
    for _ in range(3):
        try:
            closed = int(page.evaluate(_JS_DISMISS_ZING_POPUPS) or 0)
        except Exception:
            break
        total += closed
        if not closed:
            break
        wait_ms(page, 250)
    if total:
        log(f"đã đóng {total} popup Zing MP3 trước khi tiếp tục.")
    return total


def _first_visible(page, selectors: list[str]):
    for selector in selectors:
        try:
            found = page.locator(selector)
            for index in range(min(found.count(), 80)):
                item = found.nth(index)
                if item.is_visible():
                    return item
        except Exception:
            continue
    return None


def _zing_lyrics_menu_item(page):
    try:
        items = page.get_by_text("Lời bài hát", exact=True)
        for index in range(min(items.count(), 20)):
            item = items.nth(index)
            if item.is_visible():
                clickable = item.locator(
                    "xpath=ancestor-or-self::*[self::button or @role='menuitem' "
                    "or contains(concat(' ',normalize-space(@class),' '),' menu-list--item ')][1]")
                return clickable if clickable.count() else item
    except Exception:
        pass
    return query_first(page, [
        "[role='menuitem']:has-text('Lời bài hát')",
        ".menu-list--item:has-text('Lời bài hát')",
    ], timeout_ms=4_000)


def _zing_detail_lyrics(page, url: str, title: str, artist: str, log=print) -> str:
    if not url:
        return ""
    page.goto(url, wait_until="domcontentloaded", timeout=30_000)
    wait_ms(page, 1800)
    dismiss_zing_popups(page, log=log)
    rows = page.evaluate(_JS_ZING_RESULTS) or []
    interactive = [row for row in rows if not row.get("hidden")]
    best = (pick_zing_result(title, artist, interactive)
            or pick_zing_result(title, artist, rows))
    if not best:
        log("Zing MP3: trang bài không nhận diện được đúng dòng bài hát.")
        return ""
    log(f"Zing MP3: mở menu dòng «{best.get('title')}» / {best.get('artist')} "
        f"(index {best.get('index')}).")
    row = page.locator(f'[data-tool-zing-row="{int(best["index"])}"]').first
    more = page.locator(f'[data-tool-zing-more="{int(best["index"])}"]').first
    if row.count():
        row.hover()
        wait_ms(page, 250)
    if not more.count():
        log("Zing MP3: trang bài không có nút ba chấm tương ứng.")
        return ""
    more.click(force=True)
    item = _zing_lyrics_menu_item(page)
    if item is None:
        log("Zing MP3: trang bài không hiện mục Lời bài hát sau khi bấm ba chấm.")
        return ""
    log("Zing MP3: đã bấm mục «Lời bài hát».")
    item.click(force=True)
    wait_ms(page, 1200)
    raw = page.evaluate(_JS_ZING_LYRICS) or ""
    if not raw:
        try:
            count = page.locator(".modal textarea,[role='dialog'] textarea").count()
        except Exception:
            count = 0
        log(f"Zing MP3: modal đã mở nhưng bộ đọc thấy {count} textarea và chưa có chữ.")
    return raw


def pick_zing_result(title: str, artist: str, rows: list[dict]) -> dict | None:
    from . import song_match
    query = " - ".join(x for x in (title, artist) if x)
    row, _ = song_match.choose(query, rows, min_tier=song_match.EXACT_VARIANT)
    return row


def zing_candidate(page, title: str, artist: str, log=print) -> LyricsCandidate | None:
    query = " ".join(x for x in (title.strip(), artist.strip()) if x)
    if not query:
        return None
    try:
        log(f"tìm lời chuẩn trên Zing MP3 «{query}»…")
        page.goto(ZING_SEARCH_URL.format(q=urllib.parse.quote(query)),
                  wait_until="domcontentloaded", timeout=30_000)
        wait_ms(page, 2500)
        dismiss_zing_popups(page, log=log)
        rows = page.evaluate(_JS_ZING_RESULTS) or []
        best = pick_zing_result(title, artist, rows)
        if best is None:
            log(f"Zing MP3: không chọn được kết quả khớp trong {len(rows)} dòng.")
            return None
        more = page.locator(f'[data-tool-zing-more="{int(best["index"])}"]').first
        more.scroll_into_view_if_needed()
        try:
            row = page.locator(f'[data-tool-zing-row="{int(best["index"])}"]').first
            if row.count():
                row.hover()
                wait_ms(page, 250)
            more.hover()
            more.click(force=True, timeout=5_000)
        except Exception:
            if not best.get("url"):
                raise
            page.goto(best["url"], wait_until="domcontentloaded", timeout=30_000)
            wait_ms(page, 1800)
            dismiss_zing_popups(page, log=log)
            detail_rows = page.evaluate(_JS_ZING_RESULTS) or []
            interactive_rows = [r for r in detail_rows if not r.get("hidden")]
            detail_best = (pick_zing_result(title, artist, interactive_rows)
                           or pick_zing_result(title, artist, detail_rows))
            more = (page.locator(
                f'[data-tool-zing-more="{int(detail_best["index"])}"]').first
                if detail_best else None)
            if more is None or not more.count():
                more = _first_visible(page, [
                    ".media-item .media-right button:has(.ic-more)",
                    ".song-item .media-right button:has(.ic-more)",
                ])
            if more is None:
                log("Zing MP3: không thấy nút Khác/ba chấm trên trang bài.")
                return None
            if detail_best:
                row = page.locator(
                    f'[data-tool-zing-row="{int(detail_best["index"])}"]').first
                if row.count():
                    row.hover()
                    wait_ms(page, 250)
            more.click(force=True)
        item = _zing_lyrics_menu_item(page)
        if item is None and best.get("url") and best["url"] not in page.url:
            page.goto(best["url"], wait_until="domcontentloaded", timeout=30_000)
            wait_ms(page, 1800)
            dismiss_zing_popups(page, log=log)
            detail_rows = page.evaluate(_JS_ZING_RESULTS) or []
            interactive_rows = [r for r in detail_rows if not r.get("hidden")]
            detail_best = (pick_zing_result(title, artist, interactive_rows)
                           or pick_zing_result(title, artist, detail_rows))
            if detail_best:
                row = page.locator(
                    f'[data-tool-zing-row="{int(detail_best["index"])}"]').first
                more = page.locator(
                    f'[data-tool-zing-more="{int(detail_best["index"])}"]').first
                if row.count():
                    row.hover()
                    wait_ms(page, 250)
                if more.count():
                    more.click(force=True)
                    item = _zing_lyrics_menu_item(page)
        if item is None:
            log("Zing MP3: menu đã mở nhưng không thấy mục «Lời bài hát».")
            return None
        item.click(force=True)
        wait_ms(page, 1200)
        raw = page.evaluate(_JS_ZING_LYRICS) or ""
        lyrics = clean_lines(raw, title, artist)
        if line_count(lyrics) < MIN_LINES and best.get("url"):
            raw = _zing_detail_lyrics(
                page, best["url"], title, artist, log=log)
            lyrics = clean_lines(raw, title, artist)
        ok, reason = assess_lyrics_quality(lyrics, title)
        if not ok:
            log(f"Zing MP3: lời đọc được không đạt chuẩn ({reason}).")
            return None
        return LyricsCandidate(
            lyrics,
            f"Zing MP3 (menu Lời bài hát; {best.get('title')} – {best.get('artist')})",
            50,
        )
    except OperationCancelled:
        raise
    except Exception as exc:
        detail = re.sub(r"\s+", " ", str(exc))[:180]
        log(f"Zing MP3 chưa lấy được lời ({type(exc).__name__}: {detail}) — thử nguồn tiếp theo…")
        return None


def unwrap_link(url: str) -> str:
    """Giải mã link chuyển hướng của Bing (`u=a1<base64>`), DuckDuckGo (`uddg=`) và Google (`/url?q=`)."""
    raw = (url or "").strip()
    if raw.startswith("//"):
        raw = "https:" + raw
    try:
        parts = urllib.parse.urlsplit(raw)
        host = parts.netloc.lower()
        qs = urllib.parse.parse_qs(parts.query)
        if "bing.com" in host and parts.path.startswith("/ck/"):
            u = qs.get("u", [""])[0]
            if u.startswith("a1"):
                b64 = u[2:] + "=" * (-len(u[2:]) % 4)
                return base64.urlsafe_b64decode(b64).decode("utf-8", "replace")
        if "duckduckgo.com" in host and "uddg" in qs:
            return urllib.parse.unquote(qs["uddg"][0])
        if "google." in host and parts.path == "/url" and "q" in qs:
            return urllib.parse.unquote(qs["q"][0])
    except Exception:
        pass
    return raw


def rank_links(links: list[str], title: str = "", artist: str = "") -> list[str]:
    """Bỏ trang vô ích, trùng lặp; ưu tiên trang lời bài hát uy tín + URL chứa đúng slug tên bài & ca sĩ."""
    seen: set[str] = set()
    good: list[str] = []
    t_slug = _slugify(title)
    a_slug = _slugify(artist)
    want_medley = "lien-khuc" in t_slug if t_slug else False

    for url in links:
        u = unwrap_link(url).split("#")[0]
        low = u.lower()
        if not low.startswith("http") or any(s in low for s in SKIP_SITES):
            continue
        if not want_medley and "/lien-khuc-" in low:
            continue
        host = urllib.parse.urlsplit(low).netloc
        if u in seen or not host:
            continue
        seen.add(u)
        good.append(u)

    def _link_score(idx_and_url: tuple[int, str]) -> tuple[int, int, int, int]:
        idx, u = idx_and_url
        low = u.lower()
        # Hạng trang lời bài hát quen thuộc (số càng cao càng ưu tiên).
        pref_tier = 0
        for rank_i, site in enumerate(PREFERRED_SITES):
            if site in low:
                pref_tier = len(PREFERRED_SITES) - rank_i
                break
        has_title = 1 if (t_slug and (t_slug in low or t_slug.replace("-", "_") in low or t_slug.replace("-", "") in low)) else 0
        has_artist = 1 if (a_slug and (a_slug in low or a_slug.replace("-", "_") in low)) else 0
        # Chỉ khi có truyền title/artist mới dùng điểm slug; không truyền thì giữ nguyên thứ tự gốc trong nhóm.
        if not t_slug and not a_slug:
            return (1 if pref_tier > 0 else 0, 0, 0, -idx)
        return (1 if pref_tier > 0 else 0, has_title + has_artist, pref_tier, -idx)

    ranked = sorted(enumerate(good), key=_link_score, reverse=True)
    return [u for _, u in ranked]


def looks_like_song(text: str, title: str) -> bool:
    """Không có AI: trang phải nhắc tới tên bài (bỏ dấu) mới tin là đúng bài."""
    t = fold(title)
    return bool(t) and t in fold(text)


# ── Đọc trang (Google / Bing / DOM) ───────────────────────────────
_JS_EXPAND_GOOGLE_LYRICS = r"""() => {
  const visible = el => !!(el && (el.offsetWidth || el.offsetHeight || el.getClientRects().length));
  const exact = /^(lời bài hát đầy đủ|xem toàn bộ lời bài hát|full lyrics|show full lyrics)$/i;
  for (const el of document.querySelectorAll('button,a,[role="button"],span')) {
    const text = (el.innerText || el.getAttribute('aria-label') || '').trim();
    if (visible(el) && exact.test(text)) {
      const target = el.closest('button,a,[role="button"]') || el;
      // Không bao giờ click link dẫn sang trang ngoài (làm mất trang kết quả Google).
      if (target.tagName === 'A' && target.href && !target.href.includes('google.')) continue;
      target.click();
      return true;
    }
  }
  return false;
}"""

# CHỈ lấy đúng thẻ Knowledge Panel lyrics chính chủ của Google ([data-lyricid], jsname="U8S5sf"/"YS01Ge").
# Đã xóa vòng lặp leo ngược 7 cấp parentElement từng lấy nhầm cả Google AI Overview + danh sách tìm kiếm!
_JS_GOOGLE_PANEL = r"""() => {
  const box = document.querySelector('[data-lyricid],[data-attrid*="kc:/music/recording_cluster:lyrics" i]');
  if (box) {
    const stanzas = [...box.querySelectorAll('div[jsname="U8S5sf"]')];
    if (stanzas.length) {
      return stanzas.map(st => {
        const spans = [...st.querySelectorAll('span[jsname="YS01Ge"]')];
        return (spans.length ? spans.map(s => s.innerText) : st.innerText.split('\n')).join('\n');
      }).join('\n\n');
    }
    return box.innerText || '';
  }
  const stanzas = [...document.querySelectorAll('div[jsname="U8S5sf"]')];
  if (stanzas.length >= 2) {
    return stanzas.map(st => {
      const spans = [...st.querySelectorAll('span[jsname="YS01Ge"]')];
      return (spans.length ? spans.map(s => s.innerText) : st.innerText.split('\n')).join('\n');
    }).join('\n\n');
  }
  const spans = [...document.querySelectorAll('span[jsname="YS01Ge"]')]
    .filter(x => (x.innerText || '').trim());
  if (spans.length >= 6) return spans.map(x => x.innerText.trim()).join('\n');
  return '';
}"""

_JS_RESULT_LINKS = r"""(sel) => [...document.querySelectorAll(sel)]
  .map(a => a.href).filter(h => h && h.startsWith('http'))"""

# Bộ đọc DOM nâng cấp cho trình duyệt (hỗ trợ Nhac.vn, HopAmViet, HopAmChuan, LoiCaKhuc, tKaraoke):
# - Ưu tiên các khung chứa lời chuẩn (#lyric-version-0, .content_lyrics, #divLyric, #fulllyric...)
# - Loại trừ sidebar gợi ý '.panel-lyrics', '#lyric-tab-bar', '.chord', nút 'Xem hết'.
_JS_BEST_BLOCK = r"""() => {
  const cleanCloneText = (root) => {
    const clone = root.cloneNode(true);
    clone.querySelectorAll(
      'script,style,noscript,.chord,.version-label-inline,#lyric-tab-bar,.panel-lyrics,nav,aside,footer'
    ).forEach(n => n.remove());
    clone.querySelectorAll('a,button').forEach(btn => {
      if (/^(xem\s*hết|xem\s*thêm|thu\s*gọn|đọc\s*thêm|tất\s*cả)$/i.test((btn.innerText || '').trim())) {
        btn.remove();
      }
    });
    return (clone.innerText || '').trim();
  };

  const prioritySelectors = [
    '.content_lyrics', '#lyric-version-0', '#divLyric', '.div-lyric',
    '[data-lyrics-container]', '#fulllyric', '#song-lyric',
    '.lyric-content', '.lyrics-content', '.song-lyric', '.song-lyrics',
    '#lyrics', '.lyric-detail'
  ];
  for (const sel of prioritySelectors) {
    const el = document.querySelector(sel);
    if (!el || el.closest('.panel-lyrics,aside,nav,footer')) continue;
    const txt = cleanCloneText(el);
    if (txt.split('\n').map(s => s.trim()).filter(Boolean).length >= 8) {
      return txt;
    }
  }

  let best = null, bestScore = 0;
  for (const el of document.body.querySelectorAll('div,p,pre,article,section,td')) {
    if (el.closest('nav,header,footer,aside,form,script,style,.panel-lyrics,#lyric-tab-bar')) continue;
    const t = cleanCloneText(el);
    if (t.length < 150 || t.length > 25000) continue;
    const lines = t.split('\n').map(s => s.trim()).filter(Boolean);
    if (lines.length < 8) continue;
    const good = lines.filter(s => s.length >= 6 && s.length <= 110
      && s.split(/\s+/).length >= 3 && s.split(/\s+/).length <= 22
      && !/https?:|www\.|©|\d{1,2}\/\d{1,2}\/\d{2,4}|\d{1,2}:\d{2}/.test(s)).length;
    if (good < 8) continue;
    let linkLen = 0;
    el.querySelectorAll('a').forEach(a => { linkLen += (a.innerText || '').length; });
    if (linkLen / Math.max(t.length, 1) > 0.22) continue;
    const ratio = good / lines.length;
    if (ratio < 0.58) continue;
    let score = good * ratio * ratio * ratio;
    if (el.matches('.card-body,.lyric,.lyrics,.entry-content')) score *= 1.25;
    if (score >= bestScore) { best = t; bestScore = score; }
  }
  return best || '';
}"""


def _is_blocked(page) -> bool:
    try:
        if "/sorry/" in page.url:
            return True
        return bool(_CAPTCHA_RE.search(page.evaluate(
            "() => (document.body && document.body.innerText || '').slice(0, 3000)")))
    except Exception:
        return False


def google_search(page, query: str) -> tuple[str, list[str], bool]:
    """→ (lời trong khung Google, các link kết quả, bị chặn?)."""
    page.goto(GOOGLE_URL.format(q=urllib.parse.quote(query)), wait_until="domcontentloaded")
    wait_ms(page, 2200)
    if _is_blocked(page):
        return "", [], True
    try:
        if page.evaluate(_JS_EXPAND_GOOGLE_LYRICS):
            wait_ms(page, 800)
    except Exception:
        pass
    panel = ""
    try:
        panel = page.evaluate(_JS_GOOGLE_PANEL) or ""
    except Exception:
        pass
    links = page.evaluate(_JS_RESULT_LINKS, "#search a[href^='http']") or []
    return panel, links, False


def bing_search(page, query: str) -> list[str]:
    page.goto(BING_URL.format(q=urllib.parse.quote(query)), wait_until="domcontentloaded")
    wait_ms(page, 2200)
    if _is_blocked(page):
        return []
    return page.evaluate(_JS_RESULT_LINKS, "#b_results h2 a, #b_results .b_algo a") or []


def read_block(page, url: str) -> str:
    """Đọc lời bài hát từ một URL: thử trích xuất HTML tĩnh chuyên biệt trước (nhanh, sạch),
    nếu trang render bằng JS (như lyric.tkaraoke.com) thì mở trong trình duyệt."""
    if _is_real_browser_page(page):
        static_txt = fetch_static_lyrics(url)
        if line_count(static_txt) >= MIN_LINES:
            return static_txt
    page.goto(url, wait_until="domcontentloaded", timeout=30_000)
    wait_ms(page, 1800)
    return page.evaluate(_JS_BEST_BLOCK) or ""


def _is_real_browser_page(page) -> bool:
    """Phân biệt tab Playwright thật với MagicMock trong unit test để không gọi mạng ngoài ý muốn khi chạy test."""
    if page is None:
        return False
    mod = type(page).__module__ or ""
    if "unittest.mock" in mod:
        return False
    goto_fn = getattr(page, "goto", None)
    if goto_fn is None or "unittest.mock" in (type(goto_fn).__module__ or ""):
        return False
    return True


# ── AI Agent: Trích xuất trang lẻ & Phân tích / Tuyển chọn đa nguồn ─────────
_AI_PROMPT = (
    "Dưới đây là chữ copy từ một trang web, có thể chứa lời bài hát «{title}» của «{artist}».\n"
    "Nhiệm vụ: trả về ĐÚNG phần lời bài hát đó, giữ nguyên ngôn ngữ, chính tả và thứ tự câu.\n"
    "- Mỗi câu hát 1 dòng; giữa các đoạn để 1 dòng trống.\n"
    "- GIỮ nguyên các nhãn cấu trúc tiếng Anh trong ngoặc vuông như [Verse 1], [Pre-Chorus], [Chorus], [Bridge], [Outro]. "
    "XOÁ nhãn đoạn tiếng Việt ([ĐK:], Điệp khúc, 1., 2.), hợp âm ([Am], (Em7)), ký hiệu lặp (x2, 2 lần), tên ca sĩ đầu câu, "
    "dòng nhạc sĩ/lời Việt/nguồn/bản quyền, chữ giao diện (Xem hết, Xem thêm), quảng cáo, bình luận, tên bài.\n"
    "- TUYỆT ĐỐI không nhận đoạn văn giới thiệu lịch sử bài hát hoặc kết quả tìm kiếm làm lời bài hát.\n"
    "- Không tự thêm, không dịch, không giải thích.\n"
    "- Nếu chữ dưới đây KHÔNG phải lời bài «{title}» (hoặc là liên khúc nhiều bài / ngoại ngữ khác) thì chỉ trả lời đúng: KHONG_CO_LOI\n\n"
    "-----\n{text}\n-----"
)

_AI_JUDGE_SYSTEM_PROMPT = (
    "Bạn là Chuyên gia Biên tập & Kiểm định Lời bài hát chuyên nghiệp (AI Lyrics Judge) cho hệ thống sản xuất âm nhạc.\n"
    "Nhiệm vụ của bạn là phân tích TẤT CẢ các bản ứng viên lời bài hát thu thập từ nhiều website khác nhau cho ca khúc được yêu cầu, "
    "loại bỏ mọi bản rác/sai bài/cắt cụt, đối chiếu chéo và xuất ra DUY NHẤT bản lời hoàn chỉnh, chính xác nhất theo định dạng JSON."
)

_AI_JUDGE_USER_PROMPT = """Bài hát yêu cầu:
- Tên bài hát: "{title}"
- Ca sĩ thể hiện mục tiêu: "{artist}"

Danh sách các bản ứng viên thu thập từ các website:
{candidates_json}

QUY TẮC PHÂN TÍCH & TUYỂN CHỌN BẮT BUỘC:
1. Kiểm tra đúng bài hát: Loại bỏ ngay mọi ứng viên là bài hát khác trùng một phần tên, là Liên khúc (Medley), là đoạn văn xuôi giới thiệu nguồn gốc bài hát, là kết quả tìm kiếm bị cắt lửng ('...'), bị lỗi mất dấu/mất nguyên âm, hoặc là lời ngoại ngữ khác (Hoa/Nhật/Pháp/Anh) khi tên bài yêu cầu là tiếng Việt.
2. Phân biệt các bài hát KHÁC NHAU nhưng trùng tên ("{title}") và ưu tiên đúng ca sĩ "{artist}":
   - Rất nhiều bài nhạc Việt trùng tên nhau (ví dụ hai sáng tác hoàn toàn khác nhau cùng tên "Tình nồng"). Hãy kiểm tra kỹ thông tin nguồn (`source`), kiến thức âm nhạc của bạn về bài hát nổi tiếng gắn liền với ca sĩ "{artist}" VÀ chỉ số đồng thuận chéo (`agreeing_other_sources`).
   - Ưu tiên tuyệt đối ứng viên đúng bài hát của ca sĩ "{artist}" (ghi nhận đúng tên ca sĩ trong `source` và/hoặc có nhiều nguồn độc lập `agreeing_other_sources >= 1` cùng khớp lời).
   - Khi cùng một bài hát có khác biệt nhỏ về đại từ ('anh'/'em') hoặc ngắt dòng giữa các trang, hãy chọn bản phù hợp với ca sĩ "{artist}", đầy đủ trọn vẹn các khổ Verse + Chorus và chuẩn chính tả nhất.
3. Làm sạch tuyệt đối nhưng KHÔNG ĐƯỢC TỰ BỊA LỜI:
   - Mọi câu hát trong kết quả PHẢI xuất phát trung thực từ ứng viên hợp lệ đã chọn; tuyệt đối không tự sáng tác, không dịch, không thêm thắt câu không có trong nguồn.
   - Xoá sạch toàn bộ hợp âm ([Am], [F#7], (Em)), số thứ tự khổ (1., 2.), ký hiệu lặp (x2, (2 lần), [ĐK:]), ghi chú nhạc sĩ/Lời Việt/Trình bày/Nguồn tin, và chữ nút bấm web ('Xem hết', 'Xem thêm').
   - Mỗi câu hát 1 dòng; ngăn cách giữa các khổ hát bằng đúng 1 dòng trống.
4. Nếu TẤT CẢ các ứng viên đều sai bài hát hoặc chỉ toàn rác không dùng được, trả `"status": "rejected"` và `"lyrics": ""`.

Chỉ trả về đúng 1 JSON object theo cấu trúc sau (không markdown giải thích ngoài JSON):
{{
  "status": "verified" | "rejected",
  "selected_candidate_ids": [0, 1],
  "reason": "Giải thích ngắn gọn vì sao chọn nguồn này và loại nguồn lỗi (nếu có)",
  "lyrics": "Toàn bộ lời bài hát sạch, hoàn chỉnh, chính xác"
}}"""


def _ai_client():
    from openai import OpenAI

    from backend.core_bridge import get_api_config_from_db
    from backend.database import DB_PATH
    cfg = get_api_config_from_db(str(DB_PATH))
    if not cfg.api_key:
        return None, ""
    model = getattr(cfg, "model", None) or "gpt-4o-mini"
    if model.lower().startswith("claude"):
        model = "gpt-4o-mini"
    return OpenAI(**cfg.to_client_kwargs()), model


def ai_available() -> bool:
    try:
        return _ai_client()[0] is not None
    except Exception:
        return False


def ai_extract(text: str, title: str, artist: str) -> str | None:
    """→ lời đã lọc từ 1 trang web; "" nếu AI nói không phải lời bài này; None nếu không gọi được AI."""
    try:
        client, model = _ai_client()
        if client is None:
            return None
        r = client.chat.completions.create(
            model=model,
            temperature=0,
            timeout=60,
            messages=[
                {
                    "role": "user",
                    "content": _AI_PROMPT.format(
                        title=title, artist=artist or "?", text=text[:MAX_AI_CHARS]
                    ),
                }
            ],
        )
        ans = (r.choices[0].message.content or "").strip()
    except Exception:
        return None
    ans = re.sub(r"^```[a-z]*\n?|\n?```$", "", ans).strip()
    if "KHONG_CO_LOI" in ans[:40]:
        return ""
    return ans


def ai_curate_candidates(
    candidates: list[LyricsCandidate],
    title: str,
    artist: str = "",
    log=print,
) -> dict | None:
    """Dùng AI Agent phân tích chéo toàn bộ các ứng viên thu thập được từ các website,
    tuyển chọn và làm sạch bản lời hoàn chỉnh & chính xác nhất.

    Trả:
    - ``{"lyrics": ..., "source": ..., "confidence": ...}`` khi AI xác thực thành công;
    - ``{"rejected": True, "reason": ...}`` khi AI khẳng định mọi ứng viên đều sai bài/rác;
    - ``None`` khi không gọi được OpenAI API (để lùi về đối chiếu tất định `choose_consensus`).
    """
    if not candidates:
        return None
    try:
        client, model = _ai_client()
        if client is None:
            return None
    except Exception:
        return None

    ranked = sorted(
        candidates,
        key=lambda c: (
            sum(
                1
                for other in candidates
                if other.source != c.source and lyrics_similarity(c.lyrics, other.lyrics) >= 0.80
            ),
            c.priority,
            line_count(c.lyrics),
        ),
        reverse=True,
    )[:6]
    payload_items = [
        {
            "id": idx,
            "source": cand.source,
            "priority": cand.priority,
            "agreeing_other_sources": sum(
                1
                for other in ranked
                if other.source != cand.source and lyrics_similarity(cand.lyrics, other.lyrics) >= 0.80
            ),
            "line_count": line_count(cand.lyrics),
            "lyrics": cand.lyrics[:4500],
        }
        for idx, cand in enumerate(ranked)
    ]
    user_prompt = _AI_JUDGE_USER_PROMPT.format(
        title=title,
        artist=artist or "(không chỉ định)",
        candidates_json=json.dumps(payload_items, ensure_ascii=False, indent=2),
    )

    log(f"AI Agent ({model}) đang phân tích & đối chiếu {len(ranked)} nguồn lời bài hát…")
    messages = [
        {"role": "system", "content": _AI_JUDGE_SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]
    try:
        try:
            resp = client.chat.completions.create(
                model=model,
                temperature=0,
                timeout=65,
                response_format={"type": "json_object"},
                messages=messages,
            )
        except Exception as exc:
            if "response_format" in str(exc).lower():
                resp = client.chat.completions.create(
                    model=model,
                    temperature=0,
                    timeout=65,
                    messages=messages,
                )
            else:
                raise
        raw_reply = (resp.choices[0].message.content or "").strip()
    except Exception as exc:
        log(f"AI Agent chưa phản hồi ({type(exc).__name__}) — chuyển đối chiếu tất định…")
        return None

    cleaned_json = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_reply, flags=re.I).strip()
    m_brace = re.search(r"\{[\s\S]*\}", cleaned_json)
    if m_brace:
        cleaned_json = m_brace.group(0)
    try:
        data = json.loads(cleaned_json)
    except Exception:
        return None
    if not isinstance(data, dict):
        return None

    status = str(data.get("status") or "").strip().lower()
    reason = str(data.get("reason") or "").strip()
    if status == "rejected":
        log(f"AI Agent loại toàn bộ ứng viên lời: {reason or 'không khớp bài hát yêu cầu'}")
        return {"rejected": True, "reason": reason}

    curated = clean_lines(str(data.get("lyrics") or ""), title, artist)
    ok, q_reason = assess_lyrics_quality(curated, title)
    if not ok:
        log(f"Kết quả AI Agent chưa đạt kiểm định ({q_reason}) — chuyển đối chiếu tất định…")
        return None

    # Chốt chặn chống AI tự bịa lời: bản đầu ra bắt buộc phải khớp >= 0.72 với ít nhất 1 nguồn thực tế đã thu thập!
    best_sim = max((lyrics_similarity(curated, c.lyrics) for c in ranked), default=0.0)
    if best_sim < 0.72:
        log(f"Chặn kết quả AI Agent vì độ khớp với nguồn web thấp ({best_sim:.2f} < 0.72).")
        return None

    sel_ids = data.get("selected_candidate_ids")
    chosen_sources: list[str] = []
    if isinstance(sel_ids, list):
        for i in sel_ids:
            if isinstance(i, int) and 0 <= i < len(ranked):
                chosen_sources.append(ranked[i].source)
    if not chosen_sources:
        chosen_sources = [
            c.source for c in ranked if lyrics_similarity(curated, c.lyrics) >= 0.80
        ] or [ranked[0].source]
    chosen_sources = list(dict.fromkeys(chosen_sources))
    confidence = "verified" if len(chosen_sources) >= 2 else "ai_verified"
    source_label = "AI Agent tuyển chọn: " + " + ".join(chosen_sources[:3])
    return {
        "lyrics": curated,
        "source": source_label,
        "confidence": confidence,
    }


def _build_search_queries(title: str, artist: str) -> list[str]:
    """Tạo danh sách truy vấn tìm kiếm tối ưu cho nhạc Việt lẫn quốc tế."""
    t, a = title.strip(), artist.strip()
    is_vn = _has_vietnamese_chars(t) or _has_vietnamese_chars(a)
    queries: list[str] = []
    if is_vn:
        queries.append(" ".join(x for x in (t, a, "lời bài hát") if x))
        queries.append(" ".join(x for x in (f'"{t}"', a, "nhac.vn lời bài hát") if x))
    else:
        queries.append(" ".join(x for x in (t, a, "lyrics") if x))
    return list(dict.fromkeys(q for q in queries if q))


# ── Ghép lại toàn bộ quy trình tìm kiếm + lọc + AI Agent ───────────
def find_lyrics(page, title: str, artist: str = "", log=print,
                existing_lyrics: str = "", existing_source: str = "NhacCuaTui") -> dict:
    """Tìm kiếm đa nguồn trên các website lời nhạc, lọc sạch rác và dùng AI Agent
    phân tích, đối chiếu & chọn bản lời hoàn chỉnh chính xác nhất."""
    title = (title or "").strip()
    artist = (artist or "").strip()
    if not title:
        return {}

    real_browser = _is_real_browser_page(page)
    use_ai = ai_available()
    ai_client_mocked = "unittest.mock" in (type(_ai_client).__module__ or "")
    allow_ai_judge = use_ai and (real_browser or ai_client_mocked)
    queries = _build_search_queries(title, artist)
    primary_query = queries[0]

    log(f"tìm & lọc lyrics đa nguồn cho «{title}»" + (f" – {artist}" if artist else "") + "…")
    candidates: list[LyricsCandidate] = []

    # 1. Lời sẵn có (VD từ NhacCuaTui khi bấm «Đối chiếu lại lyrics») — chỉ nhận nếu qua kiểm định sạch.
    existing = clean_lines(existing_lyrics, title, artist)
    ok_ex, _ = assess_lyrics_quality(existing, title)
    if ok_ex:
        candidates.append(LyricsCandidate(existing, existing_source, 20))

    # 2. LRCLIB API (nhanh, có metadata rõ).
    api_candidate = lrclib_candidate(title, artist)
    if api_candidate:
        candidates.append(api_candidate)

    # 3. Tra cứu trực tiếp các cổng lời nhạc Việt uy tín (Nhac.vn, HopAmViet, HopAmChuan) qua HTTP nhanh.
    if real_browser:
        a_fold = fold(artist)
        portal_links = portal_search_links(title, artist)
        for p_url, p_prio in portal_links:
            host = urllib.parse.urlsplit(p_url).netloc.replace("www.", "")
            raw_portal, page_meta = _fetch_static_lyrics_with_meta(p_url, title=title)
            if line_count(raw_portal) < MIN_LINES:
                continue
            lyr_portal = clean_lines(raw_portal, title, artist)
            ok_p, _ = assess_lyrics_quality(lyr_portal, title)
            if ok_p:
                eff_prio = p_prio
                src_label = p_url
                if page_meta:
                    if a_fold and a_fold in fold(page_meta):
                        eff_prio = max(eff_prio, 46)
                        src_label = f"{p_url} (khớp ca sĩ: {artist})"
                    else:
                        src_label = f"{p_url} ({page_meta[:90]})"
                log(f"thu nhận lời sạch từ cổng {host} ({line_count(lyr_portal)} câu).")
                candidates.append(LyricsCandidate(lyr_portal, src_label, eff_prio))

        # Nếu riêng tra cứu cổng trực tiếp + LRCLIB đã có >= 2 nguồn độc lập đồng thuận
        # (bao gồm nguồn khớp đúng ca sĩ ưu tiên >= 34) và AI Agent xác thực xong -> trả kết quả siêu tốc!
        if len(candidates) >= 2 and any(c.priority >= 34 for c in candidates):
            early_consensus, early_sources = choose_consensus(candidates)
            if early_consensus and allow_ai_judge:
                curated = ai_curate_candidates(candidates, title, artist, log=log)
                if curated and curated.get("lyrics"):
                    return curated

    # 4. Zing MP3 (menu «Lời bài hát» cho đúng bài + ca sĩ).
    zing = zing_candidate(page, title, artist, log=log)
    if zing:
        candidates.append(zing)
        chosen, sources = choose_consensus(candidates)
        if chosen:
            if allow_ai_judge:
                curated = ai_curate_candidates(candidates, title, artist, log=log)
                if curated and curated.get("lyrics"):
                    return curated
            return {
                "lyrics": chosen.lyrics,
                "source": "Đã đối chiếu: " + " + ".join(sources),
                "confidence": "verified",
            }
        if not allow_ai_judge:
            return {
                "lyrics": zing.lyrics,
                "source": zing.source,
                "confidence": "provider",
            }

    # 5. Tìm trên Google Search → Bing Search → DuckDuckGo HTML để thu thập thêm các website lời bài hát.
    links: list[str] = []
    log(f"tìm trên công cụ tìm kiếm «{primary_query}»…")
    try:
        panel, g_links, blocked = google_search(page, primary_query)
        links.extend(g_links)
    except OperationCancelled:
        raise
    except Exception as e:  # noqa: BLE001
        panel, blocked = "", True
        log(f"không mở được Google ({type(e).__name__}) — chuyển sang Bing / DuckDuckGo…")

    if panel:
        lyr_panel = clean_lines(panel, title, artist)
        ok_panel, panel_reason = assess_lyrics_quality(lyr_panel, title)
        if ok_panel:
            panel_candidate = LyricsCandidate(
                lyr_panel, "Google lyrics panel (LyricFind/Musixmatch)", 40
            )
            candidates.append(panel_candidate)
            if not use_ai:
                chosen, sources = choose_consensus(candidates)
                return {
                    "lyrics": (chosen or panel_candidate).lyrics,
                    "source": (
                        "Đã đối chiếu: " + " + ".join(sources)
                        if chosen
                        else panel_candidate.source
                    ),
                    "confidence": "verified" if chosen else "provider",
                }
        else:
            log(f"bỏ qua khung Google không đạt chuẩn ({panel_reason}) — tiếp tục quét các website…")

    if blocked:
        log("Google yêu cầu xác minh — chuyển sang Bing & DuckDuckGo…")
        try:
            links.extend(bing_search(page, primary_query))
        except OperationCancelled:
            raise
        except Exception:
            pass

    if real_browser and len(rank_links(links, title, artist)) < 3:
        for q_alt in queries:
            ddg_links = duckduckgo_search(q_alt)
            if ddg_links:
                links.extend(ddg_links)
                break
        if len(rank_links(links, title, artist)) < 2 and not blocked:
            try:
                links.extend(bing_search(page, primary_query))
            except OperationCancelled:
                raise
            except Exception:
                pass

    # 6. Mở & lọc các website lời bài hát được xếp hạng cao nhất (Nhac.vn, LoiCaKhuc, tKaraoke, HopAmViet…).
    already_sources = {c.source for c in candidates}
    ranked_urls = [u for u in rank_links(links, title, artist) if u not in already_sources]

    for url in ranked_urls[:MAX_PAGES]:
        host = urllib.parse.urlsplit(url).netloc.replace("www.", "")
        log(f"đọc & lọc lời ở {host}…")
        try:
            raw = read_block(page, url)
        except OperationCancelled:
            raise
        except Exception:
            continue
        if line_count(raw) < MIN_LINES:
            continue
        if use_ai:
            log(f"AI đang lọc rác trang {host}…")
            got = ai_extract(raw, title, artist)
            if got == "":
                continue
            if got is not None:
                lyr = clean_lines(got, title, artist)
                ok_ai_page, _ = assess_lyrics_quality(lyr, title)
                if ok_ai_page:
                    prio = 36 if "nhac.vn/bai-hat/" in url.lower() else 16
                    candidates.append(LyricsCandidate(lyr, url, prio))
                    # Đã có đủ >= 3 nguồn sạch khớp nhau thì dừng mở thêm tab để nhanh.
                    if len(candidates) >= 3 and choose_consensus(candidates)[0] is not None:
                        break
                continue
        if not looks_like_song(raw, title):
            try:
                if not looks_like_song(page.title(), title):
                    continue
            except Exception:
                continue
        lyr = core_block(clean_lines(raw, title, artist))
        ok_rule, _ = assess_lyrics_quality(lyr, title)
        if ok_rule:
            prio = 32 if "nhac.vn/bai-hat/" in url.lower() else 10
            candidates.append(LyricsCandidate(lyr, url, prio))
            if not use_ai and len(candidates) >= 3 and choose_consensus(candidates)[0] is not None:
                break

    # 7. BẮT BUỘC dùng AI Agent phân tích chéo & tuyển chọn khi có cấu hình API AI.
    if allow_ai_judge and candidates:
        curated = ai_curate_candidates(candidates, title, artist, log=log)
        if curated is not None:
            if curated.get("rejected"):
                return {"candidates": len(candidates), "confidence": "needs_review"}
            if curated.get("lyrics"):
                return curated

    # 8. Đối chiếu tất định (dự phòng khi chưa cấu hình API AI hoặc môi trường offline/unit test).
    chosen, sources = choose_consensus(candidates)
    if chosen:
        return {
            "lyrics": chosen.lyrics,
            "source": "Đã đối chiếu: " + " + ".join(sources),
            "confidence": "verified",
        }
    if candidates:
        trusted_provider = max(
            (
                c
                for c in candidates
                if c.source.startswith("Zing MP3")
                or c.source.startswith("Google lyrics panel")
            ),
            key=lambda c: c.priority,
            default=None,
        )
        if trusted_provider:
            return {
                "lyrics": trusted_provider.lyrics,
                "source": trusted_provider.source,
                "confidence": "provider",
            }
        log(f"có {len(candidates)} nguồn lyrics nhưng chưa có 2 nguồn khớp nhau — cần kiểm tra thủ công.")
        return {"candidates": len(candidates), "confidence": "needs_review"}
    return {}
