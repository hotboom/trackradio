"""Build the Track Radio Windows x64 installer with Python 3.12 and NSIS."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent
RUNTIME = "python-3.12.10-embed-amd64.zip"
SHA256 = "4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3"


def main():
    if not shutil.which("makensis"):
        raise SystemExit("Install NSIS 3 and add its directory to PATH.")
    archive = ROOT / RUNTIME
    if not archive.is_file():
        with urllib.request.urlopen("https://www.python.org/ftp/python/3.12.10/" + RUNTIME,
                                    timeout=90) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != SHA256:
            raise SystemExit("Unexpected Python download SHA-256.")
        archive.write_bytes(data)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA256:
        raise SystemExit("Invalid runtime archive: " + str(archive))
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        app = work / "app"
        with zipfile.ZipFile(archive) as runtime:
            runtime.extractall(app)
        (app / "python312._pth").write_bytes(b"python312.zip\r\n.\r\nlib\r\n")
        lib = app / "lib"
        subprocess.run([sys.executable, "-m", "pip", "install", "--no-compile",
                        "--target", str(lib), "--only-binary=:all:", "--platform",
                        "win_amd64", "--python-version", "312", "--implementation", "cp",
                        "--abi", "cp312", "-r", str(ROOT / "requirements.txt")], check=True)
        for folder in ("bin", "Scripts", "share"):
            if (lib / folder).is_dir():
                shutil.rmtree(lib / folder)
        for name in ("setup.nsi", "build.py"):
            shutil.copyfile(ROOT / name, work / name)
        for name in ("radio.py", "windows_ui.py", "i18n.py", "TrackRadio.ico", "build.py", "setup.nsi"):
            shutil.copyfile(ROOT / name, app / name)
        subprocess.run([sys.executable, "build.py"], cwd=work, check=True)
        installer, = work.glob("TrackRadio-*.exe")
        dist = ROOT / "dist"
        dist.mkdir(exist_ok=True)
        print(shutil.copy2(installer, dist))


if __name__ == "__main__":
    main()
