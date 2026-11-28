import asyncio


async def dohvati_brzinu(kamera_id):
    # simulacija mrežnih uvjeta iz tablice
    if kamera_id == 1:
        await asyncio.sleep(0.2)
        return 48
    elif kamera_id == 2:
        await asyncio.sleep(2)
        return 65
    elif kamera_id == 3:
        await asyncio.sleep(0.1)
        raise ConnectionError("veza s kamerom je prekinuta")
    elif kamera_id == 4:
        await asyncio.sleep(0.4)
        return 52


async def obradi_ocitanje(kamera_id):
    try:
        brzina = await asyncio.wait_for(dohvati_brzinu(kamera_id), timeout=1)
        return kamera_id, brzina, None                       # uspjeh -> nema razloga
    except asyncio.TimeoutError:
        return kamera_id, None, "isteklo vrijeme (više od 1 s)"
    except ConnectionError as e:
        return kamera_id, None, f"greška veze ({e})"


async def main():
    kamere = [1, 2, 3, 4]
    korutine = [obradi_ocitanje(kamera_id) for kamera_id in kamere]
    rezultati = await asyncio.gather(*korutine)

    uspjesne_brzine = []
    for kamera_id, brzina, razlog in rezultati:
        if brzina is not None:
            print(f"Kamera {kamera_id}: {brzina} km/h")
            uspjesne_brzine.append(brzina)
        else:
            print(f"Kamera {kamera_id}: neuspjeh - {razlog}")

    if uspjesne_brzine:      # lista nije prazna
        prosjek = sum(uspjesne_brzine) / len(uspjesne_brzine)
        print(f"\nProsječna brzina (uspješna očitanja): {prosjek:.0f} km/h")
    else:
        print("\nNema uspješnih očitanja - prosjek se ne može izračunati.")


asyncio.run(main())