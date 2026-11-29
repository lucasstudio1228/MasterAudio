"""Cài đặt RIÊNG từng bài khi tạo Mix Set / Track lẻ từ danh sách (2026-11-29).

Người dùng có thể chọn cho từng bài: thể loại, phong cách cover, nhạc cụ nổi bật,
chủ đề. Trường để trống = bài đó theo cài đặt chung của lô.

Giao diện gửi lên một chuỗi JSON dạng danh sách:
    [{"line": "Tên bài - Ca sĩ", "music_style": "Deep House", "cover_style": "remix",
      "featured_instrument": "Saxophone", "theme": "mưa đêm"}, ...]
``featured_instrument`` vắng mặt / null = theo cài đặt chung; "" = AI tự chọn;
``NO_CREATIVE_INSTRUMENT`` = không thêm nhạc cụ; còn lại = tên nhạc cụ chỉ định.
"""
from __future__ import annotations

import json
from typing import Any, Optional

COVER_STYLES = ("ballad", "remix", "acoustic", "original")
MAX_GENRE = 60
MAX_THEME = 300
MAX_INSTRUMENT = 80
MAX_ITEMS = 60


def norm_line(line: str) -> str:
    """Cùng cách chuẩn hoá dòng bài như lúc tạo lô (bỏ khoảng trắng thừa)."""
    return " ".join((line or "").strip().split())


def _one_line(value: Any, limit: int, label: str) -> str:
    raw = "" if value is None else str(value)
    if "\n" in raw or "\r" in raw:
        raise ValueError(f"{label} chỉ được nằm trên 1 dòng.")
    text = " ".join(raw.split())
    if len(text) > limit:
        raise ValueError(f"{label} tối đa {limit} ký tự.")
    return text


def parse_song_options(raw: str | None) -> dict[str, dict]:
    """JSON từ giao diện → {dòng bài đã chuẩn hoá: {trường: giá trị}}.
    Chỉ giữ những bài thật sự có ít nhất 1 lựa chọn riêng. Sai dữ liệu → ValueError."""
    raw = (raw or "").strip()
    if not raw:
        return {}
    try:
        items = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError("Cài đặt từng bài không đọc được (JSON lỗi).") from exc
    if not isinstance(items, list):
        raise ValueError("Cài đặt từng bài phải là một danh sách.")
    if len(items) > MAX_ITEMS:
        raise ValueError(f"Cài đặt từng bài tối đa {MAX_ITEMS} bài.")
    out: dict[str, dict] = {}
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Mỗi bài trong cài đặt từng bài phải là một object.")
        line = norm_line(str(item.get("line") or ""))
        if not line:
            continue
        opt: dict[str, str] = {}
        genre = _one_line(item.get("music_style"), MAX_GENRE, f"Thể loại của «{line}»")
        if genre:
            opt["music_style"] = genre
        style = _one_line(item.get("cover_style"), 20, "Phong cách").lower()
        if style:
            if style not in COVER_STYLES:
                raise ValueError(f"Phong cách «{style}» không hợp lệ (bài «{line}»).")
            opt["cover_style"] = style
        theme = _one_line(item.get("theme"), MAX_THEME, f"Chủ đề của «{line}»")
        if theme:
            opt["theme"] = theme
        if item.get("featured_instrument") is not None:
            opt["featured_instrument"] = _one_line(
                item.get("featured_instrument"), MAX_INSTRUMENT, f"Nhạc cụ của «{line}»")
        if opt:
            out[line] = opt
    return out


def source_fields(opt: Optional[dict], default_instrument: str) -> dict:
    """Các cột SourceSong cho 1 bài (dùng khi tạo SourceSong)."""
    opt = opt or {}
    return {
        "featured_instrument": opt.get("featured_instrument", default_instrument),
        "song_music_style": opt.get("music_style", ""),
        "song_cover_style": opt.get("cover_style", ""),
        "song_theme": opt.get("theme", ""),
    }


def effective(src: Any, project_music_style: str, project_description: str,
              project_cover_style: str) -> tuple[str, str, str]:
    """(thể loại, mô tả/chủ đề, phong cách) dùng cho Suno của 1 bài:
    lựa chọn riêng của bài nếu có, không thì theo project."""
    return (
        (getattr(src, "song_music_style", "") or "").strip() or project_music_style,
        (getattr(src, "song_theme", "") or "").strip() or project_description,
        (getattr(src, "song_cover_style", "") or "").strip() or project_cover_style,
    )
