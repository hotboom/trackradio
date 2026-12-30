# SPDX-License-Identifier: GPL-2.0-or-later
"""Dark, DPI-aware Win32 progress window. No extra runtime dependencies."""
import ctypes as c
from ctypes import wintypes as w
from pathlib import Path

from i18n import tr

from radio import artwork, progress_count, radio_phrase, is_radio_phrase

u, g = c.windll.user32, c.windll.gdi32
LRESULT = c.c_ssize_t
WNDPROC = c.WINFUNCTYPE(LRESULT, w.HWND, w.UINT, w.WPARAM, w.LPARAM)


class WNDCLASS(c.Structure):
    _fields_ = [('style', w.UINT), ('proc', WNDPROC), ('extra', c.c_int),
                ('window_extra', c.c_int), ('instance', w.HINSTANCE),
                ('icon', w.HICON), ('cursor', w.HANDLE), ('background', w.HBRUSH),
                ('menu', w.LPCWSTR), ('name', w.LPCWSTR)]


class PAINTSTRUCT(c.Structure):
    _fields_ = [('dc', w.HDC), ('erase', w.BOOL), ('rect', w.RECT),
                ('restore', w.BOOL), ('update', w.BOOL), ('reserved', c.c_byte * 32)]


def signature(dll, name, result, *args):
    fn = getattr(dll, name)
    fn.restype, fn.argtypes = result, list(args)
    return fn


signature(u, 'DefWindowProcW', LRESULT, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
signature(u, 'CreateWindowExW', w.HWND, w.DWORD, w.LPCWSTR, w.LPCWSTR,
          w.DWORD, c.c_int, c.c_int, c.c_int, c.c_int, w.HWND, w.HMENU,
          w.HINSTANCE, c.c_void_p)
signature(u, 'RegisterClassW', w.ATOM, c.POINTER(WNDCLASS))
signature(u, 'BeginPaint', w.HDC, w.HWND, c.POINTER(PAINTSTRUCT))
signature(u, 'EndPaint', w.BOOL, w.HWND, c.POINTER(PAINTSTRUCT))
signature(u, 'DrawTextW', c.c_int, w.HDC, w.LPCWSTR, c.c_int, c.POINTER(w.RECT), w.UINT)
signature(u, 'FillRect', c.c_int, w.HDC, c.POINTER(w.RECT), w.HBRUSH)
signature(u, 'LoadCursorW', w.HANDLE, w.HINSTANCE, c.c_void_p)
signature(u, 'LoadImageW', w.HANDLE, w.HINSTANCE, w.LPCWSTR, w.UINT, c.c_int, c.c_int, w.UINT)
signature(u, 'SetWindowRgn', c.c_int, w.HWND, w.HRGN, w.BOOL)
signature(u, 'SetTimer', c.c_size_t, w.HWND, c.c_size_t, w.UINT, c.c_void_p)
signature(u, 'SendMessageW', LRESULT, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
signature(u, 'InvalidateRect', w.BOOL, w.HWND, c.POINTER(w.RECT), w.BOOL)
signature(u, 'GetClientRect', w.BOOL, w.HWND, c.POINTER(w.RECT))
signature(u, 'IsZoomed', w.BOOL, w.HWND)
signature(u, 'ShowWindow', w.BOOL, w.HWND, c.c_int)
signature(u, 'DestroyWindow', w.BOOL, w.HWND)
signature(u, 'ReleaseCapture', w.BOOL)
signature(u, 'MessageBoxW', c.c_int, w.HWND, w.LPCWSTR, w.LPCWSTR, w.UINT)
signature(g, 'CreateSolidBrush', w.HBRUSH, w.DWORD)
signature(g, 'CreatePen', w.HANDLE, c.c_int, c.c_int, w.DWORD)
signature(g, 'CreateFontW', w.HANDLE, *([c.c_int] * 5), *([w.DWORD] * 8), w.LPCWSTR)
signature(g, 'SelectObject', w.HANDLE, w.HDC, w.HANDLE)
signature(g, 'DeleteObject', w.BOOL, w.HANDLE)
signature(g, 'CreateCompatibleDC', w.HDC, w.HDC)
signature(g, 'CreateCompatibleBitmap', w.HBITMAP, w.HDC, c.c_int, c.c_int)
signature(g, 'DeleteDC', w.BOOL, w.HDC)
signature(g, 'BitBlt', w.BOOL, w.HDC, c.c_int, c.c_int, c.c_int, c.c_int,
          w.HDC, c.c_int, c.c_int, w.DWORD)
signature(g, 'SetTextColor', w.DWORD, w.HDC, w.DWORD)
signature(g, 'SetBkMode', c.c_int, w.HDC, c.c_int)
signature(g, 'RoundRect', w.BOOL, w.HDC, *([c.c_int] * 6))
signature(g, 'CreateRoundRectRgn', w.HRGN, *([c.c_int] * 6))
signature(g, 'SelectClipRgn', c.c_int, w.HDC, w.HRGN)
signature(g, 'Polygon', w.BOOL, w.HDC, c.POINTER(w.POINT), c.c_int)


def rgb(value):
    return int(value[0:2], 16) | int(value[2:4], 16) << 8 | int(value[4:6], 16) << 16


class RadioWindow:
    def __init__(self, path):
        self.title = path.stem
        self.status = tr('Читаю теги трека…')
        self.count = None
        self.progress = 0
        self.phrase_number = 0
        self.phrase = radio_phrase()
        self.cover = self.stream = self.gdip = None
        self.fonts = {}
        self.callback = WNDPROC(self.window_proc)
        wc = WNDCLASS()
        wc.style = 8  # CS_DBLCLKS: double-click the title bar to maximize.
        wc.proc, wc.name = self.callback, 'TrackRadioProgress'
        wc.cursor = u.LoadCursorW(None, c.c_void_p(32512))
        wc.icon = u.LoadImageW(None, str(Path(__file__).with_name('TrackRadio.ico')), 1, 0, 0, 0x10 | 0x40)
        if not u.RegisterClassW(c.byref(wc)):
            raise c.WinError()
        dpi = getattr(u, 'GetDpiForSystem', lambda: 96)()
        # All drawing and hit areas scale with the window width.
        width = round(min(1000 * dpi / 96, u.GetSystemMetrics(0) * .92) * 2 / 3)
        height = round(width * .23)
        self.hwnd = u.CreateWindowExW(0x40000, wc.name, 'TrackRadio', 0x800B0000,
                                    (u.GetSystemMetrics(0)-width)//2,
                                    (u.GetSystemMetrics(1)-height)//2,
                                    width, height, None, None, None, None)
        if not self.hwnd:
            raise c.WinError()
        self.load_cover(artwork(path))
        u.SetTimer(self.hwnd, 1, 3200, None)
        u.ShowWindow(self.hwnd, 5)

    def load_cover(self, data):
        if not data:
            return
        gd = c.windll.gdiplus
        class Startup(c.Structure):
            _fields_ = [('version', w.UINT), ('callback', c.c_void_p),
                        ('thread', w.BOOL), ('codecs', w.BOOL)]
        self.token = c.c_size_t()
        signature(gd, 'GdiplusStartup', c.c_int, c.POINTER(c.c_size_t), c.POINTER(Startup), c.c_void_p)
        if gd.GdiplusStartup(c.byref(self.token), c.byref(Startup(1, None, False, False)), None):
            return
        self.gdip = gd
        signature(c.windll.shlwapi, 'SHCreateMemStream', c.c_void_p, c.c_void_p, w.UINT)
        self.stream = c.windll.shlwapi.SHCreateMemStream(data, len(data))
        signature(gd, 'GdipLoadImageFromStream', c.c_int, c.c_void_p, c.POINTER(c.c_void_p))
        image = c.c_void_p()
        if self.stream and gd.GdipLoadImageFromStream(self.stream, c.byref(image)) == 0:
            self.cover = image
        signature(gd, 'GdipCreateFromHDC', c.c_int, w.HDC, c.POINTER(c.c_void_p))
        signature(gd, 'GdipDrawImageRectI', c.c_int, c.c_void_p, c.c_void_p, *([c.c_int] * 4))
        signature(gd, 'GdipDeleteGraphics', c.c_int, c.c_void_p)
        signature(gd, 'GdipDisposeImage', c.c_int, c.c_void_p)
        signature(gd, 'GdiplusShutdown', None, c.c_size_t)

    def set_status(self, status, title):
        self.title = title
        previous_count = self.count
        self.count = progress_count(status)
        if self.count is None:
            if is_radio_phrase(status):
                self.show_phrase(status)
            else:
                self.status = status
        else:
            if previous_count is None:
                self.show_phrase(radio_phrase(self.phrase))
            self.progress = max(self.progress, self.count * 2)
        u.InvalidateRect(self.hwnd, None, False)

    def show_phrase(self, phrase):
        if phrase != self.status:
            self.phrase_number += 1
        self.phrase = self.status = phrase
        if self.phrase_number >= 2:
            self.progress = max(self.progress, 50)

    def window_proc(self, hwnd, message, wp, lp):
        if message == 0xF:
            self.paint(hwnd)
            return 0
        if message == 0x14:
            return 1
        if message == 5:
            rect = w.RECT()
            u.GetClientRect(hwnd, c.byref(rect))
            radius = round(rect.right * .04)
            u.SetWindowRgn(hwnd, g.CreateRoundRectRgn(0, 0, rect.right+1, rect.bottom+1, radius, radius), True)
            u.InvalidateRect(hwnd, None, False)
            return 0
        if message == 0x113 and (self.count is not None or is_radio_phrase(self.status)):
            self.show_phrase(radio_phrase(self.phrase))
            u.InvalidateRect(hwnd, None, False)
            return 0
        if message == 0x201:
            rect = w.RECT()
            u.GetClientRect(hwnd, c.byref(rect))
            x, y = (lp & 0xFFFF) / rect.right * 1000, ((lp >> 16) & 0xFFFF) / rect.right * 1000
            if y < 53:
                if x > 936:
                    u.DestroyWindow(hwnd)
                elif x > 872:
                    u.ShowWindow(hwnd, 9 if u.IsZoomed(hwnd) else 3)
                elif x > 808:
                    u.ShowWindow(hwnd, 6)
                else:
                    u.ReleaseCapture()
                    u.SendMessageW(hwnd, 0xA1, 2, 0)
            return 0
        if message == 0x203:
            u.ShowWindow(hwnd, 9 if u.IsZoomed(hwnd) else 3)
            return 0
        if message == 2:
            if self.cover:
                self.gdip.GdipDisposeImage(self.cover)
            if self.stream:
                table = c.cast(self.stream, c.POINTER(c.POINTER(c.c_void_p))).contents
                c.WINFUNCTYPE(w.ULONG, c.c_void_p)(table[2])(self.stream)
            if self.gdip:
                self.gdip.GdiplusShutdown(self.token)
            for font in self.fonts.values():
                g.DeleteObject(font)
            return 0
        return u.DefWindowProcW(hwnd, message, wp, lp)

    def paint(self, hwnd):
        ps = PAINTSTRUCT()
        target = u.BeginPaint(hwnd, c.byref(ps))
        rect = w.RECT()
        u.GetClientRect(hwnd, c.byref(rect))
        width, height = rect.right, rect.bottom
        if not width or not height:
            u.EndPaint(hwnd, c.byref(ps))
            return
        dc = g.CreateCompatibleDC(target)
        bitmap = g.CreateCompatibleBitmap(target, width, height)
        old_bitmap = g.SelectObject(dc, bitmap)
        scale = width / 1000
        p = lambda n: round(n * scale)

        def fill(x, y, ww, hh, color, radius=0):
            brush = g.CreateSolidBrush(rgb(color))
            if radius:
                pen = g.CreatePen(0, 1, rgb(color))
                ob, op = g.SelectObject(dc, brush), g.SelectObject(dc, pen)
                g.RoundRect(dc, p(x), p(y), p(x+ww), p(y+hh), p(radius), p(radius))
                g.SelectObject(dc, ob)
                g.SelectObject(dc, op)
                g.DeleteObject(pen)
            else:
                rr = w.RECT(p(x), p(y), p(x+ww), p(y+hh))
                u.FillRect(dc, c.byref(rr), brush)
            g.DeleteObject(brush)

        def text(value, x, y, ww, hh, size, color='F4F4F7', weight=400):
            key = (p(size), weight)
            if key not in self.fonts:
                self.fonts[key] = g.CreateFontW(-p(size), 0, 0, 0, weight, 0, 0, 0, 1, 0, 0, 5, 0, 'Segoe UI')
            old = g.SelectObject(dc, self.fonts[key])
            g.SetTextColor(dc, rgb(color))
            g.SetBkMode(dc, 1)
            rr = w.RECT(p(x), p(y), p(x+ww), p(y+hh))
            u.DrawTextW(dc, value, -1, c.byref(rr), 0x8024)
            g.SelectObject(dc, old)

        fill(0, 0, 1000, height/scale, '121923')
        fill(1, 1, 998, height/scale-2, '707C8D', 40)
        fill(2, 2, 996, height/scale-4, '151C26', 38)
        fill(3, 53, 994, 1, '303946')
        for x, y, hh in [(27, 24, 9), (33, 20, 17), (40, 15, 25), (47, 22, 12), (53, 24, 8)]:
            fill(x, y, 5, hh, 'FF7417', 5)
        text('TrackRadio', 73, 10, 300, 34, 23)
        text('—', 826, 10, 30, 34, 22)
        text('□' if not u.IsZoomed(hwnd) else '❐', 890, 10, 30, 34, 25)
        text('×', 952, 7, 30, 38, 32)

        region = g.CreateRoundRectRgn(p(42), p(80), p(166), p(202), p(40), p(40))
        g.SelectClipRgn(dc, region)
        # A landscape fallback keeps the layout useful for files without artwork.
        for row in range(123):
            t = row / 122
            color = ''.join(f'{round(a+(b-a)*t):02X}' for a, b in zip((83, 61, 133), (255, 111, 38)))
            fill(42, 80+row, 124, 1, color)
        for points, color in [([(42, 165), (62, 148), (81, 162), (111, 149), (136, 133), (166, 155), (166, 202), (42, 202)], '984567'),
                              ([(42, 173), (78, 159), (107, 179), (141, 152), (166, 166), (166, 202), (42, 202)], '60345F'),
                              ([(42, 190), (68, 175), (100, 188), (140, 171), (166, 181), (166, 202), (42, 202)], '302447')]:
            brush, pen = g.CreateSolidBrush(rgb(color)), g.CreatePen(0, 1, rgb(color))
            ob, op = g.SelectObject(dc, brush), g.SelectObject(dc, pen)
            polygon = (w.POINT * len(points))(*(w.POINT(p(x), p(y)) for x, y in points))
            g.Polygon(dc, polygon, len(points))
            g.SelectObject(dc, ob)
            g.SelectObject(dc, op)
            g.DeleteObject(brush)
            g.DeleteObject(pen)
        if self.cover:
            graphics = c.c_void_p()
            if self.gdip.GdipCreateFromHDC(dc, c.byref(graphics)) == 0:
                self.gdip.GdipDrawImageRectI(graphics, self.cover, p(42), p(80), p(124), p(122))
                self.gdip.GdipDeleteGraphics(graphics)
        g.SelectClipRgn(dc, None)
        g.DeleteObject(region)
        fill(196, 84, 1.5, 109, '434B58')
        text(self.title, 228, 77, 730, 39, 27, weight=600)
        text(self.status, 228, 126, 730 if self.count is None else 585, 34, 23, 'AFB3BE')
        if self.count is not None:
            text(tr('{count} из 50', count=self.count), 826, 126, 134, 34, 23, 'AFB3BE')
        fill(228, 175, 668, 14, '3D4450', 14)
        if self.progress:
            fill(228, 175, max(14, 668*self.progress/100), 14, 'FF7417', 14)
        if self.count is not None or self.progress:
            text(f'{self.progress} %', 913, 165, 72, 32, 23, 'BDC1CB')
        g.BitBlt(target, 0, 0, width, height, dc, 0, 0, 0xCC0020)
        g.SelectObject(dc, old_bitmap)
        g.DeleteObject(bitmap)
        g.DeleteDC(dc)
        u.EndPaint(hwnd, c.byref(ps))


if __name__ == '__main__':
    # Offline design preview, also usable on the embedded Python runtime.
    u.SetProcessDPIAware()
    preview = RadioWindow(Path('Enrico Sangiuliano — Moon Rocks.mp3'))
    preview.set_status('Предпросмотр  ·  1 из 50', 'Enrico Sangiuliano — Moon Rocks')
    msg = w.MSG()
    while u.GetMessageW(c.byref(msg), None, 0, 0) > 0:
        u.TranslateMessage(c.byref(msg))
        u.DispatchMessageW(c.byref(msg))
        if not u.IsWindow(w.HWND(preview.hwnd)):
            break
