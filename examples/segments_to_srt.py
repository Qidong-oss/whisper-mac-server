#!/usr/bin/env python3
"""Convert whisper verbose_json segments to SRT subtitles.

Usage:
    # from a saved response file
    python3 examples/segments_to_srt.py response.json > subtitles.srt

    # piped straight from curl
    curl -s http://127.0.0.1:8080/v1/audio/transcriptions \
      -F file=@talk.mp3 -F model=whisper-1 -F language=zh \
      -F response_format=verbose_json \
      | python3 examples/segments_to_srt.py > subtitles.srt

Standard library only — no pip install needed.
"""
import json
import sys


def format_timestamp(seconds: float) -> str:
    if seconds < 0:
        seconds = 0.0
    total_ms = int(round(seconds * 1000))
    hours, rem = divmod(total_ms, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def segments_to_srt(data: dict) -> str:
    segments = data.get("segments") or []
    if not segments:
        # Fall back to a single cue covering the whole transcript.
        text = (data.get("text") or "").strip()
        if not text:
            return ""
        duration = float(data.get("duration") or 0)
        segments = [{"start": 0, "end": duration, "text": text}]

    blocks = []
    index = 1
    for seg in segments:
        text = (seg.get("text") or "").strip()
        if not text:
            continue
        start = float(seg.get("start") or 0)
        end = float(seg.get("end") or 0)
        if end <= start:
            end = start + 0.5
        blocks.append(
            f"{index}\n"
            f"{format_timestamp(start)} --> {format_timestamp(end)}\n"
            f"{text}\n"
        )
        index += 1
    return "\n".join(blocks)


def main(argv: list) -> int:
    if len(argv) > 1 and argv[1] not in ("-", "--help", "-h"):
        with open(argv[1], encoding="utf-8") as f:
            raw = f.read()
    elif len(argv) > 1:
        print(__doc__.strip())
        return 0
    else:
        raw = sys.stdin.read()

    if not raw.strip():
        print("error: no JSON input (pass a file or pipe curl output)", file=sys.stderr)
        return 1
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        print(f"error: input is not valid JSON: {exc}", file=sys.stderr)
        return 1

    sys.stdout.write(segments_to_srt(data))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
