#!/bin/zsh
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
if ! command -v ffmpeg >/dev/null; then
 echo "Install FFmpeg with brew install ffmpeg"
 exit 1
fi
set -e
if [[ ! -x ./bridge || bridge.c -nt bridge ]]; then
 cc -O2 -I"$(brew --prefix)"/include -L"$(brew --prefix)"/lib bridge.c -lavformat -lavcodec -lavutil -lswscale -o bridge
fi
exec python3 camera.py
