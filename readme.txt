# Dobot MG400 mosaiigiladumise projekt

Projekt Dobot MG400 robotkäe abil mosaiigiplaatide automaatseks ladumiseks.

## Projekti eesmärk

Eesmärk on luua prototüüp, kus Dobot MG400 võtab mosaiigiplaadi vaakumhaaratsiga hoidikust, liigutab selle tööalale ja asetab etteantud koordinaatidele.

## Kaustade struktuur

```text
github/
│
├── code/
│   ├── dobot_mosaic.py
│   ├── dobot_test.py
│   ├── vacuum test.py
│   └── servo_180_LightSensor.ino
│
├── fusion/
│   └── magazine.f3z
├── foto/
│   └── 5_4.jpg
├── md/
│   └── malusdokument.md
│   └── verstapostid.md
│
└── alusdokumendid/
    ├── STL võrrad/
    ├── Dobot MG400 User Guide
    ├── DobotStudio Pro User Guide
    ├── plaadid.png
    └── Prototüüpimine — plaan B_ Dobot MG400 mosaiiklade.docx


```

## Tarkvara

Peamine juhtprogramm asub kaustas `code`:

* `dobot_mosaic.py` — mosaiigi ladumise põhiskript
* `dobot_test.py` — roboti ühenduse ja liikumise test
* `vacuum test.py` — vaakumi ja väljundite test
* `servo_180_LightSensor.ino` — Arduino/anduri magasini servo käivitamise kood

Robotit juhitakse Pythoniga üle TCP/IP ühenduse.

## Riistvara

Projektis kasutatakse:

* Dobot MG400 robotkäsi
* vaakumhaarats
* vaakumpump
* mosaiigiplaadid
* plaatide hoidik / magazine
* tööala mosaiigi ladumiseks
* servo + valgustuse andur

## Koordinaatide arvutamine

Mosaiigi koordinaadid genereeritakse maatriksina. Arvutamisel kasutatakse:

* mosaiigi suurust plaatide arvuna
* plaadi mõõtmeid
* vuugi laiust
* alguspunkti koordinaate

Alguspunktiks on vasak ülemine plaat. Kõik ülejäänud punktid arvutatakse selle põhjal.

## Vaakumi juhtimine

Vaakumit juhitakse Dobot MG400 digitaalsete väljundite kaudu.

Töötavad käsud:

```python
DO(2, 1)  # vaakum sisse
DO(2, 0)  # vaakum välja

DO(1, 1)  # õhu väljapuhumine sisse
DO(1, 0)  # õhu väljapuhumine välja
```

## Fusion 360 failid

Kaustas `fusion` asub Fusion 360 koostefail:

* `magazine.f3z`

See sisaldab mosaiigiplaatide hoidiku mudelit.

## Dokumentatsioon

Kaustas `alusdokumendid` asuvad:

* Dobot MG400 kasutusjuhendid
* DobotStudio Pro juhend
* projekti lähteülesanne
* pildid ja tehnilised abifailid

## Käivitamine

1. Ühenda arvuti ja Dobot MG400 samasse võrku.
2. Lülita DobotStudio Pro režiimile `TCP/IP Secondary development`.
3. Kontrolli roboti IP-aadressi.
4. Käivita Python skript:

```bash
python dobot_mosaic.py
```
5. Käivita servo_180_LightSensor.ino script

## Projekti hetkeseis

Valmis on:

* TCP/IP ühendus Dobot MG400-ga
* roboti liikumiskäskude testimine
* vaakumi juhtimine digitaalsete väljunditega
* mosaiigi koordinaatide genereerimine
* logimine ja testtrajektoorid
* Fusion 360 mudel hoidiku jaoks
* magazin 

Arenduses:

* täpne kalibreerimine
* mitme värvi plaatide tugi
* vaakumhaarangu kontroll anduriga
* veebiliides mustri laadimiseks
* töökindluse testimine
