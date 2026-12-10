"""Notice when a call app starts using the microphone and suggest recording the meeting (CHG-015).

Windows keeps, for its privacy icon, which apps hold the microphone right now:
HKCU\\...\\CapabilityAccessManager\\ConsentStore\\microphone, one subkey per packaged app and one per
executable under NonPackaged, with LastUsedTimeStop == 0 while in use. Reading it every few seconds costs
well under a millisecond: no audio, no network, no extra process. Window titles are only read for browsers
that hold the microphone, to tell a Meet call from anything else. Nothing is stored.
"""
import ntpath
import re
import sys
import threading
import time

CONSENT = r'Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\microphone'

# Executable (lower case) or package family prefix → the name the person knows.
APPS = {
    'ms-teams.exe': 'Teams', 'teams.exe': 'Teams', 'msteams': 'Teams',
    'zoom.exe': 'Zoom', 'cpthost.exe': 'Zoom',
    'webex.exe': 'Webex', 'ciscocollabhost.exe': 'Webex', 'webexmta.exe': 'Webex', 'atmgr.exe': 'Webex',
    'slack.exe': 'Slack', 'discord.exe': 'Discord',
    'skype.exe': 'Skype', 'microsoft.skypeapp': 'Skype',
}
BROWSERS = {'chrome.exe': 'Chrome', 'msedge.exe': 'Edge', 'firefox.exe': 'Firefox', 'brave.exe': 'Brave',
            'opera.exe': 'Opera', 'vivaldi.exe': 'Vivaldi'}
# Calls in a browser tab, recognised by the window title of the active tab.
WEB_CALLS = [(re.compile(r'\bMeet\b'), 'Meet'), (re.compile(r'\bZoom\b'), 'Zoom'),
             (re.compile(r'\bTeams\b'), 'Teams'), (re.compile(r'\bWebex\b'), 'Webex'),
             (re.compile(r'\bJitsi\b'), 'Jitsi'), (re.compile(r'\bWhereby\b'), 'Whereby'),
             (re.compile(r'\bhuddle\b', re.I), 'Slack'), (re.compile(r'\bDiscord\b'), 'Discord')]

KNOWN_WAIT = 3       # s a known call app must hold the microphone
BROWSER_WAIT = 20    # s for a browser whose title says nothing
SNOOZE_OFF = 60      # «Ahora no» lasts until the app leaves the microphone this long
OFFER_TTL = 30       # an unanswered suggestion counts as «Ahora no»
ENDED_AFTER = 30     # s off the microphone before saying the call ended
INTERVAL = 2.5


def classify(key):
    """(kind, name) for a microphone user key: ('app', 'Teams'), ('browser', 'Chrome') or (None, None)."""
    lower = key.lower()
    if lower in APPS:
        return 'app', APPS[lower]
    if lower in BROWSERS:
        return 'browser', BROWSERS[lower]
    for prefix, name in APPS.items():
        if not prefix.endswith('.exe') and lower.startswith(prefix):
            return 'app', name
    return None, None


def web_call(titles):
    for title in titles:
        for pattern, name in WEB_CALLS:
            if pattern.search(title or ''):
                return name
    return None


class NullSource:
    """Outside Windows nothing is detected."""
    def active(self):
        return []

    def titles(self, exe):
        return []


class RegistrySource:
    def __init__(self, winreg=None, own=None, titles=None):
        if winreg is None:
            import winreg as module
            winreg = module
        self.reg = winreg
        own = own if own is not None else sys.executable
        self.own = ntpath.basename(own).lower() if own else ''
        self.own_path = (own or '').replace('\\', '#').lower()
        self._titles = titles

    def _in_use(self, key):
        try:
            start = self.reg.QueryValueEx(key, 'LastUsedTimeStart')[0]
            stop = self.reg.QueryValueEx(key, 'LastUsedTimeStop')[0]
        except OSError:
            return False
        return bool(start) and stop == 0

    def _subkeys(self, key):
        index = 0
        while True:
            try:
                yield self.reg.EnumKey(key, index)
            except OSError:
                return
            index += 1

    def active(self):
        """Keys of the apps holding the microphone now: executable name or package family."""
        found = []
        try:
            root = self.reg.OpenKey(self.reg.HKEY_CURRENT_USER, CONSENT)
        except OSError:
            return found
        with root:
            for name in self._subkeys(root):
                if name == 'NonPackaged':
                    continue
                with self.reg.OpenKey(root, name) as key:
                    if self._in_use(key):
                        found.append(name)
            try:
                loose = self.reg.OpenKey(root, 'NonPackaged')
            except OSError:
                return found
            with loose:
                for name in self._subkeys(loose):
                    if name.lower() == self.own_path:
                        continue  # the Transcriptor itself
                    with self.reg.OpenKey(loose, name) as key:
                        if self._in_use(key):
                            found.append(ntpath.basename(name.replace('#', '\\')))
        return found

    def titles(self, exe):
        return (self._titles or window_titles)(exe)


def window_titles(exe):
    """Titles of the visible top-level windows of `exe` (Win32)."""
    import ctypes
    from ctypes import wintypes
    user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
    titles, wanted = [], exe.lower()

    def image(pid):
        process = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not process:
            return ''
        try:
            size = wintypes.DWORD(1024)
            buffer = ctypes.create_unicode_buffer(size.value)
            ok = kernel32.QueryFullProcessImageNameW(process, 0, buffer, ctypes.byref(size))
            return ntpath.basename(buffer.value).lower() if ok else ''
        finally:
            kernel32.CloseHandle(process)

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def visit(hwnd, _):
        if user32.IsWindowVisible(hwnd):
            length = user32.GetWindowTextLengthW(hwnd)
            if length:
                pid = wintypes.DWORD()
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                if image(pid.value) == wanted:
                    buffer = ctypes.create_unicode_buffer(length + 1)
                    user32.GetWindowTextW(hwnd, buffer, length + 1)
                    titles.append(buffer.value)
        return True

    user32.EnumWindows(visit, 0)
    return titles


def default_source():
    if sys.platform != 'win32':
        return NullSource()
    try:
        return RegistrySource()
    except Exception:
        return NullSource()


class CallDetector:
    """Pure rules over a source and a clock; `tick()` is called every INTERVAL seconds by `run()`."""
    def __init__(self, source, emit, enabled=lambda: True, ignored=lambda: (), busy=lambda: False,
                 recording=lambda: False, clock=time.monotonic):
        self.source, self.emit = source, emit
        self.enabled, self.ignored, self.busy, self.recording = enabled, ignored, busy, recording
        self.clock = clock
        self.lock = threading.RLock()
        self.first_seen = {}    # key → when it took the microphone
        self.off_since = {}     # snoozed key → when it left the microphone
        self.snoozed = set()
        self.offer = None       # {'key', 'app', 'title', 'heading', 'at'}
        self.ended = None       # {'app', 'title'} while asking whether to finish
        self.from_call = None   # {'key', 'app', 'title', 'off'} for a meeting started from a suggestion
        self._stop = threading.Event()
        self.thread = None

    # --- state shared with the API and the window
    def state(self):
        with self.lock:
            offer = {k: self.offer[k] for k in ('app', 'title', 'heading')} if self.offer else None
            return {'type': 'call', 'offer': offer, 'ended': dict(self.ended) if self.ended else None}

    def _publish(self):
        self.emit(self.state())

    def tick(self):
        with self.lock:
            changed = self._tick()
            if changed:
                self._publish()

    def _tick(self):
        now = self.clock()
        if not self.enabled():
            self.first_seen.clear()
            had = self.offer is not None
            self.offer = None
            return had
        active = list(dict.fromkeys(self.source.active()))
        for key in active:
            self.first_seen.setdefault(key, now)
        for key in list(self.first_seen):
            if key not in active:
                del self.first_seen[key]
        for key in list(self.snoozed):
            if key in active:
                self.off_since.pop(key, None)
            elif now - self.off_since.setdefault(key, now) >= SNOOZE_OFF:
                self.snoozed.discard(key)
                self.off_since.pop(key, None)
        changed = False
        changed |= self._watch_call_end(active, now)
        if self.offer:
            gone = self.offer['key'] not in active
            if gone or self.busy() or now - self.offer['at'] >= OFFER_TTL:
                if not gone:
                    self._snooze(self.offer['key'])
                self.offer = None
                return True
            return changed
        if self.busy():
            return changed
        ignored = set(self.ignored())
        for key in active:
            if key in self.snoozed:
                continue
            kind, name = classify(key)
            if kind is None:
                continue
            held = now - self.first_seen[key]
            if kind == 'browser':
                service = web_call(self.source.titles(key))
                if service:
                    app, wait, title = service, KNOWN_WAIT, f'Llamada de {service}'
                else:
                    app, wait, title = name, BROWSER_WAIT, f'Llamada en {name}'
            else:
                app, wait, title = name, KNOWN_WAIT, f'Llamada de {name}'
            if app in ignored or held < wait:
                continue
            self.offer = {'key': key, 'app': app, 'title': title, 'heading': title + ' detectada', 'at': now}
            return True
        return changed

    def _watch_call_end(self, active, now):
        call = self.from_call
        if not call:
            return False
        if not self.recording():
            self.from_call = None
            had = self.ended is not None
            self.ended = None
            return had
        if call['key'] in active:
            call['off'] = None
            return False
        call['off'] = call['off'] if call['off'] is not None else now
        if self.ended is None and now - call['off'] >= ENDED_AFTER:
            self.ended = {'app': call['app'], 'title': call['title']}
            return True
        return False

    def _snooze(self, key):
        self.snoozed.add(key)
        self.off_since.pop(key, None)

    # --- answers from the window
    def record(self):
        """Take the current offer; returns its title, or None if there is none."""
        with self.lock:
            offer = self.offer
            if not offer:
                return None
            self.offer = None
            self.from_call = {'key': offer['key'], 'app': offer['app'], 'title': offer['title'], 'off': None}
            self._publish()
            return offer['title']

    def dismiss(self):
        with self.lock:
            if self.offer:
                self._snooze(self.offer['key'])
                self.offer = None
            self._publish()

    def ignore(self):
        """Returns the app name to add to the ignore list."""
        with self.lock:
            offer = self.offer
            if not offer:
                return None
            self._snooze(offer['key'])
            self.offer = None
            self._publish()
            return offer['app']

    def answer_end(self):
        """«Terminar reunión» or «Seguir grabando»: either way the question is over."""
        with self.lock:
            self.ended = None
            self.from_call = None
            self._publish()

    # --- background loop (native window only)
    def run(self):
        while not self._stop.wait(INTERVAL):
            try:
                self.tick()
            except Exception:
                pass  # detection is a convenience: it must never break the app

    def start(self):
        if self.thread is None:
            self.thread = threading.Thread(target=self.run, name='call-detector', daemon=True)
            self.thread.start()

    def stop(self):
        self._stop.set()
