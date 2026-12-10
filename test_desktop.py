"""Exercise pywebview event dispatch, without opening windows or real sessions."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient
from webview.event import Event

import app
from transcriptor import container
from transcriptor.api import schemas
from transcriptor.api import capture as capture_api
from transcriptor.api import dictionary as dictionary_api
from transcriptor.api import preferences as preferences_api
from transcriptor.api import sessions as sessions_api
from desktop import Desktop


def fake_window(*args, **kwargs):
    window = Mock()
    window.events = SimpleNamespace(closing=Event(window, should_lock=True))
    return window


class DesktopEventsTest(unittest.TestCase):
    def setUp(self):
        self.stop = Mock(return_value={'state':'finishing'})
        self.probe = Mock(return_value={'active':False})
        with patch('webview.create_window', side_effect=fake_window):
            self.desktop = Desktop('http://127.0.0.1:8791', self.stop, Mock(), Mock(), self.probe)

    def test_widget_close_discards_dict_and_cancels_destruction(self):
        with patch('webview.event.logger.exception') as errors:
            # True from Event.set means a callback returned False: cancel destruction.
            self.assertTrue(self.desktop.widget.events.closing.set())
        errors.assert_not_called()
        self.stop.assert_called_once()
        self.desktop.widget.hide.assert_called_once()

    def test_only_manager_allows_text_selection(self):
        with patch('webview.create_window', side_effect=fake_window) as create:
            Desktop('http://127.0.0.1:8791', self.stop, Mock(), Mock(), self.probe)
        widget, manager, indicator, call = create.call_args_list
        self.assertTrue(manager.kwargs.get('text_select'))
        self.assertFalse(widget.kwargs.get('text_select', False))
        self.assertFalse(indicator.kwargs.get('text_select', False))
        self.assertFalse(call.kwargs.get('text_select', False))

    def test_dictation_indicator_never_takes_focus(self):
        with patch('webview.create_window', side_effect=fake_window) as create:
            Desktop('http://127.0.0.1:8791', self.stop, Mock(), Mock(), self.probe)
        indicator = create.call_args_list[2]
        self.assertTrue(indicator.args[1].endswith('/static/indicator.html'))
        self.assertIs(indicator.kwargs['focus'], False)
        self.assertTrue(indicator.kwargs['on_top'])
        self.assertTrue(indicator.kwargs['hidden'])

    def test_dictation_events_show_move_and_hide_indicator(self):
        with patch('webview.create_window', side_effect=fake_window):
            desktop = Desktop('http://127.0.0.1:8791', self.stop, Mock(), Mock(), self.probe,
                              toggle_dictation=Mock(), work_area=lambda: (0, 0, 1920, 1040))
        desktop.activity({'type':'dictation', 'state':'recording', 'seconds':0, 'start':True, 'mic':'BRIO'})
        desktop.indicator.move.assert_called_once_with(770, 914)
        desktop.indicator.show.assert_called_once()
        for update in ({'seconds':3, 'level':.4}, {'partial':'hola'}, {'seconds':4, 'warning':'No llega sonido'}):
            desktop.activity({'type':'dictation', 'state':'recording', **update})
        desktop.indicator.show.assert_called_once()  # live updates do not touch the window
        desktop.indicator.move.assert_called_once()
        with patch('desktop.HIDE_AFTER', {'done': 0}):
            desktop.activity({'type':'dictation', 'state':'done', 'message':'Listo'})
            desktop._indicator_timer.join(1)
        desktop.indicator.hide.assert_called_once()
        self.stop.assert_not_called()

    def test_call_window_never_takes_focus(self):
        """CHG-015: the call suggestion floats bottom right and appears only with something to say."""
        with patch('webview.create_window', side_effect=fake_window) as create:
            desktop = Desktop('http://127.0.0.1:8791', self.stop, Mock(), Mock(), self.probe,
                              work_area=lambda: (0, 0, 1920, 1040))
        call = create.call_args_list[3]
        self.assertTrue(call.args[1].endswith('/static/call.html'))
        self.assertIs(call.kwargs['focus'], False)
        self.assertTrue(call.kwargs['on_top'] and call.kwargs['hidden'])
        desktop.activity({'type':'call', 'offer':{'app':'Teams'}, 'ended':None})
        desktop.call.move.assert_called_once_with(1920 - 380 - 16, 1040 - 112 - 16)
        desktop.call.show.assert_called_once()
        desktop.activity({'type':'call', 'offer':None, 'ended':None})
        desktop.call.hide.assert_called_once()
        self.stop.assert_not_called()

    def test_show_manager_route(self):
        self.desktop.show_manager('#/dictados')
        self.desktop.manager.evaluate_js.assert_called_once_with('location.hash = "#/dictados"')
        self.desktop.manager.show.assert_called_once()
        self.desktop.manager.evaluate_js.reset_mock()
        self.desktop.show_manager()  # without a route the window keeps where it was
        self.desktop.manager.evaluate_js.assert_not_called()
        with patch('webview.create_window', side_effect=fake_window) as create:
            Desktop('http://127.0.0.1:8791', self.stop, Mock(), Mock(), self.probe)
        self.assertEqual(create.call_args_list[1].args[0], 'Transcriptor')

    def test_tray_routes(self):
        items = []
        pystray = SimpleNamespace(MenuItem=lambda label, action, **kw: items.append((label, action)),
                                  Menu=lambda *a: a, Icon=Mock())
        with patch.dict('sys.modules', {'pystray': pystray}), patch('threading.Thread'):
            self.desktop.start_tray()
        labels = [label for label, _ in items if isinstance(label, str)]
        self.assertEqual(labels, ['Mostrar widget', 'Abrir reuniones', 'Abrir dictados', 'Terminar reunión', 'Salir'])
        dict(items)['Abrir dictados'](None, None)
        self.desktop.manager.evaluate_js.assert_called_with('location.hash = "#/dictados"')
        dict(items)['Abrir reuniones'](None, None)
        self.desktop.manager.evaluate_js.assert_called_with('location.hash = "#/reuniones"')

    def test_widget_close_during_meeting_keeps_recording(self):
        """CHG-017: closing the widget while recording hides it; the tray says the meeting goes on, once."""
        with patch('webview.create_window', side_effect=fake_window):
            desktop = Desktop('http://127.0.0.1:8791', self.stop, Mock(), Mock(), self.probe, capturing=lambda: True)
        desktop.tray = Mock()
        self.assertTrue(desktop.widget.events.closing.set())
        self.assertTrue(desktop.widget.events.closing.set())
        self.stop.assert_not_called()
        self.probe.assert_not_called()
        self.assertEqual(desktop.widget.hide.call_count, 2)
        desktop.tray.notify.assert_called_once_with('Ábrela desde aquí para terminarla.', 'La reunión sigue grabando')

    def test_tray_shows_recording(self):
        """CHG-017: red-dot icon and «Terminar reunión» only while a meeting is recorded or paused."""
        menu = {}
        def item(label, action, **kw):
            menu[label] = kw.get('visible')
        pystray = SimpleNamespace(MenuItem=item, Menu=lambda *a: a, Icon=Mock())
        with patch.dict('sys.modules', {'pystray': pystray}), patch('threading.Thread'):
            self.desktop.start_tray()
        tray = self.desktop.tray
        visible = menu['Terminar reunión']
        self.assertFalse(visible(None))
        self.desktop.activity({'type':'status', 'state':'recording'})
        self.assertIs(tray.icon, self.desktop.icons[True])
        self.assertTrue(visible(None))
        self.assertEqual(tray.title, 'Transcriptor · Grabando')
        self.desktop.activity({'type':'status', 'state':'paused'})
        self.assertTrue(visible(None))
        self.desktop.activity({'type':'status', 'state':'finished'})
        self.assertIs(tray.icon, self.desktop.icons[False])
        self.assertFalse(visible(None))
        tray.update_menu.assert_called()

    def test_manager_close_does_not_stop_capture(self):
        with patch('webview.event.logger.exception') as errors:
            self.assertTrue(self.desktop.manager.events.closing.set())
        errors.assert_not_called()
        self.stop.assert_not_called()
        self.desktop.manager.hide.assert_called_once()

    def test_exit_allows_both_windows_to_be_destroyed(self):
        self.desktop.exiting = True
        with patch('webview.event.logger.exception') as errors:
            self.assertFalse(self.desktop.widget.events.closing.set())
            self.assertFalse(self.desktop.manager.events.closing.set())
        errors.assert_not_called()
        self.stop.assert_not_called()


class LifespanTest(unittest.TestCase):
    def test_startup_and_shutdown_are_managed_by_lifespan(self):
        queue, probe, session, repository = Mock(), Mock(), Mock(), Mock()
        session.worker = None
        with patch.object(container,'repository',repository), patch.object(container,'probe',probe), \
             patch.object(container,'session',session), patch.object(container,'analysis_queue',queue), \
             patch.object(container,'get_analysis_queue',return_value=queue):
            with TestClient(app.app):
                repository.list.assert_called_once()
                queue.start.assert_called_once()
                self.assertIsNotNone(container.loop)
                self.assertFalse(container.shutting_down)
            queue.stop.assert_called_once()
            probe.stop.assert_called_once()
            session.stop.assert_called_once()
            self.assertIsNone(container.loop)
        container.shutting_down = False


class DialogTest(unittest.TestCase):
    def test_native_dialogs_use_file_dialog_enum(self):
        import webview
        window = Mock()
        window.create_file_dialog.return_value = None
        with patch.object(container,'window',window), patch.object(container,'desktop',None):
            preferences_api.browse_output()
            self.assertEqual(window.create_file_dialog.call_args.args[0],webview.FileDialog.FOLDER)
            dictionary_api.browse_dict()
            self.assertEqual(window.create_file_dialog.call_args.args[0],webview.FileDialog.OPEN)
            capture_api.import_model()
            self.assertEqual(window.create_file_dialog.call_args.args[0],webview.FileDialog.OPEN)
            with self.assertRaises(container.HTTPException):
                sessions_api.open_session(schemas.OpenSessionReq())
            self.assertEqual(window.create_file_dialog.call_args.args[0],webview.FileDialog.OPEN)


class WidgetGeometryTest(unittest.TestCase):
    def test_compact_restore_dpi_drag_and_idempotence(self):
        class Size:
            def __init__(self,width,height):self.Width,self.Height=width,height
        class Point:
            def __init__(self,x,y):self.X,self.Y=x,y
        class Form:
            def __init__(self,scale):
                self.DeviceDpi=round(96*scale)
                self.MinimumSize=Size(round(300*scale),round(360*scale))
                self.MaximumSize=Size(0,0)
                self.Size=Size(round(440*scale),round(620*scale))
                self.Location=Point(100,100)
            @property
            def Width(self):return self.Size.Width
            @property
            def Height(self):return self.Size.Height
            @property
            def Left(self):return self.Location.X
            @property
            def Top(self):return self.Location.Y
            def Invoke(self,callback):callback()
        area=SimpleNamespace(Left=0,Top=0,Right=2000,Bottom=1600,Width=2000,Height=1600)
        modules={'System':SimpleNamespace(Action=lambda fn:fn),
                 'System.Drawing':SimpleNamespace(Size=Size,Point=Point),
                 'System.Windows.Forms':SimpleNamespace(Screen=SimpleNamespace(FromControl=lambda form:SimpleNamespace(WorkingArea=area)))}
        for scale in (1,1.5,2):
            with self.subTest(scale=scale),patch('webview.create_window',side_effect=fake_window),patch.dict('sys.modules',modules):
                shell=Desktop('http://localhost',Mock(),Mock(),Mock(),Mock())
                form=Form(scale);shell.widget.native=form
                self.assertTrue(shell.set_compact(True))
                self.assertEqual((form.Width,form.Height),(round(320*scale),round(64*scale)))
                shell.set_compact(True)
                form.Location=Point(500,400)
                shell.set_compact(False)
                self.assertEqual((form.Width,form.Height),(round(440*scale),round(620*scale)))
                self.assertEqual((form.Left,form.Top),(500,min(400,1600-round(620*scale))))
                shell.set_compact(False)
                self.assertEqual((form.Width,form.Height),(round(440*scale),round(620*scale)))
                shell.set_compact(True)
                form.Location=Point(9000,9000)
                shell.set_compact(False)
                self.assertLessEqual(form.Left+form.Width,area.Right)
                self.assertLessEqual(form.Top+form.Height,area.Bottom)


class UpdateTest(unittest.TestCase):
    """CHG-021: no stale scripts after an update, and /info says when the code changed while running."""

    def test_pages_and_scripts_are_revalidated(self):
        client = TestClient(app.app)
        for route in ('/', '/manager', '/static/session.js', '/static/update-check.js'):
            with self.subTest(route=route):
                self.assertEqual(client.get(route).headers.get('cache-control'), 'no-cache')
        self.assertNotIn('cache-control', client.get('/sources').headers)

    def test_info_reports_a_stale_server(self):
        client = TestClient(app.app)
        info = client.get('/info').json()
        self.assertEqual(info['version'], container.STARTED_VERSION)
        self.assertFalse(info['stale'])
        with patch.object(container, 'STARTED_VERSION', 'antes'):
            self.assertTrue(client.get('/info').json()['stale'])


if __name__ == '__main__':
    unittest.main()
