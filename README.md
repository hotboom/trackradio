# Track Radio

**English** | [Русский](README.ru.md)

**Download for macOS:** [Apple Silicon (ARM64)](https://github.com/hotboom/trackradio/releases/download/v1.0.3/TrackRadio-1.0.3-macos-arm64.zip) | [Intel (x86_64)](https://github.com/hotboom/trackradio/releases/download/v1.0.3/TrackRadio-1.0.3-macos-x86_64.zip).
Extract the ZIP and move `Track Radio.app` to Applications. See the [macOS installation and Finder integration instructions](macos/README.md).

**Create a radio mix from a local track using the Windows x64 context menu.**

Right-click an MP3, FLAC, M4A or AAC file and choose **Create radio from this track**. Track Radio finds the song on YouTube Music and opens a temporary YouTube playlist in your default browser with up to 50 tracks, including the selected song.

On Windows 11, you may need to select **Show more options** to find the command.

![Track Radio command in the Windows context menu (English labels)](docs/images/context-menu.en.png)

## Installation

Run `TrackRadio-1.0.3-x64.exe` from Releases if a build has been published, or build it using the instructions below. The installer includes Python and dependencies. It installs for the current user in `%LOCALAPPDATA%\Programs\TrackRadio`. To uninstall, open **Apps & features** and select Track Radio.

## Application language

Choose **English** or **Русский** in the installer. Your choice is saved for the application and File Explorer context menu. The application does not ask for a language when it starts. Run the installer again to change it. Humorous status messages are chosen randomly from the selected language's list; the English list contains translations of the Russian phrases. When running from source without installation, the system language is used: Russian for Russian systems, English otherwise.

## How it works

1. Mutagen reads the artist, title and duration. If tags are missing, use a filename such as `01. Artist — Title.m4a`.
2. [ytmusicapi](https://github.com/sigma67/ytmusicapi) searches for the track. The application compares titles, artists and available duration data.
3. The application requests a radio mix, removes duplicate IDs and opens a YouTube URL listing the tracks. If it finds 2–49 tracks, it asks whether to open the shorter mix.

Only a search query derived from tags or the filename is sent to YouTube Music. The audio file stays on your computer. The application does not request a password or subscription, or save the playlist to your account. Your browser uses its own YouTube session.

Access to YouTube Music and YouTube is required. The application uses an unofficial API and the undocumented `watch_videos` URL format, which may change. Matching the exact recording and the availability of every track are not guaranteed. The rest of your music collection is not scanned.

## Building the installer

You need Python 3.12 with pip, [NSIS 3](https://nsis.sourceforge.io/) with `makensis` on PATH, and internet access. Run from the project root in PowerShell:

```powershell
py -3.12 package.py
```

If NSIS is installed in its default directory, add it to PATH for the current terminal:

```powershell
$env:Path += ";C:\Program Files (x86)\NSIS"
```

On Linux with Python 3.12 and NSIS, run `python3.12 package.py`. Both produce `dist/TrackRadio-1.0.3-x64.exe`, without a digital signature.

`package.py` downloads Windows Embedded Python 3.12.10 from python.org, verifies its SHA-256, installs Windows dependencies from `requirements.txt` in a temporary directory, and calls `build.py`. That script generates an uninstall file list and runs NSIS with `setup.nsi`. The embedded Python archive is cached beside the script and excluded from Git.

## Development and tests

Run from the project root in PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe radio.py "D:\Music\Artist - Title.mp3"
```

Replace the last path with your own file. Tests run offline using mocked YouTube Music responses. For manual installer testing on Windows, check both installation languages, the context menu for all four extensions, browser launch and uninstallation.

## Support

If you find Track Radio useful, consider supporting its development via PayPal.
In PayPal, send your contribution to **`huntedbox+ppge@gmail.com`**, or scan the QR code below with your phone.

<details>
<summary>PayPal QR code</summary>

<img src="docs/images/paypal-qr.png" alt="PayPal QR code for supporting Track Radio" width="250">

</details>

Stars, bug reports, and contributions are also appreciated!

## License

Track Radio is licensed under [GPL-2.0-or-later](LICENSE). Dependencies have their own licenses. This project is not affiliated with Google or YouTube.
