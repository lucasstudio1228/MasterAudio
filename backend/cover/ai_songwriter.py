"""ChatGPT sáng tác BÀI MỚI hoàn toàn từ ý tưởng (2026-11-29).

Hai bước, đều trả JSON:
1. ``plan_concepts``: từ 1 chủ đề → N ý tưởng bài khác nhau (tên, câu chuyện,
   cảm xúc, ngôi kể, giọng nam/nữ).
2. ``write_song``: viết lời theo luật vần + cấu trúc bài hát, rồi tự phê bình và
   sửa 1 lượt. Kết quả (lời có thẻ [Verse]/[Chorus]…) được đưa tiếp vào AI Music
   Director như lời gốc để dựng Styles/thông số Suno — workflow sau đó y như cũ.

Lời luôn là sáng tác mới: cấm chép lời bài có sẵn hay dùng tên ca sĩ thật.
"""
from __future__ import annotations

import json
import re
from typing import Any, Callable

from .genre_catalog import canonical_genre_context
from .music_line import line_profile

_FALLBACK_MODEL = "gpt-4o-mini"
MAX_SONG_CHARS = 3000
MAX_COUNT = 20


class SongwriterError(RuntimeError):
    """Lỗi sáng tác lời (ChatGPT web chưa đăng nhập, AI trả sai định dạng…)."""


_RULES_VI = """LUẬT SÁNG TÁC (bắt buộc):
1. VẦN: mỗi đoạn có vần chân rõ ràng (AABB hoặc ABAB), thêm vần lưng khi tự nhiên.
   Tiếng Việt: chữ cuối các câu cùng vần phải cùng nhóm thanh (bằng: không dấu/huyền;
   trắc: sắc/hỏi/ngã/nặng). Câu cuối mỗi đoạn và câu hook nên kết thúc bằng thanh BẰNG
   để dễ ngân. Không ép vần làm câu vô nghĩa.
2. NHỊP CÂU: các câu đi cặp trong cùng đoạn có số chữ (âm tiết) bằng nhau hoặc lệch
   tối đa 1; câu Verse 6–10 chữ, câu Chorus ngắn gọn 5–8 chữ, dễ hát theo.
3. CẤU TRÚC: [Intro] (không lời hoặc 1–2 câu) → [Verse 1] 4–8 câu → [Pre-Chorus] 2–4 câu
   → [Chorus] 4–8 câu có câu HOOK lặp lại → [Verse 2] 4–8 câu (phát triển câu chuyện,
   không lặp Verse 1) → [Pre-Chorus] → [Chorus] → [Bridge] 2–4 câu (góc nhìn/cao trào mới)
   → [Chorus] (lặp lần cuối) → [Outro] 1–2 câu. Mỗi thẻ 1 dòng riêng, CHỈ dùng đúng các
   thẻ: [Intro] [Verse 1] [Verse 2] [Pre-Chorus] [Chorus] [Bridge] [Outro] — không thêm chữ
   khác trong [ ] (không viết [Final Chorus], [Chorus 2], [Verse 1 - Soft]…).
4. HÌNH ẢNH: dùng chi tiết cụ thể (nơi chốn, đồ vật, thời tiết, mùa) thay vì sáo rỗng;
   giữ nhất quán ngôi kể (anh/em, tôi/người…) suốt bài.
5. HỢP THỂ LOẠI: chọn từ ngữ, độ dài câu và cảm xúc đúng thể loại/dòng nhạc đã chọn.
6. TÊN BÀI: 2–6 chữ, lấy ý từ câu hook, gợi cảm xúc, không trùng tên bài hit nổi tiếng.
7. BẢN QUYỀN: 100% sáng tác mới. CẤM chép hoặc nhại lời bài hát có sẵn, CẤM nhắc tên
   ca sĩ/nhạc sĩ/bài hát thật.
8. Lời chỉ gồm thẻ [..] và câu hát — không ghi chú, không số thứ tự, không ký hiệu lạ."""


def _say(log: Callable[[str], None] | None, msg: str) -> None:
    if log:
        try:
            log(msg)
        except Exception:
            pass


def _client_and_model(api_config: Any = None, log: Callable[[str], None] | None = None):
    """Phần Suno dùng ChatGPT WEB (2026-11-30), KHÔNG dùng API OpenAI bằng key —
    api_config chỉ còn để tương thích. Cửa sổ ChatGPT mở ở câu hỏi đầu tiên."""
    from .chatgpt_web import MODEL_TAG, ChatGPTWebSession
    return ChatGPTWebSession(log), MODEL_TAG


def _close(client: Any) -> None:
    close = getattr(client, "close", None)
    if callable(close):
        try:
            close()
        except Exception:
            pass


WEB_UNAVAILABLE = "ChatGPT web không dùng được"


def _chat_json(client: Any, model: str, system: str, user: str,
               temperature: float = 0.8) -> dict:
    if hasattr(client, "ask") and not hasattr(client, "chat"):
        from .chatgpt_web import ChatGPTWebError, build_prompt
        try:
            text = (client.ask(build_prompt(system, user)) or "").strip()
        except ChatGPTWebError as exc:
            raise SongwriterError(f"{WEB_UNAVAILABLE}: {exc}") from exc
        return _parse_reply(text)
    kwargs: dict[str, Any] = {
        "model": model, "temperature": temperature, "max_tokens": 4096,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": user}],
    }
    try:
        resp = client.chat.completions.create(
            response_format={"type": "json_object"}, **kwargs)
    except Exception as exc:
        if "response_format" in str(exc).lower():
            resp = client.chat.completions.create(**kwargs)
        else:
            raise
    return _parse_reply((resp.choices[0].message.content or "").strip())


def _parse_reply(text: str) -> dict:
    fenced = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, flags=re.I | re.S)
    if fenced:
        text = fenced.group(1).strip()
    try:
        obj = json.loads(text)
    except json.JSONDecodeError:
        a, b = text.find("{"), text.rfind("}")
        if a < 0 or b <= a:
            raise SongwriterError("ChatGPT trả về không phải JSON.")
        obj = json.loads(text[a:b + 1])
    if not isinstance(obj, dict):
        raise SongwriterError("ChatGPT trả về JSON sai dạng.")
    return obj


def _context(music_style: str, music_line: str) -> dict:
    line = line_profile(music_line)
    genre = canonical_genre_context(music_style) or {"label": (music_style or "").strip()
                                                     or "Vietnamese Ballad"}
    language = line.get("language") or "Vietnamese"
    return {"genre": genre, "music_line": line.get("label") or "Vietnamese",
            "language": language}


def _gender(value: Any) -> str:
    v = str(value or "").strip().lower()
    if v in ("male", "nam", "m"):
        return "male"
    if v in ("female", "nữ", "nu", "f"):
        return "female"
    return ""


def _clean_title(value: Any) -> str:
    t = " ".join(str(value or "").replace('"', "").replace("“", "").replace("”", "").split())
    return t[:80]


def plan_concepts(count: int, theme: str, *, music_style: str = "", music_line: str = "",
                  api_config: Any = None,
                  log: Callable[[str], None] | None = None) -> list[dict]:
    """→ list N ý tưởng {title, concept, mood, pov, vocal_gender}, khác nhau rõ rệt."""
    count = max(1, min(MAX_COUNT, int(count or 1)))
    theme = " ".join((theme or "").split())
    if not theme:
        raise SongwriterError("Hãy nhập chủ đề / ý tưởng cho bài hát.")
    client, model = _client_and_model(api_config, log)
    try:
        return _plan_concepts(client, model, count, theme, music_style, music_line, log)
    finally:
        _close(client)


def _plan_concepts(client: Any, model: str, count: int, theme: str, music_style: str,
                   music_line: str, log: Callable[[str], None] | None) -> list[dict]:
    ctx = _context(music_style, music_line)
    system = ("Bạn là nhạc sĩ kiêm A&R chuyên nghiệp. Lập kế hoạch các bài hát MỚI, "
              "mỗi bài một câu chuyện/góc nhìn riêng, không bài nào giống bài nào. "
              "Chỉ trả JSON.")
    user = json.dumps({
        "task": f"Lên {count} ý tưởng bài hát mới quanh chủ đề người dùng đưa ra.",
        "theme": theme, "genre": ctx["genre"], "music_line": ctx["music_line"],
        "lyrics_language": ctx["language"],
        "rules": ["Tên bài 2–6 chữ, bằng ngôn ngữ lời hát, không trùng nhau, "
                  "không trùng bài hit có sẵn.",
                  "concept: 2–3 câu mô tả câu chuyện, nhân vật, khoảnh khắc cụ thể.",
                  "vocal_gender: 'male' hoặc 'female' — chọn giọng hợp câu chuyện/ngôi kể.",
                  "Không nhắc tên ca sĩ, nhạc sĩ, bài hát có thật."],
        "output_format": {"songs": [{"title": "", "concept": "", "mood": "",
                                     "pov": "", "vocal_gender": "male|female"}]},
    }, ensure_ascii=False)
    _say(log, f"ChatGPT đang lên {count} ý tưởng bài mới…")
    obj = _chat_json(client, model, system, user, temperature=0.9)
    items = obj.get("songs") if isinstance(obj.get("songs"), list) else []
    out: list[dict] = []
    seen: set[str] = set()
    for it in items:
        if not isinstance(it, dict):
            continue
        title = _clean_title(it.get("title"))
        if not title or title.casefold() in seen:
            continue
        seen.add(title.casefold())
        out.append({"title": title,
                    "concept": " ".join(str(it.get("concept") or "").split())[:600],
                    "mood": " ".join(str(it.get("mood") or "").split())[:120],
                    "pov": " ".join(str(it.get("pov") or "").split())[:120],
                    "vocal_gender": _gender(it.get("vocal_gender"))})
        if len(out) >= count:
            break
    if not out:
        raise SongwriterError("ChatGPT không trả về ý tưởng bài hát nào.")
    while len(out) < count:  # AI trả thiếu → nhân bản ý tưởng, đổi góc nhìn khi viết
        base = out[len(out) % max(1, len(out))]
        out.append({**base, "title": f"{base['title']} {len(out) + 1}",
                    "concept": base["concept"] + " (Viết một góc nhìn/câu chuyện khác hẳn.)"})
    return out


_TAG_RE = re.compile(r"^\[[^\]]{1,60}\]$")


def validate_lyrics(lyrics: str) -> list[str]:
    """Kiểm tra cục bộ: có Chorus, đủ câu, không quá dài. → danh sách lỗi."""
    errs: list[str] = []
    lines = [ln.strip() for ln in (lyrics or "").splitlines() if ln.strip()]
    tags = [ln for ln in lines if _TAG_RE.match(ln)]
    sung = [ln for ln in lines if not _TAG_RE.match(ln)]
    if not any("chorus" in t.lower() for t in tags):
        errs.append("thiếu [Chorus]")
    if not any("verse" in t.lower() for t in tags):
        errs.append("thiếu [Verse]")
    if len(sung) < 12:
        errs.append(f"quá ít câu hát ({len(sung)}, cần ≥ 12)")
    if len(sung) > 60:
        errs.append(f"quá nhiều câu hát ({len(sung)}, tối đa 60)")
    if len(lyrics or "") > MAX_SONG_CHARS:
        errs.append(f"lời quá dài ({len(lyrics)} ký tự, tối đa {MAX_SONG_CHARS})")
    if any(len(ln) > 120 for ln in sung):
        errs.append("có câu hát quá dài (> 120 ký tự)")
    return errs


_CANON_TAGS = (("pre-chorus", "Pre-Chorus"), ("prechorus", "Pre-Chorus"),
               ("pre chorus", "Pre-Chorus"), ("chorus", "Chorus"), ("hook", "Chorus"),
               ("bridge", "Bridge"), ("intro", "Intro"), ("outro", "Outro"),
               ("verse", "Verse"))


def _canonical_tag(inner: str) -> str:
    """«Final Chorus» → «Chorus», «Verse 2 - Soft» → «Verse 2». Thẻ lạ → "" (bỏ).
    Chỉ giữ thẻ chuẩn để bộ đối chiếu lời (AI Music Director) không coi chữ trong
    thẻ là lời hát."""
    low = " ".join(inner.lower().replace("_", " ").split())
    for key, canon in _CANON_TAGS:
        if key in low:
            if canon == "Verse":
                m = re.search(r"verse\s*(\d+)", low)
                return f"Verse {m.group(1)}" if m else "Verse"
            return canon
    return ""


def _normalize_lyrics(text: Any) -> str:
    raw = str(text or "").replace("\r", "")
    out: list[str] = []
    for ln in raw.split("\n"):
        s = " ".join(ln.split())
        s = re.sub(r"^\d+[\.\)]\s*", "", s)
        if s.startswith("[") and s.endswith("]"):
            tag = _canonical_tag(s[1:-1])
            if not tag:
                continue
            s = f"[{tag}]"
            if out and out[-1] != "":
                out.append("")
        if s or (out and out[-1] != ""):
            out.append(s)
    return "\n".join(out).strip()


def write_song(concept: dict, *, music_style: str = "", music_line: str = "",
               api_config: Any = None, avoid_titles: list[str] | None = None,
               log: Callable[[str], None] | None = None) -> dict:
    """Viết lời cho 1 ý tưởng: nháp → tự phê bình + sửa. → {title, lyrics,
    vocal_gender, notes}."""
    client, model = _client_and_model(api_config, log)
    try:
        return _write_song(client, model, concept, music_style, music_line,
                           avoid_titles, log)
    finally:
        _close(client)


def _write_song(client: Any, model: str, concept: dict, music_style: str, music_line: str,
                avoid_titles: list[str] | None,
                log: Callable[[str], None] | None) -> dict:
    ctx = _context(music_style, music_line)
    system = ("Bạn là nhạc sĩ chuyên nghiệp, giỏi viết lời có vần, dễ hát, giàu hình ảnh "
              f"bằng {ctx['language']}. Chỉ trả JSON.\n" + _RULES_VI)
    brief = {
        "concept": concept, "genre": ctx["genre"], "music_line": ctx["music_line"],
        "lyrics_language": ctx["language"],
        "avoid_titles": list(avoid_titles or [])[:40],
        "output_format": {"title": "", "vocal_gender": "male|female",
                          "lyrics": "[Verse 1]\\n...", "rhyme_scheme": "",
                          "hook": "", "bpm_feel": ""},
    }
    _say(log, f"ChatGPT đang viết lời «{concept.get('title', '')}»…")
    draft = _chat_json(client, model, system, json.dumps(
        {"task": "Viết lời bài hát hoàn chỉnh theo ý tưởng và luật sáng tác.", **brief},
        ensure_ascii=False), temperature=0.85)
    draft_lyrics = _normalize_lyrics(draft.get("lyrics"))
    local_errs = validate_lyrics(draft_lyrics)
    _say(log, "ChatGPT đang tự soát vần, nhịp câu và sửa lời…")
    review = _chat_json(client, model, system, json.dumps({
        "task": ("Đóng vai giám khảo khó tính: soát từng đoạn bản nháp theo LUẬT SÁNG TÁC "
                 "(vần chân, nhóm thanh bằng/trắc, số chữ câu cặp, hook Chorus, hình ảnh, "
                 "ngôi kể, hợp thể loại), liệt kê lỗi rồi trả về BẢN ĐÃ SỬA hoàn chỉnh."),
        "draft": {"title": draft.get("title"), "lyrics": draft_lyrics},
        "local_check_errors": local_errs,
        **brief,
        "output_format": {**brief["output_format"], "issues_fixed": [""]},
    }, ensure_ascii=False), temperature=0.4)
    lyrics = _normalize_lyrics(review.get("lyrics")) or draft_lyrics
    errs = validate_lyrics(lyrics)
    if errs and not validate_lyrics(draft_lyrics):
        lyrics, errs = draft_lyrics, []
    if errs:
        raise SongwriterError("Lời ChatGPT viết chưa đạt: " + "; ".join(errs))
    title = (_clean_title(review.get("title")) or _clean_title(draft.get("title"))
             or _clean_title(concept.get("title")) or "Bài hát mới")
    gender = (_gender(review.get("vocal_gender")) or _gender(draft.get("vocal_gender"))
              or _gender(concept.get("vocal_gender")))
    notes = {k: review.get(k) or draft.get(k) for k in ("rhyme_scheme", "hook", "bpm_feel")}
    notes["issues_fixed"] = review.get("issues_fixed") or []
    _say(log, f"✅ Đã viết xong lời «{title}» ({len(lyrics)} ký tự).")
    return {"title": title, "lyrics": lyrics, "vocal_gender": gender, "notes": notes,
            "model": model}
