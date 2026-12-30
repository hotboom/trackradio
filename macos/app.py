# SPDX-License-Identifier: GPL-2.0-or-later
"""Native macOS frontend. The recommendation engine lives in ../radio.py."""
import sys
import threading
from pathlib import Path

if not getattr(sys, "frozen", False):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import objc
import AppKit as AK
from Foundation import NSObject, NSURL, NSData, NSTimer
from PyObjCTools import AppHelper

from i18n import tr

from radio import Problem, build, artwork, progress_count, radio_phrase, is_radio_phrase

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
        self.count = None
        self.progressValue = 0
        self.phraseNumber = 0
        self.phrase = radio_phrase()
        self.window = AK.NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            ((0, 0), (900, 228)),
            AK.NSWindowStyleMaskTitled | AK.NSWindowStyleMaskClosable |
            AK.NSWindowStyleMaskMiniaturizable,
            AK.NSBackingStoreBuffered, False,
        )
        self.window.setTitle_("TrackRadio")
        self.window.setAppearance_(AK.NSAppearance.appearanceNamed_(AK.NSAppearanceNameDarkAqua))
        self.window.setBackgroundColor_(AK.NSColor.colorWithCalibratedRed_green_blue_alpha_(.082, .11, .15, 1))
        self.window.setReleasedWhenClosed_(False)
        self.window.center()
        content = self.window.contentView()
        self.cover = AK.NSImageView.alloc().initWithFrame_(((30, 55), (124, 124)))
        self.cover.setWantsLayer_(True)
        self.cover.layer().setCornerRadius_(22)
        self.cover.layer().setMasksToBounds_(True)
        self.cover.layer().setBackgroundColor_(AK.NSColor.colorWithCalibratedRed_green_blue_alpha_(.26, .19, .36, 1).CGColor())
        self.cover.setImage_(AK.NSImage.imageWithSystemSymbolName_accessibilityDescription_("music.note", tr('Обложка трека')))
        self.cover.setContentTintColor_(AK.NSColor.systemOrangeColor())
        self.cover.setImageScaling_(AK.NSImageScaleAxesIndependently)
        content.addSubview_(self.cover)
        divider = AK.NSView.alloc().initWithFrame_(((180, 59), (1, 116)))
        divider.setWantsLayer_(True)
        divider.layer().setBackgroundColor_(AK.NSColor.darkGrayColor().CGColor())
        content.addSubview_(divider)
        self.heading = AK.NSTextField.labelWithString_(tr('Создать радио из трека'))
        self.heading.setFont_(AK.NSFont.boldSystemFontOfSize_(25))
        self.heading.setFrame_(((208, 145), (660, 36)))
        self.heading.setLineBreakMode_(AK.NSLineBreakByTruncatingTail)
        content.addSubview_(self.heading)
        self.detail = AK.NSTextField.wrappingLabelWithString_(
            tr('Выберите MP3, FLAC, M4A или AAC, в том числе на подключённом NAS.')
        )
        self.detail.setFont_(AK.NSFont.systemFontOfSize_(19))
        self.detail.setTextColor_(AK.NSColor.secondaryLabelColor())
        self.detail.setFrame_(((208, 91), (655, 46)))
        content.addSubview_(self.detail)
        self.progress = AK.NSView.alloc().initWithFrame_(((208, 63), (580, 12)))
        self.progress.setWantsLayer_(True)
        self.progress.layer().setCornerRadius_(6)
        self.progress.layer().setMasksToBounds_(True)
        self.progress.layer().setBackgroundColor_(AK.NSColor.colorWithCalibratedRed_green_blue_alpha_(.24, .27, .31, 1).CGColor())
        content.addSubview_(self.progress)
        self.progressFill = AK.NSView.alloc().initWithFrame_(((0, 0), (0, 12)))
        self.progressFill.setWantsLayer_(True)
        self.progressFill.layer().setCornerRadius_(6)
        self.progressFill.layer().setBackgroundColor_(AK.NSColor.systemOrangeColor().CGColor())
        self.progress.addSubview_(self.progressFill)
        self.percent = AK.NSTextField.labelWithString_("")
        self.percent.setFont_(AK.NSFont.systemFontOfSize_(20))
        self.percent.setTextColor_(AK.NSColor.secondaryLabelColor())
        self.percent.setFrame_(((806, 54), (68, 30)))
        content.addSubview_(self.percent)
        self.choose = AK.NSButton.buttonWithTitle_target_action_(
            tr('Выбрать трек…'), self, "chooseTrack:"
        )
        self.choose.setFrame_(((704, 12), (166, 32)))
        content.addSubview_(self.choose)
        self.phraseTimer = NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
            3.2, self, "rotatePhrase:", None, True
        )

    def rotatePhrase_(self, timer):
        if self.busy and (self.count is not None or is_radio_phrase(self.detail.stringValue())):
            self.showPhrase(radio_phrase(self.phrase))
            suffix = "   ·   " + tr("{count} из 50", count=self.count) if self.count is not None else ""
            self.detail.setStringValue_(self.phrase + suffix)

    @objc.python_method
    def showPhrase(self, phrase):
        self.phraseNumber += 1
        self.phrase = phrase
        if self.phraseNumber >= 2:
            self.progressValue = max(self.progressValue, 50)
        self.updateProgress()

    @objc.python_method
    def updateProgress(self):
        self.progressFill.setFrameSize_((580 * self.progressValue / 100, 12))
        self.percent.setStringValue_(f"{self.progressValue} %" if self.progressValue or self.count is not None else "")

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
        alert.addButtonWithTitle_(tr('Открыть') if confirm else "OK")
        if confirm:
            alert.addButtonWithTitle_(tr('Отмена'))
        return alert.runModal() == AK.NSAlertFirstButtonReturn

    @objc.python_method
    def startPaths(self, paths):
        self.showWindow()
        if self.busy:
            self.alert(tr('Подборка уже собирается. Дождитесь завершения.'))
            return
        if len(paths) != 1:
            self.alert(tr('Выберите один аудиофайл для создания радио.'))
            return
        path = Path(paths[0])
        if path.suffix.lower() not in EXTENSIONS:
            self.alert(tr('Поддерживаются MP3, FLAC, M4A и AAC.'))
            return
        self.busy = True
        self.count = None
        self.progressValue = 0
        self.phraseNumber = 0
        self.phrase = radio_phrase()
        self.progressFill.setFrameSize_((0, 12))
        self.percent.setStringValue_("")
        data = artwork(path)
        image = AK.NSImage.alloc().initWithData_(NSData.dataWithBytes_length_(data, len(data))) if data else None
        self.cover.setImage_(image or AK.NSImage.imageWithSystemSymbolName_accessibilityDescription_("music.note", tr('Обложка трека')))
        self.cover.setContentTintColor_(None if image else AK.NSColor.systemOrangeColor())
        self.choose.setEnabled_(False)
        self.setStatus(tr('Читаю теги трека…'), path.name)
        threading.Thread(target=self.worker, args=(path,), daemon=True).start()

    @objc.python_method
    def setStatus(self, heading, detail):
        previous_count = self.count
        self.count = progress_count(heading)
        self.heading.setStringValue_(detail)
        if is_radio_phrase(heading):
            if heading != self.detail.stringValue():
                self.showPhrase(heading)
        if self.count is not None:
            if previous_count is None:
                self.showPhrase(radio_phrase(self.phrase))
            self.progressValue = max(self.progressValue, self.count * 2)
        self.detail.setStringValue_(heading if self.count is None else self.phrase + "   ·   " + tr("{count} из 50", count=self.count))
        self.updateProgress()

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
                tr('Не удалось получить подборку. Проверьте доступ к music.youtube.com и повторите попытку.\n\n') + type(exc).__name__,
            )
        else:
            AppHelper.callAfter(self.finish, url, count, None)

    @objc.python_method
    def finish(self, url, count, error):
        self.busy = False
        self.choose.setEnabled_(True)
        self.showWindow()
        if error:
            self.heading.setStringValue_(tr('Не удалось собрать радио'))
            self.detail.setStringValue_(tr('Выберите другой трек или повторите попытку.'))
            self.alert(error)
            return
        self.heading.setStringValue_(tr('Радио готово'))
        self.detail.setStringValue_(tr("Собрано треков: {count}.", count=count))
        if count < 50 and not self.alert(
            tr("Получено {count} из 50 треков. Открыть эту подборку?", count=count), confirm=True
        ):
            return
        if not AK.NSWorkspace.sharedWorkspace().openURL_(NSURL.URLWithString_(url)):
            self.alert(tr('Не удалось открыть ссылку. Проверьте браузер по умолчанию.'))


def main():
    app = AK.NSApplication.sharedApplication()
    app.setActivationPolicy_(AK.NSApplicationActivationPolicyRegular)
    from i18n import saved_language, set_language, LANGUAGE
    if saved_language() is None and '--smoke-test' not in sys.argv:
        alert = AK.NSAlert.alloc().init()
        alert.setMessageText_("Track Radio — Language / Язык")
        alert.setInformativeText_("Choose your language. / Выберите язык.")
        languages = ('ru', 'en') if LANGUAGE == 'ru' else ('en', 'ru')
        for language in languages:
            alert.addButtonWithTitle_('Русский' if language == 'ru' else 'English')
        app.activateIgnoringOtherApps_(True)
        selected = alert.runModal() - AK.NSAlertFirstButtonReturn
        try:
            set_language(languages[selected], persist=True)
        except OSError:
            error = AK.NSAlert.alloc().init()
            error.setMessageText_("Cannot save language / Не удалось сохранить язык")
            error.setInformativeText_("Check access to ~/Library/Application Support/TrackRadio.")
            error.runModal()
            return
    delegate = TrackRadioDelegate.alloc().init()
    delegate.setup()
    app.setDelegate_(delegate)
    AK.NSRegisterServicesProvider(delegate, "TrackRadio")
    AK.NSUpdateDynamicServices()
    menu = AK.NSMenu.alloc().init()
    item = AK.NSMenuItem.alloc().init()
    menu.addItem_(item)
    submenu = AK.NSMenu.alloc().initWithTitle_("Track Radio")
    submenu.addItemWithTitle_action_keyEquivalent_(tr('Завершить Track Radio'), "terminate:", "q")
    menu.setSubmenu_forItem_(submenu, item)
    app.setMainMenu_(menu)
    if "--smoke-test" in sys.argv:
        delegate.window.close()
        return
    AppHelper.runEventLoop()


if __name__ == "__main__":
    main()
