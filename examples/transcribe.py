#!/usr/bin/env python3
"""Transcribe one audio file via a local whisper-mac server.

Change only SERVER and AUDIO below, then run:
    pip install requests
    python3 examples/transcribe.py

SERVER options:
  - same machine:        http://127.0.0.1:8080
  - same Wi-Fi:          http://<mac-lan-ip>:8080   (on the Mac: ipconfig getifaddr en0)
  - Tailscale:           http://<mac-tailscale-ip>:8080   (on the Mac: tailscale ip -4)

Audio: send wav or mp3. Convert m4a first:
    ffmpeg -i talk.m4a -ar 16000 -ac 1 talk.wav
"""
import sys

import requests

SERVER = "http://127.0.0.1:8080"
AUDIO = "talk.mp3"  # <-- change to your audio file path


def main() -> int:
    try:
        audio = open(AUDIO, "rb")
    except OSError as exc:
        print(f"cannot open audio file {AUDIO!r}: {exc}", file=sys.stderr)
        print("edit AUDIO at the top of this file to point at a real wav/mp3", file=sys.stderr)
        return 1

    with audio:
        response = requests.post(
            f"{SERVER}/v1/audio/transcriptions",
            files={"file": (AUDIO, audio)},
            data={
                "model": "whisper-1",
                "language": "zh",
                "response_format": "verbose_json",
            },
            timeout=600,
        )

    print("status:", response.status_code)
    response.raise_for_status()
    data = response.json()
    print("text:", data.get("text", "").strip())
    for seg in data.get("segments", []):
        start = float(seg.get("start") or 0)
        end = float(seg.get("end") or 0)
        print(f"[{start:.2f} --> {end:.2f}] {seg.get('text', '').strip()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
