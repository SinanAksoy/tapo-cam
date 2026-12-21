# Tapo C260 local monitor

Rev 2.2 is a browser dashboard for a Tapo C260 on your local network. It uses ONVIF for camera controls and an FFmpeg helper for video and JPEG capture. The same source supports macOS, Linux and Windows x64. Use Python 3.10 or newer and a current Chrome, Edge or Firefox browser.

## Setup

Enable RTSP and ONVIF on the C260 and create a camera account. Extract the entire project into a writable folder or clone the repo. Run commands from that folder.

### Windows 10 or 11 (x64)

1. Install [Python for Windows](https://www.python.org/downloads/windows/) with the Python launcher or add Python to PATH.
2. Install [MSYS2](https://www.msys2.org/) at its default location. In **MSYS2 UCRT64** run `pacman -Syu`. If prompted, reopen UCRT64 and repeat the update. Install the matching compiler and libraries with

   ```sh
   pacman -S --needed mingw-w64-ucrt-x86_64-gcc mingw-w64-ucrt-x86_64-ffmpeg
   ```

3. In Windows Command Prompt run `Start.cmd --check`, then double-click **Start.cmd** to launch. For a custom MSYS2 location set `TAPO_UCRT64` to its ucrt64 folder first. The launcher adds its bin directory to PATH for this session.

### Linux

On Ubuntu 22.04+ or Debian 12+ install

```sh
sudo apt update
sudo apt install python3 build-essential pkg-config ffmpeg libavformat-dev libavcodec-dev libavutil-dev libswscale-dev
sh start.sh --check
sh start.sh
```

For other distributions install equivalent development packages. The browser runs on the same computer as the server.

### macOS

Install Apple Command Line Tools with `xcode-select --install` if needed. With Homebrew installed, run

```sh
brew install python ffmpeg
sh Start.command --check
sh Start.command
```

## First launch

The optional `--check` builds the helper and tests generated video and JPEG data without a camera. The launcher builds the helper on every launch. Enter the camera address, username and password in Terminal. The password prompt hides your input. You can also set `TAPO_IP` and `TAPO_USER` in the environment. For unattended use the backend accepts `TAPO_PASSWORD` from the environment. Keep secrets out of shell history and Git.

Open http://127.0.0.1:8260 in Chrome if the browser does not open automatically. Keep the terminal open. Press Ctrl+C to stop. Only run one instance at a time.

## Controls

- Flip horizontal mirrors left and right. Flip vertical swaps top and bottom. Use both for a 180° rotation. The toggles also work in fullscreen and persist in this browser across tabs and reloads. Press each active button again to reset it. They leave the downloaded JPEG, camera settings and physical movement directions unchanged.

- Video starts at 720p (stream2, up to 15 fps). Choose 4K for stream1 at up to 6 fps. Both use local JPEG conversion without audio. Use the fullscreen button or Reconnect as needed.
- Capture still opens stream8 and displays its 640 × 360 JPEG. The Still image tab retains the latest capture until you reload or close the page. Save JPEG downloads a copy. The still can differ from the live frame when you clicked.
- Frame time is derived from RTCP sender reports and presentation timestamps, displayed in your browser's time zone. Milliseconds indicate display precision. Clock drift and buffering can affect the apparent delay. The app waits for camera timing without substituting computer receipt time.
- Arrow buttons request relative steps. Use current copies measured X/Y into the absolute target. Both axes range from −1 to +1. Degree calibration is unavailable.
- Read camera refreshes image settings. Apply image sends brightness, saturation, contrast and sharpness together. Moves and settings affect the physical camera and can persist after closing the app.

## Privacy and compatibility

Use a trusted computer and LAN. The local HTTP server listens on loopback and has no user login. Other local processes can access it. The helper receives its authenticated RTSP URL through a pipe. Camera traffic uses RTSP on port 554 and HTTP on port 2020. Do not expose these services to the internet.

The profile and video source tokens are specific to the tested C260. Open [the capability report](Tapo-C260.html) locally in a browser for the tested ONVIF operations and stream paths.
