# VisoMaster Fusion

VisoMaster Fusion is a desktop application for AI-powered face swapping, enhancement, and editing on images, videos, and live webcam feeds. It combines a polished graphical workflow with advanced model controls, batch processing, VR180 support, and GPU-accelerated inference.

The project builds on the original VisoMaster work by **@argenspin** and **@Alucard24**, plus major contributions from the wider community.

> [!IMPORTANT]
> **NEW — LSFG button in the video player.** One click starts Lossless Scaling and toggles its Frame Generation / scaling hotkey, so you can upscale and multiply frame rates straight from the player. See [What's New: LSFG Button](#-whats-new-lsfg-lossless-scaling-button) and the [integration guide](./docs/lossless_scaling_integration.md).
>
> **NEW — Live window capture.** Any open window on your desktop can become a live source in the target list, with three capture modes including an occlusion-proof one. See [Live Window Capture](#-live-window-capture) and the [capture guide](./docs/window_capture.md).

---

<img src=".github/screenshot_2.png" height="auto"/>

*All faces shown in the screenshot are synthetic demo images used for illustration.*

> [!CAUTION]
> VisoMaster Fusion is only distributed through this repository.<br>
> Do not download or pay for VisoMaster / VisoMaster Fusion from third-party websites.<br>
> Sites like `visomaster.com` and `visomaster.org` are not affiliated with the maintainers.

## 🆕 What's New: LSFG (Lossless Scaling) Button

A new **LSFG** button sits in the video playback controls. It is a companion integration, not a replacement: VisoMaster Fusion never reimplements the LSFG engine — frame generation and scaling stay inside Lossless Scaling.

**What it does**

- Launches Lossless Scaling automatically if it is not already running.
- Sends the global Scale hotkey you configured (default `F8`, also supports `Ctrl+F8`, `Shift+F8`, `Alt+F8`).
- Brings VisoMaster back to the foreground afterwards and asks the Lossless Scaling window to minimize to tray.
- Click again to send the same hotkey, which normally toggles scaling / frame generation off.

**How to set it up**

1. Install Lossless Scaling and assign its global **Scale** hotkey.
2. Optional: enable **Minimize to tray** inside Lossless Scaling to keep it out of the taskbar.
3. In VisoMaster Fusion, open **Settings → Video Playback Settings** and set *Lossless Scaling folder / executable* (a folder such as `C:\Lossless Scaling` works, or the full path to `LosslessScaling.exe`). Leave it empty to try automatic Steam discovery.
4. Set *Lossless Scaling hotkey* to exactly the same shortcut as in Lossless Scaling (default `F8`).

Both settings are stored in Windows settings, so they survive restarts and are not tied to a workspace.

**Notes**

- Windows only.
- Use windowed or borderless-fullscreen mode in VisoMaster Fusion: Lossless Scaling's standard capture workflow does not support exclusive fullscreen.

## 🖥️ Live Window Capture

Instead of a file or a webcam, you can feed VisoMaster Fusion with **any window already open** on your desktop — a game, a player, a browser, another app. It behaves like a webcam source: pick the window card, start processing, and the frames come live from that window.

**How to use it**

1. Open the window you want to capture.
2. Tick the **Window Capture** filter in the target videos panel. Every visible, titled window is listed with a thumbnail — no duplication if the list already contains them.
3. Select the window card and start processing, exactly like a webcam source.

**Capture modes** — set in **Settings → Webcam and Virtualcam Settings → Window Capture Mode**:

| Mode | Behaviour |
| --- | --- |
| **Auto** (default) | Fast screen grab while the window is unobstructed, true window capture the moment something is drawn on top. |
| **Fast** | Always grabs the screen region. Fastest, but anything overlapping the window leaks into the frame. |
| **Window** | Always renders the window itself (PrintWindow), independent of what covers it. Falls back to the screen region for GPU-rendered windows that come back black. |

**Notes**

- Windows only, and it needs no extra dependency: window enumeration and capture use the Win32 API through `ctypes`.
- Cloaked windows (other virtual desktops), tool windows, untitled windows and windows smaller than 120×80 are skipped.
- The source follows the window: resizing it changes the captured frame size.

## 🔗 Quick Links

- [Quick Start Guide](./docs/quickstart.md)
- [User Manual](./docs/user_manual.md)
- [Join Discord](https://discord.gg/5rx4SQuDbp)

## 🚀 Quick Start

Run it from a source checkout with your own Python environment:

```sh
git clone https://github.com/VisoMasterFusion/VisoMaster-Fusion
cd VisoMaster-Fusion
uv venv --python 3.12
.venv\Scripts\activate
uv pip install -r requirements_cu13.txt
python download_models.py
```

Then start the app with `Start.bat` on Windows. Full details are in [Installation](#-installation).

## 🎛️ Feature Highlights

### 🧑 Face Swapping & Editing

- Multiple swapper models, including Inswapper128, InStyleSwapper variants, SimSwap, GhostFace, CSCS, and DeepFaceLive DFM models.
- Multi-face workflows with source face cards, saved embeddings, similarity thresholding, and optional ByteTrack tracking.
- Face likeness, keypoint replacement, face adjustment, expression editing, and pose/expression controls.
- Image, video, webcam, live window capture, and virtual camera workflows.

### 🎨 Masks, Restoration & Enhancement

- Occlusion, XSeg, text, face parser, border, profile-angle, and mouth-focused mask controls.
- Face restorers, a second restorer pass, auto restore blending, GFPGAN-1024 support, and frame enhancers.
- ReF-LDM Denoiser with single-step and DDIM modes at multiple pipeline points.
- AutoColor, ending color transfer, texture transfer, differencing, MPEG artifact simulation, Restore Eyes, Restore Mouth, and Mouth Fit & Align.

### 🎬 Video, Jobs & Output

- LSFG button in the player: launches Lossless Scaling and toggles its Frame Generation / scaling hotkey with one click.

- Timeline markers for saving per-frame settings and record start/end segments.
- Issue scanning and dropped-frame review tools for checking render-sensitive frames before output.
- Job Manager for saving workspaces, loading jobs, and running batches unattended.
- Output controls for images, videos, multi-segment renders, audio handling, quality settings, and FFmpeg options.

### 🛠️ Runtime & Maintenance

- Providers include CUDA, TensorRT, TensorRT-Engine, and CPU, with TensorRT as the default.
- Built-in themes include True-Dark, OLED-Black, Windows11-Dark, Dark, Dark-Blue, Light, Solarized, Dracula, Nord, Gruvbox, and Monokai.

## 💻 System Requirements

- **Operating system:** Windows 10 or Windows 11, 64-bit
- **GPU:** Nvidia GPU recommended (CUDA 13.2 / PyTorch 2.15 requires Compute Capability `>= 7.5` — GTX 16-series / RTX 20-series or newer; older Pascal cards such as GTX 1060/1080 must use CPU mode)
- **VRAM:** 6 GB minimum for basic use; 8-12 GB or more recommended for heavier workflows
- **Driver:** Nvidia driver `>=595` recommended (`>=580` minimum) for CUDA 13.2 support
- **Internet:** Required on first run to download dependencies and models
- **Disk space:** 20-30 GB free space recommended

The app can run on CPU, but AI processing is much slower. A Python 3.12 environment managed by yourself (conda or uv) is the supported setup.

## 📦 Installation

**1. Clone the repository**

```sh
git clone https://github.com/VisoMasterFusion/VisoMaster-Fusion
cd VisoMaster-Fusion
```

Most users should use the `main` branch. The `dev` branch contains newer or in-progress changes.

**2. Create and activate a Python environment**

Using Anaconda:

```sh
conda create -n visomaster python=3.12 -y
conda activate visomaster
pip install uv
```

Using uv directly:

```sh
uv venv --python 3.12
.venv\Scripts\activate
```

**3. Install requirements**

```sh
uv pip install -r requirements_cu13.txt
```

**4. Download required models**

```sh
python download_models.py
```

Large ONNX external-data files may be distributed as multipart ZIP archives on
their release pages. `download_models.py` downloads each ZIP part, reconstructs a
temporary ZIP with Python's standard-library `zipfile` module, extracts the
model sidecar into `model_assets`, and verifies the final SHA256 hash.

**5. Install FFmpeg**

On Windows, either:

- Run: `winget install -e --id Gyan.FFmpeg --version 9.1`
- Or download https://github.com/GyanD/codexffmpeg/releases/download/9.1/ffmpeg-9.1-essentials_build.zip, unzip it, and add `\<unzipped ffmpeg path>\bin` to your Windows `PATH`

**6. Run the application**

Open `Start.bat` on Windows, or activate your environment in a terminal inside the `VisoMaster-Fusion` directory and run:

```sh
python main.py
```

To update an existing checkout:

```sh
git pull
uv pip install -r requirements_cu13.txt
python download_models.py
```

## 📖 More Documentation

- For a practical first-run guide, see [Quick Start Guide](./docs/quickstart.md).
- For detailed workflows, settings, and feature coverage, see [User Manual](./docs/user_manual.md).

## 🧪 Development

Please use pre-commit before `git add` and commit, and fix any issues it reports.

Future releases use PR label-based versioning based on Semantic Versioning.

```sh
uv pip install pre-commit
pre-commit run --all-files
```

### ✅ Unit Tests

The project has a test suite covering core pipeline logic such as VR math, face masks, face detectors, serialization, job validation, recording, scan tools, and widget logic. Tests run without a GPU and without Qt installed.

**Setup**

```sh
uv venv --python 3.12 .venv-test
.venv-test\Scripts\activate
uv pip install torch torchvision --index-url https://download.pytorch.org/whl/cu132
uv pip install numpy scipy scikit-image opencv-python pillow pytest pytest-mock
```

If you already have a `.venv` with the full `requirements_cu13.txt` installed, you can run tests directly in it.

**Run tests**

```sh
python -m pytest                     # run the full suite
python -m pytest tests/unit/         # unit tests only
python -m pytest tests/integration/  # integration tests only
python -m pytest -k "vr"             # filter by keyword
python -m pytest -v                  # verbose output
python -m pytest -vv                 # show each test
```

## 🩺 Troubleshooting

- If you see CUDA or provider errors, update your Nvidia driver and restart the app.
- If models are missing, run `python download_models.py`.

### Recording recovery on Windows

After an abnormal exit, the Windows watchdog can restart the app up to 1,000 times per launch
and resume an active recording or Job Manager batch. Completed jobs are skipped.

**Use Fragmented MP4 for Recording** is off by default in **Video Recording Settings**.
Turn it on to use fragmented MP4 checkpoints for video recordings and Job Manager tasks,
with or without an output FPS limit. Recovery resumes after the last complete
fragment. Selected ranges keep their boundaries, and audio is added at export.
Saved jobs use the current switch setting when you start them.
With the switch off, recording uses its standard path and interrupted jobs
restart from their original starting frame.

Recovery uses the FFmpeg encoder path and requires FFmpeg and FFprobe on PATH.
Keep the source and workspace files unchanged during recording and recovery.
Recovery metadata is stored in `temp_files/recording_recovery`. Video work files
stay in the existing `temp_files/default` and `temp_files/segments` folders.

## 🙌 Credits

This project was made possible by the combined efforts of **[@argenspin](https://github.com/argenspin)** and **[@Alucard24](https://github.com/alucard24)**, with support from many other members of the Discord community.

VisoMaster-Fusion would not be possible without the incredible work of:

- **Job Manager Mod**: Axel (https://github.com/axel-devs/VisoMaster-Job-Manager)
- **Experimental Mod**: Hans (https://github.com/asdf31jsa/VisoMaster-Experimental)
- **VR180/Ref-ldm Mod**: Glat0s (https://github.com/Glat0s/VisoMaster/tree/dev-vr180)
- **Many Optimizations**: Nyny (https://github.com/Elricfae/VisoMaster---Modded)

## 🤖 AI-Assisted Changes

Parts of this branch were edited with the help of an AI assistant (**Qwen 35B**), notably the LSFG button integration and the live window capture work. The code was then reviewed, launched and tested by hand before being committed.

## ⚠️ Disclaimer

**VisoMaster** is a hobby project that we are making available to the community as a thank you to all of the contributors ahead of us. We've copied the disclaimer from Swap-Mukham here since it is well-written and applies 100% to this repo.

We would like to emphasize that our swapping software is intended for responsible and ethical use only. We must stress that users are solely responsible for their actions when using our software.

Intended Usage: This software is designed to assist users in creating realistic and entertaining content, such as movies, visual effects, virtual reality experiences, and other creative applications. We encourage users to explore these possibilities within the boundaries of legality, ethical considerations, and respect for others' privacy.

Ethical Guidelines: Users are expected to adhere to a set of ethical guidelines when using our software. These guidelines include, but are not limited to:

Not creating or sharing content that could harm, defame, or harass individuals. Obtaining proper consent and permissions from individuals featured in the content before using their likeness. Avoiding the use of this technology for deceptive purposes, including misinformation or malicious intent. Respecting and abiding by applicable laws, regulations, and copyright restrictions.

Privacy and Consent: Users are responsible for ensuring that they have the necessary permissions and consents from individuals whose likeness they intend to use in their creations. We strongly discourage the creation of content without explicit consent, particularly if it involves non-consensual or private content. It is essential to respect the privacy and dignity of all individuals involved.

Legal Considerations: Users must understand and comply with all relevant local, regional, and international laws pertaining to this technology. This includes laws related to privacy, defamation, intellectual property rights, and other relevant legislation. Users should consult legal professionals if they have any doubts regarding the legal implications of their creations.

Liability and Responsibility: We, as the creators and providers of the deep fake software, cannot be held responsible for the actions or consequences resulting from the usage of our software. Users assume full liability and responsibility for any misuse, unintended effects, or abusive behavior associated with the content they create.

By using this software, users acknowledge that they have read, understood, and agreed to abide by the above guidelines and disclaimers. We strongly encourage users to approach this technology with caution, integrity, and respect for the well-being and rights of others.

Remember, technology should be used to empower and inspire, not to harm or deceive. Let's strive for ethical and responsible use of deep fake technology for the betterment of society.
