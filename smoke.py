"""Offline bridge test. Uses generated data, no camera or login."""
import io
import os
import subprocess
import tempfile
from pathlib import Path
from unittest.mock import patch

from launch import BINARY

with patch.dict(os.environ, TAPO_IP='192.0.2.1', TAPO_USER='fixture', TAPO_PASSWORD='offline'):
    import camera


def ffmpeg(*args, data=None):
    return subprocess.run(['ffmpeg', '-v', 'error', *args], input=data,
                          capture_output=True, check=True, timeout=30).stdout


with tempfile.TemporaryDirectory() as temp:
    for mode in ('2', '1', '8'):
        still = mode == '8'
        name = 'frame.jpg' if still else 'clip.avi'
        options = ['-frames:v', '1', '-c:v', 'mjpeg'] if still else ['-t', '1', '-c:v', 'mpeg4']
        if not Path(temp, name).exists():
            ffmpeg('-f', 'lavfi', '-i', 'testsrc2=size=320x180:rate=30',
                   *options, str(Path(temp, name)))
        result = subprocess.run([str(BINARY), mode], cwd=temp, input=(name+'\n').encode(),
                                capture_output=True, timeout=20, check=True)
        result.stdout = io.BytesIO(result.stdout)
        samples = list(camera.frames(result))
        assert len(samples) in ({'2': range(13,17), '1': range(5,8), '8': [1]}[mode]), len(samples)
        assert all(jpeg.endswith(b'\xff\xd9') for jpeg, _ in samples)
        first = samples[0][0]
        if still:
            assert first == Path(temp, name).read_bytes()
            wrapped = b'\xff\xd8\xff\xda\x00\x02' + first + b'\xff\xd9'
            assert camera.unwrap_still(wrapped) == first
        pixels = ffmpeg('-f','mjpeg','-i','pipe:0','-pix_fmt','gray','-f','rawvideo','pipe:1',data=first)
        assert len(pixels)==320*180 and max(pixels)-min(pixels)>100
        print('Stream',mode, 'passed:',len(samples),'frames')
