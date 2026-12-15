# Lietotāja pamācība

Šeit ir viss, kas vajadzīgs ikdienas darbam ar noliktavas lapu un Claude.

## Apskatīt atlikumus

Lapā **Plaukti** redzi noliktavu no priekšas.

- Kartona kastes rāda, cik preces ir. Oranžā raustītā līnija ir minimālais atlikums.
- Sarkana vieta nozīmē, ka prece ir zem minimuma vai beigusies.
- Svītrota vieta ir brīva.
- Pieskaries vietai, lai atvērtu preci, tās atlikuma grafiku un kustību.

Zem plauktiem ir saraksts **Jāpasūta** ar ieteicamo daudzumu.

## Atrast preci

1. Atver **Preces**.
2. Ieraksti nosaukuma daļu, kodu vai vietu, piemēram, `kabelis` vai `B-2`.
3. Ja vajag, izvēlies kategoriju vai „Jāpasūta” un spied **Atlasīt**.

Ar **Lejupielādēt Excel (CSV)** saglabāsi atlasīto sarakstu savā ierīcē.

## Pieteikties

Atlikumus redz visi. Lai kaut ko mainītu, spied **Pieteikties** un ievadi lietotājvārdu un paroli. Pēc piecām nepareizām parolēm jāgaida 15 minūtes.

## Reģistrēt kustību

1. Spied **Reģistrēt kustību**.
2. Izvēlies veidu.
3. Izvēlies preci un ievadi daudzumu. Lapa uzreiz parāda, kāds būs jaunais atlikums.
4. Piezīmē ieraksti pavadzīmes numuru vai objektu. Personas datus neraksti, jo piezīmes redz visi.
5. Spied **Reģistrēt**.

| Veids | Kad lietot | Ko ievadīt |
|---|---|---|
| Saņemšana | Atvesta prece | Saņemto daudzumu |
| Izsniegšana | Prece aiziet no noliktavas | Izsniegto daudzumu |
| Inventarizācija | Prece saskaitīta plauktā | Saskaitīto daudzumu, nevis starpību |

**Ja kļūdījies,** ierakstu izdzēst nevar. Saskaiti preci un reģistrē inventarizāciju ar pareizo daudzumu.

## Pievienot vai labot preci

1. Lapā **Preces** spied **Pievienot preci** vai atver preci un spied **Labot preci**.
2. Aizpildi laukus. Vietu raksti formā `A-1-2`: plaukts A, 1. sekcija, 2. līmenis no grīdas.
3. **Minimums** ir daudzums, zem kura prece jāpasūta.
4. Spied **Saglabāt**. Jaunai precei reģistrē pirmo saņemšanu.

Preci, ko vairs nelieto, arhivē, kad tās atlikums ir 0. Vēsture saglabājas.

## Pievienot noliktavu Claude

1. Lapā **Jautā Claude** nokopē servera adresi.
2. Claude atver **Customize → Connectors** un izvēlies pievienot pielāgotu savienotāju (custom connector).
3. Ieraksti nosaukumu „Noliktava”, ielīmē adresi un saglabā. Pieteikšanās nav vajadzīga.
4. Sarunā ieslēdz savienotāju „Noliktava”.

Claude bezmaksas kontā var būt viens pielāgots savienotājs.

## Jautāt Claude

| Jautājums | Ko Claude pārbauda |
|---|---|
| Cik metru kabeļa 3×1,5 mums ir un kur tas atrodas? | Atlikumu un vietu |
| Kas jāpasūta? Sagatavo sarakstu piegādātājam. | Preces zem minimuma |
| Cik rozešu izsniedzām pēdējās 30 dienās? | Kustību periodā |
| Kāds ir stāvoklis noliktavā? | Kopsavilkumu |

Claude datus tikai lasa. Ja lūgsi kaut ko izsniegt vai pierakstīt, tas jādara lapā.

## Ja kaut kas nestrādā

| Ko redzi | Ko darīt |
|---|---|
| Lapa atveras apmēram minūti | Serveris bija aizmidzis. Pagaidi; tālāk tā strādās ātri. |
| „Datu serveris šobrīd neatbild” | Redzi pēdējos saņemtos atlikumus. Pamēģini pēc brīža. |
| „Nepietiek preces” | Pārbaudi daudzumu. Ja plauktā preces ir vairāk, vispirms reģistrē inventarizāciju. |
| „Lapa bija atvērta pārāk ilgi” | Atver formu no jauna un ievadi vēlreiz. |
| Claude atbild bez noliktavas datiem | Pārbaudi, vai sarunā ir ieslēgts savienotājs „Noliktava”. |
