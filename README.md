# PDF Verktøy for Brass Band-noter / PDF Toolkit for Brass Band Sheet Music

Eit lite verktøysett (med grafisk brukargrensesnitt) for å klargjere innskanna
notepdf-ar til eit brass band: splitte A3-ark, fjerne blanke sider, konvertere
til A4, forbetre kontrast, og sortere stemmene i riktig partitur-rekkefølge.

A small toolkit (with a GUI) for preparing scanned brass band sheet music
PDFs: splitting A3 sheets, removing blank pages, converting to A4, enhancing
contrast, and sorting parts into correct score order.

---

## 🇳🇴 Norsk

### Kva er dette?

Dette prosjektet inneheld nokre Python-skript som løyser typiske problem når
ein skannar inn notar til eit brass band:

| Funksjon | Fane i GUI | Kva det gjer |
|---|---|---|
| Split PDF | **Split PDF** | Deler kvar A3-side i to A4-halvsider (venstre/høgre) |
| Fjern blanke | **Fjern blanke** | Fjernar sider som er (nesten) heilkvite |
| Til A4 | **Til A4** | Skalerer alle sider til standard A4-format |
| Forbedre | **Forbedre** | Aukar kontrast/skarpheit på skanna notar |
| Sorter stemmer | **Sorter stemmer** | Sorterer notefiler i partitur-rekkefølge for brass band |

Alt kan brukast via det grafiske programmet (`pdf_tool_gui.py`), eller
kvart skript kan køyrast åleine frå terminalen for den som heller vil det.

### Steg 1: Installer Python

Du treng Python 3.10 eller nyare.

- **Mac**: Python følgjer ofte med, men for å vere sikker: last ned frå
  [python.org/downloads](https://www.python.org/downloads/) og installer.
- **Windows**: Last ned frå [python.org/downloads](https://www.python.org/downloads/).
  Hugs å hake av **"Add Python to PATH"** under installasjonen.

Sjekk at det virka ved å opne eit terminal-/kommandovindauge og skrive:

```bash
python3 --version
```

(på Windows kan det hende du må skrive `python --version` i staden)

### Steg 2: Last ned prosjektet

Enklast med `git`:

```bash
git clone https://github.com/<brukarnamn>/<repo-namn>.git
cd <repo-namn>
```

Har du ikkje git installert, kan du i staden trykke den grøne **"Code"**-knappen
på GitHub-sida → **"Download ZIP"**, pakke ut fila, og opne ei terminal i den
utpakka mappa.

### Steg 3: Lag eit virtuelt miljø og installer avhengnadar

Eit "virtuelt miljø" er ei isolert lita boks der prosjektet sine
Python-pakkar bur, slik at dei ikkje kolliderer med andre program på
maskina di.

**Mac / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**Windows (PowerShell):**

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Kvar gong du opnar ei ny terminal for å bruke prosjektet seinare, må du
aktivere miljøet på nytt med `source .venv/bin/activate` (Mac/Linux) eller
`.venv\Scripts\activate` (Windows) før du køyrer noko.

### Steg 4: Start programmet

```bash
python3 pdf_tool_gui.py
```

Eit vindauge opnar seg med:

- Ei fil-liste til venstre (viser PDF-ane i den valde arbeidsmappa)
- Faner til høgre med dei ulike verktøya
- Ein status- og framdriftslinje nedst

### Bruk av GUI-et

1. Vel **arbeidsmappe** øvst til venstre (der PDF-ane dine ligg).
2. Merk éin eller fleire filer i lista (hald nede `Ctrl`/`Cmd` for å velje
   fleire).
3. Gå til fana for funksjonen du vil bruke, og trykk knappen.
4. Statuslinja nedst viser framdrift og eventuelle feilmeldingar.
5. Resultatfila(ne) blir lagt i same mappe som originalen, med eit suffiks
   (t.d. `_split.pdf`, `_noblank.pdf`, `_a4.pdf`, `_enhanced.pdf`).

**Vanleg arbeidsflyt for eit innskanna A3-hefte:**

`Split PDF` → `Fjern blanke` (køyr på `_split.pdf`-fila) → `Til A4` → `Forbedre`

### Fana "Sorter stemmer"

Denne fana bruker `sort_parts.py` og sorterer notefiler etter standard
partitur-rekkefølge i eit engelsk brass band:

```
Soprano Cornet
Solo Cornet (1, 2, 3 ...)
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
Percussion (1, 2, 3 ...)
Anna slagverk (samlepott heilt bakerst)
```

Tre knappar:

- **Sorter filliste** – ordnar fil-lista i partitur-rekkefølge (endrar ikkje
  filene på disk, berre visinga).
- **Slå saman valde i rekkefølge** – slår saman dei merka filene til éin PDF,
  i riktig rekkefølge, og ber deg velje kor fila skal lagrast.
- **Sorter sider inni fil (instrument + sidetal)** – for éi fil som
  inneheld fleire stemmer/sider i feil eller tilfeldig rekkefølge (t.d. eit
  skanna hefte). Programmet les kva instrument som står trykt på kvar side
  og kva sidetal sida har, og byggjer ei ny fil (`_sortert.pdf`) der:
  1. sidene til kvar stemme først blir sett i riktig innbyrdes rekkefølge
     (etter sidetalet trykt på sida), og
  2. stemmene deretter blir plasserte i riktig partitur-rekkefølge i
     forhold til kvarandre.

  Eksempel: viss fila inneheld Repiano Cornet-sider som ligg hulter til
  bulter (t.d. side 3, 1, 4, 2), blir dei først sortert til 1, 2, 3, 4 – og
  så plassert på riktig plass i partituret i forhold til dei andre
  stemmene i fila.

Programmet kjenner igjen instrumentnamn både i filnamnet og i teksten trykt
øvst på kvar PDF-side – både norske og engelske variantar (t.d.
`Baryton`/`Baritone`, `Basun`/`Trombone`, `Kornett`/`Cornet`,
`Slagverk`/`Percussion`, `Pauke`/`Timpani`, `Es`/`Eb`, `B`/`Bb`). Filer/sider
med fleire stemmer i same familie (t.d. `Solo Cornet 2`, `1st Euphonium`,
`Percussion 3`) blir også sortert riktig internt.

**Viss ei fil eller side ikkje blir gjenkjend** (t.d. fordi namnet/teksten
ikkje inneheld noko instrumentnamn programmet forstår) hamnar ho heilt sist
i lista/fila, og statuslinja/terminalen fortel deg kor mange dette gjaldt.
For filnamn er løysinga vanlegvis å endre namnet slik at det inneheld
instrumentnamnet (t.d. `01 - Cor.pdf` → `Solo Cornet.pdf`). For sider inni
ei fil kan gjenkjenninga variere med kor tydeleg/skarpt instrumentnamnet er
skanna – prøv gjerne "Forbedre kontrast" på fila først viss mange sider
ikkje blir gjenkjende.

### Bruke skripta frå terminalen (utan GUI)

Alle skripta kan også køyrast direkte, og vil då spørje deg interaktivt om
kva filer i mappa du vil behandle:

```bash
python3 split_pdf_interactive.py
python3 remove_blank_interactive.py
python3 fit_pdf.py
python3 pdf-clarity.py
python3 sort_parts.py
```

### Feilsøking

- **`ModuleNotFoundError: No module named 'PySimpleGUIQt'` (eller `PySide6`)**
  Du har gløymt å aktivere det virtuelle miljøet, eller ikkje køyrt
  `pip install -r requirements.txt`. Sjå steg 3.
- **Programmet startar, men GUI-vindauget ser rart ut / manglar knappar**
  Prøv å oppdatere PySide6: `pip install --upgrade PySide6`.
- **"Fjern blanke"-fana gjer ingenting**
  Denne fana verkar berre på filer som endar på `_split.pdf` (resultat av
  "Split PDF"). Køyr "Split PDF" først.
- **Ei stemme hamnar feil plass etter sortering**
  Sjekk at filnamnet inneheld eit instrumentnamn programmet kjenner igjen
  (sjå lista over). Du kan opne `sort_parts.py` og legge til fleire alias i
  lister som `_OTHER_PERCUSSION_ALIASES` eller token-settet for det aktuelle
  instrumentet, viss du finn stemmer som konsekvent ikkje blir gjenkjende.

---

## 🇬🇧 English

### What is this?

This project contains a handful of Python scripts for solving common
problems when scanning in sheet music for a brass band:

| Feature | GUI tab | What it does |
|---|---|---|
| Split PDF | **Split PDF** | Splits each A3 page into two A4 halves (left/right) |
| Remove blank | **Fjern blanke** | Removes pages that are (almost) entirely white |
| To A4 | **Til A4** | Scales every page to standard A4 size |
| Enhance | **Forbedre** | Increases contrast/sharpness on scanned parts |
| Sort parts | **Sorter stemmer** | Sorts sheet music files into brass band score order |

Everything can be used through the GUI (`pdf_tool_gui.py`), or each script
can be run standalone from the terminal if you prefer.

### Step 1: Install Python

You need Python 3.10 or newer.

- **Mac**: Download from [python.org/downloads](https://www.python.org/downloads/)
  if it isn't already installed.
- **Windows**: Download from [python.org/downloads](https://www.python.org/downloads/).
  Make sure to check **"Add Python to PATH"** during installation.

Verify it worked by opening a terminal/command prompt and typing:

```bash
python3 --version
```

(on Windows you may need `python --version` instead)

### Step 2: Get the project

The easiest way is with `git`:

```bash
git clone https://github.com/<your-username>/<repo-name>.git
cd <repo-name>
```

If you don't have git, click the green **"Code"** button on the GitHub page
→ **"Download ZIP"**, unzip it, and open a terminal in that folder.

### Step 3: Create a virtual environment and install dependencies

A "virtual environment" is an isolated sandbox where this project's Python
packages live, so they don't clash with anything else on your machine.

**Mac / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**Windows (PowerShell):**

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Every time you open a new terminal to use the project later, re-activate the
environment with `source .venv/bin/activate` (Mac/Linux) or
`.venv\Scripts\activate` (Windows) before running anything.

### Step 4: Run the program

```bash
python3 pdf_tool_gui.py
```

A window opens with:

- A file list on the left (showing PDFs in the chosen working folder)
- Tabs on the right for each tool
- A status/progress bar at the bottom

### Using the GUI

1. Choose a **working folder** at the top left (where your PDFs live).
2. Select one or more files in the list (hold `Ctrl`/`Cmd` to select several).
3. Go to the tab for the tool you want, and click the button.
4. The status bar at the bottom shows progress and any error messages.
5. Output files are saved in the same folder as the original, with a suffix
   (e.g. `_split.pdf`, `_noblank.pdf`, `_a4.pdf`, `_enhanced.pdf`).

**Typical workflow for a scanned A3 booklet:**

`Split PDF` → `Remove blank` (run on the `_split.pdf` file) → `To A4` → `Enhance`

### The "Sort parts" tab

This tab uses `sort_parts.py` and sorts sheet music files according to
standard score order in an English-style brass band:

```
Soprano Cornet
Solo Cornet (1, 2, 3 ...)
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
Euphonium (optionally split 1st/2nd)
Eb Bass
Bb Bass
Timpani
Percussion (1, 2, 3 ...)
Other percussion (catch-all bucket, sorted last)
```

Three buttons:

- **Sort file list** – reorders the file list into score order (does not
  touch the files on disk, only the display).
- **Merge selected in order** – merges the selected files into a single PDF
  in the correct order, and asks where to save the result.
- **Sort pages inside file (instrument + page number)** – for a single file
  where multiple parts/pages are in the wrong or random order (e.g. a
  scanned booklet). The tool reads which instrument is printed on each
  page and what page number is printed on it, and builds a new file
  (`_sortert.pdf`) where:
  1. the pages belonging to each part are first put in the correct order
     relative to each other (using the page number printed on the page),
     and
  2. the parts are then placed in the correct score order relative to
     each other.

  Example: if the file contains Repiano Cornet pages in a jumbled order
  (e.g. page 3, 1, 4, 2), they're first sorted to 1, 2, 3, 4 — and then
  placed in their correct spot in the score relative to the other parts
  in the file.

The tool recognizes instrument names both in the filename and in the text
printed at the top of each PDF page — both Norwegian and English spellings
(e.g. `Baryton`/`Baritone`, `Basun`/`Trombone`, `Kornett`/`Cornet`,
`Slagverk`/`Percussion`, `Pauke`/`Timpani`, `Es`/`Eb`, `B`/`Bb`).
Files/pages representing multiple parts within the same family (e.g.
`Solo Cornet 2`, `1st Euphonium`, `Percussion 3`) are also ordered
correctly relative to each other.

**If a file or page isn't recognized** (e.g. because the name/text doesn't
contain an instrument name the tool understands), it's placed at the very
end of the list/file, and the status bar/terminal tells you how many this
applied to. For filenames, the usual fix is to rename the file so it
includes the instrument name (e.g. `01 - Cor.pdf` → `Solo Cornet.pdf`).
For pages inside a file, recognition can vary with how clearly/sharply the
instrument name was scanned — try running "Enhance contrast" on the file
first if many pages aren't recognized.

### Using the scripts from the terminal (without the GUI)

Every script can also be run directly; it will then ask you interactively
which files in the folder to process:

```bash
python3 split_pdf_interactive.py
python3 remove_blank_interactive.py
python3 fit_pdf.py
python3 pdf-clarity.py
python3 sort_parts.py
```

### Troubleshooting

- **`ModuleNotFoundError: No module named 'PySimpleGUIQt'` (or `PySide6`)**
  You forgot to activate the virtual environment, or haven't run
  `pip install -r requirements.txt`. See step 3.
- **The program starts, but the window looks broken / missing buttons**
  Try upgrading PySide6: `pip install --upgrade PySide6`.
- **The "Remove blank" tab does nothing**
  This tab only works on files ending in `_split.pdf` (the output of
  "Split PDF"). Run "Split PDF" first.
- **A part ends up in the wrong place after sorting**
  Check that the filename contains an instrument name the tool recognizes
  (see the list above). If you find parts that are consistently
  misrecognized, you can open `sort_parts.py` and add more aliases to lists
  like `_OTHER_PERCUSSION_ALIASES` or the token set for that instrument.
