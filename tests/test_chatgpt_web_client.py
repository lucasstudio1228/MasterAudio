"""«AI viết prompt» Suno + dịch + phân loại kênh dùng ChatGPT WEB (2026-11-30).

Không mở trình duyệt thật: phiên web được giả bằng _FakeSession."""
import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from backend.cover import chatgpt_web as W
from backend.video import suno_prompt, translate
FENCE = "`" * 3


def _form(**over):
    """Form Styles hợp lệ (bản sao từ test_instrument_lock — Cover Audio Tool không có file đó)."""
    base = {"genre": "Lo-fi chillhop", "mood": "warm, nostalgic, peaceful",
            "lead": "solo felt piano, soft hammers", "support": "soft Rhodes pads, "
            "dusty boom-bap drums, warm sub bass", "bpm": 120, "groove": "laid-back swing",
            "key": "F major", "progression": ["Fmaj7", "Dm9", "Bbmaj7", "C7"],
            "melody": "mid-register phrases with gentle grace notes",
            "structure": "sparse intro, main theme, soft variation, fading outro",
            "mix": "tape saturation, warm low-pass, cozy stereo",
            "exclusions": ["vocals", "piano", "harsh distortion"]}
    base.update(over)
    return base


class _FakeSession:
    def __init__(self, *replies, error=None):
        self.replies = list(replies)
        self.prompts: list[str] = []
        self.error = error
        self.closed = 0

    def ask(self, text):
        self.prompts.append(text)
        if self.error:
            raise self.error
        return self.replies.pop(0)

    def close(self):
        self.closed += 1


def _no_api(*_a, **_k):
    raise AssertionError("không được gọi API OpenAI bằng key")


class WebChatClientTests(unittest.TestCase):
    def test_json_mode_builds_web_prompt_and_extracts_json(self):
        fake = _FakeSession(f'Đây:\n{FENCE}json\n{{"index": 2}}\n{FENCE}')
        client = W.openai_client(W.WebApiConfig(fake))
        resp = client.chat.completions.create(
            model="x", response_format={"type": "json_object"},
            messages=[{"role": "system", "content": "LUẬT"},
                      {"role": "user", "content": "DATA"}])
        self.assertEqual({"index": 2}, json.loads(resp.choices[0].message.content))
        p = fake.prompts[0]
        self.assertLess(p.index("LUẬT"), p.index("DATA"))
        self.assertIn("JSON", p.split("### CÁCH TRẢ LỜI")[1])

    def test_plain_mode_and_retry_conversation(self):
        fake = _FakeSession(f"{FENCE}\nRain on the window\n{FENCE}")
        client = W.WebChatClient(fake)
        resp = client.chat.completions.create(messages=[
            {"role": "system", "content": "Translate"},
            {"role": "user", "content": "Mưa bên cửa sổ"},
            {"role": "assistant", "content": "bản cũ"},
            {"role": "user", "content": "Sửa lỗi X"}])
        self.assertEqual("Rain on the window", resp.choices[0].message.content)
        p = fake.prompts[0]
        self.assertNotIn("JSON", p.split("### CÁCH TRẢ LỜI")[1])
        self.assertIn("[BẠN ĐÃ TRẢ LỜI]\nbản cũ", p)
        self.assertLess(p.index("Mưa bên cửa sổ"), p.index("Sửa lỗi X"))

    def test_api_config_still_uses_openai(self):
        api = SimpleNamespace(api_key="k", to_client_kwargs=lambda: {"api_key": "k"})
        with patch("openai.OpenAI", return_value="api-client") as oa:
            self.assertEqual("api-client", W.openai_client(api))
        oa.assert_called_once_with(api_key="k")

    def test_web_config_closes_session(self):
        fake = _FakeSession()
        with W.WebApiConfig(fake) as cfg:
            self.assertTrue(cfg.api_key)
        self.assertEqual(1, fake.closed)

    def test_login_error_is_remembered_no_second_wait(self):
        sess = W.ChatGPTWebSession()
        calls = []

        def fake_ask(_text):
            calls.append(1)
            raise W.ChatGPTWebError("Chưa đăng nhập ChatGPT web — hãy tự đăng nhập")
        sess._ask = fake_ask
        with patch.object(W, "blocked", return_value=False), \
                patch("backend.video.browser_base.set_cancel_check", lambda *_: None):
            for _ in range(2):
                with self.assertRaises(W.ChatGPTWebError):
                    sess.ask("hỏi")
        sess.close()
        self.assertEqual(1, len(calls))       # lần 2 báo lỗi ngay, không chờ đăng nhập lại


class SunoStylesViaWebTests(unittest.TestCase):
    CTX = json.dumps({"title": "Rainy Cafe", "instrument": "Piano", "purpose": "Lofi",
                      "description": "late night study"})

    def test_generate_styles_asks_chatgpt_web_and_retries(self):
        bad = f"{FENCE}json\n{json.dumps(_form(key='nice'))}\n{FENCE}"
        good = json.dumps(_form(support="soft Rhodes pads, dusty boom-bap drums"))
        fake = _FakeSession(bad, good)
        with patch("openai.OpenAI", side_effect=_no_api), \
                patch.object(suno_prompt, "to_english", side_effect=lambda t, *a, **k: t):
            out = suno_prompt.generate_suno_styles(self.CTX, W.WebApiConfig(fake),
                                                   project_title="Rainy Cafe")
        self.assertEqual(2, len(fake.prompts))
        self.assertIn("[BẠN ĐÃ TRẢ LỜI]", fake.prompts[1])   # lượt 2 = yêu cầu sửa
        self.assertEqual(("lofi", "Piano"), (out["genre"], out["instrument"]))
        self.assertIn("Lead: solo felt piano", out["styles"])

    def test_web_unavailable_stops_without_retrying(self):
        fake = _FakeSession(error=W.ChatGPTWebError("Chưa đăng nhập ChatGPT web"))
        logs = []
        with patch("openai.OpenAI", side_effect=_no_api), \
                patch.object(suno_prompt, "to_english", side_effect=lambda t, *a, **k: t):
            out = suno_prompt.generate_suno_styles(self.CTX, W.WebApiConfig(fake), log=logs.append,
                                                   project_title="Rainy Cafe")
        self.assertIsNone(out)
        self.assertEqual(1, len(fake.prompts))

    def test_translation_via_web(self):
        fake = _FakeSession("Rain on the old window")
        with patch.object(translate, "_load_cache", return_value={}), \
                patch.object(translate, "_save_cache"), \
                patch("openai.OpenAI", side_effect=_no_api):
            out = translate.to_english("Mưa bên khung cửa cũ", W.WebApiConfig(fake))
        self.assertEqual("Rain on the old window", out)
        self.assertIn("Mưa bên khung cửa cũ", fake.prompts[0])

    def test_channel_classify_via_web(self):
        from backend.video.channel_match import classify_channel
        fake = _FakeSession('{"index": 1, "confidence": "high", "reason": "flute"}')
        maps = [{"instrument": "Piano", "music_style": "Lofi", "channel_name": "A"},
                {"instrument": "Flute", "music_style": "Meditation", "channel_name": "B"}]
        with patch("openai.OpenAI", side_effect=_no_api):
            got = classify_channel("Bamboo dawn", "", "flute", maps, W.WebApiConfig(fake))
        self.assertEqual("B", got["channel_name"])
        self.assertEqual("ai", got["match_confidence"])

    def test_batch_prepare_uses_web_config(self):
        from backend.video import suno_service
        seen = {}

        def fake_gen(ctx, api_config, **kw):
            seen["cfg"] = api_config
            raise RuntimeError("stop-here")
        project = SimpleNamespace(id=1, name="Cedar Rain")
        cfg = suno_service.resolve_batch_config({})
        with patch("backend.video.suno_prompt.generate_suno_styles", side_effect=fake_gen), \
                patch("backend.video.prompt_workflow.project_context",
                      return_value={"music_idea": "", "purpose": "", "instrument": ""}), \
                patch("backend.video.prompt_catalog.project_brief",
                      return_value={"music": ""}), \
                patch.object(W.ChatGPTWebSession, "close") as close:
            with self.assertRaisesRegex(RuntimeError, "stop-here"):
                suno_service.prepare_batch_prompts(project, cfg)
        self.assertIsInstance(seen["cfg"], W.WebApiConfig)
        close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
