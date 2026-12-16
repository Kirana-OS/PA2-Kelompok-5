#!/usr/bin/env python3
import os, re, sys, glob, math, shlex, signal, cairo, configparser, subprocess, gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib, Pango

PID_FILE = "/tmp/loka-launcher.pid"
if os.path.isfile(PID_FILE):
    try:
        old = int(open(PID_FILE).read().strip())
        if old != os.getpid(): os.kill(old, signal.SIGUSR1); sys.exit(0)
    except Exception: pass
open(PID_FILE, "w").write(str(os.getpid()))

CSS = b"""
.launcher-win, .launcher-win.background { background: #071124; background-image: none; }
entry.search-box { background-image: none; border-image: none; outline: none; background-color: rgba(16,32,60,0.90);
  color: #f8fafc; border: 1.5px solid rgba(125,211,252,0.48); border-radius: 99px; padding: 8px 18px; font-size: 13px; box-shadow: none; }
button.app-tile { background: transparent; background-image: none; border-image: none; outline: none; border: 1px solid transparent; border-radius: 18px; padding: 8px 4px; box-shadow: none; }
button.app-tile:hover { background-color: rgba(255,255,255,0.14); border-color: rgba(186,230,253,0.42); }
label.app-name { color: #f8fafc; font-weight: 600; font-size: 11px; text-shadow: 0 1px 4px rgba(0,0,0,0.85); }
button.nav-arrow, button.close-pill { background-image: none; border-image: none; outline: none; background-color: rgba(15,32,60,0.85);
  color: #e0f2fe; border: 1px solid rgba(125,211,252,0.40); border-radius: 99px; min-width: 36px; min-height: 36px; font-weight: bold; box-shadow: none; }
button.page-dot { background-image: none; border-image: none; outline: none; background-color: rgba(148,163,184,0.45); border: none; border-radius: 99px; min-width: 9px; min-height: 9px; padding: 0; margin: 0 4px; box-shadow: none; }
button.page-dot.dot-active { background-image: linear-gradient(90deg,#0284c7,#38bdf8); min-width: 26px; }
"""

def make_blur(sw, sh):
    wp = None
    for c in [os.path.expanduser("~/.config/loka/current-wallpaper.png"), os.path.expanduser("~/PA2-Kelompok-5/assets/wallpapers/loka-flagship-logo.png")]:
        if os.path.isfile(c): wp = c; break
    if not wp: return None
    cache = os.path.expanduser("~/.cache/loka-blur.png")
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    if not os.path.isfile(cache) or os.path.getmtime(wp) > os.path.getmtime(cache):
        pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(wp, sw, sh, False)
        b = pb.scale_simple(max(1, sw // 22), max(1, sh // 22), GdkPixbuf.InterpType.BILINEAR).scale_simple(sw, sh, GdkPixbuf.InterpType.BILINEAR)
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, sw, sh); cr = cairo.Context(surf)
        cr.set_source_surface(Gdk.cairo_surface_create_from_pixbuf(b, 1, None), 0, 0); cr.paint()
        cr.set_source_rgba(0.03, 0.07, 0.15, 0.50); cr.paint(); surf.write_to_png(cache)
    return Gdk.cairo_surface_create_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(cache, sw, sh, False), 1, None)

def load_apps():
    seen, items = set(), []
    for d in (os.path.expanduser("~/.local/share/applications"), "/usr/share/applications"):
        for fp in sorted(glob.glob(os.path.join(d, "*.desktop"))):
            cp = configparser.ConfigParser(interpolation=None, strict=False)
            try:
                cp.read(fp, encoding="utf-8"); e = cp["Desktop Entry"]
                if e.get("Type") != "Application" or e.get("NoDisplay", "").lower() == "true" or e.get("Hidden", "").lower() == "true": continue
                name = e.get("Name", "").strip(); cmd = re.sub(r"%[a-zA-Z]", "", e.get("Exec", "")).strip()
                if name and cmd and name not in seen and name != "Semua Aplikasi":
                    seen.add(name); items.append((name, e.get("Icon", "application-x-executable").strip(), cmd))
            except Exception: pass
    return sorted(items, key=lambda x: x[0].lower())

COLS, ROWS = 8, 3
PER_PAGE = COLS * ROWS

class LokaLauncher(Gtk.Window):
    def __init__(self):
        super().__init__(title="Loka Launcher")
        v = self.get_screen().get_rgba_visual()
        if v: self.set_visual(v)
        self.set_app_paintable(True); self.set_decorated(False); self.set_resizable(False); self.set_keep_above(True); self.set_skip_taskbar_hint(True); self.set_skip_pager_hint(True)
        g = (Gdk.Display.get_default().get_primary_monitor() or Gdk.Display.get_default().get_monitor(0)).get_geometry()
        self.gx, self.gy, self.sw, self.sh = g.x, g.y, g.width, g.height
        self.set_size_request(self.sw, self.sh); self.move(self.gx, self.gy); self.resize(self.sw, self.sh); self.fullscreen()
        self.connect("realize", self.fit_screen); self.connect("map-event", self.fit_screen)
        self.grid_w = max(760, self.sw - 176); self.grid_h = max(310, int(self.sh * 0.56))
        self.cell_w, self.cell_h = self.grid_w / COLS, self.grid_h / ROWS
        self.blur_surf = make_blur(self.sw, self.sh)
        self.ease = 0.0; self.mode = "open"; self.step = 0; self.timer_id = None; self.pending_cmd = None
        self.page_target = 0; self.page_pos = 0.0; self.num_pages = 1
        p = Gtk.CssProvider(); p.load_from_data(CSS); Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, 900)
        self.get_style_context().add_class("launcher-win"); self.connect("draw", self.on_draw)
        self.add_events(Gdk.EventMask.SCROLL_MASK | Gdk.EventMask.KEY_PRESS_MASK)
        self.connect("scroll-event", self.on_scroll); self.connect("key-press-event", self.on_key)
        bg = Gtk.EventBox(); bg.set_visible_window(False); bg.connect("button-press-event", lambda *_: self.close_anim(None)); self.add(bg)
        self.root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14); self.root.set_margin_top(28); self.root.set_margin_bottom(24); bg.add(self.root)
        top = Gtk.Box(spacing=10); self.search = Gtk.SearchEntry(placeholder_text="Ketik untuk mencari aplikasi...")
        self.search.get_style_context().add_class("search-box"); self.search.set_size_request(400, -1); self.search.connect("search-changed", lambda *_: self.apply_filter())
        cb = Gtk.Button(label="✕"); cb.get_style_context().add_class("close-pill"); cb.connect("clicked", lambda *_: self.close_anim(None))
        top.pack_start(Gtk.Box(), True, True, 0); top.pack_start(self.search, False, False, 0); top.pack_start(Gtk.Box(), True, True, 0); top.pack_end(cb, False, False, 24)
        self.root.pack_start(top, False, False, 0)
        mid = Gtk.Box(spacing=10); mid.set_halign(Gtk.Align.CENTER); mid.set_valign(Gtk.Align.CENTER)
        self.btn_prev = Gtk.Button(label="‹"); self.btn_prev.get_style_context().add_class("nav-arrow"); self.btn_prev.set_can_focus(False); self.btn_prev.connect("clicked", lambda *_: self.set_page(self.page_target - 1))
        self.fixed = Gtk.Layout(); self.fixed.set_size_request(self.grid_w, self.grid_h); self.fixed.set_size(self.grid_w, self.grid_h)
        self.btn_next = Gtk.Button(label="›"); self.btn_next.get_style_context().add_class("nav-arrow"); self.btn_next.set_can_focus(False); self.btn_next.connect("clicked", lambda *_: self.set_page(self.page_target + 1))
        mid.pack_start(self.btn_prev, False, False, 0); mid.pack_start(self.fixed, False, False, 0); mid.pack_start(self.btn_next, False, False, 0); self.root.pack_start(mid, True, True, 0)
        self.dots_box = Gtk.Box(spacing=2); self.dots_box.set_halign(Gtk.Align.CENTER); self.root.pack_start(self.dots_box, False, False, 0)
        theme = Gtk.IconTheme.get_default(); sz = 48 if self.sh >= 760 else 40; self.all_tiles = []
        for name, icon, cmd in load_apps():
            tile = Gtk.Button(); tile.get_style_context().add_class("app-tile"); tile.set_size_request(int(self.cell_w - 10), int(self.cell_h - 10))
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6); box.set_valign(Gtk.Align.CENTER)
            lbl = Gtk.Label(label=name); lbl.get_style_context().add_class("app-name"); lbl.set_ellipsize(Pango.EllipsizeMode.END); lbl.set_max_width_chars(13)
            try: pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(icon, sz, sz, True) if os.path.isfile(icon) else theme.load_icon(icon, sz, Gtk.IconLookupFlags.FORCE_SIZE)
            except Exception: pb = theme.load_icon("application-x-executable", sz, 0)
            box.pack_start(Gtk.Image.new_from_pixbuf(pb), False, False, 0); box.pack_start(lbl, False, False, 0)
            tile.add(box); tile.app_name = name; tile.app_cmd = cmd; tile.connect("clicked", lambda _, c=cmd: self.close_anim(c)); self.fixed.put(tile, 0, 0); self.all_tiles.append(tile)
        self.filtered = list(self.all_tiles); self.rebuild_dots()
        signal.signal(signal.SIGUSR1, lambda *_: GLib.idle_add(self.toggle_open)); self.open_now()

    def fit_screen(self, *_):
        self.move(self.gx, self.gy); self.resize(self.sw, self.sh); self.fullscreen()
        if self.get_window(): self.get_window().move_resize(self.gx, self.gy, self.sw, self.sh)

    def apply_filter(self):
        q = self.search.get_text().strip().lower(); self.filtered = [t for t in self.all_tiles if q in t.app_name.lower()]
        for t in self.all_tiles:
            if t not in self.filtered: t.hide()
        self.page_target = 0; self.page_pos = 0.0; self.rebuild_dots(); self.run_loop()

    def rebuild_dots(self):
        for c in self.dots_box.get_children(): self.dots_box.remove(c)
        self.num_pages = max(1, math.ceil(len(self.filtered) / PER_PAGE)); self.page_target = min(self.page_target, self.num_pages - 1)
        for i in range(self.num_pages):
            d = Gtk.Button(); d.set_can_focus(False); d.get_style_context().add_class("page-dot")
            if i == self.page_target: d.get_style_context().add_class("dot-active")
            d.connect("clicked", lambda _, t=i: self.set_page(t)); self.dots_box.pack_start(d, False, False, 0)
        self.dots_box.set_visible(self.num_pages > 1); self.dots_box.show_all()

    def set_page(self, target):
        target = max(0, min(self.num_pages - 1, target))
        if target != self.page_target: self.page_target = target; self.rebuild_dots(); self.run_loop()

    def on_scroll(self, _, e):
        if e.direction in (Gdk.ScrollDirection.DOWN, Gdk.ScrollDirection.RIGHT): self.set_page(self.page_target + 1)
        elif e.direction in (Gdk.ScrollDirection.UP, Gdk.ScrollDirection.LEFT): self.set_page(self.page_target - 1)
        return True

    def on_key(self, _, e):
        k = Gdk.keyval_name(e.keyval)
        if k == "Escape": self.close_anim(None); return True
        if k in ("Return", "KP_Enter") and self.filtered: self.close_anim(self.filtered[0].app_cmd); return True
        if not self.search.get_text():
            if k == "Right": self.set_page(self.page_target + 1); return True
            if k == "Left": self.set_page(self.page_target - 1); return True
        return False

    def on_draw(self, _, cr):
        cr.set_operator(cairo.OPERATOR_SOURCE); cr.set_source_rgb(0.03, 0.07, 0.14); cr.paint()
        if self.blur_surf: cr.set_operator(cairo.OPERATOR_OVER); cr.set_source_surface(self.blur_surf, 0, 0); cr.paint()
        return False

    def run_loop(self):
        if not self.timer_id: self.timer_id = GLib.timeout_add(16, self.tick)


    def tick(self):
        busy = False
        if self.mode == "open":
            self.step += 1; t = min(1.0, self.step / 10.0); self.ease = 1.0 - (1.0 - t) ** 3
            if t < 1.0: busy = True
            else: self.mode = "idle"
        elif self.mode == "close":
            self.step += 1; t = min(1.0, self.step / 8.0); self.ease = (1.0 - t) ** 2
            if t >= 1.0:
                self.timer_id = None; self.hide()
                if self.pending_cmd: subprocess.Popen(shlex.split(self.pending_cmd), start_new_session=True)
                return False
            busy = True
        if abs(self.page_target - self.page_pos) > 0.004: self.page_pos += (self.page_target - self.page_pos) * 0.28; busy = True
        else: self.page_pos = float(self.page_target)
        Gtk.Widget.set_opacity(self, self.ease); y_off = int((1.0 - self.ease) * 36)
        for idx, tile in enumerate(self.filtered):
            p_idx = idx // PER_PAGE
            if abs(p_idx - self.page_pos) > 1.1:
                if tile.get_visible(): tile.hide()
                continue
            slot = idx % PER_PAGE; r, c = slot // COLS, slot % COLS
            self.fixed.move(tile, int((p_idx - self.page_pos) * self.grid_w + c * self.cell_w + 5), int(r * self.cell_h + 5 + y_off))
            if not tile.get_visible(): tile.show_all()
        if not busy: self.timer_id = None
        return busy

    def open_now(self):
        self.search.set_text(""); self.page_target = 0; self.page_pos = 0.0; self.mode = "open"; self.step = 0; self.ease = 0.05
        self.show_all(); self.fit_screen(); self.present(); self.search.grab_focus(); self.run_loop()

    def close_anim(self, cmd):
        if self.mode == "close": return
        self.pending_cmd = cmd; self.mode = "close"; self.step = 0; self.run_loop()

    def toggle_open(self):
        self.close_anim(None) if (self.get_visible() and self.mode != "close") else self.open_now()
        return False

LokaLauncher(); Gtk.main()
