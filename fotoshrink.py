"""Fotoshrink: bewusst dateisystemschreibfreies Sichtungsgerüst."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import os
import queue
import re
import tempfile
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageDraw, ImageOps, ImageTk, UnidentifiedImageError


def find_photos(folder):
    """JPEGs im gewählten Ordner natürlich und deterministisch sortieren."""
    def key(path):
        parts = re.split(r'(\d+)', path.name.casefold())
        return ([int(p) if p.isdigit() else p for p in parts], path.name)
    return sorted((p for p in Path(folder).iterdir()
                   if p.is_file() and p.suffix.lower() in ('.jpg', '.jpeg')), key=key)


def load_photo(path):
    with Image.open(path) as image:
        image = ImageOps.exif_transpose(image)
        size = image.size
        # Die Vorschau begrenzt den Speicherbedarf nach dem Dekodieren.
        image.thumbnail((3000, 3000), Image.Resampling.LANCZOS)
        return image.convert('RGB'), size


def validate_settings(resolution, targets, discard_key, confirm_key):
    try:
        resolution = int(resolution)
        if resolution < 1:
            raise ValueError
    except (ValueError, TypeError):
        raise ValueError('Die Auflösung muss eine positive Pixelzahl sein.')
    keys = [target['key'].strip().upper() for target in targets]
    discard_key = discard_key.strip().upper()
    if any(len(key) != 1 or not key.isascii() or not key.isalpha() for key in keys + [discard_key]):
        raise ValueError('Ziel- und Aussortieren-Tasten müssen einzelne Buchstaben A–Z sein.')
    if len(set(keys + [discard_key])) != len(keys) + 1:
        raise ValueError('Jede Ziel- und Aussortieren-Taste darf nur einmal belegt sein.')
    if any(not target['name'].strip() for target in targets):
        raise ValueError('Bitte für jedes Ziel einen Namen angeben.')
    if confirm_key not in ('SPACE', 'RETURN'):
        raise ValueError('Bitte Leertaste oder Enter zum Bestätigen wählen.')
    return resolution


def settings_path():
    return Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'Fotoshrink' / 'einstellungen.json'


def save_settings(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    name = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as file:
            name = file.name
            json.dump(data, file, ensure_ascii=False, indent=2)
            file.flush()
            os.fsync(file.fileno())
        os.replace(name, path)
    finally:
        if name and os.path.exists(name):
            os.unlink(name)


def load_settings(path):
    with path.open(encoding='utf-8') as file:
        data = json.load(file)
    if not isinstance(data, dict):
        raise ValueError('Das Einstellungsformat ist ungültig.')
    targets = data['targets']
    if not isinstance(targets, list):
        raise ValueError('Die Zielliste ist ungültig.')
    for target in targets:
        if not isinstance(target, dict) or any(not isinstance(target.get(key), str) for key in ('name', 'key', 'folder')):
            raise ValueError('Ein Ziel ist ungültig.')
    for key in ('source', 'discard_folder', 'discard_key', 'confirm_key'):
        if not isinstance(data.get(key), str):
            raise ValueError('Eine Einstellung ist ungültig.')
    data['resolution'] = validate_settings(data['resolution'], targets, data['discard_key'], data['confirm_key'])
    for target in targets:
        target['key'] = target['key'].strip().upper()
    data['discard_key'] = data['discard_key'].strip().upper()
    return data


class ReviewState:
    def __init__(self, photos):
        self.photos = photos
        self.index = 0
        self.records = {}
        self.selected = set()

    def move(self, delta):
        self.index = max(0, min(len(self.photos) - 1, self.index + delta))
        self.selected = set(self.records.get(self.photos[self.index], ())) - {'__discarded__'} if self.photos else set()

    def confirm(self):
        if not self.photos or not self.selected:
            return False
        self.records[self.photos[self.index]] = frozenset(self.selected)
        self.move(1)
        return True


BG = '#111719'
PANEL = '#1b2422'
FG = '#edf4ed'
MUTED = '#9baaa4'
GREEN = '#b4d5ae'


def auto_scrollbar(scrollbar, first, last):
    scrollbar.set(first, last)
    if float(first) <= 0.0 and float(last) >= 1.0:
        scrollbar.pack_forget()
    elif not scrollbar.winfo_manager():
        scrollbar.pack(side='right', fill='y', before=scrollbar.master.winfo_children()[0])


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Fotoshrink – Praxistest')
        icon = Image.new('RGBA', (32, 32), '#30463a')
        draw = ImageDraw.Draw(icon)
        draw.rounded_rectangle((3, 5, 28, 27), radius=3, fill='#b4d5ae')
        draw.ellipse((18, 8, 23, 13), fill='#edf4ed')
        draw.polygon([(5, 24), (12, 14), (17, 20), (20, 17), (27, 24)], fill='#30463a')
        self.window_icon = ImageTk.PhotoImage(icon)
        self.iconphoto(True, self.window_icon)
        self.geometry('1200x760')
        self.minsize(850, 600)
        self.configure(bg=BG)
        self.state_data = ReviewState([])
        self.targets = [{'name': name, 'key': key, 'folder': ''} for key, name in [('F', 'Familie'), ('R', 'Reise'), ('B', 'Beste Fotos')]]
        self.resolution = 2560
        self.discard_key = 'D'
        self.discard_folder = ''
        self.confirm_key = 'SPACE'
        self.source = ''
        self.startup_error = ''
        try:
            data = load_settings(settings_path())
            self.targets = data['targets']
            self.resolution = data['resolution']
            self.discard_key = data['discard_key']
            self.discard_folder = data['discard_folder']
            self.confirm_key = data['confirm_key']
            self.source = data['source']
        except FileNotFoundError:
            pass
        except (OSError, ValueError, TypeError, KeyError) as exc:
            self.startup_error = f'Einstellungen konnten nicht geladen werden: {exc}'
        self.executor = ThreadPoolExecutor(max_workers=1)
        self.results = queue.Queue()
        self.generation = 0
        self.photo = None
        self.tk_photo = None
        self.zoom = 1.0
        self.offset = [0, 0]
        self.drag = None
        self.build()
        if self.source:
            self.open_source(self.source)
        if self.startup_error:
            self.status.config(text=self.startup_error)
        self.bind_class('ReviewKeys', '<Key>', self.keypress)
        self.bindtags(('ReviewKeys',) + self.bindtags())
        self.canvas.bindtags(('ReviewKeys',) + self.canvas.bindtags())
        self.after_idle(self.canvas.focus_set)
        self.protocol('WM_DELETE_WINDOW', self.close)
        self.after(100, self.poll)

    def label(self, parent, text='', **kwargs):
        return tk.Label(parent, text=text, bg=kwargs.pop('bg', BG), fg=kwargs.pop('fg', FG), font=kwargs.pop('font', ('Segoe UI', 10)), **kwargs)

    def button(self, parent, text, command, **kwargs):
        button = tk.Button(parent, text=text, command=command, bg=kwargs.pop('bg', '#303c37'), fg=kwargs.pop('fg', FG), activebackground='#40584a', activeforeground=FG, relief='flat', padx=12, pady=8, font=('Segoe UI', 10), **kwargs)
        button.bindtags(('ReviewKeys',) + button.bindtags())
        return button

    def build(self):
        header = tk.Frame(self, bg='#171e1e', padx=24, pady=12)
        header.pack(fill='x')
        self.label(header, 'foto shrink  ·  PRAXISTEST', bg='#171e1e', font=('Segoe UI', 15, 'bold')).pack(side='left')
        self.button(header, '⚙ Einstellungen', self.settings).pack(side='right')
        self.label(header, 'Praxistest', bg='#171e1e', fg=MUTED).pack(side='right', padx=16)
        body = tk.Frame(self, bg=BG)
        body.pack(fill='both', expand=True)
        side = tk.Frame(body, bg=PANEL, width=300, padx=22, pady=20)
        side.pack(side='right', fill='y')
        side.pack_propagate(False)
        stage = tk.Frame(body, bg=BG, padx=24, pady=20)
        stage.pack(side='left', fill='both', expand=True)
        top = tk.Frame(stage, bg=BG)
        top.pack(fill='x')
        self.label(top, 'SICHTUNG  ·  Wohin mit diesem Foto?', font=('Segoe UI', 13, 'bold')).pack(side='left')
        self.position = self.label(top, '0 / 0', fg=MUTED)
        self.position.pack(side='right')
        self.canvas = tk.Canvas(stage, bg='#1f2925', highlightthickness=0)
        self.canvas.pack(fill='both', expand=True, pady=15)
        self.canvas.bind('<Configure>', lambda e: self.render_image())
        self.canvas.bind('<MouseWheel>', self.wheel)
        self.canvas.bind('<ButtonPress-1>', self.press)
        self.canvas.bind('<B1-Motion>', self.pan)
        nav = tk.Frame(stage, bg=BG)
        nav.pack(fill='x')
        self.info = self.label(nav, 'Bitte einen Quellordner auswählen.', anchor='w', justify='left')
        self.info.pack(side='left', fill='x', expand=True)
        self.button(nav, '← Zurück', lambda: self.move(-1)).pack(side='left', padx=3)
        self.button(nav, 'Weiter →', lambda: self.move(1)).pack(side='left', padx=3)
        self.button(nav, 'Einpassen  0', self.fit).pack(side='left', padx=3)
        self.label(stage, '○ unbearbeitet   ·   ✓ simuliert bestätigt   ·   Mausrad: Zoom   ·   Ziehen: Verschieben', fg=MUTED, anchor='w').pack(fill='x', pady=(12, 0))
        self.label(side, 'DEIN FORTSCHRITT', bg=PANEL, fg=GREEN, font=('Segoe UI', 10, 'bold')).pack(anchor='w')
        self.progress_label = self.label(side, '0 von 0 simuliert', bg=PANEL, font=('Segoe UI', 14, 'bold'))
        self.progress_label.pack(anchor='w', pady=(8, 4))
        self.progress = ttk.Progressbar(side, maximum=100)
        self.progress.pack(fill='x', pady=8)
        self.label(side, 'ZIELE AUSWÄHLEN', bg=PANEL, fg=GREEN, font=('Segoe UI', 10, 'bold')).pack(anchor='w', pady=(18, 8))
        target_area = tk.Frame(side, bg=PANEL)
        target_area.pack(fill='both', expand=True)
        target_canvas = tk.Canvas(target_area, bg=PANEL, highlightthickness=0, height=150)
        target_canvas.bindtags(('ReviewKeys',) + target_canvas.bindtags())
        scrollbar = ttk.Scrollbar(target_area, orient='vertical', command=target_canvas.yview)
        scrollbar.pack(side='right', fill='y')
        target_canvas.pack(side='left', fill='both', expand=True)
        target_canvas.configure(yscrollcommand=lambda first, last: auto_scrollbar(scrollbar, first, last))
        self.targets_frame = tk.Frame(target_canvas, bg=PANEL)
        window = target_canvas.create_window((0, 0), window=self.targets_frame, anchor='nw')
        self.targets_frame.bind('<Configure>', lambda event: target_canvas.configure(scrollregion=target_canvas.bbox('all')))
        target_canvas.bind('<Configure>', lambda event: target_canvas.itemconfigure(window, width=event.width))
        self.target_buttons = []
        self.rebuild_targets()
        self.confirm_button = self.button(side, '', self.confirm, bg=GREEN, fg='#17261b')
        self.confirm_button.pack(fill='x', pady=(18, 5))
        self.discard_button = self.button(side, '', self.discard, fg='#e9a596')
        self.discard_button.pack(fill='x', pady=5)
        self.label(side, 'Nur Simulation: Keine Dateien werden kopiert, verändert oder aussortiert. Der Fortschritt gilt nur für diese Sitzung.', bg=PANEL, fg=MUTED, wraplength=250, justify='left', anchor='w').pack(fill='x', pady=8)
        self.status = self.label(side, 'Quellordner in den Einstellungen wählen.', bg=PANEL, fg=GREEN, wraplength=250, justify='left', anchor='w')
        self.status.pack(fill='x', pady=5)
        self.refresh()

    def rebuild_targets(self):
        for button in self.target_buttons:
            button.destroy()
        self.target_buttons = []
        for index in range(len(self.targets)):
            button = self.button(self.targets_frame, '', lambda i=index: self.toggle(self.targets[i]['key']), anchor='w')
            button.pack(fill='x', pady=2)
            self.target_buttons.append(button)

    def settings(self):
        dialog = tk.Toplevel(self)
        dialog.title('Einstellungen – Praxistest')
        dialog.minsize(850, 500)
        dialog.transient(self)
        dialog.grab_set()
        frame = ttk.Frame(dialog, padding=16)
        frame.pack(fill='both', expand=True)
        ttk.Label(frame, text='Ordner, Tasten und Ausgabe einrichten').grid(row=0, column=0, columnspan=4, sticky='w', pady=(0, 12))
        source_row = ttk.Frame(frame)
        source_row.grid(row=9, column=0, columnspan=4, sticky='ew', pady=(12, 0))
        source = tk.StringVar(value=self.source)
        ttk.Label(source_row, text='Quellordner').pack(side='left', padx=(0, 12))
        ttk.Entry(source_row, textvariable=source, width=50).pack(side='left', fill='x', expand=True)
        ttk.Button(source_row, text='Wählen …', command=lambda: browse(source)).pack(side='left', padx=(6, 0))
        ttk.Label(frame, text='Maximale lange Bildseite (Pixel)').grid(row=1, column=0, sticky='w')
        resolution = tk.StringVar(value=str(self.resolution))
        ttk.Entry(frame, textvariable=resolution, width=12).grid(row=1, column=1, sticky='w')
        rows = []
        def browse(variable):
            folder = filedialog.askdirectory(parent=dialog, title='Ordner auswählen', mustexist=True)
            if folder:
                variable.set(folder)
        targets_box = ttk.LabelFrame(frame, text='Ziele', padding=8)
        targets_box.grid(row=2, column=0, columnspan=4, sticky='ew', pady=(12, 0))
        ttk.Label(targets_box, text='Alias                         Taste    Zielordner').pack(anchor='w')
        target_canvas = tk.Canvas(targets_box, width=790, height=155, highlightthickness=0)
        target_scroll = ttk.Scrollbar(targets_box, orient='vertical', command=target_canvas.yview)
        target_scroll.pack(side='right', fill='y')
        target_canvas.pack(side='left', fill='both', expand=True)
        target_canvas.configure(yscrollcommand=lambda first, last: auto_scrollbar(target_scroll, first, last))
        rows_frame = ttk.Frame(target_canvas)
        rows_window = target_canvas.create_window((0, 0), window=rows_frame, anchor='nw')
        rows_frame.bind('<Configure>', lambda event: target_canvas.configure(scrollregion=target_canvas.bbox('all')))
        target_canvas.bind('<Configure>', lambda event: target_canvas.itemconfigure(rows_window, width=event.width))
        def add_row(target=None):
            target = target or {'name': '', 'key': '', 'folder': ''}
            values = {key: tk.StringVar(value=target[key]) for key in ('name', 'key', 'folder')}
            row = ttk.Frame(rows_frame)
            row.pack(fill='x', pady=2)
            item = (values, target.get('key'), row)
            rows.append(item)
            for column, (key, width) in enumerate((('name', 18), ('key', 5), ('folder', 25))):
                ttk.Entry(row, textvariable=values[key], width=width).grid(row=0, column=column, sticky='ew', padx=(0, 6))
            row.columnconfigure(2, weight=1)
            ttk.Button(row, text='Wählen …', command=lambda: browse(values['folder'])).grid(row=0, column=3)
            def remove():
                rows.remove(item)
                row.destroy()
            ttk.Button(row, text='Entfernen', command=remove).grid(row=0, column=4, padx=(6, 0))
        for target in self.targets:
            add_row(target)
        ttk.Button(frame, text='+ Ziel hinzufügen', command=add_row).grid(row=3, column=0, sticky='w', pady=(6, 0))
        ttk.Label(frame, text='Aussortieren: Taste und Auffangordner').grid(row=6, column=0, sticky='w', pady=(14, 2))
        discard_key = tk.StringVar(value=self.discard_key)
        discard_folder = tk.StringVar(value=self.discard_folder)
        ttk.Entry(frame, textvariable=discard_key, width=6).grid(row=6, column=1, sticky='w', pady=(14, 2))
        ttk.Entry(frame, textvariable=discard_folder, width=40).grid(row=6, column=2, sticky='ew', padx=(0, 6), pady=(14, 2))
        ttk.Button(frame, text='Wählen …', command=lambda: browse(discard_folder)).grid(row=6, column=3, pady=(14, 2))
        ttk.Label(frame, text='Bestätigen mit').grid(row=7, column=0, sticky='w', pady=12)
        confirm = tk.StringVar(value='Leertaste' if self.confirm_key == 'SPACE' else 'Enter')
        ttk.Combobox(frame, textvariable=confirm, values=('Leertaste', 'Enter'), state='readonly', width=12).grid(row=7, column=1, sticky='w')
        def save():
            targets = [{key: value.get().strip() for key, value in values.items()} for values, _, _ in rows]
            confirm_key = 'SPACE' if confirm.get() == 'Leertaste' else 'RETURN'
            try:
                pixels = validate_settings(resolution.get(), targets, discard_key.get(), confirm_key)
            except ValueError as exc:
                messagebox.showerror('Ungültige Einstellungen', str(exc), parent=dialog)
                return
            data = {'targets': targets, 'resolution': pixels, 'discard_key': discard_key.get().strip().upper(),
                    'discard_folder': discard_folder.get().strip(), 'confirm_key': confirm_key, 'source': source.get().strip()}
            try:
                save_settings(settings_path(), data)
            except OSError as exc:
                messagebox.showerror('Speichern fehlgeschlagen', f'Die Einstellungen konnten nicht gespeichert werden: {exc}', parent=dialog)
                return
            for target in targets:
                target['key'] = target['key'].upper()
            mapping = {old_key: target['key'] for (_, old_key, _), target in zip(rows, targets) if old_key}
            def remap(keys):
                return {mapping[k] for k in keys if k in mapping} | ({'__discarded__'} if '__discarded__' in keys else set())
            self.state_data.records = {path: frozenset(remap(keys)) for path, keys in self.state_data.records.items() if remap(keys)}
            self.state_data.selected = remap(self.state_data.selected)
            self.targets = targets
            self.rebuild_targets()
            self.resolution = pixels
            self.discard_key = discard_key.get().strip().upper()
            self.discard_folder = discard_folder.get().strip()
            self.confirm_key = confirm_key
            source_changed = self.source != data['source']
            self.source = data['source']
            self.refresh()
            dialog.destroy()
            self.after_idle(self.canvas.focus_set)
            if source_changed:
                self.open_source(self.source)
        ttk.Button(frame, text='Speichern', command=save).grid(row=10, column=3, sticky='e', pady=(10, 0))
        def cancel():
            dialog.destroy()
            self.after_idle(self.canvas.focus_set)
        dialog.protocol('WM_DELETE_WINDOW', cancel)
        ttk.Button(frame, text='Abbrechen', command=cancel).grid(row=10, column=2, sticky='e', padx=6, pady=(10, 0))
        frame.columnconfigure(2, weight=1)

    def discard(self):
        if not self.state_data.photos:
            return
        self.state_data.records[self.state_data.photos[self.state_data.index]] = frozenset({'__discarded__'})
        self.state_data.move(1)
        self.status.config(text='Aussortieren simuliert; das Original bleibt unverändert.')
        self.show_current()

    def open_source(self, folder):
        if not folder:
            self.state_data = ReviewState([])
            self.show_current()
            self.status.config(text='Quellordner in den Einstellungen wählen.')
            return
        try:
            photos = find_photos(folder)
        except OSError as exc:
            self.state_data = ReviewState([])
            self.show_current()
            self.status.config(text=f'Ordner kann nicht gelesen werden: {exc}')
            return
        self.state_data = ReviewState(photos)
        self.status.config(text=f'{len(photos)} JPEG-Dateien gefunden. Nur dieser Ordner wird durchsucht.')
        self.show_current()

    def show_current(self):
        self.generation += 1
        self.photo = None
        self.fit()
        self.refresh()
        if not self.state_data.photos:
            self.info.config(text='Keine JPEG-Dateien im gewählten Ordner.')
            return
        path = self.state_data.photos[self.state_data.index]
        self.info.config(text=f'{path.name}\nBild wird geladen …')
        generation = self.generation
        future = self.executor.submit(load_photo, path)
        future.add_done_callback(lambda f: self.results.put((generation, path, f)))

    def poll(self):
        try:
            while True:
                generation, path, future = self.results.get_nowait()
                if generation != self.generation:
                    continue
                try:
                    self.photo, size = future.result()
                    self.info.config(text=f'{path.name}\n{path.parent.name} · {size[0]} × {size[1]} Pixel')
                    self.render_image()
                except (OSError, ValueError, UnidentifiedImageError) as exc:
                    self.info.config(text=f'{path.name}\nBild kann nicht angezeigt werden: {exc}')
                    self.status.config(text='Bild nicht lesbar. Mit Weiter zum nächsten Foto.')
        except queue.Empty:
            pass
        self.after(100, self.poll)

    def render_image(self):
        self.canvas.delete('all')
        if self.photo is None:
            self.canvas.create_text(max(1, self.canvas.winfo_width())//2, max(1, self.canvas.winfo_height())//2, text='Foto auswählen oder laden …', fill=MUTED, font=('Segoe UI', 12))
            return
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        scale = min(w / self.photo.width, h / self.photo.height) * self.zoom
        # Beschränkung verhindert übergroße temporäre Tk-Bitmaps.
        scale = min(scale, 5000 / max(self.photo.size))
        size = (max(1, int(self.photo.width * scale)), max(1, int(self.photo.height * scale)))
        self.tk_photo = ImageTk.PhotoImage(self.photo.resize(size, Image.Resampling.BILINEAR))
        self.canvas.create_image(w//2 + self.offset[0], h//2 + self.offset[1], image=self.tk_photo)

    def fit(self):
        self.zoom = 1.0
        self.offset = [0, 0]
        self.render_image()

    def wheel(self, event):
        self.zoom = max(1.0, min(5.0, self.zoom * (1.2 if event.delta > 0 else 1/1.2)))
        if self.zoom == 1:
            self.offset = [0, 0]
        self.render_image()

    def press(self, event):
        self.canvas.focus_set()
        self.drag = (event.x, event.y)

    def pan(self, event):
        if self.drag and self.zoom > 1:
            self.offset[0] += event.x - self.drag[0]
            self.offset[1] += event.y - self.drag[1]
            self.drag = (event.x, event.y)
            self.render_image()

    def toggle(self, key):
        if not self.state_data.photos:
            return
        selected = self.state_data.selected
        selected.remove(key) if key in selected else selected.add(key)
        self.refresh()

    def confirm(self):
        if self.state_data.confirm():
            self.status.config(text='Auswahl simuliert bestätigt; keine Dateien verändert.')
            self.show_current()
        else:
            self.status.config(text='Bitte mindestens ein Ziel auswählen.')

    def move(self, delta):
        if self.state_data.photos:
            self.state_data.move(delta)
            self.show_current()

    def refresh(self):
        state = self.state_data
        total = len(state.photos)
        marker = '' if not total else (' ×' if '__discarded__' in state.records.get(state.photos[state.index], ()) else ' ✓' if state.photos[state.index] in state.records else ' ○')
        self.position.config(text=f'{state.index + 1 if total else 0} / {total}{marker}')
        self.progress_label.config(text=f'{len(state.records)} von {total} simuliert')
        self.progress['value'] = len(state.records) / total * 100 if total else 0
        for index, button in enumerate(self.target_buttons):
            target = self.targets[index]
            active = target['key'] in state.selected
            button.config(text=f"{target['key']}    {target['name']}    {'✓' if active else '○'}", bg='#30463a' if active else '#303c37')
        self.confirm_button.config(text=f"Auswahl simuliert bestätigen  {'Leertaste' if self.confirm_key == 'SPACE' else 'Enter'}")
        self.discard_button.config(text=f'Aussortieren simulieren  {self.discard_key}')

    def keypress(self, event):
        if event.widget.winfo_toplevel() is not self or event.state & 0x4:
            return
        key = event.keysym.upper()
        target_keys = {target['key'] for target in self.targets}
        if key in target_keys:
            self.toggle(key)
        elif key == self.confirm_key:
            self.confirm()
        elif key == self.discard_key:
            self.discard()
        elif key == 'LEFT':
            self.move(-1)
        elif key == 'RIGHT':
            self.move(1)
        elif key in ('0', 'KP_0'):
            self.fit()
        else:
            return
        return 'break'

    def close(self):
        self.executor.shutdown(wait=False, cancel_futures=True)
        self.destroy()


if __name__ == '__main__':
    App().mainloop()
