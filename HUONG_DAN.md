# Hướng dẫn dùng Cover Music by Lucas Studio

Chưa cài tool? Xem [README.md](README.md).

Tool này chỉ làm **phần âm thanh**. Muốn làm cả video + nháp YouTube, dùng bản đầy đủ
**[Music-Cover](https://github.com/lucasstudio1228/Music-Cover)**.

## Mục lục

1. [Mở và tắt tool](#1-mở-và-tắt-tool)
2. [Làm bài cover đầu tiên nhanh nhất](#2-làm-bài-cover-đầu-tiên-nhanh-nhất)
3. [Tạo project](#3-tạo-project)
4. [Tab ① Tải nhạc gốc](#4-tab--tải-nhạc-gốc)
5. [Tab ② Suno Cover](#5-tab--suno-cover)
6. [Tab ③ Lời bài hát](#6-tab--lời-bài-hát)
7. [Tab ④ Mix](#7-tab--mix)
8. [File nằm ở đâu? Dùng trong CapCut thế nào?](#8-file-nằm-ở-đâu-dùng-trong-capcut-thế-nào)
9. [Khi có trục trặc](#9-khi-có-trục-trặc)

---

## 1. Mở và tắt tool

- **Mở:** bấm đúp **Cover Music by Lucas Studio** ngoài Desktop. Chờ vài giây cho tool khởi động.
  - Mac: bấm đúp `start_mac.command` → trình duyệt mở http://localhost:8200.
- **Tắt:** bấm dấu ✕ của cửa sổ tool. Nếu đang có việc chạy (Suno, mix…), tool hỏi lại: chọn
  **Cancel** để tool chạy tiếp.
- **Lần đầu:** bấm **⚙ Settings** → đăng nhập **Suno** và **nhaccuatui**, dán **API Key** nếu
  dùng AI. Chỉ dùng bản cover có sẵn thì không cần đăng nhập.

---

## 2. Làm bài cover đầu tiên nhanh nhất

> **Giao diện:** trong mỗi project, các tab là một thanh bước ở trên cùng (1 Nhạc gốc › 2 Suno Cover › 3 Lời bài hát › 4 Mix). Mỗi bài chỉ hiện nút hay dùng; nút ít dùng (Tìm bài khác, Dùng file của tôi, Loại bài, Xoá…) nằm trong **⋯ Thêm** ở cuối dòng bài. Phần giải thích dài được thu gọn trong **ℹ️ Hướng dẫn** — bấm để mở.

**Bạn đã có sẵn file cover?** (làm trên Suno hoặc nơi khác)

1. **＋ Tạo project mới** → **📂 Project từ bài cover có sẵn**.
2. Kéo thả file cover (và file lời nếu có) vào ô **📂 Kéo thả bài cover có sẵn** → bấm
   **⬆ Nhập N bài**.
3. Sang tab **③ Lời bài hát** → tải file **⬇ .srt** cho CapCut.

**Muốn tool làm cover trên Suno?**

1. **＋ Tạo project mới** → **🎼 Mix Set** (nhiều bài ghép thành 1 bản mix) hoặc **🎵 Track lẻ** (mỗi
   bài 1 project).
2. Dán danh sách bài, mỗi dòng 1 bài: **Tên bài - Ca sĩ**.
3. Chọn **🎧 Tạo & chạy tự động** → tick ô xác nhận dùng credit Suno → bấm tạo.
4. Tool tự tải bài gốc, đưa lên Suno và điền sẵn mọi thứ. Bạn chỉ cần làm 2 việc trong cửa sổ
   Suno: **chỉnh Tempo → Save as New Song**, và **bấm Create**. Xem [mục 5](#5-tab--suno-cover).

> **Tool tìm nhầm bài gốc** (sai ca sĩ, sai bản)? Tự tải bài đúng về máy, rồi **kéo thả vào
> ô 📂 Kéo thả bài gốc có sẵn** ở tab ①. Xem [mục 4](#4-tab--tải-nhạc-gốc).

---

## 3. Tạo project

Bấm **＋ Tạo project mới**, chọn 1 trong 4 kiểu:

| Kiểu | Dùng khi |
|---|---|
| 🎼 **Mix Set** | Nhiều bài ghép thành **1 bản mix dài** |
| 🎵 **Track lẻ** | **Mỗi bài 1 project** riêng |
| 📂 **Project từ bài cover có sẵn** | Đã có file cover. Không tải bài gốc, không dùng Suno |
| ✍️ **Tạo 1 project thủ công (trống)** | Muốn tự làm từng bước |

### Chạy tự động hay tự chạy?

- **✍️ Chỉ tạo, tôi tự chạy** (mặc định): tool chỉ tạo project và danh sách bài. **Chưa tải bài,
  chưa dùng Suno, chưa tốn credit.** Bạn tự bấm từng bước, hoặc bấm **🎧 Chạy tự động** ở thanh
  dưới cùng khi muốn.
- **🎧 Tạo & chạy tự động**: tool làm luôn: tải bài gốc → đổi tempo → Suno Cover → master (Mix Set
  thêm bước ghép mix). Cần tick ô xác nhận dùng credit Suno.

### Đưa luôn file bài gốc của bạn (không bắt buộc)

Trong form Mix Set / Track lẻ có ô **📁 Tự tải nhạc gốc**. Kéo thả các file bài hát đúng vào, tool
tự ghép file với từng bài theo tên file. Bài có file thì tool **không tự tìm & tải** nữa.

### Danh sách bài từ file Word / Excel

Kéo thả file vào ô **📄** trong form. Mỗi file tối đa 50 bài.

| Loại file | Cách ghi |
|---|---|
| Word `.docx`, `.doc` hoặc `.txt` | Mỗi dòng 1 bài: **Tên bài - Ca sĩ** |
| Excel `.xlsx`, `.xls`, `.csv` | Mỗi hàng 1 bài: cột A = Tên bài, cột B = Ca sĩ. Hàng tiêu đề và cột STT tự được bỏ qua |

Ví dụ Excel:

| STT | Tên bài | Ca sĩ |
|---|---|---|
| 1 | Nơi này có anh | Sơn Tùng M-TP |
| 2 | Em gái mưa | Hương Tràm |

File Office đời cũ (`.xls`, `.doc`) đọc không được thì mở bằng Excel / Word → **Lưu thành** →
chọn `.xlsx` / `.docx`.

### Thanh dưới cùng

- **🎧 Chạy tự động**: project đang mở chạy tiếp tự động.
- Khi đang chạy có thêm **⏸ Tạm dừng**, **▶ Tiếp tục**, **⏹ Dừng lại**. Phần đã làm được giữ lại.
- Bấm vào một việc đang chạy để nhảy tới đúng project / tab đó.

---

## 4. Tab ① Tải nhạc gốc

### Cách 1 — Để tool tự tìm & tải

1. Gõ mỗi dòng 1 bài **Tên bài - Ca sĩ** (hoặc dán link bài nhaccuatui).
2. Bấm **🔎 Tìm & tải**.

Tool tìm bản gốc (tránh remix / karaoke / live), tải về kèm lời, rồi tự làm bản **đổi tempo 4.5×**
để đưa lên Suno.

### Cách 2 — Dùng file bài gốc bạn tự tải (khi tool tìm nhầm)

**Nhiều bài một lúc — ô 📂 Kéo thả bài gốc có sẵn:**

1. Đặt tên file dạng **Tên bài - Ca sĩ**, ví dụ `Nơi này có anh - Sơn Tùng M-TP.mp3`.
2. Kéo các file thả vào ô **📂 Kéo thả bài gốc có sẵn** (hoặc bấm vào ô để chọn file).
3. Mỗi file hiện 1 dòng, tool đã tự chọn sẵn:
   - **↻ Thay file cho bài …** nếu bài đó đã có trong project;
   - **➕ Thêm bài mới vào project** nếu chưa có. Kiểm tra lại ô tên bài và ca sĩ.

   Chọn sai thì đổi ở ô chọn của dòng đó.
4. Bấm **⬆ Nhập N bài gốc**. Mỗi dòng báo ✅ khi xong.

**Một bài:** bấm **⋯ Thêm → 📁 Dùng file của tôi** ngay ở bài đó trong danh sách bên phải.

Bài dùng file của bạn sẽ **không bị tool tự tìm & tải nữa**. Tool chỉ lấy lời (nếu thiếu) và làm
bản đổi tempo; các bước sau chạy như bình thường.

---

## 5. Tab ② Suno Cover

### Tool và bạn chia việc thế nào?

1. **Tool:** soạn lời + Styles, đưa bản đổi tempo lên Suno, mở **Song Editor**.
2. **Bạn:** trong Editor chỉnh **Tempo** (tool gợi ý số) → bấm **Save as New Song**.
3. **Tool:** mở bài vừa lưu → **Remix → Cover**, điền đủ form (lời, Styles, các thanh trượt).
   Suno còn đang xử lý thì tool tự chờ rồi thử lại.
4. **Bạn:** xem lại form trong cửa sổ Suno rồi **tự bấm Create**. Tool **không bao giờ tự bấm
   Create**.
5. **Tool:** tải 2 bản Suno tạo ra, master, rồi chuyển sang bài tiếp theo.

**Lần đầu nên bấm 🧪 Chạy thử**: tool điền form cho 1 bài rồi dừng, không tốn credit.

### Bản cover bị lỗi hoặc không dùng

- **🔁 Tạo lại**: làm lại bản cover cho bài đó.
- **⬇ Tải lại 2 bản từ Suno**: tải hỏng (mất mạng…) thì tải lại, không tốn credit.
- **🗑 Xoá bản này**: đưa bản cover vào thùng rác (file trên máy vẫn còn). Mở **🗑 Thùng rác** dưới
  mỗi bài để nghe lại và **♻ Khôi phục**.
- Suno báo bản quyền → bài hiện **⛔ Suno từ chối**, tool làm bài tiếp. Tool **không** làm méo lời
  để né bộ lọc.

### Đã có sẵn bản cover? Kéo thả vào

Ô **📂 Kéo thả bài cover có sẵn** ở đầu tab ②:

1. Kéo các file cover (`.wav`, `.mp3`, `.flac`, `.m4a`) thả vào. Kéo kèm file lời `.txt` / `.lrc`
   cùng tên cũng được.
   - Đặt tên file **Tên bài - Ca sĩ** để tool tự điền.
   - Các bản `(1)`, `(2)` của cùng một bài được gom lại.
2. Kiểm tra tên bài, ca sĩ; mở **📝 Lời bài hát** để dán lời nếu chưa có (chỉ câu hát, không cần
   tên bài).
3. Để nguyên 2 ô tick **Master + đồng bộ âm lượng** và **AI căn lời ngay**.
4. Bấm **⬆ Nhập N bài**.

### Master (làm đẹp + đều âm lượng)

Tải xong là tool tự master. Khung **🎚 Master** cho chọn kiểu:

| Kiểu | Nghe thế nào |
|---|---|
| `natural` (mặc định) | Độ to chuẩn YouTube |
| `dynamic` | Nhỏ hơn một chút, giữ nhấn nhá tự nhiên |
| `loud` | To hơn |

Bản master nằm ở `ban_cover\mastered\`, file gốc giữ nguyên. Đổi kiểu xong muốn áp cho bài cũ thì
bấm **↻ Master lại**.

---

## 6. Tab ③ Lời bài hát

1. Bấm **🤖 AI căn lời**: AI nghe bản cover và dò thời gian từng câu.
2. Mỗi bài có nút **⬇ .srt** và **⬇ .lrc** để tải file lời của bài đó.
3. **⬇ Lời cho CapCut (.srt)**: lời của cả bản mix mới nhất (project Mix Set).

**AI căn sai?**
- Bấm ▶ nghe câu đó, bấm **⏱ đây** đúng lúc câu bắt đầu (hoặc gõ lại giờ), rồi **Lưu mốc thời
  gian**.
- Hoặc chỉnh đúng câu đầu và câu cuối rồi bấm **🎯 Giữ câu đầu & cuối — AI căn lại phần còn lại**.
- Cả bài lệch đều một chút thì dùng **-0.5s / -0.2s / +0.2s / +0.5s**.

---

## 7. Tab ④ Mix

Chỉ có ở project Mix Set. Tool cân âm lượng và ghép các bài thành 1 bản mix dài, theo thứ tự bạn
xếp ở tab ①. Các bản đã mix hiện trong **Mix History**, mỗi bản có nút **Lời .srt (CapCut)**.

---

## 8. File nằm ở đâu? Dùng trong CapCut thế nào?

Mỗi project có 1 thư mục trong `media\Mix Set\` hoặc `media\Track lẻ\`. Bấm nút **📂** trong tool
để mở nhanh.

| Thư mục | Chứa gì |
|---|---|
| `nhac_goc\` | Bài gốc + lời |
| `ban_cover\mastered\` | Bản cover đã master |
| `nhac_mix\` | **`<tên project>.wav`** (bản mix mới nhất) + **`<tên project>.srt`** (lời cho CapCut) |

**Dùng trong CapCut:**
1. Kéo file `.wav` vào, rồi kéo file `.srt` vào (**Văn bản → Nhập phụ đề**). Lời tự khớp theo
   nhạc, bạn chỉ cần chọn font và màu.
2. Câu dài đã tự xuống dòng, mỗi dòng tối đa 8 từ.
3. Cho thoáng dòng: chọn phụ đề → **Văn bản → Cơ bản → Khoảng cách dòng** → tăng thêm (ví dụ +1)
   → **Áp dụng cho tất cả**.

---

## 9. Khi có trục trặc

| Hiện tượng | Cách xử lý |
|---|---|
| Tool tìm nhầm bài gốc (sai ca sĩ, sai bản) | Tự tải bài đúng, kéo thả vào ô **📂 Kéo thả bài gốc có sẵn** ở tab ① |
| Lỡ tắt tool khi đang chạy | Mở lại tool, vào project, bấm **🎧 Chạy tự động** để làm tiếp |
| Suno / nhaccuatui đòi đăng nhập lại | **⚙ Settings** → mở cửa sổ đăng nhập tương ứng, tự đăng nhập |
| File danh sách báo «Dòng sai định dạng» | Mỗi dòng phải là **Tên bài - Ca sĩ** (có dấu cách hai bên dấu `-`), hoặc 2 cột Tên bài / Ca sĩ trong Excel |
| Kéo thả cover mà file lời không tự gắn | Đặt tên file lời giống tên file nhạc, hoặc kéo file lời thả thẳng vào dòng của bài |
| **⬇ .srt** báo «chưa có lời đã căn» | Dán lời cho bài rồi bấm **🤖 AI căn lời** ở tab ③ |
| Báo «Không mở được tool» | Chụp màn hình gửi người hỗ trợ, kèm file `data\logs\app_server.log` |
| Muốn lấy bản mới nhất | Tắt tool → bấm đúp `update.bat` (Mac: `update_mac.command`) |
