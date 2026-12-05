"""browser.py — Ẩn/Hiện trình duyệt tự động + thông báo cần người dùng (2026-12-05).

GET  /api/browser/state       → {hidden, windows, attention: [{id, message, ts}]}
POST /api/browser/visibility  {hidden: bool} → lưu lựa chọn + áp ngay cho cửa sổ đang mở.
Chỉ di chuyển CỬA SỔ trình duyệt do tool mở — không bấm/gõ gì vào trang.
"""
from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from backend.video import browser_visibility

router = APIRouter(prefix="/api/browser", tags=["browser"])


class VisibilityIn(BaseModel):
    hidden: bool


@router.get("/state")
def get_state(since: int = 0):
    st = browser_visibility.state()
    st["attention"] = browser_visibility.attention(since)
    return st


@router.post("/visibility")
def set_visibility(data: VisibilityIn):
    n = browser_visibility.set_hidden(data.hidden)
    return {"hidden": browser_visibility.is_hidden(), "windows": n}
