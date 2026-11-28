import asyncio
import time


async def posalji_zahtjev(kamera_id, trajanje):
    print(f"Šaljem zahtjev kameri {kamera_id}...")
    await asyncio.sleep(trajanje)  # simulacija čekanja odgovora
    print(f"Stigao odgovor od kamere {kamera_id}.")
    return kamera_id


async def main():
    kamere = [(1, 3), (2, 1), (3, 2)]  # (kamera_id, trajanje u sekundama)

    # 1. SEKVENCIJALNO - jedan zahtjev za drugim
    print("--- Sekvencijalno ---")
    start = time.perf_counter()
    rezultati_sekv = []
    for kamera_id, trajanje in kamere:
        rezultat = await posalji_zahtjev(kamera_id, trajanje)
        rezultati_sekv.append(rezultat)
    end = time.perf_counter()
    print("Rezultati:", rezultati_sekv)
    print(f"Sekvencijalno trajanje: {end - start:.2f} s\n")

    # 2. KONKURENTNO - svi zahtjevi odjednom pomoću gather
    print("--- Konkurentno ---")
    start = time.perf_counter()
    korutine = [posalji_zahtjev(kamera_id, trajanje) for kamera_id, trajanje in kamere]
    rezultati_konk = await asyncio.gather(*korutine)
    end = time.perf_counter()
    print("Rezultati:", rezultati_konk)
    print(f"Konkurentno trajanje: {end - start:.2f} s")


asyncio.run(main())