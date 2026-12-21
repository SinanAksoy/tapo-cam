# Tapo C260 local monitor

Rev 2.4 runs on Windows x64, Linux and macOS. Install **uv** once. It manages Python 3.12 and the pinned PyAV wheel with FFmpeg libraries. No separate Python, MSYS2, pacman, compiler or FFmpeg installation is required.

## Windows quick start

1. Open PowerShell and run `winget install --id astral-sh.uv -e`.
2. [Download the ZIP](https://github.com/SinanAksoy/tapo-cam/archive/refs/heads/main.zip) and **Extract All** into a writable folder. If you already cloned the repo, use `git pull --ff-only` instead.
3. Double-click **Start.cmd** inside the extracted folder. If Windows cannot find uv, reopen your terminal or sign out and back in.

## macOS and Linux

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) with your preferred installer. On macOS you can use `brew install uv`. Download and extract the same ZIP or clone this repository. Double-click **Start.command** on macOS or run `sh start.sh` from the project directory on Linux.

## First launch

You can also start the app on any supported platform from the project folder with

```sh
uv run camera.py
```

The initial setup needs internet access to obtain any missing runtime files. Later launches reuse the local .venv. If upgrading from 2.2, old bridge executables are unused. On machines without a compatible prebuilt PyAV wheel, installation stops instead of trying to compile FFmpeg.

Enable RTSP and ONVIF on your C260 and set up a camera account. Enter the camera IPv4 address, username and password in the terminal. Password input is hidden. Optional environment variables are `TAPO_IP`, `TAPO_USER` and `TAPO_PASSWORD`. Keep secrets out of Git and shell history.

Open http://127.0.0.1:8260 if the browser does not open automatically. Keep the terminal open and press Ctrl+C to stop. Run only one instance.

### Check without a camera

Run `uv run --locked camera.py --check` or add `--check` to your launcher. A temporary loopback RTSP server sends generated H.264, H.265 and JPEG frames with a known RTCP clock. The check exercises video decoding, sampling, timestamp mapping, still repair and pixel variation. It does not access your camera.

## Slow VPN connections

Choose **VPN** in the Video tab for the C260's continuous 640 × 360 JPEG stream (stream8, approximately one frame per second). This uses the camera's smaller feed instead of discarding 720p frames after they cross the network. No camera settings change. The browser remembers your explicit selection. Select 720p or 4K again for smoother motion.

The player retries after interruptions. Two consecutive short failures or sustained growth in RTCP-derived lag step playback down from 4K to 720p and then VPN. The player keeps the newest waiting frame locally. A paused image is marked during reconnect. If the link cannot carry even stream8 continuously, use Capture still for individual images. The camera's own encoding rate and VPN throughput limit what the player can recover.

## Controls

- Flip horizontal mirrors left and right. Flip vertical swaps top and bottom. Use both for a 180° rotation. The toggles also work in fullscreen and persist in this browser across tabs and reloads. Press each active button again to reset it. They leave the downloaded JPEG, camera settings and physical movement directions unchanged.

- Video defaults to 720p (stream2, up to 15 fps). Choose 4K for stream1 at up to 6 fps. Both use local JPEG conversion without audio. Use the fullscreen button or Reconnect as needed.
- Capture still opens stream8 and displays its 640 × 360 JPEG. The Still image tab retains the latest capture until you reload or close the page. Save JPEG downloads a copy. The still can differ from the live frame when you clicked.
- Frame time is derived from RTCP sender reports and presentation timestamps, displayed in your browser's time zone. Milliseconds indicate display precision. Clock drift and buffering can affect the apparent delay. The app waits for camera timing without substituting computer receipt time.
- Arrow buttons request relative steps. Use current copies measured X/Y into the absolute target. Both axes range from −1 to +1. Degree calibration is unavailable.
- Read camera refreshes image settings. Apply image sends brightness, saturation, contrast and sharpness together. Moves and settings affect the physical camera and can persist after closing the app.

## Privacy and compatibility

Use a trusted computer and LAN. The local HTTP server listens on loopback and has no user login. Other local processes can access it. The helper receives its authenticated RTSP URL through a pipe. Camera traffic uses RTSP on port 554 and HTTP on port 2020. Do not expose these services to the internet.

The profile and video source tokens are specific to the tested C260. Open [the capability report](Tapo-C260.html) locally in a browser for the tested ONVIF operations and stream paths.
