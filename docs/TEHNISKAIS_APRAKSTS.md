# Tehniskais apraksts

„Plaukts” ir noliktavas uzskaites sistēma: tīmekļa lapa darbiniekiem un MCP serveris, caur kuru Claude atbild par atlikumiem. Lapa un Claude izmanto vienas un tās pašas datu tabulas, tāpēc atbildes sakrīt.

## Uzbūve

![Sistēmas uzbūve](arhitektura.svg)

| Daļa | Kur darbojas | Ko dara |
|---|---|---|
| Tīmekļa lapa (Flask, Python) | Render | Rāda plauktus, preces un kustību; pēc pieteikšanās ļauj mainīt datus |
| Darbplūsma „Noliktava – API” | n8n | Pārbauda atslēgu un datus, aprēķina atlikumu, raksta tabulās |
| Darbplūsma „Noliktava – MCP serveris” | n8n | Piedāvā Claude četrus rīkus |
| Darbplūsma „Noliktava – vaicājumi” | n8n | Izpilda rīku vaicājumus; datus tikai lasa |
| Darbplūsma „Noliktava – paraugdati” | n8n | Atjauno paraugdatus; palaiž ar roku |
| Datu tabulas | n8n | `Noliktava_preces` un `Noliktava_kustiba` |

**Kāpēc dati ir n8n, nevis Render.** Render bezmaksas plānā diska saturs pazūd pēc katras pārstartēšanas, bet bezmaksas Postgres datubāze beidzas pēc 30 dienām. n8n datu tabulas saglabājas, un MCP serveris atbild arī tad, kad Render lapa guļ.

## Datu modelis

**Noliktava_preces**: viena rinda katrai precei.

| Lauks | Tips | Nozīme |
|---|---|---|
| `kods` | teksts | Unikāls preces kods, piemēram, `KAB-015` |
| `nosaukums`, `kategorija`, `mervieniba` | teksts | Preces apraksts |
| `vieta` | teksts | Plaukts, sekcija un līmenis, piemēram, `A-1-2` |
| `minimums` | skaitlis | Minimālais atlikums |
| `atlikums` | skaitlis | Pašreizējais atlikums |
| `aktiva` | jā/nē | Arhivētai precei „nē” |

**Noliktava_kustiba**: viena rinda katrai izmaiņai. Saistās ar preci pēc `preces_kods`.

| Lauks | Tips | Nozīme |
|---|---|---|
| `preces_kods` | teksts | Preces kods no pirmās tabulas |
| `veids` | teksts | `sanemsana`, `izsniegsana` vai `inventarizacija` |
| `izmaina` | skaitlis | Cik pielikts (+) vai noņemts (−) |
| `atlikums_pec` | skaitlis | Atlikums pēc šīs kustības |
| `piezime`, `lietotajs` | teksts | Pavadzīme vai objekts; kas reģistrēja |
| `laiks` | teksts | UTC laiks ISO 8601 formātā |

Vietējā režīmā tās pašas tabulas ir SQLite failā ar nosaukumiem `preces` un `kustiba`.

## Uzskaites noteikumi

- **Saņemšana** palielina atlikumu, **izsniegšana** samazina, bet **inventarizācija** iestata saskaitīto daudzumu un ieraksta starpību.
- Izsniegt vairāk, nekā ir noliktavā, nevar.
- Atlikumu nevar labot tieši: tas mainās tikai ar kustības ierakstu, tāpēc katrai izmaiņai ir vēsture.
- Prece ir **zem minimuma**, ja atlikums ir mazāks par minimumu. Ja atlikums ir vienāds ar minimumu, tā vēl pietiek.
- Ieteicamais pasūtījums = 2 × minimums − atlikums.
- Arhivēt var tikai preci, kuras atlikums ir 0.

Noteikumi ir divās vietās: n8n darbplūsmā (publicētajā režīmā) un failā `noteikumi.py` (vietējā režīmā un testos). Mainot vienu, jāmaina arī otra.

## MCP serveris

Adrese: `https://zenons.app.n8n.cloud/mcp/noliktava`

| Rīks | Ievade | Atbilde |
|---|---|---|
| `meklet_preci` | `vaicajums`: nosaukuma daļa, kods, kategorija vai vieta | Atlikums, minimums, stāvoklis, vieta (līdz 50 precēm) |
| `preces_zem_minimuma` | nav | Trūkstošās preces un ieteicamais pasūtījums |
| `preces_kustiba` | `vaicajums`, `dienas` (1–365) | Saņemtais un izsniegtais periodā, pēdējie ieraksti |
| `noliktavas_kopsavilkums` | nav | Skaits pa kategorijām un piecas pēdējās kustības |

Meklēšana neievēro lielos burtus un garumzīmes un saprot biežākās locījumu galotnes: „rozetes” atrod arī „Rozete ar zemējumu”. Rīki nevar neko mainīt, jo darbplūsmā „Noliktava – vaicājumi” ir tikai lasīšanas mezgli.

## n8n API

`POST https://zenons.app.n8n.cloud/webhook/noliktava-api` ar galveni `X-Api-Key`. To izsauc tikai Flask serveris; pārlūkā atslēga nenonāk.

```json
{"darbiba": "kustiba",
 "dati": {"kods": "KAB-015", "veids": "izsniegsana", "daudzums": 20, "piezime": "Objekts", "lietotajs": "noliktava"}}
```

| Darbība | Ko dara |
|---|---|
| `dati` | Atgriež visas preces un 1000 pēdējās kustības |
| `prece` | Pievieno (`"jauna": true`) vai labo preci |
| `kustiba` | Reģistrē kustību un atjauno atlikumu |

Atbilžu kodi: 200 izdevās, 400 nezināma darbība, 401 nederīga atslēga, 422 dati neatbilst noteikumiem.

## Publiskais REST API

| Adrese | Atbilde |
|---|---|
| `GET /api/preces` | Visas preces; filtri `?q=`, `?kategorija=`, `?statuss=pasutit` |
| `GET /api/preces/KAB-015` | Viena prece ar kustību |
| `GET /api/kustiba` | 200 pēdējās kustības |

## Drošība

- Parole un API atslēga ir tikai vides mainīgajos. n8n darbplūsmā ir tikai atslēgas SHA-256 jaucējvērtība, tāpēc JSON failus var droši nodot tālāk.
- Formām ir CSRF zīme. Pēc piecām nepareizām parolēm no vienas adreses pieteikšanās apstājas uz 15 minūtēm.
- SQLite vaicājumi ir parametrizēti, un veidnes ievadīto tekstu droši attēlo.
- Lapa sūta satura drošības politiku (CSP) un neļauj sevi ievietot citā lapā.
- Atlikumi, piezīmes un MCP serveris ir **publiski**. Piezīmēs neraksti personas datus. Ja dati kļūst īsti, n8n mezglā „Noliktavas MCP serveris” ieslēdz autentifikāciju.

## Palaišana savā datorā

Vajag Python 3.10 vai jaunāku. Bez iestatījumiem lietotne strādā ar vietējo SQLite datubāzi un paraugdatiem.

```bash
python -m venv .venv
.venv\Scripts\activate        # macOS un Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
copy .env.example .env        # macOS un Linux: cp
python app.py                 # http://127.0.0.1:5000
python -m pytest              # 38 testi
```

Lai pieteiktos, failā `.env` ieraksti `ADMIN_PAROLE`.

## Izvietošana Render vidē

Publicētā lapa: <https://plaukts-noliktava.onrender.com>. Pēc izmaiņām GitHub zarā `main` Render panelī izvēlies **Manual Deploy → Deploy latest commit**. Ja Render kontam pieslēdz GitHub, izmaiņas tiek izvietotas automātiski.

Savai kopijai:

1. Ievieto projektu GitHub repozitorijā.
2. Render panelī izvēlies **New → Blueprint** un norādi repozitoriju. Render nolasa failu `render.yaml`.
3. Ievadi divas prasītās vērtības: `ADMIN_PAROLE` un `N8N_API_KEY`.
4. Apstiprini un pagaidi, līdz pakalpojuma stāvoklis ir **Live**.

Ja `N8N_API_KEY` nav ievadīta, lapa rāda vietējos SQLite paraugdatus, nevis n8n datus. Ja nav `ADMIN_PAROLE`, pieteikties nevar.

## n8n uzstādīšana citā kontā

1. Izveido datu tabulas `Noliktava_preces` un `Noliktava_kustiba` ar laukiem no šī apraksta.
2. Importē četrus JSON failus no mapes `n8n`.
3. Darbplūsmā „Noliktava – MCP serveris” visos četros rīkos izvēlies savu darbplūsmu „Noliktava – vaicājumi”.
4. Izveido savu atslēgu un tās SHA-256. Mezglā „Vai atslēga ir pareiza?” ieraksti jaucējvērtību, bet Render mainīgajā `N8N_API_KEY` pašu atslēgu.

```bash
python -c "import secrets,hashlib; k=secrets.token_urlsafe(32); print(k); print(hashlib.sha256(k.encode()).hexdigest())"
```

5. Publicē darbplūsmas „vaicājumi”, „API” un „MCP serveris”, tad palaid „paraugdati”.

## Faili

| Fails | Saturs |
|---|---|
| `app.py` | Lapas, pieteikšanās, REST API |
| `krajums.py` | Datu glabātavas: n8n un SQLite |
| `noteikumi.py` | Datu pārbaude un atlikuma aprēķins |
| `templates/`, `static/` | Lapu veidnes, stili, fonti |
| `sakumdati/` | Izdomātie paraugdati |
| `tests/` | Automātiskie testi |
| `n8n/` | Darbplūsmas JSON formātā; mapē `kods` ir to pirmkods |
| `render.yaml` | Render izvietošanas apraksts |
| `docs/` | Šis apraksts, lietotāja pamācība un prezentācija |

## Ierobežojumi

- Render bezmaksas pakalpojums aizmieg pēc 15 minūtēm bez apmeklējumiem. Nākamā atvēršana ilgst apmēram minūti.
- Lapa datus atceras līdz 60 sekundēm, lai taupītu n8n izpildes. Pēc izmaiņas lapā dati atjaunojas uzreiz.
- Lapā ir viens konts. Vairākiem darbiniekiem vajadzētu lietotāju tabulu.
- Lapa izmaiņas sūta pa vienai. Ja API vienlaikus izsauktu vairākas programmas, atlikums varētu sajukt; lielākai slodzei vajag datubāzi ar transakcijām.
- Lapa rāda kustību no pēdējiem 1000 ierakstiem, bet MCP rīki no 2000.
