import asyncio
import aiohttp

URL = "https://catfact.ninja/fact"


async def dohvati_cinjenicu(klijent, broj_zahtjeva):
    async with klijent.get(URL) as odgovor:
        odgovor.raise_for_status()      # provjera statusa: greška ako je 400 ili više
        podaci = await odgovor.json()   # JSON -> Python rječnik
    print(f"Stigao odgovor na zahtjev {broj_zahtjeva}.")
    return broj_zahtjeva, podaci["fact"], podaci["length"]


async def main():
    async with aiohttp.ClientSession() as klijent:   # JEDNA sesija za svih 5 zahtjeva
        korutine = [dohvati_cinjenicu(klijent, broj) for broj in range(1, 6)]
        rezultati = await asyncio.gather(*korutine)

    # tražimo najdulju činjenicu
    najdulja = rezultati[0]
    for rezultat in rezultati:
        if rezultat[2] > najdulja[2]:   # rezultat[2] je duljina
            najdulja = rezultat

    broj, tekst, duljina = najdulja
    print("\nNajdulja činjenica:")
    print(tekst)
    print(f"Duljina: {duljina} znakova")
    print(f"Dohvaćena zahtjevom broj {broj}.")


asyncio.run(main())