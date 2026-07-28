#!/usr/bin/env python3
import os
import threading
import importlib.util
import PySimpleGUIQt as sg  # Qt-backend

# --- Dine funksjoner ---
from split_pdf_interactive import split_pdf_vertically
from remove_blank_interactive import remove_blank_pages
from fit_pdf import force_a4
from sort_parts import (sort_pdf_files, merge_pdfs_in_order, detect_instrument,
                         resort_pdf_pages, plan_rename, apply_rename_plan)

# Dynamisk import av pdf-clarity.py (bindestrek i filnavn).
# Bruk mappa til dette skriptet (ikkje os.getcwd()) slik at GUI-et fungerer
# uansett kva mappe det blir starta frå.
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "pdf_clarity", os.path.join(SCRIPT_DIR, "pdf-clarity.py")
)
pdf_clarity = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pdf_clarity)
enhance_pdf = pdf_clarity.enhance_pdf

# --- Hjelpefunksjoner ---
def list_pdfs(folder, suffix=None):
    """Returnerer alfabetisk sortert liste av alle *.pdf i mappe."""
    try:
        files = sorted(f for f in os.listdir(folder) if f.lower().endswith('.pdf'))
    except OSError:
        return []
    if suffix:
        files = [f for f in files if f.lower().endswith(suffix.lower() + '.pdf')]
    return [os.path.join(folder, f) for f in files]

def run_batch(func, files, suffix, window, op_name):
    """Kjører func(input, output) på hver fil i egen tråd."""
    total = len(files)
    if total == 0:
        window['-STATUS-'].update('Ingen filer valt.')
        return
    window['-STATUS-'].update(f'Kjører: {op_name}…')
    feil = []
    for idx, inp in enumerate(files, start=1):
        base = os.path.splitext(os.path.basename(inp))[0]
        out  = os.path.join(os.path.dirname(inp), f"{base}{suffix}.pdf")
        window['-STATUS-'].update(f'{op_name}: {os.path.basename(inp)} ({idx}/{total})')
        try:
            func(inp, out)
        except Exception as e:
            feil.append(f"{os.path.basename(inp)}: {e}")
        window['-PROG-'].update(int(idx/total*100))
    if feil:
        window['-STATUS-'].update(
            f'Ferdig med feil: {op_name} ({len(feil)}/{total} feila) – {feil[0]}')
    else:
        window['-STATUS-'].update(f'Ferdig: {op_name} på {total} fil(er)')
    window['-PROG-'].update(0)

def run_merge(files, output_path, window):
    """Slår saman filene i partitur-rekkefølge til éin PDF, i eiga tråd."""
    if not files:
        window['-STATUS-'].update('Ingen filer valt.')
        return
    window['-STATUS-'].update('Slår saman i partitur-rekkefølge…')
    window['-PROG-'].update(20)
    try:
        ordered = merge_pdfs_in_order(files, output_path)
    except Exception as e:
        window['-STATUS-'].update(f'Feil ved samanslåing: {e}')
        window['-PROG-'].update(0)
        return
    window['-PROG-'].update(100)
    unrecognized = [f for f in ordered if not detect_instrument(f)['matched']]
    msg = f'Ferdig: slo saman {len(ordered)} fil(er) → {os.path.basename(output_path)}'
    if unrecognized:
        msg += f' ({len(unrecognized)} ikkje gjenkjend, plassert sist)'
    window['-STATUS-'].update(msg)
    window['-PROG-'].update(0)

def ask_piece_metadata():
    """Ber brukaren om stykkenamn/komponist/arrangør. Returnerer dict eller None viss avbrote."""
    layout = [
        [sg.Text('Stykkenamn:'),           sg.Input(key='-M_TITTEL-', size=(40, 1))],
        [sg.Text('Komponist:'),            sg.Input(key='-M_KOMPONIST-', size=(40, 1))],
        [sg.Text('Arrangør (valfritt):'),  sg.Input(key='-M_ARR-', size=(40, 1))],
        [sg.Button('OK'), sg.Button('Avbryt')],
    ]
    dlg = sg.Window('Nytt filnamn – informasjon om stykket', layout, modal=True)
    event, values = dlg.read()
    dlg.close()
    if event != 'OK':
        return None
    stykkenavn = (values.get('-M_TITTEL-') or '').strip()
    if not stykkenavn:
        sg.popup('Du må oppgi eit stykkenamn.')
        return None
    return {
        'stykkenavn': stykkenavn,
        'komponist': (values.get('-M_KOMPONIST-') or '').strip(),
        'arrangor':  (values.get('-M_ARR-') or '').strip(),
    }

def describe_rename_plan(plan):
    """Menneskeleg lesbar oppsummering av ein rename-plan, til førehandsvisning."""
    lines = []
    for item in plan:
        old_name = os.path.basename(item['old_path'])
        if item['status'] == 'ok':
            lines.append(f"{old_name}\n    → {os.path.basename(item['new_path'])}")
        elif item['status'] == 'unchanged':
            lines.append(f"{old_name}\n    (uendra – namnet er alt riktig)")
        elif item['status'] == 'unrecognized':
            lines.append(f"{old_name}\n    ⚠ instrument ikkje gjenkjend – blir ikkje endra")
        elif item['status'] == 'conflict':
            lines.append(f"{old_name}\n    ⚠ målnamnet finst alt / kolliderer – blir ikkje endra")
    return '\n'.join(lines)

# --- Bygg GUI ---
sg.theme('DarkTeal5')
menu_def = [['File', ['Exit', 'About']]]

file_list_col = [
    [sg.Text('Arbeidsmappe:'), 
     sg.Input(default_text=os.getcwd(), size=(40,1), key='-FOLDER-', enable_events=True), 
     sg.FolderBrowse('Bla gjennom')],
    [sg.Text('PDF-filer (A→Å):')],
    [sg.Listbox(values=[], size=(40,15),
                select_mode=sg.LISTBOX_SELECT_MODE_EXTENDED,
                key='-FILE_LIST-')]
]

tab_group = sg.TabGroup([[
    sg.Tab('Split PDF',    [[sg.Button('Split A3 → halvsider', key='-BTN_SPLIT-')]],    key='-TAB_SPLIT-'),
    sg.Tab('Fjern blanke', [[sg.Button('Fjern blanke sider',   key='-BTN_BLANK-')]],     key='-TAB_BLANK-'),
    sg.Tab('Til A4',       [[sg.Button('Konverter til A4',      key='-BTN_A4-')]],         key='-TAB_A4-'),
    sg.Tab('Forbedre',     [[sg.Button('Forbedre kontrast',      key='-BTN_ENHANCE-')]],     key='-TAB_ENHANCE-'),
    sg.Tab('Sorter stemmer', [
        [sg.Button('Sorter filliste (partitur-rekkefølge)', key='-BTN_SORT_LIST-')],
        [sg.Button('Slå saman valde i rekkefølge',           key='-BTN_SORT_MERGE-')],
        [sg.Button('Sorter sider inni fil (instrument + sidetal)', key='-BTN_SORT_PAGES-')],
        [sg.Button('Gi nytt namn (partitur-rekkefølge)', key='-BTN_RENAME-')],
    ], key='-TAB_SORT-'),
]], key='-TABGROUP-')

layout = [
    [sg.Menu(menu_def)],
    [sg.Column(file_list_col), sg.VSeparator(), tab_group],
    [sg.ProgressBar(100, orientation='h', size=(50,10), key='-PROG-')],
    [sg.Text('', size=(60,1), key='-STATUS-')],
]

# Viktig: finalize=True slik at .update() på Listbox fungerer
window = sg.Window('PDF Verktøy', layout, resizable=True, finalize=True)

# Initial oppfylling av liste
window['-FILE_LIST-'].update(values=list_pdfs(os.getcwd()))

# --- Event Loop ---
while True:
    event, values = window.read()
    if event in (sg.WIN_CLOSED, 'Exit'):
        break
    if event == 'About':
        sg.popup('PDF Verktøy', 'Versjon 1.0', 'Utviklet med PySimpleGUIQt')
    if event == '-FOLDER-':
        folder = values['-FOLDER-'] or os.getcwd()
        window['-FILE_LIST-'].update(values=list_pdfs(folder))

    selected = values.get('-FILE_LIST-', [])

    if event == '-BTN_SPLIT-':
        threading.Thread(target=run_batch,
                         args=(split_pdf_vertically, selected, '_split', window, 'Split PDF'),
                         daemon=True).start()
    if event == '-BTN_BLANK-':
        to_blank = [f for f in selected if f.lower().endswith('_split.pdf')]
        threading.Thread(target=run_batch,
                         args=(remove_blank_pages, to_blank, '_noblank', window, 'Fjern blanke'),
                         daemon=True).start()
    if event == '-BTN_A4-':
        threading.Thread(target=run_batch,
                         args=(force_a4, selected, '_a4', window, 'Konverter til A4'),
                         daemon=True).start()
    if event == '-BTN_ENHANCE-':
        threading.Thread(target=run_batch,
                         args=(enhance_pdf, selected, '_enhanced', window, 'Forbedre PDF'),
                         daemon=True).start()

    if event == '-BTN_SORT_LIST-':
        folder = values['-FOLDER-'] or os.getcwd()
        ordered = sort_pdf_files(list_pdfs(folder))
        window['-FILE_LIST-'].update(values=ordered)
        unrecognized = [f for f in ordered if not detect_instrument(f)['matched']]
        if unrecognized:
            window['-STATUS-'].update(
                f'Sortert i partitur-rekkefølge. {len(unrecognized)} fil(er) vart ikkje '
                'gjenkjende og hamna sist (alfabetisk).')
        else:
            window['-STATUS-'].update('Filliste sortert i partitur-rekkefølge.')

    if event == '-BTN_SORT_MERGE-':
        if not selected:
            sg.popup('Vel minst éin fil i lista først.')
        else:
            folder = values['-FOLDER-'] or os.getcwd()
            outpath = sg.popup_get_file('Lagre samla PDF som', save_as=True,
                                         default_extension='.pdf',
                                         file_types=(('PDF', '*.pdf'),),
                                         initial_folder=folder)
            if outpath:
                if not outpath.lower().endswith('.pdf'):
                    outpath += '.pdf'
                threading.Thread(target=run_merge,
                                 args=(selected, outpath, window),
                                 daemon=True).start()

    if event == '-BTN_SORT_PAGES-':
        threading.Thread(target=run_batch,
                         args=(resort_pdf_pages, selected, '_sortert', window,
                               'Sorter sider (instrument + sidetal)'),
                         daemon=True).start()

    if event == '-BTN_RENAME-':
        if not selected:
            sg.popup('Vel minst éin fil i lista først.')
        else:
            meta = ask_piece_metadata()
            if meta is not None:
                plan = plan_rename(selected, meta['stykkenavn'], meta['komponist'], meta['arrangor'])
                n_ok = sum(1 for item in plan if item['status'] == 'ok')
                preview = describe_rename_plan(plan)
                if n_ok == 0:
                    sg.popup_scrolled(preview, title='Ingen filer kan omdøypast')
                else:
                    svar = sg.popup_yes_no(
                        f"{preview}\n\n{n_ok} fil(er) blir omdøypte. Vil du fortsette?",
                        title='Stadfest namneendring')
                    if svar == 'Yes':
                        n_renamed, feil = apply_rename_plan(plan)
                        folder = values['-FOLDER-'] or os.getcwd()
                        window['-FILE_LIST-'].update(values=list_pdfs(folder))
                        msg = f'Omdøypte {n_renamed} fil(er).'
                        if feil:
                            msg += f' {len(feil)} feila: {feil[0]}'
                        window['-STATUS-'].update(msg)

window.close()