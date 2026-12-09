"""platform_utils.py — Chỗ khác nhau giữa Windows / macOS / Linux (2026-12-10).

Tool viết trên Windows nên có vài đường dẫn cứng kiểu ``C:/Windows/Fonts/...``,
``explorer.exe``, ``C:\\Program Files\\...``. Module này gom các chỗ đó lại để
cùng một mã nguồn chạy được trên:

* Windows 10 / 11 (như cũ — không đổi hành vi),
* macOS chip Intel và chip Apple (M1/M2/M3/M4),
* Linux (best-effort).
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from functools import lru_cache
from pathlib import Path
from typing import Iterable, Optional

_WIN_DRIVE = re.compile(r"^[A-Za-z]:[\\/]")


def is_windows(platform: Optional[str] = None) -> bool:
    return (platform or sys.platform) == "win32"


def is_mac(platform: Optional[str] = None) -> bool:
    return (platform or sys.platform) == "darwin"


# ── Mở thư mục / file bằng trình quản lý file của hệ điều hành ───────────────

def open_in_file_manager(target: str, select: bool = False,
                         platform: Optional[str] = None) -> None:
    """Mở ``target`` trong File Explorer (Windows) / Finder (Mac) / trình quản
    lý file (Linux). ``select=True``: mở thư mục chứa và chọn sẵn file."""
    plat = platform or sys.platform
    path = os.path.normpath(target)
    if is_windows(plat):
        if select:
            subprocess.Popen(["explorer", "/select,", path])
        else:
            os.startfile(path)  # type: ignore[attr-defined]
    elif is_mac(plat):
        subprocess.Popen(["open", "-R", path] if select else ["open", path])
    else:
        folder = os.path.dirname(path) if select and os.path.isfile(path) else path
        subprocess.Popen(["xdg-open", folder])


# ── Font chữ (thumbnail / shorts) ────────────────────────────────────────────

def font_dirs(platform: Optional[str] = None) -> list[Path]:
    plat = platform or sys.platform
    home = Path.home()
    if is_windows(plat):
        local = os.environ.get("LOCALAPPDATA")
        dirs = [Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"]
        if local:
            dirs.append(Path(local) / "Microsoft" / "Windows" / "Fonts")
        return dirs
    if is_mac(plat):
        return [
            home / "Library" / "Fonts",
            Path("/Library/Fonts"),
            Path("/System/Library/Fonts/Supplemental"),
            Path("/System/Library/Fonts"),
            # Microsoft Office cho Mac kèm sẵn nhiều font Windows.
            Path("/Applications/Microsoft Word.app/Contents/Resources/DFonts"),
            Path("/Applications/Microsoft PowerPoint.app/Contents/Resources/DFonts"),
        ]
    return [home / ".fonts", home / ".local" / "share" / "fonts",
            Path("/usr/local/share/fonts"), Path("/usr/share/fonts")]


# Font Windows → font CÙNG HỌ có sẵn trên macOS (tên file trong font_dirs).
# Chỉ ghép khi thật sự cùng kiểu chữ; font không có bản tương đương thì bỏ qua
# (danh mục chỉ hiện font có trên máy, tiêu đề rơi về font dự phòng bên dưới).
MAC_FONT_EQUIV: dict[str, tuple[str, ...]] = {
    "arial.ttf": ("Arial.ttf",),
    "arialbd.ttf": ("Arial Bold.ttf",),
    "ariblk.ttf": ("Arial Black.ttf",),
    "georgia.ttf": ("Georgia.ttf",),
    "georgiab.ttf": ("Georgia Bold.ttf",),
    "impact.ttf": ("Impact.ttf",),
    "times.ttf": ("Times New Roman.ttf",),
    "timesbd.ttf": ("Times New Roman Bold.ttf",),
    "trebuc.ttf": ("Trebuchet MS.ttf",),
    "trebucbd.ttf": ("Trebuchet MS Bold.ttf",),
    "verdana.ttf": ("Verdana.ttf",),
    "verdanab.ttf": ("Verdana Bold.ttf",),
    "tahoma.ttf": ("Tahoma.ttf",),
    "tahomabd.ttf": ("Tahoma Bold.ttf",),
    "pala.ttf": ("Palatino.ttc",),
    "palab.ttf": ("Palatino.ttc",),
    "brushsci.ttf": ("Brush Script.ttf",),
    "papyrus.ttf": ("Papyrus.ttc",),
    "rock.ttf": ("Rockwell.ttc",),
    "gil_____.ttf": ("GillSans.ttc", "Gill Sans.ttc"),
    "gilsanub.ttf": ("GillSans.ttc", "Gill Sans.ttc"),
    "coprgtb.ttf": ("Copperplate.ttc",),
    "coprgtl.ttf": ("Copperplate.ttc",),
    "bod_b.ttf": ("Bodoni 72.ttc",),
    "bkant.ttf": ("Palatino.ttc",),
    "gara.ttf": ("Baskerville.ttc",),
    "garabd.ttf": ("Baskerville.ttc",),
    "segoeuib.ttf": ("Arial Bold.ttf",),
    "seguisb.ttf": ("Arial Bold.ttf",),
    "segoeui.ttf": ("Arial.ttf",),
    "seguibl.ttf": ("Arial Black.ttf",),
    "msyh.ttc": ("PingFang.ttc", "STHeiti Light.ttc", "Hiragino Sans GB.ttc"),
    "msyhbd.ttc": ("STHeiti Medium.ttc", "PingFang.ttc", "Hiragino Sans GB.ttc"),
    "simsun.ttc": ("Songti.ttc", "STHeiti Light.ttc"),
}

# Font dự phòng (đủ dấu tiếng Việt) khi không tìm được font đã chọn.
FALLBACK_FONTS: dict[str, dict[str, tuple[str, ...]]] = {
    "darwin": {
        "bold": ("Arial Bold.ttf", "Arial Unicode.ttf", "Helvetica.ttc",
                 "Verdana Bold.ttf", "Times New Roman Bold.ttf"),
        "regular": ("Arial.ttf", "Arial Unicode.ttf", "Helvetica.ttc",
                    "Verdana.ttf", "Times New Roman.ttf"),
        "cjk": ("PingFang.ttc", "STHeiti Medium.ttc", "STHeiti Light.ttc",
                "Hiragino Sans GB.ttc", "Songti.ttc", "Arial Unicode.ttf"),
    },
    "linux": {
        "bold": ("DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf", "NotoSans-Bold.ttf"),
        "regular": ("DejaVuSans.ttf", "LiberationSans-Regular.ttf", "NotoSans-Regular.ttf"),
        "cjk": ("NotoSansCJK-Regular.ttc", "wqy-microhei.ttc", "DejaVuSans.ttf"),
    },
}


@lru_cache(maxsize=8)
def _font_index(dirs: tuple[str, ...]) -> dict[str, str]:
    """Tên file font (chữ thường) → đường dẫn đầy đủ, quét các thư mục font."""
    idx: dict[str, str] = {}
    for d in dirs:
        root = Path(d)
        if not root.is_dir():
            continue
        try:
            for p in root.rglob("*"):
                if p.suffix.lower() in (".ttf", ".ttc", ".otf") and p.is_file():
                    idx.setdefault(p.name.lower(), str(p))
        except OSError:
            continue
    return idx


def _index(platform: Optional[str], dirs: Optional[Iterable[Path]]) -> dict[str, str]:
    use = tuple(str(d) for d in (dirs if dirs is not None else font_dirs(platform)))
    return _font_index(use)


def resolve_font(path: str, platform: Optional[str] = None,
                 dirs: Optional[Iterable[Path]] = None) -> str:
    """Đường dẫn font Windows → font tương ứng trên máy hiện tại.

    Windows hoặc file có sẵn → giữ nguyên. Mac/Linux: tìm đúng tên file trong
    thư mục font (người dùng có thể đã cài font Windows), rồi tới font cùng họ
    (MAC_FONT_EQUIV). Không tìm được → trả lại đường dẫn cũ (không tồn tại —
    nơi gọi tự bỏ qua)."""
    plat = platform or sys.platform
    if is_windows(plat):
        return path
    # Đường dẫn kiểu Windows («C:/…») không bao giờ có trên Mac/Linux → dò tiếp.
    if not _WIN_DRIVE.match(path) and Path(path).exists():
        return path
    idx = _index(plat, dirs)
    name = Path(path).name.lower()
    if name in idx:
        return idx[name]
    if is_mac(plat):
        for alt in MAC_FONT_EQUIV.get(name, ()):
            hit = idx.get(alt.lower())
            if hit:
                return hit
    return path


def fallback_fonts(kind: str, platform: Optional[str] = None,
                   dirs: Optional[Iterable[Path]] = None) -> list[str]:
    """Danh sách font dự phòng CÓ THẬT trên máy (Mac/Linux) cho ``kind`` =
    bold / regular / cjk. Windows → [] (đã có font Windows sẵn)."""
    plat = platform or sys.platform
    if is_windows(plat):
        return []
    table = FALLBACK_FONTS["darwin" if is_mac(plat) else "linux"]
    idx = _index(plat, dirs)
    out = []
    for name in table.get(kind, ()):
        hit = idx.get(name.lower())
        if hit and hit not in out:
            out.append(hit)
    return out


def portable_fonts(paths: Iterable[str], kind: str = "bold",
                   platform: Optional[str] = None,
                   dirs: Optional[Iterable[Path]] = None) -> list[str]:
    """Danh sách font Windows → bản dùng được trên máy hiện tại + font dự
    phòng. Windows: trả nguyên danh sách."""
    paths = list(paths)
    if is_windows(platform):
        return paths
    out: list[str] = []
    for p in paths:
        r = resolve_font(p, platform, dirs)
        if r not in out:
            out.append(r)
    for f in fallback_fonts(kind, platform, dirs):
        if f not in out:
            out.append(f)
    return out


# ── Trình duyệt Chrome / Cốc Cốc ─────────────────────────────────────────────

def chrome_candidates(platform: Optional[str] = None) -> list[str]:
    plat = platform or sys.platform
    home = Path.home()
    if is_windows(plat):
        return [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            str(home / r"AppData\Local\Google\Chrome\Application\chrome.exe"),
        ]
    if is_mac(plat):
        return [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            str(home / "Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
        ]
    return ["/usr/bin/google-chrome", "/usr/bin/google-chrome-stable",
            "/opt/google/chrome/chrome"]


def coccoc_candidates(platform: Optional[str] = None) -> list[str]:
    plat = platform or sys.platform
    home = Path.home()
    if is_windows(plat):
        return [
            r"C:\Program Files\CocCoc\Browser\Application\browser.exe",
            r"C:\Program Files (x86)\CocCoc\Browser\Application\browser.exe",
            str(home / r"AppData\Local\CocCoc\Browser\Application\browser.exe"),
        ]
    if is_mac(plat):
        return [
            "/Applications/CocCoc.app/Contents/MacOS/CocCoc",
            "/Applications/Cốc Cốc.app/Contents/MacOS/Cốc Cốc",
            str(home / "Applications/CocCoc.app/Contents/MacOS/CocCoc"),
        ]
    return ["/usr/bin/coccoc-browser", "/opt/coccoc/browser/coccoc"]


def first_existing(paths: Iterable[str]) -> Optional[str]:
    for p in paths:
        if p and Path(p).exists():
            return p
    return None


# ── Giữ máy thức (macOS) ─────────────────────────────────────────────────────

def start_caffeinate() -> Optional[subprocess.Popen]:
    """macOS: chạy ``caffeinate -dims -w <pid>`` để máy không ngủ / tắt màn
    trong lúc chạy job. Tự dừng khi tool tắt. Hệ khác → None."""
    if not is_mac():
        return None
    try:
        return subprocess.Popen(["caffeinate", "-dims", "-w", str(os.getpid())],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (OSError, ValueError):
        return None


__all__ = ["chrome_candidates", "coccoc_candidates", "fallback_fonts", "first_existing",
           "font_dirs", "is_mac", "is_windows", "open_in_file_manager", "portable_fonts",
           "resolve_font", "start_caffeinate"]
