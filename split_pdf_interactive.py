#!/usr/bin/env python3
import os
import sys
from copy import deepcopy
from PyPDF2 import PdfReader, PdfWriter

def split_pdf_vertically(input_path: str, output_path: str, verbose=True):
    reader = PdfReader(input_path)
    writer = PdfWriter()

    for i, page in enumerate(reader.pages, start=1):
        media = page.mediabox
        w, h = float(media.width), float(media.height)
        mid = w / 2

        left = deepcopy(page)
        left.mediabox.lower_left = (0, 0)
        left.mediabox.upper_right = (mid, h)
        left.cropbox = left.mediabox
        writer.add_page(left)

        right = deepcopy(page)
        right.mediabox.lower_left = (mid, 0)
        right.mediabox.upper_right = (w, h)
        right.cropbox = right.mediabox
        writer.add_page(right)

        if verbose:
            print(f"  • Splitta side {i} → {2*i-1}/{2*i}")

    with open(output_path, 'wb') as f_out:
        writer.write(f_out)
    if verbose:
        print(f"→ Skrev: {output_path}")

def choose_files(pdf_files):
    print("Følgjande PDF-filer blei funne:\n")
    for idx, fname in enumerate(pdf_files, start=1):
        print(f"{idx:2}. {fname}")
    print("\nOppgi tala på filene du vil splitte, komma-separert (t.d. 1,3,5-7):")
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
                continue
        else:
            try:
                chosen.add(int(part))
            except ValueError:
                continue
    # filtrer vekk utanfor-range
    return [pdf_files[i-1] for i in sorted(chosen) if 1 <= i <= len(pdf_files)]

def main():
    # Finn alle PDF-ar i gjeldande mappe
    all_pdfs = [f for f in os.listdir('.') if f.lower().endswith('.pdf')]
    if not all_pdfs:
        print("Ingen PDF-filer funne her.")
        sys.exit(0)

    to_process = choose_files(sorted(all_pdfs))
    if not to_process:
        print("Ingen filer valt. Avsluttar.")
        sys.exit(0)

    suffix = "_split"
    print("\nStartar splitting...\n")
    for inp in to_process:
        base, ext = os.path.splitext(os.path.basename(inp))
        outname = f"{base}{suffix}{ext}"
        print(f"Behandlar: {inp}")
        split_pdf_vertically(inp, outname)

    print("\nAlle valde filer er behandla.")

if __name__ == "__main__":
    main()