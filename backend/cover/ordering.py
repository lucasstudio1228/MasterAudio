"""Thứ tự bài trong project — giữ ĐỒNG BỘ giữa bài gốc (tab ①/②) và danh sách
phát của bản Mix (tab ③) khi người dùng kéo-thả sắp xếp (2026-12-01).

- Sắp xếp bài gốc  → các bản cover gắn với bài gốc đi theo đúng thứ tự đó.
- Sắp xếp tab ③    → bài gốc đổi theo thứ tự xuất hiện đầu tiên của bản cover.
Mục không liên kết (cover nhập tay không có bài gốc, bài gốc chưa có cover) giữ
nguyên chỗ cũ: chỉ các «ô» của mục có liên kết được xếp lại.
"""
from __future__ import annotations

from sqlmodel import Session, select

from backend.models import CoverSong, SourceSong


def fill_slots(current: list, movable: list, new_order: list) -> list:
    """Đặt ``new_order`` vào đúng các ô mà mục ``movable`` đang chiếm trong
    ``current``; mục khác giữ nguyên vị trí (so theo đối tượng)."""
    keys = {id(x) for x in movable}
    it = iter(new_order)
    return [next(it) if id(x) in keys else x for x in current]


def apply_order(ids: list[int], wanted: list[int]) -> list[int]:
    """Thứ tự mới: ID hợp lệ theo ``wanted`` (bỏ trùng/lạ), mục bị thiếu nối sau."""
    have = set(ids)
    order = list(dict.fromkeys(i for i in wanted if i in have))
    return order + [i for i in ids if i not in set(order)]


def _sources(session: Session, project_id: int) -> list[SourceSong]:
    return list(session.exec(select(SourceSong).where(SourceSong.project_id == project_id)
                             .order_by(SourceSong.position, SourceSong.id)).all())


def _covers(session: Session, project_id: int) -> list[CoverSong]:
    return list(session.exec(select(CoverSong).where(CoverSong.project_id == project_id)
                             .order_by(CoverSong.position, CoverSong.id)).all())


def _renumber(session: Session, rows: list) -> None:
    for pos, row in enumerate(rows, start=1):
        if row.position != pos:
            row.position = pos
            session.add(row)


def reorder_sources(session: Session, project_id: int, wanted: list[int]) -> None:
    """Đặt thứ tự bài gốc theo ``wanted``; bản cover đi theo. Không commit."""
    rows = _sources(session, project_id)
    by_id = {r.id: r for r in rows}
    order = apply_order([r.id for r in rows], wanted)
    _renumber(session, [by_id[i] for i in order])
    rank = {sid: i for i, sid in enumerate(order)}
    covers = _covers(session, project_id)
    linked = [c for c in covers if c.source_id in rank]
    linked_sorted = sorted(linked, key=lambda c: (rank[c.source_id], covers.index(c)))
    _renumber(session, fill_slots(covers, linked, linked_sorted))


def sync_sources_to_covers(session: Session, project_id: int) -> None:
    """Sau khi xếp lại tab ③: bài gốc xếp theo lần xuất hiện đầu tiên của bản
    cover của nó. Không commit."""
    covers = _covers(session, project_id)
    first: dict[int, int] = {}
    for i, c in enumerate(covers):
        if c.source_id is not None:
            first.setdefault(c.source_id, i)
    rows = _sources(session, project_id)
    linked = [r for r in rows if r.id in first]
    linked_sorted = sorted(linked, key=lambda r: first[r.id])
    _renumber(session, fill_slots(rows, linked, linked_sorted))
