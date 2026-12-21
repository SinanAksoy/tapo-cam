# Tapo C260 local monitor

Rev 2.1 is a browser dashboard for a Tapo C260 on your local network. It uses ONVIF for camera controls and an FFmpeg helper for video and JPEG capture. Tested on Apple Silicon macOS with Chrome and Homebrew FFmpeg 8. Linux is unverified.

## Run on macOS

Enable RTSP and ONVIF on the camera and set up a camera account. Have its IPv4 address and camera credentials ready. Install Apple Command Line Tools with `xcode-select --install` if needed. With Homebrew installed, run

```sh
brew install python ffmpeg
git clone https://github.com/SinanAksoy/tapo-cam.git
cd tapo-cam
./Start.command
```

The launcher builds the helper on first use. Enter the camera address, username and password in Terminal. The password prompt hides your input. You can also set `TAPO_IP` and `TAPO_USER` in the environment. For unattended use the backend accepts `TAPO_PASSWORD` from the environment. Keep secrets out of shell history and Git.

Open http://127.0.0.1:8260 in Chrome if the browser does not open automatically. Keep the terminal open. Press Ctrl+C to stop. Only run one instance at a time.

## Controls

- Video starts at 720p (stream2, up to 15 fps). Choose 4K for stream1 at up to 6 fps. Both use local JPEG conversion without audio. Use the fullscreen button or Reconnect as needed.
- Capture still opens stream8 and displays its 640 × 360 JPEG. The Still image tab retains the latest capture until you reload or close the page. Save JPEG downloads a copy. The still can differ from the live frame when you clicked.
- Frame time is derived from RTCP sender reports and presentation timestamps, displayed in your browser's time zone. Milliseconds indicate display precision. Clock drift and buffering can affect the apparent delay. The app waits for camera timing without substituting computer receipt time.
- Arrow buttons request relative steps. Use current copies measured X/Y into the absolute target. Both axes range from −1 to +1. Degree calibration is unavailable.
- Read camera refreshes image settings. Apply image sends brightness, saturation, contrast and sharpness together. Moves and settings affect the physical camera and can persist after closing the app.

## Privacy and compatibility

Use a trusted computer and LAN. The local HTTP server listens on loopback and has no user login. Other local processes can access it. The helper receives its authenticated RTSP URL through a pipe. Camera traffic uses RTSP on port 554 and HTTP on port 2020. Do not expose these services to the internet.

The profile and video source tokens are specific to the tested C260. Open [the capability report](Tapo-C260.html) locally in a browser for the tested ONVIF operations and stream paths.
