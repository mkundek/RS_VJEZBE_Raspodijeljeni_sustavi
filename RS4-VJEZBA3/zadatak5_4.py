import asyncio
import time

aktivni = 0     
najvise = 0     


async def obradi_zahtjev(broj_zahtjeva, semafor):
    global aktivni, najvise
    async with semafor:                     
        aktivni += 1
        najvise = max(najvise, aktivni)
        print(f"Zahtjev {broj_zahtjeva}: počinje (aktivno: {aktivni})")

        await asyncio.sleep(1)              

        aktivni -= 1
        print(f"Zahtjev {broj_zahtjeva}: gotov")


async def pokreni(ogranicenje):
    global aktivni, najvise
    aktivni = 0                             
    najvise = 0

    semafor = asyncio.Semaphore(ogranicenje)  
    start = time.perf_counter()
    korutine = [obradi_zahtjev(broj, semafor) for broj in range(1, 9)]
    await asyncio.gather(*korutine)
    trajanje = time.perf_counter() - start

    print(f"\nOgraničenje: {ogranicenje}")
    print(f"Najveći broj aktivnih zahtjeva: {najvise}")
    print(f"Ukupno trajanje: {trajanje:.2f} s\n")


async def main():
    print("=== Semaphore(3) ===")
    await pokreni(3)
    print("=== Semaphore(4) ===")
    await pokreni(4)


asyncio.run(main())
