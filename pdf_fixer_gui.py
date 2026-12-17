#!/usr/bin/env python3
"""
PDF-fixer – grafisk brukargrensesnitt med førehandsvising.

Start:  .venv/bin/python pdf_fixer_gui.py [fil.pdf]
        (eller dobbeltklikk på «Start PDF-fixer.command»)
"""
import os
import sys
from dataclasses import replace

import pymupdf
from PySide6.QtCore import Qt, QTimer, QRectF, QPointF, QSize, Signal
from PySide6.QtGui import QImage, QPainter, QColor, QPen, QAction, QKeySequence, QIcon, QPixmap
from PySide6.QtWidgets import (
    QTabWidget, QListWidget, QListWidgetItem, QListView,
    QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QFormLayout,
    QGroupBox, QDoubleSpinBox, QSpinBox, QCheckBox, QPushButton, QLabel,
    QFileDialog, QMessageBox, QScrollArea, QProgressDialog, QSplitter, QToolBar,
)

import pdf_ops

PREVIEW_DPI = 100
THUMB_H = 220  # høgd på miniatyrar i «Alle sider»
EDGE_GRAB_PX = 10


def pixmap_to_qimage(pix: pymupdf.Pixmap) -> QImage:
    return QImage(pix.samples, pix.width, pix.height, pix.stride,
                  QImage.Format.Format_RGB888).copy()


def fit_rect(img_w, img_h, area: QRectF) -> QRectF:
    if img_w <= 0 or img_h <= 0:
        return QRectF()
    scale = min(area.width() / img_w, area.height() / img_h)
    w, h = img_w * scale, img_h * scale
    return QRectF(area.x() + (area.width() - w) / 2,
                  area.y() + (area.height() - h) / 2, w, h)


# ---------------------------------------------------------------- visingar
class OriginalView(QWidget):
    """Viser originalsida med beskjeringa markert. Kantane kan dragast med musa."""
    edgeDragged = Signal(str, float)  # ("left"/"top"/"right"/"bottom", prosent)
    areaDrawn = Signal(float, float, float, float)  # brøkdelar x0, y0, x1, y1
    areaRemoveRequested = Signal(int)  # indeks i lista over viste område

    def __init__(self):
        super().__init__()
        self.image = None
        self.crop = None  # (l, t, r, b) brøkdelar, eller None
        self.split = False
        self.areas = []           # viste kvitt-ut-område (brøkdelar)
        self.draw_enabled = False
        self._drag = None
        self._rubber = None       # (startpunkt, notid punkt) medan ein teiknar
        self.setMouseTracking(True)
        self.setMinimumSize(250, 250)

    def set_page(self, image, crop, split, areas=(), draw_enabled=False):
        self.image, self.crop, self.split = image, crop, split
        self.areas, self.draw_enabled = list(areas), draw_enabled
        self.update()

    def _area_rect(self, a):
        r = self._img_rect()
        return QRectF(QPointF(r.left() + a[0] * r.width(), r.top() + a[1] * r.height()),
                      QPointF(r.left() + a[2] * r.width(), r.top() + a[3] * r.height()))

    def _to_frac(self, pos: QPointF):
        r = self._img_rect()
        return (min(1, max(0, (pos.x() - r.left()) / r.width())),
                min(1, max(0, (pos.y() - r.top()) / r.height())))

    def _img_rect(self):
        if self.image is None:
            return QRectF()
        return fit_rect(self.image.width(), self.image.height(),
                        QRectF(self.rect()).adjusted(12, 12, -12, -12))

    def _edges(self):
        r = self._img_rect()
        l, t, rr, b = self.crop or (0, 0, 0, 0)
        return {
            "left": r.left() + r.width() * l,
            "right": r.right() - r.width() * rr,
            "top": r.top() + r.height() * t,
            "bottom": r.bottom() - r.height() * b,
        }

    def _edge_at(self, pos: QPointF):
        if self.image is None:
            return None
        r = self._img_rect()
        if not r.adjusted(-EDGE_GRAB_PX, -EDGE_GRAB_PX, EDGE_GRAB_PX, EDGE_GRAB_PX).contains(pos):
            return None
        e = self._edges()
        best, dist = None, EDGE_GRAB_PX
        for name in ("left", "right"):
            d = abs(pos.x() - e[name])
            if d <= dist:
                best, dist = name, d
        for name in ("top", "bottom"):
            d = abs(pos.y() - e[name])
            if d <= dist:
                best, dist = name, d
        return best

    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(60, 60, 64))
        if self.image is None:
            p.setPen(QColor(200, 200, 200))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                       "Opne ein PDF (⌘O) eller dra ei fil hit")
            return
        r = self._img_rect()
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.drawImage(r, self.image)

        if self.crop is not None:
            e = self._edges()
            keep = QRectF(QPointF(e["left"], e["top"]), QPointF(e["right"], e["bottom"]))
            shade = QColor(220, 40, 40, 110)
            p.fillRect(QRectF(r.left(), r.top(), r.width(), keep.top() - r.top()), shade)
            p.fillRect(QRectF(r.left(), keep.bottom(), r.width(), r.bottom() - keep.bottom()), shade)
            p.fillRect(QRectF(r.left(), keep.top(), keep.left() - r.left(), keep.height()), shade)
            p.fillRect(QRectF(keep.right(), keep.top(), r.right() - keep.right(), keep.height()), shade)
            p.setPen(QPen(QColor(30, 120, 255), 2, Qt.PenStyle.DashLine))
            p.drawRect(keep)
        else:
            keep = r

        # kvitt-ut-område: kvitt med grøn kant
        for a in self.areas:
            ar = self._area_rect(a).intersected(r)
            p.fillRect(ar, QColor(255, 255, 255))
            p.setPen(QPen(QColor(0, 170, 80), 2))
            p.drawRect(ar)
        if self._rubber:
            p.setPen(QPen(QColor(0, 170, 80), 2, Qt.PenStyle.DashLine))
            p.fillRect(QRectF(*self._rubber).normalized(), QColor(255, 255, 255, 160))
            p.drawRect(QRectF(*self._rubber).normalized())

        if self.split:
            x = (keep.left() + keep.right()) / 2
            p.setPen(QPen(QColor(255, 170, 0), 2, Qt.PenStyle.DashDotLine))
            p.drawLine(QPointF(x, keep.top()), QPointF(x, keep.bottom()))

    def _area_at(self, pos):
        for k in reversed(range(len(self.areas))):
            if self._area_rect(self.areas[k]).contains(pos):
                return k
        return None

    def mousePressEvent(self, ev):
        pos = ev.position()
        if ev.button() == Qt.MouseButton.RightButton:
            k = self._area_at(pos)
            if k is not None:
                self.areaRemoveRequested.emit(k)
            return
        self._drag = self._edge_at(pos) if self.crop is not None else None
        if self._drag is None and self.draw_enabled and self.image is not None \
                and self._img_rect().contains(pos):
            self._rubber = (pos, pos)

    def mouseReleaseEvent(self, ev):
        self._drag = None
        if self._rubber:
            a, b = self._rubber
            self._rubber = None
            (x0, y0), (x1, y1) = self._to_frac(a), self._to_frac(b)
            x0, x1 = sorted((x0, x1))
            y0, y1 = sorted((y0, y1))
            if x1 - x0 > 0.005 and y1 - y0 > 0.005:
                self.areaDrawn.emit(x0, y0, x1, y1)
            self.update()

    def mouseMoveEvent(self, ev):
        pos = ev.position()
        if self._rubber:
            self._rubber = (self._rubber[0], pos)
            self.update()
            return
        if self._drag:
            r = self._img_rect()
            if self._drag == "left":
                v = (pos.x() - r.left()) / r.width()
            elif self._drag == "right":
                v = (r.right() - pos.x()) / r.width()
            elif self._drag == "top":
                v = (pos.y() - r.top()) / r.height()
            else:
                v = (r.bottom() - pos.y()) / r.height()
            self.edgeDragged.emit(self._drag, max(0.0, min(90.0, v * 100)))
            return
        edge = self._edge_at(pos) if self.crop is not None else None
        if edge in ("left", "right"):
            self.setCursor(Qt.CursorShape.SizeHorCursor)
        elif edge in ("top", "bottom"):
            self.setCursor(Qt.CursorShape.SizeVerCursor)
        elif self.draw_enabled and self._img_rect().contains(pos):
            self.setCursor(Qt.CursorShape.CrossCursor)
        else:
            self.unsetCursor()


class ResultView(QWidget):
    """Viser sida/sidene som kjem ut av den valde originalsida."""

    def __init__(self):
        super().__init__()
        self.images = []
        self.message = ""
        self.setMinimumSize(250, 250)

    def set_result(self, images, message=""):
        self.images, self.message = images, message
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(60, 60, 64))
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        area = QRectF(self.rect()).adjusted(12, 12, -12, -32)
        if self.images:
            gap = 16
            n = len(self.images)
            slot_w = (area.width() - gap * (n - 1)) / n
            # same skala for alle, slik at storleiken kan samanliknast
            scale = min(min(slot_w / im.width(), area.height() / im.height())
                        for im in self.images)
            for k, im in enumerate(self.images):
                slot = QRectF(area.x() + k * (slot_w + gap), area.y(), slot_w, area.height())
                w, h = im.width() * scale, im.height() * scale
                target = QRectF(slot.x() + (slot.width() - w) / 2,
                                slot.y() + (slot.height() - h) / 2, w, h)
                p.drawImage(target, im)
                p.setPen(QPen(QColor(0, 0, 0), 1))
                p.drawRect(target)
        if self.message:
            p.setPen(QColor(230, 230, 230))
            flag = Qt.AlignmentFlag.AlignHCenter | (
                Qt.AlignmentFlag.AlignBottom if self.images else Qt.AlignmentFlag.AlignVCenter)
            p.drawText(QRectF(self.rect()).adjusted(8, 8, -8, -8), flag, self.message)


# ---------------------------------------------------------------- hovudvindauge
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PDF-fixer")
        self.resize(1400, 860)
        self.setAcceptDrops(True)

        self.doc = None
        self.path = None
        self.page_index = 0
        self.orig_cache = {}
        self.erase_areas = []  # brøkdelar i koordinatane til side 1, 3, 5 …

        self._timer = QTimer(self, singleShot=True, interval=150)
        self._timer.timeout.connect(self.update_result)

        # «Alle sider»: byggjer miniatyrar éi originalside om gongen, så GUI-et ikkje frys
        self._ov_queue = []
        self._ov_settings = None
        self._ov_dirty = True
        self._ov_counts = [0, 0]  # sider ut, blanke fjerna
        self._ov_debounce = QTimer(self, singleShot=True, interval=400)
        self._ov_debounce.timeout.connect(self.start_overview)
        self._ov_tick = QTimer(self, interval=0)
        self._ov_tick.timeout.connect(self._overview_step)

        self._build_toolbar()
        self._build_ui()
        self.refresh()

    # ---------- oppbygging
    def _build_toolbar(self):
        tb = QToolBar()
        tb.setMovable(False)
        self.addToolBar(tb)
        open_act = QAction("Opne PDF …", self, shortcut=QKeySequence.StandardKey.Open)
        open_act.triggered.connect(self.open_dialog)
        self.save_act = QAction("Lagre PDF …", self, shortcut=QKeySequence.StandardKey.Save)
        self.save_act.triggered.connect(self.save_dialog)
        tb.addAction(open_act)
        tb.addAction(self.save_act)
        tb.addSeparator()
        self.file_label = QLabel("")
        tb.addWidget(self.file_label)

    def _dspin(self, lo, hi, step, val, suffix="", decimals=1):
        sb = QDoubleSpinBox()
        sb.setRange(lo, hi)
        sb.setSingleStep(step)
        sb.setDecimals(decimals)
        sb.setValue(val)
        sb.setSuffix(suffix)
        sb.valueChanged.connect(self.settings_changed)
        return sb

    def _group(self, title, checked=False):
        g = QGroupBox(title)
        g.setCheckable(True)
        g.setChecked(checked)
        g.toggled.connect(self.settings_changed)
        return g

    def _build_ui(self):
        # --- innstillingar (venstre)
        panel = QWidget()
        col = QVBoxLayout(panel)

        self.g_erase = self._group("Kvitt ut område (t.d. spiral)")
        v = QVBoxLayout(self.g_erase)
        info = QLabel("Teikn ein firkant over spiralen i «Original». "
                      "Området blir kvitt på <b>alle</b> sider. Høgreklikk på ein firkant for å fjerne han.")
        info.setWordWrap(True)
        v.addWidget(info)
        self.erase_mirror = QCheckBox("Spegelvend på partalssider\n(spiralen byter side på s. 2, 4, 6 …)")
        self.erase_mirror.toggled.connect(self.settings_changed)
        v.addWidget(self.erase_mirror)
        row = QHBoxLayout()
        undo = QPushButton("Angre siste")
        undo.clicked.connect(self.undo_area)
        clear = QPushButton("Fjern alle")
        clear.clicked.connect(self.clear_areas)
        row.addWidget(undo)
        row.addWidget(clear)
        v.addLayout(row)
        self.erase_count = QLabel()
        self.erase_count.setStyleSheet("color: gray;")
        v.addWidget(self.erase_count)

        self.g_crop = self._group("1. Beskjer")
        f = QFormLayout(self.g_crop)
        self.crop_top = self._dspin(0, 90, 0.5, 0, " %")
        self.crop_bottom = self._dspin(0, 90, 0.5, 0, " %")
        self.crop_left = self._dspin(0, 90, 0.5, 0, " %")
        self.crop_right = self._dspin(0, 90, 0.5, 0, " %")
        f.addRow("Fjern frå topp:", self.crop_top)
        f.addRow("Fjern frå botn:", self.crop_bottom)
        f.addRow("Fjern frå venstre:", self.crop_left)
        f.addRow("Fjern frå høgre:", self.crop_right)
        self.crop_mirror = QCheckBox("Spegelvend på partalssider\n(byt venstre/høgre på s. 2, 4, 6 …)")
        self.crop_mirror.toggled.connect(self.settings_changed)
        f.addRow(self.crop_mirror)
        reset = QPushButton("Nullstill")
        reset.clicked.connect(self.reset_crop)
        f.addRow(reset)
        hint = QLabel("Tips: dra i dei blå kantane i førehandsvisinga.")
        hint.setWordWrap(True)
        hint.setStyleSheet("color: gray;")
        f.addRow(hint)

        self.g_split = self._group("2. Del i to (venstre / høgre)")
        QVBoxLayout(self.g_split).addWidget(QLabel("Kvar side blir til to sider."))

        self.g_a4 = self._group("3. Tilpass til A4")
        f = QFormLayout(self.g_a4)
        self.a4_margin = self._dspin(0, 40, 1, 0, " mm", 0)
        f.addRow("Marg:", self.a4_margin)

        self.g_blank = self._group("4. Fjern blanke sider")
        f = QFormLayout(self.g_blank)
        self.blank_tol = self._dspin(90, 100, 0.1, 99.5, " % kvitt", 1)
        f.addRow("Blank når minst:", self.blank_tol)

        self.g_enh = self._group("5. Forbetre klarheit (gråskala)")
        f = QFormLayout(self.g_enh)
        self.contrast = self._dspin(0.5, 4, 0.1, 1.5, "", 1)
        self.sharpness = self._dspin(0, 5, 0.1, 2.0, "", 1)
        self.enh_dpi = QSpinBox()
        self.enh_dpi.setRange(72, 600)
        self.enh_dpi.setSingleStep(50)
        self.enh_dpi.setValue(200)
        self.enh_dpi.setSuffix(" dpi")
        self.enh_dpi.valueChanged.connect(self.settings_changed)
        f.addRow("Kontrast:", self.contrast)
        f.addRow("Skarpheit:", self.sharpness)
        f.addRow("Oppløysing:", self.enh_dpi)

        for g in (self.g_erase, self.g_crop, self.g_split, self.g_a4, self.g_blank, self.g_enh):
            col.addWidget(g)
        col.addStretch()

        scroll = QScrollArea()
        scroll.setWidget(panel)
        scroll.setWidgetResizable(True)

        hint_all = QLabel("Innstillingane gjeld <b>alle</b> sider. Når du er nøgd, "
                          "trykk «Lagre PDF». Sjå fana «Alle sider» for å kontrollere heile resultatet.")
        hint_all.setWordWrap(True)
        self.save_btn = QPushButton("💾  Lagre PDF …")
        self.save_btn.setMinimumHeight(44)
        self.save_btn.setStyleSheet(
            "QPushButton { font-size: 15px; font-weight: bold; background: #2b7de9; color: white;"
            " border-radius: 6px; } QPushButton:disabled { background: #9bb; }"
            " QPushButton:hover:enabled { background: #1f6ad0; }")
        self.save_btn.clicked.connect(self.save_dialog)

        left = QWidget()
        lv = QVBoxLayout(left)
        lv.setContentsMargins(0, 0, 0, 0)
        lv.addWidget(scroll, 1)
        lv.addWidget(hint_all)
        lv.addWidget(self.save_btn)
        left.setMinimumWidth(300)
        left.setMaximumWidth(380)

        # --- førehandsvising (høgre)
        self.orig_view = OriginalView()
        self.orig_view.edgeDragged.connect(self.edge_dragged)
        self.orig_view.areaDrawn.connect(self.add_area)
        self.orig_view.areaRemoveRequested.connect(self.remove_area)
        self.result_view = ResultView()

        def titled(title, w):
            box = QWidget()
            v = QVBoxLayout(box)
            v.setContentsMargins(0, 0, 0, 0)
            lbl = QLabel(f"<b>{title}</b>")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            v.addWidget(lbl)
            v.addWidget(w, 1)
            return box

        split = QSplitter()
        split.addWidget(titled("Original", self.orig_view))
        split.addWidget(titled("Resultat", self.result_view))

        nav = QHBoxLayout()
        self.prev_btn = QPushButton("◀ Førre")
        self.next_btn = QPushButton("Neste ▶")
        self.prev_btn.clicked.connect(lambda: self.goto(self.page_index - 1))
        self.next_btn.clicked.connect(lambda: self.goto(self.page_index + 1))
        self.page_label = QLabel()
        self.page_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        nav.addWidget(self.prev_btn)
        nav.addWidget(self.page_label, 1)
        nav.addWidget(self.next_btn)

        single = QWidget()
        rv = QVBoxLayout(single)
        rv.addWidget(split, 1)
        rv.addLayout(nav)

        overview = QWidget()
        ov = QVBoxLayout(overview)
        self.ov_label = QLabel()
        ov.addWidget(self.ov_label)
        self.ov_list = QListWidget()
        self.ov_list.setViewMode(QListView.ViewMode.IconMode)
        self.ov_list.setResizeMode(QListView.ResizeMode.Adjust)
        self.ov_list.setMovement(QListView.Movement.Static)
        self.ov_list.setIconSize(QSize(THUMB_H, THUMB_H))
        self.ov_list.setSpacing(8)
        self.ov_list.setGridSize(QSize(THUMB_H + 24, THUMB_H + 44))
        self.ov_list.setStyleSheet("QListWidget { background: #3c3c40; color: #eee; }")
        self.ov_list.itemDoubleClicked.connect(self._overview_open)
        ov.addWidget(self.ov_list, 1)
        tip = QLabel("Dobbeltklikk på ei side for å opne ho i «Éi side».")
        tip.setStyleSheet("color: gray;")
        ov.addWidget(tip)

        self.tabs = QTabWidget()
        self.tabs.addTab(single, "Éi side")
        self.tabs.addTab(overview, "Alle sider")
        self.tabs.currentChanged.connect(self._tab_changed)

        central = QWidget()
        h = QHBoxLayout(central)
        h.addWidget(left)
        h.addWidget(self.tabs, 1)
        self.setCentralWidget(central)

    # ---------- innstillingar
    def settings(self) -> pdf_ops.Settings:
        return pdf_ops.Settings(
            erase_enabled=self.g_erase.isChecked(),
            erase_areas=list(self.erase_areas),
            erase_mirror_even=self.erase_mirror.isChecked(),
            crop_enabled=self.g_crop.isChecked(),
            crop_top=self.crop_top.value(),
            crop_bottom=self.crop_bottom.value(),
            crop_left=self.crop_left.value(),
            crop_right=self.crop_right.value(),
            crop_mirror_even=self.crop_mirror.isChecked(),
            split_enabled=self.g_split.isChecked(),
            a4_enabled=self.g_a4.isChecked(),
            a4_margin_mm=self.a4_margin.value(),
            blank_enabled=self.g_blank.isChecked(),
            blank_tolerance=self.blank_tol.value(),
            enhance_enabled=self.g_enh.isChecked(),
            contrast=self.contrast.value(),
            sharpness=self.sharpness.value(),
            enhance_dpi=self.enh_dpi.value(),
        )

    def _mirrored_here(self):
        return self.erase_mirror.isChecked() and self.page_index % 2 == 1

    def add_area(self, x0, y0, x1, y1):
        if self._mirrored_here():
            x0, x1 = 1 - x1, 1 - x0
        self.erase_areas.append((x0, y0, x1, y1))
        self.settings_changed()

    def remove_area(self, k):
        if 0 <= k < len(self.erase_areas):
            del self.erase_areas[k]  # viste område har same rekkjefølgje
            self.settings_changed()

    def undo_area(self):
        if self.erase_areas:
            self.erase_areas.pop()
            self.settings_changed()

    def clear_areas(self):
        self.erase_areas.clear()
        self.settings_changed()

    def reset_crop(self):
        for sb in (self.crop_top, self.crop_bottom, self.crop_left, self.crop_right):
            sb.setValue(0)

    def edge_dragged(self, edge, value):
        if not self.g_crop.isChecked():
            self.g_crop.setChecked(True)
        # på spegelvende sider styrer venstre kant «høgre»-verdien og omvendt
        if self.crop_mirror.isChecked() and self.page_index % 2 == 1 and edge in ("left", "right"):
            edge = "right" if edge == "left" else "left"
        {"left": self.crop_left, "right": self.crop_right,
         "top": self.crop_top, "bottom": self.crop_bottom}[edge].setValue(round(value * 2) / 2)

    def settings_changed(self, *_):
        self.refresh_original()
        self._timer.start()
        self._ov_dirty = True
        if self.tabs.currentIndex() == 1:
            self._ov_debounce.start()

    # ---------- «Alle sider»
    def _tab_changed(self, idx):
        if idx == 1 and self._ov_dirty:
            self.start_overview()

    def start_overview(self):
        self._ov_tick.stop()
        self.ov_list.clear()
        self._ov_dirty = False
        if not self.doc:
            self.ov_label.setText("Ingen PDF opna.")
            return
        s = self.settings()
        # lågare oppløysing på klarheit-filteret gjer miniatyrane raske
        self._ov_settings = replace(s, enhance_dpi=min(s.enhance_dpi, 72))
        self._ov_queue = list(range(len(self.doc)))
        self._ov_counts = [0, 0]
        self._ov_tick.start()

    def _overview_step(self):
        if not self._ov_queue:
            self._ov_tick.stop()
            out_n, blank_n = self._ov_counts
            txt = f"{len(self.doc)} sider inn → <b>{out_n} sider i den lagra fila</b>"
            if blank_n:
                txt += f" ({blank_n} blanke fjerna)"
            self.ov_label.setText(txt)
            return
        i = self._ov_queue.pop(0)
        self.ov_label.setText(f"Lagar oversikt … side {i + 1} av {len(self.doc)}")
        try:
            out, removed = pdf_ops.process(self.doc, self._ov_settings, pages=[i])
        except Exception as e:
            self._ov_tick.stop()
            self.ov_label.setText(f"⚠ {e}")
            return
        for k, pg in enumerate(out):
            z = THUMB_H / max(pg.rect.width, pg.rect.height)
            img = pixmap_to_qimage(pg.get_pixmap(matrix=pymupdf.Matrix(z, z), alpha=False))
            label = f"s. {i + 1}" + (f" ({'venstre' if k == 0 else 'høgre'})" if len(out) == 2 else "")
            item = QListWidgetItem(QIcon(QPixmap.fromImage(img)), label)
            item.setData(Qt.ItemDataRole.UserRole, i)
            self.ov_list.addItem(item)
        for _ in removed:
            blank = QPixmap(int(THUMB_H * 0.7), THUMB_H)
            blank.fill(QColor(90, 90, 95))
            item = QListWidgetItem(QIcon(blank), f"s. {i + 1}: blank, fjerna")
            item.setData(Qt.ItemDataRole.UserRole, i)
            self.ov_list.addItem(item)
        self._ov_counts[0] += len(out)
        self._ov_counts[1] += len(removed)

    def _overview_open(self, item):
        self.goto(item.data(Qt.ItemDataRole.UserRole))
        self.tabs.setCurrentIndex(0)

    # ---------- fil
    def open_dialog(self):
        path, _ = QFileDialog.getOpenFileName(self, "Opne PDF", os.path.dirname(self.path or ""),
                                              "PDF (*.pdf)")
        if path:
            self.load(path)

    def load(self, path):
        try:
            doc = pdf_ops.load(path)
            if not doc.is_pdf or len(doc) == 0:
                raise ValueError("Fila er ikkje ein PDF med sider.")
        except Exception as e:
            QMessageBox.critical(self, "Kunne ikkje opne", str(e))
            return
        self.doc, self.path = doc, path
        self.orig_cache.clear()
        self.page_index = 0
        self.file_label.setText(f"  {os.path.basename(path)}  ({len(doc)} sider)")
        self._ov_dirty = True
        if self.tabs.currentIndex() == 1:
            self.start_overview()
        self.refresh()

    def save_dialog(self):
        if not self.doc:
            return
        base, _ = os.path.splitext(self.path)
        path, _ = QFileDialog.getSaveFileName(self, "Lagre som", base + "_fixed.pdf", "PDF (*.pdf)")
        if not path:
            return
        if os.path.abspath(path) == os.path.abspath(self.path):
            QMessageBox.warning(self, "Vel eit anna namn",
                                "Du kan ikkje skrive over originalfila medan ho er open.")
            return

        dlg = QProgressDialog("Behandlar sider …", "Avbryt", 0, len(self.doc), self)
        dlg.setWindowModality(Qt.WindowModality.WindowModal)
        dlg.setMinimumDuration(0)

        def progress(done, total):
            dlg.setValue(done)
            QApplication.processEvents()
            return not dlg.wasCanceled()

        try:
            out, removed = pdf_ops.process(self.doc, self.settings(), progress=progress)
            pdf_ops.save(out, path)
        except pdf_ops.Cancelled:
            return
        except Exception as e:
            dlg.close()
            QMessageBox.critical(self, "Feil", str(e))
            return
        dlg.close()
        msg = f"Lagra {len(out)} sider til\n{path}"
        if removed:
            msg += f"\n\nFjerna {len(removed)} blank(e) side(r)."
        QMessageBox.information(self, "Ferdig", msg)

    def dragEnterEvent(self, ev):
        if ev.mimeData().hasUrls():
            ev.acceptProposedAction()

    def dropEvent(self, ev):
        for url in ev.mimeData().urls():
            if url.toLocalFile().lower().endswith(".pdf"):
                self.load(url.toLocalFile())
                break

    # ---------- førehandsvising
    def goto(self, idx):
        if self.doc and 0 <= idx < len(self.doc):
            self.page_index = idx
            self.refresh()

    def refresh(self):
        has = self.doc is not None
        self.save_act.setEnabled(has)
        self.save_btn.setEnabled(has)
        self.prev_btn.setEnabled(has and self.page_index > 0)
        self.next_btn.setEnabled(has and self.page_index < len(self.doc) - 1)
        if has:
            p = self.doc[self.page_index]
            mm = lambda pt: round(pt / pdf_ops.MM)
            self.page_label.setText(
                f"Side {self.page_index + 1} av {len(self.doc)}   "
                f"({mm(p.rect.width)} × {mm(p.rect.height)} mm)")
        else:
            self.page_label.setText("")
        self.refresh_original()
        self.update_result()

    def refresh_original(self):
        if not self.doc:
            self.orig_view.set_page(None, None, False)
            return
        img = self.orig_cache.get(self.page_index)
        if img is None:
            pix = self.doc[self.page_index].get_pixmap(dpi=PREVIEW_DPI, alpha=False)
            img = self.orig_cache[self.page_index] = pixmap_to_qimage(pix)
        s = self.settings()
        crop = pdf_ops.crop_fractions(s, self.page_index) if s.crop_enabled else None
        areas = pdf_ops.erase_fractions(s, self.page_index) if s.erase_enabled else []
        self.orig_view.set_page(img, crop, s.split_enabled, areas, s.erase_enabled)
        n = len(self.erase_areas)
        self.erase_count.setText(f"{n} område" if n else "Ingen område teikna enno.")

    def update_result(self):
        if not self.doc:
            self.result_view.set_result([], "")
            return
        s = self.settings()
        try:
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            out, removed = pdf_ops.process(self.doc, s, pages=[self.page_index])
        except Exception as e:
            self.result_view.set_result([], f"⚠ {e}")
            return
        finally:
            QApplication.restoreOverrideCursor()
        images = [pixmap_to_qimage(pg.get_pixmap(dpi=PREVIEW_DPI, alpha=False)) for pg in out]
        mm = lambda pt: round(pt / pdf_ops.MM)
        parts = [f"{mm(pg.rect.width)} × {mm(pg.rect.height)} mm" for pg in out]
        msg = "   |   ".join(parts)
        if removed:
            msg = (msg + "   |   " if msg else "") + \
                  f"{len(removed)} side(r) blir fjerna som blank(e)"
        self.result_view.set_result(images, msg)


def selftest(out_path):
    """Brukt av byggjeprosessen: lagar ein test-PDF, køyrer alle stega og lagrar."""
    d = pymupdf.open()
    for k in range(3):
        p = d.new_page(width=842, height=1191)
        if k < 2:
            p.insert_text((60, 100), f"Test {k + 1}", fontsize=30)
            for y in range(200, 1100, 12):  # «notelinjer»
                p.draw_line((60, y), (420, y), width=1.5)
            p.draw_rect(pymupdf.Rect(20, 20, 800, 1170), color=(0, 0, 0), width=3)
    s = pdf_ops.Settings(erase_enabled=True, erase_areas=[(0, 0, 0.05, 1)],
                         crop_enabled=True, crop_right=45, a4_enabled=True,
                         blank_enabled=True, enhance_enabled=True, enhance_dpi=100)
    out, removed = pdf_ops.process(d, s)
    pdf_ops.save(out, out_path)
    app = QApplication.instance() or QApplication(sys.argv)
    MainWindow()  # sjekk at GUI-et kan byggjast
    assert len(out) == 2 and len(removed) == 1, (len(out), removed)
    print(f"selftest ok: {len(out)} sider -> {out_path}")


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--selftest":
        try:
            selftest(sys.argv[2])
        except BaseException:
            import traceback
            traceback.print_exc()
            os._exit(1)  # unngå feildialog som held att byggjeprosessen
        return
    app = QApplication(sys.argv)
    app.setApplicationName("PDF-fixer")
    w = MainWindow()
    w.show()
    if len(sys.argv) > 1:
        w.load(sys.argv[1])
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
