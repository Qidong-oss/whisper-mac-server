#!/bin/bash
# Transcribe one audio file with curl.
#
# Usage:
#   bash examples/curl.sh talk.mp3
#   SERVER=http://<mac-lan-or-tailscale-ip>:8080 bash examples/curl.sh talk.mp3
#
# Audio: send wav or mp3. Convert m4a first:
#   ffmpeg -i talk.m4a -ar 16000 -ac 1 talk.wav
set -euo pipefail

SERVER="${SERVER:-http://127.0.0.1:8080}"
AUDIO="${1:-talk.mp3}"
LANGUAGE="${LANGUAGE:-zh}"

if [ ! -f "$AUDIO" ]; then
  echo "audio file not found: $AUDIO" >&2
  echo "usage: bash examples/curl.sh <audio.wav|audio.mp3>" >&2
  exit 1
fi

# verbose_json returns the full text plus segments with start/end times,
# which is what subtitle pipelines need. Use response_format=json or text
# if you only want the transcript.
curl -sS "$SERVER/v1/audio/transcriptions" \
  -F file=@"$AUDIO" \
  -F model=whisper-1 \
  -F language="$LANGUAGE" \
  -F response_format=verbose_json
echo
