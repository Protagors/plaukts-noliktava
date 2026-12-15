const sakt = trigger({ type: 'n8n-nodes-base.manualTrigger', version: 1, config: { name: 'Palaist ar roku' }, output: [{}] });
const dzestKustibu = node({ type: 'n8n-nodes-base.dataTable', version: 1.1, config: { name: 'Iztīrīt kustību', alwaysOutputData: true, parameters: { resource: 'table', operation: 'clear', dataTableId: { __rl: true, mode: 'name', value: 'Noliktava_kustiba' } } }, output: [{ success: true }] });
const dzestPreces = node({ type: 'n8n-nodes-base.dataTable', version: 1.1, config: { name: 'Iztīrīt preces', alwaysOutputData: true, executeOnce: true, parameters: { resource: 'table', operation: 'clear', dataTableId: { __rl: true, mode: 'name', value: 'Noliktava_preces' } } }, output: [{ success: true }] });
const sagatavot = node({ type: 'n8n-nodes-base.code', version: 2, config: { name: 'Sagatavot paraugdatus', parameters: { mode: 'runOnceForAllItems', language: 'javaScript', jsCode: `const PRECES = 'KAB-015|Instalācijas kabelis 3×1,5|Kabeļi|m|A-1-1|200;KAB-025|Instalācijas kabelis 3×2,5|Kabeļi|m|A-2-1|200;KAB-060|Zemes kabelis 5×6|Kabeļi|m|A-3-1|100;KAB-UTP|Datu kabelis Cat6|Kabeļi|m|A-4-1|150;ROZ-001|Rozete ar zemējumu, balta|Rozetes un slēdži|gab.|A-1-2|40;ROZ-002|Dubultrozete, balta|Rozetes un slēdži|gab.|A-2-2|30;SLE-001|Vienpola slēdzis|Rozetes un slēdži|gab.|A-3-2|30;SLE-002|Pārslēgs kāpņu telpai|Rozetes un slēdži|gab.|A-4-2|20;KAR-001|Montāžas kārba 68 mm|Montāžas materiāli|gab.|A-1-3|100;KAR-002|Nozarkārba IP65|Montāžas materiāli|gab.|A-2-3|40;LED-009|LED spuldze 9 W, E27|Apgaismojums|gab.|B-1-2|60;LED-036|LED panelis 36 W|Apgaismojums|gab.|B-2-1|15;LED-050|LED prožektors 50 W|Apgaismojums|gab.|B-3-1|10;AVA-001|Avārijas gaismeklis|Apgaismojums|gab.|B-4-1|8;AUT-B16|Automātslēdzis B16|Sadale un aizsardzība|gab.|B-1-3|40;AUT-C25|Automātslēdzis C25|Sadale un aizsardzība|gab.|B-2-3|20;NOP-030|Noplūdes aizsargs 30 mA|Sadale un aizsardzība|gab.|B-3-3|12;SAD-012|Sadales skapis, 12 moduļi|Sadale un aizsardzība|gab.|B-4-2|6;GOF-020|Gofrēta caurule 20 mm|Montāžas materiāli|m|C-1-1|300;KAN-040|Kabeļu kanāls 40×25|Montāžas materiāli|gab.|C-2-1|30;SKA-100|Kabeļu skavas, 100 gab.|Montāžas materiāli|iepak.|C-1-2|25;SPA-003|Savienojuma spaile 3 vadiem|Montāžas materiāli|gab.|C-2-2|200;LEN-019|Izolācijas lenta, melna|Montāžas materiāli|gab.|C-3-2|30;CIM-00M|Darba cimdi, M izmērs|Darba aizsardzība|pāris|C-1-3|24;BRI-001|Aizsargbrilles|Darba aizsardzība|gab.|C-2-3|12;KIV-001|Aizsargķivere|Darba aizsardzība|gab.|C-3-3|8';
const KUSTIBA = 'KAB-015;58+500;40-120;21-160;6-95/KAB-025;55+600;33-180;12-90/KAB-060;50+250;24-60;9-45/KAB-UTP;48+305;30-120;11+305;3-85/ROZ-001;57+120;35-40;14-48;2-14/ROZ-002;57+80;28-22;8-10/SLE-001;57+90;29-30;10-15/SLE-002;57+40;20-12;5-8/KAR-001;56+400;34-130;13-85/KAR-002;52+100;19-38/LED-009;45+200;26-75;7-52/LED-036;44+40;22-18;4-14/LED-050;44+24;16-7/AVA-001;43+12;18-6;1-6/AUT-B16;54+100;31-34;9-12/AUT-C25;54+50;25-14/NOP-030;54+30;27-11;6-9/SAD-012;41+14;15-5/GOF-020;53+1000;36-350;17-200/KAN-040;53+80;23-26/SKA-100;51+60;32-19;8-9/SPA-003;51+1000;30-380;12-260/LEN-019;49+90;21-33;5-41/CIM-00M;47+60;24-20;3-14/BRI-001;47+30;17-9;4=20/KIV-001;47+15;13-4';
const atl = {}, kustiba = [];
let nr = 1001;
KUSTIBA.split('/').forEach((rinda, i) => {
  const dalas = rinda.split(';');
  const kods = dalas[0];
  let a = 0;
  dalas.slice(1).forEach(s => {
    const m = s.match(/^([0-9]+)([+=-])([0-9.]+)$/);
    const d = Number(m[3]);
    const izmaina = m[2] === '+' ? d : m[2] === '-' ? -d : d - a;
    a += izmaina;
    const t = new Date(Date.now() - Number(m[1]) * 86400000);
    t.setUTCHours(6 + i % 9, (i * 7) % 60, 0, 0);
    const veids = m[2] === '+' ? 'sanemsana' : m[2] === '-' ? 'izsniegsana' : 'inventarizacija';
    const piezime = veids === 'sanemsana' ? 'Pavadzīme PV-' + (nr++) : veids === 'izsniegsana' ? 'Objekts ' + ['Skolas iela', 'Ostas noliktava', 'Parka māja'][(i + dalas.length) % 3] : 'Skaitīšana plauktā';
    kustiba.push({ preces_kods: kods, veids, izmaina, atlikums_pec: a, piezime, lietotajs: 'demo', laiks: t.toISOString() });
  });
  atl[kods] = a;
});
kustiba.sort((x, y) => x.laiks < y.laiks ? -1 : 1);
const preces = PRECES.split(';').map(r => { const l = r.split('|'); return { kods: l[0], nosaukums: l[1], kategorija: l[2], mervieniba: l[3], vieta: l[4], minimums: Number(l[5]), atlikums: atl[l[0]], aktiva: true }; });
return [{ json: { preces, kustiba } }];` } }, output: [{ preces: [], kustiba: [] }] });
const dalitPreces = node({ type: 'n8n-nodes-base.splitOut', version: 1, config: { name: 'Sadalīt preces', parameters: { fieldToSplitOut: 'preces', options: {} } }, output: [{ kods: 'KAB-015' }] });
const ievietotPreces = node({ type: 'n8n-nodes-base.dataTable', version: 1.1, config: { name: 'Ievietot preces', parameters: { resource: 'row', operation: 'insert', dataTableId: { __rl: true, mode: 'name', value: 'Noliktava_preces' }, columns: { mappingMode: 'autoMapInputData', value: null, schema: [] }, options: {} } }, output: [{ kods: 'KAB-015' }] });
const dalitKustibu = node({ type: 'n8n-nodes-base.splitOut', version: 1, config: { name: 'Sadalīt kustību', parameters: { fieldToSplitOut: 'kustiba', options: {} } }, output: [{ preces_kods: 'KAB-015' }] });
const ievietotKustibu = node({ type: 'n8n-nodes-base.dataTable', version: 1.1, config: { name: 'Ievietot kustību', parameters: { resource: 'row', operation: 'insert', dataTableId: { __rl: true, mode: 'name', value: 'Noliktava_kustiba' }, columns: { mappingMode: 'autoMapInputData', value: null, schema: [] }, options: {} } }, output: [{ preces_kods: 'KAB-015' }] });
const bridinajums = sticky('Šī darbplūsma IZDZĒŠ visas preces un kustību un ievieto paraugdatus no jauna.', [dzestKustibu, dzestPreces], { color: 3 });
export default workflow('noliktava-paraugdati', 'Noliktava – paraugdati')
  .add(sakt).to(dzestKustibu).to(dzestPreces).to(sagatavot).to(dalitPreces).to(ievietotPreces)
  .add(sagatavot).to(dalitKustibu).to(ievietotKustibu)
  .add(bridinajums);
