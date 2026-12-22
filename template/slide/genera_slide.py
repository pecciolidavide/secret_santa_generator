"""
Genera le slide (beamer) che svelano gli abbinamenti del Secret Santa.

Questa cartella è autonoma: va dentro la repo dell'anno (secret_santa_<anno>), accanto
ad abbinamenti.csv. Legge ../abbinamenti.csv e slide.tex e scrive qui
secret_santa_<anno>.tex e, se pdflatex è installato, secret_santa_<anno>.pdf.

Le persone compaiono in ordine casuale, diverso a ogni esecuzione: nell'ordine di
abbinamenti.csv ogni risposta sarebbe il nome della slide precedente.

Uso:  python3 slide/genera_slide.py [--anno 2027]
"""
import argparse
import csv
import datetime
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile

CARTELLA = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(CARTELLA)
FILE_ABBINAMENTI = os.path.join(REPO, "abbinamenti.csv")
FILE_TEMPLATE = os.path.join(CARTELLA, "slide.tex")

SPECIALI_LATEX = {
    "\\": r"\textbackslash{}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
    **{c: "\\" + c for c in "&%$#_{}"},
}


def anno_predefinito():
    """L'anno in fondo al nome della cartella (2026, secret_santa_2026), altrimenti quello corrente."""
    m = re.search(r"(20\d\d)$", os.path.basename(REPO))
    return int(m.group(1)) if m else datetime.date.today().year


def leggi_abbinamenti():
    """Restituisce la lista di coppie (donatore, ricevente)."""
    try:
        with open(FILE_ABBINAMENTI, newline="", encoding="utf-8-sig") as f:
            coppie = [(r[0].strip(), r[1].strip()) for r in csv.reader(f) if len(r) == 2]
    except FileNotFoundError:
        sys.exit(f"Errore: '{FILE_ABBINAMENTI}' non esiste. La cartella slide/ va messa accanto ad abbinamenti.csv.")
    if not coppie:
        sys.exit(f"Errore: nessun abbinamento in '{FILE_ABBINAMENTI}'.")
    return coppie


def escape_latex(testo):
    return "".join(SPECIALI_LATEX.get(c, c) for c in testo)


def compila(file_tex):
    """Compila in una cartella temporanea, così qui resta solo il PDF."""
    nome_pdf = os.path.splitext(os.path.basename(file_tex))[0] + ".pdf"
    with tempfile.TemporaryDirectory() as tmp:
        for _ in range(2):  # il centraggio (TikZ) è corretto solo dalla seconda passata
            r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error",
                                f"-output-directory={tmp}", os.path.basename(file_tex)],
                               cwd=CARTELLA, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            if r.returncode != 0:
                coda = r.stdout.decode("utf-8", "replace").splitlines()[-25:]
                sys.exit("\n".join(coda) + f"\n\nErrore: pdflatex non è riuscito a compilare {file_tex}.")
        return shutil.copy(os.path.join(tmp, nome_pdf), CARTELLA)


def main():
    p = argparse.ArgumentParser(description="Genera le slide degli abbinamenti.")
    p.add_argument("--anno", type=int, default=anno_predefinito(),
                   help="anno sul titolo (default: dal nome della cartella, o anno corrente)")
    anno = p.parse_args().anno

    coppie = leggi_abbinamenti()
    random.shuffle(coppie)
    slide = "\n".join(f"\\abbinamento{{{escape_latex(ricevente)}}}{{{escape_latex(donatore)}}}"
                      for donatore, ricevente in coppie)
    with open(FILE_TEMPLATE, encoding="utf-8") as f:
        # Via i commenti iniziali: citano i segnaposto
        corpo = re.sub(r"\A(%.*\n)+", "", f.read())
    file_tex = os.path.join(CARTELLA, f"secret_santa_{anno}.tex")
    with open(file_tex, "w", encoding="utf-8") as f:
        f.write(corpo.replace("@@ANNO@@", str(anno)).replace("@@SLIDE@@", slide))

    if shutil.which("pdflatex") is None:
        sys.exit(f"Scritto {file_tex}, ma pdflatex non è installato: "
                 "installa TeX Live oppure compila il file su Overleaf.")
    print(f"Create le slide per {len(coppie)} persone: {compila(file_tex)}")


if __name__ == "__main__":
    main()
