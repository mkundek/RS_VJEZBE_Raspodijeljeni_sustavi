import asyncio
import random
import aiohttp

URL = "https://catfact.ninja/fact"
SIMULACIJA = False         # True = provjera simulacijom, False = stvarni API



async def dohvati_cinjenicu(klijent, broj_zahtjeva):
    async with klijent.get(URL) as odgovor:
        odgovor.raise_for_status()          
        podaci = await odgovor.json()
        return podaci["fact"]


#provjera 
pokusaji_sim = {}         


async def dohvati_cinjenicu_sim(klijent, broj_zahtjeva):
    pokusaji_sim[broj_zahtjeva] = pokusaji_sim.get(broj_zahtjeva, 0) + 1
    pokusaj = pokusaji_sim[broj_zahtjeva]

    if broj_zahtjeva == 2 and pokusaj == 1:
        await asyncio.sleep(3)              # zakasni u prvom pokušaju (> 2 s)
    if broj_zahtjeva == 5:
        await asyncio.sleep(0.1)            # svaki put vrati 503
        raise aiohttp.ClientResponseError(
            request_info=None, history=(), status=503, message="Service Unavailable")

    await asyncio.sleep(random.uniform(0.1, 0.5))
    return f"Simulirana činjenica broj {broj_zahtjeva}."



async def dohvati_s_ponavljanjem(klijent, broj_zahtjeva, semafor):
    max_pokusaja = 3
    odgoda = 0.5                                  
    dohvat = dohvati_cinjenicu_sim if SIMULACIJA else dohvati_cinjenicu

    for pokusaj in range(1, max_pokusaja + 1):
        async with semafor:                      
            try:
                cinjenica = await asyncio.wait_for(dohvat(klijent, broj_zahtjeva), timeout=2)
                return broj_zahtjeva, pokusaj, cinjenica, None       
            except asyncio.TimeoutError:
                razlog = "isteklo vrijeme"
            except aiohttp.ClientResponseError as e:
                if e.status != 503:                                   
                    return broj_zahtjeva, pokusaj, None, f"HTTP {e.status}"
                razlog = "HTTP 503 Service Unavailable"

        # ovdje smo IZVAN semafora -> mjesto je oslobođeno
        if pokusaj == max_pokusaja:
            return broj_zahtjeva, pokusaj, None, razlog                # odustajemo
        print(f"Zahtjev {broj_zahtjeva}: {razlog}, novi pokušaj za {odgoda} s")
        await asyncio.sleep(odgoda)
        odgoda *= 2


async def main():
    semafor = asyncio.Semaphore(3)                
    async with aiohttp.ClientSession() as klijent:
        korutine = [dohvati_s_ponavljanjem(klijent, broj, semafor) for broj in range(1, 9)]
        rezultati = await asyncio.gather(*korutine)

    print()
    uspjesni = 0
    neuspjesni = 0
    ukupno_pokusaja = 0
    for broj, pokusaji, cinjenica, razlog in rezultati:
        ukupno_pokusaja += pokusaji
        if cinjenica is not None:
            uspjesni += 1
            print(f"Zahtjev {broj} (pokušaja: {pokusaji}): {cinjenica}")
        else:
            neuspjesni += 1
            print(f"Zahtjev {broj} (pokušaja: {pokusaji}): NEUSPJEH - {razlog}")

    print(f"\nDohvaćeno činjenica: {uspjesni}")
    print(f"Neuspješnih zahtjeva: {neuspjesni}")
    print(f"Ukupno pokušaja: {ukupno_pokusaja}")


asyncio.run(main())