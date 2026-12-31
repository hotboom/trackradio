# Track Radio for macOS

**English** | [Русский](README.ru.md)

A native Cocoa window and a **Services → Create radio from this track** command in Finder. Tag reading and recommendations use the shared `../radio.py` module. Audio files are not uploaded: only a search query derived from tags or the filename is sent to YouTube Music.

## Download

Download version 1.0.3: [Apple Silicon (ARM64)](https://github.com/hotboom/trackradio/releases/download/v1.0.3/TrackRadio-1.0.3-macos-arm64.zip) | [Intel (x86_64)](https://github.com/hotboom/trackradio/releases/download/v1.0.3/TrackRadio-1.0.3-macos-x86_64.zip).

Python and dependencies are included. Extract the ZIP and follow the installation instructions below.

## Building on a Mac

For an automated build, open **Actions → Build macOS → Run workflow** on GitHub. It also runs when macOS sources change on `main`. After a successful run, download the artifact for your architecture; it contains a ZIP with the `.app`. The workflow runs shared tests, checks Cocoa imports and performs an application smoke test. Manual Finder testing is still required.

You need Python 3.12. Run from the repository root:

```sh
python3.12 -m venv macos/.venv
macos/.venv/bin/python -m pip install -r macos/requirements.txt
macos/.venv/bin/python macos/build.py
```

The output is `macos/dist/Track Radio.app` and a ZIP for GitHub Releases. Python and dependencies are included. Building from Windows is not supported. Native Python on Apple Silicon produces `TrackRadio-1.0.3-macos-arm64.zip`; Intel produces `TrackRadio-1.0.3-macos-x86_64.zip`. Two architectures require two builds; the archive uses the architecture of the Python interpreter.

PyInstaller applies a local ad-hoc signature. This is not a Developer ID signature or Apple notarization. An archive downloaded from the internet may trigger a Gatekeeper warning. For public distribution, sign and notarize the application on a Mac with an Apple developer account, then recreate the ZIP. Do not disable Gatekeeper globally.

## Installation and use

1. Extract the ZIP and move `Track Radio.app` to `/Applications` or `~/Applications`.
2. Open it once and choose **English** or **Русский**.
3. In Finder, select one MP3, FLAC, M4A or AAC file, right-click, then choose **Services → Create radio from this track**.

If the command is missing, find it in System Settings under Keyboard → Keyboard Shortcuts → Services and enable it. The services list may update after signing in again. Automator and additional scripts are not required.

You can also use **Choose a track…**, drop a file on the application icon, or choose **Open With → Track Radio**. Files on a NAS are available after mounting the network volume in Finder. One file is processed at a time. Mixes with fewer than 50 tracks require confirmation. The application stays open when finished; quit with Cmd+Q.

## Application language

The first launch offers **English** or **Русский**. Your choice is saved in `~/Library/Application Support/TrackRadio/language.txt`; subsequent launches do not ask again. To choose again, close the application and remove that file. The Finder service name follows the macOS language. Humorous status messages are chosen randomly from the selected language's list; the English list contains translations of the Russian phrases.

## Verification

Run shared tests without network requests:

```sh
macos/.venv/bin/python -m unittest -v
```

Run the interface from source:

```sh
macos/.venv/bin/python macos/app.py
macos/.venv/bin/python macos/app.py "/Volumes/Music/Artist — Track.flac"
```

Before a release, test on a Mac: first launch from the ZIP, both languages and persistence, Finder services with the application open and closed, drag and drop, all four extensions, Cyrillic characters and spaces in paths, NAS access, network errors, relaunching and shorter-mix confirmation. The GUI, service and build have not yet been verified on real macOS.

To uninstall, quit and remove the `.app`. To remove the saved language as well, remove `~/Library/Application Support/TrackRadio/language.txt`. No separate services or system files are installed.

Service implementation reference: [PyObjC example](https://pyobjc.readthedocs.io/en/latest/examples/Cocoa/AppKit/SimpleService/index.html). Packaging reference: [PyInstaller for macOS](https://pyinstaller.org/en/stable/spec-files.html).
