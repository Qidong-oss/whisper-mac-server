# whisper-mac-server

在 Apple Silicon Mac 上本地跑 Whisper 转写服务：whisper.cpp + large-v3-turbo 模型走 Metal GPU，对外提供 OpenAI 兼容的 `POST /v1/audio/transcriptions` 接口，登录自动启动。

[English README](README.en.md)

## 为什么本地跑

- **快**：M1 Pro 实测 38 秒中文音频约 4.8 秒转完，走的是 Metal GPU。faster-whisper 在 Mac 上只能跑 CPU（CTranslate2 没有 Metal 后端），所以 Mac 上用 whisper.cpp。
- **免费、无额度**：模型下到本地后，调用多少次都不花钱，也不用 API key。
- **隐私**：音频不出这台 Mac，适合会议录音、口播素材、访谈等不想上传云端的内容。
- **接口兼容 OpenAI**：现有调用 OpenAI 转写接口的代码，把 base URL 换成本地地址就能用；`verbose_json` 返回带起止时间的 segments，可直接喂字幕流水线（Remotion、剪辑脚本等）。

## 快速开始

要求：Apple Silicon Mac（M1 及以后）、已装 Xcode Command Line Tools（`xcode-select --install`）和 Homebrew。安装脚本会自动补齐缺失的 `cmake` / `ffmpeg` 等工具。

```bash
git clone https://github.com/Qidong-oss/whisper-mac-server.git whisper-mac-server
cd whisper-mac-server
chmod +x bin/whisper-mac
./bin/whisper-mac install
```

一条 `install` 会做完：检查环境 → 克隆并编译 whisper.cpp → 下载 large-v3-turbo 模型（约 1.6 GB，先试 HuggingFace，失败自动切 hf-mirror.com）→ 生成 launchd 开机自启配置 → 启动服务并自测。

装完验证一下：

```bash
curl http://127.0.0.1:8080/v1/audio/transcriptions \
  -F file=@talk.mp3 \
  -F model=whisper-1 \
  -F language=zh \
  -F response_format=verbose_json
```

返回 JSON，里面有全文 `text` 和分段 `segments`（每段含 `start` / `end` 秒数和 `text`），就通了。

> 音频请发 wav 或 mp3。m4a 先转一下：`ffmpeg -i talk.m4a -ar 16000 -ac 1 talk.wav`

## 管理命令

```bash
./bin/whisper-mac status               # 看服务有没有在跑、端口有没有监听
./bin/whisper-mac stop                 # 停掉这一次（开机自启还在，下次登录会自动起）
./bin/whisper-mac start                # 重新启动
./bin/whisper-mac doctor               # 环境与安装自检，逐项给出修复提示
./bin/whisper-mac uninstall-autostart  # 彻底关掉开机自启（模型和文件保留）
```

日志在 `~/Library/Logs/whisper-mac-server.log`。

可选环境变量（在 `install` 前设置）：

| 变量 | 默认 | 说明 |
| --- | --- | --- |
| `WHISPER_CPP_DIR` | `~/whisper.cpp` | whisper.cpp 源码与模型位置 |
| `WHISPER_MAC_HOST` | `127.0.0.1` | 监听地址；局域网调用改 `0.0.0.0`，先看下面的安全提醒 |
| `WHISPER_MAC_PORT` | `8080` | 端口 |
| `WHISPER_MAC_MODEL` | `ggml-large-v3-turbo.bin` | 模型文件名，如量化版 `ggml-large-v3-turbo-q5_0.bin`（约 574 MB，更快更小） |

## 用法示例

`examples/` 目录里有三个可直接改的例子：

- `examples/curl.sh` — curl 调用，`bash examples/curl.sh talk.mp3`
- `examples/transcribe.py` — Python 调用，只改顶部的 `SERVER` 和 `AUDIO` 两个值
- `examples/segments_to_srt.py` — 把 `verbose_json` 的 segments 转成 SRT 字幕（纯标准库）：

```bash
curl -s http://127.0.0.1:8080/v1/audio/transcriptions \
  -F file=@talk.mp3 -F model=whisper-1 -F language=zh \
  -F response_format=verbose_json \
  | python3 examples/segments_to_srt.py > subtitles.srt
```

## 局域网 / Tailscale 调用

默认只监听 `127.0.0.1`，只有本机能调。想让同一 Wi-Fi 的另一台机器、或通过 Tailscale 异地调用，先在安装时放开监听地址：

```bash
WHISPER_MAC_HOST=0.0.0.0 ./bin/whisper-mac install
```

然后查这台 Mac 的地址：局域网 IP 用 `ipconfig getifaddr en0`，Tailscale IP 用 `tailscale ip -4`。另一台机器把 `SERVER` 换成 `http://<那个IP>:8080` 即可。注意 Mac 睡眠时服务不可用；长期当转写服务器用的话，在系统设置里关掉自动睡眠。

## ⚠️ 安全提醒

**whisper-server 没有任何鉴权。** 谁能连上这个端口，谁就能免费使用你的转写服务、占用你的 GPU。

- 默认 `127.0.0.1` 是安全的，只有本机能访问。
- 改 `0.0.0.0` 前确认你在可信的局域网或 Tailscale 网络里。
- **永远不要把端口映射 / 转发到公网**，也不要在有公网 IP 的机器上裸奔监听。

## 常见问题

- **服务起不来 / 端口被占**：`lsof -i:8080` 看是不是已经跑了一个实例；`./bin/whisper-mac doctor` 逐项排查。
- **第一次转写慢**：Metal 首次编译内核要几秒，之后就快了。
- **中文同音字错误**：Whisper 偶有同音字误识别（如「侧睡」听成「测睡」），做字幕时建议人工过一遍。
- **想换更小更快的模型**：下载量化版后重装：`WHISPER_MAC_MODEL=ggml-large-v3-turbo-q5_0.bin ./bin/whisper-mac install`。

## 原理说明

安装脚本有几个刻意的选择，都是踩过坑后定下来的：

- launchd 配置里**不加 `--convert`**：wav/mp3 由 whisper-server 原生解码，而 `--convert` 依赖 ffmpeg，launchd 的 PATH 里没有 Homebrew 路径时会直接失败。所以 m4a 需要调用方先转码。
- **不用 caffeinate 包装** launchd 进程，直接跑 whisper-server 本体。
- plist 里的路径按当前用户动态生成，不写死任何用户名。
- 编译时固定 SDKROOT 并补 C++ 头文件路径，绕开部分 Command Line Tools 安装下 clang 头文件路径为空的问题。

## 许可证

MIT，见 [LICENSE](LICENSE)。whisper.cpp 与 Whisper 模型权重各自遵循其上游许可证。
