**Zadatak5\_1**

Redoslijed primitka u odnosu na listu:



Odgovori stižu redom 2, 3, 1, jer kamera 2 je najbrža (1 s), zatim kamera 3 (2 s), pa kamera 1 (3 s).

Lista koju vraća gather() je ipak \[1, 2, 3].

Objašnjenje: gather() rezultate uvijek slaže redoslijedom kojim smo mu predali korutine, bez obzira na to koja je prva završila. Redoslijed ispisa "Stigao odgovor" ovisi o trajanju (kod pravih zahtjeva o mreži), a redoslijed u listi je uvijek isti.



Zadatak5\_3

Isprobala sam na svim kamerama 'sleep(2) Ispis je na svim kamerama: Neuspjeh -isteklo vrijeme (vise od 1s)



Objašnjenje: sva četiri dohvata istekla bi nakon 1 s, pa bi lista uspješnih brzina ostala prazna. 

Da nemamo provjeru if uspjesne\_brzine:, program bi računao sum(\[]) / len(\[]), odnosno 0 / 0, i pukao s greškom ZeroDivisionError: division by zero. Zato prije dijeljenja provjeravamo ima li uopće uspješnih očitanja.



Primijeti da bi i kamera 3 tada javila isteklo vrijeme, a ne grešku veze, jer do raise nikad ne dođe: timeout je prekine prije toga.

