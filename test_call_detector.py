"""CHG-015: rules of the call detector, with a fake clock, microphone source and registry."""
import unittest

import call_detector as cd


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


class Source:
    def __init__(self):
        self.keys, self.window_titles = [], {}

    def active(self):
        return list(self.keys)

    def titles(self, exe):
        return self.window_titles.get(exe, [])


class DetectorTest(unittest.TestCase):
    def setUp(self):
        self.clock, self.source, self.sent = Clock(), Source(), []
        self.options = {'enabled': True, 'ignored': [], 'busy': False, 'recording': False}
        self.detector = cd.CallDetector(self.source, self.sent.append,
                                        enabled=lambda: self.options['enabled'],
                                        ignored=lambda: self.options['ignored'],
                                        busy=lambda: self.options['busy'],
                                        recording=lambda: self.options['recording'], clock=self.clock)

    def advance(self, seconds, step=2.5):
        end = self.clock.now + seconds
        while self.clock.now < end:
            self.clock.now = min(end, self.clock.now + step)
            self.detector.tick()

    def offer(self):
        return self.detector.state()['offer']

    def test_waits(self):
        self.source.keys = ['ms-teams.exe']
        self.detector.tick()
        self.assertIsNone(self.offer())
        self.advance(3)
        self.assertEqual(self.offer(), {'app': 'Teams', 'title': 'Llamada de Teams',
                                        'heading': 'Llamada de Teams detectada'})
        self.assertEqual(self.sent[-1]['type'], 'call')
        # A browser with no call in its title waits 20 s and says which browser it is.
        self.detector.dismiss()
        self.source.keys = ['chrome.exe']
        self.detector.tick()
        self.advance(17.5)
        self.assertIsNone(self.offer())
        self.advance(2.5)
        self.assertEqual(self.offer()['heading'], 'Llamada en Chrome detectada')
        # An unknown app never gets a suggestion.
        self.detector.dismiss()
        self.source.keys = ['obs64.exe']
        self.advance(60)
        self.assertIsNone(self.offer())

    def test_browser_titles(self):
        self.source.keys = ['msedge.exe']
        self.source.window_titles = {'msedge.exe': ['Correo - Outlook', 'Meet - abc-defg-hij - Microsoft Edge']}
        self.detector.tick()
        self.advance(3)
        self.assertEqual(self.offer()['title'], 'Llamada de Meet')
        self.assertEqual(cd.web_call(['Huddle with Ana | Slack']), 'Slack')
        self.assertIsNone(cd.web_call(['YouTube - Google Chrome']))
        self.assertEqual(cd.classify('MSTeams_8wekyb3d8bbwe'), ('app', 'Teams'))
        self.assertEqual(cd.classify('Zoom.exe'), ('app', 'Zoom'))

    def test_snooze(self):
        self.source.keys = ['zoom.exe']
        self.detector.tick(); self.advance(3)
        self.detector.dismiss()
        self.advance(120)
        self.assertIsNone(self.offer())  # still holding the microphone: no new suggestion
        self.source.keys = []
        self.advance(57.5)
        self.source.keys = ['zoom.exe']
        self.advance(5)
        self.assertIsNone(self.offer())  # it came back before 60 s off: still silenced
        self.source.keys = []
        self.advance(62.5)
        self.source.keys = ['zoom.exe']
        self.advance(7.5)  # seen on the first tick, held 3 s after it
        self.assertEqual(self.offer()['app'], 'Zoom')
        # An unanswered suggestion expires after 30 s and counts as «Ahora no».
        self.advance(30)
        self.assertIsNone(self.offer())
        self.advance(30)
        self.assertIsNone(self.offer())
        # If the app leaves the microphone, the suggestion is withdrawn without silencing it.
        self.source.keys = ['slack.exe']
        self.advance(5.5)
        self.assertEqual(self.offer()['app'], 'Slack')
        self.source.keys = []
        self.advance(2.5)
        self.assertIsNone(self.offer())
        self.source.keys = ['slack.exe']
        self.advance(5.5)
        self.assertEqual(self.offer()['app'], 'Slack')

    def test_ignore_disabled_busy(self):
        self.source.keys = ['discord.exe']
        self.detector.tick(); self.advance(3)
        self.assertEqual(self.detector.ignore(), 'Discord')
        self.options['ignored'] = ['Discord']
        self.source.keys = []
        self.advance(70)
        self.source.keys = ['discord.exe']
        self.advance(10)
        self.assertIsNone(self.offer())
        self.options['enabled'] = False
        self.source.keys = ['zoom.exe']
        self.advance(10)
        self.assertIsNone(self.offer())
        self.options['enabled'] = True
        self.options['busy'] = True  # recording or dictating
        self.advance(10)
        self.assertIsNone(self.offer())
        self.options['busy'] = False
        self.advance(5)
        self.assertEqual(self.offer()['app'], 'Zoom')
        self.options['busy'] = True  # started from the widget: the suggestion goes away
        self.advance(2.5)
        self.assertIsNone(self.offer())

    def test_call_ended(self):
        self.source.keys = ['ms-teams.exe']
        self.detector.tick(); self.advance(3)
        self.assertEqual(self.detector.record(), 'Llamada de Teams')
        self.options.update(busy=True, recording=True)
        self.advance(60)
        self.assertIsNone(self.detector.state()['ended'])
        self.source.keys = []
        self.advance(27.5)
        self.assertIsNone(self.detector.state()['ended'])
        self.source.keys = ['ms-teams.exe']  # back before 30 s: still in the call
        self.advance(2.5)
        self.source.keys = []
        self.advance(32.5)
        self.assertEqual(self.detector.state()['ended'], {'app': 'Teams', 'title': 'Llamada de Teams'})
        self.detector.answer_end()
        self.assertIsNone(self.detector.state()['ended'])
        self.advance(60)
        self.assertIsNone(self.detector.state()['ended'])
        # A meeting started from the widget never asks.
        self.options.update(busy=False, recording=False)
        self.advance(2.5)
        self.options.update(busy=True, recording=True)
        self.source.keys = ['zoom.exe']
        self.advance(10)
        self.source.keys = []
        self.advance(60)
        self.assertIsNone(self.detector.state()['ended'])

    def test_registry_source(self):
        values = {
            'MSTeams_8wekyb3d8bbwe': (5, 0),
            'Microsoft.WindowsCamera_8wekyb3d8bbwe': (5, 9),
            'NonPackaged': None,
            'NonPackaged/C:#Program Files#Zoom#bin#Zoom.exe': (5, 0),
            'NonPackaged/C:#Python#python.exe': (5, 0),
            'NonPackaged/C:#Windows#explorer.exe': (0, 0),
        }

        class Key:
            def __init__(self, path):
                self.path = path

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        class Registry:
            HKEY_CURRENT_USER = 'HKCU'

            def OpenKey(self, parent, name):
                path = name if parent == 'HKCU' else (name if parent.path == '' else f'{parent.path}/{name}')
                if parent == 'HKCU':
                    return Key('')
                if path not in values:
                    raise OSError(path)
                return Key(path)

            def EnumKey(self, key, index):
                prefix = key.path + '/' if key.path else ''
                children = [k[len(prefix):] for k in values if k.startswith(prefix) and '/' not in k[len(prefix):]]
                if index >= len(children):
                    raise OSError('no more')
                return children[index]

            def QueryValueEx(self, key, name):
                start, stop = values[key.path]
                return (start if name == 'LastUsedTimeStart' else stop, 11)

        source = cd.RegistrySource(Registry(), own=r'C:\Python\python.exe', titles=lambda exe: ['t'])
        self.assertEqual(source.active(), ['MSTeams_8wekyb3d8bbwe', 'Zoom.exe'])
        self.assertEqual(source.titles('chrome.exe'), ['t'])
        self.assertEqual(cd.NullSource().active(), [])


if __name__ == '__main__':
    unittest.main()
