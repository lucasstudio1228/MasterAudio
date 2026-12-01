"""Đổi nhân xưng lời bài hát để giọng NAM hát bài gốc của ca sĩ NỮ (2026-12-01).

Dùng khi thể loại có cài đặt cố định giọng Male (vd Blues Rock) mà bài gốc do nữ hát:
«Em yêu anh» → «Anh yêu em». Chỉ đổi từ xưng hô / từ chỉ giới; giữ nguyên số dòng
và số tiếng mỗi dòng để vẫn khớp giai điệu.

1. Hỏi ChatGPT web (hiểu ngữ cảnh: «em» là người hát hay người được nhắc tới).
2. Kiểm tra kết quả: cùng số dòng, cùng số tiếng mỗi dòng, chỉ đổi ít từ.
3. Không đạt / lỗi → đổi theo luật đơn giản: «anh» ↔ «em» (giữ cụm «anh em»).
"""
from __future__ import annotations

import re
from typing import Callable

MAX_CHANGED_RATIO = 0.35   # quá 35% số tiếng bị đổi = AI viết lại lời → không nhận

_PROMPT = """Bạn là biên tập lời bài hát tiếng Việt.
Lời dưới đây do CA SĨ NỮ hát. Bản cover sẽ do CA SĨ NAM hát.
Hãy đổi NHÂN XƯNG / XƯNG HÔ để giọng nam hát hợp lý:
- người hát tự xưng «em» → «anh»; người hát gọi người yêu là «anh» → «em»;
- các từ chỉ giới của người hát / người được nhắc tới khi cần (vd «cô gái» ↔ «chàng trai», «nàng» ↔ «chàng»).
LUẬT BẮT BUỘC:
- CHỈ đổi từ xưng hô / từ chỉ giới. Giữ nguyên MỌI từ khác, dấu câu, thứ tự.
- Giữ nguyên số dòng, dòng trống, và SỐ TIẾNG của từng dòng (đổi 1 tiếng lấy 1 tiếng).
- Nếu một dòng không cần đổi thì chép y nguyên.
- Chỉ trả về lời đã sửa, không giải thích, không thêm tiêu đề, không dùng ```.

LỜI GỐC:
{lyrics}"""

_WORD_RE = re.compile(r"\S+")


def _syllables(line: str) -> list[str]:
    return _WORD_RE.findall(line)


def _core(token: str) -> str:
    return re.sub(r"[^\w]", "", token, flags=re.UNICODE).casefold()


def check_swap(original: str, swapped: str) -> str:
    """'' nếu bản đổi hợp lệ, không thì lý do (tiếng Việt)."""
    a = original.strip("\n").split("\n")
    b = swapped.strip("\n").split("\n")
    if len(a) != len(b):
        return f"số dòng khác ({len(a)} → {len(b)})"
    total = changed = 0
    for i, (la, lb) in enumerate(zip(a, b), 1):
        wa, wb = _syllables(la), _syllables(lb)
        if len(wa) != len(wb):
            return f"dòng {i} đổi số tiếng ({len(wa)} → {len(wb)})"
        total += len(wa)
        changed += sum(1 for x, y in zip(wa, wb) if _core(x) != _core(y))
    if total and changed / total > MAX_CHANGED_RATIO:
        return f"đổi quá nhiều từ ({changed}/{total})"
    return ""


def _match_case(src: str, word: str) -> str:
    if src.isupper() and len(src) > 1:
        return word.upper()
    if src[:1].isupper():
        return word[:1].upper() + word[1:]
    return word


_SWAP = {"anh": "em", "em": "anh"}
_TOKEN_RE = re.compile(r"\w+", re.UNICODE)


def rule_swap(text: str) -> str:
    """Đổi «anh» ↔ «em» theo từng tiếng; giữ cụm «anh em» (anh em ruột / bạn bè)."""
    out_lines = []
    for line in text.split("\n"):
        toks = list(_TOKEN_RE.finditer(line))
        keep: set[int] = set()
        for i in range(len(toks) - 1):
            if toks[i].group().casefold() == "anh" and toks[i + 1].group().casefold() == "em":
                keep.update((i, i + 1))
        pieces, pos = [], 0
        for i, m in enumerate(toks):
            w = m.group()
            new = _SWAP.get(w.casefold())
            if new is None or i in keep:
                continue
            pieces.append(line[pos:m.start()])
            pieces.append(_match_case(w, new))
            pos = m.end()
        pieces.append(line[pos:])
        out_lines.append("".join(pieces))
    return "\n".join(out_lines)


def _clean_answer(ans: str) -> str:
    ans = (ans or "").strip()
    ans = re.sub(r"^```[a-zA-Z]*\n?|\n?```$", "", ans).strip()
    return ans


def lyrics_for_male_singer(
    lyrics: str,
    *,
    ask: Callable[[str], str] | None = None,
    log: Callable[[str], None] | None = None,
) -> str:
    """Trả lời bài hát đã đổi nhân xưng cho giọng nam hát (không sửa bản gốc)."""
    say = log or (lambda _m: None)
    if ask is not None:
        try:
            ans = _clean_answer(ask(_PROMPT.format(lyrics=lyrics.strip())))
            problem = check_swap(lyrics, ans) if ans else "AI trả lời rỗng"
            if not problem:
                say("Đổi nhân xưng (bài gốc giọng nữ → giọng nam hát): ChatGPT đã sửa xưng hô.")
                return ans
            say(f"Đổi nhân xưng: bản ChatGPT không đạt ({problem}) → đổi «anh»↔«em» theo luật.")
        except Exception as exc:  # noqa: BLE001 — lỗi web: dùng luật đơn giản
            if exc.__class__.__name__ == "OperationCancelled":
                raise
            say(f"Đổi nhân xưng: không hỏi được ChatGPT ({exc}) → đổi «anh»↔«em» theo luật.")
    return rule_swap(lyrics)
