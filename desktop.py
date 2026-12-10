"""Two native windows, one tray icon and explicit application shutdown."""
import json
import threading

INDICATOR = (380, 78)
CALL = (380, 112)  # CHG-015: «Llamada de Teams detectada · Grabar / Ahora no»
HIDE_AFTER = {'done': 1.5, 'empty': 4, 'cancelled': 1.5, 'error': 5}


class WidgetBridge:
    """Only geometry is exposed to the recording page."""
    def __init__(self, desktop):
        self._desktop = desktop

    def set_widget_compact(self, enabled):
        return self._desktop.set_compact(enabled is True)


class Desktop:
    def __init__(self, url, stop_capture, drain_capture, stop_analysis, stop_probe,
                 toggle_dictation=None, dictation_label=lambda: 'Ctrl+D', work_area=lambda: None,
                 capturing=lambda: False):
        import webview
        self.capturing = capturing
        self.capture_state = 'ready'
        self._told_hidden = False
        self.toggle_dictation, self.dictation_label, self.work_area = toggle_dictation, dictation_label, work_area
        self._indicator_timer = None
        self.stop_capture, self.drain_capture = stop_capture, drain_capture
        self.stop_analysis, self.stop_probe = stop_analysis, stop_probe
        self.exiting = False
        self._compact = False
        self._expanded_size = None
        self._expanded_max = None
        self.widget = webview.create_window('Transcriptor', url, width=360, height=540,
                                           min_size=(300,360), resizable=True, frameless=True,
                                           easy_drag=False, background_color='#1c1f24', js_api=WidgetBridge(self))
        self.manager = webview.create_window('Transcriptor', url + '/manager', width=1100,
                                            height=760, min_size=(760,500), hidden=True,
                                            background_color='#171b22', text_select=True)
        # Event handlers must return a hashable value (bool/None), never the
        # dict returned by the capture API. pywebview collects results in a set.
        # Floating dictation indicator: never takes focus, so the text lands where the user is typing.
        self.indicator = webview.create_window('Dictado', url + '/static/indicator.html', width=INDICATOR[0],
                                              height=INDICATOR[1], frameless=True, on_top=True, focus=False,
                                              hidden=True, resizable=False, easy_drag=False,
                                              background_color='#1c1f24')
        # Call suggestion (CHG-015): bottom right, on top, never takes the focus away from the call.
        self.call = webview.create_window('Llamada', url + '/static/call.html', width=CALL[0], height=CALL[1],
                                          frameless=True, on_top=True, focus=False, hidden=True, resizable=False,
                                          easy_drag=False, background_color='#1c1f24')
        self.widget.events.closing += self.close_widget
        self.manager.events.closing += self.close_manager
        self.tray = None

    def set_compact(self, enabled):
        form = self.widget.native
        if form is None or self.exiting:
            return False
        from System import Action
        from System.Drawing import Size, Point
        from System.Windows.Forms import Screen
        def apply():
            if enabled == self._compact:
                return
            scale = form.DeviceDpi / 96.0
            if enabled:
                self._expanded_size = (form.Width / scale, form.Height / scale)
                self._expanded_max = form.MaximumSize
                form.MinimumSize = Size(0,0)
                form.MaximumSize = Size(0,0)
                target = Size(round(320*scale),round(64*scale))
                form.Size = target
                form.MinimumSize = target
                form.MaximumSize = target
            else:
                form.MinimumSize = Size(0,0)
                form.MaximumSize = self._expanded_max or Size(0,0)
                width,height = self._expanded_size or (360,540)
                form.Size = Size(round(max(300,width)*scale),round(max(360,height)*scale))
                form.MinimumSize = Size(round(300*scale),round(360*scale))
            area = Screen.FromControl(form).WorkingArea
            if not enabled:
                form.Size = Size(min(form.Width,max(round(300*scale),area.Width)),
                                 min(form.Height,max(round(360*scale),area.Height)))
            form.Location = Point(max(area.Left,min(form.Left,area.Right-form.Width)),
                                  max(area.Top,min(form.Top,area.Bottom-form.Height)))
            self._compact = enabled
        form.Invoke(Action(apply))
        return True

    def show_widget(self, *_):
        self.widget.show()
        self.widget.restore()

    def show_manager(self, route=None):
        # route is a hash already validated by the API (#/reuniones, #/dictados…); json.dumps keeps it a JS string.
        if isinstance(route, str) and route.startswith('#/'):
            self.manager.evaluate_js('location.hash = ' + json.dumps(route))
        self.manager.show()
        self.manager.restore()

    def open_meetings(self, *_):
        self.show_manager('#/reuniones')

    def open_dictations(self, *_):
        self.show_manager('#/dictados')

    def hide_widget_recording(self):
        # CHG-017: closing the widget during a meeting hides it; the meeting goes on in the tray.
        self.widget.hide()
        if self.tray and not self._told_hidden:
            self._told_hidden = True
            try:
                self.tray.notify('Ábrela desde aquí para terminarla.', 'La reunión sigue grabando')
            except Exception:
                pass  # Windows may have notifications disabled.

    def close_widget(self):
        if self.exiting:
            return True
        if self.capturing():
            self.hide_widget_recording()
            return False
        self.stop_capture()
        self.stop_probe()
        self.widget.hide()
        return False

    def close_manager(self):
        if self.exiting:
            return True
        self.stop_probe()
        self.manager.hide()
        return False

    def start_tray(self):
        import pystray
        from PIL import Image, ImageDraw
        def icon(recording):
            image = Image.new('RGBA', (64,64), '#1c1f24')
            draw = ImageDraw.Draw(image)
            draw.ellipse((17,17,47,47), fill='#2bb3ff')
            if recording:  # CHG-017: a red dot while a meeting is being recorded
                draw.ellipse((38,38,62,62), fill='#e5484d', outline='#1c1f24', width=3)
            return image
        self.icons = {False: icon(False), True: icon(True)}
        self.tray = pystray.Icon('transcriptor', self.icons[False], 'Transcriptor · Listo', pystray.Menu(
            pystray.MenuItem('Mostrar widget', self.show_widget, default=True),
            pystray.MenuItem('Abrir reuniones', self.open_meetings),
            pystray.MenuItem('Abrir dictados', self.open_dictations),
            pystray.MenuItem(lambda item: f'Dictar ({self.dictation_label()})', self.dictate,
                             visible=self.toggle_dictation is not None),
            pystray.MenuItem('Terminar reunión', self.finish_meeting,
                             visible=lambda item: self.capture_state in ('recording', 'paused')),
            pystray.MenuItem('Salir', self.exit)))
        threading.Thread(target=self.tray.run, daemon=True).start()

    def finish_meeting(self, *_):
        threading.Thread(target=self.stop_capture, daemon=True).start()

    def capture_activity(self, state):
        if state == self.capture_state:
            return
        self.capture_state = state
        if state not in ('recording', 'paused'):
            self._told_hidden = False
        if self.tray:
            try:
                self.tray.icon = self.icons[state in ('recording', 'paused')]
                self.tray.update_menu()
            except Exception:
                pass  # the tray is cosmetic: never break the capture for it

    def call_activity(self, message):
        if message.get('offer') or message.get('ended'):
            area = self.work_area()
            if area:
                left, top, right, bottom = area
                self.call.move(right - CALL[0] - 16, bottom - CALL[1] - 16)
            self.call.show()
        else:
            self.call.hide()

    def dictate(self, *_):
        if self.toggle_dictation:
            threading.Thread(target=self.toggle_dictation, daemon=True).start()

    def dictation_activity(self, message):
        state = message.get('state')
        if state == 'retranscribed':
            return  # history work from the manager, not live dictation
        if self._indicator_timer:
            self._indicator_timer.cancel()
            self._indicator_timer = None
        if state == 'recording' and not message.get('start'):
            return  # level, timer and preview updates belong to the page, not the window
        if state == 'recording':
            area = self.work_area()
            if area:
                left, top, right, bottom = area
                self.indicator.move(left + (right - left - INDICATOR[0]) // 2, bottom - INDICATOR[1] - 48)
        self.indicator.show()
        if state in HIDE_AFTER:
            self._indicator_timer = threading.Timer(HIDE_AFTER[state], self.indicator.hide)
            self._indicator_timer.daemon = True
            self._indicator_timer.start()
        if self.tray:
            labels = {'recording':'Dictando', 'transcribing':'Transcribiendo dictado', 'pasting':'Pegando dictado'}
            self.tray.title = 'Transcriptor · ' + labels.get(state, 'Listo')

    def activity(self, message):
        if message.get('type') == 'status' and message.get('state'):
            self.capture_activity(message['state'])
        if message.get('type') == 'call':
            if not self.exiting:
                self.call_activity(message)
            return
        if message.get('type') == 'dictation':
            if not self.exiting:
                self.dictation_activity(message)
            return
        if not self.tray:
            return
        if message.get('type') == 'analysis':
            labels = {'pending':'Análisis pendiente', 'running':'Analizando', 'completed':'Análisis completado',
                      'error':'Error de análisis', 'interrupted':'Análisis interrumpido'}
            self.tray.title = 'Transcriptor · ' + labels.get(message.get('state'), 'Listo')
        elif message.get('type') == 'status' and message.get('state'):
            labels = {'recording':'Grabando', 'paused':'En pausa', 'finishing':'Terminando',
                      'starting':'Iniciando', 'finished':'Listo', 'ready':'Listo'}
            self.tray.title = 'Transcriptor · ' + labels.get(message['state'], 'Listo')

    def notify(self, state):
        if self.tray:
            try:
                self.tray.notify('Análisis completado' if state == 'completed' else 'No se pudo completar el análisis. Revisa Reuniones.', 'Transcriptor')
            except Exception:
                pass  # Windows may have notifications disabled.

    def exit(self, *_):
        if self.exiting:
            return
        self.exiting = True
        def shutdown():
            self.stop_analysis()
            self.stop_probe()
            self.stop_capture()
            self.drain_capture()
            self.stop_analysis()
            if self.tray:
                self.tray.stop()
            self.manager.destroy()
            self.indicator.destroy()
            self.widget.destroy()
        threading.Thread(target=shutdown, daemon=True).start()
