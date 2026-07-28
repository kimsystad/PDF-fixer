#!/usr/bin/env python3
import os
import sys
import fitz            # pip install pymupdf
from PIL import Image, ImageEnhance
from io import BytesIO

# Justeringsparametrar – du kan eksperimentere med desse
CONTRAST = 1.5
SHARPNESS = 2.0
SCALE = 2

def enhance_image(pix, contrast=CONTRAST, sharpness=SHARPNESS):
    """
    Tar ein fitz.Pixmap, konverterer til PIL.Image,
    aukar kontrast og skarpheit, returnerer PIL.Image.
    """
    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    img = img.convert("L")  # gråskala

    # Øk kontrast
    enhancer = ImageEnhance.Contrast(img)
    img = enhancer.enhance(contrast)

    # Øk skarphet
    enhancer = ImageEnhance.Sharpness(img)
    img = enhancer.enhance(sharpness)

    return img

def enhance_pdf(input_path: str, output_path: str):
    doc = fitz.open(input_path)
    out = fitz.open()

    for page_num, page in enumerate(doc, start=1):
        # rendrer sida med skalering
        mat = fitz.Matrix(SCALE, SCALE)
        pix = page.get_pixmap(matrix=mat, alpha=False)

        # forbetrar biletet
        img = enhance_image(pix)

        # skriv PIL-bilet til PNG-byte­stream
        img_bytes = BytesIO()
        img.save(img_bytes, format="PNG")
        img_stream = img_bytes.getvalue()

        # opprett ny PDF-side med ORIGINALE dimensioner
        rect = page.rect
        new_page = out.new_page(width=rect.width, height=rect.height)
        new_page.insert_image(rect, stream=img_stream)

        print(f"✔ Forbetra side {page_num}")

    out.save(output_path)
    print(f"\n→ Lagra: {output_path}\n")

def choose_files(pdf_files):
    print("Følgjande PDF-filer blei funne:\n")
    for idx, fname in enumerate(pdf_files, start=1):
        print(f"{idx:2}. {fname}")
    print("\nOppgi tala på filene du vil forbetre (t.d. 1,3,5-7):")
    sel = input("> ").strip()
    chosen = set()
    for part in sel.split(','):
        part = part.strip()
        if '-' in part:
            try:
                a, b = map(int, part.split('-',1))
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
    # Finn alle PDF-ar i gjeldande mappe
    all_pdfs = sorted(f for f in os.listdir('.') if f.lower().endswith('.pdf'))
    if not all_pdfs:
        print("Ingen PDF-filer funne her.")
        sys.exit(0)

    to_process = choose_files(all_pdfs)
    if not to_process:
        print("Ingen filer valt. Avsluttar.")
        sys.exit(0)

    print("\nStartar forbetring av vald(e) fil(er)...\n")
    for inp in to_process:
        base, ext = os.path.splitext(inp)
        outname = f"{base}_enhanced{ext}"
        print(f"Behandlar: {inp}")
        enhance_pdf(inp, outname)

    print("Alle valde filer er ferdig prosessert.")

if __name__ == '__main__':
    main()