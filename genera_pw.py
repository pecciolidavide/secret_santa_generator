"""
Passo 1: chiede i partecipanti e crea, in _build/<anno>/:
  - pw.csv                  (Nome, Password, Escluso1, Escluso2, ...;)
  - wishlist/<Nome>.txt     (un file vuoto da compilare per ogni persona)

Uso:  python3 genera_pw.py [--anno 2027]
"""
import os
import secrets
import string

import common

FILE_OUTPUT = "pw.csv"
CARTELLA_WISHLIST = "wishlist"
LUNGHEZZA_PASSWORD = 12
ALFABETO = string.ascii_letters + string.digits

INTESTAZIONE_WISHLIST = """\
# Wishlist di {nome}
# Scrivi un'idea per riga (testo o link). Le righe che iniziano con # vengono ignorate.
"""


def genera_password(gia_usate):
    while True:
        pw = "".join(secrets.choice(ALFABETO) for _ in range(LUNGHEZZA_PASSWORD))
        if pw not in gia_usate:
            return pw


def chiedi_partecipanti():
    print("Inserisci i partecipanti, uno alla volta. Invio vuoto sul nome per terminare.\n")
    nomi = []
    while True:
        nome = input(f"Nome #{len(nomi) + 1}: ").strip()
        if not nome:
            break
        if any(c in nome for c in ",;/\\") or nome.startswith("."):
            print("  Il nome non può contenere , ; / \\ né iniziare con un punto.")
            continue
        if any(n.lower() == nome.lower() for n in nomi):
            print("  Nome già inserito.")
            continue
        nomi.append(nome)
    return nomi


def chiedi_esclusioni(nomi):
    """Per ogni persona, chiede a chi NON deve regalare (es. a chi fa già un regalo)."""
    print("\nPer ognuno, scrivi a chi NON deve fare il regalo nel Secret Santa")
    print("(es. il partner o chi riceve già un suo regalo), separati da virgola.")
    print("Lascia vuoto se nessuno. Vale in una sola direzione: se serve anche")
    print("il contrario, indicalo anche per l'altra persona.\n")
    per_minuscolo = {n.lower(): n for n in nomi}
    esclusioni = {}
    for nome in nomi:
        while True:
            risposta = input(f"{nome} non regala a: ").strip()
            voci = [v.strip() for v in risposta.split(",") if v.strip()]
            sconosciuti = [v for v in voci if v.lower() not in per_minuscolo]
            if sconosciuti:
                print(f"  Non tra i partecipanti: {', '.join(sconosciuti)}.")
                continue
            esclusi = [per_minuscolo[v.lower()] for v in voci]
            if nome in esclusi:
                print("  Nessuno regala comunque a se stesso: non serve indicarlo.")
                esclusi.remove(nome)
            esclusioni[nome] = list(dict.fromkeys(esclusi))
            break
    return esclusioni


def main():
    anno = common.parser("Crea pw.csv e le wishlist per un anno.").parse_args().anno
    dati = common.cartella_build(anno)
    file_output = os.path.join(dati, FILE_OUTPUT)
    cartella_wishlist = os.path.join(dati, CARTELLA_WISHLIST)

    print(f"=== Secret Santa {anno} (dati in {dati}) ===\n")
    if os.path.exists(file_output):
        risposta = input(f"{file_output} esiste già e verrà sovrascritto. Continuare? [s/N] ")
        if risposta.strip().lower() != "s":
            print("Annullato.")
            return

    nomi = chiedi_partecipanti()
    if len(nomi) < 3:
        print("Servono almeno 3 partecipanti. Nessun file scritto.")
        return
    esclusioni = chiedi_esclusioni(nomi)

    usate = set()
    righe = []
    for nome in nomi:
        pw = genera_password(usate)
        usate.add(pw)
        campi = [nome, pw] + esclusioni[nome]
        righe.append(", ".join(campi) + ";")

    os.makedirs(dati, exist_ok=True)
    with open(file_output, "w", encoding="utf-8") as f:
        f.write("\n".join(righe) + "\n")

    os.makedirs(cartella_wishlist, exist_ok=True)
    nuove = 0
    for nome in nomi:
        percorso = os.path.join(cartella_wishlist, f"{nome}.txt")
        if os.path.exists(percorso):  # non sovrascrivere liste già compilate
            continue
        with open(percorso, "w", encoding="utf-8") as f:
            f.write(INTESTAZIONE_WISHLIST.format(nome=nome))
        nuove += 1

    print(f"\nScritto {file_output} con {len(nomi)} partecipanti.")
    print(f"Create {nuove} wishlist in {cartella_wishlist}/ (quelle già esistenti non sono state toccate).")


if __name__ == "__main__":
    main()
