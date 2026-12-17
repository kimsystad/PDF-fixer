# PDF-fixer

Eit enkelt program for å rydde opp i skanna PDF-ar, til dømes partitur:

- **Kvitt ut område:** fjern spiral, hol eller flekkar på same stad på alle sider
- **Beskjer:** fjern ein del av sida (t.d. 45 % av ei A3-skanning)
- **Del i to:** gjer om eit oppslag til to sider
- **Tilpass til A4**
- **Fjern blanke sider**
- **Forbetre klarheit:** kontrast og skarpheit i gråskala

Du ser resultatet før du lagrar, og originalfila blir aldri endra.

## Last ned

Gå til **[Releases](../../releases/latest)** og last ned fila for datamaskina di:

| Datamaskin | Fil |
|---|---|
| Mac med Apple-prosessor (M1, M2, M3 …) | `PDF-fixer-macOS-AppleSilicon.zip` |
| Eldre Mac med Intel-prosessor | `PDF-fixer-macOS-Intel.zip` |
| Windows 10 / 11 | `PDF-fixer-Windows.exe` |

Usikker på kva Mac du har? Klikk på Apple-menyen  → **Om denne maskinen**. Står det «Chip Apple M…», vel du Apple-prosessor.

### Opne appa første gong på Mac

Appa er ikkje registrert hos Apple, så macOS stoppar ho første gong:

1. Dobbeltklikk på zip-fila. Flytt **PDF-fixer** til **Programmer**-mappa.
2. Dobbeltklikk på PDF-fixer. Du får ei melding om at appa ikkje kan opnast. Trykk **Ferdig**.
3. Opne **Systeminnstillingar → Personvern og tryggleik**. Rull ned og trykk **Opne likevel** ved PDF-fixer.
4. Stadfest med passordet ditt eller Touch ID.

Etter dette opnar appa seg som vanleg.

### Opne appa første gong på Windows

Windows kan vise «Windows beskytta PC-en din». Trykk **Meir informasjon** og deretter **Køyr likevel**.

## Slik brukar du programmet

1. Trykk **Opne PDF**, eller dra PDF-fila inn i vindauget.
2. Slå på stega du treng i panelet til venstre:
   - **Kvitt ut område:** teikn ein firkant over spiralen i «Original». Høgreklikk på ein firkant for å fjerne han.
   - **Beskjer:** skriv inn prosent, eller dra i dei blå kantane i «Original».
3. Til høgre ser du resultatet for sida du står på.
4. Fana **Alle sider** viser heile resultatet som små bilete. Dobbeltklikk på ei side for å sjå henne stort.
5. Trykk **Lagre PDF**. Innstillingane gjeld alle sidene.

**Gode innstillingar for skanna notar** under «Forbetre klarheit»: kontrast 1,8, skarpheit 1,5 og 300 dpi.

## For utviklarar

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python pdf_fixer_gui.py
```

Du kan òg dobbeltklikke på `Start PDF-fixer.command` (macOS).

**Byggje appa lokalt:** `pip install pyinstaller && pyinstaller PDF-fixer.spec`. Resultatet hamnar i `dist/`.

**Lage ein ny versjon:** push ein tagg, til dømes `git tag v1.0.0 && git push origin v1.0.0`. GitHub byggjer då appane for macOS og Windows og legg dei ut under Releases. Arbeidsflyten ligg i `.github/workflows/build-app.yml`.

Dei gamle kommandolinjeskripta (`fit_pdf.py`, `pdf-clarity.py`, `remove_blank_interactive.py`, `split_pdf_interactive.py`) ligg framleis i repoet.
