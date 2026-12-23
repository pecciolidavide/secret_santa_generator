"""
Passo 2: legge _build/<anno>/pw.csv e wishlist/, abbina i partecipanti e genera
in _build/<anno>/public/ il sito: index.html più una pagina <password>.html per ognuno
(più netlify.toml, che dice a Netlify di pubblicare solo public/, e slide/, con lo
script che genera la presentazione degli abbinamenti).

L'abbinamento viene salvato in _build/<anno>/abbinamenti.csv: rilanciando lo script
le pagine vengono rigenerate (es. dopo aver modificato una wishlist) SENZA cambiare
chi regala a chi. Per estrarre un nuovo abbinamento usa:  python3 script.py --nuovo

Pagine senza wishlist:  python3 script.py --senza-wishlist

Uso:  python3 script.py [--anno 2027] [--nuovo] [--senza-wishlist]
"""
import csv
import html
import os
import random
import re
import shutil
import sys

import common

# Impostati da main() in base all'anno
NOME_FILE_INPUT = FILE_ABBINAMENTI = CARTELLA_WISHLIST = CARTELLA_OUTPUT = None
INDEX_TEMPLATE = os.path.join(common.RADICE, "template", "index.html")
SLIDE_TEMPLATE = os.path.join(common.RADICE, "template", "slide")


MAX_TENTATIVI = 100_000


def leggi_dati(percorso_file):
    """Legge un file con formato 'Nome, Password, Escluso1, Escluso2, ...;'.

    Restituisce (persone, esclusioni): persone è la lista di [nome, password],
    esclusioni è {nome: insieme delle persone a cui NON deve regalare}
    (di solito quelle a cui fa già un regalo per conto suo)."""
    persone, esclusioni = [], {}
    with open(percorso_file, "r", encoding="utf-8") as f:
        for blocco in f.read().split(";"):
            riga = blocco.strip()
            if riga:
                nome, password, *esclusi = [item.strip() for item in riga.split(",")]
                persone.append([nome, password])
                esclusioni[nome] = {e for e in esclusi if e}
    nomi = {p[0] for p in persone}
    for nome, esclusi in esclusioni.items():
        sconosciuti = esclusi - nomi
        if sconosciuti:
            sys.exit(f"Errore in {percorso_file}: {nome} esclude {', '.join(sorted(sconosciuti))}, "
                     "che non è tra i partecipanti.")
    return persone, esclusioni


def valido(abbinamenti, esclusioni):
    """Nessuno regala a se stesso, né a una persona esclusa, né c'è uno scambio reciproco."""
    return all(r != d and r not in esclusioni[d] and abbinamenti[r] != d
               for d, r in abbinamenti.items())


def estrai_abbinamenti(persone, esclusioni):
    """Restituisce {donatore: ricevente}, scelto a caso (uniformemente) tra tutti gli
    abbinamenti validi: si mescolano i riceventi finché il risultato non rispetta i vincoli."""
    nomi = [p[0] for p in persone]
    for _ in range(MAX_TENTATIVI):
        abbinamenti = dict(zip(nomi, random.sample(nomi, len(nomi))))
        if valido(abbinamenti, esclusioni):
            return abbinamenti
    sys.exit("Errore: nessun abbinamento valido trovato. Le esclusioni in pw.csv "
             "sono probabilmente troppe (o i partecipanti meno di 3).")


def carica_abbinamenti(persone, esclusioni):
    """Legge abbinamenti.csv se esiste ed è coerente con pw.csv, altrimenti None."""
    if not os.path.exists(FILE_ABBINAMENTI):
        return None
    with open(FILE_ABBINAMENTI, newline="", encoding="utf-8") as f:
        abbinamenti = {r[0]: r[1] for r in csv.reader(f) if len(r) == 2}
    nomi = {p[0] for p in persone}
    if set(abbinamenti) != nomi or set(abbinamenti.values()) != nomi:
        print("abbinamenti.csv non corrisponde più a pw.csv: estraggo un nuovo abbinamento.")
        return None
    if not valido(abbinamenti, esclusioni):
        print("abbinamenti.csv non rispetta le esclusioni di pw.csv: estraggo un nuovo abbinamento.")
        return None
    return abbinamenti


def salva_abbinamenti(abbinamenti):
    with open(FILE_ABBINAMENTI, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(abbinamenti.items())


def leggi_wishlist(nome):
    """Restituisce le righe di wishlist/<nome>.txt (senza vuote né commenti)."""
    percorso = os.path.join(CARTELLA_WISHLIST, f"{nome}.txt")
    if not os.path.exists(percorso):
        return []
    with open(percorso, encoding="utf-8") as f:
        return [r.strip() for r in f if r.strip() and not r.lstrip().startswith("#")]


def voce_html(testo):
    """Escape HTML e trasforma gli URL in link cliccabili."""
    esc = html.escape(testo)
    return re.sub(r'(https?://[^\s<]+)',
                  r'<a href="\1" target="_blank" rel="noopener">\1</a>', esc)


TEMPLATE = """<!DOCTYPE html>
<html lang="it">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Secret Santa</title>
    <style>
        body {
            margin: 0;
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            background-color: #f0f2f5;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
        }
        .card {
            background: white;
            padding: 2rem 3rem;
            margin: 1rem;
            border-radius: 16px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.1);
            text-align: center;
            max-width: 32rem;
        }
        h1 { color: #333; font-weight: normal; font-size: 1.8rem; margin: 0; }
        .highlight { font-weight: bold; color: #007BFF; font-style: normal; }
        h2 { color: #555; font-weight: normal; font-size: 1.1rem; margin: 1.5rem 0 .5rem; }
        ul { text-align: left; color: #333; padding-left: 1.2rem; margin: 0; overflow-wrap: anywhere; }
        .vuota { color: #888; font-style: italic; }
    </style>
</head>
<body>
    <div class="card">
        <h1>Ciao %%DONATORE%%, tu devi fare il regalo a <em class="highlight">%%RICEVENTE%%</em></h1>
%%WISHLIST%%
    </div>
</body>
</html>"""


def scrivi_html(nome_file, donatore, ricevente, idee):
    """idee=None: pagina senza la sezione wishlist."""
    if idee is None:
        wishlist = ""
    elif idee:
        wishlist = "        <h2>Idee dalla sua wishlist</h2>\n        <ul>\n" + "\n".join(f"            <li>{voce_html(i)}</li>" for i in idee) + "\n        </ul>"
    else:
        wishlist = '        <h2>Idee dalla sua wishlist</h2>\n        <p class="vuota">Nessuna wishlist indicata: libera fantasia!</p>'
    pagina = (TEMPLATE.replace("%%DONATORE%%", html.escape(donatore))
                      .replace("%%RICEVENTE%%", html.escape(ricevente))
                      .replace("%%WISHLIST%%", wishlist))
    with open(os.path.join(CARTELLA_OUTPUT, f"{nome_file}.html"), "w", encoding="utf-8") as f:
        f.write(pagina)


def prepara_output(build):
    """Svuota public/ dalle pagine vecchie, copia index.html e scrive netlify.toml."""
    with open(os.path.join(build, "netlify.toml"), "w", encoding="utf-8") as f:
        f.write('[build]\n  publish = "public"\n')
    os.makedirs(CARTELLA_OUTPUT, exist_ok=True)
    for f in os.listdir(CARTELLA_OUTPUT):
        if f.endswith(".html"):
            os.remove(os.path.join(CARTELLA_OUTPUT, f))
    shutil.copy(INDEX_TEMPLATE, os.path.join(CARTELLA_OUTPUT, "index.html"))


def copia_slide(build):
    """Copia in slide/ il generatore della presentazione, senza toccare i file già presenti."""
    destinazione = os.path.join(build, "slide")
    os.makedirs(destinazione, exist_ok=True)
    for nome in ("genera_slide.py", "slide.tex"):
        if not os.path.exists(os.path.join(destinazione, nome)):
            shutil.copy(os.path.join(SLIDE_TEMPLATE, nome), destinazione)


def main():
    global NOME_FILE_INPUT, FILE_ABBINAMENTI, CARTELLA_WISHLIST, CARTELLA_OUTPUT
    p = common.parser("Abbina i partecipanti e genera il sito in _build/<anno>/.")
    p.add_argument("--nuovo", action="store_true", help="estrai un abbinamento nuovo")
    p.add_argument("--senza-wishlist", action="store_true",
                   help="genera le pagine senza la sezione wishlist")
    args = p.parse_args()
    dati = common.cartella_build(args.anno)
    NOME_FILE_INPUT = os.path.join(dati, "pw.csv")
    FILE_ABBINAMENTI = os.path.join(dati, "abbinamenti.csv")
    CARTELLA_WISHLIST = os.path.join(dati, "wishlist")
    CARTELLA_OUTPUT = common.cartella_public(args.anno)

    try:
        persone, esclusioni = leggi_dati(NOME_FILE_INPUT)
    except FileNotFoundError:
        sys.exit(f"Errore: '{NOME_FILE_INPUT}' non esiste. Lancia prima genera_pw.py --anno {args.anno}.")

    abbinamenti = None if args.nuovo else carica_abbinamenti(persone, esclusioni)
    if abbinamenti is None:
        abbinamenti = estrai_abbinamenti(persone, esclusioni)
        salva_abbinamenti(abbinamenti)
        print(f"Nuovo abbinamento salvato in {FILE_ABBINAMENTI}.")
    else:
        print(f"Abbinamento esistente riutilizzato da {FILE_ABBINAMENTI}.")

    prepara_output(dati)
    copia_slide(dati)
    for nome, password in persone:
        ricevente = abbinamenti[nome]
        idee = None if args.senza_wishlist else leggi_wishlist(ricevente)
        scrivi_html(password, nome, ricevente, idee)
    print(f"Generate {len(persone)} pagine in {CARTELLA_OUTPUT}/. Pubblica con: python3 pubblica.py --anno {args.anno}")


if __name__ == "__main__":
    main()
