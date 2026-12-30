"""SignBridge adapter ke Sign-Speak API (IRIS 5) — FAIL-CLOSED.

Docs resmi (dibaca 30 Des 2026): https://docs.sign-speak.com/api-reference/sign/translate-a-sign-language-video-to-text
- POST https://api.sign-speak.com/v1/sign/translations
  Authorization: Bearer <secret key>, Content-Type: application/json
  body: {"model": "iris.5.glance", "input": {"data": "<base64>", "mime_type": "video/webm"},
         "response_format": "json"}
- Balasan 202 status=queued; poll GET /v1/sign/translations/{id} sampai
  completed (field text terisi) / failed / canceled.
Key hanya via env SIGN_SPEAK_API_KEY, tidak pernah dicetak/dikirim ke browser.
Tanpa key: menolak dengan pesan jelas, tidak pernah mengarang transkrip.
Transport HTTP memakai curl (urllib di VM ini sering IncompleteRead lewat proxy).
"""
import base64
import json
import os
import subprocess
import time

DEFAULT_URL = "https://api.sign-speak.com/v1/sign/translations"
DEFAULT_MODEL = "iris.5.glance"


class AdapterNotConfigured(RuntimeError):
    pass


def config_status(env=None):
    env = os.environ if env is None else env
    url = (env.get("SIGN_SPEAK_API_URL") or DEFAULT_URL).strip()
    key = (env.get("SIGN_SPEAK_API_KEY") or "").strip()
    return {"url_set": bool(url), "key_set": bool(key), "ready": bool(url and key)}


def _curl_json(method, url, key, payload=None, timeout=120):
    cmd = ["curl", "-sS", "-X", method, url,
           "-H", "Authorization: Bearer " + key,
           "-H", "Content-Type: application/json",
           "-w", "\n%{http_code}"]
    if payload is not None:
        cmd += ["--data-binary", "@-"]
    p = subprocess.run(cmd, input=json.dumps(payload) if payload is not None else None,
                       capture_output=True, text=True, timeout=timeout)
    if p.returncode != 0:
        raise RuntimeError("curl gagal: " + (p.stderr or "").strip()[:200])
    body, _, code = p.stdout.rpartition("\n")
    try:
        data = json.loads(body) if body.strip() else {}
    except json.JSONDecodeError:
        raise RuntimeError("Respons API bukan JSON (HTTP %s)" % code)
    if not code.startswith("2"):
        msg = ((data.get("error") or {}).get("message") if isinstance(data, dict) else None) or body[:200]
        raise RuntimeError("Sign-Speak API HTTP %s: %s" % (code, msg))
    return data


def transcribe_clip(clip_bytes, env=None, http_post=None, mime_type="video/webm",
                    poll_seconds=180, sleep=time.sleep):
    """Kirim klip signing -> teks Inggris via Sign-Speak IRIS 5.

    http_post diinjeksi untuk tes (tanda tangan lama: url, data, headers -> dict).
    Jalur nyata: POST translations (base64 inline) lalu poll sampai selesai.
    """
    env = os.environ if env is None else env
    st = config_status(env)
    if not st["ready"]:
        raise AdapterNotConfigured(
            "Sign-Speak API belum terkonfigurasi (key_set=%s). Set "
            "SIGN_SPEAK_API_KEY via env dari portal client.sign-speak.com."
            % st["key_set"])
    if not clip_bytes:
        raise ValueError("klip kosong")
    url = (env.get("SIGN_SPEAK_API_URL") or DEFAULT_URL).strip()
    key = env["SIGN_SPEAK_API_KEY"].strip()
    model = (env.get("SIGN_SPEAK_MODEL") or DEFAULT_MODEL).strip()

    if http_post is not None:  # jalur tes
        resp = http_post(url, clip_bytes, {"Authorization": "Bearer " + key})
        text = (resp or {}).get("text") if isinstance(resp, dict) else None
        if not text:
            raise RuntimeError("Respons API tanpa field teks — tampilkan error, jangan mengarang.")
        return {"text": text, "source": "sign-speak-api", "model": model}

    payload = {"model": model,
               "input": {"data": base64.b64encode(clip_bytes).decode(), "mime_type": mime_type},
               "response_format": "json"}
    resp = _curl_json("POST", url, key, payload)
    deadline = time.time() + poll_seconds
    while resp.get("status") in ("queued", "in_progress"):
        tid = resp.get("id")
        if not tid:
            raise RuntimeError("Respons queued tanpa id — tidak bisa poll.")
        if time.time() > deadline:
            raise RuntimeError("Timeout menunggu transkrip Sign-Speak (id %s)." % tid)
        sleep(3)
        resp = _curl_json("GET", url.rstrip("/") + "/" + tid, key)
    if resp.get("status") == "failed":
        msg = ((resp.get("error") or {}).get("message")) or "tanpa pesan"
        raise RuntimeError("Sign-Speak gagal: " + str(msg)[:200])
    text = resp.get("text")
    if not text:
        raise RuntimeError("Respons API tanpa field teks — tampilkan error, jangan mengarang.")
    return {"text": text, "source": "sign-speak-api",
            "model": resp.get("model") or model, "id": resp.get("id")}
