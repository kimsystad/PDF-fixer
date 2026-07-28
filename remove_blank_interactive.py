#!/usr/bin/env python3
import os
import sys
import fitz  # pip install pymupdf

def is_blank(page, tol=0.995):
    """
    Returnerer True om andelen kvite pixlar på sida >= tol.

    Rendrar sida i låg oppløysing før sjekk – nøyaktig nok til å avgjere
    om sida er blank, men mykje raskare enn å sjekke kvar pixel i full
    oppløysing (viktig for store, høgoppløyste innskanna notesett).
    """
    pix = page.get_pixmap(matrix=fitz.Matrix(0.2, 0.2), alpha=False)
    data = pix.samples
    pixels = len(data) // 3
    if pixels == 0:
        return True
    white = sum(1 for i in range(0, len(data), 3)
                if data[i] == 255 and data[i+1] == 255 and data[i+2] == 255)
    return (white / pixels) >= tol

def remove_blank_pages(input_path: str, output_path: str, tol=0.995):
    doc = fitz.open(input_path)
    out = fitz.open()
    for p in doc:
        if is_blank(p, tol):
            print(f"  • Fjerner blank side: {p.number+1}")
        else:
            out.insert_pdf(doc, from_page=p.number, to_page=p.number)
    out.save(output_path)
    print(f"→ Lagra: {output_path}\n")

def choose_files(pdf_files):
    print("Følgjande `_split.pdf`-filer blei funne:\n")
    for idx, fname in enumerate(pdf_files, start=1):
        print(f"{idx:2}. {fname}")
    print("\nOppgi tala på filene du vil fjerne blanke sider frå (t.d. 1,3,5-7):")
    sel = input("> ").strip()
    chosen = set()
    for part in sel.split(','):
        part = part.strip()
        if '-' in part:
            a, b = part.split('-', 1)
            try:
                a, b = int(a), int(b)
                chosen.update(range(a, b+1))
            except ValueError:
                pass
        else:
            try:
                chosen.add(int(part))
            except ValueError:
                pass
    return [pdf_files[i-1] for i in sorted(chosen) if 1 <= i <= len(pdf_files)]

def main():
    # Finn alle filer som endar på "_split.pdf"
    all_pdfs = sorted(f for f in os.listdir('.') if f.lower().endswith('_split.pdf'))
    if not all_pdfs:
        print("Ingen `_split.pdf`-filer funne her.")
        sys.exit(0)

    to_process = choose_files(all_pdfs)
    if not to_process:
        print("Ingen filer valt. Avsluttar.")
        sys.exit(0)

    print("\nStartar fjerning av blanke sider...\n")
    for inp in to_process:
        base, ext = os.path.splitext(inp)
        outname = f"{base}_noblank{ext}"
        print(f"Behandlar: {inp}")
        remove_blank_pages(inp, outname)

    print("Alle valde filer er ferdig prosessert.")

if __name__ == '__main__':
    main()