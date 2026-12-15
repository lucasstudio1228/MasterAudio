# AI_CHANGELOG — Cover Audio Tool

## 2026-11-10 01:05 — Tạo tool từ «Cover nhạc»
- **Yêu cầu:** tách phần Audio (①②③④) thành tool riêng, giữ nguyên setting, người khác tải về dùng được ngay; thêm thư mục `nhac_mix` chứa 1 file nhạc đã mix.
- **Thay đổi so với tool gốc:** `backend/edition.py` (AUDIO_ONLY), `backend/video/job_manager.py` (chỉ chạy job "suno"), `backend/routers/mixes.py` (không auto dựng video; xuất nhac_mix), `backend/batch_service.py` (hoàn tất = có mix.wav / file cover), `backend/main.py` (CORS 5184), giao diện bỏ ⑤⑥ + Settings video, cổng 8200, `HUONG_DAN.md`.
- **Kiểm thử:** test mix/batch của tool gốc chạy trên mã này → OK; chạy thử giao diện → OK.
- **Tồn đọng:** chưa thử `install.bat` trên máy sạch.

## 2026-11-10 — Đẩy Cover Audio Tool lên GitHub (MasterAudio)
- **Yêu cầu:** "bỏ bản cũ, cập nhật bản mới đầy đủ trên github: https://github.com/lucasstudio1228/MasterAudio".
- **Nguyên nhân:** repo đang chứa bản MasterAudio v1.0.0 cũ (app.py, audio_engine.py…).
- **File đã đổi:** `Cover Audio Tool/backend/models.py` — giá trị mặc định AppSettings = setting tool gốc (api_base_url shopaikey /v1, model gpt-4.1, thumb_engine pil, thumb_ai_enabled False) để bản tải từ GitHub (không có app.db) vẫn có sẵn setting. Repo: xoá file cũ, thêm toàn bộ Cover Audio Tool + `README.md` (từ HUONG_DAN.md + cách tải). Commit 07d4e58 trên nhánh main (commit thường, lịch sử cũ vẫn còn).
- **Trước/Sau:** GitHub có bản cũ → có Cover Audio Tool mới.
- **Kiểm thử:** kiểm tra danh sách file trong commit không có .db, profile trình duyệt, cookie, .env, media/outputs; quét chuỗi giống API key → không có. API GitHub liệt kê đúng file mới.
- **Tồn đọng:** chưa thử tải ZIP + install.bat trên máy sạch.

## 2026-11-10 — Thêm bản cài cho Mac (Cover Audio Tool / GitHub MasterAudio)
- **Yêu cầu:** "viết thêm file và hướng dẫn để cài cho mac trên github".
- **Nguyên nhân:** chỉ có install.bat/start.bat (Windows); Suno dùng đường dẫn Chrome của Windows.
- **File đã đổi (Cover Audio Tool):** `install_mac.command`, `start_mac.command` (mới, LF, quyền chạy +x trong git), `.gitattributes` (mới: .command LF, .bat CRLF), `HUONG_DAN.md` (mục Cài đặt trên Mac), `backend/video/config.py` (thêm `import sys`; trên macOS SITE_BROWSER["suno"] = Chrome trong /Applications). Repo GitHub: thêm các file trên + README.md cập nhật, commit 7d0484e.
- **Trước/Sau:** Mac không có cách cài → có script cài (Python 3.11 + venv + torch + requirements + Chromium, cảnh báo nếu thiếu ffmpeg) và chạy (cổng 8200, tự mở trình duyệt). Windows không đổi hành vi.
- **Kiểm thử:** `bash -n` 2 script OK; import backend.video.config OK trên Windows (SITE_BROWSER suno giữ đường dẫn Windows); kiểm tra file trên GitHub: xuống dòng LF, mode 100755.
- **Tồn đọng:** chưa chạy thử trên máy Mac thật; vài thông báo lỗi trong mã vẫn ghi đường dẫn kiểu Windows (.venv\Scripts).

## 2026-11-10 — Hỗ trợ Mac chip Intel (Cover Audio Tool / GitHub MasterAudio)
- **Yêu cầu:** "tạo hệ thống để sử dụng được cho máy Mac chip intel sau đó up lên github kèm hướng dẫn sử dụng".
- **Nguyên nhân:** PyTorch ngừng bản Mac Intel sau 2.2.2 (cần numpy<2); bản mới nhất của numba/llvmlite/cryptography/contourpy/sphn không có wheel macOS x86_64 cp311; demucs 4.1.0 đòi sphn>=0.1.12 (chỉ có wheel arm64). Phát hiện thêm: requirements.txt thiếu `stable-ts` (align.py dùng), và stable-ts kéo torchaudio bản mới không khớp torch.
- **File đã đổi (Cover Audio Tool):** `constraints-mac-intel.txt` (mới: torch/torchaudio 2.2.2, numpy 1.26.4, numba 0.62.1, llvmlite 0.45.1, librosa 0.11.0, cryptography 48.0.1, contourpy 1.3.3, sphn 0.1.4, demucs 4.1.0); `install_mac.command` (tự nhận chip qua platform.machine(): Intel → cài theo constraints + --prefer-binary, demucs/sphn --no-deps + deps của demucs; chip M → torch+torchaudio 2.5.1; cuối cùng kiểm tra import torch/numpy/librosa/demucs.api/stable_whisper/fastapi); `requirements.txt` (+stable-ts>=2.19.0); `install.bat` (torch kèm torchaudio==2.5.1; đổi sang CRLF); `start.bat` (CRLF); `HUONG_DAN.md` + README trên GitHub (cách xem chip, mục Mac chip Intel, cài thủ công cho macOS cũ, bảng lỗi thường gặp). Commit f9b555d.
- **Trước/Sau:** Mac Intel cài sẽ lỗi ở torch 2.5.1 → cài được bộ thư viện tương thích. Máy mới (mọi nền tảng) thiếu stable-ts → có.
- **Kiểm thử:** `bash -n install_mac.command` OK; `pip install --dry-run --platform macosx_12_0_x86_64 --python-version 3.11 --only-binary=:all: -c constraints-mac-intel.txt` với toàn bộ requirements (trừ gói chỉ có sdist thuần Python: demucs, stable-ts, panns_inference) → giải được hết, toàn bộ là bản cài sẵn. Kiểm tra README/constraints trên GitHub raw → đúng.
- **Tồn đọng:** chưa chạy thật trên Mac Intel/Mac chip M; demucs với sphn 0.1.4 dựa vào đường lùi ffmpeg khi sphn.read lỗi (chưa thử thực tế). requirements.txt của tool chính cũng thiếu stable-ts (chưa sửa tool chính).

## 2026-11-11 09:20 — Xuất lời bài hát .srt cho CapCut

- **Yêu cầu:** "chỉ cần xuất ra file để tôi tự chèn vào capcut… như hát karaoke, không cần tên bài, chữ ngoài luồng. Chỉ cần lời bài hát theo câu nhạc".
- **Nguyên nhân:** người dùng muốn tự chèn lời trong CapCut thay vì dùng lời đốt sẵn vào video.
- **File đã đổi:** `backend/cover/lyrics_export.py` (mới), `backend/cover/mix_export.py`, `backend/routers/cover.py` (endpoint `GET /api/cover/projects/{id}/lyrics-srt`, tuỳ chọn `?mix_id=`), `frontend/src/api/cover.ts`, `frontend/src/components/cover/CoverPanel.tsx`, `frontend/src/components/mixes/MixHistoryList.tsx`, `tests/test_lyrics_export.py` (mới, chỉ tool chính), `frontend/dist`. Cover Audio Tool: các file như trên + `HUONG_DAN.md`; GitHub MasterAudio commit `d8d4876` (thêm README).
- **Trước:** thư mục `nhac_mix` chỉ có 1 file .wav; lời chỉ có dạng đốt vào video hoặc .lrc từng bài (giờ theo file bài, không theo bản mix).
- **Sau:** mỗi lần mix xong, `nhac_mix/<tên project>.srt` được tạo cạnh file .wav (không bị dọn). File chỉ có lời (NFC, khoảng trắng tự nhiên), mỗi câu 1 phụ đề, mốc theo bản mix — cùng quy tắc với lớp lyrics video (đổi bài giữa crossfade, giữ câu thêm 2s nếu chưa tới câu sau). UTF-8 BOM + CRLF để CapCut/Windows đọc đúng tiếng Việt. Project bài lẻ chưa mix dùng thẳng lời của bài (mốc 0). Nút "⬇ Lời cho CapCut (.srt)" ở tab Lời bài hát, nút "Lời .srt (CapCut)" cạnh từng bản mix.
- **Kiểm thử:** `tests.test_lyrics_export tests.test_cover_single` → 35 OK; TestClient: #26 → 200, 173 câu, không chồng thời gian; #19 (bài lẻ) → 200; #14 (bài chưa căn lời) → 404 kèm hướng dẫn; mix_id sai → 404. Gọi `export_mix_audio` cho #26 → có cả .wav và .srt. `npm run build` OK ở cả 2 tool (bản copy build qua junction tạm tới node_modules của tool chính, đã gỡ).
- **Tồn đọng:** backend 8100 cần restart (khi không có job) mới có endpoint/nút mới; project chưa căn lời (vd #14) sẽ không có .srt. Lời đốt vào video vẫn giữ nguyên — chưa tắt.

## 2026-11-11 09:55 — Suno đổi nút ⋯ đầu trang bài («More options for <tên bài>»)

- **Yêu cầu:** "Kiểm tra project Lưu Niên - Jack J97, selector đang bị lỗi hoặc có thể giao diện Suno mới cập nhật".
- **Nguyên nhân:** log `_suno.log` của #27: upload xong → "Menu ⋯ của bài chưa mở đúng" 3 lần → dừng hàng đợi. Dò trực tiếp trang `/song/<id>` (script chỉ đọc, không Create/không tải): nút ⋯ đầu trang giờ có aria-label `More options for <tên bài>`; tool chỉ tìm đúng `More options` nên bỏ qua nút này và bấm ⋯ của bài trong "Similar songs" (menu chỉ có Share/Add to queue/…/Report, không có Edit). Ngoài ra khối đầu trang giờ chung tổ tiên với "Similar songs" nên phép thử "link /song/ của bài khác" loại nhầm nút đầu trang.
- **File đã đổi:** `backend/video/suno_driver.py` (`_MARK_HEADER_MORE_JS` khớp thêm `More options for…` và tin nút có tên bài; fallback theo hàng + kiểm tra trang bài dùng tiền tố `More options`), `backend/cover/suno_cover.py` (JS tìm hàng UPLOAD khớp thêm `More options for…`), `backend/video/config.py` (`song_more_options` thêm selector tiền tố). Áp dụng y hệt cho Cover Audio Tool; GitHub MasterAudio commit `372f483`.
- **Trước:** mở menu nhầm bài gợi ý → `SunoUIChanged: Không mở được menu ⋯` → dừng hàng đợi.
- **Sau:** dò lại trên Suno thật: tool chọn đúng nút ⋯ đầu trang (cạnh Play), menu có Remix/Edit/…; rê Edit → submenu có "Open in Studio" và "Open in Editor" (selector cũ vẫn khớp).
- **Kiểm thử:** script dò Suno (3 lần, chỉ đọc); 19 module test Suno: 16 lỗi FAIL/ERROR trùng khớp 100% với khi chạy bằng mã cũ (lỗi có sẵn, không lỗi mới).
- **Tồn đọng:** backend 8100 phải restart (đang không có job) mới dùng mã mới; chưa chạy lại toàn bộ luồng #27 (bán thủ công: cần người dùng chỉnh Tempo + bấm Create). 16 test Suno lỗi sẵn từ trước chưa xử lý.

## 2026-11-12 10:35 — Remix → Cover không ăn ngay sau «Save as New Song»: thử lại tối đa 3 lần

- **Yêu cầu:** "đang lỗi. Cho chạy và Claude giám sát để có quy trình chuẩn" (project #27 Lưu Niên - Jack J97, thẻ lỗi "Đã bấm Remix → Cover nhưng Suno không chuyển sang form Create").
- **Nguyên nhân:** log `_suno.log` + ảnh `_debug/create_remix_cover_no_navigation_101746.png`: lượt 1 tool bấm ⋯ → Remix → Cover chỉ ~11 giây sau khi người dùng bấm Save as New Song; menu Remix vẫn mở, Suno không nhận cú bấm (bài vừa lưu còn đang xử lý) → tool dừng cả hàng đợi ngay. Lượt chạy lại (10:19) cùng bài đó: bấm Cover → chuyển sang `/create?remix_clip=<id>&remix_type=cover` trong 1 giây, form điền đủ lyrics/style/thanh trượt. Selector không sai, chỉ thiếu bước chờ/thử lại.
- **File đã đổi:** `backend/cover/suno_cover.py` (`_remix_cover_from_library` lặp tối đa 3 lần qua hàm mới `_remix_cover_once`; giữa các lần: Escape đóng menu, chờ 15s rồi 30s, tải lại trang bài, chờ hết "Preparing…"; mỗi lần hỏng lưu ảnh `remix_cover_no_navigation_try<N>`), `tests/test_suno_semi_manual.py` (+`RemixCoverRetryTests`: lần 2 thành công; 3 lần hỏng → báo lỗi, không tự `goto`). Cover Audio Tool và GitHub MasterAudio: cùng sửa `suno_cover.py` + mục "Quy trình chuẩn Suno Cover" trong `HUONG_DAN.md`.
- **Trước:** 1 lần bấm Cover không chuyển trang → dừng cả hàng đợi, người dùng phải bấm chạy lại.
- **Sau:** tool tự chờ và bấm lại (tổng tối đa ~2 phút); vẫn không tự điều hướng /create (tránh mất audio nguồn), vẫn không bấm Create.
- **Kiểm thử:** `tests.test_suno_semi_manual` → 12 OK; 19 module test Suno: 269 test, 16 FAIL/ERROR đều là lỗi có sẵn từ trước (không có lỗi mới). Theo dõi trực tiếp lượt chạy #27: Remix → Cover OK, form Cover đã điền, đang chờ người dùng bấm Create.
- **Tồn đọng:** backend 8100 phải restart khi KHÔNG có job mới dùng mã mới (hiện đang có job #27). Tempo trong Editor vẫn "không đọc được" lúc Save (đọc được sau ở form: 32 BPM). 16 test Suno lỗi sẵn chưa xử lý.

## 2026-11-12 11:05 — Lô sản xuất Track lẻ giữ cả 2 bản Suno

- **Yêu cầu:** "Tool hiện chỉ nhận 1 bản" → người dùng chọn «Giữ cả 2 bản».
- **Nguyên nhân:** `_cover_chain` trong `backend/batch_service.py` cố ý giữ bản đầu và đưa bản thứ 2 của mỗi bài vào thùng rác track ("mỗi dòng = đúng một bài"). Project #27 Lưu Niên: Suno tạo/tải/master đủ 2 bản nhưng `Lưu Niên - cover 2.wav` bị chuyển vào thùng rác lúc 10:25.
- **File đã đổi:** `backend/batch_service.py` (bỏ bước đưa bản 2 vào thùng rác khi project là `single`; Mix Set giữ quy tắc cũ để mix không phát một bài 2 lần; hàm mới `_first_cover_audio` để video Track lẻ luôn dùng bản 1 thay vì file có mtime mới nhất), `tests/test_cover_singles_batch.py` (+`FirstCoverAudioTests`). Cover Audio Tool + GitHub MasterAudio: cùng sửa `batch_service.py`. Dữ liệu: khôi phục `Lưu Niên - cover 2.wav` vào #27 bằng API `POST /api/projects/27/tracks/recovery/restore` (trash id 48).
- **Trước:** Track lẻ chạy theo lô chỉ còn 1 bản trong project; bản 2 nằm trong thùng rác.
- **Sau:** Track lẻ giữ đủ 2 bản (cover.wav vị trí 1, cover 2.wav vị trí 2); video, lời .srt và tên bài vẫn theo bản 1. Mix Set không đổi.
- **Kiểm thử:** `tests.test_cover_singles_batch tests.test_continue_chain tests.test_track_recovery tests.test_suno_semi_manual` → 34 OK. #27 sau khôi phục có 2 CoverSong cùng source 167.
- **Tồn đọng:** backend 8100 cần restart (hiện không có job) để dùng mã mới (cả bản sửa Remix → Cover). Job dựng video #27 đang ở trạng thái "Đã huỷ" — cần bấm chạy tiếp.

## 2026-11-12 10:45 — Chạy auto 2 kiểu (Audio + Video / Chỉ audio) + nút mở thư mục audio/video trên máy

- **Yêu cầu:** "Chạy auto có 2 kiểu, auto làm cả audio và video. Chạy auto chỉ audio. Sau khi tạo xong audio, lời bài hát sẽ có nút ấn vào thư mục trên máy tính để nghe. Video sau khi render xong cũng vậy, có nút bấm vào thư mục trên máy tính để xem final".
- **Nguyên nhân:** lô Mix Set/Track lẻ và nút 🚀 luôn chạy tới final.mp4 + nháp YouTube, không có cách dừng ở audio; tool chưa có nút mở thư mục trên máy (chỉ có nút tải file qua trình duyệt).
- **File đã đổi:**
  - `backend/batch_service.py`: `create_cover_mixset`/`create_cover_singles` nhận `audio_only` (lưu `params_json.audio_only`, project `auto_video/auto_upload = not audio_only`); hàm mới `_is_audio_only`, `set_audio_only`, `audio_folder`, `_verify_audio`; `_cover_chain` ở chế độ Chỉ audio dừng sau master (Track lẻ) hoặc sau ghép mix không dựng video (Mix Set); `_verify_product` chấm xong theo audio khi lô Chỉ audio.
  - `backend/routers/projects.py`: form `/mixset`, `/singles` nhận `audio_only`; endpoint mới `GET /api/projects/{id}/folders`, `POST /api/projects/{id}/open-folder?what=audio|video` (mở File Explorer; video chọn sẵn final.mp4).
  - `backend/routers/tasks.py`: `/api/tasks/auto-run?audio_only=` — đổi chế độ lô có sẵn, Chỉ audio thì không dựng video.
  - Frontend: `types/index.ts`, `api/projects.ts` (`useProjectFolders`, `useOpenProjectFolder`), `api/tasks.ts`, `TaskBar.tsx` (2 nút «🎧 Auto chỉ audio» / «🚀 Auto audio + video»), `ProjectFormModal.tsx` (chọn «Kiểu chạy auto»), `CoverPanel.tsx` (nút «📂 Mở thư mục nghe audio» ở tab ③ Lời bài hát), `VideoPanel.tsx` (nút «📂 Mở thư mục video final»).
  - Test mới `tests/test_audio_only_mode.py` (chỉ tool chính).
- **Trước:** auto luôn làm cả audio + video; muốn nghe/xem phải tự tìm thư mục media.
- **Sau:** chọn được Audio + Video (mặc định, như cũ) hoặc Chỉ audio khi tạo lô và ở thanh tác vụ; nút mở thư mục chỉ hiện khi đã có audio / final.mp4.
- **Kiểm thử:** `tests.test_audio_only_mode` + `tests.test_cover_singles_batch` 15 OK; 8 module project/task (gồm `test_tasks_auto`) 64 OK. `npm run build` OK (tool chính, Cover Audio Tool). Kiểm tra trên server thử cổng 8101: nút mở thư mục audio của #27 → POST open-folder 200; nút video final hiện ở #19; form tạo lô hiện lựa chọn Kiểu chạy auto; không tạo lô thật.
- **Tồn đọng:** backend 8100 phải khởi động lại (khi không có job) mới có endpoint mới — trước đó nút «Auto chỉ audio» gửi tới backend cũ sẽ bị bỏ qua tham số và chạy cả video. Cover Audio Tool (8200) cũng cần khởi động lại.

## 2026-11-12 11:40 — Tab Suno Cover: nút «🗑 Xoá bản này» cho từng bản cover + thùng rác khôi phục theo bài

- **Yêu cầu:** "phần này có nhiều bản, thêm nút chức năng xoá bản nào không sử dụng. Để ở thùng rác, có thể phục hồi" (danh sách Bài gốc → bản cover, vd Lưu Niên có 4 bản).
- **Nguyên nhân:** mỗi bài có nhiều bản Suno nhưng tab Suno Cover chỉ có «Báo lỗi»/«Tạo lại», không có cách bỏ bản không dùng; thùng rác track đã có ở backend nhưng chỉ dùng được ở phần thêm file nhạc.
- **File đã đổi:**
  - `backend/routers/tracks.py`: `/tracks/recovery` trả thêm `source_id` cho mỗi mục (hàm mới `_snapshot_source_id`); `_orphan_cover_files` bỏ qua file đang nằm trong thùng rác (trước đó 1 bản đã xoá hiện trùng 2 lần: mục thùng rác + "file cũ").
  - `frontend/src/api/tracks.ts`: kiểu `source_id`; xoá/khôi phục track làm mới luôn query `sources` và `cover-songs`.
  - `frontend/src/components/cover/SunoCoverPanel.tsx`: nút «🗑 Xoá bản này» ở mỗi bản cover (hỏi xác nhận, khoá khi bài đang chạy Suno); khối «🗑 Thùng rác (N)» dưới mỗi bài: nghe thử, «♻ Khôi phục» từng bản, «♻ Khôi phục tất cả».
  - Test: `tests/test_track_recovery.py` thêm `test_delete_one_cover_version_then_restore_it` (chỉ tool chính).
- **Trước:** không xoá được từng bản cover ở tab Suno Cover.
- **Sau:** xoá bản không dùng → vào thùng rác (file trên máy giữ nguyên), khôi phục lại đúng vị trí/bài gốc/lời. Bài đã «Loại bài» vẫn khôi phục bằng nút của bài như cũ (không hiện thùng rác riêng).
- **Kiểm thử:** `tests.test_track_recovery` + `tests.test_audio_only_mode` 9 OK. Chạy thêm 6 module cover: lỗi chỉ nằm ở `tests.test_suno_cover` (FakeDriver thiếu tham số `manual_editor` — test cũ từ trước, không liên quan thay đổi này). `npm run build` OK. Server thử 8101: project #27 hiện 4 nút «🗑 Xoá bản này»; không xoá dữ liệu thật.
- **Tồn đọng:** khởi động lại backend 8100/8200 khi rảnh để có `source_id` (trước đó khối thùng rác theo bài chưa hiện, nút xoá vẫn chạy). Cập nhật FakeDriver trong `tests/test_suno_cover.py` cho tham số `manual_editor`.

## 2026-11-16 17:30 — Gỡ toàn bộ phần video khỏi bản GitHub + bản cập nhật (patch) không cần cài lại

- **Yêu cầu:** "bản github này loại bỏ tất cả phần liên quan đến video. Tạo 1 bản patch mới để không phải xoá tất cả bản cũ đi cài lại".
- **Nguyên nhân:** bản GitHub (Cover Audio Tool) vẫn còn dựng video, thumbnail, đăng YouTube; người dùng cũ muốn lên bản mới phải xoá và cài lại từ đầu.
- **File đã đổi:**
  - Backend: xoá 30 file (`routers` video/youtube, 26 module `backend/video/*`, `cover/overlay`, `cover/youtube_text`); sửa `main.py`, `batch_service.py`, `routers/{mixes,projects,tasks,settings,track_qc}.py`, `mix_patch.py`, `video/service.py`, `video/prompt_workflow.py`, `project_progress.py` — lô luôn chạy chỉ audio.
  - Frontend: xoá `api/video.ts`, `api/youtube.ts`, `VideoPanel`, `ManualClipsPanel`, `PublishPanel`, 3 trang setting thumbnail/video/YouTube; sửa `ProjectFormModal`, `ProjectDetailPage` (4 tab), `TaskBar` (1 nút «🎧 Chạy tự động»), `AddTracksPanel`, `WorkflowStatusBar`, `RenameProjectDialog`, `CoverPanel`, `TrackQcPanel`, `ProjectsPage`, `SunoPanel`, `MixSettingsPanel`, `SunoCoverPanel`, `api/{projects,settings,trackQc}.ts`; build lại `frontend/dist`.
  - `.gitignore`: neo `/outputs/ /stems/ /Projects/ /media/ /Trash/` (trên Windows không phân biệt hoa thường, `Projects/`, `stems/` đã chặn nhầm `frontend/src/components/projects|stems` — 12 file này trước đây chưa từng lên GitHub), thêm `/_ban_cu_truoc_cap_nhat/`. `.gitattributes`: `*.ps1` CRLF.
  - Mới: `update.bat`, `update_mac.command`, `patch/apply_update.ps1`, `patch/removed_files.txt` (38 file cần xoá ở máy cũ).
  - `README.md`, `HUONG_DAN.md`: mục «Cập nhật lên bản mới», mục «Bản không còn phần video».
- **Trước:** có tab Video/Đăng YouTube, 2 nút auto; cập nhật phải cài lại.
- **Sau:** chỉ còn audio (4 bước); bấm đúp `update.bat` (Mac `update_mac.command`) để tải bản mới, sao lưu mã cũ vào `_ban_cu_truoc_cap_nhat`, chép đè mã, xoá file video cũ, giữ `.venv`, `data` (chỉ thêm file thiếu), media, outputs, đăng nhập, `.env`; pip chỉ chạy khi `requirements.txt` đổi. Tool đang chạy (cổng 8200) thì dừng, không cập nhật.
- **Kiểm thử:** `npm run build` OK. Thử `apply_update.ps1` trên bản sao 4beac96 có dữ liệu giả: xoá đúng 38 file, giữ setting/app.db/.env/media, chạy lần 2 xoá 0 file và bỏ qua pip. Server thử cổng 8299: 129 API, không còn đường dẫn video; giao diện 4 tab, không lỗi console. `update.bat`: tự chép ra TEMP, đường dẫn tiếng Việt, kiểm tra cổng, tải + giải nén OK. `bash -n update_mac.command` OK (chưa chạy thật trên Mac).
- **Tồn đọng:** chạy thử `update.bat` đầu-cuối sau khi đẩy lên GitHub; `update_mac.command` chưa thử trên máy Mac thật. Tool chính 8100 không đổi.

## 2026-11-16 17:10 — Áp dụng bản không video (GitHub b1cf6bb) vào Cover Audio Tool trên máy

- **Yêu cầu:** cập nhật Cover Audio Tool (cổng 8200) lên bản mới khi tool rảnh.
- **Nguyên nhân:** mã trong thư mục này vẫn là bản GitHub 4beac96 (còn phần video).
- **File đã đổi:** chạy `patch/apply_update.ps1` (nguồn: bản clone GitHub b1cf6bb) → backend/frontend/dist/tài liệu như bản GitHub, xoá 38 file video; `AI_CHANGELOG.md` giữ nhật ký riêng của máy + nối mục mới. Mã cũ sao lưu ở `_ban_cu_truoc_cap_nhat\20261116_171020`.
- **Trước:** 8200 còn tab Video/YouTube. **Sau:** chỉ audio (sau khi người dùng mở lại tool).
- **Kiểm thử:** 8200 đang tắt (không có job) trước khi chép; backend giống bản GitHub (bỏ qua CRLF); import app OK, 129 API, không còn đường dẫn video; `data/master_config.json`, `app.db` giữ nguyên.
- **Tồn đọng:** thư mục này không có `.venv` riêng (chạy bằng Python của tool chính) nên `update.bat` sẽ báo "chưa cài" — lần sau cập nhật bằng cách chạy `apply_update.ps1` như lần này. Người dùng tự mở lại 8200.

## 2026-11-16 17:20 — Mở tool bằng cửa sổ ứng dụng .exe thay vì trình duyệt localhost

- **Yêu cầu:** "Đưa giao diện về ứng dụng .exe thay vì chạy trên trình duyệt local host".
- **Nguyên nhân:** `start.bat` mở cửa sổ đen + tab trình duyệt; đóng nhầm tab/cửa sổ dễ rối.
- **File đã đổi:** mới `app_window.py` (cửa sổ pywebview/Edge WebView2, tự bật server ẩn trên cổng đọc từ `start.bat`, chờ sẵn sàng rồi nạp giao diện, đóng cửa sổ thì tắt cả cây tiến trình server; đang có việc thì hỏi lại; server mở sẵn bằng start.bat thì chỉ gắn vào, không tắt; giữ localStorage ở `data/webview`; cho phép tải file; tự cài pywebview nếu thiếu), `launcher_exe/Launcher.cs` + `build_exe.bat` (exe 29 KB build bằng csc có sẵn của Windows, tìm `.venv` cạnh exe hoặc thư mục cha), `launcher_exe/app.ico`, `make_icon.py`; `CoverAudioTool.exe`; `requirements.txt` thêm `pywebview>=6,<7` (chỉ Windows). Đã cài pywebview 6.2.1 vào `.venv` của tool chính (thêm 5 gói mới, không nâng cấp gói cũ). Tạo lối tắt Desktop «Cover Nhac Tool», «Cover Audio Tool».
- **Trước:** chạy bằng start.bat + trình duyệt. **Sau:** bấm đúp exe/lối tắt → cửa sổ ứng dụng; start.bat vẫn dùng được.
- **Kiểm thử:** bản sao thử cổng 8299 (DB trống): exe mở cửa sổ «Cover Audio Tool» phóng to, server sẵn sàng sau ~3 giây, giao diện hiện đúng, có icon; gửi lệnh đóng cửa sổ → server và tiến trình con tắt hết. Kiểm tra logic đóng: đang có việc + Huỷ → không đóng; OK → đóng; không có việc → đóng không hỏi; server mở sẵn → không hỏi, không tắt. Lối tắt Desktop trỏ đúng đường dẫn có dấu.
- **Tồn đọng:** chưa mở thử bằng dữ liệu thật (không tự bật tool thật); chưa thử nút tải file thật trong cửa sổ. Bản Mac vẫn dùng trình duyệt. Chưa đưa lên GitHub.

## 2026-11-17 — Tạo project không chạy auto, kéo thả bài cover có sẵn + file lời .srt, danh sách bài từ Excel, đổi tên «Cover Music by Lucas Studio»

- **Yêu cầu:** (1) thêm chế độ tạo bài / project thủ công, không chạy auto — người dùng chọn «Cả hai»: tạo từ danh sách mà không chạy + kiểu «Project từ bài cover có sẵn»; (2) kéo thả bài cover có sẵn thay vì «choose a file», bài nhập vào phải master + đồng bộ âm lượng, ghép lời để tạo file lời; (3) file danh sách bài nhận thêm Excel; đặt tên tool «Cover Music by Lucas Studio»; đẩy lên GitHub và viết lại README.
- **Nguyên nhân:** tạo Mix Set / Track lẻ từ danh sách luôn chạy auto ngay (tốn credit Suno); nhập bài cover có sẵn chỉ có ô chọn 1 file, không tự master; không có file lời .srt riêng từng bài; danh sách chỉ nhận .txt/.docx/.doc; tiến độ Track lẻ chưa chạy hiện nhầm «Đã xong Mix».
- **File đã đổi:**
  - Mới `backend/song_list.py`: đọc danh sách bài từ .txt/.docx/.doc (dò chữ UTF-16, best-effort)/.xlsx/.xlsm (đọc XML trong zip, trang tính đầu)/.xls (cần xlrd, không có thì khuyên lưu .xlsx)/.csv; bỏ hàng tiêu đề và cột STT; 2 cột ghép thành «Tên bài - Ca sĩ».
  - `backend/routers/projects.py`: `_read_mixset_lines` dùng `song_list`; mới `POST /api/projects/from-list` (tạo project + danh sách bài trạng thái «stopped», không chạy).
  - `backend/routers/sources.py`: `add_own_cover` thêm `auto_master` / `auto_align`; trả `master_queued`, `master_error`, `align_queued`.
  - `backend/routers/cover.py`: mới `GET /api/cover/songs/{id}/srt` (lời riêng 1 bài, UTF-8 BOM, CRLF, không có dòng tên bài).
  - `backend/project_progress.py`: nhãn tiến độ «Chưa bắt đầu» khi chưa có bước nào xong.
  - Đổi tên: `backend/edition.py`, `backend/main.py`, `frontend/index.html`, `Sidebar.tsx`, `start.bat` (dòng `REM APP_NAME:`), `app_window.py` (đọc tên từ dòng đó), `launcher_exe/setup_app.ps1` (tạo `CoverMusic.exe` + lối tắt «Cover Music by Lucas Studio», dọn lối tắt/exe tên cũ trỏ vào đúng thư mục), thông báo trong `install.bat`, `update.bat`, `install_mac.command`, `update_mac.command`, `patch/apply_update.ps1`.
  - Frontend: `api/projects.ts` (`useCreateFromList`), `api/sources.ts` (autoMaster/autoAlign), `api/cover.ts` (`songSrtUrl`), `ProjectFormModal.tsx` (4 kiểu tạo, lựa chọn «Chỉ tạo, tôi tự chạy» / «Tạo & chạy tự động», ô kéo thả file danh sách), `ProjectsPage.tsx`, mới `components/cover/CoverDropPanel.tsx` (kéo thả nhiều bài, gom bản (1)/(2), tự đọc «Tên bài - Ca sĩ», gắn file lời .txt/.lrc, tick master + đồng bộ âm lượng / AI căn lời), `SunoCoverPanel.tsx`, `CoverPanel.tsx` (nút ⬇ .srt từng bài); build lại `frontend/dist`.
  - `README.md`, `HUONG_DAN.md` viết lại theo bản mới.
- **Trước:** tạo từ danh sách = chạy auto ngay; nhập cover 1 file/lần, không master; chỉ có .lrc từng bài; danh sách không nhận Excel; tên «Cover Audio Tool».
- **Sau:** mặc định «Chỉ tạo, tôi tự chạy» (không tốn credit), chạy auto là tuỳ chọn; kiểu «📂 Project từ bài cover có sẵn» mở thẳng ô kéo thả; bài nhập được master về cùng LUFS + AI căn lời; mỗi bài có ⬇ .srt; danh sách nhận Excel/CSV; tên «Cover Music by Lucas Studio».
- **Kiểm thử:** parser 7/7 PASS (xlsx có STT + tiêu đề, xlsx 1 cột inlineStr, CSV `;`, txt gạch đầu dòng, .doc giả lập, .xls báo lời khuyên, đuôi lạ). API trên bản sao cổng 8299 DB trống: ALL PASS (from-list mixset/single, lỗi 422, `/api/tasks/active` rỗng, nhập 2 bản WAV + auto_master → master xong cả 2, .srt 404 trước khi căn, đúng sau khi lưu lời, không có tên bài). UI trong trình duyệt: form 4 kiểu, kiểu cover có sẵn chuyển sang `?tab=suno&drop=1`, kéo thả giả lập gom đúng 2 bản + lời, nhập + master xong, tab ③ có ⬇ .srt; Track lẻ chưa chạy hiện «Chưa bắt đầu».
- **Kết quả:** đạt; đã đồng bộ sang bản 8200 (`D:\Tools\Cover nhạc\Cover Audio Tool`).
- **Tồn đọng:** `.xls` cần thư viện xlrd (không có thì báo lưu .xlsx); `.doc` chỉ đọc best-effort; bản 8200 chưa chạy `setup_app.ps1` nên vẫn còn `CoverAudioTool.exe` cũ tới lần update/install sau; AI căn lời khi nhập chưa chạy thử thật (chỉ thử master). Tool chính 8100 không đổi.

## 2026-11-17 — Lời .srt: câu dài xuống dòng, tối đa 8 từ/dòng

- **Yêu cầu:** "phần lyrics đang hiện cả câu dài trên 1 dòng. Sửa chỉ để 8 từ trên 1 dòng, khoảng cách các dòng +1 (không được xít nhau quá)".
- **Nguyên nhân:** `build_srt` ghi nguyên câu trên 1 dòng → trong CapCut câu dài chạy tràn ngang.
- **File đã đổi:** `backend/cover/lyrics_export.py` (mới `wrap_lyric()` + `MAX_WORDS_PER_LINE = 8`; `build_srt` xuống dòng trong từng phụ đề), `HUONG_DAN.md` (cách tăng khoảng cách dòng trong CapCut), `AI_CHANGELOG.md`.
- **Trước:** mỗi phụ đề 1 dòng dài. **Sau:** câu > 8 từ chia đều thành nhiều dòng ≤ 8 từ (10 từ → 5 + 5, 11 → 6 + 5); áp dụng cho .srt bản mix và .srt từng bài. Mốc thời gian không đổi.
- **Kiểm thử:** `wrap_lyric` với câu 4/9/16/0 từ; `build_srt` câu 10 và 11 từ ra 2 dòng đúng; test API (.srt từng bài) PASS trên bản sao.
- **Kết quả:** đạt; đã chép sang bản 8200.
- **Tồn đọng:** SRT không mang được khoảng cách dòng — người dùng chỉnh «Khoảng cách dòng» trong CapCut (đã ghi trong HUONG_DAN).

## 2026-11-17 — Tạo ứng dụng .exe tên mới cho bản 8200

- **Yêu cầu:** "Đưa tool này về dạng ứng dụng .exe".
- **Nguyên nhân:** bản 8200 trên máy vẫn dùng `CoverAudioTool.exe` + lối tắt "Cover Audio Tool" (tên cũ) vì chưa chạy lại `launcher_exe/setup_app.ps1` sau khi đổi tên.
- **File đã đổi:** chạy `launcher_exe/setup_app.ps1` → tạo `CoverMusic.exe`, xoá `CoverAudioTool.exe`; Desktop: xoá "Cover Audio Tool.lnk", tạo "Cover Music by Lucas Studio.lnk". Không đổi mã nguồn.
- **Trước:** exe/lối tắt tên cũ. **Sau:** bấm đúp "Cover Music by Lucas Studio" ngoài Desktop → mở tool trong cửa sổ ứng dụng riêng (không cần trình duyệt), tự bật server 8200 ẩn, đóng cửa sổ = tắt server (hỏi lại nếu đang có việc).
- **Kiểm thử:** lối tắt trỏ đúng `CoverMusic.exe`; `app_window` đọc đúng tên "Cover Music by Lucas Studio" + cổng 8200; `.venv/Scripts/pythonw.exe` ở thư mục cha có; pywebview đã cài. Tool chính: `CoverNhacTool.exe` + lối tắt "Cover Nhac Tool" đã có sẵn từ trước, cổng 8100.
- **Kết quả:** đạt. Chưa bấm mở thử exe (không tự mở tool thật).
- **Tồn đọng:** exe vẫn cần thư mục tool + `.venv` (không phải bản cài đóng gói 1 file để gửi máy khác).

## 2026-11-17 — Đồng bộ với repo MasterAudio (link sang Music-Cover, update an toàn hơn)

- **Yêu cầu:** "up lên github với đầy đủ hướng dẫn sử dụng cho cả 2 phiên bản".
- **File đã đổi:** `README.md`, `HUONG_DAN.md` (link sang bản đầy đủ Music-Cover), `patch/apply_update.ps1` (bỏ qua sao lưu thư mục không tồn tại). Đã đẩy lên MasterAudio (commit 65f2a26).
- **Kiểm thử:** `apply_update.ps1` trên bản cài giả: dữ liệu giữ nguyên. **Tồn đọng:** không.

## 2026-11-18 — Dán lời cho bài bị loại «thiếu lời» thì tool nhận lại bài

- **Yêu cầu:** "khi dán lời là phải nhận bài, đây hiện đang không pass" (ảnh: bài «Bỏ qua · thiếu lời» vẫn bị loại sau khi bấm Lưu lời).
- **Nguyên nhân:** `PUT /api/sources/{id}` chỉ lưu chữ lời; trạng thái `skipped_no_lyrics` và dòng báo lỗi giữ nguyên nên bài vẫn bị loại khỏi Suno Cover.
- **File đã đổi:** `backend/routers/sources.py` (`update_source`). Bản cũ cất ở `Trash/backup_truoc_dan_loi_20261118/` (máy).
- **Trước:** dán lời xong bài vẫn «Bỏ qua · thiếu lời». **Sau:** lời không trống → bài đã có file gốc chuyển «Đã tải» + tự xuất WAV tempo 4.5× chạy nền; bài chưa có file → tự xếp hàng tải bài gốc (giữ nguyên lời vừa dán). Lời trống thì vẫn để loại. Không bấm gì trên Suno.
- **Kiểm thử:** bản sao code + DB tạm (không mở trình duyệt): bài có file → `done`, hết lỗi, tempo 4.5× có file; bài chưa có file → được xếp tải, lời giữ nguyên; lời trống → vẫn `skipped_no_lyrics`. ALL PASS cho cả bản chính và bản 8200.
- **Tồn đọng:** lô Mix Set đã chạy qua bước bỏ bài thì không tự thêm lại bài vào lô đó — bấm chạy Suno cho bài sau khi nhận lại.

## 2026-11-18 23:50 — Sửa tool bấm nhầm trong giao diện Suno (nhảy sang trang Billing)

- **Yêu cầu:** khi ấn «Tạo lại» hoặc chạy auto, tool bấm nhầm trong giao diện Suno; chạy thử và theo dõi.
- **Nguyên nhân:** bài «Có Duyên Không Nợ» (2 lần 21:23 và 23:28) sau bước «Đã xoá form Create» trình duyệt nằm ở trang Billing/Subscription của Suno, tool vẫn đi tìm nút «Audio» trên trang đó rồi báo lỗi. `_real_click` bấm bằng toạ độ chuột mà không kiểm tra phần tử ở điểm đó có đúng là nút cần bấm không (bỏ qua kiểm tra «bị che» của Playwright) → khi popup/banner che hoặc layout vừa dịch, cú bấm rơi vào phần tử khác. `clear_form` còn bấm Confirm/Yes trong BẤT KỲ hộp thoại nào đang mở. Chạy lại thử (dry-run, 23:35) thì đi qua bình thường → lỗi xảy ra lúc có lúc không.
- **File đã đổi:** `backend/video/suno_driver.py` (`_real_click` + `_hit_ok`), `backend/cover/suno_cover.py` (`clear_form`, `_left_create_page`, `_prepare_create_form`, `prepare_cover`).
- **Trước:** bấm toạ độ mù; xác nhận mọi hộp thoại; rời trang Create vẫn làm tiếp.
- **Sau:** chỉ bấm chuột thật khi phần tử trên cùng tại điểm bấm đúng là nút đích (đo lại 1 lần, vẫn lệch thì để `locator.click()` có kiểm tra che xử lý); chỉ bấm Confirm khi hộp thoại có chữ clear/reset; sau mỗi bước Advanced / xoá form / More Options / Duration kiểm tra URL còn ở `/create`, lệch thì chụp ảnh `left_create_page`, mở lại trang Create làm lại 1 lần, vẫn lệch thì dừng rõ ràng, không bấm gì trên trang lạ.
- **Kiểm thử:** py_compile 4 bản; test Playwright trang giả (nút thường bấm được, nút bị link «Upgrade» che KHÔNG bị bấm, phát hiện rời trang Create) → ALL PASS trên tool chính và Cover Audio Tool. Chạy dry-run thật bài #175 trên Suno: qua bước xoá form bình thường (trước khi sửa; đã dừng job thử).
- **Kết quả:** đã áp dụng cho tool chính, Cover Audio Tool và 2 repo (chưa push).
- **Tồn đọng:** cần khởi động lại tool để nhận code mới; theo dõi log xem có dòng «bị phần tử khác che» / «rời trang Create» để biết phần tử nào hay che.

## 2026-11-25 — Rà lại code sửa bấm nhầm Suno: chặn nốt fallback click(force=True)

- **Yêu cầu:** đọc lại toàn bộ code (bản sửa bấm nhầm Suno ngày 18/11).
- **Nguyên nhân:** rà mọi chỗ gọi `_real_click`: `set_max_mode` và `_open_song_in_studio` khi `_real_click` trả False sẽ fallback `click(force=True)` — force cũng bấm theo toạ độ nên khi nút bị che vẫn trúng phần tử che (đúng kiểu lỗi nhảy sang Billing).
- **File đã đổi:** `backend/video/suno_driver.py` (`_real_click` thêm cờ `_last_click_blocked`; `set_max_mode`, `_open_song_in_studio` bỏ force click khi nút bị che, dùng DOM click vào đúng phần tử).
- **Trước:** nút bị che → bỏ click chuột thật nhưng có thể force click vào toạ độ đó.
- **Sau:** nút bị che → không bấm theo toạ độ nữa; Max Mode dùng `el.click()`, Open in Studio dùng `dispatch_event("click")`.
- **Kiểm thử:** py_compile 4 bản; test Playwright trang giả (nút thường bấm được, nút bị link che không bị bấm, cờ blocked = True, phát hiện rời /create) → ALL PASS. Log thật 18–19/11: chốt chặn bắt 3 lần nút «Clear all form inputs» bị che ngay sau khi chọn Advanced (đúng thời điểm lỗi cũ), các lượt đều chạy tiếp bình thường, không nhảy trang.
- **Kết quả:** đã áp dụng cho tool chính, Cover Audio Tool và 2 repo (chưa push).
- **Tồn đọng:** `_capture_wav_click` (luồng tải WAV) vẫn có fallback force click — không sửa theo yêu cầu không đụng phần tải WAV. Khi nút xoá form bị che, form không được xoá (lời/Styles được điền đè ở bước sau nên chưa thấy ảnh hưởng). Cần khởi động lại tool để nhận code mới.

## 2026-11-25 12:30 — Sửa lỗi «Không đặt được Weirdness» (More Options không mở) + rút gọn prompt Styles

- **Yêu cầu:** "hiện tại tool đang gặp trục trặc, kiểm tra backend và sửa lỗi. Ngoài ra phần prompt style trong Suno đang bị dài và rối, hãy kiểm tra lại và đưa về đơn giản để Suno dễ nhận biết và phân tích hơn".
- **Nguyên nhân:**
  - Bài #178 «Sầu Tím Thiệp Hồng» (11:39) dừng cả hàng đợi: «Không đặt được 'Weirdness' = 10 (đang 50)», trước đó log «Không thấy nút More Options rõ ràng». Kiểm tra trực tiếp trang Suno Create cho thấy tiêu đề «More Options» giờ là DIV thường (có mũi tên + dòng phụ «Variety»), không còn là `button`. Các selector cũ không tìm thấy nên khung không mở. Các thanh trượt nằm trong khung đóng nên không focus/kéo được.
  - Sau khi bấm mở, `options_open()` coi thanh nằm dưới mép panel Create (có thanh cuộn riêng) là «bị cắt».
  - Lỗi `TargetClosedError` lúc 11:33 (bài #33) là do cửa sổ trình duyệt bị đóng giữa chừng, không phải lỗi code.
  - Styles dài khoảng 990 ký tự: ngoài hồ sơ thể loại đầy đủ (arrangement/mix/avoid), tool luôn nối thêm khóa nhạc cụ dài («no off-grid hits, no stabs, ostinato…»), khóa giọng dài («about 3 dB above instrumental…») và khóa lời («preserve the supplied lyrics exactly, never translate…»). Suno khó hiểu các câu dài; ô Styles cũng không điều khiển được lời.
- **File đã đổi:**
  - `backend/cover/suno_cover.py`: `ensure_more_options` thêm selector DIV/SPAN «More Options» và chờ tối đa 3 giây, cuộn thanh Weirdness vào giữa panel trước khi kiểm tra. `lyrics_lock` và `cover_styles_for_project` rút gọn.
  - `backend/cover/genre_catalog.py`: `genre_prompt_core` chỉ còn thể loại, BPM, nhịp và nhạc cụ.
  - `backend/cover/style_prompt.py`:
    - Thêm thẻ ngắn `subtle <nhạc cụ>` và thẻ giọng ngắn.
    - Tên nhạc cụ tự chọn ngắn lại.
    - Prompt gửi AI yêu cầu 6–10 thẻ dưới 200 ký tự, không viết giọng/ngôn ngữ/câu phủ định.
    - Bỏ thẻ giọng AI tự viết.
    - Đuôi chống solo chỉ còn «no instrumental solo».
    - `style_signature` lên v9 để bài cũ tự viết lại Styles ngắn.
  - Test: `tests/test_cover_style_prompt.py`, `tests/test_genre_catalog.py`, `tests/test_music_line_prompts.py`, `tests/test_suno_cover.py` (2 test Styles vốn đã hỏng nay cập nhật theo dạng mới), `tests/test_suno_semi_manual.py` (trang giả đặt ở /create vì chốt «rời trang Create» ngày 18/11).
  - Bản cũ cất ở `Trash/backup_truoc_sua_more_options_20261125/` trên máy.
- **Trước:**
  - Tool không mở được More Options, dừng hàng đợi ở bước thanh trượt.
  - Styles ví dụ (Ballad, song ca, saxophone) khoảng 990 ký tự, nhiều câu phủ định.
- **Sau:**
  - Tool mở More Options và đặt Weirdness/Style Influence/Variety đúng.
  - Styles ví dụ còn khoảng 250 ký tự: «Ballad, 68-82 BPM, slow 4/4, restrained kick and snare, spacious pulse, warm piano, acoustic guitar, soft strings, simple diatonic harmony, subtle saxophone, male and female duet vocals, sung in Vietnamese, clear upfront vocals, no instrumental solo».
  - Dòng nhạc (thị trường) không còn đưa cụm «…-market polish» vào Styles.
  - Chế độ «Tạo lại chỉ đổi Tempo» vẫn giữ nguyên Styles cũ của bài.
- **Kiểm thử:**
  - Chạy thật trên trang Suno Create bằng profile của tool, chỉ chỉnh thanh trượt, không bấm Create: mở được More Options, kết quả Weirdness=10, Style Influence=70, Variety=0; không còn log cảnh báo.
  - unittest các file Styles, genre và music line: OK; `test_suno_semi_manual`: OK.
  - Toàn bộ test suite: các lỗi còn lại đều có từ trước. 11 lỗi `JobTests` và stepper trong `test_suno_cover`: FakeDriver cũ thiếu tham số `manual_editor`. Ngoài ra `test_audio_tempo_master_tool`, `test_suno_wav_downloader` (lỗi import) và `test_channel_look_custom` (thumbnail).
- **Kết quả:** đã áp dụng cho tool chính, Cover Audio Tool và 2 repo (chưa push). Bản clone Music-Cover tạm lại bị dọn thư mục Temp xóa mất file; đã khôi phục từ commit f358cb6 trước khi chép file mới.
- **Tồn đọng:**
  - Cần khởi động lại tool (khi không có job) để nhận code mới.
  - Bài cũ có Styles dài đã lưu sẽ tự viết lại khi chạy Suno, trừ chế độ «chỉ đổi Tempo».
  - Suno đang có banner «Black Friday Sale» ở đầu trang; tool không bấm vào nó.

## 2026-11-25 14:45 — Sửa «auto chỉ audio» dừng ở Weirdness (form Cover) + thêm lựa chọn auto chỉ audio khi tạo project mới

- **Yêu cầu:** "chức năng auto chỉ audio không sử dụng được. Kiểm tra lại ngay"; sau đó: "thêm chức năng chạy auto chỉ audio khi tạo project mới".
- **Nguyên nhân:**
  - Lần chạy auto chỉ audio lúc 14:09 (bài #178 «Sầu Tím Thiệp Hồng», project #34) đã dùng code mới (Styles 249 ký tự) nhưng vẫn dừng: «Đã bấm More Options nhưng các thanh trượt chưa hiện» → «Không đặt được 'Weirdness' = 10 (đang 50)».
  - Kiểm tra trực tiếp form Cover của Suno: khung More Options đã MỞ sẵn, chỉ là thanh trượt nằm dưới mép panel Create. Panel cuộn kiểu «trượt mượt» nên tool đo ngay khi đang trượt, tưởng khung đóng, bấm tiêu đề và vô tình ĐÓNG khung lại.
  - Tạo project mới: lựa chọn «chỉ audio» đã có nhưng bị giấu (phải chọn «Tạo & chạy tự động» mới hiện, mặc định lại là audio + video).
- **File đã đổi:**
  - `backend/cover/suno_cover.py` (tool chính, Cover Audio Tool, 2 repo): `ensure_more_options` cuộn Weirdness vào giữa panel bằng cuộn tức thì và đo lại tối đa 4 lần trước khi bấm. Lỗi cuộn tiêu đề không còn làm hủy cú bấm. Bấm xong mà chưa thấy thanh trượt thì bấm lại tiêu đề 1 lần. Thêm hàm `_scroll_weirdness_into_view`.
  - `tests/test_suno_cover.py`: đếm số lần `page.evaluate` từ 3 lên 4 (thêm bước cuộn).
  - `frontend/src/components/projects/ProjectFormModal.tsx` + `frontend/dist` (tool chính, repo Music-Cover): khi tạo Mix Set/Track lẻ có 3 lựa chọn hiện thẳng: «Chỉ tạo, tôi tự chạy», «🎧 Tạo & chạy auto chỉ audio», «🚀 Tạo & chạy auto audio + video». Bỏ khối «Kiểu chạy auto» bị giấu. Cover Audio Tool vốn chỉ làm audio nên không đổi giao diện.
  - Bản cũ cất ở `Trash/backup_truoc_sua_more_options_cover_20261125/`.
- **Trước:** auto chỉ audio dừng cả hàng đợi ở bước thanh trượt; muốn tạo project chạy chỉ audio phải mở thêm ô ẩn.
- **Sau:** tool đặt được Weirdness=10, Style Influence=70, Variety=0 trên form Cover mà không bấm nhầm. Form New Project có sẵn «Tạo & chạy auto chỉ audio» (nút đổi thành «Tạo & chạy Mix Set (chỉ audio)»), gửi `audio_only=true` như cũ.
- **Kiểm thử:**
  - Chạy thật trên trang Suno Cover (remix bài 07bf471e…) bằng profile của tool, chỉ chỉnh thanh trượt, không bấm Create: đặt đúng 3 thanh.
  - unittest `test_suno_semi_manual`, `test_audio_only_mode`, `test_cover_style_prompt`: OK. `test_suno_cover`: chỉ còn 11 lỗi cũ có từ trước (FakeDriver thiếu `manual_editor`).
  - `npm run build` OK. Mở form New Project trên tool đang chạy, chọn Mix Set → thấy 3 lựa chọn, đóng form không tạo gì.
- **Kết quả:** đã áp dụng cho tool chính, Cover Audio Tool (phần backend) và 2 repo (chưa push).
- **Tồn đọng:** cần khởi động lại tool (khi không có job) để backend nhận code sửa thanh trượt. Giao diện mới đã có hiệu lực sau khi tải lại trang.

## 2026-11-25 22:30 — Sửa lỗi «Styles AI lỗi: AI không giữ đúng thể loại đã chọn» (Ballad luôn rơi về prompt dự phòng)

- **Yêu cầu:** "Suno vẫn lỗi. Kiểm tra backend và yêu cầu bạn giám sát để chuẩn hoá quy trình".
- **Nguyên nhân:**
  - Kiểm tra log: sau khi khởi động lại (20:24), phần Suno chạy hết (mở More Options, đặt đủ 4 thanh trượt, tải 2 bản, master xong lúc 22:08).
  - Nhưng mỗi lần chạy, log đều ghi «Styles AI lỗi (ValueError: AI không giữ đúng thể loại đã chọn)». Chạy thử AI thật: AI trả đúng «Ballad, 68-82 BPM, … acoustic guitar …». Hàm kiểm tra `genre_key(styles)` dò cả chuỗi và ưu tiên từ dài nhất, nên chữ «acoustic» trong tên nhạc cụ «acoustic guitar» bị nhận là thể loại Acoustic. Bài Ballad nào cũng bị loại kết quả AI.
- **File đã đổi:**
  - `backend/cover/style_prompt.py` (tool chính, Cover Audio Tool, 2 repo): kiểm thể loại ở thẻ đầu tiên (chỗ AI ghi thể loại). Chỉ khi thẻ đầu không nhận ra thể loại mới dò cả chuỗi.
  - `tests/test_cover_style_prompt.py` (tool chính, repo Music-Cover): thêm test Ballad có «acoustic guitar» vẫn dùng kết quả AI.
  - Bản cũ cất ở `Trash/backup_truoc_sua_genre_check_20261125/`.
- **Trước:** Ballad (và mọi thể loại có tên nhạc cụ trùng tên thể loại khác) luôn dùng prompt dự phòng cục bộ.
- **Sau:** AI viết Styles. Chạy thật với AI: Ballad, Deep House, Bolero, R&B, Lofi, Pop đều có nguồn «ai», dài 179–235 ký tự, đúng thể loại, có thẻ giọng + «sung in Vietnamese» + «no instrumental solo».
- **Kiểm thử:** unittest style/genre/music line/semi manual/audio only: OK (53 test). `test_suno_cover`: chỉ còn 11 lỗi cũ có từ trước.
- **Kết quả:** đã áp dụng cho 4 bản (chưa push).
- **Tồn đọng:** cần khởi động lại tool (khi không có job) để nhận code mới; Claude giám sát lượt chạy thật tiếp theo.

## 2026-11-25 23:05 — Áp lại bản sửa thể loại Styles bị bản tự cập nhật ghi đè

- **Yêu cầu:** "Chạy project khác" (giám sát lượt chạy project #37 «Tâm Sự Đời Tôi»).
- **Nguyên nhân:** project #37 (Ballad) vẫn báo «Styles AI lỗi: AI không giữ đúng thể loại đã chọn» lúc 22:55. Lúc mở lại tool (22:54), `CoverNhacTool.exe` tự cập nhật code từ GitHub. Bản sửa lúc 22:30 chưa được đẩy lên GitHub nên bị ghi đè. Bản cũ được cất ở `_ban_cu_truoc_cap_nhat/20261125_225403/`.
- **File đã đổi (chỉ tool chính):** `backend/cover/style_prompt.py` (lấy lại bản có `first_tag`), `tests/test_cover_style_prompt.py` (lấy lại test Ballad + acoustic guitar), cùng mục changelog 22:30. Bản trước khi áp lại cất ở `Trash/backup_truoc_ap_lai_genre_20261125/`.
- **Trước:** tool chính đang chạy code GitHub, chưa có bản sửa thể loại.
- **Sau:** file trên máy giống hệt repo Music-Cover (đã so sánh).
- **Kiểm thử:** `unittest tests.test_cover_style_prompt`: 11 test OK.
- **Kết quả:** code trên máy đã đúng. Backend đang chạy vẫn dùng code cũ cho tới lần mở lại tool sau.
- **Tồn đọng:** phải đẩy bản sửa lên GitHub trước khi mở lại tool. Nếu chưa đẩy, `CoverNhacTool.exe` sẽ tự cập nhật và ghi đè lần nữa.

## 2026-11-25 23:20 — Sửa lỗi «Upload xong nhưng không thấy nút Open in Editor» (dừng cả hàng đợi)

- **Yêu cầu:** "Suno vẫn lỗi. Kiểm tra backend và yêu cầu bạn giám sát để chuẩn hoá quy trình" — giám sát lượt chạy project #37 «Tâm Sự Đời Tôi».
- **Nguyên nhân:** bài #181 đã tải file lên Suno. Tool mở được ⋯ → Edit và bấm trúng «Open in Editor», nhưng trang vẫn đứng ở /create (2 lần, 22:58 và 22:59). Hết 3 phút chờ thì tool dừng cả hàng đợi. Lần cuối mở Editor từ file mới tải lên thành công là ngày 19/11. Khi thử lại bằng profile của tool lúc tool rảnh, nút này lúc được lúc không. Còn mở thẳng `https://suno.com/edit/<mã bài>` (chính là chỗ nút dẫn tới) thì vào Editor và thấy ô Tempo.
- **File đã đổi:**
  - `backend/cover/suno_cover.py` (tool chính, Cover Audio Tool, 2 repo): thêm `_JS_UPLOAD_ROW_SONG_ID` (lấy mã bài từ link `/song/<id>` trong đúng hàng UPLOAD), cùng các hàm `_upload_row_song_id` và `_goto_editor`. Nếu bấm «Open in Editor» mà không chuyển trang, tool mở thẳng trang Editor của đúng bài đó. `_open_editor_from_song` cũng dùng cách dự phòng này trước khi dừng.
  - `tests/test_suno_cover.py` (tool chính + Music-Cover): thêm 2 test: có dự phòng khi bấm không chuyển trang, và không nhảy trang khi submenu chưa bung.
  - Bản cũ cất ở `Trash/backup_truoc_sua_open_editor_20261125/`.
- **Trước:** Suno không chuyển trang sau cú bấm thì tool dừng cả hàng đợi sau 3 phút.
- **Sau:** tool tự mở trang Editor của đúng bài vừa tải lên rồi chờ bạn chỉnh Tempo như cũ. Không bấm Save hay Create thay bạn.
- **Kiểm thử:**
  - Chạy thật bằng profile Suno của tool khi tool rảnh, chỉ mở trang, không lưu hay tạo gì: lấy đúng mã fbf99504… của hàng UPLOAD #181, mở `/edit/<id>` → vào Editor, tìm thấy ô Tempo.
  - unittest: 2 test mới OK. `test_suno_semi_manual`, `test_audio_only_mode`, `test_cover_style_prompt` OK. `test_suno_cover` chỉ còn 11 lỗi cũ có từ trước (FakeDriver thiếu `manual_editor`).
- **Kết quả:** đã áp dụng ở 4 bản (chưa push).
- **Tồn đọng:** phải push lên GitHub trước khi mở lại tool, vì `CoverNhacTool.exe` tự cập nhật từ GitHub. Cần chạy lại bài #37.

## 2026-11-25 23:35 — Gom AGENTS.md về một bản duy nhất

- **Yêu cầu:** "tổng hợp lại bản mới nhất và đưa về bản: D:\Tools\Cover nhạc\AGENTS.md . Còn lại xoá hết".
- **Nguyên nhân:** có 10 bản AGENTS.md: tool chính, Cover Audio Tool, 6 bản trong `_ban_cu_truoc_cap_nhat`, 2 repo. Bản mới nhất là bản ở tool chính (người dùng sửa lúc 23:18).
- **File đã đổi:**
  - Xoá `AGENTS.md` khỏi repo Music-Cover và MasterAudio.
  - 7 bản trên máy được chuyển vào `Trash/xoa_agents_20261125/` (khôi phục được).
  - Giữ nguyên `D:\Tools\Cover nhạc\AGENTS.md`.
- **Trước:** nhiều bản AGENTS.md có nội dung khác nhau. Mỗi lần cập nhật, bản trên GitHub ghi đè bản ở tool chính.
- **Sau:** chỉ còn 1 bản ở tool chính. Cập nhật từ GitHub không còn ghi đè bản này vì repo không còn file AGENTS.md, và bản cập nhật không xoá file riêng của máy.
- **Kiểm thử:** `find` chỉ còn `./AGENTS.md` (ngoài Trash). `git ls-files` của 2 repo không còn AGENTS.md.
- **Kết quả:** xong.
- **Tồn đọng:** mỗi lần cập nhật, tool vẫn sao lưu các file .md ở thư mục gốc vào `_ban_cu_truoc_cap_nhat/`, nên sẽ có bản sao lưu AGENTS.md mới xuất hiện ở đó.


## 2026-11-29 17:57 +07:00 — Tự đồng bộ từ tool chính «Cover nhạc»

- **Yêu cầu:** tự cập nhật tool tách ngoài sau mỗi lần sửa code tool chính.
- **Nguyên nhân:** tool chính đổi 21 file nguồn.
- **File đã đổi:** `backend/batch_service.py`, `backend/cover/ai_songwriter.py`, `backend/cover/nct_jobs.py`, `backend/cover/suno_cover.py`, `backend/cover/suno_jobs.py`, `backend/cover/suno_lyrics.py`, `backend/routers/projects.py`, `backend/routers/sources.py`, `backend/routers/tasks.py`, `frontend/src/api/sources.ts`, `frontend/src/components/cover/SourcePanel.tsx`, `frontend/src/components/cover/SunoCoverPanel.tsx`, `frontend/src/pages/ProjectsPage.tsx`, `frontend/src/types/index.ts`, `tests/test_ai_songwriter.py`, `tests/test_suno_lyrics.py`. Bản cũ: `Trash/auto_sync_20261129_175642`.
- **Trước/Sau:** gộp 3 chiều phần sửa của tool chính, giữ nguyên chỗ riêng của Cover Audio Tool.
- **Kiểm thử:** Ran 122 tests in 7.744s
- **Tồn đọng:** không.


## 2026-11-29 18:11 +07:00 — Tự đồng bộ từ tool chính «Cover nhạc»

- **Yêu cầu:** tự cập nhật tool tách ngoài sau mỗi lần sửa code tool chính.
- **Nguyên nhân:** tool chính đổi 12 file nguồn.
- **File đã đổi:** `backend/batch_service.py`, `backend/cover/suno_jobs.py`, `backend/migrations.py`, `backend/models.py`, `backend/routers/projects.py`, `backend/routers/sources.py`, `backend/song_options.py`, `frontend/src/api/sources.ts`, `frontend/src/components/cover/SunoCoverPanel.tsx`, `frontend/src/components/projects/SongOptionsEditor.tsx`, `frontend/src/types/index.ts`, `tests/test_song_options.py`. Bản cũ: `Trash/auto_sync_20261129_181114`.
- **Trước/Sau:** gộp 3 chiều phần sửa của tool chính, giữ nguyên chỗ riêng của Cover Audio Tool.
- **Kiểm thử:** Ran 128 tests in 8.528s
- **Tồn đọng:** không.


## 2026-11-30 09:50 +07:00 — Tự đồng bộ từ tool chính «Cover nhạc»

- **Yêu cầu:** tự cập nhật tool tách ngoài sau mỗi lần sửa code tool chính.
- **Nguyên nhân:** tool chính đổi 4 file nguồn.
- **File đã đổi:** `backend/routers/sources.py`, `backend/song_list.py`, `frontend/src/components/cover/SourcePanel.tsx`, `tests/test_song_list_markers.py`. Bản cũ: `Trash/auto_sync_20261130_094947`.
- **Trước/Sau:** gộp 3 chiều phần sửa của tool chính, giữ nguyên chỗ riêng của Cover Audio Tool.
- **Kiểm thử:** Ran 125 tests in 8.034s
- **Tồn đọng:** không.


## 2026-11-30 10:06 +07:00 — Tự đồng bộ từ tool chính «Cover nhạc»

- **Yêu cầu:** tự cập nhật tool tách ngoài sau mỗi lần sửa code tool chính.
- **Nguyên nhân:** tool chính đổi 11 file nguồn.
- **File đã đổi:** `backend/project_cleanup.py`, `backend/project_rename.py`, `backend/routers/projects.py`, `backend/storage_maintenance.py`, `backend/video/config.py`, `frontend/src/api/projects.ts`, `frontend/src/components/projects/projectGroups.ts`, `frontend/src/components/shared/ConfirmDialog.tsx`, `frontend/src/pages/ProjectsPage.tsx`, `tests/test_cover_singles_batch.py`, `tests/test_media_month_folders.py`. Bản cũ: `Trash/auto_sync_20261130_100559`.
- **Trước/Sau:** gộp 3 chiều phần sửa của tool chính, giữ nguyên chỗ riêng của Cover Audio Tool.
- **Kiểm thử:** Ran 128 tests in 8.801s
- **Tồn đọng:** không.

## 2026-11-30 11:40 — Phần Suno dùng ChatGPT WEB thay API OpenAI + model mạnh nhất, suy nghĩ High (gộp từ tool chính)
- **Yêu cầu:** «phần Suno phải dùng Chatgpt web chứ không phải API OpenAI bằng key»; «Chatgpt web luôn phải sử dụng model mạnh nhất và chế độ thinking là high».
- **File đã đổi:** sao lưu bản cũ ở `Trash/backup_chatgpt_web_20261130/`.
  - Mới: `backend/cover/chatgpt_web.py`.
  - Thay: `backend/cover/music_director.py`, `backend/cover/suno_jobs.py`, `backend/cover/ai_songwriter.py`, `backend/batch_service.py`, `tests/test_music_director.py`, `tests/test_ai_songwriter.py`.
  - Các file này trước khi sửa giống hệt bản bên tool chính, nên chép thẳng sang.
- **Trước:** AI Music Director, đoán giọng và sáng tác lời gọi API OpenAI bằng key.
- **Sau:** cả ba hỏi ChatGPT web trong cửa sổ riêng của tool. Mỗi lần tool tự chọn model mạnh nhất và mức suy nghĩ High. Nếu web không dùng được, AI Music Director dùng bộ dựng cục bộ.
- **Kiểm thử:** toàn bộ unittest của Cover Audio Tool đạt 147/147.
- **Tồn đọng:** «AI viết prompt» (`video/suno_prompt.py`) vẫn dùng API key.

## 2026-11-30 11:57 — «AI viết prompt» Suno chuyển sang ChatGPT web (đồng bộ từ tool chính)
- **Yêu cầu:** "Có, chuyển nốt", kèm ảnh menu model kiểu Astra/Sol/Terra/Luna.
- **File đã đổi** (chép từ tool chính, bản cũ lưu ở `Trash/backup_web_prompt_20261130/`):
  - `backend/cover/chatgpt_web.py`
  - `backend/video/suno_prompt.py`, `translate.py`, `channel_match.py`, `suno_service.py`
  - `backend/routers/suno.py`
  - `frontend/src/api/suno.ts`
  - `tests/test_music_director.py`
  - `tests/test_chatgpt_web_client.py` (file mới)
- **Trước:** «AI viết prompt» dùng API key.
- **Sau:** «AI viết prompt» hỏi ChatGPT web, dùng model mạnh nhất và mức High. Bộ chọn hiểu cả menu kiểu mới. Thời gian chờ là 30 phút.
- **Kiểm thử:** toàn bộ unittest của Cover Audio Tool đạt 157/157.
- **Tồn đọng:** menu kiểu 2 chưa được chạy thật trên trình duyệt.

## 2026-11-30 12:15 — Sắp xếp/đổi tên thư mục: thử lại khi Windows từ chối tạm thời (đồng bộ từ tool chính)
- **Nguyên nhân:** file vừa tạo còn bị Defender hoặc tool đọc vài giây, gây Access denied.
- **File đã đổi:** `backend/project_rename.py`, `tests/test_media_month_folders.py`. Bản cũ lưu ở `Trash/backup_organize_20261130/`.
- **Sau:** thử lại khoảng 10 giây. Nếu vẫn kẹt thì báo đúng tên file đang mở.
- **Kiểm thử:** toàn bộ unittest của Cover Audio Tool đạt 159/159.

## 2026-11-30 14:30 — Tải bản cover xong, Suno không còn phát nhạc (đồng bộ từ tool chính)
- **File đã đổi:** `backend/video/suno_driver.py` (thêm `mute_player`/`stop_player`), `backend/cover/suno_jobs.py` (tắt tiếng trước khi tải, dừng sau khi tải), `tests/test_suno_cover.py` (file mới, chép từ tool chính). Bản cũ lưu ở `Trash/backup_noplay_20261130/`.
- **Trước:** tải xong, trang Suno phát nhạc mãi.
- **Sau:** lúc tải thì tắt tiếng, tải xong thì dừng hẳn. Trình duyệt vẫn giữ mở cho bài tiếp theo.
- **Kiểm thử:** toàn bộ unittest của Cover Audio Tool đạt 229/229.

## 2026-11-30 — Suno Style ngắn, thẻ đơn giản (AI Music Director)
- **Yêu cầu:** "beat có 1 số đoạn bị đánh lỗi, kiểm tra style, style sử dụng câu từ đơn giản, không quá dài để Suno dễ phân tích".
- **Nguyên nhân:** prompt AI Music Director bắt viết Style "high-information" ~650–920 ký tự dạng câu văn (log có Style 899 ký tự); Suno đọc Style dài/câu văn kém nên beat lệch, có đoạn lỗi. Style dự phòng (không AI) cũng ghép cả mô tả bài hát vào Style.
- **File đã đổi:** `backend/cover/music_director.py`, `backend/cover/music_director_prompt.py`, `tests/test_music_director.py` (đồng bộ sang Cover Audio Tool; sao lưu ở `Trash/backup_simple_style_20261130/`).
- **Trước:** Style tối đa 1000 ký tự, cho phép câu văn dài; giới hạn gửi cho AI là 1000.
- **Sau:** Style = thẻ ngắn cách nhau dấu phẩy, ≤ 400 ký tự, ≤ 16 thẻ, mỗi thẻ ≤ 6 từ, không câu văn. Hàm mới `simple_style_problems` (bắt lỗi → AI tự viết lại, tối đa 3 lần) và `simple_style` (ghép thẻ, bỏ trùng, tách vế "and/with" thay vì cắt ngang). Prompt đổi sang `music-director-v3-simple-style` (cache cũ tự vô hiệu), có ví dụ mẫu. Style dự phòng dạng: "Vietnamese Ballad, 68-82 BPM, male vocals, Trumpet solo, warm piano, …". Mô tả bài hát chỉ ghi vào phần analysis.
- **Kiểm thử:** test_music_director 30/30 OK (thêm 3 test: Style câu văn bị từ chối, Style dự phòng ngắn giữ solo, vòng tự sửa); toàn bộ tool chính 1209 test OK; Cover Audio Tool 232 test OK.
- **Tồn đọng:** cần khởi động lại tool (khi không có job chạy) để áp dụng. Thẻ trong lời `[...]` không đổi.

## 2026-12-01 — Style + thông số cố định cho thể loại Blues Rock
- **Yêu cầu:** "riêng thể loại Blues Rock, hãy dùng style này: …" kèm ảnh thông số Suno (Male, Weirdness 30%, Style Influence 80%, Audio Influence 50%, Variety Normal, Duration Auto, Personalize Off) và "max mode on".
- **Nguyên nhân:** người dùng muốn Blues Rock luôn ra đúng một chất giọng/phối khí đã chốt, không để AI tự nghĩ Style mỗi bài.
- **File đã đổi:** `backend/cover/music_director.py` (thêm `BLUES_ROCK_STYLE`, `GENRE_PRESETS`, `genre_preset()`), `backend/cover/suno_jobs.py` (áp cài đặt cố định ngay trước khi mở Suno), `tests/test_music_director.py` (+2 test). Đồng bộ sang Cover Audio Tool; sao lưu ở `Trash/backup_blues_preset_20261201/`.
- **Trước:** Blues Rock dùng Style do AI Music Director viết (thẻ ngắn) và thông số AI chọn.
- **Sau:** khi Music style hoặc Cover style chứa "Blues Rock": Style = nguyên văn đoạn người dùng đưa (602 ký tự, được miễn luật Style ngắn), giọng Male (ghi đè cả khi bài đặt Female), Weirdness 30, Style Influence 80, Audio Influence 50, Variety Normal (1), Max Mode On. Áp cho cả lần chạy mới, gói đã lưu và chế độ chỉ đổi Tempo. Lời bài hát `[...]` vẫn do AI Music Director làm. Duration vẫn luôn Auto; tool không bật Personalize.
- **Kiểm thử:** test_music_director 32/32 OK; toàn bộ tool chính 1211 OK; Cover Audio Tool 234 OK.
- **Tồn đọng:** khởi động lại tool (khi không có job chạy) để áp dụng.

## 2026-12-01 — Blues Rock: bài gốc giọng nữ → đổi nhân xưng cho giọng nam hát
- **Yêu cầu:** "sử dụng giọng Male thì cần biết bài hát đó nguyên bản giới tính nào hát, nếu là nam thì giữ nguyên, nếu là nữ thì chuyển nhân xưng để hợp lý hoá việc giọng ca nam hát".
- **Nguyên nhân:** cài đặt Blues Rock ép giọng Male; bài gốc nữ hát («em yêu anh») để nam hát sẽ sai xưng hô. Bản trước còn ghi đè giọng gốc trong DB thành male → mất thông tin bài gốc.
- **File đã đổi:** `backend/cover/pronoun_swap.py` (mới), `backend/cover/suno_jobs.py`, `tests/test_music_director.py` (+5 test). Đồng bộ sang Cover Audio Tool; sao lưu ở `Trash/backup_blues_preset_20261201/` và `Cover Audio Tool/Trash/backup_pronoun_20261201/`.
- **Trước:** Blues Rock luôn Male, lời giữ nguyên xưng hô bài gốc; `vocal_gender` trong DB bị đổi thành male.
- **Sau:** giọng gốc (AI đoán hoặc người dùng chọn ở tab ②) giữ nguyên trong DB. Gốc nam → giữ lời. Gốc nữ → hỏi ChatGPT web chỉ đổi xưng hô/từ chỉ giới (em↔anh, cô gái↔chàng trai…), kiểm tra cùng số dòng + số tiếng mỗi dòng + đổi ≤ 35% số tiếng; không đạt/lỗi → đổi «anh»↔«em» theo luật (giữ cụm «anh em»). Bản đã đổi đưa vào AI Music Director; `lyrics_text` gốc không bị sửa. Chữ ký cache có đánh dấu «female->male». Không áp cho bài song ca, bài chưa rõ giọng, hoặc chế độ bài mới lời AI.
- **Kiểm thử:** test_music_director 36/36 OK; toàn bộ tool chính 1215 OK; Cover Audio Tool 238 OK.
- **Tồn đọng:** khởi động lại tool khi không có job chạy.


## 2026-12-01 11:11 +07:00 — Tự đồng bộ từ tool chính «Cover nhạc»

- **Yêu cầu:** tự cập nhật tool tách ngoài sau mỗi lần sửa code tool chính.
- **Nguyên nhân:** tool chính đổi 6 file nguồn.
- **File đã đổi:** `backend/batch_service.py`, `backend/cover/nct_jobs.py`, `backend/cover/tempo.py`, `backend/routers/sources.py`, `frontend/src/components/cover/SourcePanel.tsx`. Bản cũ: `Trash/auto_sync_20261201_111101`.
- **Trước/Sau:** gộp 3 chiều phần sửa của tool chính, giữ nguyên chỗ riêng của Cover Audio Tool.
- **Kiểm thử:** Ran 141 tests in 8.500s
- **Tồn đọng:** không.


## 2026-12-01 11:17 +07:00 — Tự đồng bộ từ tool chính «Cover nhạc»

- **Yêu cầu:** tự cập nhật tool tách ngoài sau mỗi lần sửa code tool chính.
- **Nguyên nhân:** tool chính đổi 7 file nguồn.
- **File đã đổi:** `backend/batch_service.py`, `backend/cover/nct_jobs.py`, `backend/cover/suno_cover.py`, `backend/cover/suno_jobs.py`, `backend/cover/tempo.py`, `tests/test_suno_cover.py`. Bản cũ: `Trash/auto_sync_20261201_111719`.
- **Trước/Sau:** gộp 3 chiều phần sửa của tool chính, giữ nguyên chỗ riêng của Cover Audio Tool.
- **Kiểm thử:** Ran 141 tests in 8.491s
- **Tồn đọng:** không.


## 2026-12-01 11:21 +07:00 — Tự đồng bộ từ tool chính «Cover nhạc»

- **Yêu cầu:** tự cập nhật tool tách ngoài sau mỗi lần sửa code tool chính.
- **Nguyên nhân:** tool chính đổi 5 file nguồn.
- **File đã đổi:** `backend/cover/tempo.py`, `backend/routers/sources.py`, `frontend/src/components/cover/SourcePanel.tsx`, `tests/test_suno_cover.py`. Bản cũ: `Trash/auto_sync_20261201_112042`.
- **Trước/Sau:** gộp 3 chiều phần sửa của tool chính, giữ nguyên chỗ riêng của Cover Audio Tool.
- **Kiểm thử:** Ran 141 tests in 8.395s
- **Tồn đọng:** không.

## 2026-12-01 12:05 — Nhận ra bản Suno bị chặn bản quyền sau khi Create (asset 404)
- **Yêu cầu:** Bài «Chiếc Lá Mùa Đông» (#98): sửa lời trên tool nhưng Suno vẫn nhận lời cũ; sửa lời tay trên Suno, Create ra bài nhưng tool tải về báo HTTP 404.
- **Nguyên nhân:** (1) Lời sửa trên tool chỉ chèn ký tự ẩn (zero-width space) giữa các chữ; tool lọc bỏ ký tự ẩn nên lời gửi Suno y như cũ — tool cố ý không lách kiểm tra bản quyền. (2) Hai bản 5a5b9695/dbd238bd (lời sửa tay) bị Suno đánh dấu `error_type = moderation_failure` ngay sau Create: bài hiện trong thư viện nhưng không có nhạc nên asset 404. Trang bài không hiện chữ «failed to generate» nên tool không nhận ra, tải lại 4 lượt rồi báo lỗi khó hiểu.
- **File đã đổi:** `backend/cover/suno_jobs.py` (thêm `clip_error_from_html`, `_clip_error`; `_download_all` đọc dữ liệu trang bài khi asset 404), `tests/test_suno_moderation_block.py` (mới). Bản cũ: `Trash/backup_moderation_20261201/` (Cover Audio Tool).
- **Trước/Sau:** Trước: 404 → chờ 60 giây × 4 lượt → «Không tải được bản nào… HTTP Error 404». Sau: 404 → đọc trang bài trong trình duyệt (chỉ đọc, không tốn credit); nếu Suno ghi lỗi chặn thì bỏ qua ngay, báo «Suno chặn vì lời bị coi là có bản quyền… cần đổi lời thật, không dùng ký tự ẩn», bài chuyển sang chờ xử lý tay. 404 không có lỗi ghi trên trang vẫn tải lại như cũ. Không sửa `download_asset_wav`/`suno_wav_downloader.py`.
- **Kiểm thử:** 3 test mới + toàn bộ tool chính: 1221 tests OK (skipped=1); kiểm tra hàm đọc lỗi trên trang thật của 2 bản bị chặn → nhận đúng.
- **Tồn đọng:** 2 bản đó không có nhạc trên Suno — cần đổi lời thật rồi Create lại. Tool cần khởi động lại (khi không có job) để chạy mã mới.

## 2026-12-01 12:40 — Kéo-thả sắp xếp thứ tự bài ở tab ①, ②, ③
- **Yêu cầu:** «ở các phần thứ tự, tôi có thể sắp xếp thứ tự các track theo tôi mong muốn».
- **Nguyên nhân:** Tab ① Tải nhạc gốc và ② Suno Cover không sắp xếp được; tab ③ chỉ có ▲▼ nhích từng bậc. Thứ tự phát của bản Mix (tab ③) theo lúc nhập bản cover, không theo thứ tự bài gốc.
- **File đã đổi:** `backend/cover/ordering.py` (mới), `backend/routers/sources.py` (PUT `/api/sources/projects/{id}/order`), `backend/routers/cover.py` (xếp tab ③ thì bài gốc đổi theo), `frontend/src/hooks/useDragReorder.tsx` (mới), `frontend/src/api/sources.ts`, `frontend/src/api/cover.ts`, `frontend/src/components/cover/SourcePanel.tsx`, `SunoCoverPanel.tsx`, `CoverPanel.tsx`, `tests/test_song_ordering.py` (mới). Bản cũ: `Trash/backup_reorder_20261201/` (Cover Audio Tool).
- **Trước/Sau:** Sau: mỗi hàng có nút cầm ⠿ — giữ và kéo lên/xuống, thả vào chỗ mới (vạch xanh báo chỗ thả). Ba tab dùng chung một thứ tự: xếp bài gốc thì bản cover (thứ tự phát Mix) đi theo; xếp tab ③ thì bài gốc đổi theo. Bản cover nhập tay không có bài gốc và bài gốc chưa có cover giữ nguyên chỗ. Tab ② đang ẩn bài thiếu lời → ghép lại đúng vào danh sách đầy đủ. Ô nhập lời trong hàng vẫn bôi đen/sửa bình thường (chỉ nút ⠿ kéo được).
- **Kiểm thử:** 4 test mới; Cover Audio Tool 246 tests OK; `npm run build` OK. Thử trên server tạm với DB tạm (cổng 8102, không đụng dữ liệu thật): kéo ở tab ①, ③, ② đều lưu đúng và tab kia đổi theo.
- **Tồn đọng:** Cần khởi động lại tool để backend có API sắp xếp mới.

## 2026-12-01 — Kéo-thả đổi thứ tự bài ở tab ④ Mix
- Yêu cầu: "ở phần mix chưa có thay đổi vị trí. thêm chức năng".
- Nguyên nhân: danh sách "Bài trong video" ở tab Mix xếp theo thời gian nhập file, không kéo-thả được; trong khi bản Mix thật phát theo CoverSong.position.
- File: backend/routers/tracks.py (list_tracks xếp theo CoverSong.position; thêm PUT /api/projects/{id}/tracks/order), frontend/src/api/tracks.ts (useReorderTracks), frontend/src/components/tracks/TrackList.tsx (nút ⠿, số thứ tự, gợi ý), frontend/src/pages/ProjectDetailPage.tsx, tests/test_song_ordering.py.
- Trước: tab Mix không đổi được vị trí, thứ tự hiển thị có thể khác thứ tự phát thật.
- Sau: giữ ⠿ kéo lên/xuống; lưu ngay vào thứ tự phát chung — tab ③ và bài gốc tab ①/② đổi theo; danh sách hiển thị đúng thứ tự sẽ mix.
- Kiểm thử: test_song_ordering (5 test, thêm test_mix_tab_reorder_by_track_ids) OK ở cả 2 tool; tsc + build OK; thử kéo trên sandbox DB tạm (cổng 8102) — kéo bài 1 xuống cuối, tab ③ và bài gốc đổi theo.
- Tồn đọng: không.

## 2026-12-01 — Tự cuộn trang khi kéo-thả đổi thứ tự bài
- Yêu cầu: "kéo thả khi có nhiều track sẽ rất bất tiện, hãy để kéo thả mà bài đấy sẽ chạy theo scroll".
- Nguyên nhân: kéo-thả HTML5 không tự cuộn khung <main> (overflow-auto); thanh cố định dưới cùng nằm ngoài khung cuộn → danh sách dài không kéo tới được bài ở xa.
- File: frontend/src/hooks/useDragReorder.tsx (thêm useAutoScrollWhileDragging; dùng cho cả 4 tab ①②③④).
- Trước: muốn đưa bài từ đầu xuống cuối danh sách dài phải kéo nhiều lần.
- Sau: đang kéo, đưa chuột gần mép trên/dưới (90px) khung cuộn → trang tự cuộn, càng sát mép càng nhanh (tối đa 28px/khung hình); luôn cuộn khung chứa danh sách đang kéo, kể cả khi chuột ở thanh cố định dưới cùng; thả chuột là dừng.
- Kiểm thử: tsc + build OK; sandbox DB tạm 30 bài (cổng 8102): kéo gần đáy cuộn 0→980px, ở giữa đứng yên, gần đỉnh cuộn ngược lên; thả bài 1 xuống cuối lưu đúng.
- Tồn đọng: lăn chuột trong lúc kéo phụ thuộc trình duyệt (Chrome trên Windows thường không nhận) — dùng cách đưa chuột ra mép.

## 2026-12-05 — Trình duyệt tự động chạy ẨN + nút Hiện/Ẩn + popup khi cần xử lý
- Yêu cầu: "Khi chạy, không cần bật màn hình UI Browser. Cứ để ẩn, có vấn đề gì thì báo popup và lựa chọn hiện trình duyệt hoặc đóng popup. Thêm chức năng Hiện/Ẩn Trình duyệt".
- Nguyên nhân: trình duyệt Suno/NhacCuaTui/ChatGPT mở phóng to giữa màn hình và tự nhảy lên trước khi cần người dùng, chiếm màn hình khi đang làm việc khác.
- File: backend/video/browser_visibility.py (mới: lưu lựa chọn ẩn/hiện ở data/browser_visibility.json, mặc định ẨN; mở trình duyệt sẵn ngoài màn hình; luồng nền giữ cửa sổ ở ngoài; hàng đợi thông báo), backend/routers/browser.py (mới: GET /api/browser/state, POST /api/browser/visibility), backend/main.py (đăng ký router), backend/video/browser_base.py (cờ mở cửa sổ), backend/video/window_focus.py (raise_page_window: đang ẩn → chỉ báo popup, trả "hidden"), backend/cover/suno_jobs.py, backend/cover/chatgpt_web.py, backend/video/suno_driver.py (CAT không có chatgpt_thumbnail.py, monitor_browser.py) (truyền nội dung cảnh báo), backend/video/suno_selfcheck.py + backend/video/monitor_browser.py (chỉ tool chính) (cửa sổ «mở để tự đăng nhập» tự chuyển sang chế độ Hiện), frontend/src/api/browser.ts (mới), frontend/src/components/layout/BrowserControl.tsx (mới: nút + popup), TaskBar.tsx, AppShell.tsx, tests/test_browser_visibility.py (mới), tests/test_suno_captcha.py (chỉ tool chính). Bản cũ: Trash/backup_browserhide_20261205/.
- Trước: trình duyệt luôn hiện, phóng to; khi gặp captcha/đăng nhập thì tự nhảy lên trước màn hình.
- Sau: trình duyệt vẫn là trình duyệt thật (không headless, Suno không nghi ngờ) nhưng nằm NGOÀI màn hình; trang vẫn chạy đủ tốc độ (cờ chống "ngủ" khi bị che). Thanh dưới đáy có nút «🖥 Hiện trình duyệt» / «🙈 Ẩn trình duyệt» (số trong ngoặc = số cửa sổ đang mở), lựa chọn được nhớ. Khi cần người dùng (captcha, đăng nhập…) hoặc một tác vụ bị lỗi trong lúc đang ẩn → popup giữa màn hình với nút «Hiện trình duyệt» và «Đóng». Chỉ di chuyển cửa sổ trình duyệt do tool mở (tiến trình con của backend); không đụng Chrome/Cốc Cốc riêng hay GPM; không bấm gì vào trang.
- Kiểm thử: 9 test mới OK ở cả 2 tool; tsc + build OK; thử thật với Chromium + profile tạm: cửa sổ mở ở ngoài màn hình, JS chạy đủ 20/20 nhịp/giây, visibilityState=visible; Hiện → phóng to lên màn hình, Ẩn → ra ngoài; trình duyệt tự phóng to lại → luồng nền kéo ra ngoài trong ≤1,5 giây. Sandbox DB tạm (cổng 8102): popup hiện, bấm «Hiện trình duyệt» → nút đổi thành «Ẩn trình duyệt», tải lại trang popup không hiện lại; không lỗi console. Toàn bộ tool chính: 1235 tests — 2 test cũ tests/test_suno_captcha.py (RaiseWindowTests) sửa theo hành vi mới (truyền nội dung cảnh báo; chế độ Hiện vẫn như cũ), 3 lỗi test_music_director do phiên sửa Style chạy song song lúc đó — chạy lại test_music_director + test_suno_captcha: 78 OK; nhóm test trình duyệt/Suno/ChatGPT: 96 OK.
- Tồn đọng: cần khởi động lại tool (khi không có job) để backend có tính năng mới; trình duyệt đang mở sẵn từ trước vẫn hiện cho tới lần mở lại hoặc bấm Ẩn.

## 2026-12-05 18:45 — Style/Exclude/thanh trượt Suno: nhịp đều, giọng rõ chữ
- **Gộp từ tool chính** (cùng nội dung; `suno_jobs.py` của Cover Audio Tool khác bản chính nên sửa riêng đúng 2 chỗ).
- **Yêu cầu:** «beat, drum, bass hay bị đánh dồn, đánh lệch nhịp, hát thì hay bị ngọng và mất tiếng» → người dùng duyệt «Yes, change the tool» (đổi cách tool viết Style / Exclude styles / thanh trượt).
- **Nguyên nhân:** Style dài, có khoảng BPM («85–95 BPM») và từ làm Suno chơi lỏng nhịp / hát hơi, khàn, nuốt chữ (laid-back, live drums, trade phrases, husky, raspy, rough breaths, drawn-out…); Exclude không chặn lỗi nhịp/giọng; Weirdness 30–40 + Audio Influence 45–50 làm bản cover xa nhịp bài gốc.
- **File đã đổi:** `backend/cover/music_director.py` (thêm `steady_style`, `steady_excludes`, `preset_style`, `SAFE_SLIDERS`, `STEADY_EXCLUDES`; viết lại `BLUES_ROCK_STYLE` thành thẻ ngắn; kẹp thanh trượt trong `validate_director_package`; bộ dựng cục bộ dùng một số BPM + thông số an toàn), `backend/cover/music_director_prompt.py` (mục E/F/G mới, nhắc thêm ở prompt người dùng/sửa lỗi; `PROMPT_VERSION` → `music-director-v4-steady-beat-clear-vocal`), `backend/cover/suno_jobs.py` (1 dòng: Style Blues Rock dùng `preset_style(preset, styles)`), `tests/test_music_director.py` (8 test mới, sửa 3 test số cũ). Bản cũ: `Trash/backup_style_20261205/` (cả Style Blues Rock cũ người dùng viết).
- **Trước:** ví dụ Style AI «vietnamese pop ballad, 68-82 BPM, warm husky male vocals, laid-back groove, …»; Blues Rock dùng đoạn văn dài (husky, raspy, laid-back 85–95 BPM, live drums, slow blues solos); thanh trượt Blues Rock 30/80/50, AI thường 20–40 / 75–95 / 35–65.
- **Sau:** Style luôn là thẻ ngắn: thể loại → MỘT số BPM → `steady 4/4, tight simple drums, bass locked to kick` (nhạc dance: `steady four-on-the-floor`) → nhạc cụ → giọng + `clear diction, strong full voice` → `sung in …`; từ rủi ro bị gỡ tự động (chỉ gỡ chữ đó, giữ giới tính giọng). Exclude luôn bắt đầu bằng 14 thẻ chống lỗi (`drum fills, busy drums, syncopated bass, tempo changes, rubato, off-beat, breathy vocals, raspy vocals, mumbled vocals, slurred vocals, whisper, autotune, instrumental solo, long intro`) rồi tới thẻ riêng của bài; không bao giờ chặn thể loại, nhạc cụ solo đã chọn, hay chữ có trong Style (house/R&B/jazz… không chặn off-beat/syncopated bass); tối đa 18 thẻ/300 ký tự. Thanh trượt: Weirdness 10–15, Style Influence 60–70, Audio Influence 60–70 (AI bỏ trống → 12/65/65). Blues Rock: `blues rock, <BPM> BPM, steady 4/4, tight simple drums, bass locked to kick, electric guitar, warm Hammond organ, subtle saxophone, vintage 70s analog, soulful melancholy, male baritone vocal, clear diction, strong full voice, sung in <ngôn ngữ>` — BPM/ngôn ngữ/thẻ solo lấy từ Style AI của bài (mặc định 90 BPM), thông số 12/65/Normal/65. Đổi `PROMPT_VERSION` → bài chạy Suno lần tới sẽ được ChatGPT viết lại gói Style theo cách mới (chế độ «chỉ đổi Tempo» vẫn giữ gói cũ đã lưu).
- **Kiểm thử:** `tests/test_music_director.py` 44 OK (8 test mới) ở cả 2 tool; toàn bộ tool chính 1250 OK + 7 test tải WAV OK khi chạy lại với thư mục tạm riêng (lần đầu lỗi do thư mục tạm Windows bị khoá) + `test_mastering` 20 OK khi chạy riêng (lần đầu hỏng 1 test do máy bận chạy 2 bộ test cùng lúc); Cover Audio Tool 264 OK.
- **Tồn đọng:** Cần khởi động lại tool (khi không có job, xem `/api/tasks/active`) để chạy mã mới. Chưa thử tạo bài Suno thật (không tạo batch thật trong test) — nghe thử vài bài đầu để đánh giá. `COVER_SLIDERS` trong `suno_cover.py` (chỉ dùng khi không có gói AI) giữ nguyên 10/75/50 vì phiên khác đang sửa file đó.


## 2026-12-10 01:23 +07:00 — Tự đồng bộ từ tool chính «Cover nhạc»

- **Yêu cầu:** tự cập nhật tool tách ngoài sau mỗi lần sửa code tool chính.
- **Nguyên nhân:** tool chính đổi 14 file nguồn.
- **File đã đổi:** `backend/batch_service.py`, `backend/cover/nct_jobs.py`, `backend/cover/user_source.py`, `backend/migrations.py`, `backend/models.py`, `backend/routers/projects.py`, `backend/routers/sources.py`, `frontend/src/api/sources.ts`, `frontend/src/components/cover/SourcePanel.tsx`, `frontend/src/components/projects/OwnSourcePicker.tsx`, `frontend/src/types/index.ts`, `tests/test_user_source.py`. Bản cũ: `Trash/auto_sync_20261210_012311`.
- **Trước/Sau:** gộp 3 chiều phần sửa của tool chính, giữ nguyên chỗ riêng của Cover Audio Tool.
- **Kiểm thử:** Ran 165 tests in 12.682s
- **Tồn đọng:** trùng chỗ sửa, chưa gộp: frontend/src/api/projects.ts, frontend/src/components/projects/ProjectFormModal.tsx.

## 2026-12-10 — Tự tải nhạc gốc chính xác (bỏ bước tool tự tìm/tải nhạc)
- **Yêu cầu:** «nhiều khi tạo nhạc bởi tool không đúng nguồn, nhạc sĩ ca sĩ bị sai, thêm bước ở lúc tạo project, tôi tự tải bài hát chính xác đó và áp dụng cả thủ công lẫn tự động cho các bước tiếp theo, chỉ bỏ qua bước để tool tự tìm và tải nhạc».
- **Nguyên nhân:** bước tự tìm bài (NhacCuaTui / Zing / YouTube) đôi khi chọn nhầm bản (sai ca sĩ / nhạc sĩ).
- **File đã đổi:** đồng bộ từ tool chính — `backend/models.py`, `backend/migrations.py` (M041), `backend/cover/user_source.py` (mới), `backend/cover/nct_jobs.py`, `backend/routers/sources.py`, `backend/batch_service.py`, `backend/routers/projects.py`, `frontend/src/components/projects/OwnSourcePicker.tsx` (mới), `frontend/src/components/cover/SourcePanel.tsx`, `frontend/src/api/sources.ts`, `frontend/src/types/index.ts`, `tests/test_user_source.py` (mới). Gộp tay (trùng chỗ sửa, giữ bản chỉ-audio): `frontend/src/api/projects.ts`, `frontend/src/components/projects/ProjectFormModal.tsx`. Bản cũ: `Trash/backup_ownsource_20261210/`.
- **Trước:** mọi bài đều do tool tự tìm & tải.
- **Sau:** form tạo Mix Set / Track lẻ có «📁 Tự tải nhạc gốc (không bắt buộc)» (kéo thả nhiều file, tự ghép theo tên, chọn tay file chưa ghép); tab ① có «📁 Dùng file của tôi» / «Đổi file» / «↩ Để tool tự tìm». Bài có file của bạn không tìm/tải nhạc, giữ đúng tên + ca sĩ; các bước sau (lời, tempo, Suno, master, căn lời, mix) chạy như cũ, thủ công lẫn tự động.
- **Kiểm thử:** xem mục cùng ngày trong AI_CHANGELOG của tool chính; ở tool này: bộ test nhanh của đồng bộ + build giao diện.
- **Tồn đọng:** cần khởi động lại tool (khi không có job) để có tính năng mới.

## 2026-12-10 01:40 — Chạy tốt hơn trên macOS (chip Intel + chip M) và Windows 10/11 64-bit
- **Yêu cầu:** «đưa cả tool chính và tool phụ lên github, dành cho cả hệ điều hành mac os, mac dùng chip intel và windows các đời».
- **Nguyên nhân:** bản này đã có script Mac, nhưng mã vẫn có chỗ chỉ chạy trên Windows: nút mở thư mục dùng `explorer` / `os.startfile` (Mac lỗi 500), đường dẫn Chrome / Cốc Cốc kiểu `C:\Program Files\...`, chống ngủ chỉ cho Windows. `install.bat` chỉ gọi `python` trong PATH.
- **File đã đổi:** `backend/platform_utils.py` (mới, đồng bộ từ tool chính), `backend/video/config.py` (`COCCOC_CANDIDATES`, `SITE_BROWSER["suno"]`), `backend/routers/projects.py` (`open_project_folder`), `backend/keep_awake.py` (`caffeinate` trên Mac), `tests/test_platform_utils.py` (mới; test font thumbnail tự bỏ qua vì bản này không có thumbnail), `install.bat` (tự tìm Python 3.11/3.10 64-bit qua `py` launcher), `README.md` (Windows 10/11 64-bit, mục tính năng «Tự tải nhạc gốc» + «Chạy trên»). Bản cũ: `Trash/backup_crossplatform_20261210/`.
- **Trước:** trên Mac nút 📂 báo lỗi; Suno luôn mở Chromium bundled; Mac có thể ngủ giữa job dài.
- **Sau:** Windows giữ nguyên hành vi. Mac: 📂 mở Finder, Suno dùng Google Chrome trong /Applications nếu có, máy không ngủ khi chạy job. `install.bat` báo rõ khi thiếu Python 3.11 64-bit.
- **Kiểm thử:** xem mục cùng giờ trong AI_CHANGELOG của tool chính; bộ test bản này chạy lại sau đồng bộ (ghi ở `.claude/sync/last_report.txt`).
- **Tồn đọng:** chưa chạy thử trên máy Mac thật.


## 2026-12-10 01:40 +07:00 — Tự đồng bộ từ tool chính «Cover nhạc»

- **Yêu cầu:** tự cập nhật tool tách ngoài sau mỗi lần sửa code tool chính.
- **Nguyên nhân:** tool chính đổi 7 file nguồn.
- **File đã đổi:** `backend/keep_awake.py`, `backend/platform_utils.py`, `backend/routers/projects.py`, `backend/video/config.py`, `tests/test_platform_utils.py`. Bản cũ: `Trash/auto_sync_20261210_013942`.
- **Trước/Sau:** gộp 3 chiều phần sửa của tool chính, giữ nguyên chỗ riêng của Cover Audio Tool.
- **Kiểm thử:** Ran 167 tests in 8.414s
- **Tồn đọng:** không.

## 2026-12-10 — Ô «📂 Kéo thả bài gốc có sẵn» ở tab ①, giữ tên ca sĩ có gạch nối, viết lại hướng dẫn
- **Yêu cầu:** «ở ảnh 1, tôi muốn có 1 cái như ảnh 2 nhưng mà là Kéo thả bài gốc có sẵn. Sau đó đẩy lên github cho cả tool chính và tool phụ» + «viết lại file hướng dẫn dễ hiểu và cả hướng dẫn trên github».
- **Nguyên nhân:** tab ① chỉ có nút «📁 Dùng file của tôi» từng bài, chưa thả được nhiều file bài gốc cùng lúc như ô kéo thả bài cover ở tab ②. Khi thử trên sandbox phát hiện lỗi cũ: `official_query` chèn dấu cách quanh mọi dấu «-» nên «Sơn Tùng M-TP» bị tách thành «Sơn Tùng M». Hướng dẫn cũ dài, nhiều thuật ngữ, trùng lặp giữa các file.
- **File đã đổi:** `frontend/src/components/cover/OriginalDropPanel.tsx` (mới), `frontend/src/components/cover/SourcePanel.tsx` (gắn ô mới dưới thẻ «① Tìm & tải», sửa dòng mẹo), `frontend/src/api/sources.ts` (`useAddSources` nhận thêm `{text, start}`), `backend/cover/nct.py` (`official_query`: «-» chỉ là dấu ngăn khi có khoảng trắng cạnh nó), `tests/test_nct_source.py` (+1 test), `README.md`, `HUONG_DAN.md` (viết lại, giữ phần riêng của tool chỉ-audio: 4 tab, cổng 8200, người dùng tự bấm Create). Mã được đồng bộ từ tool chính bằng `.claude/sync/sync_tools.py`; bản cũ hướng dẫn: `Trash/backup_original_drop_20261210/`.
- **Trước:** muốn dùng file bài gốc của mình phải bấm từng bài; thêm bài mới bằng file không làm được; tên ca sĩ có gạch nối bị cắt.
- **Sau:** ô «📂 Kéo thả bài gốc có sẵn»: thả/chọn nhiều file nhạc → mỗi file 1 dòng, tool tự ghép với bài đã có (điểm giống ≥ 0,6, mỗi bài chỉ 1 file) hoặc «➕ Thêm bài mới» với tên bài/ca sĩ lấy từ tên file (sửa được); bấm «⬆ Nhập N bài gốc» → bài mới được thêm (không tự tìm/tải) rồi gắn file, bài cũ được thay file; các bước sau chạy như cũ. File không phải nhạc bị bỏ qua kèm thông báo. «Sơn Tùng M-TP» giữ nguyên; «Hẹn yêu– Minh Vương M4U» vẫn tách đúng. README/HUONG_DAN/HUONG_DAN_CAI_DAT viết lại theo từng bước ngắn: README = cài đặt Windows/Mac/Mac Intel + cập nhật + lỗi; HUONG_DAN = làm bài đầu tiên nhanh nhất + từng tab + CapCut + trục trặc.
- **Kiểm thử:** toàn bộ tool chính 1278 OK (1 skip); test tool này chạy trong bước đồng bộ; `tsc` + build OK. Sandbox DB + media tạm (cổng 8102, chặn tìm nhạc thật): thả «Chiếc Lá Mùa Đông - Bằng Kiều.wav» → tự ghép bài 1, sửa đúng ca sĩ, gắn file; «Nơi này có anh - Sơn Tùng M-TP (Official Audio).wav» → thêm bài 3 đúng tên; file .txt bị bỏ qua có thông báo.
- **Tồn đọng:** cần khởi động lại tool (khi không có job, xem `/api/tasks/active`) để có giao diện + backend mới. Chưa thử trên máy Mac thật.


## 2026-12-10 09:06 +07:00 — Tự đồng bộ từ tool chính «Cover nhạc»

- **Yêu cầu:** tự cập nhật tool tách ngoài sau mỗi lần sửa code tool chính.
- **Nguyên nhân:** tool chính đổi 5 file nguồn.
- **File đã đổi:** `backend/cover/nct.py`, `frontend/src/api/sources.ts`, `frontend/src/components/cover/OriginalDropPanel.tsx`, `frontend/src/components/cover/SourcePanel.tsx`. Bản cũ: `Trash/auto_sync_20261210_090527`.
- **Trước/Sau:** gộp 3 chiều phần sửa của tool chính, giữ nguyên chỗ riêng của Cover Audio Tool.
- **Kiểm thử:** Ran 149 tests in 8.421s
- **Tồn đọng:** không.

## 2026-12-14 12:35 — Sắp xếp lại giao diện cho dễ dùng (đồng bộ từ tool chính)
- **Yêu cầu:** «hiện tại giao diện tool đang rất rối, sửa lại giao diện cho dễ sử dụng…».
- **Nguyên nhân:** quá nhiều nút trên mỗi dòng bài, giải thích dài luôn mở, công cụ phụ lẫn với bước chính.
- **File đã đổi:** `frontend/src/components/shared/Disclosure.tsx` (mới), `SourcePanel.tsx`, `SunoCoverPanel.tsx`, `OriginalDropPanel.tsx`, `CoverDropPanel.tsx`, `NctLoginPanel.tsx`, `SunoLoginPanel.tsx`, `pages/ProjectDetailPage.tsx`, `pages/ProjectsPage.tsx`. Bản cũ: `Trash/backup_ui_20261214/`.
- **Trước/Sau:** giống tool chính (thanh bước, menu «⋯ Thêm», «ℹ️ Hướng dẫn» thu gọn, «🧰 Công cụ khác», «⋯ Quản lý»); tool này vẫn chỉ có 4 bước: Nhạc gốc › Suno Cover › Lời bài hát › Mix. Phần chỉnh tốc độ không sửa (lý do ghi ở tool chính).
- **Kiểm thử:** `tsc` + build OK; test tool này chạy trong bước đồng bộ.
- **Tồn đọng:** cần khởi động lại tool khi không có job để thấy giao diện mới.


## 2026-12-14 12:40 +07:00 — Tự đồng bộ từ tool chính «Cover nhạc»

- **Yêu cầu:** tự cập nhật tool tách ngoài sau mỗi lần sửa code tool chính.
- **Nguyên nhân:** tool chính đổi 9 file nguồn.
- **File đã đổi:** `frontend/src/components/cover/CoverDropPanel.tsx`, `frontend/src/components/cover/NctLoginPanel.tsx`, `frontend/src/components/cover/OriginalDropPanel.tsx`, `frontend/src/components/cover/SourcePanel.tsx`, `frontend/src/components/cover/SunoCoverPanel.tsx`, `frontend/src/components/cover/SunoLoginPanel.tsx`, `frontend/src/components/shared/Disclosure.tsx`, `frontend/src/pages/ProjectsPage.tsx`. Bản cũ: `Trash/auto_sync_20261214_123937`.
- **Trước/Sau:** gộp 3 chiều phần sửa của tool chính, giữ nguyên chỗ riêng của Cover Audio Tool.
- **Kiểm thử:** Ran 149 tests in 9.133s
- **Tồn đọng:** trùng chỗ sửa, chưa gộp: frontend/src/pages/ProjectDetailPage.tsx.
- **Bổ sung (12:50):** gộp tay `frontend/src/pages/ProjectDetailPage.tsx` (thanh 4 bước + dòng gợi ý; bản trước khi gộp: `Trash/merge_ui_20261214/`), build giao diện OK. `HUONG_DAN.md`: thêm ghi chú giao diện mới, nút «＋ Tạo project mới», «⋯ Thêm → 📁 Dùng file của tôi». Bản cũ: `Trash/backup_ui_20261214/docs/`.


## 2026-12-15 23:33 +07:00 — Tự đồng bộ từ tool chính «Cover nhạc»

- **Yêu cầu:** tự cập nhật tool tách ngoài sau mỗi lần sửa code tool chính.
- **Nguyên nhân:** tool chính đổi 5 file nguồn.
- **File đã đổi:** `backend/cover/suno_cover.py`, `backend/video/config.py`, `backend/video/suno_driver.py`, `tests/test_suno_cover.py`, `tests/test_suno_more_options_ui.py`. Bản cũ: `Trash/auto_sync_20261215_233257`.
- **Trước/Sau:** gộp 3 chiều phần sửa của tool chính, giữ nguyên chỗ riêng của Cover Audio Tool.
- **Kiểm thử:** Ran 161 tests in 9.416s
- **Tồn đọng:** không.
- **Bổ sung (23:36) — nội dung lần đồng bộ này:** Suno đổi giao diện khung More Options (LIVE 2026-12-15): thanh Weirdness/Style Influence/Variety thành `<input type=range>` ẩn (mất `role=slider`), Max Mode Off/On và Duration Custom/Auto thành `<label>` + radio ẩn, tiêu đề More Options có `aria-expanded`. Trước: tool tưởng khung chưa mở, bấm lại làm khung đóng, rồi dừng cả hàng đợi với «Không thấy hàng 'Max Mode'». Sau: nhận đúng cả giao diện mới lẫn cũ; đã thử trực tiếp trên Suno (không bấm Create) — Duration Auto, Vocal Gender, Max Mode, 3 thanh trượt đặt và đọc lại đúng. Test: 161 OK ở tool này, 1290 OK ở tool chính. Tồn đọng: khởi động lại tool (khi không có job) để dùng bản sửa.
