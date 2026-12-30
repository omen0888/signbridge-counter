# SignBridge Counter

A shop-counter kiosk for Deaf customers, built for the Sign-Speak IRIS 5 Hackathon.

The customer signs to the camera, the Sign-Speak API (IRIS 5) turns ASL into
English text that staff can read instantly, and staff reply with one-tap spoken
phrases. Every confirmed item lands on a visible order board, so both sides see
the same order. No interpreter, no typing back and forth, no shouting across
the counter — just a normal transaction.

## How Sign-Speak is integrated

The kiosk records a short signing clip in the browser (MediaRecorder) and posts
it to a small local server, which calls
`POST https://api.sign-speak.com/v1/sign/translations` with model
`iris.5.glance` and the clip as base64 inline input. The secret API key is held
server-side in the `SIGN_SPEAK_API_KEY` environment variable and never reaches
the browser. The server polls `GET /v1/sign/translations/{id}` until the
translation completes, then shows the returned English text to staff and adds
it to the order board on confirmation; staff replies use browser speech
synthesis.

The adapter is **fail-closed**: if the API is not configured or returns no
text, the UI shows an honest error and never fabricates a transcript.

## Run it

Requires Python 3 and `curl`. No dependencies to install.

```bash
export SIGN_SPEAK_API_KEY="your-secret-key-from-client.sign-speak.com"
python3 server.py
# open http://localhost:8765
```

Without the key the kiosk still loads, but transcription returns an honest
"not configured" error instead of a made-up transcript.

## Tests

```bash
python3 -m unittest -v
# 6 tests: fail-closed without key, empty clip rejected, response without
# text rejected, success path with injected transport, default docs
# endpoint, env model override.
```

## Files

- `index.html` — kiosk UI (camera, transcript, spoken staff replies, order board)
- `server.py` — stdlib local server; forwards clips, keeps the key server-side
- `adapter.py` — Sign-Speak API adapter (fail-closed)
- `test_adapter.py` — adapter unit tests

Built with AI assistance (Muse).
