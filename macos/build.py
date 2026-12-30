# SPDX-License-Identifier: GPL-2.0-or-later
"""Build on macOS; package the .app for GitHub Releases without publishing it."""
import platform
import subprocess
import sys
from pathlib import Path


def main():
    if sys.platform != 'darwin':
        raise SystemExit('Сборка .app требует macOS. Запустите этот скрипт на Mac.')
    root = Path(__file__).resolve().parent
    dist = root / 'dist'
    subprocess.run([
        sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean',
        '--distpath', str(dist), '--workpath', str(root / 'build'),
        str(root / 'TrackRadio.spec'),
    ], cwd=root, check=True)
    app = dist / 'Track Radio.app'
    subprocess.run(['/usr/bin/codesign', '--verify', '--deep', '--strict', str(app)], check=True)
    archive = dist / f'TrackRadio-1.0.3-macos-{platform.machine()}.zip'
    subprocess.run([
        '/usr/bin/ditto', '-c', '-k', '--sequesterRsrc', '--keepParent',
        str(app), str(archive),
    ], check=True)
    print(f'Готово: {archive}')


if __name__ == '__main__':
    main()
