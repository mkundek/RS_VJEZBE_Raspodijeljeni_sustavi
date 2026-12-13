"""
Vježba 3 – Konkurentna obrada zahtjeva prema poslužitelju "Kamere"
Raspodijeljeni sustavi 2026/2027

Pokretanje (lozinka se NE upisuje u kod, nego u varijable okruženja):

    PowerShell:
        $env:UNIPU_EMAIL = "imeprezime@unipu.hr"
        $env:RS_LOZINKA  = "lozinka_iz_registracije"
        python klijent.py z0

    Naredbe:
        python klijent.py registracija   -> jednokratna registracija (ispiše lozinku)
        python klijent.py z0             -> zadatak 0: health, prijava, popis kamera
        python klijent.py z1             -> zadatak 1: sekvencijalno / semafor 2 / semafor 6
        python klijent.py z2             -> zadatak 2.1 - 2.3: scenariji, retry, backoff
        python klijent.py z2-160         -> zadatak 2.4 - 2.5: 160 konkurentnih zahtjeva
        python klijent.py z3             -> zadatak 3: jedan zahtjev RO-02 (zajednički pokus)
"""

import asyncio
import os
import sys
import time

import aiohttp

BASE_URL = os.environ.get("RS_BASE_URL", "https://fipubot.unipu.hr/rs3")
INTERVAL = "jutro"          # odabrani interval, isti u svim mjerenjima ("jutro" ili "noć")


#prijava
async def registracija(sesija, email):
    async with sesija.post(f"{BASE_URL}/auth/register", json={"unipu_email": email}) as odgovor:
        if odgovor.status == 409:
            print("Adresa je već registrirana (409) - koristi postojeću lozinku.")
            return None
        odgovor.raise_for_status()
        podaci = await odgovor.json()
        print("Registracija uspješna. Spremi lozinku (ne stavljaj je u repozitorij):", podaci["lozinka"])
        return podaci["lozinka"]


async def prijava(sesija):
    email = os.environ.get("UNIPU_EMAIL")
    lozinka = os.environ.get("RS_LOZINKA")
    if not email or not lozinka:
        sys.exit("Postavi varijable okruženja UNIPU_EMAIL i RS_LOZINKA.")
    async with sesija.post(f"{BASE_URL}/auth/login",
                           json={"unipu_email": email, "lozinka": lozinka}) as odgovor:
        if odgovor.status == 401:
            sys.exit("Prijava neuspješna (401): kriva adresa ili lozinka.")
        odgovor.raise_for_status()
        podaci = await odgovor.json()
        return {"Authorization": f"Bearer {podaci['access_token']}"}   # zaglavlje za sve zahtjeve


async def dohvati_kamere(sesija, zaglavlja):
    async with sesija.get(f"{BASE_URL}/kamere", headers=zaglavlja) as odgovor:
        odgovor.raise_for_status()
        return await odgovor.json()


async def zahtjev_ocitanje(sesija, zaglavlja, kamera_id, scenarij="normalno", pokusaj=1):
    """Jedan GET /kamere/{id}/ocitanje. Vraća (status, podaci ili None, Retry-After ili None, detail)."""
    parametri = {"interval": INTERVAL, "scenarij": scenarij, "pokusaj": pokusaj}
    async with sesija.get(f"{BASE_URL}/kamere/{kamera_id}/ocitanje",
                          headers=zaglavlja, params=parametri) as odgovor:
        if odgovor.status == 200:
            return 200, await odgovor.json(), None, None
        retry_after = odgovor.headers.get("Retry-After")
        try:
            detail = (await odgovor.json()).get("detail")
        except (aiohttp.ContentTypeError, ValueError):
            detail = None
        return odgovor.status, None, retry_after, detail


# retry + backoff + 429
async def dohvati_s_ponavljanjem(sesija, zaglavlja, kamera_id, scenarij="normalno",
                                 timeout=None, max_pokusaja=3, ispis=True, semafor=None):
    """
    Ponavlja zahtjev nakon 503, isteka vremena ili 429 (najviše max_pokusaja).
    Backoff: 0.5 s prije 2. pokušaja, 1 s prije 3. ... ; kod 429 čeka Retry-After.
    Vraća rječnik s očitanjem (ili None) i podacima o pokušajima.
    """
    odgoda = 0.5
    statusi = []
    retry_after_vrijednosti = []
    for pokusaj in range(1, max_pokusaja + 1):
        if ispis:
            print(f"  {kamera_id}: pokušaj {pokusaj}/{max_pokusaja}")
        try:
            korutina = zahtjev_ocitanje(sesija, zaglavlja, kamera_id, scenarij, pokusaj)
            if semafor:
                async with semafor:
                    status, podaci, retry_after, detail = await asyncio.wait_for(korutina, timeout)
            else:
                status, podaci, retry_after, detail = await asyncio.wait_for(korutina, timeout)
        except asyncio.TimeoutError:
            status, podaci, retry_after, detail = "timeout", None, None, None
        statusi.append(status)

        if status == 200:                                   # uspjeh 
            if ispis:
                print(f"  {kamera_id}: uspjeh, broj vozila {podaci['broj_vozila']}")
            return {"ocitanje": podaci, "pokusaja": pokusaj, "statusi": statusi,
                    "retry_after": retry_after_vrijednosti}

        if status not in (503, 429, "timeout"):           
            if ispis:
                print(f"  {kamera_id}: status {status} ({detail}) – ne ponavljam")
            break

        if pokusaj == max_pokusaja:                        
            if ispis:
                print(f"  {kamera_id}: status {status} – odustajem")
            break

        if status == 429:                                   # poslužitelj kaže koliko čekati
            retry_after_vrijednosti.append(retry_after)
            cekanje = float(retry_after) if retry_after else odgoda
        else:                                               # 503 ili timeout.. backoff
            cekanje = odgoda
            odgoda *= 2
        if ispis:
            print(f"  {kamera_id}: status {status}, čekam {cekanje} s")
        await asyncio.sleep(cekanje)

    return {"ocitanje": None, "pokusaja": len(statusi), "statusi": statusi,
            "retry_after": retry_after_vrijednosti}


async def zadatak0():
    async with aiohttp.ClientSession() as sesija:
        async with sesija.get(f"{BASE_URL}/health") as odgovor:
            print("GET /health ->", odgovor.status, await odgovor.json())
        zaglavlja = await prijava(sesija)
        print("Prijava uspješna, token dobiven.")
        kamere = await dohvati_kamere(sesija, zaglavlja)
        print(f"\n{'Oznaka':<8} {'Grad':<10} Ulaz")
        for k in kamere:
            print(f"{k['kamera_id']:<8} {k['grad']:<10} {k['ulaz']}")


#zadatak 1
async def jedno_ocitanje(sesija, zaglavlja, kamera_id, semafor=None):
    if semafor:
        async with semafor:
            return await zahtjev_ocitanje(sesija, zaglavlja, kamera_id)
    return await zahtjev_ocitanje(sesija, zaglavlja, kamera_id)


def izvjestaj(naziv, trajanje, rezultati):
    uspjesni = [podaci for status, podaci, _, _ in rezultati if status == 200]
    po_gradu = {}
    for o in uspjesni:                                    
        po_gradu[o["grad"]] = po_gradu.get(o["grad"], 0) + o["broj_vozila"]
    print(f"{naziv:<45} {trajanje:6.2f} s   uspješnih: {len(uspjesni)}/{len(rezultati)}   "
          f"vozila po gradu: {po_gradu}")
    return trajanje, len(uspjesni)


async def zadatak1():
    async with aiohttp.ClientSession() as sesija:          
        zaglavlja = await prijava(sesija)
        kamere = [k["kamera_id"] for k in await dohvati_kamere(sesija, zaglavlja)]
        print(f"Kamere: {kamere}, interval: {INTERVAL}\n")
        tablica = []

        #sekvencijalno – jedno po jedno
        start = time.perf_counter()
        rezultati = []
        for kamera_id in kamere:
            rezultati.append(await zahtjev_ocitanje(sesija, zaglavlja, kamera_id))
        tablica.append(("Sekvencijalno", *izvjestaj("Sekvencijalno", time.perf_counter() - start, rezultati)))

        #konkurentno uz semafor
        for limit in (2, 6):
            semafor = asyncio.Semaphore(limit)
            start = time.perf_counter()
            rezultati = await asyncio.gather(*[jedno_ocitanje(sesija, zaglavlja, k, semafor) for k in kamere])
            naziv = f"Konkurentno, najviše {limit} aktivna zahtjeva" if limit == 2 else \
                    f"Konkurentno, najviše {limit} aktivnih zahtjeva"
            tablica.append((naziv, *izvjestaj(naziv, time.perf_counter() - start, rezultati)))

    print("\n| Način dohvata | Izmjereno trajanje (s) | Broj uspješnih očitanja |")
    print("|---|---|---|")
    for naziv, trajanje, uspjesnih in tablica:
        print(f"| {naziv} | {trajanje:.2f} | {uspjesnih} |")


#zadatak 2 (2.1 - 2.3)
async def zadatak2():
    async with aiohttp.ClientSession() as sesija:
        zaglavlja = await prijava(sesija)

        print("2.1 Ručni zahtjevi za PU-02")
        for scenarij, pokusaj in (("normalno", 1), ("poteskoce", 1), ("poteskoce", 2)):
            status, _, _, _ = await zahtjev_ocitanje(sesija, zaglavlja, "PU-02", scenarij, pokusaj)
            print(f"  scenarij={scenarij}, pokusaj={pokusaj} -> HTTP {status}")

        print("\n2.2 Retry: PU-02, scenarij=poteskoce")
        r = await dohvati_s_ponavljanjem(sesija, zaglavlja, "PU-02", "poteskoce")
        print(f"  rezultat: {'očitanje dobiveno' if r['ocitanje'] else 'neuspjeh'}, "
              f"pokušaja: {r['pokusaja']}, statusi: {r['statusi']}")

        print("\n2.3 Retry + backoff: RO-02, scenarij=poteskoce, timeout 1 s")
        start = time.perf_counter()
        r = await dohvati_s_ponavljanjem(sesija, zaglavlja, "RO-02", "poteskoce", timeout=1)
        print(f"  rezultat: {'očitanje dobiveno' if r['ocitanje'] else 'neuspjeh'}, "
              f"pokušaja: {r['pokusaja']}, statusi: {r['statusi']}, "
              f"ukupno {time.perf_counter() - start:.2f} s")


# zadatak 2 (2.4 - 2.5)
async def zadatak2_160(broj=160):
    konektor = aiohttp.TCPConnector(limit=broj)            
    async with aiohttp.ClientSession(connector=konektor) as sesija:
        zaglavlja = await prijava(sesija)
        kamere = [k["kamera_id"] for k in await dohvati_kamere(sesija, zaglavlja)]
        ciljevi = [kamere[i % len(kamere)] for i in range(broj)]

        print(f"2.4 {broj} konkurentnih zahtjeva, samo prvi pokušaj, bez semafora")
        rezultati = await asyncio.gather(*[zahtjev_ocitanje(sesija, zaglavlja, k) for k in ciljevi])
        statusi = [r[0] for r in rezultati]
        retry_after = {r[2] for r in rezultati if r[0] == 429}
        print(f"  200: {statusi.count(200)}   429: {statusi.count(429)}   "
              f"ostalo: {len(statusi) - statusi.count(200) - statusi.count(429)}")
        print(f"  Retry-After: {retry_after if retry_after else 'nije bilo 429'}")

        print(f"\n2.5 Ponovljeni pokus: {broj} zahtjeva uz automatsko čekanje nakon 429")
        rezultati = await asyncio.gather(*[
            dohvati_s_ponavljanjem(sesija, zaglavlja, k, ispis=False) for k in ciljevi])
        prvi_429 = [r for r in rezultati if r["statusi"][0] == 429]
        naknadno_uspjelo = [r for r in prvi_429 if r["ocitanje"] is not None]
        prvi_200 = sum(1 for r in rezultati if r["statusi"][0] == 200)
        print(f"  prvi pokušaj 200: {prvi_200}   prvi pokušaj 429: {len(prvi_429)}")
        print(f"  od odbijenih naknadno uspjelo: {len(naknadno_uspjelo)}/{len(prvi_429)}")
        print(f"  ukupno uspješnih: {sum(1 for r in rezultati if r['ocitanje'])}/{broj}")


# zadatak 3
async def zadatak3():
    async with aiohttp.ClientSession() as sesija:
        zaglavlja = await prijava(sesija)
        print("Zadatak 3: RO-02, scenarij=poteskoce, timeout 5 s - pokreni na zajednički znak")
        start = time.perf_counter()
        try:
            status, podaci, retry_after, detail = await asyncio.wait_for(
                zahtjev_ocitanje(sesija, zaglavlja, "RO-02", "poteskoce"), timeout=5)
        except asyncio.TimeoutError:
            status, podaci, retry_after, detail = "timeout", None, None, None
        print(f"  HTTP status: {status} ({time.perf_counter() - start:.2f} s)")
        if status == 200:
            print(f"  broj vozila: {podaci['broj_vozila']}")
        if retry_after:
            print(f"  Retry-After: {retry_after}")
        if detail:
            print(f"  detail: {detail}")


# pokretanje
async def main():
    naredba = sys.argv[1] if len(sys.argv) > 1 else "z0"
    if naredba == "registracija":
        email = os.environ.get("UNIPU_EMAIL") or sys.exit("Postavi UNIPU_EMAIL.")
        async with aiohttp.ClientSession() as sesija:
            await registracija(sesija, email)
    elif naredba == "z0":
        await zadatak0()
    elif naredba == "z1":
        await zadatak1()
    elif naredba == "z2":
        await zadatak2()
    elif naredba == "z2-160":
        await zadatak2_160()
    elif naredba == "z3":
        await zadatak3()
    else:
        print(__doc__)


if __name__ == "__main__":
    asyncio.run(main())
