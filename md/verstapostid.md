#Esimene vesrtapost

## Süsteemi ülevaade

Käesolev projekt kujutab endast automaatset mosaiigi ladumise süsteemi, mis põhineb tööstusrobotil Dobot MG400.

Süsteemi eesmärk on võtta mosaiigiplaate vaakumhaaratsi abil automaatselt, transportida need tööalale ning asetada need täpselt vastavalt etteantud mustrile.

Süsteemi põhikomponendid:

* robotmanipulaator Dobot MG400;
* vaakumhaarats ja vaakumsüsteem;
* töölaud plaatide hoidikutega;
* roboti juhtimise tarkvara;
* mosaiigi koordinaatide genereerimise süsteem;
* veebiliides mustrite sisestamiseks ja protsessi juhtimiseks.

Programm arvutab plaatide paigutuse koordinaadid automaatselt järgmiste parameetrite põhjal:

* plaatide arv horisontaalselt ja vertikaalselt;
* plaatide mõõtmed;
* vuukide paksus plaatide vahel;
* mosaiigi baaspunkti koordinaadid.

Mosaiigi koordinaadid moodustatakse maatriksina.
Lähtepunktiks on vasakpoolne ülemine plaat, mis asub robotist kõige kaugemal. Kõik ülejäänud koordinaadid arvutatakse selle punkti põhjal.

Robot saab koordinaadid TCP/IP liidese kaudu ning täidab järgmise tegevuste järjestuse:

1. liikumine plaatide hoidiku juurde;
2. vaakumi sisselülitamine;
3. plaadi haaramine;
4. plaadi transport tööalale;
5. plaadi täpne asetamine;
6. vaakumi väljalülitamine ja lühike õhu väljalase;
7. järgmise plaadi juurde liikumine.

Süsteem sisaldab samuti:

* tegevuste ja koordinaatide logimist;
* ohutuid liikumistrajektoore;
* võimalust töötada mitme plaadivärviga;
* võimalust tulevikus lisada uusi ladumisalgoritme.

## Funktsionaalsed nõuded (MoSCoW prioritiseerimine)

### Must have

1. Mosaiigikivi haaramine vaakumhaaratsiga.

2. Kivi transport hoidikust tööalale.

3. Kivi täpne asetamine etteantud koordinaatidele.

4. Vaakumsüsteemi juhtimine Dobot MG400 I/O väljundite kaudu.

5. Mosaiigi koordinaatide automaatne genereerimine plaatide mõõtmete, vuugi suuruse ja mosaiigi mõõtmete põhjal.

6. Ohutud liikumistrajektoorid kokkupõrgete vältimiseks.

7. Töö peatamine vea või hädaolukorra korral.

8. Liikumiste ja süsteemi oleku logimine.

### Should have

9. Kivi olemasolu tuvastamine hoidikus.

10. Eduka vaakumhaarangu tuvastamine.

11. Töö jätkamine pärast peatamist.

12. Tugi mitmele värvile või plaaditüübile.

13. Mosaiigi mõõtmete ja vuugi suuruse seadistamine tarkvaras.

14. Protsessi oleku kuvamine reaalajas.

### Could have

15. Mustri laadimine veebiliidesest pildi või foto põhjal.

16. Pildi automaatne teisendamine mosaiigimustriks.

17. Erinevate ladumisalgoritmide tugi („snake“, värvide kaupa jne).

18. Tsükliaegade ja statistika salvestamine.

### Won’t have

19. Automaatne kvaliteedikontroll kaamera abil.

20. Automaatne materjalide täitmine või vahetamine.


## Jõudluseesmärgid tabelina (paigutustäpsus, tsükliaeg ühe kivi kohta, maksimaalne kivi mass, vaakumhoidejõud)
- none

## Töölaua mehhaaniline kontseptsioon (mõõtmetega, Fusion 360)
Laua keskel seisab dobot. Ees on mosaika ala, muud kohad magazine jaoks.

![alt text](image-4.png)



## Vaakumsüsteemi spetsifikatsioon
dobot vacuum pressure 24V
ühendust läbi i/O DO1, DO2

## Elektriline plokkskeem (draw.io)
- none

## Tarkvaraarhitektuur
- none



## Teostatavusanalüüs (Jupyter Lab)
### Töölaua paigutusjoonis
vt üleval pildi. 
Mosaik max mõõdud 200*400. 

### Kivihoidiku disainivalik

Töö ala 200x400 tähendab 200tk plaadi, ehk 80cm kõrguses. 

Esialgne magazin tehtud nagu relva magazin. Laetakse ülevalt alla. 

![alt text](image-5.png)

Hiljem tulid välja selle lahendused nõrgad kohad:
- piiratud arv plaadi saab laadida, kuna käsi on piiratud kõrguse järgi.
- verdu sööb ära osa ruumi
- raske leida sobiva vedru
- mida kõrgem seda rohkem võib kõikuda ja asukoht muuta üleval

Plussid:
+ mehaaniline
+ mugav laadida
+ saab kergelt ümber paigaldada

See lahendus valiti kasutusele teise lahenduse mainitud puuduste tõttu.
Kuna sellise magazini jaoks välja prindida toru oleks ebamõislik kasutasin al. toru 25*25*2 Kuigi selleks, et seda mugavalt laadida oleks vaja sisse freesida piilud. 

![alt text](image-6.png)

### Vaakumhaarats — praktiline test
Test näidas, et sile ja matt pinnad saab võtta sama häst. Kuigi tagurpidi võtta plaadi ei ole kuidagi võimalik. Kui arvata, et mosaik peab olema ladustatud just tagurpidi, siis sellised kivid mis mul olid ei soobiks sellise töö jaoks.

### Analüüs 2: Kulu-jõudluse kompromiss
Töölaua jaoks võib kasutada kas veekindel vineer 18mm - 26,63eu/m2, 20mm - 30,6eu/m2, PVC 20m - 251 eu/m2. Et siin pool valik täitsa selge. Vineeri saab saab sama hästi ruumis hoida ja kasutada ja midagi temaga ei juhtu. 

### Analüüs 3: Tehnoloogiauuring
- none

### Analüüs 1: Paigutustäpsus

![alt text](image-9.png)

Fotol näha:

- ruudustik on üldiselt sirge;
- ridade kumulatiivset nihkumist peaaegu ei esine;
- plaatide vaheline samm on stabiilne;
- alumine rida on kõige sirgem;
- üksikutel plaatidel esineb väike pöördenurk (~1–3°);
- kohati esineb lokaalseid nihkeid umbes 1–2 mm.

Eriti on näha:

- ülevalt teine rida — neljas plaat on veidi pööratud;
- kolmas rida — keskmised plaadid „ujuvad“ veidi nurga poolest;
- ülemisel real on väike kalle võrreldes alumise reaga.

Ma arvan, et põhiline põhjus sellest, et plaadid on trapets kujulised ja see osa mis paigutatud magazinis on pisut kitsam, mis anna võimalus natuke liikuda ja pöörata. Oleks hea välja printida etaloon plaadid ja neid laotada. Siis oleks võimalik täpselt öelda miks nii on.

### Analüüs 2: Esimene pick-and-place tsükkel
Sai tehtud. 
Vead mis tulid välja:
-vale kood (käsi tuleb vastu lauda, paneb kivid vale nurga all, kivide suurus valesti sisestatud ja seega neid paigaldatase üks teise peale jne)
-magazine servo tahab normaalsed toide,kuna aku vahepeale läheb magama 

# Verstapost 2
Peab kasutama kaamerad, selleks, et tuvastada plaatide asukoht. Ei ole tehtud.

# Verstapost 3

# Verstapost 4


