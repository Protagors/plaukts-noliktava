const sakt = trigger({
  type: 'n8n-nodes-base.executeWorkflowTrigger', version: 1.3,
  config: { name: 'Saņemt rīka izsaukumu', parameters: { inputSource: 'workflowInputs', workflowInputs: { values: [{ name: 'riks', type: 'string' }, { name: 'vaicajums', type: 'string' }, { name: 'dienas', type: 'number' }] } } },
  output: [{ riks: 'meklet', vaicajums: 'rozete', dienas: 30 }]
});
const preces = node({
  type: 'n8n-nodes-base.dataTable', version: 1.1,
  config: { name: 'Nolasīt preces', alwaysOutputData: true, parameters: { resource: 'row', operation: 'get', dataTableId: { __rl: true, mode: 'name', value: 'Noliktava_preces' }, returnAll: true } },
  output: [{ kods: 'ROZ-001', atlikums: 18 }]
});
const kustiba = node({
  type: 'n8n-nodes-base.dataTable', version: 1.1,
  config: { name: 'Nolasīt kustību', alwaysOutputData: true, executeOnce: true, parameters: { resource: 'row', operation: 'get', dataTableId: { __rl: true, mode: 'name', value: 'Noliktava_kustiba' }, returnAll: false, limit: 2000, orderBy: true, orderByColumn: 'laiks', orderByDirection: 'DESC' } },
  output: [{ preces_kods: 'ROZ-001', izmaina: -14 }]
});
const atbilde = node({
  type: 'n8n-nodes-base.code', version: 2,
  config: { name: 'Sagatavot atbildi', parameters: { mode: 'runOnceForAllItems', language: 'javaScript', jsCode: `const ievade = $('Saņemt rīka izsaukumu').first().json;
const norm = s => String(s == null ? '' : s).normalize('NFD').replace(/[^\\x00-\\x7F]/g, m => (m === '×' ? 'x' : '')).toLowerCase();
const statuss = p => p.atlikums <= 0 ? 'nav noliktavā' : (p.atlikums < p.minimums ? 'zem minimuma' : 'pietiek');
const visas = $('Nolasīt preces').all().map(i => i.json).filter(r => r.kods && r.aktiva !== false);
const zurnals = $input.all().map(i => i.json).filter(r => r.preces_kods);
const iss = p => ({ kods: p.kods, nosaukums: p.nosaukums, kategorija: p.kategorija, vieta: p.vieta, atlikums: p.atlikums, mervieniba: p.mervieniba, minimums: p.minimums, statuss: statuss(p) });
const vardi = norm(ievade.vaicajums).split(/[^a-z0-9.,-]+/).filter(Boolean);
const satur = teksts => vardi.every(v => teksts.includes(v) || (!/[0-9]/.test(v) && ((v.length > 4 && teksts.includes(v.slice(0, -1))) || (v.length > 6 && teksts.includes(v.slice(0, -2))))));
const atrast = () => {
  const pecNosaukuma = visas.filter(p => satur(norm([p.kods, p.nosaukums, p.vieta].join(' '))));
  return pecNosaukuma.length ? pecNosaukuma : visas.filter(p => satur(norm([p.kods, p.nosaukums, p.kategorija, p.vieta].join(' '))));
};
const dienas = Math.min(365, Math.max(1, Number(ievade.dienas) || 30));
const no = new Date(Date.now() - dienas * 86400000).toISOString();
const laiks = new Date().toISOString();
const zemMin = visas.filter(p => p.atlikums < p.minimums);
let dati;
if (ievade.riks === 'meklet') {
  const a = atrast();
  dati = { vaicajums: ievade.vaicajums, atrasts: a.length, preces: a.slice(0, 50).map(iss) };
  if (!a.length) dati.piezime = 'Nekas nav atrasts. Pamēģini īsāku vārda daļu vai preces kodu.';
} else if (ievade.riks === 'zem_minimuma') {
  dati = { skaits: zemMin.length, preces: zemMin.sort((a, b) => a.atlikums / a.minimums - b.atlikums / b.minimums).map(p => ({ ...iss(p), trukst_lidz_minimumam: p.minimums - p.atlikums, ieteicams_pasutit: 2 * p.minimums - p.atlikums })), piezime: 'Ieteicamais pasūtījums papildina krājumu līdz divkāršam minimumam.' };
} else if (ievade.riks === 'kustiba') {
  const a = atrast();
  const kodi = {};
  a.forEach(p => { kodi[p.kods] = p; });
  const z = zurnals.filter(r => kodi[r.preces_kods] && r.laiks >= no);
  dati = { vaicajums: ievade.vaicajums, periods_dienas: dienas, preces: a.slice(0, 20).map(p => {
    const r = z.filter(x => x.preces_kods === p.kods);
    const summa = v => r.filter(x => x.veids === v).reduce((s, x) => s + Math.abs(x.izmaina), 0);
    return { ...iss(p), sanemts_perioda: summa('sanemsana'), izsniegts_perioda: summa('izsniegsana'), kustibas: r.slice(0, 30).map(x => ({ laiks: x.laiks, veids: x.veids, izmaina: x.izmaina, atlikums_pec: x.atlikums_pec, piezime: x.piezime })) };
  }) };
  if (!a.length) dati.piezime = 'Prece nav atrasta. Vispirms izsauc meklet_preci.';
} else if (ievade.riks === 'kopsavilkums') {
  const kat = {};
  visas.forEach(p => { const k = kat[p.kategorija] = kat[p.kategorija] || { kategorija: p.kategorija, precu_skaits: 0, zem_minimuma: 0 }; k.precu_skaits++; if (p.atlikums < p.minimums) k.zem_minimuma++; });
  const z30 = zurnals.filter(r => r.laiks >= no);
  dati = { precu_skaits: visas.length, zem_minimuma: zemMin.length, nav_noliktava: visas.filter(p => p.atlikums <= 0).length, periods_dienas: dienas, sanemsanas_perioda: z30.filter(r => r.veids === 'sanemsana').length, izsniegsanas_perioda: z30.filter(r => r.veids === 'izsniegsana').length, kategorijas: Object.values(kat), pedejas_kustibas: zurnals.slice(0, 5).map(x => ({ laiks: x.laiks, kods: x.preces_kods, veids: x.veids, izmaina: x.izmaina, atlikums_pec: x.atlikums_pec })) };
} else {
  dati = { kluda: 'Nezināms rīks: ' + ievade.riks };
}
return [{ json: { dati_uz: laiks, ...dati } }];` } },
  output: [{ atrasts: 1, preces: [] }]
});
export default workflow('noliktava-vaicajumi', 'Noliktava – vaicājumi')
  .add(sakt).to(preces).to(kustiba).to(atbilde);
