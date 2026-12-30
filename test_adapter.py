import unittest
from adapter import AdapterNotConfigured, DEFAULT_URL, config_status, transcribe_clip


class TestAdapter(unittest.TestCase):
    def test_fail_closed_tanpa_key(self):
        self.assertFalse(config_status({})["ready"])
        with self.assertRaises(AdapterNotConfigured):
            transcribe_clip(b"clip", env={})

    def test_key_saja_cukup_url_default_docs(self):
        st = config_status({"SIGN_SPEAK_API_KEY": "x"})
        self.assertTrue(st["ready"])
        self.assertIn("api.sign-speak.com/v1/sign/translations", DEFAULT_URL)

    def test_klip_kosong_ditolak(self):
        env = {"SIGN_SPEAK_API_KEY": "x"}
        with self.assertRaises(ValueError):
            transcribe_clip(b"", env=env, http_post=lambda *a: {"text": "hi"})

    def test_respons_tanpa_teks_tidak_dikarang(self):
        env = {"SIGN_SPEAK_API_KEY": "x"}
        with self.assertRaises(RuntimeError):
            transcribe_clip(b"clip", env=env, http_post=lambda *a: {})

    def test_jalur_sukses_dengan_transport_injeksi(self):
        env = {"SIGN_SPEAK_API_KEY": "x"}
        seen = {}

        def fake(url, data, headers):
            seen["url"] = url
            seen["auth"] = headers.get("Authorization", "")
            return {"text": "one coffee, please"}

        out = transcribe_clip(b"clip", env=env, http_post=fake)
        self.assertEqual(out["text"], "one coffee, please")
        self.assertEqual(out["source"], "sign-speak-api")
        self.assertEqual(out["model"], "iris.5.glance")
        self.assertTrue(seen["auth"].startswith("Bearer "))

    def test_model_bisa_diganti_env(self):
        env = {"SIGN_SPEAK_API_KEY": "x", "SIGN_SPEAK_MODEL": "iris.5.view"}
        out = transcribe_clip(b"clip", env=env, http_post=lambda *a: {"text": "hi"})
        self.assertEqual(out["model"], "iris.5.view")


if __name__ == "__main__":
    unittest.main()
