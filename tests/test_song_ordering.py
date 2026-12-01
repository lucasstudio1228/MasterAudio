"""Kéo-thả sắp xếp thứ tự bài, đồng bộ bài gốc ↔ thứ tự phát (2026-12-01)."""
from __future__ import annotations

import unittest

from sqlmodel import Session, SQLModel, create_engine, select

from backend.cover.ordering import apply_order, fill_slots
from backend.models import CoverSong, Project, SourceSong, Track
from backend.routers import cover as cover_router
from backend.routers import sources as sources_router


class SongOrderingTests(unittest.TestCase):
    def setUp(self):
        self.eng = create_engine("sqlite://")
        SQLModel.metadata.create_all(self.eng)
        with Session(self.eng) as s:
            p = Project(name="Thứ tự")
            s.add(p)
            s.flush()
            self.pid = p.id
            # 4 bài gốc A B C D; D chưa có cover. Cover: A1, B1, C1, X (nhập tay,
            # không có bài gốc), A2 (bản thứ 2 của A).
            srcs = {}
            for pos, name in enumerate("ABCD", 1):
                srcs[name] = SourceSong(project_id=p.id, position=pos, query=name, title=name)
                s.add(srcs[name])
            s.flush()
            self.src = {k: v.id for k, v in srcs.items()}
            covers = [("A1", "A"), ("B1", "B"), ("X", None), ("C1", "C"), ("A2", "A")]
            self.cov = {}
            for pos, (name, src) in enumerate(covers, 1):
                t = Track(project_id=p.id, filename=f"{name}.wav", filepath=f"{name}.wav",
                          duration_seconds=180, sample_rate=44100, channels=2,
                          format="wav", is_lossy=False)
                s.add(t)
                s.flush()
                c = CoverSong(project_id=p.id, track_id=t.id, position=pos, title=name,
                              source_id=self.src[src] if src else None)
                s.add(c)
                s.flush()
                self.cov[name] = c.id
            s.commit()

    def tearDown(self):
        self.eng.dispose()

    def _sources(self, s):
        rows = s.exec(select(SourceSong).where(SourceSong.project_id == self.pid)
                      .order_by(SourceSong.position, SourceSong.id)).all()
        return "".join(r.title for r in rows)

    def _covers(self, s):
        rows = s.exec(select(CoverSong).where(CoverSong.project_id == self.pid)
                      .order_by(CoverSong.position, CoverSong.id)).all()
        return [r.title for r in rows]

    def test_helpers(self):
        self.assertEqual(apply_order([1, 2, 3], [3, 3, 9, 1]), [3, 1, 2])
        a, b, c, d = object(), object(), object(), object()
        self.assertEqual(fill_slots([a, b, c, d], [a, c], [c, a]), [c, b, a, d])

    def test_reorder_sources_moves_their_covers(self):
        with Session(self.eng) as s:
            ids = [self.src[k] for k in "CADB"]
            sources_router.reorder_sources(self.pid, sources_router.SourceOrderIn(
                source_ids=ids), session=s)
        with Session(self.eng) as s:
            self.assertEqual(self._sources(s), "CADB")
            # Ô của bản nhập tay X giữ nguyên (vị trí 3); cover có bài gốc theo C→A→B.
            self.assertEqual(self._covers(s), ["C1", "A1", "X", "A2", "B1"])

    def test_reorder_playlist_moves_sources(self):
        with Session(self.eng) as s:
            ids = [self.cov[k] for k in ("C1", "X", "B1", "A1", "A2")]
            cover_router.reorder(self.pid, cover_router.OrderIn(song_ids=ids), session=s)
        with Session(self.eng) as s:
            self.assertEqual(self._covers(s), ["C1", "X", "B1", "A1", "A2"])
            # D chưa có cover giữ ô cuối; C B A theo lần xuất hiện đầu tiên.
            self.assertEqual(self._sources(s), "CBAD")

    def test_unknown_or_missing_ids_are_safe(self):
        with Session(self.eng) as s:
            sources_router.reorder_sources(self.pid, sources_router.SourceOrderIn(
                source_ids=[self.src["D"], 99999]), session=s)
        with Session(self.eng) as s:
            self.assertEqual(self._sources(s), "DABC")


    def test_mix_tab_reorder_by_track_ids(self):
        from backend.routers import tracks as tracks_router
        with Session(self.eng) as s:
            tid = {c.title: c.track_id for c in s.exec(select(CoverSong)).all()}
            tracks_router.reorder_tracks(self.pid, tracks_router.TrackOrderIn(
                track_ids=[tid[k] for k in ("C1", "X", "B1", "A1", "A2")]), session=s)
        with Session(self.eng) as s:
            self.assertEqual(self._covers(s), ["C1", "X", "B1", "A1", "A2"])
            self.assertEqual(self._sources(s), "CBAD")
            listed = tracks_router.list_tracks(self.pid, session=s)
            self.assertEqual([t.filename for t in listed],
                             ["C1.wav", "X.wav", "B1.wav", "A1.wav", "A2.wav"])


if __name__ == "__main__":
    unittest.main()
