"""Compile the RTSP helper with the native toolchain. No Python packages needed."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
WINDOWS = os.name == "nt"
BINARY = ROOT / ("bridge.exe" if WINDOWS else "bridge")
LIBS = ["avformat", "avcodec", "avutil", "swscale"]


def build():
    os.chdir(ROOT)
    flags = ["-l" + name for name in LIBS]
    if WINDOWS:
        prefix = Path(os.getenv("TAPO_UCRT64", r"C:\msys64\ucrt64"))
        os.environ["PATH"] = str(prefix / "bin") + os.pathsep + os.environ["PATH"]
        compiler = str(prefix / "bin" / "gcc.exe")
        if not Path(compiler).exists():
            raise SystemExit("Install MSYS2 UCRT64 GCC and FFmpeg as described in README.md.")
    elif sys.platform == "darwin":
        compiler = "cc"
        prefix = Path(subprocess.check_output(["brew", "--prefix", "ffmpeg"], text=True).strip())
        flags[:0] = ["-I" + str(prefix / "include"), "-L" + str(prefix / "lib")]
    else:
        compiler = "cc"
        import shlex
        flags = shlex.split(subprocess.check_output(
            ["pkg-config", "--cflags", "--libs", *("lib" + lib for lib in LIBS)], text=True))
    if not shutil.which(compiler):
        raise SystemExit("Missing C compiler. See README.md.")
    # Rebuild on launch so a copied folder never reuses a different OS's binary.
    subprocess.run([compiler, "-O2", "-std=c11", "bridge.c", "-o", BINARY.name, *flags], check=True)


if __name__ == "__main__":
    build()
    if "--check" in sys.argv:
        subprocess.run([sys.executable, "smoke.py"], check=True)
    else:
        import runpy
        runpy.run_path(str(ROOT / "camera.py"), run_name="__main__")
