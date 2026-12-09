"""Global hotkeys: parsing and registration with a fake user32 (no Windows needed)."""
import sys
import threading
import unittest

import hotkey


class ParseTest(unittest.TestCase):
    def test_parses_and_formats_common_specs(self):
        self.assertEqual(hotkey.parse('ctrl+d'), (hotkey.MOD_CONTROL, 0x44))
        self.assertEqual(hotkey.parse(' Ctrl + Alt + V '), (hotkey.MOD_CONTROL | hotkey.MOD_ALT, 0x56))
        self.assertEqual(hotkey.parse('win+shift+f12'), (hotkey.MOD_WIN | hotkey.MOD_SHIFT, 0x7B))
        self.assertEqual(hotkey.parse('ctrl+alt+space')[1], 0x20)
        self.assertEqual(hotkey.format_spec('ctrl+d'), 'Ctrl+D')
        self.assertEqual(hotkey.format_spec('alt+ctrl+space'), 'Ctrl+Alt+Espacio')
        self.assertEqual(hotkey.normalize('Alt+Ctrl+V'), 'ctrl+alt+v')

    def test_rejects_invalid_specs_with_readable_messages(self):
        for spec, fragment in (('', 'Escribe'), ('d', 'debe incluir'), ('ctrl+', 'además'),
                               ('ctrl+alt', 'además'), ('hyper+d', 'modificadora'), ('ctrl+ñ', 'no se puede')):
            with self.subTest(spec=spec), self.assertRaises(ValueError) as caught:
                hotkey.parse(spec)
            self.assertIn(fragment, str(caught.exception))

    def test_bare_escape_only_when_allowed(self):
        with self.assertRaises(ValueError):
            hotkey.parse('esc')
        self.assertEqual(hotkey.parse('esc', allow_bare=True), (0, 0x1B))

    def test_busy_message_names_the_shortcut(self):
        self.assertIn('Ctrl+D', str(hotkey.HotkeyBusy('ctrl+d')))


class FakeUser32:
    def __init__(self, taken=()):
        self.taken, self.registered, self.posted = set(taken), {}, []
        self.service = None

    def RegisterHotKey(self, hwnd, ident, mods, vk):
        if (mods & ~hotkey.MOD_NOREPEAT, vk) in self.taken:
            return 0
        self.registered[ident] = (mods, vk)
        return 1

    def UnregisterHotKey(self, hwnd, ident):
        return self.registered.pop(ident, None) is not None

    def PostThreadMessageW(self, thread_id, message, wparam, lparam):
        self.posted.append(message)
        # No real message loop in tests: dispatch synchronously.
        self.service.dispatch(message, wparam)
        return 1


class ServiceTest(unittest.TestCase):
    def make(self, taken=()):
        user32 = FakeUser32(taken)
        service = hotkey.HotkeyService(user32=user32)
        user32.service = service
        service._thread = threading.current_thread()  # skip the Win32 loop
        service._thread_id = 1
        service._started.set()
        return service, user32

    def test_register_uses_norepeat_and_dispatches_callback(self):
        service, user32 = self.make()
        fired = threading.Event()
        ident = service.register('dictate', 'ctrl+d', fired.set)
        self.assertEqual(user32.registered[ident], (hotkey.MOD_CONTROL | hotkey.MOD_NOREPEAT, 0x44))
        service.dispatch(hotkey.WM_HOTKEY, ident)
        self.assertTrue(fired.wait(1))

    def test_busy_shortcut_keeps_previous_binding(self):
        service, user32 = self.make(taken={(hotkey.MOD_CONTROL | hotkey.MOD_ALT, 0x20)})
        first = service.register('dictate', 'ctrl+d', lambda: None)
        with self.assertRaises(hotkey.HotkeyBusy):
            service.register('dictate', 'ctrl+alt+space', lambda: None)
        self.assertIn(first, user32.registered)
        self.assertEqual(service._ids['dictate'], first)

    def test_replacing_and_unregistering(self):
        service, user32 = self.make()
        first = service.register('cancel', 'esc', lambda: None, allow_bare=True)
        second = service.register('cancel', 'ctrl+e', lambda: None)
        self.assertNotIn(first, user32.registered)
        service.unregister('cancel')
        self.assertNotIn(second, user32.registered)
        self.assertFalse(service.dispatch(hotkey.WM_QUIT, 0))

    @unittest.skipIf(sys.platform == 'win32', 'comprueba el comportamiento fuera de Windows')
    def test_inert_outside_windows(self):
        service = hotkey.HotkeyService()
        self.assertFalse(service.available())
        self.assertIsNone(service.register('dictate', 'ctrl+d', lambda: None))
        with self.assertRaises(ValueError):  # specs are still validated
            service.register('dictate', 'd', lambda: None)
        service.stop()


if __name__ == '__main__':
    unittest.main()
