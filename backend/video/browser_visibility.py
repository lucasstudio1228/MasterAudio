"""Ẩn/Hiện cửa sổ trình duyệt tự động (2026-12-05).

Mặc định trình duyệt chạy ẨN: vẫn là trình duyệt thật (Suno/Google dễ chặn
chế độ headless), nhưng cửa sổ được đặt RA NGOÀI màn hình. Chrome được mở với
cờ tắt "ngủ khi bị che" nên trang vẫn chạy bình thường khi không nhìn thấy.

Khi cần người dùng (captcha, đăng nhập…) và đang ẩn → KHÔNG tự bật cửa sổ mà
ghi một "thông báo" để giao diện hiện popup: «Hiện trình duyệt» / «Đóng».

Chỉ đụng tới cửa sổ của trình duyệt do CHÍNH tool mở (tiến trình con của
backend) — không đụng Chrome/Cốc Cốc riêng của người dùng hay profile GPM.
Mọi hàm Win32 an toàn gọi từ bất kỳ luồng nào; không bao giờ ném lỗi.
"""
from __future__ import annotations

import json
import os
import sys
import threading
import time
from pathlib import Path

_lock = threading.Lock()
_state: dict | None = None
_attention: list[dict] = []
_next_id = 1
_watcher: threading.Thread | None = None

OFFSCREEN_GAP = 200        # px cách mép trái màn hình ảo
HIDDEN_SIZE = (1400, 900)  # kích thước cửa sổ khi ẩn (trang vẫn bố cục như desktop)
WATCH_EVERY = 1.5          # giây — giữ cửa sổ mới mở cũng ở ngoài màn hình

# Trang vẫn chạy đủ nhanh khi cửa sổ không nhìn thấy (không bị Chrome cho "ngủ").
# KHÔNG thêm --disable-features=…: Chrome chỉ nhận cờ đó lần cuối → sẽ đè mất
# danh sách Playwright tự tắt.
KEEP_AWAKE_ARGS = [
    "--disable-backgrounding-occluded-windows",
    "--disable-renderer-backgrounding",
    "--disable-background-timer-throttling",
]


def _state_path() -> Path:
    from backend.database import DATA_DIR
    return Path(DATA_DIR) / "browser_visibility.json"


def _load() -> dict:
    global _state
    if _state is None:
        try:
            _state = json.loads(_state_path().read_text(encoding="utf-8"))
        except Exception:
            _state = {}
        _state.setdefault("hidden", True)   # mặc định: chạy ẩn
    return _state


def is_hidden() -> bool:
    with _lock:
        return bool(_load().get("hidden", True))


def launch_args(args: list[str]) -> list[str]:
    """Cờ mở trình duyệt: luôn thêm cờ chống "ngủ"; đang ẩn → mở sẵn ngoài màn hình."""
    out = [a for a in args if a not in KEEP_AWAKE_ARGS]
    if is_hidden() and sys.platform == "win32":
        out = [a for a in out if a != "--start-maximized"]
        x, y = _offscreen_xy()
        w, h = HIDDEN_SIZE
        out += [f"--window-position={x},{y}", f"--window-size={w},{h}"]
    return out + KEEP_AWAKE_ARGS


# ── Win32 ───────────────────────────────────────────────────────────

def _offscreen_xy() -> tuple[int, int]:
    try:
        import ctypes
        left = ctypes.windll.user32.GetSystemMetrics(76)   # SM_XVIRTUALSCREEN
    except Exception:
        left = 0
    return left - HIDDEN_SIZE[0] - OFFSCREEN_GAP, 0


def _descendant_pids() -> set[int]:
    """PID mọi tiến trình con/cháu của backend (Playwright → trình duyệt)."""
    import ctypes
    from ctypes import wintypes

    class PROCESSENTRY32W(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
                    ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_void_p),
                    ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
                    ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", ctypes.c_long),
                    ("dwFlags", wintypes.DWORD), ("szExeFile", ctypes.c_wchar * 260)]

    k32 = ctypes.windll.kernel32
    k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    snap = k32.CreateToolhelp32Snapshot(0x2, 0)   # TH32CS_SNAPPROCESS
    if not snap or snap == wintypes.HANDLE(-1).value:
        return set()
    children: dict[int, list[int]] = {}
    try:
        e = PROCESSENTRY32W()
        e.dwSize = ctypes.sizeof(PROCESSENTRY32W)
        ok = k32.Process32FirstW(snap, ctypes.byref(e))
        while ok:
            children.setdefault(e.th32ParentProcessID, []).append(e.th32ProcessID)
            ok = k32.Process32NextW(snap, ctypes.byref(e))
    finally:
        k32.CloseHandle(snap)
    out: set[int] = set()
    todo = [os.getpid()]
    while todo:
        for c in children.get(todo.pop(), ()):
            if c not in out and c != 0:
                out.add(c)
                todo.append(c)
    return out


def browser_windows() -> list[int]:
    """Cửa sổ chính (có tiêu đề) của trình duyệt do tool mở."""
    if sys.platform != "win32":
        return []
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        pids = _descendant_pids()
        if not pids:
            return []
        found: list[int] = []

        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        def cb(hwnd, _lp):
            if not user32.IsWindowVisible(hwnd) or not user32.GetWindowTextLengthW(hwnd):
                return True
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value not in pids:
                return True
            cls = ctypes.create_unicode_buffer(64)
            user32.GetClassNameW(hwnd, cls, 64)
            if cls.value.startswith("Chrome_WidgetWin"):
                found.append(int(hwnd))
            return True

        user32.EnumWindows(cb, 0)
        return found
    except Exception:
        return []


def is_offscreen(hwnd: int) -> bool:
    import ctypes
    from ctypes import wintypes
    r = wintypes.RECT()
    ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(r))
    return r.right <= ctypes.windll.user32.GetSystemMetrics(76) + 10


def _hide_window(hwnd: int) -> None:
    import ctypes
    user32 = ctypes.windll.user32
    if user32.IsIconic(hwnd) or user32.IsZoomed(hwnd):
        user32.ShowWindow(hwnd, 4)   # SW_SHOWNOACTIVATE: bỏ thu nhỏ/phóng to
    x, y = _offscreen_xy()
    w, h = HIDDEN_SIZE
    SWP_NOZORDER, SWP_NOACTIVATE = 0x4, 0x10
    user32.SetWindowPos(hwnd, 0, x, y, w, h, SWP_NOZORDER | SWP_NOACTIVATE)


def _show_window(hwnd: int) -> None:
    import ctypes
    user32 = ctypes.windll.user32
    if is_offscreen(hwnd):
        SWP_NOZORDER = 0x4
        user32.SetWindowPos(hwnd, 0, 40, 40, HIDDEN_SIZE[0], HIDDEN_SIZE[1], SWP_NOZORDER)
    user32.ShowWindow(hwnd, 3)       # SW_MAXIMIZE
    try:
        from backend.video.window_focus import _force_foreground
        _force_foreground(hwnd)
    except Exception:
        pass


def apply() -> int:
    """Áp trạng thái hiện tại cho mọi cửa sổ; trả số cửa sổ đã xử lý."""
    wins = browser_windows()
    hidden = is_hidden()
    for h in wins:
        try:
            if hidden:
                if not is_offscreen(h):
                    _hide_window(h)
            else:
                _show_window(h)
        except Exception:
            pass
    return len(wins)


def _watch() -> None:
    while True:
        time.sleep(WATCH_EVERY)
        try:
            if is_hidden():
                for h in browser_windows():
                    if not is_offscreen(h):
                        _hide_window(h)
        except Exception:
            pass


def ensure_watcher() -> None:
    """Luồng nền giữ cửa sổ mới mở (tab bật cửa sổ riêng, trình duyệt tự phóng to…)
    luôn ở ngoài màn hình khi đang ẩn."""
    global _watcher
    if sys.platform != "win32":
        return
    with _lock:
        if _watcher is None or not _watcher.is_alive():
            _watcher = threading.Thread(target=_watch, name="browser-visibility", daemon=True)
            _watcher.start()


def set_hidden(hidden: bool) -> int:
    with _lock:
        st = _load()
        st["hidden"] = bool(hidden)
        try:
            p = _state_path()
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(st), encoding="utf-8")
        except Exception:
            pass
    if hidden:
        ensure_watcher()
    return apply()


# ── Thông báo cần người dùng (popup) ────────────────────────────────

def notify_attention(message: str) -> dict:
    """Ghi 1 thông báo để giao diện hiện popup «Hiện trình duyệt / Đóng»."""
    global _next_id
    msg = " ".join(str(message or "").split())[:500] or \
        "Trình duyệt đang cần bạn xử lý (đăng nhập / xác minh…)."
    with _lock:
        item = {"id": _next_id, "message": msg, "ts": time.time()}
        _next_id += 1
        _attention.append(item)
        del _attention[:-20]
    return item


def attention(since_id: int = 0) -> list[dict]:
    with _lock:
        return [dict(a) for a in _attention if a["id"] > since_id]


def state() -> dict:
    return {"hidden": is_hidden(), "windows": len(browser_windows()),
            "attention": attention(), "platform": sys.platform}


__all__ = ["KEEP_AWAKE_ARGS", "apply", "attention", "browser_windows", "ensure_watcher",
           "is_hidden", "is_offscreen", "launch_args", "notify_attention", "set_hidden", "state"]
