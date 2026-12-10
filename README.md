# Cover Music by Lucas Studio

Tool giúp bạn làm **phần âm thanh** cho nhạc cover:

**bài gốc** (hoặc bản cover bạn đã có) → **bản cover** làm bằng Suno → **master cho hay và đều
âm lượng** → **file mix `.wav` + file lời `.srt`** để đưa vào CapCut.

Tool này **không** làm video và **không** đăng YouTube. Muốn làm trọn gói video + lưu nháp
YouTube, dùng bản đầy đủ **[Cover Nhạc Tool (Music-Cover)](https://github.com/lucasstudio1228/Music-Cover)**.
Hai tool dùng song song được trên cùng 1 máy.

(Tên cũ: *Cover Audio Tool*.)

## Đọc gì trước?

| Bạn muốn | Đọc |
|---|---|
| Cài tool lên máy | File này, mục [Cài trên Windows](#cài-trên-windows) hoặc [Cài trên Mac](#cài-trên-mac) |
| Biết cách dùng hằng ngày | **[HUONG_DAN.md](HUONG_DAN.md)** |
| Cập nhật lên bản mới | Mục [Cập nhật lên bản mới](#cập-nhật-lên-bản-mới) |
| Sửa lỗi khi cài / mở tool | Mục [Lỗi thường gặp](#lỗi-thường-gặp) |

## Tool làm những gì?

| Tab | Việc làm |
|---|---|
| ① **Tải nhạc gốc** | Tự tìm và tải bài gốc + lời. **Hoặc kéo thả bài gốc bạn đã tải sẵn** |
| ② **Suno Cover** | Làm bản cover bằng Suno. **Hoặc kéo thả bản cover bạn đã có.** Rồi master |
| ③ **Lời bài hát** | AI căn lời theo nhạc, tải file lời `.srt` |
| ④ **Mix** | Ghép nhiều bài thành 1 bản mix dài (project Mix Set) |

## Có gì mới

- **📂 Kéo thả bài gốc có sẵn** (tab ①): tool tìm nhầm bài (sai ca sĩ, sai bản)? Tự tải bài
  đúng về máy, kéo thả nhiều file vào ô này. Bài đã có trong project thì được thay file, bài
  chưa có thì được thêm mới. Tool **không tự tìm & tải** những bài này nữa, các bước sau vẫn chạy
  bình thường.
- **📁 Tự tải nhạc gốc ngay lúc tạo project**: trong form Mix Set / Track lẻ, kéo thả file bài
  gốc vào là xong.
- **Sửa lỗi tên ca sĩ có dấu gạch nối**: trước đây «Sơn Tùng M-TP» bị cắt thành «Sơn Tùng M».
  Nay giữ đúng tên.
- **Chạy được trên:** Windows 10 / 11 (64-bit), Mac chip M, Mac chip Intel.

---

## Cài trên Windows

Chỉ làm **1 lần**. Cần Windows 10 hoặc 11 bản **64-bit**. Windows 7 / 8 và bản 32-bit không chạy
được.

### Bước 1 — Cài 3 phần mềm cần có

1. **Python 3.11 (64-bit)**: vào https://www.python.org/downloads/release/python-3119/ → tải
   **Windows installer (64-bit)** → mở file vừa tải.
   - ⚠️ Ở màn hình đầu tiên, **tick ô «Add Python to PATH»** rồi mới bấm Install.
   - Máy đã có Python bản khác cũng không sao, tool tự chọn đúng bản.
2. **ffmpeg** (xử lý âm thanh): bấm nút Start, gõ **PowerShell**, mở lên, dán lệnh này rồi Enter:
   ```powershell
   winget install Gyan.FFmpeg
   ```
3. **Google Chrome**: tool dùng Chrome để mở Suno.

### Bước 2 — Tải tool về

Trên trang GitHub này bấm nút xanh **Code → Download ZIP**. Giải nén ra nơi bạn muốn để tool, ví
dụ `D:\Tools\Cover Music`.

### Bước 3 — Cài tool

Trong thư mục tool, **bấm đúp `install.bat`**. Chờ đến khi hiện chữ **CAI DAT XONG** (lần đầu
khoảng 10–20 phút, cần mạng).

Cài xong bạn có:
- Lối tắt **Cover Music by Lucas Studio** (icon tai nghe tím) ngoài **Desktop**.
- File **`CoverMusic.exe`** trong thư mục tool.

### Bước 4 — Mở tool lần đầu

1. Bấm đúp **Cover Music by Lucas Studio** ngoài Desktop. Tool mở trong cửa sổ riêng.
2. Bấm **⚙ Settings** rồi:
   - **Đăng nhập Suno** và **nhaccuatui** bằng tài khoản của bạn (bạn tự đăng nhập, tool không
     gõ mật khẩu hộ).
   - Dán **API Key** nếu muốn dùng AI (địa chỉ API và model đã điền sẵn).

> Chỉ dùng bản cover có sẵn và tự tải bài gốc? Không cần đăng nhập Suno / nhaccuatui.

Xong! Đọc tiếp **[HUONG_DAN.md](HUONG_DAN.md)** để làm bài đầu tiên.

---

## Cài trên Mac

Trên Mac, tool mở trong **trình duyệt** (Chrome / Safari) ở địa chỉ http://localhost:8200.

### Máy mình chip gì?

Bấm **logo quả táo** (góc trên bên trái) → **Giới thiệu về máy Mac này**:
- Ghi **«Chip: Apple M1 / M2 / M3 / M4…»** → Mac chip M.
- Ghi **«Bộ xử lý: … Intel Core…»** → Mac chip Intel (đọc thêm [mục bên dưới](#mac-chip-intel--cần-biết-thêm)).

Bạn **không cần chọn gì**: file cài tự nhận ra loại chip.

### Bước 1 — Mở Terminal

Bấm **Cmd + Space**, gõ **Terminal**, Enter.

### Bước 2 — Cài Homebrew (nếu chưa có)

Vào https://brew.sh, chép dòng lệnh ở đầu trang, dán vào Terminal, Enter. Làm theo chữ hiện ra
(máy sẽ hỏi mật khẩu Mac, bạn tự gõ).

### Bước 3 — Cài Python và ffmpeg

Dán lệnh này vào Terminal rồi Enter:
```bash
brew install python@3.11 ffmpeg
```
Cài thêm **Google Chrome** để mở Suno.

### Bước 4 — Tải tool về

Trên trang GitHub này bấm **Code → Download ZIP**, giải nén (ví dụ vào thư mục Downloads).

### Bước 5 — Cài tool

Trong thư mục tool, **bấm đúp `install_mac.command`**, chờ cài xong.

- Mac báo **«không thể mở vì từ nhà phát triển không xác định»**: **chuột phải** vào file →
  **Mở** → **Mở** lần nữa. Mỗi file chỉ cần làm 1 lần.
- Mac báo **«không có quyền»**: mở Terminal, gõ lệnh dưới (đổi đường dẫn cho đúng thư mục tool
  của bạn) rồi Enter:
  ```bash
  chmod +x ~/Downloads/MasterAudio-main/*.command
  ```

### Bước 6 — Mở tool hằng ngày

Bấm đúp **`start_mac.command`** → trình duyệt tự mở http://localhost:8200. Lần đầu nhớ vào
**⚙ Settings** đăng nhập như bước 4 của Windows.

### Mac chip Intel — cần biết thêm

- Cần **macOS 12 (Monterey) trở lên**, RAM từ 8 GB (nên 16 GB), ổ đĩa trống khoảng 10 GB.
- Cài xong, cửa sổ cài phải hiện dòng **`OK: torch 2.2.2 - numpy 1.26.4`**. Nếu thấy chữ
  *[CANH BAO]* hoặc *[LOI]* thì chụp màn hình gửi người hỗ trợ.
- Bước **③ Lời bài hát** (AI căn lời) chạy **chậm hơn nhiều**, có thể vài phút mỗi bài. Các bước
  khác chạy bình thường. Nên cắm sạc khi đang chạy.
- **macOS cũ, Homebrew báo không hỗ trợ:**
  - Python: tải **Python 3.11 «macOS 64-bit universal2 installer»** ở
    https://www.python.org/downloads/macos/ rồi cài như phần mềm thường.
  - ffmpeg: tải file **ffmpeg** ở https://evermeet.cx/ffmpeg/, giải nén vào Downloads, rồi dán
    lệnh này vào Terminal (máy hỏi mật khẩu Mac, bạn tự gõ):
    ```bash
    sudo mkdir -p /usr/local/bin && sudo cp ~/Downloads/ffmpeg /usr/local/bin/ && sudo chmod +x /usr/local/bin/ffmpeg
    ```
  - Sau đó bấm đúp `install_mac.command` như bình thường.

### Trên Mac có gì khác Windows?

- Mở bằng trình duyệt, không có cửa sổ riêng và lối tắt Desktop.
- Nút 📂 mở thư mục bằng Finder.
- Tool tự giữ máy không ngủ khi đang chạy.
- Mac chip M tách giọng chậm hơn máy Windows có card NVIDIA.

---

## Mở và tắt tool hằng ngày

| | Windows | Mac |
|---|---|---|
| **Mở** | Bấm đúp **Cover Music by Lucas Studio** ngoài Desktop | Bấm đúp `start_mac.command` |
| **Tắt** | Đóng cửa sổ tool (đang có việc chạy thì tool hỏi lại) | Đóng cửa sổ Terminal của `start_mac.command` |
| **Mở bằng trình duyệt** | Bấm đúp `start.bat` → http://localhost:8200 | (luôn mở bằng trình duyệt) |

## Cập nhật lên bản mới

Project, nhạc, cài đặt, đăng nhập Suno / nhaccuatui và API key **được giữ nguyên**.

1. Chờ các việc đang chạy xong, rồi **tắt tool**.
2. Windows: bấm đúp **`update.bat`**. Mac: bấm đúp **`update_mac.command`**.
3. Chờ chữ **CAP NHAT XONG**, rồi mở lại tool.

Mã cũ được cất trong thư mục `_ban_cu_truoc_cap_nhat\` (xoá đi cũng được khi tool chạy ổn).

- **Từ bản tên cũ «Cover Audio Tool»:** sau khi cập nhật, lối tắt cũ và `CoverAudioTool.exe` tự
  được dọn, thay bằng **Cover Music by Lucas Studio** và `CoverMusic.exe`. Lối tắt cũ còn trên
  Desktop thì xoá tay.
- **Bản cũ chưa có file cập nhật?** Mở link dưới → chuột phải → **Lưu thành** → lưu vào thư mục
  tool (cạnh `start.bat`), giữ đúng tên file:
  - Windows: https://raw.githubusercontent.com/lucasstudio1228/MasterAudio/main/update.bat
  - Mac: https://raw.githubusercontent.com/lucasstudio1228/MasterAudio/main/update_mac.command
    (rồi chạy lệnh `chmod +x` như bước 5 cài Mac).

## Lỗi thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| Không thấy lối tắt / mất `CoverMusic.exe` | Chạy lại `update.bat`, tool tự tạo lại |
| Lần đầu mở, tool hỏi cài «thư viện cửa sổ ứng dụng» | Bấm **OK** (cần mạng, khoảng 1 phút) |
| Cửa sổ tool trắng / không hiện | Dùng tạm `start.bat` (mở bằng trình duyệt) |
| Báo «Không mở được tool» | Chụp màn hình gửi người hỗ trợ, kèm file `data\logs\app_server.log` |
| `update.bat` báo «Tool dang chay» | Tắt tool rồi bấm lại `update.bat` |
| «Khong tim thay ffmpeg» | Windows: `winget install Gyan.FFmpeg`. Mac: `brew install ffmpeg`. Rồi mở lại tool |
| «Không tìm thấy Python 3.11» | Cài lại Python 3.11 (xem bước 1), đóng cửa sổ, chạy lại file cài |
| Mac: bấm đúp `.command` mà mở ra trình soạn chữ | Chuột phải → **Mở bằng** → **Terminal** |
| Mac: trình duyệt không tự mở | Tự mở Chrome / Safari, vào http://localhost:8200 |
| Mac: muốn cài lại từ đầu | Xoá thư mục ẩn `.venv` trong thư mục tool (Cmd + Shift + . để hiện file ẩn), chạy lại `install_mac.command` |

---

## Dữ liệu của bạn an toàn

- Bản tải về **không có** mật khẩu, cookie đăng nhập hay API key. Mỗi người tự đăng nhập và nhập
  key của mình.
- Có sẵn thông số master (`data\master_config.json`) và chế độ chạy Suno
  (`data\suno_workflow.json`).
- Muốn chia sẻ tool cho người khác: **gửi link GitHub này** là gọn nhất. Đừng gửi cả thư mục tool
  của bạn vì trong đó có đăng nhập và dữ liệu riêng của bạn.

## Lưu ý về lời bài hát và bản quyền

- Lời gửi lên Suno giữ nguyên chữ tự nhiên: không thay dấu cách bằng `_`, không làm méo chữ,
  không có dòng tên bài / ca sĩ.
- Bài bị Suno báo bản quyền sẽ được đánh dấu **⛔ Suno từ chối**, tool chuyển sang bài tiếp theo.
- Chỉ dùng bản cover và lời mà bạn tự làm hoặc được phép sử dụng.
