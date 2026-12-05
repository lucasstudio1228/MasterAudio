"""ChatGPT WEB cho phần Suno (2026-11-30) — thay cho API OpenAI bằng key.

Dùng cửa sổ trình duyệt RIÊNG của tool (profile «chatgpt», cùng profile tab
Thumbnail): mở chat tạm thời, dán câu hỏi, chờ ChatGPT trả lời xong rồi đọc chữ.

- Tool KHÔNG đăng nhập hộ, KHÔNG bấm captcha/xác minh: chưa đăng nhập thì bật
  cửa sổ lên + kêu bíp, chờ người dùng tự làm rồi chạy tiếp.
- Mọi lệnh Playwright chạy trên 1 luồng RIÊNG của phiên này → không đụng phiên
  trình duyệt Suno đang mở trong luồng worker (Playwright sync không cho 2 phiên
  lồng nhau trong cùng 1 luồng).
- Trình duyệt chỉ mở ở lần hỏi ĐẦU TIÊN (gói đã lưu thì không mở).
"""
from __future__ import annotations

import concurrent.futures as _cf
import os
import re
import time
from typing import Callable, Optional
from urllib.parse import urlparse

SITE = "chatgpt"
MODEL_TAG = "chatgpt-web"
LOGIN_WAIT = 600            # chờ người dùng tự đăng nhập / xác minh ≤ 10 phút
REPLY_TIMEOUT = 900         # model mạnh nhất + suy nghĩ High: chờ ≤ 15 phút
STABLE_SEC = 4.0            # chữ trả lời đứng yên ≥ 4s + lượt đã xong → xong
PING_EVERY = 15

_STATE_MSG = {
    "logged_out": "Chưa đăng nhập ChatGPT — hãy TỰ đăng nhập trong cửa sổ ChatGPT vừa "
                  "bật lên (tool không nhập email/mật khẩu). Tool chờ rồi tự chạy tiếp.",
    "login_flow": "Đang ở trang đăng nhập OpenAI — hãy tự hoàn tất đăng nhập "
                  "(tool không nhập gì). Tool chờ rồi tự chạy tiếp.",
    "challenge": "ChatGPT yêu cầu xác minh (Cloudflare / captcha) — hãy TỰ xác minh "
                 "trong cửa sổ vừa bật lên; tool KHÔNG bấm vào ô xác minh.",
}

_CHALLENGE_JS = r"""() => {
  const t = (document.title || '').toLowerCase();
  if (/just a moment|attention required|một chút/.test(t)) return true;
  return !!document.querySelector(
    "iframe[src*='challenges.cloudflare.com'], iframe[src*='hcaptcha.com'], " +
    "iframe[src*='arkoselabs'], #challenge-form, #cf-challenge-running, #challenge-stage");
}"""

# Dán cả đoạn (giữ xuống dòng) bằng sự kiện paste — Enter trong ô soạn là GỬI nên
# không gõ phím. ChatGPT tự đổi đoạn rất dài thành tệp đính kèm «Pasted text».
_PASTE_JS = r"""(text) => {
  const box = document.querySelector('#prompt-textarea, div[contenteditable="true"]');
  if (!box) return false;
  box.focus();
  const dt = new DataTransfer();
  dt.setData('text/plain', text);
  box.dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles: true,
                                                 cancelable: true}));
  return true;
}"""

_COMPOSER_JS = r"""() => {
  const box = document.querySelector('#prompt-textarea, div[contenteditable="true"], textarea');
  const text = box ? ((box.value !== undefined && box.tagName === 'TEXTAREA')
                      ? box.value : (box.innerText || '')) : '';
  const root = (box && (box.closest('form') ||
               box.parentElement?.parentElement?.parentElement?.parentElement)) || document;
  const attached = !!root.querySelector('[data-testid*="attachment"], [data-testid*="file"], ' +
                                        'img[src^="blob:"]');
  return {len: text.trim().length, attached};
}"""

# Lời đáp mới nhất: ưu tiên khối code dài nhất (ChatGPT hay bọc JSON trong ```json).
# Giao diện cũ có data-message-author-role; giao diện 11/2026 dùng
# data-response-body (thân câu trả lời) + data-conversation-role + trạng thái lượt
# data-talvt-turn-state («complete» khi trả lời xong).
_REPLY_JS = r"""() => {
  const pick = (m) => {
    let best = '';
    for (const c of m.querySelectorAll('pre code, pre')) {
      const t = (c.textContent || '').trim();
      if (t.length > best.length) best = t;
    }
    const full = (m.innerText || '').trim();
    return {text: best.length >= 20 ? best : full, full_len: full.length};
  };
  let msgs = document.querySelectorAll('[data-message-author-role="assistant"]');
  let users = document.querySelectorAll('[data-message-author-role="user"]').length;
  if (!msgs.length) msgs = document.querySelectorAll('[data-response-body]');
  users = Math.max(users, document.querySelectorAll('[data-conversation-role="user"]').length);
  const states = Array.from(document.querySelectorAll('[data-talvt-turn-state]'))
    .map(e => e.getAttribute('data-talvt-turn-state') || '');
  const state = states.length ? states[states.length - 1] : '';
  const busy = !!state && state !== 'complete';
  if (!msgs.length) return {text: '', n: 0, users, busy, state};
  const r = pick(msgs[msgs.length - 1]);
  return {text: r.text, n: msgs.length, users, full_len: r.full_len, busy, state};
}"""

# Nút chọn model (hiện chữ mức suy nghĩ, vd «Medium») + menu: các model là
# menuitemradio, mức suy nghĩ là thanh trượt role=slider (0 → max = High).
_MODEL_BUTTON = [
    'button[aria-label="Select ChatGPT model"]',
    'button[aria-label*="ChatGPT model" i]',
    'button[aria-label*="mô hình" i][aria-haspopup="menu"]',
    '[data-testid="model-switcher-dropdown-button"]',
]
# Menu kiểu 1: model là menuitemradio (aria-checked). Kiểu 2 («Select model»:
# Default, GPT-6.2 Astra, GPT-6.2 Sol…, dấu ✓): option / menuitem chữ «GPT-…».
_MENU_JS = r"""() => {
  const vis = e => !!(e.offsetParent || e.getClientRects().length);
  let els = Array.from(document.querySelectorAll('[role="menuitemradio"], [role="option"]'))
    .filter(vis);
  if (!els.length) {
    els = Array.from(document.querySelectorAll(
        '[role="menu"] [role="menuitem"], [role="dialog"] [role="menuitem"], ' +
        '[data-radix-popper-content-wrapper] [role="menuitem"], [popover] [role="menuitem"]'))
      .filter(e => vis(e) && /^\s*(gpt|o\d|default|mặc định)/i.test(e.innerText || ''));
  }
  document.querySelectorAll('[data-cover-model-item]')
    .forEach(e => e.removeAttribute('data-cover-model-item'));
  const radios = els.map((e, i) => {
    e.setAttribute('data-cover-model-item', String(i));
    const txt = (e.innerText || '').trim();
    const on = e.getAttribute('aria-checked') === 'true'
      || e.getAttribute('aria-selected') === 'true'
      || e.getAttribute('data-state') === 'checked' || /[✓✔]/.test(txt);
    return {t: txt.replace(/[✓✔]/g, '').trim().replace(/\s*\n\s*/g, ' | '), on};
  });
  const sl = document.querySelector('[role="slider"]');
  return {radios,
          slider: sl ? {now: +(sl.getAttribute('aria-valuenow') || 0),
                        max: +(sl.getAttribute('aria-valuemax') || 0)} : null};
}"""
_WEAK_MODEL = re.compile(r"mini|nano|instant|leaving|legacy|retir|sắp ngừng|sắp bỏ", re.I)


def model_score(name: str) -> int:
    """Điểm «mạnh» của 1 model trong menu: số phiên bản cao hơn mạnh hơn
    (GPT-6.2 > GPT-6 > GPT-5.6); Pro / Thinking nhỉnh hơn bản thường cùng số;
    mini / nano / Instant / sắp ngừng («Leaving on …») bị đẩy xuống cuối."""
    low = (name or "").lower()
    m = re.search(r"(\d+)(?:\.(\d+))?", low)
    score = (int(m.group(1)) * 1000 + int(m.group(2) or 0) * 10) if m else 0
    if re.search(r"\bpro\b", low):
        score += 5
    if "thinking" in low:
        score += 3
    if _WEAK_MODEL.search(low):
        score -= 100_000
    return score


def pick_strongest(names: list[str]) -> Optional[int]:
    """Vị trí model mạnh nhất trong danh sách (trùng điểm → cái đứng trước)."""
    best, best_score = None, None
    for i, name in enumerate(names):
        sc = model_score(name)
        if best_score is None or sc > best_score:
            best, best_score = i, sc
    return best


class ChatGPTWebError(RuntimeError):
    """Không hỏi được ChatGPT web (chưa đăng nhập, giao diện đổi, hết lượt…)."""


def _running_tests() -> bool:
    import sys
    if "pytest" in sys.modules:
        return True
    import re
    # `python -m unittest` đổi argv[0] thành "<python.exe> -m unittest".
    argv0 = (sys.argv[0] if sys.argv else "").replace("\\", "/").lower()
    return bool(re.search(r"(^|[/\s])(unittest|pytest)(/__main__\.py|\.exe)?$", argv0))


def blocked() -> bool:
    """Chặn mở trình duyệt thật: đang chạy test tự động (unittest / pytest) hoặc
    đặt biến môi trường COVER_BLOCK_CHATGPT_WEB=1. COVER_BLOCK_CHATGPT_WEB=0 để
    cố ý cho phép (thử tay)."""
    flag = os.environ.get("COVER_BLOCK_CHATGPT_WEB", "").strip()
    if flag:
        return flag != "0"
    return _running_tests()


def page_state(page, sels: dict) -> str:
    """challenge | login_flow | logged_out | logged_in | ready | loading."""
    try:
        if page.evaluate(_CHALLENGE_JS):
            return "challenge"
        host = (urlparse(page.url).hostname or "").lower()
    except Exception:
        return "loading"
    if not host:
        return "loading"
    if not host.endswith("chatgpt.com"):
        return "login_flow"
    if _visible(page, sels.get("login_button", [])):
        return "logged_out"
    if _visible(page, sels.get("profile_button", [])):
        return "logged_in"
    if _visible(page, sels.get("prompt_box", [])):
        return "ready"
    return "loading"


def _visible(page, selectors: list[str]) -> bool:
    for sel in selectors:
        try:
            loc = page.locator(sel).first
            if loc.count() > 0 and loc.is_visible():
                return True
        except Exception:
            continue
    return False


def build_prompt(system: str, user: str) -> str:
    """Gộp vai trò hệ thống + dữ liệu vào 1 tin nhắn (web không có ô «system»)."""
    return (
        "### VAI TRÒ VÀ LUẬT (bắt buộc tuân thủ)\n" + (system or "").strip()
        + "\n\n### DỮ LIỆU / YÊU CẦU\n" + (user or "").strip()
        + "\n\n### CÁCH TRẢ LỜI\nChỉ trả về ĐÚNG 1 đối tượng JSON hợp lệ trong 1 khối "
        "```json … ```. Không hỏi lại, không giải thích, không thêm chữ ngoài khối JSON."
    )


def build_plain_prompt(system: str, user: str) -> str:
    """Như build_prompt nhưng câu trả lời là CHỮ THƯỜNG (vd bản dịch)."""
    return (
        "### VAI TRÒ VÀ LUẬT (bắt buộc tuân thủ)\n" + (system or "").strip()
        + "\n\n### DỮ LIỆU / YÊU CẦU\n" + (user or "").strip()
        + "\n\n### CÁCH TRẢ LỜI\nChỉ trả về đúng kết quả cuối cùng. Không hỏi lại, "
        "không giải thích, không chào, không bọc trong khối code."
    )


_FATAL_HINTS = ("Chưa đăng nhập ChatGPT", "ChatGPT đang yêu cầu xác minh",
                "Không mở được trình duyệt ChatGPT")


class ChatGPTWebSession:
    """Phiên ChatGPT web dùng lại cho nhiều câu hỏi (vd Music Director + các lượt
    tự sửa). Dùng `with ChatGPTWebSession(log) as web: web.ask(...)`."""

    def __init__(self, log: Callable[[str], None] | None = None,
                 login_wait_sec: int = LOGIN_WAIT, reply_timeout: int = REPLY_TIMEOUT):
        self._log_fn = log
        self.login_wait = int(login_wait_sec)
        self.reply_timeout = int(reply_timeout)
        self.model = MODEL_TAG
        self._pool: Optional[_cf.ThreadPoolExecutor] = None
        self._sess = None
        self.page = None
        self.sels: dict = {}
        self._last_ping = 0.0
        self._cancel_fn = None
        self.model_name = ""            # model ChatGPT đã chọn (để ghi log)
        self._fatal: Optional[str] = None  # lỗi đăng nhập/xác minh → không chờ lại lần nữa
        self._model_ok = False

    # ── vòng đời ──
    def __enter__(self) -> "ChatGPTWebSession":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()

    def close(self) -> None:
        pool, self._pool = self._pool, None
        if pool is None:
            return
        try:
            pool.submit(self._close_browser).result(timeout=60)
        except Exception:
            pass
        pool.shutdown(wait=False)

    def _close_browser(self) -> None:
        if self._sess is not None:
            try:
                self._sess.__exit__(None, None, None)
            except Exception:
                pass
        self._sess = None
        self.page = None
        self._model_ok = False

    # ── tiện ích ──
    def _log(self, msg: str) -> None:
        if self._log_fn:
            try:
                self._log_fn(msg)
            except Exception:
                pass

    def _ping(self, msg: str) -> None:
        now = time.time()
        if now - self._last_ping >= PING_EVERY:
            self._last_ping = now
            self._log(msg)

    def _alert(self, msg: str) -> None:
        """Kéo cửa sổ lên + kêu bíp. KHÔNG bấm gì trên trang."""
        self._log(msg)
        try:
            from backend.video.window_focus import raise_page_window
            raise_page_window(self.page, msg)
        except Exception:
            pass
        try:
            import winsound
            winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
        except Exception:
            pass

    # ── câu hỏi ──
    def ask(self, text: str) -> str:
        """Gửi `text` vào 1 chat tạm thời mới → chữ ChatGPT trả lời."""
        if blocked():
            raise ChatGPTWebError("ChatGPT web đang bị chặn (chế độ test).")
        if not (text or "").strip():
            raise ChatGPTWebError("Câu hỏi gửi ChatGPT trống.")
        if self._fatal:
            raise ChatGPTWebError(self._fatal)
        try:
            from backend.video.browser_base import _cancel_local
            self._cancel_fn = getattr(_cancel_local, "fn", None)
        except Exception:
            self._cancel_fn = None
        if self._pool is None:
            self._pool = _cf.ThreadPoolExecutor(max_workers=1,
                                                thread_name_prefix="chatgpt-web")
        fut = self._pool.submit(self._ask_in_thread, text)
        return fut.result()

    def _ask_in_thread(self, text: str) -> str:
        from backend.video import browser_base as BB
        BB.set_cancel_check(self._cancel_fn)
        try:
            return self._ask(text)
        except ChatGPTWebError as e:
            if any(h in str(e) for h in _FATAL_HINTS):
                self._fatal = str(e)        # các câu sau trong phiên báo lỗi ngay
            raise
        except BB.OperationCancelled:
            raise
        except Exception as e:                      # Playwright / cửa sổ bị đóng…
            first = str(e).splitlines()[0][:200] if str(e) else ""
            if self._sess is not None and ("closed" in first.lower()
                                           or "target" in first.lower()):
                self._close_browser()               # lần hỏi sau mở lại cửa sổ
            raise ChatGPTWebError(f"Trình duyệt ChatGPT lỗi: {type(e).__name__}"
                                  f"{': ' + first if first else ''}") from None

    def _open(self) -> None:
        from backend.video import config
        from backend.video.browser_base import BrowserSession
        self.sels = config.get_selectors(SITE)
        self._log("Mở ChatGPT web trong cửa sổ trình duyệt riêng của tool…")
        sess = BrowserSession(headless=False, site=SITE)
        try:
            sess.__enter__()
        except Exception as e:
            first = str(e).splitlines()[0][:200] if str(e) else ""
            raise ChatGPTWebError(
                f"Không mở được trình duyệt ChatGPT ({type(e).__name__}"
                f"{': ' + first if first else ''}) — cửa sổ ChatGPT của tool đang mở ở "
                "việc khác? Đóng nó rồi chạy lại.") from None
        self._sess = sess
        ctx = sess.context
        self.page = ctx.pages[0] if ctx.pages else ctx.new_page()

    def _ask(self, text: str) -> str:
        from backend.video import config
        from backend.video.browser_base import query_first, wait_ms
        if self._sess is None:
            self._open()
        page = self.page
        url = config.CHATGPT_URL + "?temporary-chat=true"
        page.goto(url, wait_until="domcontentloaded")
        self._ensure_ready(url)
        self._ensure_strongest_model()
        box = query_first(page, self.sels["prompt_box"], timeout_ms=20_000)
        if box is None:
            raise ChatGPTWebError("Không thấy ô nhập của ChatGPT (giao diện đổi?).")
        self._fill(box, text)
        before = page.evaluate(_REPLY_JS) or {}
        self._send(int(before.get("users") or 0))
        self._log("Đã gửi — đang chờ ChatGPT web trả lời…")
        return self._wait_reply(int(before.get("n") or 0))

    def _ensure_ready(self, url: str) -> None:
        from backend.video.browser_base import wait_ms
        deadline = time.time() + self.login_wait
        waited_human = False
        alerted = None
        ready_since = None
        while True:
            st = page_state(self.page, self.sels)
            ready_since = (ready_since or time.time()) if st == "ready" else None
            if st == "logged_in" or (ready_since and time.time() - ready_since >= 6):
                if not waited_human:
                    return
                waited_human, alerted, ready_since = False, None, None
                self._log("Đã đăng nhập / xác minh xong — mở lại chat mới…")
                self.page.goto(url, wait_until="domcontentloaded")
                continue
            if st in _STATE_MSG:
                waited_human = True
                if alerted != st:
                    alerted = st
                    self._alert(_STATE_MSG[st])
            left = int(deadline - time.time())
            if left <= 0:
                if st in ("logged_out", "login_flow"):
                    raise ChatGPTWebError("Chưa đăng nhập ChatGPT web — hãy tự đăng nhập "
                                          "trong cửa sổ ChatGPT của tool rồi chạy lại.")
                if st == "challenge":
                    raise ChatGPTWebError("ChatGPT đang yêu cầu xác minh — tool không tự "
                                          "bấm; hãy tự xác minh rồi chạy lại.")
                raise ChatGPTWebError("Không thấy ô nhập của ChatGPT (giao diện đổi?).")
            if st in _STATE_MSG:
                self._ping(f"Đang chờ bạn xử lý cửa sổ ChatGPT… (còn ~{left}s)")
            wait_ms(self.page, 1500)

    def _ensure_strongest_model(self) -> None:
        """Luôn dùng model MẠNH NHẤT trong menu + mức suy nghĩ cao nhất (High).
        Chọn được hay không cũng không chặn việc hỏi (chỉ ghi cảnh báo)."""
        if self._model_ok:
            return
        from backend.video.browser_base import query_first, wait_ms
        page = self.page
        btn = query_first(page, _MODEL_BUTTON, timeout_ms=8000)
        if btn is None:
            self._log("⚠️ Không thấy nút chọn model ChatGPT — dùng model đang chọn sẵn.")
            return

        def open_menu() -> dict:
            st = page.evaluate(_MENU_JS) or {}
            if not st.get("radios"):
                btn.click()
                wait_ms(page, 1200)
                st = page.evaluate(_MENU_JS) or {}
            return st

        try:
            st = open_menu()
            radios = st.get("radios") or []
            idx = pick_strongest([r.get("t", "") for r in radios])
            if idx is not None:
                self.model_name = radios[idx]["t"].split(" | ")[0]
                if not radios[idx].get("on"):
                    page.locator(f'[data-cover-model-item="{idx}"]').first.click()
                    wait_ms(page, 1200)
                    st = open_menu()
            sl = st.get("slider")
            if sl and sl.get("now", 0) < sl.get("max", 0):
                page.locator('[role="slider"]').first.focus()
                page.keyboard.press("End")
                wait_ms(page, 800)
                st = page.evaluate(_MENU_JS) or {}
                sl = st.get("slider") or sl
            page.keyboard.press("Escape")
            wait_ms(page, 500)
            try:
                level = (btn.inner_text() or "").strip().splitlines()[0]
            except Exception:
                level = ""
            at_max = bool(sl) and sl.get("now", 0) >= sl.get("max", 0)
            note = ("" if at_max else " (⚠️ không thấy thanh chỉnh mức suy nghĩ)" if not sl
                    else " (⚠️ chưa lên mức cao nhất)")
            self._log(f"ChatGPT web: model {self.model_name or '?'} · suy nghĩ "
                      f"{level or '?'}{note}")
            self._model_ok = bool(idx is not None and at_max)
        except Exception as e:
            first = str(e).splitlines()[0][:150] if str(e) else type(e).__name__
            self._log(f"⚠️ Không chọn được model / mức suy nghĩ ChatGPT ({first}) "
                      "— dùng cài đặt đang có.")
            try:
                page.keyboard.press("Escape")
            except Exception:
                pass

    def _fill(self, box, text: str) -> None:
        from backend.video.browser_base import wait_ms
        page = self.page
        need = min(len(text.strip()), 2000) * 0.5

        def filled() -> bool:
            st = page.evaluate(_COMPOSER_JS) or {}
            return bool(st.get("attached")) or float(st.get("len") or 0) >= need

        box.click()
        try:
            page.evaluate(_PASTE_JS, text)
            wait_ms(page, 1200)
            if filled():
                return
        except Exception:
            pass
        box.click()
        page.keyboard.press("Control+A")
        page.keyboard.press("Delete")
        page.keyboard.insert_text(text)
        wait_ms(page, 800)
        if not filled():
            raise ChatGPTWebError("Không nhập được câu hỏi vào ô chat ChatGPT.")

    def _send(self, users_before: int) -> None:
        from backend.video.browser_base import query_first, wait_ms
        page = self.page
        end = time.time() + 90
        clicked = False
        while time.time() < end:
            btn = query_first(page, self.sels["send_button"], timeout_ms=1500)
            if btn is not None:
                try:
                    if btn.is_enabled():
                        btn.click()
                        clicked = True
                        break
                except Exception:
                    pass
            self._ping("Chờ ChatGPT nhận xong nội dung để gửi…")
            wait_ms(page, 1000)
        if not clicked:
            raise ChatGPTWebError("Nút gửi của ChatGPT không bật (giao diện đổi?).")
        end = time.time() + 20
        while time.time() < end:
            wait_ms(page, 700)
            snap = page.evaluate(_REPLY_JS) or {}
            if (_visible(page, self.sels["stop_button"]) or snap.get("busy")
                    or int(snap.get("users") or 0) > users_before
                    or "/c/" in (page.url or "")):
                return
        raise ChatGPTWebError("Gửi câu hỏi lên ChatGPT không thành công.")

    def _wait_reply(self, n_before: int) -> str:
        from backend.video.browser_base import wait_ms
        page = self.page
        t0 = time.time()
        last, stable_since = "", None
        while time.time() - t0 < self.reply_timeout:
            wait_ms(page, 1000)
            snap = page.evaluate(_REPLY_JS) or {}
            busy = bool(snap.get("busy")) or _visible(page, self.sels["stop_button"])
            reply = str(snap.get("text") or "") if int(snap.get("n") or 0) > n_before else ""
            if reply != last:
                last, stable_since = reply, time.time()
            if reply and not busy and stable_since and time.time() - stable_since >= STABLE_SEC:
                return reply.strip()
            self._ping(f"ChatGPT web đang trả lời… ({int(time.time() - t0)}s)")
        if last:
            return last.strip()
        raise ChatGPTWebError(f"ChatGPT web không trả lời sau {self.reply_timeout // 60} phút.")


def ask_once(text: str, log: Callable[[str], None] | None = None) -> str:
    """Hỏi 1 câu rồi đóng cửa sổ."""
    with ChatGPTWebSession(log) as web:
        return web.ask(text)


# ── Bộ hỏi «giống API OpenAI» chạy bằng ChatGPT web ──
# Các module cũ (viết Styles Suno, dịch, phân loại kênh…) gọi
# `client.chat.completions.create(messages=…)`. Truyền `WebApiConfig(phiên)`
# thay cho cấu hình API key → `openai_client()` trả bộ hỏi web dưới đây, phần
# luật / kiểm tra / viết lại của từng module giữ nguyên.

def _strip_fence(text: str) -> str:
    t = (text or "").strip()
    m = re.match(r"^```[\w-]*\s*\n(.*?)\n?```$", t, re.S)
    return m.group(1).strip() if m else t


def _json_part(text: str) -> str:
    t = _strip_fence(text)
    if t.startswith("{") or t.startswith("["):
        return t
    a, b = t.find("{"), t.rfind("}")
    return t[a:b + 1] if 0 <= a < b else t


class _Msg:
    def __init__(self, content: str):
        self.content = content


class _Choice:
    def __init__(self, content: str):
        self.message = _Msg(content)


class _Resp:
    def __init__(self, content: str):
        self.choices = [_Choice(content)]


class WebChatClient:
    """Thay `OpenAI(...)`: chỉ hỗ trợ `chat.completions.create(messages=…)`."""

    def __init__(self, session: "ChatGPTWebSession"):
        self.session = session
        self.chat = self
        self.completions = self

    def create(self, messages=None, response_format=None, **_ignored) -> _Resp:
        msgs = list(messages or [])
        system = "\n\n".join(str(m.get("content") or "") for m in msgs
                             if m.get("role") == "system").strip()
        turns = [m for m in msgs if m.get("role") != "system"]
        if len(turns) <= 1:
            user = str(turns[0].get("content") or "") if turns else ""
        else:                       # lượt «sửa lại»: kể lại cuộc trao đổi trước
            parts = []
            for m in turns:
                who = "BẠN ĐÃ TRẢ LỜI" if m.get("role") == "assistant" else "NGƯỜI DÙNG"
                parts.append(f"[{who}]\n{m.get('content') or ''}")
            user = "\n\n".join(parts)
        want_json = isinstance(response_format, dict) and "json" in str(
            response_format.get("type") or "")
        if want_json:
            return _Resp(_json_part(self.session.ask(build_prompt(system, user))))
        return _Resp(_strip_fence(self.session.ask(build_plain_prompt(system, user))))


class WebApiConfig:
    """Đứng thay cấu hình API key: các chỗ kiểm «có key chưa» vẫn qua, nhưng
    câu hỏi đi qua ChatGPT web (model mạnh nhất, suy nghĩ High)."""
    api_key = "chatgpt-web"         # KHÔNG phải key thật — chỉ để qua bước kiểm tra
    model = MODEL_TAG
    base_url = None

    def __init__(self, session: Optional["ChatGPTWebSession"] = None,
                 log: Callable[[str], None] | None = None):
        self.session = session or ChatGPTWebSession(log)

    def to_client_kwargs(self) -> dict:
        return {}

    def close(self) -> None:
        self.session.close()

    def __enter__(self) -> "WebApiConfig":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()


def openai_client(api_config):
    """Bộ hỏi cho `api_config`: WebApiConfig → ChatGPT web; còn lại → OpenAI API."""
    if isinstance(api_config, WebApiConfig):
        return WebChatClient(api_config.session)
    from openai import OpenAI
    return OpenAI(**api_config.to_client_kwargs())
