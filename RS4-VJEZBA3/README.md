Zadatak5_1

Redoslijed primitka u odnosu na listu:



Odgovori stižu redom 2, 3, 1, jer kamera 2 je najbrža (1 s), zatim kamera 3 (2 s), pa kamera 1 (3 s).

Lista koju vraća gather() je ipak [1, 2, 3].

Objašnjenje: gather() rezultate uvijek slaže redoslijedom kojim smo mu predali korutine, bez obzira na to koja je prva završila. Redoslijed ispisa "Stigao odgovor" ovisi o trajanju (kod pravih zahtjeva o mreži), a redoslijed u listi je uvijek isti.



Zadatak5_3

Isprobala sam na svim kamerama 'sleep(2) Ispis je na svim kamerama: Neuspjeh -isteklo vrijeme (vise od 1s)



Objašnjenje: sva četiri dohvata istekla bi nakon 1 s, pa bi lista uspješnih brzina ostala prazna. 

Da nemamo provjeru if uspjesne_brzine:, program bi računao sum([]) / len([]), odnosno 0 / 0, i pukao s greškom ZeroDivisionError: division by zero. Zato prije dijeljenja provjeravamo ima li uopće uspješnih očitanja.



Primijeti da bi i kamera 3 tada javila isteklo vrijeme, a ne grešku veze, jer do raise nikad ne dođe: timeout je prekine prije toga.

Zadatak5_4
Zahtjevi idu u grupama veličine ograničenja:

Trajanje ≈ (broj zahtjeva ÷ ograničenje, zaokruženo na gore) × trajanje jedne obrade

Ograničenje	Računica	Grupe	Trajanje
3	8 ÷ 3 = 2,67 → 3	3 + 3 + 2	3 × 1 s = 3 s
4	8 ÷ 4 = 2	4 + 4	2 × 1 s = 2 s

Zaokružujemo na gore jer i nepotpuna grupa (zadnja 2 zahtjeva kod ograničenja 3) traje punu sekundu. Najveći broj aktivnih zahtjeva uvijek je jednak ograničenju semafora, jer ga semafor ne da prijeći.

Zadatak5_5

Poslano je 3 zahtjeva (najviše dopušteni broj pokušaja).
Klijent je 2 puta čekao između pokušaja: 0,5 s prije drugog i 1 s prije trećeg. Nakon trećeg, zadnjeg pokušaja ne čeka.

Općenito: za n pokušaja postoji najviše n − 1 čekanja.


Zadatak5_6
Provjera simulacijom (SIMULACIJA = True): zahtjev 2 zakasni u prvom pokušaju, zahtjev 5 svaki put vrati 503, a svi ostali pokušaji uspiju.

Rezultat odgovara očekivanom: 7 dohvaćenih činjenica, 1 neuspješan zahtjev, 11 pokušaja ukupno (6 × 1 + 2 + 3 = 11).

Nakon provjere postavljeno je SIMULACIJA = False i program je pokrenut sa stvarnim API-jem https://catfact.ninja/fact.