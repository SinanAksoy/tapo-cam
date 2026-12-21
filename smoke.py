"""Exercise all three paths with a local RTSP camera and a known RTCP clock."""
import io
import os
import re
import socket
import struct
import subprocess
import sys
import threading
import time
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch
import av

with patch.dict(os.environ, TAPO_IP="192.0.2.1", TAPO_USER="fixture", TAPO_PASSWORD="offline"):
    import camera

EPOCH = 1700000000


def payloads(mode):
    frame = av.VideoFrame(320, 176, "yuv420p")
    for i, plane in enumerate(frame.planes):
        row = (bytes([30, 210]) if i == 0 else bytes([128, 128]))
        plane.update((row[:1] * (plane.line_size // 2) +
                      row[1:] * (plane.line_size // 2)) * plane.height)
    codec = {"1": "libx265", "2": "libx264", "8": "mjpeg"}[mode]
    enc = av.CodecContext.create(codec, "w")
    enc.width, enc.height = frame.width, frame.height
    enc.time_base = Fraction(1, 30)
    enc.pix_fmt = "yuvj420p" if mode == "8" else "yuv420p"
    if mode != "8":
        enc.options = {"preset": "ultrafast", "tune": "zerolatency"}
        if mode == "1":
            enc.options["x265-params"] = "log-level=error:pools=none:repeat-headers=1"
    frame.pts = 0
    encoded = b"".join(bytes(p) for p in enc.encode(frame) + enc.encode(None))
    if mode == "8":
        # Reproduce the C260's complete JPEG within RTP/JPEG framing.
        return [bytes([0, 0, 0, 0, 1, 70, 40, 22]) + encoded]
    return [part for part in re.split(b"\x00\x00\x00?\x01", encoded) if part]


def serve(listener, mode, packets, pause=False):
    with listener.accept()[0] as client:
        client.settimeout(8)
        req = client.makefile("rb")
        url = "rtsp://127.0.0.1:%s/test" % listener.getsockname()[1]
        pt = 26 if mode == "8" else 96
        name = {"1": "H265", "2": "H264", "8": "JPEG"}[mode]
        while True:
            line = req.readline()
            if not line:
                return
            method = line.split()[0].decode()
            headers = {}
            while (line := req.readline().strip()):
                k, v = line.decode().split(":", 1)
                headers[k.lower()] = v.strip()
            msg = f"RTSP/1.0 200 OK\r\nCSeq: {headers['cseq']}\r\n"
            body = ""
            if method == "OPTIONS":
                msg += "Public: OPTIONS, DESCRIBE, SETUP, PLAY, TEARDOWN\r\n"
            if method == "DESCRIBE":
                msg += f"Content-Type: application/sdp\r\nContent-Base: {url}/\r\n"
                body = ("v=0\r\no=- 1 1 IN IP4 127.0.0.1\r\ns=Test\r\nt=0 0\r\n"
                        f"m=video 0 RTP/AVP {pt}\r\na=rtpmap:{pt} {name}/90000\r\n"
                        "a=control:track1\r\n")
            if method == "SETUP":
                msg += "Transport: RTP/AVP/TCP;unicast;interleaved=0-1\r\n"
            if method in ("SETUP", "PLAY"):
                msg += "Session: 123456\r\n"
            client.sendall((msg + f"Content-Length: {len(body)}\r\n\r\n" + body).encode())
            if method == "PLAY":
                break

        def send(channel, data):
            client.sendall(struct.pack("!BBH", 36, channel, len(data)) + data)

        seq = 0
        try:
            for i in range(40):
                if pause and i == 24:
                    time.sleep(6)
                if i == 2:
                    send(1, struct.pack("!BBHIIIIII", 128, 200, 6, 123,
                                        EPOCH + 2208988800, 1 << 31, 0, seq, 0))
                for j, data in enumerate(packets):
                    seq += 1
                    marker = 128 if j == len(packets)-1 else 0
                    send(0, struct.pack("!BBHII", 128, pt | marker, seq, i*3000, 123) + data)
                time.sleep(.01)
        except OSError:
            return


def test(mode, vpn=False):
    packets = payloads(mode)
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        thread = threading.Thread(target=serve, args=(listener, mode, packets, vpn), daemon=True)
        thread.start()
        url = "rtsp://127.0.0.1:%s/test" % listener.getsockname()[1]
        result = subprocess.run([sys.executable, str(Path(__file__).with_name("reader.py")), "vpn" if vpn else mode],
                                input=(url+"\n").encode(), stdout=subprocess.PIPE, timeout=18, check=True)
        thread.join(2)
    result.stdout = io.BytesIO(result.stdout)
    samples = list(camera.frames(result))
    assert len(samples) >= {"1": 5, "2": 12, "8": 1}[mode], (mode, len(samples))
    times = [s for _, s in samples if s]
    assert abs(times[0] - (EPOCH*1000000 + 533333)) <= 2, times
    assert times and all(0 <= t - EPOCH*1000000 - 500000 < 1400000 for t in times), times
    if vpn:
        assert len(samples) == 40 and len(times) >= 37
        assert all(camera.unwrap_still(jpeg)==packets[0][8:] for jpeg,_ in samples)
    if mode != "8":
        assert len(times)>2 and abs(times[2]-times[1]-1000000/(6 if mode=="1" else 15))<2, times
    jpeg = camera.unwrap_still(samples[0][0])
    if mode == "8":
        assert jpeg == packets[0][8:]
    dec = av.CodecContext.create("mjpeg", "r")
    frame, = dec.decode(av.Packet(jpeg))
    assert (frame.width, frame.height) == (320, 176)
    pixels = bytes(frame.planes[0])
    assert abs(pixels[40]-pixels[280]) > 120
    print("Stream", "VPN" if vpn else mode, "passed", len(samples), "frames, RTCP", times[0])


if __name__ == "__main__":
    for stream in "218":
        test(stream)
    test("8", vpn=True)
