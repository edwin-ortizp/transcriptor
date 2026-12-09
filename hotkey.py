"""Global hotkeys with Win32 RegisterHotKey, without extra dependencies.

Win32 delivers WM_HOTKEY to the thread that registered the hotkey, so every
registration runs on one dedicated thread that also owns the message loop.
Outside Windows the service is inert: register() returns None and nothing fires.
"""
import ctypes
import queue
import sys
import threading

MOD_ALT, MOD_CONTROL, MOD_SHIFT, MOD_WIN, MOD_NOREPEAT = 0x1, 0x2, 0x4, 0x8, 0x4000
WM_HOTKEY, WM_QUIT, WM_APP = 0x0312, 0x0012, 0x8000

MODIFIERS = {'ctrl': MOD_CONTROL, 'control': MOD_CONTROL, 'alt': MOD_ALT, 'shift': MOD_SHIFT, 'win': MOD_WIN}
LABELS = {MOD_CONTROL: 'Ctrl', MOD_ALT: 'Alt', MOD_SHIFT: 'Shift', MOD_WIN: 'Win'}
KEYS = {'space': 0x20, 'enter': 0x0D, 'tab': 0x09, 'esc': 0x1B, 'escape': 0x1B}
KEYS.update({chr(c).lower(): c for c in range(ord('A'), ord('Z') + 1)})
KEYS.update({str(d): 0x30 + d for d in range(10)})
KEYS.update({f'f{n}': 0x6F + n for n in range(1, 25)})
KEY_LABELS = {'space': 'Espacio', 'enter': 'Enter', 'tab': 'Tab', 'esc': 'Esc', 'escape': 'Esc'}


class HotkeyBusy(Exception):
    def __init__(self, spec):
        self.spec = spec
        super().__init__(f'El atajo {format_spec(spec)} está en uso por otra aplicación; '
                         'elige otro en Dictados → Ajustes')


def parse(spec, allow_bare=False):
    """'ctrl+alt+v' -> (modifiers, virtual key). Raises ValueError with a readable message."""
    parts = [p.strip().lower() for p in str(spec or '').split('+') if p.strip()]
    if not parts:
        raise ValueError('Escribe un atajo, por ejemplo Ctrl+D')
    *mods, key = parts
    flags = 0
    for mod in mods:
        if mod not in MODIFIERS:
            raise ValueError(f'«{mod}» no es una tecla modificadora válida (Ctrl, Alt, Shift o Win)')
        flags |= MODIFIERS[mod]
    if key in MODIFIERS:
        raise ValueError('El atajo necesita una tecla además de los modificadores')
    if key not in KEYS:
        raise ValueError(f'La tecla «{key}» no se puede usar en un atajo')
    if not flags and not allow_bare:
        raise ValueError('El atajo debe incluir Ctrl, Alt, Shift o Win')
    return flags, KEYS[key]


def normalize(spec, allow_bare=False):
    flags, vk = parse(spec, allow_bare)
    names = [name for name, bit in (('ctrl', MOD_CONTROL), ('alt', MOD_ALT), ('shift', MOD_SHIFT),
                                    ('win', MOD_WIN)) if flags & bit]
    key = next(k for k, v in KEYS.items() if v == vk and k != 'escape')
    return '+'.join(names + [key])


def format_spec(spec):
    try:
        spec = normalize(spec, allow_bare=True)
    except ValueError:
        return str(spec)
    *mods, key = spec.split('+')
    return '+'.join([LABELS[MODIFIERS[m]] for m in mods] + [KEY_LABELS.get(key, key.upper())])


class _Msg(ctypes.Structure):
    _fields_ = [('hwnd', ctypes.c_void_p), ('message', ctypes.c_uint), ('wParam', ctypes.c_size_t),
                ('lParam', ctypes.c_ssize_t), ('time', ctypes.c_ulong), ('pt_x', ctypes.c_long),
                ('pt_y', ctypes.c_long)]


class HotkeyService:
    def __init__(self, user32=None, kernel32=None):
        if user32 is None and sys.platform == 'win32':
            user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
        self.user32, self.kernel32 = user32, kernel32
        self._commands = queue.Queue()
        self._ids = {}         # name -> id
        self._callbacks = {}   # id -> callback
        self._next_id = 1
        self._thread = None
        self._thread_id = None
        self._started = threading.Event()

    def available(self):
        return self.user32 is not None

    def start(self):
        if not self.available() or self._thread:
            return
        self._thread = threading.Thread(target=self._loop, name='hotkeys', daemon=True)
        self._thread.start()
        self._started.wait(5)

    def register(self, name, spec, callback, allow_bare=False):
        """Register or replace a named hotkey. Raises HotkeyBusy; the previous binding then stays."""
        flags, vk = parse(spec, allow_bare)
        if not self.available():
            return None
        return self._call(lambda: self._register(name, spec, flags, vk, callback))

    def unregister(self, name):
        if not self.available():
            return None
        return self._call(lambda: self._unregister(name))

    def stop(self):
        if self._thread_id is not None and self.user32 is not None:
            self.user32.PostThreadMessageW(self._thread_id, WM_QUIT, 0, 0)
        self._thread = None

    # --- runs on the hotkey thread -------------------------------------------------
    def _call(self, action):
        self.start()
        done, box = threading.Event(), {}
        def run():
            try:
                box['value'] = action()
            except BaseException as exc:  # handed back to the caller's thread
                box['error'] = exc
            finally:
                done.set()
        self._commands.put(run)
        self.user32.PostThreadMessageW(self._thread_id, WM_APP, 0, 0)
        if not done.wait(5):
            raise TimeoutError('El servicio de atajos no respondió')
        if 'error' in box:
            raise box['error']
        return box.get('value')

    def _register(self, name, spec, flags, vk, callback):
        new_id = self._next_id
        self._next_id += 1
        if not self.user32.RegisterHotKey(None, new_id, flags | MOD_NOREPEAT, vk):
            raise HotkeyBusy(spec)
        self._unregister(name)
        self._ids[name] = new_id
        self._callbacks[new_id] = callback
        return new_id

    def _unregister(self, name):
        old = self._ids.pop(name, None)
        if old is not None:
            self.user32.UnregisterHotKey(None, old)
            self._callbacks.pop(old, None)
        return old

    def _drain(self):
        while True:
            try:
                self._commands.get_nowait()()
            except queue.Empty:
                return

    def dispatch(self, message, wparam):
        """Handle one message; returns False on WM_QUIT. Public so tests can drive it."""
        if message == WM_QUIT:
            return False
        if message == WM_APP:
            self._drain()
        elif message == WM_HOTKEY:
            callback = self._callbacks.get(int(wparam))
            if callback:
                threading.Thread(target=callback, name='hotkey-action', daemon=True).start()
        return True

    def _loop(self):
        self._thread_id = self.kernel32.GetCurrentThreadId() if self.kernel32 else threading.get_ident()
        msg = _Msg()
        # PeekMessage creates the thread's queue before anyone posts commands to it.
        self.user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)
        self._started.set()
        try:
            while self.user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                if not self.dispatch(msg.message, msg.wParam):
                    break
            self._drain()
        finally:
            for name in list(self._ids):
                self._unregister(name)
