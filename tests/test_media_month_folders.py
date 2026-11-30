"""Thư mục project chia theo tháng + ngày ở đầu tên (2026-11-30).

media/<nhóm>/<YYYY-MM>/<YYYY-MM-DD tên (#id)>; project cũ vẫn tìm thấy đúng chỗ
cũ; «Sắp xếp thư mục» dời project cũ về chỗ mới + sửa đường dẫn trong DB."""
from datetime import datetime, timezone
from pathlib import Path
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from sqlmodel import Session, SQLModel, create_engine, select

from backend.models import Project, Track
from backend.project_rename import organize_media, rename_project
from backend.video import config as vconfig

# Giữa trưa UTC → cùng ngày ở mọi múi giờ từ UTC-11 đến UTC+11.
WHEN = datetime(2026, 11, 15, 12, 0, tzinfo=timezone.utc)


class LayoutTests(unittest.TestCase):
    def test_new_project_goes_to_month_folder_with_date(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.assertEqual(root / "Track lẻ" / "2026-11" / "2026-11-15 Bai - Ca Si (#5)",
                             vconfig.project_dir(5, "Bai - Ca Si", kind="single",
                                                 root=root, created_at=WHEN))
            naive = WHEN.replace(tzinfo=None)      # SQLite trả giờ UTC không múi giờ
            self.assertEqual("2026-11", vconfig.month_folder(naive))

    def test_finds_existing_folder_anywhere_and_by_exact_id(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            month = root / "Mix Set" / "2026-10"
            (month / "2026-10-01 Ten Cu (#90)").mkdir(parents=True)
            (month / "2026-10-02 Ten Cu (#9)").mkdir()
            # Tên project đã đổi vẫn khớp nhờ đuôi (#id); #9 không nhận nhầm #90.
            self.assertEqual(month / "2026-10-02 Ten Cu (#9)",
                             vconfig.project_dir(9, "Ten Moi", kind="mixset", root=root,
                                                 created_at=WHEN))
            (root / "Cu (#3)").mkdir()             # project rất cũ nằm thẳng trong media/
            self.assertEqual(root / "Cu (#3)", vconfig.project_dir(3, "Cu", root=root,
                                                                   created_at=WHEN))

    def test_rename_keeps_date_prefix(self):
        self.assertEqual("2026-11-15 Moi (#4)",
                         vconfig.renamed_folder_name("2026-11-15 Cu (#4)", "Moi", 4))
        self.assertEqual("Moi (#4)", vconfig.renamed_folder_name("Cu (#4)", "Moi", 4))

    def test_cleanup_and_orphans_see_month_folders(self):
        from backend.project_cleanup import CleanupRoots, owned_paths
        from backend.storage_maintenance import _scan_orphans
        with tempfile.TemporaryDirectory() as d:
            roots = CleanupRoots(Path(d))
            folder = roots.media / "Track lẻ" / "2026-11" / "2026-11-15 Bai (#7)"
            folder.mkdir(parents=True)
            (roots.media / "Track lẻ" / "2026-11" / "2026-11-15 Khac (#70)").mkdir()
            self.assertEqual([folder], [p for _r, p in owned_paths(7, "Bai", roots)])
            orphans = {i.project_id for i in _scan_orphans({7}, roots)}
            self.assertEqual({70}, orphans)


class OrganizeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="mixer-organize-test-")
        self.addCleanup(tmp.cleanup)
        self.media = Path(tmp.name) / "media"
        self.engine = create_engine(f"sqlite:///{Path(tmp.name) / 't.sqlite'}")
        SQLModel.metadata.create_all(self.engine)
        self.addCleanup(self.engine.dispose)
        self.s = Session(self.engine)
        self.addCleanup(self.s.close)
        self.video = SimpleNamespace(_lock=threading.Lock(), _jobs={})
        p = patch("backend.project_cleanup._managers", return_value=(
            SimpleNamespace(_lock=threading.Lock(), _jobs={}),
            SimpleNamespace(_lock=threading.Lock(), _statuses={}, _futures={}),
            self.video))
        p.start()
        self.addCleanup(p.stop)

    def _project(self, pid, name, kind, folder):
        self.s.add(Project(id=pid, name=name, kind=kind, created_at=WHEN))
        (folder / "suno_tracks").mkdir(parents=True)
        (folder / "suno_tracks" / "a.wav").write_bytes(b"x")
        self.s.add(Track(project_id=pid, filename="a.wav", duration_seconds=1,
                         sample_rate=1, channels=2, format="WAV", is_lossy=False,
                         filepath=str(folder / "suno_tracks" / "a.wav")))
        self.s.commit()

    def test_moves_old_folders_and_db_paths(self):
        self._project(1, "Rat Cu", "mixset", self.media / "Rat Cu (#1)")
        self._project(2, "Bai Le", "single", self.media / "Track lẻ" / "Bai Le (#2)")
        self.s.add(Project(id=3, name="Chua Co File", kind="single", created_at=WHEN))
        self.s.commit()
        import json
        old_wav = str(self.media / "Rat Cu (#1)" / "suno_tracks" / "a.wav")
        (self.media / "Rat Cu (#1)" / "cover_qc.json").write_text(
            json.dumps({"originals": {"1": {"path": old_wav}}}), encoding="utf-8")
        out = organize_media(self.s, media_root=self.media)
        self.assertEqual(2, len(out["moved"]))
        self.assertEqual((0, 1, []), (out["already"], out["no_files"], out["skipped"]))
        new1 = self.media / "Mix Set" / "2026-11" / "2026-11-15 Rat Cu (#1)"
        new2 = self.media / "Track lẻ" / "2026-11" / "2026-11-15 Bai Le (#2)"
        self.assertTrue((new1 / "suno_tracks" / "a.wav").is_file())
        self.assertTrue((new2 / "suno_tracks" / "a.wav").is_file())
        self.assertFalse((self.media / "Rat Cu (#1)").exists())
        paths = {t.project_id: t.filepath for t in self.s.exec(select(Track)).all()}
        self.assertEqual(str(new1 / "suno_tracks" / "a.wav"), paths[1])
        self.assertEqual(str(new2 / "suno_tracks" / "a.wav"), paths[2])
        qc = json.loads((new1 / "cover_qc.json").read_text(encoding="utf-8"))
        self.assertEqual(str(new1 / "suno_tracks" / "a.wav"), qc["originals"]["1"]["path"])
        # Chạy lại: không dời gì nữa.
        again = organize_media(self.s, media_root=self.media)
        self.assertEqual(([], 2), (again["moved"], again["already"]))
        # Đổi tên sau khi đã xếp: vẫn giữ ngày ở đầu, nằm nguyên tháng.
        p1 = self.s.get(Project, 1)
        rename_project(self.s, p1, "Ten Moi", media_root=self.media)
        self.assertTrue((self.media / "Mix Set" / "2026-11" / "2026-11-15 Ten Moi (#1)").is_dir())

    def test_busy_project_is_skipped_others_moved(self):
        self._project(1, "Dang Chay", "single", self.media / "Dang Chay (#1)")
        self._project(2, "Ranh", "single", self.media / "Ranh (#2)")
        self.video._jobs[1] = SimpleNamespace(status="running")
        out = organize_media(self.s, media_root=self.media)
        self.assertEqual([2], [m["id"] for m in out["moved"]])
        self.assertEqual([1], [m["id"] for m in out["skipped"]])
        self.assertTrue((self.media / "Dang Chay (#1)").is_dir())

    def test_brief_access_denied_is_retried(self):
        """Ngay sau batch, Defender/tool còn đọc file mới vài giây → Windows từ
        chối đổi tên tạm thời. Phải thử lại chứ không bỏ qua cả project."""
        import os
        from backend import project_rename as PR
        self._project(1, "Moi Xong", "single", self.media / "Moi Xong (#1)")
        real, calls = os.rename, []

        def flaky(a, b):
            calls.append(1)
            if len(calls) <= 2:
                raise PermissionError(5, "Access is denied")
            return real(a, b)
        with patch.object(PR, "RENAME_RETRY_DELAYS", (0, 0, 0)), \
                patch.object(PR.os, "rename", side_effect=flaky):
            out = organize_media(self.s, media_root=self.media)
        self.assertEqual([1], [m["id"] for m in out["moved"]])
        self.assertEqual(3, len(calls))

    @unittest.skipUnless(__import__("os").name == "nt", "khoá file kiểu Windows")
    def test_file_really_open_is_named_in_reason(self):
        from backend import project_rename as PR
        self._project(1, "Dang Mo", "single", self.media / "Dang Mo (#1)")
        held = open(self.media / "Dang Mo (#1)" / "suno_tracks" / "a.wav", "rb")
        self.addCleanup(held.close)
        with patch.object(PR, "RENAME_RETRY_DELAYS", (0,)):
            out = organize_media(self.s, media_root=self.media)
        self.assertEqual([], out["moved"])
        self.assertIn("a.wav", out["skipped"][0]["reason"])
        self.assertTrue((self.media / "Dang Mo (#1)").is_dir())


if __name__ == "__main__":
    unittest.main()
