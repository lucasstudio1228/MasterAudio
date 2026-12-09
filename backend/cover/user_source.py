"""Nhạc gốc do NGƯỜI DÙNG tự tải (2026-12-10).

Tool tự tìm bài trên NhacCuaTui / Zing / YouTube đôi khi chọn nhầm bản (sai ca
sĩ, sai nhạc sĩ). Người dùng có thể đưa thẳng file bài hát chính xác:

* lúc tạo project (Mix Set / Track lẻ từ danh sách) — mỗi bài 1 file, hoặc
* ở tab ① cho từng bài (nút «📁 Dùng file của tôi»).

Bài có file của người dùng được đánh dấu ``SourceSong.user_audio``: tool KHÔNG
tìm/tải nhạc nữa, giữ đúng «Tên bài - Ca sĩ» người dùng nhập. Mọi bước sau
(tìm lời, xuất tempo, Suno Cover, master, căn lời, mix, video) chạy như cũ — cả
khi bấm tay lẫn khi chạy tự động.
"""
from __future__ import annotations

import shutil
import time
import uuid
from pathlib import Path
from typing import Optional

from backend.database import DATA_DIR
from backend.models import SourceSong
from backend.video import config as vconfig

QUALITY_USER = "user"            # SourceSong.quality của file người dùng tải lên
REPLACED_DIR = "_da_thay_bang_file_cua_ban"
STAGING_ROOT = "tmp_uploads"


class UserAudioError(ValueError):
    """File người dùng đưa lên không dùng được (sai định dạng, trống…)."""


def check_ext(name: str) -> str:
    ext = Path(name or "").suffix.lower()
    if ext not in vconfig.AUDIO_EXTS:
        raise UserAudioError(
            f"«{Path(name or '').name or 'file'}»: không phải file nhạc được hỗ trợ "
            f"({', '.join(vconfig.AUDIO_EXTS)}).")
    return ext


def new_staging_dir() -> Path:
    """Thư mục tạm chứa file vừa tải lên, trước khi project/bài được tạo."""
    d = Path(DATA_DIR) / STAGING_ROOT / uuid.uuid4().hex
    d.mkdir(parents=True, exist_ok=True)
    return d


def cleanup_staging(d: Optional[Path]) -> None:
    if d is None:
        return
    try:
        d.resolve().relative_to((Path(DATA_DIR) / STAGING_ROOT).resolve())
    except (OSError, ValueError):
        return          # không bao giờ xoá thư mục ngoài vùng tạm của tool
    shutil.rmtree(d, ignore_errors=True)


def _unique(path: Path) -> Path:
    dest, i = path, 1
    while dest.exists():
        i += 1
        dest = path.with_name(f"{path.stem} {i}{path.suffix}")
    return dest


def _title_artist(query: str) -> tuple[str, str]:
    from .audio_sources import metadata_from_query
    meta = metadata_from_query(query or "")
    return (meta.get("title") or "").strip(), (meta.get("artist") or "").strip()


def _park_old(path: Path, folder: Path) -> None:
    """File nhạc gốc cũ (tool tự tải, có thể sai bài) → cất sang thư mục riêng,
    không xoá, để người dùng còn nghe lại nếu cần."""
    try:
        resolved = path.resolve()
        resolved.relative_to(folder.resolve())
        if not resolved.is_file():
            return
        parked = folder / REPLACED_DIR
        parked.mkdir(parents=True, exist_ok=True)
        target = parked / resolved.name
        if target.exists():
            target = parked / f"{resolved.stem}_{int(time.time())}{resolved.suffix}"
        resolved.replace(target)
    except (OSError, ValueError):
        pass


def attach(src: SourceSong, project_name: Optional[str], file: Path,
           original_name: str = "", *, move: bool = False) -> Path:
    """Đưa file nhạc gốc của người dùng vào media/<project>/nhac_goc/ và đánh dấu
    bài là «file của bạn». Chỉ sửa đối tượng ``src`` — bên gọi tự commit.

    Trả đường dẫn file đã lưu. ``src.project_id`` phải có sẵn.
    """
    from . import nct_jobs, tempo

    file = Path(file)
    ext = check_ext(original_name or file.name)
    if not file.is_file() or file.stat().st_size <= 0:
        raise UserAudioError(f"«{original_name or file.name}»: file trống hoặc không đọc được.")
    folder = nct_jobs.source_dir(src.project_id, project_name)
    folder.mkdir(parents=True, exist_ok=True)

    title, artist = _title_artist(src.query)
    title = title or src.title or Path(original_name or file.name).stem
    artist = artist or src.artist
    stem = nct_jobs.info_stem(title, artist, src.query)
    dest = _unique(folder / f"{stem} (file của bạn){ext}")
    if move:
        shutil.move(str(file), str(dest))
    else:
        shutil.copyfile(file, dest)

    old_file = Path(src.file_path) if src.file_path else None
    old_tempo = Path(src.tempo_file_path) if src.tempo_file_path else None
    if old_file and old_file.resolve() != dest.resolve():
        _park_old(old_file, folder)
    if old_tempo:
        try:
            old_tempo.resolve().relative_to(
                tempo.tempo_dir(src.project_id, project_name).resolve())
            old_tempo.unlink(missing_ok=True)
        except (OSError, ValueError):
            pass

    src.user_audio = True
    src.file_path, src.quality = str(dest.resolve()), QUALITY_USER
    src.title, src.artist = title, artist
    src.nct_url = ""                  # không còn link nguồn tool tự tìm
    # File nguồn đổi → bản tempo / ID Suno cũ không còn hợp lệ.
    src.tempo_factor, src.tempo_file_path = 1.0, ""
    src.suno_song_ids = src.suno_editor_song_id = ""
    src.suno_status, src.suno_error = "", None
    src.error = None
    return dest


def detach(src: SourceSong) -> None:
    """Bỏ chế độ «file của bạn»: lần chạy sau tool tự tìm & tải nhạc như cũ.
    File đã lưu được giữ lại trên đĩa (cất sang thư mục riêng)."""
    if src.file_path:
        p = Path(src.file_path)
        _park_old(p, p.parent)
    src.user_audio = False
    src.file_path = src.quality = ""
    src.tempo_factor, src.tempo_file_path = 1.0, ""
    src.suno_song_ids = src.suno_editor_song_id = ""
    src.suno_status, src.suno_error = "", None
    src.error = None


def parse_audio_map(raw: str | None, n_files: int) -> dict[str, int]:
    """JSON ``[{"line": "Tên bài - Ca sĩ", "index": 0}, …]`` → {dòng bài: chỉ số file}.

    ``index`` trỏ vào danh sách file gửi kèm (``audio_files``). Sai dữ liệu → ValueError.
    """
    import json

    from backend.song_options import norm_line

    raw = (raw or "").strip()
    if not raw:
        return {}
    try:
        items = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError("Danh sách file nhạc gốc không đọc được (JSON lỗi).") from exc
    if not isinstance(items, list):
        raise ValueError("Danh sách file nhạc gốc phải là một danh sách.")
    out: dict[str, int] = {}
    used: set[int] = set()
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Mỗi mục file nhạc gốc phải là một object.")
        line = norm_line(str(item.get("line") or ""))
        try:
            idx = int(item.get("index"))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"File nhạc gốc của «{line}» không hợp lệ.") from exc
        if not line:
            continue
        if not 0 <= idx < n_files:
            raise ValueError(f"File nhạc gốc của «{line}» bị thiếu — hãy chọn lại.")
        if idx in used:
            raise ValueError("Một file nhạc gốc đang được gán cho 2 bài — mỗi bài 1 file riêng.")
        used.add(idx)
        out[line] = idx
    return out


__all__ = ["QUALITY_USER", "UserAudioError", "attach", "check_ext", "cleanup_staging",
           "detach", "new_staging_dir", "parse_audio_map"]
