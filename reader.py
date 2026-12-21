"""Isolated PyAV camera reader. URL comes from stdin, never command-line args."""
from fractions import Fraction
import sys
import time

import av


def stamp(origin, sample):
    if origin is None or sample.pts is None or sample.time_base is None:
        return 0
    return origin + round(sample.pts * sample.time_base * 1_000_000)


def jpeg_encoder(frame, fps):
    enc = av.CodecContext.create("mjpeg", "w")
    enc.width, enc.height = frame.width, frame.height
    enc.pix_fmt = "yuvj420p"
    enc.time_base = Fraction(1, fps)
    enc.thread_count = 3
    enc.thread_type = "SLICE"
    enc.qmin = enc.qmax = 5
    enc.open()
    return enc


def decoded_frames(source, stream):
    for packet in source.demux(stream):
        try:
            yield from packet.decode()
        except av.error.InvalidDataError:
            # A damaged packet need not take down an otherwise usable session.
            continue


def read(url, mode):
    fps = 6 if mode == "1" else 15
    options = {"rtsp_transport": "tcp", "allowed_media_types": "video",
               "analyzeduration": "250000", "probesize": "500000"}
    start = time.monotonic()
    with av.open(url, options=options, timeout=(25, 18)) as source:
        stream = source.streams.video[0]
        if mode == "vpn":
            # Keep one stream8 session open. Each JPEG is independently decodable.
            for packet in source.demux(stream):
                if packet.size:
                    yield bytes(packet), stamp(source.start_time_realtime, packet)
            return
        if mode == "8":
            for packet in source.demux(stream):
                if packet.size and (source.start_time_realtime is not None or
                                    time.monotonic() - start >= 5.5):
                    yield bytes(packet), stamp(source.start_time_realtime, packet)
                    return
            return

        stream.codec_context.thread_count = 3
        encoder = None
        due = None
        index = 0
        for frame in decoded_frames(source, stream):
            # Sample by presentation time, keeping the selected frame's original PTS.
            if frame.pts is not None and frame.time_base is not None:
                us = round(frame.pts * frame.time_base * 1_000_000)
                if due is None or abs(us - due) > 1_000_000:
                    due = us
                if us < due:
                    continue
                due += 1_000_000 // fps
            timestamp = stamp(source.start_time_realtime, frame)
            if encoder is None or (encoder.width, encoder.height) != (frame.width, frame.height):
                encoder = jpeg_encoder(frame, fps)
            converted = frame.reformat(format="yuvj420p")
            converted.pts = index
            converted.time_base = encoder.time_base
            index += 1
            # MJPEG with slice threads returns exactly one packet per input.
            packet, = encoder.encode(converted)
            yield bytes(packet), timestamp


if __name__ == "__main__":
    av.logging.set_level(av.logging.PANIC)
    try:
        for data, timestamp in read(sys.stdin.readline().strip(), sys.argv[1]):
            out = sys.stdout.buffer
            out.write(f"{len(data)} {timestamp}\n".encode())
            out.write(data)
            out.flush()
    except BrokenPipeError:
        pass
    except Exception as exc:
        # Exceptions from libav can include a URL with credentials.
        sys.exit("Camera stream error: " + type(exc).__name__)
