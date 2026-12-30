# SPDX-License-Identifier: GPL-2.0-or-later
from pathlib import Path

root = Path(SPECPATH).parent
a = Analysis(
    [str(root / 'macos' / 'app.py')],
    pathex=[str(root)],
    binaries=[],
    datas=[(str(root / 'LICENSE'), 'licenses'),
           (str(root / 'macos' / 'en.lproj'), 'en.lproj'),
           (str(root / 'macos' / 'ru.lproj'), 'ru.lproj')],
    hiddenimports=['mutagen.mp3', 'mutagen.flac', 'mutagen.mp4', 'mutagen.aac'],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [], exclude_binaries=True, name='TrackRadio',
    console=False, argv_emulation=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name='TrackRadio')
app = BUNDLE(
    coll, name='Track Radio.app', bundle_identifier='io.github.hotboom.trackradio',
    version='1.0.3',
    info_plist={
        'NSPrincipalClass': 'NSApplication',
        'NSHighResolutionCapable': True,
        'CFBundleDisplayName': 'Track Radio',
        'CFBundleDevelopmentRegion': 'en',
        'CFBundleLocalizations': ['en', 'ru'],
        'CFBundleDocumentTypes': [{
            'CFBundleTypeName': 'Audio file',
            'CFBundleTypeRole': 'Viewer',
            'LSHandlerRank': 'Alternate',
            'LSItemContentTypes': ['public.mp3', 'org.xiph.flac', 'public.mpeg-4-audio', 'public.aac-audio'],
            'CFBundleTypeExtensions': ['mp3', 'flac', 'm4a', 'aac'],
        }],
        'NSServices': [{
            'NSMenuItem': {'default': 'Create radio from this track'},
            'NSMessage': 'createRadio',
            'NSPortName': 'TrackRadio',
            'NSSendTypes': ['NSFilenamesPboardType', 'public.file-url'],
        }],
    },
)
