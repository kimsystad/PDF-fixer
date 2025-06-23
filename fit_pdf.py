#!/usr/bin/env python3
import os
import sys
import fitz  # pip install pymupdf

# A4 i punkt (pt): 595 × 842
A4_RECT = fitz.Rect(0, 0, 595, 842)

def force_a4(input_path: str, output_path: str, fit: bool = True):
    doc = fitz.open(input_path)
    out = fitz.open()
    for page in doc:
        # ny side med A4-dimensjon
        new = out.new_page(width=A4_RECT.width, height=A4_RECT.height)
        if fit:
            # skalér innhaldet til å fylle A4
            sx = A4_RECT.width  / page.rect.width
            sy = A4_RECT.height / page.rect.height
            m = fitz.Matrix(sx, sy)
            pix = page.get_pixmap(matrix=m)
            new.insert_image(A4_RECT, pixmap=pix)
        else:
            # berre pad/crop utan skalering
            new.show_pdf_page(A4_RECT, doc, page.number)
    out.save(output_path)
    print(f"→ Skreiv: {output_path}")

def choose_files(pdf_files):
    print("Følgjande PDF-filer blei funne:\n")
    for idx, fname in enumerate(pdf_files, start=1):
        print(f"{idx:2}. {fname}")
    print("\nOppgi tala på filene du vil konvertere til A4 (t.d. 1,3,5-7):")
    sel = input("> ").strip()
    chosen = set()
    for part in sel.split(','):
        part = part.strip()
        if '-' in part:
            try:
                a, b = map(int, part.split('-',1))
                chosen.update(range(a, b+1))
            except:
                pass
        else:
            try:
                chosen.add(int(part))
            except:
                pass
    return [pdf_files[i-1] for i in sorted(chosen) if 1 <= i <= len(pdf_files)]

def main():
    all_pdfs = sorted(f for f in os.listdir('.') if f.lower().endswith('.pdf'))
    if not all_pdfs:
        print("Ingen PDF-filer funne her.")
        sys.exit(0)

    to_process = choose_files(all_pdfs)
    if not to_process:
        print("Ingen filer valt. Avsluttar.")
        sys.exit(0)

    print("\nStartar konvertering til A4...\n")
    for inp in to_process:
        base, ext = os.path.splitext(inp)
        outname = f"{base}_a4{ext}"
        print(f"Behandlar: {inp}")
        force_a4(inp, outname)

    print("\nFerdig med alle valde filer.")

if __name__ == '__main__':
    main()