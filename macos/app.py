# SPDX-License-Identifier: GPL-2.0-or-later
"""Native macOS frontend. The recommendation engine lives in ../radio.py."""
import sys
import threading
from pathlib import Path

if not getattr(sys, "frozen", False):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import objc
import AppKit as AK
from Foundation import NSObject, NSURL
from PyObjCTools import AppHelper

from radio import Problem, build

EXTENSIONS = {".mp3", ".flac", ".m4a", ".aac"}


def service_selector(method):
    return objc.selector(method, signature=b"v@:@@o^@")


class TrackRadioDelegate(NSObject):
    def applicationDidFinishLaunching_(self, notification):
        self.showWindow()
        args = [arg for arg in sys.argv[1:] if not arg.startswith("-psn_")]
        if args and not self.busy:
            self.startPaths(args)

    @objc.python_method
    def setup(self):
        self.busy = False
        self.window = AK.NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            ((0, 0), (520, 200)),
            AK.NSWindowStyleMaskTitled | AK.NSWindowStyleMaskClosable |
            AK.NSWindowStyleMaskMiniaturizable,
            AK.NSBackingStoreBuffered, False,
        )
        self.window.setTitle_("Track Radio")
        self.window.setReleasedWhenClosed_(False)
        self.window.center()
        content = self.window.contentView()
        self.heading = AK.NSTextField.labelWithString_("Создать радио из трека")
        self.heading.setFont_(AK.NSFont.boldSystemFontOfSize_(19))
        self.heading.setFrame_(((24, 145), (472, 28)))
        content.addSubview_(self.heading)
        self.detail = AK.NSTextField.wrappingLabelWithString_(
            "Выберите MP3, FLAC, M4A или AAC, в том числе на подключённом NAS."
        )
        self.detail.setFrame_(((24, 88), (472, 48)))
        content.addSubview_(self.detail)
        self.progress = AK.NSProgressIndicator.alloc().initWithFrame_(((24, 65), (472, 12)))
        self.progress.setIndeterminate_(True)
        self.progress.setDisplayedWhenStopped_(False)
        content.addSubview_(self.progress)
        self.choose = AK.NSButton.buttonWithTitle_target_action_(
            "Выбрать трек…", self, "chooseTrack:"
        )
        self.choose.setFrame_(((330, 16), (166, 32)))
        content.addSubview_(self.choose)

    @objc.python_method
    def showWindow(self):
        self.window.makeKeyAndOrderFront_(None)
        AK.NSApplication.sharedApplication().activateIgnoringOtherApps_(True)

    def applicationShouldHandleReopen_hasVisibleWindows_(self, app, visible):
        self.showWindow()
        return True

    def application_openFiles_(self, app, filenames):
        self.startPaths(list(filenames))
        app.replyToOpenOrPrint_(AK.NSApplicationDelegateReplySuccess)

    @service_selector
    def createRadio_userData_error_(self, pasteboard, user_data, error):
        paths = pasteboard.propertyListForType_(AK.NSFilenamesPboardType)
        if not paths:
            urls = pasteboard.readObjectsForClasses_options_([NSURL], {}) or []
            paths = [url.path() for url in urls if url.isFileURL()]
        self.startPaths(list(paths or []))
        return None

    def chooseTrack_(self, sender):
        panel = AK.NSOpenPanel.openPanel()
        panel.setCanChooseDirectories_(False)
        panel.setAllowsMultipleSelection_(False)
        panel.setAllowedFileTypes_(sorted(ext[1:] for ext in EXTENSIONS))
        if panel.runModal() == AK.NSModalResponseOK:
            self.startPaths([panel.URL().path()])

    @objc.python_method
    def alert(self, message, confirm=False):
        alert = AK.NSAlert.alloc().init()
        alert.setMessageText_("Track Radio")
        alert.setInformativeText_(message)
        alert.addButtonWithTitle_("Открыть" if confirm else "OK")
        if confirm:
            alert.addButtonWithTitle_("Отмена")
        return alert.runModal() == AK.NSAlertFirstButtonReturn

    @objc.python_method
    def startPaths(self, paths):
        self.showWindow()
        if self.busy:
            self.alert("Подборка уже собирается. Дождитесь завершения.")
            return
        if len(paths) != 1:
            self.alert("Выберите один аудиофайл для создания радио.")
            return
        path = Path(paths[0])
        if path.suffix.lower() not in EXTENSIONS:
            self.alert("Поддерживаются MP3, FLAC, M4A и AAC.")
            return
        self.busy = True
        self.choose.setEnabled_(False)
        self.setStatus("Читаю теги трека…", path.name)
        self.progress.startAnimation_(None)
        threading.Thread(target=self.worker, args=(path,), daemon=True).start()

    @objc.python_method
    def setStatus(self, heading, detail):
        self.heading.setStringValue_(heading)
        self.detail.setStringValue_(detail)

    @objc.python_method
    def worker(self, path):
        def status(heading, detail):
            AppHelper.callAfter(self.setStatus, heading, detail)
        try:
            url, count = build(path, status)
        except Problem as exc:
            AppHelper.callAfter(self.finish, None, 0, str(exc))
        except Exception as exc:
            AppHelper.callAfter(
                self.finish, None, 0,
                "Не удалось получить подборку. Проверьте доступ к music.youtube.com "
                "и повторите попытку.\n\n" + type(exc).__name__,
            )
        else:
            AppHelper.callAfter(self.finish, url, count, None)

    @objc.python_method
    def finish(self, url, count, error):
        self.busy = False
        self.choose.setEnabled_(True)
        self.progress.stopAnimation_(None)
        self.showWindow()
        if error:
            self.setStatus("Не удалось собрать радио", "Выберите другой трек или повторите попытку.")
            self.alert(error)
            return
        self.setStatus("Радио готово", f"Собрано треков: {count}.")
        if count < 50 and not self.alert(
            f"Получено {count} из 50 треков. Открыть эту подборку?", confirm=True
        ):
            return
        if not AK.NSWorkspace.sharedWorkspace().openURL_(NSURL.URLWithString_(url)):
            self.alert("Не удалось открыть ссылку. Проверьте браузер по умолчанию.")


def main():
    app = AK.NSApplication.sharedApplication()
    app.setActivationPolicy_(AK.NSApplicationActivationPolicyRegular)
    delegate = TrackRadioDelegate.alloc().init()
    delegate.setup()
    app.setDelegate_(delegate)
    AK.NSRegisterServicesProvider(delegate, "TrackRadio")
    AK.NSUpdateDynamicServices()
    menu = AK.NSMenu.alloc().init()
    item = AK.NSMenuItem.alloc().init()
    menu.addItem_(item)
    submenu = AK.NSMenu.alloc().initWithTitle_("Track Radio")
    submenu.addItemWithTitle_action_keyEquivalent_("Завершить Track Radio", "terminate:", "q")
    menu.setSubmenu_forItem_(submenu, item)
    app.setMainMenu_(menu)
    if "--smoke-test" in sys.argv:
        delegate.window.close()
        return
    AppHelper.runEventLoop()


if __name__ == "__main__":
    main()
