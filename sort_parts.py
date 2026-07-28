#!/usr/bin/env python3
"""
Sorterer brass band-stemmer (PDF-filer) i partitur-rekkefølge.

Rekkefølgja følgjer standard engelsk brass band-instrumentering:

    Soprano Cornet
    Solo Cornet (1-N)
    Repiano Cornet
    2nd Cornet
    3rd Cornet
    Flugelhorn
    Solo Horn
    1st Horn
    2nd Horn
    1st Baritone
    2nd Baritone
    1st Trombone
    2nd Trombone
    Bass Trombone
    Euphonium (evt. 1st/2nd)
    Eb Bass
    Bb Bass
    Timpani
    Percussion (1-N)
    Anna slagverk (samlepott, t.d. drum kit, glockenspiel, cymbal, ...)

Filnamn blir tolka heuristisk (norske og engelske nemningar), slik at
t.d. "Sopran Kornett.pdf", "Es Bass.pdf" og "1st Baryton.pdf" blir
gjenkjende på lik linje med dei engelske variantane.
"""
import os
import re
import sys
import unicodedata
import fitz  # pip install pymupdf
from PyPDF2 import PdfReader, PdfWriter

# --- Posisjonar i partituret (høgare tal = seinare i rekkefølga) ---
POS_SCORE            = 0    # Fullt partitur/dirigentpartitur - alltid stemme-nummer "00"
POS_SOPRANO_CORNET   = 10
POS_SOLO_CORNET      = 20
POS_REPIANO_CORNET   = 30
POS_2ND_CORNET       = 40
POS_3RD_CORNET       = 50
POS_FLUGELHORN       = 60
POS_SOLO_HORN        = 70
POS_1ST_HORN         = 80
POS_2ND_HORN         = 90
POS_1ST_BARITONE     = 100
POS_2ND_BARITONE     = 110
POS_1ST_TROMBONE     = 120
POS_2ND_TROMBONE     = 130
POS_BASS_TROMBONE    = 140
POS_EUPHONIUM        = 150
POS_EB_BASS          = 160
POS_BB_BASS          = 170
POS_TIMPANI          = 180
POS_PERCUSSION       = 190
POS_OTHER_PERCUSSION = 200
POS_UNRECOGNIZED     = 9999

LABELS = {
    POS_SCORE:            "Partitur",
    POS_SOPRANO_CORNET:   "Soprano Cornet",
    POS_SOLO_CORNET:      "Solo Cornet",
    POS_REPIANO_CORNET:   "Repiano Cornet",
    POS_2ND_CORNET:       "2nd Cornet",
    POS_3RD_CORNET:       "3rd Cornet",
    POS_FLUGELHORN:       "Flugelhorn",
    POS_SOLO_HORN:        "Solo Horn",
    POS_1ST_HORN:         "1st Horn",
    POS_2ND_HORN:         "2nd Horn",
    POS_1ST_BARITONE:     "1st Baritone",
    POS_2ND_BARITONE:     "2nd Baritone",
    POS_1ST_TROMBONE:     "1st Trombone",
    POS_2ND_TROMBONE:     "2nd Trombone",
    POS_BASS_TROMBONE:    "Bass Trombone",
    POS_EUPHONIUM:        "Euphonium",
    POS_EB_BASS:          "Eb Bass",
    POS_BB_BASS:          "Bb Bass",
    POS_TIMPANI:          "Timpani",
    POS_PERCUSSION:       "Percussion",
    POS_OTHER_PERCUSSION: "Anna slagverk",
    POS_UNRECOGNIZED:     "(ikkje gjenkjend)",
}

# Ordinal-/tallmarkørar brukt til å finne "hvilket nummer" ei stemme har,
# t.d. "Solo Cornet 2", "2nd Horn", "Percussion III".
_ORDINALS = {
    # NB: bevisst ingen einslege "i" eller "v" her — dei er vanlege
    # ord/forkortingar (t.d. norsk "i") og ville gitt mange feiltreff.
    "1": 1, "1st": 1, "first": 1,
    "2": 2, "2nd": 2, "second": 2, "ii": 2,
    "3": 3, "3rd": 3, "third": 3, "iii": 3,
    "4": 4, "4th": 4, "fourth": 4, "iv": 4,
    "5": 5, "5th": 5, "fifth": 5,
    "6": 6, "6th": 6, "sixth": 6, "vi": 6,
}
_SECOND_WORDS = {"2", "2nd", "second", "ii"}
_THIRD_WORDS  = {"3", "3rd", "third", "iii"}

# Andre slagverksinstrument som ikkje har eiga fast plassering, men skal
# hamne samla heilt bakerst (etter "Percussion").
_OTHER_PERCUSSION_ALIASES = [
    {"drum", "kit"}, {"drumkit"}, {"trommesett"},
    {"bass", "drum"}, {"stortromme"},
    {"snare"}, {"skarptromme"},
    {"glockenspiel"}, {"klokkespill"},
    {"xylophone"}, {"xylofon"},
    {"vibraphone"}, {"vibrafon"},
    {"marimba"},
    {"cymbal"}, {"cymbals"}, {"bekken"}, {"bekkener"},
    {"triangle"}, {"triangel"},
    {"tambourine"}, {"tamburin"},
    {"gong"}, {"tam"},
    {"cowbell"}, {"kubjelle"},
    {"wood", "block"}, {"woodblock"},
    {"claves"}, {"castanet"}, {"castanets"},
    {"chimes"}, {"tubular", "bells"},
    {"shaker"}, {"maracas"},
    {"congas"}, {"conga"}, {"bongo"}, {"bongos"}, {"tomtom"}, {"tom", "tom"},
]


def normalize(text: str) -> str:
    """Gjer tekst om til små bokstavar utan aksentar/teiknsetting."""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    text = text.lower()
    text = re.sub(r"[_\-.]", " ", text)
    text = re.sub(r"[^a-z0-9 ]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _tokens_of(filename: str):
    base = os.path.splitext(os.path.basename(filename))[0]
    text = normalize(base)
    return text.split()


def _nearby(tokens, index, window=3):
    """Ordlista rett før/etter ein gjeven indeks (brukt for å finne nummer)."""
    if index is None:
        return tokens
    start = max(0, index - window)
    end = min(len(tokens), index + window + 1)
    return tokens[start:end]


def _index_of_any(tokens, words):
    for i, tok in enumerate(tokens):
        if tok in words:
            return i
    return None


def _extract_number(tokens, near_index=None):
    """Finn stemmenummer (t.d. "Solo Cornet 2" -> 2) i nærleiken av eit nøkkelord."""
    candidates = _nearby(tokens, near_index) if near_index is not None else tokens
    for tok in candidates:
        if tok.isdigit():
            return int(tok)
    for tok in candidates:
        if tok in _ORDINALS:
            return _ORDINALS[tok]
    return 0


def _has_qualifier(tokens, near_index, words):
    return any(tok in words for tok in _nearby(tokens, near_index))


def detect_instrument(filename: str):
    """
    Analyserer eit filnamn og returnerer ein dict:
      {
        'position': int,   # plassering i partitur-rekkefølga
        'variant':  int,    # nummer innanfor same stemme-type (0 = ingen/"base")
        'label':    str,    # gjenkjend stemme-namn
        'matched':  bool,   # False dersom instrumentet ikkje blei gjenkjend
      }
    """
    return detect_instrument_from_text(_tokens_of(filename))


def detect_instrument_from_text(tokens_or_text):
    """
    Same som detect_instrument(), men tek imot rå tekst (t.d. teksten som
    står øvst på ei PDF-side) i staden for eit filnamn. Kan også ta imot ei
    liste med tokens direkte.
    """
    tokens = tokens_or_text if isinstance(tokens_or_text, list) else normalize(tokens_or_text).split()
    token_set = set(tokens)

    def result(position, variant=0):
        return {
            "position": position,
            "variant": variant,
            "label": LABELS[position],
            "matched": True,
        }

    has_solo    = "solo" in token_set
    has_repiano = bool(token_set & {"repiano", "ripieno"})
    has_cornet  = bool(token_set & {"cornet", "kornett"})
    has_horn    = "horn" in token_set
    has_flugel  = bool(token_set & {"flugelhorn", "flygelhorn"}) or \
                  ("flugel" in token_set and has_horn)

    # 0) Fullt partitur/dirigentpartitur - sjekkast heilt først, alltid "00"
    if (token_set & {"partitur", "score", "fullscore", "conductorscore", "dirigentpartitur"}
            or {"full", "score"} <= token_set
            or {"conductor", "score"} <= token_set
            or {"dirigent", "partitur"} <= token_set):
        return result(POS_SCORE)

    # 1) Soprano Cornet
    if token_set & {"soprano", "sopran"}:
        return result(POS_SOPRANO_CORNET)

    # 2) Bass Trombone (må sjekkast før 1st/2nd Trombone)
    if "bass" in token_set and (token_set & {"trombone", "basun"}):
        return result(POS_BASS_TROMBONE)

    # 3) 2nd Cornet / 3. Cornet (ikkje solo/repiano)
    if has_cornet and not has_solo and not has_repiano:
        idx = _index_of_any(tokens, {"cornet", "kornett"})
        if _has_qualifier(tokens, idx, _THIRD_WORDS):
            return result(POS_3RD_CORNET)
        if _has_qualifier(tokens, idx, _SECOND_WORDS):
            return result(POS_2ND_CORNET)

    # 4) Repiano Cornet
    if has_repiano:
        return result(POS_REPIANO_CORNET)

    # 5) Solo Cornet (kan finnast i fleire, t.d. "Solo Cornet 2")
    if has_solo and has_cornet:
        idx = _index_of_any(tokens, {"cornet", "kornett"})
        return result(POS_SOLO_CORNET, _extract_number(tokens, idx))

    # 6) Flugelhorn
    if has_flugel:
        return result(POS_FLUGELHORN)

    # 7) Solo Horn
    if has_solo and has_horn:
        return result(POS_SOLO_HORN)

    # 8) 2nd Horn
    if has_horn:
        idx = _index_of_any(tokens, {"horn"})
        if _has_qualifier(tokens, idx, _SECOND_WORDS):
            return result(POS_2ND_HORN)

    # 9) 1st Horn / vanleg "Horn"
    if has_horn:
        idx = _index_of_any(tokens, {"horn"})
        return result(POS_1ST_HORN, _extract_number(tokens, idx))

    # 10) 2nd Baritone
    if token_set & {"baritone", "baryton"}:
        idx = _index_of_any(tokens, {"baritone", "baryton"})
        if _has_qualifier(tokens, idx, _SECOND_WORDS):
            return result(POS_2ND_BARITONE)
        # 11) 1st Baritone / vanleg "Baritone"
        return result(POS_1ST_BARITONE, _extract_number(tokens, idx))

    # 12) 2nd Trombone
    if token_set & {"trombone", "basun"}:
        idx = _index_of_any(tokens, {"trombone", "basun"})
        if _has_qualifier(tokens, idx, _SECOND_WORDS):
            return result(POS_2ND_TROMBONE)
        # 13) 1st Trombone / vanleg "Trombone"
        return result(POS_1ST_TROMBONE, _extract_number(tokens, idx))

    # 14) Euphonium (evt. delt i 1st/2nd)
    if token_set & {"euphonium", "eufonium"}:
        idx = _index_of_any(tokens, {"euphonium", "eufonium"})
        return result(POS_EUPHONIUM, _extract_number(tokens, idx))

    # 15) Eb Bass
    if (token_set & {"eb", "es"}) and (token_set & {"bass", "tuba"}):
        return result(POS_EB_BASS)

    # 16) Bb Bass
    if (token_set & {"bb", "b"}) and (token_set & {"bass", "tuba"}):
        return result(POS_BB_BASS)

    # 17) Timpani
    if token_set & {"timpani", "pauke", "pauker"}:
        return result(POS_TIMPANI)

    # 18) Percussion (kan finnast i fleire, t.d. "Percussion 3")
    if token_set & {"percussion", "slagverk", "perc"}:
        idx = _index_of_any(tokens, {"percussion", "slagverk", "perc"})
        return result(POS_PERCUSSION, _extract_number(tokens, idx))

    # 19) Anna slagverk (samlepott heilt bakerst)
    for alias in _OTHER_PERCUSSION_ALIASES:
        if alias <= token_set:
            return result(POS_OTHER_PERCUSSION)

    # Ikkje gjenkjend
    return {
        "position": POS_UNRECOGNIZED,
        "variant": 0,
        "label": LABELS[POS_UNRECOGNIZED],
        "matched": False,
    }


def sort_key(filepath: str):
    info = detect_instrument(filepath)
    return (info["position"], info["variant"], normalize(os.path.basename(filepath)))


def sort_pdf_files(file_paths):
    """Returnerer fil-lista sortert i brass band partitur-rekkefølge."""
    return sorted(file_paths, key=sort_key)


def describe_order(file_paths):
    """
    Returnerer ei liste med (filepath, label, matched) for sortert rekkefølge,
    nyttig for å vise brukaren kva som blei gjenkjend.
    """
    ordered = sort_pdf_files(file_paths)
    return [(f, detect_instrument(f)["label"], detect_instrument(f)["matched"]) for f in ordered]


def merge_pdfs_in_order(file_paths, output_path):
    """Slår saman PDF-ane i partitur-rekkefølge til éin fil."""
    ordered = sort_pdf_files(file_paths)
    writer = PdfWriter()
    for path in ordered:
        reader = PdfReader(path)
        for page in reader.pages:
            writer.add_page(page)
    with open(output_path, "wb") as f_out:
        writer.write(f_out)
    return ordered


# --- Sortering AV SIDENE inni éi fil (t.d. eit skanna hefte med fleire ---
# --- stemmer, der sidene har blitt liggande i feil/tilfeldig rekkefølge) ---

# Vanlege taktartar (n/d) som IKKJE skal tolkast som "side n av d" når dei
# dukkar opp i sideteksten (elles ville t.d. "4/4" bli mistolka som sidetal).
_COMMON_TIME_SIGNATURES = {
    (2, 2), (2, 4), (3, 4), (4, 4), (5, 4), (6, 4),
    (3, 8), (5, 8), (6, 8), (7, 8), (9, 8), (12, 8),
}


def _page_header_text(page, top_fraction=0.3):
    """Teksten øvst på sida, der stemmenamnet vanlegvis står trykt."""
    rect = page.rect
    clip = fitz.Rect(rect.x0, rect.y0, rect.x1, rect.y0 + rect.height * top_fraction)
    return page.get_text("text", clip=clip)


def _detect_instrument_on_page(page):
    """Prøver først i toppen av sida, deretter heile sida, om det trengst."""
    info = detect_instrument_from_text(_page_header_text(page))
    if info["matched"]:
        return info
    return detect_instrument_from_text(page.get_text("text"))


def _find_printed_page_number(page):
    """
    Prøver å finne stemme-internt sidetal trykt på sida (t.d. eit lause tal i
    eit hjørne, eller "2/4"-format). Returnerer int, eller None om ikkje funne.
    """
    rect = page.rect
    w, h = rect.width, rect.height
    corner_zones = [
        fitz.Rect(rect.x0 + w * 0.8, rect.y0, rect.x1, rect.y0 + h * 0.15),          # topp-høgre
        fitz.Rect(rect.x0, rect.y0, rect.x0 + w * 0.2, rect.y0 + h * 0.15),          # topp-venstre
        fitz.Rect(rect.x0 + w * 0.8, rect.y0 + h * 0.85, rect.x1, rect.y1),          # botn-høgre
        fitz.Rect(rect.x0 + w * 0.35, rect.y0 + h * 0.9, rect.x0 + w * 0.65, rect.y1),  # botn-midt
    ]
    for word_info in page.get_text("words"):
        x0, y0, x1, y1, word = word_info[:5]
        word = word.strip()
        if not (word.isdigit() and 1 <= len(word) <= 3):
            continue
        wrect = fitz.Rect(x0, y0, x1, y1)
        if any(wrect.intersects(zone) for zone in corner_zones):
            return int(word)

    for m in re.finditer(r"\b(\d{1,3})\s*/\s*(\d{1,3})\b", page.get_text("text")):
        n, d = int(m.group(1)), int(m.group(2))
        if (n, d) in _COMMON_TIME_SIGNATURES:
            continue
        return n
    return None


def analyze_pdf_pages(input_path):
    """
    Les kvar side i éi PDF-fil og prøver å gjenkjenne kva stemme (instrument)
    og kva sidetal (internt i stemma) sida høyrer til.

    Returnerer ei liste med éin dict per side (i original rekkefølge):
      {
        'page_index':     int,        # 0-indeksert original sideposisjon
        'position':       int,        # partitur-plassering (sjå detect_instrument)
        'variant':        int,
        'label':          str,
        'matched':        bool,
        'printed_number': int | None, # sidetal funne trykt på sida
      }
    """
    doc = fitz.open(input_path)
    pages_info = []
    try:
        for i, page in enumerate(doc):
            info = _detect_instrument_on_page(page)
            pages_info.append({
                "page_index": i,
                "position": info["position"],
                "variant": info["variant"],
                "label": info["label"],
                "matched": info["matched"],
                "printed_number": _find_printed_page_number(page),
            })
    finally:
        doc.close()
    return pages_info


def resort_pdf_pages(input_path, output_path):
    """
    Sorterer sidene INNE i éi PDF-fil: først etter kva stemme sida høyrer
    til (partitur-rekkefølge), deretter etter sidetalet som er trykt på
    sida innanfor kvar stemme. Slik blir t.d. eit skanna hefte der
    Repiano Cornet-sidene ligg hulter til bulter retta opp, og samstundes
    plassert riktig i forhold til dei andre stemmene i fila.

    Returnerer (ordered, unrecognized) der `ordered` er lista med side-info
    (sjå analyze_pdf_pages) i den nye rekkefølga, og `unrecognized` er dei
    sidene der instrumentet ikkje kunne gjenkjennast.
    """
    pages_info = analyze_pdf_pages(input_path)

    def key(p):
        # Sider utan gjenkjent trykt sidetal beheld original innbyrdes
        # rekkefølge (stabil sortering), i staden for å bli stokka tilfeldig.
        number = p["printed_number"] if p["printed_number"] is not None else p["page_index"]
        return (p["position"], p["variant"], number, p["page_index"])

    ordered = sorted(pages_info, key=key)

    doc = fitz.open(input_path)
    out = fitz.open()
    try:
        for p in ordered:
            out.insert_pdf(doc, from_page=p["page_index"], to_page=p["page_index"])
        out.save(output_path)
    finally:
        doc.close()
        out.close()

    unrecognized = [p for p in ordered if not p["matched"]]
    return ordered, unrecognized


# --- Gi filene nytt namn etter partitur-rekkefølge ---
#
# Format: "<stykkenavn> (<komponist>, arr. <arrangør>) - <stemme-nummer> - <stemme-navn>.pdf"
# Partituret (fullt partitur/dirigentpartitur) får alltid stemme-nummer "00".
# Dei andre stemmene får løpande "01", "02", ... i partitur-rekkefølge.

_ILLEGAL_FILENAME_CHARS = re.compile(r'[\\/:*?"<>|]')


def sanitize_filename_part(text):
    """Fjernar teikn som ikkje er lov i filnamn (på tvers av Windows/Mac/Linux)."""
    return _ILLEGAL_FILENAME_CHARS.sub("", text or "").strip()


def stemme_label(info):
    """
    Menneskeleg lesbart stemmenamn for filnamn, som også skil mellom
    fleire stemmer i same familie (Solo Cornet 1/2/3, Percussion 1/2/3,
    1st/2nd Euphonium).
    """
    position, variant, label = info["position"], info["variant"], info["label"]
    if position == POS_SOLO_CORNET and variant:
        return f"Solo Cornet {variant}"
    if position == POS_PERCUSSION and variant:
        return f"Percussion {variant}"
    if position == POS_EUPHONIUM and variant in (1, 2):
        return {1: "1st Euphonium", 2: "2nd Euphonium"}[variant]
    return label


def assign_running_numbers(file_paths):
    """
    Sorterer filene i partitur-rekkefølge og gir dei stemme-nummer:
    Partitur får alltid "00", resten får løpande "01", "02", ... i
    partitur-rekkefølge. Filer som ikkje blir gjenkjende får ingen nummer
    (number=None) og blir ikkje talde med i den løpande teljinga.

    Returnerer ei liste med dict: {'path', 'number', 'stemme_navn', 'matched'}
    """
    ordered = sort_pdf_files(file_paths)
    rows = []
    running = 0
    for path in ordered:
        info = detect_instrument(path)
        if not info["matched"]:
            rows.append({"path": path, "number": None,
                         "stemme_navn": info["label"], "matched": False})
            continue
        if info["position"] == POS_SCORE:
            number = "00"
        else:
            running += 1
            number = f"{running:02d}"
        rows.append({
            "path": path,
            "number": number,
            "stemme_navn": stemme_label(info),
            "matched": True,
        })
    return rows


def build_filename(stykkenavn, komponist, arrangor, stemme_nummer, stemme_navn):
    """Bygg filnamn i formatet '<stykke> (<komponist>, arr. <arrangør>) - <nr> - <stemme>.pdf'."""
    stykkenavn = sanitize_filename_part(stykkenavn)
    komponist = sanitize_filename_part(komponist)
    arrangor = sanitize_filename_part(arrangor)
    stemme_navn = sanitize_filename_part(stemme_navn)

    if komponist and arrangor:
        komp_arr = f"{komponist}, arr. {arrangor}"
    elif komponist:
        komp_arr = komponist
    elif arrangor:
        komp_arr = f"arr. {arrangor}"
    else:
        komp_arr = ""

    return f"{stykkenavn} ({komp_arr}) - {stemme_nummer} - {stemme_navn}.pdf"


def plan_rename(file_paths, stykkenavn, komponist, arrangor):
    """
    Lagar ein rename-plan for dei valde filene, utan å røre noko på disk.

    Returnerer ei liste med dict, éin per fil i partitur-rekkefølge:
      {
        'old_path':  str,
        'new_path':  str | None,  # None = blir ikkje omdøypt
        'stemme_navn': str,
        'matched':   bool,
        'status':    'ok' | 'unrecognized' | 'conflict' | 'unchanged',
      }
    'conflict' betyr at målnamnet krasjar med ei anna fil (anten allereie på
    disk, eller ei anna fil i same rename-runde) - denne fila blir då IKKJE
    omdøypt, for å unngå å overskrive noko ved eit uhell.
    """
    rows = assign_running_numbers(file_paths)
    plan = []
    used_targets = set()
    for row in rows:
        old_path = row["path"]
        if not row["matched"]:
            plan.append({"old_path": old_path, "new_path": None,
                        "stemme_navn": row["stemme_navn"], "matched": False,
                        "status": "unrecognized"})
            continue

        folder = os.path.dirname(old_path)
        new_name = build_filename(stykkenavn, komponist, arrangor,
                                   row["number"], row["stemme_navn"])
        new_path = os.path.join(folder, new_name)

        if os.path.normcase(os.path.abspath(new_path)) == os.path.normcase(os.path.abspath(old_path)):
            plan.append({"old_path": old_path, "new_path": new_path,
                        "stemme_navn": row["stemme_navn"], "matched": True,
                        "status": "unchanged"})
            used_targets.add(os.path.normcase(new_path))
            continue

        conflict = (os.path.normcase(new_path) in used_targets) or os.path.exists(new_path)
        plan.append({
            "old_path": old_path,
            "new_path": new_path,
            "stemme_navn": row["stemme_navn"],
            "matched": True,
            "status": "conflict" if conflict else "ok",
        })
        if not conflict:
            used_targets.add(os.path.normcase(new_path))
    return plan


def apply_rename_plan(plan):
    """
    Utfører faktisk omdøyping av filene i planen (status == 'ok').
    Returnerer (n_renamed, feil) der feil er ei liste med feilmeldingar.
    """
    n_renamed = 0
    feil = []
    for item in plan:
        if item["status"] != "ok":
            continue
        try:
            os.rename(item["old_path"], item["new_path"])
            n_renamed += 1
        except OSError as e:
            feil.append(f"{os.path.basename(item['old_path'])}: {e}")
    return n_renamed, feil


def choose_files(pdf_files):
    print("Følgjande PDF-filer blei funne:\n")
    for idx, fname in enumerate(pdf_files, start=1):
        print(f"{idx:2}. {fname}")
    print("\nOppgi tala på filene du vil sortere/slå saman (t.d. 1,3,5-7), eller 'a' for alle:")
    sel = input("> ").strip()
    if sel.lower() == "a":
        return list(pdf_files)
    chosen = set()
    for part in sel.split(","):
        part = part.strip()
        if "-" in part:
            try:
                a, b = map(int, part.split("-", 1))
                chosen.update(range(a, b + 1))
            except ValueError:
                continue
        else:
            try:
                chosen.add(int(part))
            except ValueError:
                continue
    return [pdf_files[i - 1] for i in sorted(chosen) if 1 <= i <= len(pdf_files)]


def _main_sort_files(all_pdfs):
    """Sorter/slå saman fleire filer (éi stemme per fil)."""
    to_process = choose_files(all_pdfs)
    if not to_process:
        print("Ingen filer valt. Avsluttar.")
        return

    print("\nRekkefølge (partitur-orden):\n")
    unrecognized = []
    for f, label, matched in describe_order(to_process):
        marker = "" if matched else "  ⚠ ikkje gjenkjend"
        print(f"  {label:20s} {os.path.basename(f)}{marker}")
        if not matched:
            unrecognized.append(f)

    if unrecognized:
        print(f"\n⚠ {len(unrecognized)} fil(er) blei ikkje gjenkjende og hamnar sist, "
              "sortert alfabetisk.")

    print("\nVil du slå desse saman til éin PDF i denne rekkefølga? (j/n)")
    if input("> ").strip().lower() in ("j", "ja", "y", "yes"):
        outname = input("Filnamn for samla PDF (t.d. samla_sortert.pdf): ").strip()
        if not outname:
            outname = "samla_sortert.pdf"
        if not outname.lower().endswith(".pdf"):
            outname += ".pdf"
        merge_pdfs_in_order(to_process, outname)
        print(f"→ Lagra: {outname}")


def _main_sort_pages(all_pdfs):
    """Sorter sidene INNI kvar valde fil, etter instrument + trykt sidetal."""
    to_process = choose_files(all_pdfs)
    if not to_process:
        print("Ingen filer valt. Avsluttar.")
        return

    for inp in to_process:
        base, ext = os.path.splitext(inp)
        outname = f"{base}_sortert{ext}"
        print(f"\nAnalyserer: {inp}")
        ordered, unrecognized = resort_pdf_pages(inp, outname)
        for p in ordered:
            marker = "" if p["matched"] else "  ⚠ ikkje gjenkjend"
            num = p["printed_number"] if p["printed_number"] is not None else "?"
            print(f"  original side {p['page_index']+1:3d} → {p['label']:15s} "
                  f"(sidetal: {num}){marker}")
        if unrecognized:
            print(f"⚠ {len(unrecognized)} side(r) blei ikkje gjenkjende.")
        print(f"→ Lagra: {outname}")


def main():
    all_pdfs = sorted(f for f in os.listdir(".") if f.lower().endswith(".pdf"))
    if not all_pdfs:
        print("Ingen PDF-filer funne her.")
        sys.exit(0)

    print("Kva vil du gjere?")
    print("1) Sortere/slå saman fleire filer i partitur-rekkefølge (éi stemme per fil)")
    print("2) Sortere SIDENE inni éi fil etter instrument + trykt sidetal")
    print("   (t.d. eit skanna hefte der sidene ligg i feil rekkefølge)")
    valg = input("> ").strip()

    if valg == "2":
        _main_sort_pages(all_pdfs)
    else:
        _main_sort_files(all_pdfs)


if __name__ == "__main__":
    main()
