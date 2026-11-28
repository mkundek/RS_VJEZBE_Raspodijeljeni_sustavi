import asyncio


TRAJANJA = {1: 0.8, 2: 0.6, 3: 0.1}


async def dohvati_brzinu(pokusaj):
    await asyncio.sleep(TRAJANJA[pokusaj])   
    return 54


async def dohvati_s_ponavljanjem():
    max_pokusaja = 3
    odgoda = 0.5                              

    for pokusaj in range(1, max_pokusaja + 1):
        try:
            brzina = await asyncio.wait_for(dohvati_brzinu(pokusaj), timeout=0.3)
        except asyncio.TimeoutError:
            if pokusaj == max_pokusaja:       
                print(f"Pokušaj {pokusaj}: istek vremena. Odustajemo.")
                return None
            print(f"Pokušaj {pokusaj}: istek vremena. Čekam {odgoda} s.")
            await asyncio.sleep(odgoda)      
            odgoda *= 2                       
        else:
            print(f"Pokušaj {pokusaj}: uspjeh, brzina {brzina} km/h")
            return brzina


async def main():
    print("--- Slučaj 1: treći pokušaj traje 0.1 s ---")
    rezultat = await dohvati_s_ponavljanjem()
    print("Rezultat:", rezultat)

    print("\n--- Slučaj 2: treći pokušaj traje 0.8 s ---")
    TRAJANJA[3] = 0.8
    rezultat = await dohvati_s_ponavljanjem()
    print("Rezultat:", rezultat)


asyncio.run(main())