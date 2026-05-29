


## Käsi töösse panemine

Projekti alguses tõmbame alla ametlikult leheküljelt [failid](https://www.dobot-robots.com/service/download-center?keyword=&products%5B%5D=51): 
- DobotStudio Pro 2.8 (V2.8.3.0) for Win64 
- DobotStudio Pro 2.8 User Guide (MG400&M1Pro)
- TCP_IP Remote Control Interface Guide (4axis) HZ milleks  
- TCP_IP Remote Control Interface Guide (4axis) - ei anna alla laadida tahab parooli

## Ühendamine arvuti külge
Esialgse katsega ei näe, kuna Dobot ja arvuti erinevates võrkudes. 
Muudame arvuti Ehternet settingud

<a href="image.png"><img src="image.png" alt="alt text" width="50%"></a>

Nüüd DobotStudios käsi nähtav. 
ping 192.168.1.6 annab vastus.

Käsi töötab.
Kompressor imab. Kuigi IO parameetrid ei ole vaja kuskil eraldi sestada. Nende töötamine või kontrollida manuaalselt I/O jaotuses.

<a href="image-1.png"><img src="image-1.png" alt="alt text" width="50%"></a>

Test programm. 
DO_01 õhk välja
DO_02 õhk sisse

<a href="image-2.png"><img src="image-2.png" alt="alt text" width="50%"></a>

Lisatud pausid. Selleks, et vältida nihkumist 

<a href="image-3.png"><img src="image-3.png" alt="alt text" width="50%"></a>

Seega esimene etapp läbi.

---

On olemas 3 variant programmi sisestada:
 - blockid (dobotStudio)
 - code (dobotStudio)
 - python 

Selleks, et käivitada phyton:
testCode.py pöödume sama IP poole mis näidatud dobotStudios ehk 192.168.1.6
dobotStudios valime seitngs/remote controll/TCP_IP


Edasi tuleb läbi mõelda:
- töö ala
- plaatide paigutus ja mõõt millega töötame

Plaadid kasutan [winckelmans](https://www.winckelmans.com/en/formats-and-colors/):
- 12*12mm
- 20*20mm 19x9=171 tk; 171/15=12 konteinerid kõrgusega 18cm
- 35*35mm

Mosaiigi koordinaadid genereeritakse maatriksina lähtudes järgmistest parameetritest:
- mosaiigi suurus → plaatide arv
- plaatide mõõtmed
- vuukide paksus plaatide vahel

Ülemise vasaku plaadi nurga koordinaadid on alati fikseeritud. Kõik ülejäänud koordinaadid arvutatakse nende põhjal.

STL failid:
- https://grabcad.com/library/mg400-desktop-robots-1
- https://grabcad.com/library/dobot-mg400-flange-1


## Tarkvara

## Programmi kirjeldus: mosaic_generator_mvp_v2

### Eesmärk

Programm `mosaic_generator_mvp_v2.py` on loodud pildi automaatseks teisendamiseks mosaiigiskeemiks piiratud plaatide värvipaleti põhjal.

Programm analüüsib lähtepilti, jagab selle plaatide ruudustikuks ning valib iga plaadi jaoks lähima sobiva värvi määratud paletist.

---

### Põhifunktsioonid

#### Pilditöötlus

Programm:
- laadib lähtepildi;
- kärbib pildi automaatselt sobivasse formaati;
- genereerib mosaiigi ruudustiku;
- arvutab iga plaadi piirkonna värvi.

---

### Erinevate algoritmide tugi

Teises versioonis on realiseeritud mitme erineva mosaiigi genereerimise algoritmi võrdlus:

- average sampling;
- median sampling;
- RGB värviruum;
- LAB värviruum;
- Floyd–Steinberg dithering.

See võimaldab võrrelda erinevate algoritmide kvaliteeti ja valida sobivaim tulemus.

---

### Mitme variandi genereerimine

Programm suudab automaatselt luua mitu mosaiigivarianti erinevate seadistustega:
- värvimeetodid;
- kanalite kaalud;
- sampling meetodid;
- dithering.

Iga variant salvestatakse eraldi kausta.

---

### Väljundfailid

Iga variandi jaoks genereeritakse:

#### preview.png
Mosaiigi eelvaade.

#### tile_map.csv
Plaatide koordinaadid ja määratud värvid.

#### legend.csv
Kasutatud värvide statistika.

#### variants_summary.csv
Kõigi variantide kokkuvõtlik tabel.

#### variants_contact_sheet.pdf
PDF dokument kõigi eelvaadetega kiireks visuaalseks võrdlemiseks.

---

### Teise versiooni eesmärk

Teise versiooni peamine eesmärk on mosaiigi genereerimise algoritmide kvaliteedi analüüs ning optimaalsete seadistuste leidmine enne mosaiigi füüsilist ladumist Dobot MG400 roboti abil.

---

### Kasutatud tehnoloogiad

- Python
- Pillow (PIL)
- CSV andmetöötlus
- RGB värviruum — värvide võrdlemine punase, rohelise ja sinise kanali põhjal
- LAB värviruum — inimese nägemisele lähem värviruum täpsemaks värvide võrdlemiseks
- Floyd–Steinberg dithering — algoritm, mis hajutab värvivea naaberplaatidele, et piiratud värvidega mosaiik näeks sujuvam välja

---

### Käivitamise näide

```bash
python mosaic_generator_mvp_v2.py ^
  --image input.jpg ^
  --palette palette_winckelmans.csv ^
  --info input_info.txt ^
  --out out_all ^
  --all

```
Prograami kasuutse tulemus näitab, et erinevate piltide ei sobi üks sama algoritm vaid kasutajal peab olema valik.
Loogiline, mida väiksem plaat seda parem detailsus ja tulemus.
Huivtav, kuidas seda sama pilt näeb välja lähedalt ja kaugelt vaadates

![alt text](image-7.png)

![alt text](image-8.png)


https://drive.google.com/drive/folders/1yG8e91LMRPz2MkvcJvhcNVifciJoefSd?usp=sharing 

## Töötulemus/Järeldused:

- magasine töötab üsna stabiilselt. On mõtted kuidas seda saab muuta nii, et saaks erineva suurusega plaadid kasutada. Magasini jaoks sai rakendatud servo, mis ammu vedeles ja sain aru, kuidas see asi töötab. Kuigi mass toode jaoks võiks kasutada odavama mootori. Selline servo ali -10€, oomipood -18€. Valgustuse andur - hea ja odav lahendus. Lisada veel üks, et teada kas karbis on mõne plaat või on juba tühi. Üldiselt olin väga rahul magasiniga ja sellega, et olin ostnud tema jaoks ainult andur ja kõik mu leidsin kodus.
- dobot põhi seadistused said selge
- Fusion logika nüüd said selge. Programmi kasutamine ei tekkita stressi. Viimane versiooni tegin juba assebly'na
- Programmi osa tehtud suures osas gpt-ga. 

- Alguses keskendusin magasini jaoks ja tundus, et kui seda valmis ei ole siis kõik on muu on mõttetu teha. Magasini tootmine, aga seisis printimise taga. Selle tõttu kaotasin palju aega, kui olin teinud prorgammi veel enne magasini.
- Õige oleks oodates printimist teha ka laud vähemalt esialgne versiooni. Asi lihtne ja aru saam oli kuidas ta pidi välja nägema, aga tundus, et kui magasini ei ole siis mis tolku lauast. 

- Oleks vaja lisada rõhu andur. Lihtne asi, aga annaks kohe võimalus teada, kas plaat on võetud või mitte. Kuigi katsete jooksul, juhud kui plaat pole võetud olid väga harvad.
- Kui oleks aega projektiga siis peaks kindlasti lisama AI vision, siis asi läheks huvitavamaks. Saaks ilmselt täpsema tulemuse
- Edasi peaks teha liikuva platvormi, sest praegune tööpindala on üsana väike ja suht mõttetu v.a. siis kui saaks kasutada väiksemad ja seega koguses suurema hulga plaate. Kuigi siin on praeguses lahenduses nibu diameeter 14mm.
- Olin vaadanud erinevad mosaikide tegijad ja praktiliselt keegi ei kasuta rudulist. Et teha midagi kunsti pärast on vaja juppid erineva kujuga ja siin me tuleme sinna, et meil oleks vaja:
  - masin mis teeks erineva kuhuga plaadikesed (ei kujuta ette mis see peaks olema. Kõik raskem osa)
  - AI vision, selleks et näha mis meil on ja kuhu see panna
  - suurema tööpinda (see tunudb lihtne võiks kas rattad panna või siinid)
