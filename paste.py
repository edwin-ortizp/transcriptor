"""Put dictated text in the clipboard and paste it with Ctrl+V into the active window (Win32)."""
import ctypes
import os
import sys
import time
from ctypes import wintypes

CF_UNICODETEXT, GMEM_MOVEABLE = 13, 0x0002
INPUT_KEYBOARD, KEYEVENTF_KEYUP = 1, 0x0002
VK_CONTROL, VK_V = 0x11, 0x56
HELD_KEYS = (0x11, 0x12, 0x10, 0x5B, 0x5C)  # Ctrl, Alt, Shift, left/right Win
PROCESS_QUERY_LIMITED_INFORMATION, MONITOR_DEFAULTTONEAREST = 0x1000, 2


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [('wVk', wintypes.WORD), ('wScan', wintypes.WORD), ('dwFlags', wintypes.DWORD),
                ('time', wintypes.DWORD), ('dwExtraInfo', ctypes.c_size_t)]


class _MOUSEINPUT(ctypes.Structure):  # only to give the union its real size
    _fields_ = [('dx', wintypes.LONG), ('dy', wintypes.LONG), ('mouseData', wintypes.DWORD),
                ('dwFlags', wintypes.DWORD), ('time', wintypes.DWORD), ('dwExtraInfo', ctypes.c_size_t)]


class _INPUTUNION(ctypes.Union):
    _fields_ = [('ki', KEYBDINPUT), ('mi', _MOUSEINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [('type', wintypes.DWORD), ('u', _INPUTUNION)]


class RECT(ctypes.Structure):
    _fields_ = [('left', wintypes.LONG), ('top', wintypes.LONG), ('right', wintypes.LONG), ('bottom', wintypes.LONG)]


class MONITORINFO(ctypes.Structure):
    _fields_ = [('cbSize', wintypes.DWORD), ('rcMonitor', RECT), ('rcWork', RECT), ('dwFlags', wintypes.DWORD)]


class Win32:
    """The handful of calls deliver() needs. Tests pass an object with the same methods."""
    def __init__(self):
        if sys.platform != 'win32':
            raise OSError('Pegar en otras aplicaciones solo está disponible en Windows')
        self.user32, self.kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
        self.kernel32.GlobalAlloc.restype = ctypes.c_void_p
        self.kernel32.GlobalLock.restype = ctypes.c_void_p
        self.kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
        self.kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
        self.kernel32.GlobalFree.argtypes = [ctypes.c_void_p]
        self.user32.SetClipboardData.argtypes = [wintypes.UINT, ctypes.c_void_p]
        self.user32.SetClipboardData.restype = ctypes.c_void_p
        self.user32.GetForegroundWindow.restype = wintypes.HWND
        self.user32.MonitorFromWindow.restype = wintypes.HANDLE

    def set_clipboard(self, text):
        data = text.encode('utf-16-le') + b'\0\0'
        for attempt in range(5):
            if self.user32.OpenClipboard(None):
                break
            time.sleep(0.05)
        else:
            raise OSError('El portapapeles está ocupado por otra aplicación')
        try:
            self.user32.EmptyClipboard()
            handle = self.kernel32.GlobalAlloc(GMEM_MOVEABLE, len(data))
            if not handle:
                raise OSError('No hay memoria para el portapapeles')
            pointer = self.kernel32.GlobalLock(handle)
            ctypes.memmove(pointer, data, len(data))
            self.kernel32.GlobalUnlock(handle)
            if not self.user32.SetClipboardData(CF_UNICODETEXT, handle):
                self.kernel32.GlobalFree(handle)
                raise OSError('Windows no aceptó el texto en el portapapeles')
        finally:
            self.user32.CloseClipboard()

    def foreground_pid(self):
        hwnd = self.user32.GetForegroundWindow()
        if not hwnd:
            return None
        pid = wintypes.DWORD()
        self.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        return pid.value

    def key_down(self, vk):
        return bool(self.user32.GetAsyncKeyState(vk) & 0x8000)

    def send_ctrl_v(self):
        events = [(VK_CONTROL, 0), (VK_V, 0), (VK_V, KEYEVENTF_KEYUP), (VK_CONTROL, KEYEVENTF_KEYUP)]
        array = (INPUT * len(events))(*[INPUT(type=INPUT_KEYBOARD, u=_INPUTUNION(ki=KEYBDINPUT(wVk=vk, dwFlags=flags)))
                                        for vk, flags in events])
        return self.user32.SendInput(len(events), array, ctypes.sizeof(INPUT))

    def foreground_app(self):
        pid = self.foreground_pid()
        if not pid:
            return None
        process = self.kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not process:
            return None
        try:
            size = wintypes.DWORD(1024)
            buffer = ctypes.create_unicode_buffer(size.value)
            if self.kernel32.QueryFullProcessImageNameW(process, 0, buffer, ctypes.byref(size)):
                return os.path.basename(buffer.value)
            return None
        finally:
            self.kernel32.CloseHandle(process)

    def foreground_work_area(self):
        monitor = self.user32.MonitorFromWindow(self.user32.GetForegroundWindow(), MONITOR_DEFAULTTONEAREST)
        info = MONITORINFO(cbSize=ctypes.sizeof(MONITORINFO))
        if not monitor or not self.user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
            return None
        work = info.rcWork
        return work.left, work.top, work.right, work.bottom


_api = None


def default_api():
    global _api
    if _api is None:
        _api = Win32()
    return _api


def deliver(text, mode='cursor', api=None, wait=1.0, sleep=time.sleep):
    """Copy text and, in 'cursor' mode, paste it with Ctrl+V.

    Returns 'clipboard' (only copied, by choice), 'copied' (pasting was not possible) or 'cursor'.
    """
    api = api or default_api()
    api.set_clipboard(text)
    if mode == 'clipboard':
        return 'clipboard'
    pid = api.foreground_pid()
    if pid is None or pid == os.getpid():
        return 'copied'
    # The hotkey's own Ctrl/Alt may still be down: Ctrl+V would become Ctrl+Alt+V.
    deadline = time.monotonic() + wait
    while any(api.key_down(vk) for vk in HELD_KEYS):
        if time.monotonic() >= deadline:
            return 'copied'
        sleep(0.02)
    return 'cursor' if api.send_ctrl_v() == 4 else 'copied'


def foreground_app():
    try:
        return default_api().foreground_app()
    except Exception:
        return None


def foreground_work_area():
    try:
        return default_api().foreground_work_area()
    except Exception:
        return None
