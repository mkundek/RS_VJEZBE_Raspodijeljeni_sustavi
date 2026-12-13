# Vježba 3 – Konkurentna obrada zahtjeva prema poslužitelju „Kamere”

Raspodijeljeni sustavi 2026/2027 · izvanredni studenti · Marija Kundek

Klijent u Pythonu (`aiohttp`) koji dohvaća očitanja šest simuliranih prometnih kamera (Pula, Rovinj, Poreč) i mjeri kako broj istodobnih zahtjeva utječe na trajanje dohvata.

- Poslužitelj: `https://fipubot.unipu.hr/rs3`
- Swagger: `https://fipubot.unipu.hr/rs3/docs`

> Lozinka i JWT token nisu u repozitoriju. Klijent ih čita iz varijabli okruženja.

## Pokretanje

```powershell
python -m pip install aiohttp

$env:UNIPU_EMAIL = "imeprezime@unipu.hr"
$env:RS_LOZINKA  = "<lozinka iz registracije>"

python klijent.py registracija   # samo prvi put (ponovna registracija vraća 409)
python klijent.py z0             # Zadatak 0 – health, prijava, popis kamera
python klijent.py z1             # Zadatak 1 – sekvencijalno i konkurentno (semafor 2 i 6)
python klijent.py z2             # Zadatak 2.1–2.3 – scenariji, retry, backoff
python klijent.py z2-160         # Zadatak 2.4–2.5 – 160 konkurentnih zahtjeva, 429 i Retry-After
python klijent.py z3             # Zadatak 3 – zajednički pokus (RO-02, poteskoce, timeout 5 s)
```

U svim mjerenjima korišten je interval **`jutro`** (konstanta `INTERVAL` u `klijent.py`).

---

## Zadatak 0 – Pristup poslužitelju

### Rute (iz Swagger dokumentacije)

| Metoda | Putanja | Opis | Autentifikacija |
|---|---|---|---|
| `GET` | `/health` | provjera dostupnosti, vraća `{"status": ...}` | ne |
| `POST` | `/auth/register` | registracija, tijelo `{"unipu_email"}`, vraća lozinku; ponovno → `409` | ne |
| `POST` | `/auth/login` | prijava, tijelo `{"unipu_email", "lozinka"}`, vraća `access_token` | ne |
| `GET` | `/kamere` | popis kamera (`kamera_id`, `grad`, `ulaz`) | Bearer token |
| `GET` | `/kamere/{kamera_id}/ocitanje` | očitanje; query: `interval` (`jutro` / `noć`), `scenarij` (`normalno` / `poteskoce`), `pokusaj` (≥ 1) | Bearer token |

### curl naredbe (Git Bash)

```bash
BASE_URL="https://fipubot.unipu.hr/rs3"
EMAIL="imeprezime@unipu.hr"
LOZINKA="<lozinka>"

# 1. zatraži token
TOKEN=$(curl -s -X POST "$BASE_URL/auth/login" \
  -H "Content-Type: application/json" \
  -d "{\"unipu_email\": \"$EMAIL\", \"lozinka\": \"$LOZINKA\"}" \
  | python -c "import sys, json; print(json.load(sys.stdin)['access_token'])")

# 2. pomoću tokena dohvati popis kamera
curl -s "$BASE_URL/kamere" -H "Authorization: Bearer $TOKEN"
```

### Popis kamera (`python klijent.py z0`)

| Oznaka | Grad | Ulaz |
|---|---|---|
| _ | _ | _ |

---

## Zadatak 1 – Sekvencijalni i konkurentni dohvat

Sva očitanja dohvaćaju se u zajedničkoj sesiji (`aiohttp.ClientSession`), a konkurentnost se ograničava s `asyncio.Semaphore`. Trajanje se mjeri s `time.perf_counter()`, od slanja prvog zahtjeva za očitanje do primitka posljednjeg odgovora.

| Način dohvata | Izmjereno trajanje (s) | Broj uspješnih očitanja |
|---|---|---|
| Sekvencijalno | _ | _ |
| Konkurentno, najviše 2 aktivna zahtjeva | _ | _ |
| Konkurentno, najviše 6 aktivnih zahtjeva | _ | _ |

**Objašnjenje:** Sekvencijalno se čeka svaki od šest odgovora redom (≈ 6 × 0,3 s), sa semaforom 2 zahtjevi idu u tri grupe po dva (≈ 3 × 0,3 s), a sa semaforom 6 svih šest čeka istodobno, pa dohvat traje otprilike koliko i jedan zahtjev (≈ 0,3 s).

---

## Zadatak 2 – Testiranje konkurentnosti

### 2.1 Scenariji za PU-02

| Zahtjev | HTTP status |
|---|---|
| `scenarij=normalno` | _ |
| `scenarij=poteskoce`, `pokusaj=1` | _ |
| `scenarij=poteskoce`, `pokusaj=2` | _ |

### 2.2 i 2.3 Retry i eksponencijalni backoff

Korutina `dohvati_s_ponavljanjem` ponavlja zahtjev nakon statusa `503` ili isteka vremena (`asyncio.wait_for`), uz povećanje parametra `pokusaj`, najviše tri pokušaja. Nakon uspjeha odmah vraća rezultat. Prije 2. pokušaja čeka 0,5 s, a prije 3. 1 s (`asyncio.sleep`).

- **PU-02, `poteskoce`:** 1. pokušaj `503` → čekanje 0,5 s → 2. pokušaj `200`. Klijent sam dolazi do očitanja.
- **RO-02, `poteskoce`, timeout 1 s:** sva tri pokušaja isteknu (poslužitelj odgovara tek nakon 3 s); čekanja 0,5 s i 1 s; nakon trećeg pokušaja klijent odustaje.

Ispis (`python klijent.py z2`):

```
_
```

### 2.4 160 konkurentnih zahtjeva

Bez semafora, uz `aiohttp.TCPConnector(limit=160)`, scenarij `normalno`, samo prvi pokušaj:

| Ishod prvog pokušaja | Broj |
|---|---|
| `200` | _ |
| `429` | _ |
| Vrijednost zaglavlja `Retry-After` | _ |

### 2.5 Automatsko čekanje nakon 429

Nakon `429` klijent pročita `Retry-After`, pričeka toliko sekundi (`asyncio.sleep`) i ponovi samo taj zahtjev, ako mu je preostao pokušaj.

| | Broj |
|---|---|
| Prvi pokušaj `200` | _ |
| Prvi pokušaj `429` | _ |
| Od odbijenih naknadno uspjelo | _ |

---

## Zadatak 3 – Istodobna očitanja različitih studenata

Na zajednički znak svaki sudionik pošalje jedan zahtjev za RO-02 (`scenarij=poteskoce`, timeout 5 s): `python klijent.py z3`.

| Broj sudionika | HTTP statusi prvih pokušaja | `Retry-After` odbijenog zahtjeva |
|---|---|---|
| _ | _ | _ |

**PITANJE:** Koliko zahtjeva od različitih studenata poslužitelj može istovremeno obrađivati? **_** (iz polja `detail` odgovora `429`)

---

## Primjer završnog izvještaja

```GET /health -> 200 {'status': 'ok, živ sam i zdrav!'}
Postavi varijable okruženja UNIPU_EMAIL i RS_LOZINKA.
PS C:\Users\marij\AppData\Local\Programs\Microsoft VS Code> mkundek@unipu.hr
mkundek@unipu.hr : The term 'mkundek@unipu.hr' is not recognized as the name of a cmdlet, function, script file, or operab
le program. Check the spelling of the name, or if a path was included, verify that the path is correct and try again.
At line:1 char:1
+ mkundek@unipu.hr
+ ~~~~~~~~~~~~~~~~
_
```
