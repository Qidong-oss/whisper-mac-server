# whisper-mac-server

A local Whisper transcription server for Apple Silicon Macs: whisper.cpp +
the large-v3-turbo model on the Metal GPU, exposed as an OpenAI-compatible
`POST /v1/audio/transcriptions` endpoint, starting automatically at login
via launchd.

[中文 README](README.md)

## Why local

- **Fast**: a 38-second Chinese clip transcribes in ~4.8s on an M1 Pro via
  Metal. (faster-whisper is CPU-only on Mac — CTranslate2 has no Metal
  backend — which is why this uses whisper.cpp.)
- **Free and unmetered**: after the one-time model download there is no API
  key and no per-call cost.
- **Private**: audio never leaves the Mac.
- **OpenAI-compatible**: point existing transcription code at the local base
  URL. `verbose_json` returns timestamped `segments`, ready for subtitle
  pipelines.

## Quickstart

Requires an Apple Silicon Mac, Xcode Command Line Tools
(`xcode-select --install`), and Homebrew. The installer fills in missing
tools (`cmake`, `ffmpeg`, ...) via Homebrew.

```bash
git clone https://github.com/Qidong-oss/whisper-mac-server.git whisper-mac-server
cd whisper-mac-server
chmod +x bin/whisper-mac
./bin/whisper-mac install
```

`install` checks the environment, clones and builds whisper.cpp, downloads
the large-v3-turbo model (~1.6 GB; HuggingFace first, hf-mirror.com as
fallback), writes the launchd autostart plist, starts the service, and
self-tests the endpoint.

Verify:

```bash
curl http://127.0.0.1:8080/v1/audio/transcriptions \
  -F file=@talk.mp3 \
  -F model=whisper-1 \
  -F language=zh \
  -F response_format=verbose_json
```

You should get JSON with the full `text` plus timestamped `segments`.

> Send wav or mp3. Convert m4a first:
> `ffmpeg -i talk.m4a -ar 16000 -ac 1 talk.wav`

## Managing the service

```bash
./bin/whisper-mac status               # loaded? listening?
./bin/whisper-mac stop                 # stop now (autostart remains)
./bin/whisper-mac start                # start again
./bin/whisper-mac doctor               # environment/install checks with fixes
./bin/whisper-mac uninstall-autostart  # remove autostart (keeps model/files)
```

Logs: `~/Library/Logs/whisper-mac-server.log`.

Optional environment variables (set before `install`):

| Variable | Default | Meaning |
| --- | --- | --- |
| `WHISPER_CPP_DIR` | `~/whisper.cpp` | whisper.cpp checkout + model location |
| `WHISPER_MAC_HOST` | `127.0.0.1` | bind address; `0.0.0.0` for LAN — read the security note first |
| `WHISPER_MAC_PORT` | `8080` | port |
| `WHISPER_MAC_MODEL` | `ggml-large-v3-turbo.bin` | model file, e.g. the quantized `ggml-large-v3-turbo-q5_0.bin` (~574 MB) |

## Examples

- `examples/curl.sh` — `bash examples/curl.sh talk.mp3`
- `examples/transcribe.py` — Python; change only `SERVER` and `AUDIO`
- `examples/segments_to_srt.py` — verbose_json segments → SRT subtitles
  (standard library only):

```bash
curl -s http://127.0.0.1:8080/v1/audio/transcriptions \
  -F file=@talk.mp3 -F model=whisper-1 -F language=zh \
  -F response_format=verbose_json \
  | python3 examples/segments_to_srt.py > subtitles.srt
```

## LAN / Tailscale access

By default the server binds `127.0.0.1` only. To call it from another
machine on the same Wi-Fi or over Tailscale, install with:

```bash
WHISPER_MAC_HOST=0.0.0.0 ./bin/whisper-mac install
```

Find the Mac's address with `ipconfig getifaddr en0` (LAN) or
`tailscale ip -4` (Tailscale), then use `http://<that-ip>:8080` as the
server URL from the other machine. The service is unavailable while the Mac
sleeps; disable auto-sleep if it acts as a standing transcription server.

## ⚠️ Security

**whisper-server has no authentication.** Anyone who can reach the port can
use your GPU for free.

- The default `127.0.0.1` bind is safe.
- Only bind `0.0.0.0` on a trusted LAN or Tailscale network.
- **Never forward the port to the public internet.**

## FAQ

- **Port already in use**: `lsof -i:8080` to see if an instance is already
  running; `./bin/whisper-mac doctor` walks through checks with fixes.
- **First transcription is slow**: Metal compiles kernels on first use.
- **Homophone errors**: Whisper occasionally mishears; proofread subtitles.
- **Smaller/faster model**:
  `WHISPER_MAC_MODEL=ggml-large-v3-turbo-q5_0.bin ./bin/whisper-mac install`

## Design notes

A few deliberate choices, each learned the hard way:

- **No `--convert`** in the launchd plist: wav/mp3 decode natively, and
  `--convert` needs ffmpeg, which launchd's PATH cannot find. Callers
  convert m4a themselves.
- **No caffeinate wrapper** around the launchd process.
- Plist paths are generated for the current user; no username is hardcoded.
- The build pins SDKROOT and the C++ include path, working around Command
  Line Tools installs where clang's header search path is empty.

## License

MIT, see [LICENSE](LICENSE). whisper.cpp and the Whisper model weights keep
their upstream licenses.
