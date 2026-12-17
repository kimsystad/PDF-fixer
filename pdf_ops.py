#!/usr/bin/env python3
"""
Felles PDF-operasjonar for PDF-fixer (brukt av GUI-et).

Røyrleidning per side, i denne rekkjefølgja:
  0. Kvitt ut område (t.d. spiral) – på same stad på alle sider
  1. Beskjer (fjern ein prosentdel frå topp/botn/venstre/høgre)
  2. Del sida i to (venstre/høgre halvdel)
  3. Tilpass til A4 (held sideforholdet, sentrert)
  4. Fjern blanke sider
  5. Forbetre klarheit (gråskala, kontrast, skarpheit – rastrerer sida)
"""
from dataclasses import dataclass, field
from io import BytesIO

import pymupdf  # pip install pymupdf
from PIL import Image, ImageEnhance

MM = 72 / 25.4  # punkt per millimeter


class Cancelled(Exception):
    pass


@dataclass
class Settings:
    # 1. Beskjering (prosent av sida)
    crop_enabled: bool = False
    crop_top: float = 0.0
    crop_bottom: float = 0.0
    crop_left: float = 0.0
    crop_right: float = 0.0
    crop_mirror_even: bool = False  # byt venstre/høgre på side 2, 4, 6 …

    # Kvitt ut område (t.d. spiral). Brøkdelar (x0, y0, x1, y1) av sida.
    erase_enabled: bool = False
    erase_areas: list = field(default_factory=list)
    erase_mirror_even: bool = False  # spegl områda vassrett på side 2, 4, 6 …

    # 2. Del i to
    split_enabled: bool = False

    # 3. A4
    a4_enabled: bool = False
    a4_margin_mm: float = 0.0

    # 4. Blanke sider
    blank_enabled: bool = False
    blank_tolerance: float = 99.5  # prosent «kvite» pikslar for å rekne sida som blank

    # 5. Klarheit
    enhance_enabled: bool = False
    contrast: float = 1.5
    sharpness: float = 2.0
    enhance_dpi: int = 200


def crop_fractions(s: Settings, page_index: int):
    """(venstre, topp, høgre, botn) som brøkdel 0–1 for gitt side (0-basert)."""
    left, right = s.crop_left, s.crop_right
    if s.crop_mirror_even and page_index % 2 == 1:
        left, right = right, left
    return left / 100, s.crop_top / 100, right / 100, s.crop_bottom / 100


def erase_fractions(s: Settings, page_index: int):
    """Kvitt-ut-områda for gitt side (0-basert), spegla på partalssider om valt."""
    if s.erase_mirror_even and page_index % 2 == 1:
        return [(1 - x1, y0, 1 - x0, y1) for (x0, y0, x1, y1) in s.erase_areas]
    return list(s.erase_areas)


def crop_rect(rect: pymupdf.Rect, s: Settings, page_index: int) -> pymupdf.Rect:
    l, t, r, b = crop_fractions(s, page_index)
    w, h = rect.width, rect.height
    clip = pymupdf.Rect(rect.x0 + w * l, rect.y0 + h * t,
                        rect.x1 - w * r, rect.y1 - h * b)
    if clip.width < 10 or clip.height < 10:
        raise ValueError("Beskjeringa fjernar heile sida – reduser prosentane.")
    return clip


def _a4_target(clip: pymupdf.Rect, margin_mm: float):
    """A4-side (ståande eller liggjande etter innhaldet) og plasseringsrekt."""
    a4 = pymupdf.paper_rect("a4")
    if clip.width > clip.height:
        a4 = pymupdf.Rect(0, 0, a4.height, a4.width)
    m = margin_mm * MM
    box = pymupdf.Rect(a4.x0 + m, a4.y0 + m, a4.x1 - m, a4.y1 - m)
    scale = min(box.width / clip.width, box.height / clip.height)
    w, h = clip.width * scale, clip.height * scale
    x0 = box.x0 + (box.width - w) / 2
    y0 = box.y0 + (box.height - h) / 2
    return a4, pymupdf.Rect(x0, y0, x0 + w, y0 + h)


def _erase(new: pymupdf.Page, src_rect, clip, target, areas):
    """Mål kvite rektangel over områda (gitt som brøkdel av kjeldesida)."""
    sx = target.width / clip.width
    sy = target.height / clip.height
    for (x0, y0, x1, y1) in areas:
        r = pymupdf.Rect(src_rect.x0 + x0 * src_rect.width, src_rect.y0 + y0 * src_rect.height,
                         src_rect.x0 + x1 * src_rect.width, src_rect.y0 + y1 * src_rect.height)
        r &= clip
        if r.is_empty:
            continue
        mapped = pymupdf.Rect(target.x0 + (r.x0 - clip.x0) * sx, target.y0 + (r.y0 - clip.y0) * sy,
                              target.x0 + (r.x1 - clip.x0) * sx, target.y0 + (r.y1 - clip.y0) * sy)
        # 1 pt ekstra unngår tynne kantstrekar frå kantutjamning
        mapped = (mapped + (-1, -1, 1, 1)) & new.rect
        new.draw_rect(mapped, color=None, fill=(1, 1, 1), width=0, overlay=True)


def load(path: str) -> pymupdf.Document:
    """Opnar PDF-en i minnet og «bakar inn» eventuell siderotasjon,
    slik at beskjering alltid gjeld sida slik ho blir vist. Originalfila blir ikkje endra."""
    with open(path, "rb") as f:
        doc = pymupdf.open(stream=f.read(), filetype="pdf")
    for page in doc:
        if page.rotation:
            page.remove_rotation()
    return doc


def is_blank(page: pymupdf.Page, tolerance: float) -> bool:
    """Sant om minst `tolerance` % av pikslane er (nesten) kvite.
    Skanna sider er sjeldan heilt kvite, så alt over 230 i gråskala tel som kvitt."""
    pix = page.get_pixmap(dpi=40, colorspace=pymupdf.csGRAY, alpha=False)
    img = Image.frombytes("L", (pix.width, pix.height), pix.samples)
    hist = img.histogram()
    total = pix.width * pix.height
    if total == 0:
        return True
    return sum(hist[230:]) / total * 100 >= tolerance


def enhance_png(page: pymupdf.Page, s: Settings) -> bytes:
    pix = page.get_pixmap(dpi=s.enhance_dpi, colorspace=pymupdf.csGRAY, alpha=False)
    img = Image.frombytes("L", (pix.width, pix.height), pix.samples)
    img = ImageEnhance.Contrast(img).enhance(s.contrast)
    img = ImageEnhance.Sharpness(img).enhance(s.sharpness)
    buf = BytesIO()
    img.save(buf, format="PNG", optimize=False)
    return buf.getvalue()


def process(src: pymupdf.Document, s: Settings, pages=None, progress=None):
    """Køyr røyrleidninga. Returnerer (nytt dokument, liste med tal fjerna blanke sider).

    pages:    liste med sideindeksar (0-basert) å ta med, standard alle.
    progress: valfri funksjon(ferdig, totalt) -> bool; returner False for å avbryte.
    """
    out = pymupdf.open()
    indices = list(range(len(src))) if pages is None else list(pages)
    removed = []

    for n, i in enumerate(indices):
        if progress and progress(n, len(indices)) is False:
            raise Cancelled()

        page = src[i]
        clip = crop_rect(page.rect, s, i) if s.crop_enabled else pymupdf.Rect(page.rect)

        clips = [clip]
        if s.split_enabled:
            mid = (clip.x0 + clip.x1) / 2
            clips = [pymupdf.Rect(clip.x0, clip.y0, mid, clip.y1),
                     pymupdf.Rect(mid, clip.y0, clip.x1, clip.y1)]

        for c in clips:
            if s.a4_enabled:
                size, target = _a4_target(c, s.a4_margin_mm)
            else:
                size = pymupdf.Rect(0, 0, c.width, c.height)
                target = size
            new = out.new_page(width=size.width, height=size.height)
            new.show_pdf_page(target, src, i, clip=c)

            if s.erase_enabled:
                _erase(new, page.rect, c, target, erase_fractions(s, i))

            if s.blank_enabled and is_blank(new, s.blank_tolerance):
                out.delete_page(-1)
                removed.append(i)
                continue

            if s.enhance_enabled:
                png = enhance_png(new, s)
                out.delete_page(-1)
                new = out.new_page(width=size.width, height=size.height)
                new.insert_image(new.rect, stream=png)

    if progress:
        progress(len(indices), len(indices))
    return out, removed


def save(doc: pymupdf.Document, path: str):
    if len(doc) == 0:
        raise ValueError("Alle sidene blei fjerna, så det er ingenting å lagre.\n"
                         "Prøv å slå av «Fjern blanke sider» eller auke grensa.")
    doc.save(path, garbage=3, deflate=True)
