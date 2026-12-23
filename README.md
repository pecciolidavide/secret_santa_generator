# Secret Santa Generator

Tutto il necessario per organizzare ogni anno un Secret Santa con un sito statico su Netlify: ogni partecipante inserisce la propria password e vede a chi deve fare il regalo, insieme alla wishlist di quella persona. Serve solo Python 3, senza dipendenze (più LaTeX, solo per le slide).

Questa repo contiene solo gli script e il template. Tutto ciò che riguarda un anno, dati compresi, vive in `_build/<anno>/`, che è la working copy di una repo separata e privata, `secret_santa_<anno>`. Netlify pubblica **solo** la sottocartella `public/`.

```
secret_santa_generator/
├── genera_pw.py  script.py  pubblica.py  common.py
├── template/index.html        pagina d'ingresso (copiata nel sito)
├── template/slide/            generatore delle slide (copiato nella repo dell'anno)
└── _build/                    ignorato da git in questa repo
    └── <anno>/                = repo secret_santa_<anno>
        ├── pw.csv  abbinamenti.csv  wishlist/    dati dell'anno (non pubblicati)
        ├── slide/                                presentazione degli abbinamenti (non pubblicata)
        ├── netlify.toml                          publish = "public"
        └── public/                               il sito: index.html + <password>.html
```

Tutti gli script accettano `--anno AAAA` (default: anno corrente) e si possono lanciare da qualsiasi cartella.

## Flusso di lavoro

1. **Partecipanti**: `python3 genera_pw.py`
2. **Wishlist**: compila `_build/<anno>/wishlist/<Nome>.txt`.
3. **Genera il sito**: `python3 script.py`
4. **Pubblica**: `python3 pubblica.py`
5. Manda a ciascuno l'indirizzo Netlify e la sua password (seconda colonna di `_build/<anno>/pw.csv`).

I dati dell'anno sono salvati su GitHub dal passo 4, nella repo `secret_santa_<anno>` (privata).

## `genera_pw.py`

```bash
python3 genera_pw.py [--anno 2027]
```

Chiede i nomi dei partecipanti (invio vuoto sul nome per terminare), poi per ognuno a chi **non** deve fare il regalo (es. il partner, o chi riceve già un suo regalo per conto suo), e crea in `_build/<anno>/`:

- `pw.csv`, con una riga `Nome, Password, Escluso1, Escluso2, ...;` per persona e password casuali di 12 caratteri;
- `wishlist/<Nome>.txt`, un file con un commento d'istruzioni per ogni persona. Quelli già esistenti non vengono toccati.

Se `pw.csv` esiste già chiede conferma prima di sovrascriverlo. Servono almeno 3 partecipanti. I nomi non possono contenere `,` `;` `/` `\` né iniziare con un punto, e non possono essere doppi.

Se preferisci scrivere `pw.csv` a mano, il formato è:

```
Anna, x7Kq2mP9aZt4, Bruno;
Bruno, Gd83LwQ1rVn2, Anna, Chiara;
Chiara, uYe40TbHs6c1;
Dario, 2JfNx8WzKo5m;
```

Dopo la password vengono, separate da virgola, le persone a cui quel partecipante non deve regalare (anche nessuna). L'esclusione vale **in una sola direzione**: nell'esempio Bruno non regala a Chiara, ma Chiara può regalare a Bruno. Per una coppia va indicata da entrambe le parti, come Anna e Bruno. I nomi esclusi devono essere tra i partecipanti, altrimenti `script.py` si ferma.

## `script.py`

```bash
python3 script.py [--anno 2027] [--nuovo] [--senza-wishlist]
```

Legge `pw.csv` e `wishlist/`, abbina i partecipanti, salva l'abbinamento in `abbinamenti.csv` e scrive in `_build/<anno>/public/` `index.html` più una pagina `<password>.html` per ciascuno, e `netlify.toml` nella cartella dell'anno. Le pagine vecchie in `public/` vengono eliminate prima.

| Comando | Cosa succede |
| --- | --- |
| `python3 script.py` la prima volta | Estrae l'abbinamento, lo salva e genera il sito |
| `python3 script.py` con `abbinamenti.csv` presente | **Riutilizza** l'abbinamento e rigenera solo le pagine: serve dopo aver modificato una wishlist, senza cambiare chi regala a chi |
| `python3 script.py --nuovo` | Ignora `abbinamenti.csv`, estrae un abbinamento nuovo, lo salva e rigenera il sito |
| `python3 script.py --senza-wishlist` | Come sopra, ma le pagine dicono solo a chi fare il regalo, senza la sezione wishlist. Si combina con `--nuovo` |

Se `pw.csv` cambia (persone aggiunte o tolte), l'abbinamento salvato non corrisponde più e viene rifatto da capo, con un messaggio. Se manca `pw.csv` lo script si ferma.

### Come avviene l'abbinamento

I riceventi vengono mescolati a caso finché l'abbinamento non rispetta tre regole:

1. nessuno regala a se stesso;
2. nessuno regala a una persona che ha escluso in `pw.csv`;
3. non ci sono scambi reciproci (se A regala a B, B non regala ad A).

L'abbinamento è quindi scelto a caso, con uguale probabilità, tra tutti quelli validi. Se dopo 100 000 tentativi non ne trova uno, lo script si ferma: le esclusioni sono troppe.

Un abbinamento salvato che non rispetta più le esclusioni di `pw.csv` (perché le hai cambiate) viene rifatto da capo, con un messaggio.

## Wishlist

Una per persona, in `_build/<anno>/wishlist/<Nome>.txt`: un'idea per riga, testo o link. Le righe vuote e quelle che iniziano con `#` sono ignorate, i link diventano cliccabili. Nella pagina di chi regala compare la wishlist del ricevente; se è vuota compare "Nessuna wishlist indicata".

## Slide degli abbinamenti

```bash
python3 _build/2027/slide/genera_slide.py [--anno 2027]
```

Crea `slide/secret_santa_<anno>.pdf`: un titolo e poi, per ogni persona, una slide "TIZIO, il suo *Secret Santa* è…" seguita da una con il solo nome di chi gli fa il regalo. L'ordine delle persone è casuale e cambia a ogni esecuzione. Se `pdflatex` non è installato viene scritto solo il `.tex`, da compilare per esempio su Overleaf.

`script.py` copia `template/slide/` nella cartella dell'anno, senza sovrascrivere i file già presenti: `slide.tex` si può quindi personalizzare per la singola edizione. La cartella è autonoma: per aggiungerla a una repo già esistente basta copiarla accanto ad `abbinamenti.csv`.

```bash
cp -r template/slide <percorso>/secret_santa_2026/
```

Dopo `script.py --nuovo` le slide vanno rigenerate. `pubblica.py` salva anche `slide/` nella repo privata, ma non nel sito.

## `pubblica.py`

```bash
python3 pubblica.py [--anno 2027]
```

Fa commit e push di tutto `_build/<anno>/` (dati compresi) nella repo `secret_santa_<anno>` (l'account è in `common.py`, costante `OWNER`).

- **Prima volta in un anno**: inizializza git in `_build/<anno>/`, poi collega la repo se esiste già oppure la crea **privata** con `gh`.
- **Volte successive**: commit "Aggiornamento AAAA-MM-GG" (solo se ci sono modifiche) e push.

Richiede `gh` autenticato.

### Netlify

Collega la repo `secret_santa_<anno>` a Netlify una volta sola: nessun build command, e `netlify.toml` imposta già `public` come cartella pubblicata. `pw.csv`, `abbinamenti.csv` e `wishlist/` restano nella repo ma non vengono serviti. Ogni `pubblica.py` aggiorna il sito.

## Un nuovo anno

```bash
python3 genera_pw.py --anno 2027
# compila _build/2027/wishlist/
python3 script.py --anno 2027
python3 pubblica.py --anno 2027
```

## Limiti di sicurezza

La protezione è solo l'oscurità del nome del file: chi conosce l'URL `.../<password>.html` vede l'abbinamento. Chi ha accesso alla repo `secret_santa_<anno>` vede tutto, `pw.csv` e `abbinamenti.csv` compresi. Va bene tra amici; tieni le repo private e usa password lunghe e casuali, come quelle generate da `genera_pw.py`.
