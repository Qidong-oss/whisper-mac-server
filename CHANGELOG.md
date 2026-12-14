# Changelog

## v0.1.0 — 2026-12-14

Initial open-source release, packaged from a setup that has been running
daily for Chinese subtitle production.

- `bin/whisper-mac` unified CLI: `install`, `start`, `stop`, `status`,
  `doctor`, `uninstall-autostart`.
- `install` checks macOS/Apple Silicon and prerequisites (Homebrew fills in
  `cmake`/`ffmpeg`), clones and builds whisper.cpp with Metal, downloads
  ggml-large-v3-turbo (~1.6 GB) from HuggingFace with an hf-mirror.com
  fallback, generates a per-user launchd autostart plist, starts the
  service, and self-tests the endpoint.
- OpenAI-compatible `POST /v1/audio/transcriptions` via
  `--inference-path`; `verbose_json` returns timestamped segments for
  subtitle pipelines.
- Defaults to binding `127.0.0.1` (whisper-server has no authentication);
  LAN/Tailscale use is opt-in via `WHISPER_MAC_HOST=0.0.0.0`.
- Examples: curl, Python, and a standard-library segments→SRT converter.
- Chinese and English READMEs, including the no-auth security warning and
  the m4a-must-be-converted caveat (no `--convert` under launchd).
