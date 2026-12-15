const sanemt = trigger({
  type: 'n8n-nodes-base.webhook', version: 2.3,
  config: { name: 'Saņemt pieprasījumu', parameters: { httpMethod: 'POST', path: 'noliktava-api', authentication: 'none', responseMode: 'responseNode', options: {} } },
  output: [{ headers: { 'x-api-key': 'atslega' }, body: { darbiba: 'dati', dati: {} } }]
});
const jaukt = node({
  type: 'n8n-nodes-base.crypto', version: 2,
  config: { name: 'Aprēķināt atslēgas SHA-256', parameters: { action: 'hash', type: 'SHA256', value: expr("{{ $json.headers['x-api-key'] || 'nav' }}"), dataPropertyName: 'atslegas_hash', encoding: 'hex' } },
  output: [{ body: { darbiba: 'dati', dati: {} }, atslegas_hash: 'abc' }]
});
const parbaudit = ifElse({
  version: 2.2,
  config: { name: 'Vai atslēga ir pareiza?', parameters: { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'strict' }, conditions: [{ leftValue: expr('{{ $json.atslegas_hash }}'), operator: { type: 'string', operation: 'equals' }, rightValue: 'b3588befbe63cf79d25532a6f36f9c2b40f35cc7526198121b74284d423aef76' }], combinator: 'and' } } }
});
const atteikt = node({
  type: 'n8n-nodes-base.respondToWebhook', version: 1.5,
  config: { name: 'Atbildēt 401', parameters: { respondWith: 'json', responseBody: '{"ok":false,"kluda":"Nederīga API atslēga."}', options: { responseCode: 401 } } }
});
const izveleties = switchCase({
  version: 3.2,
  config: { name: 'Izvēlēties darbību', parameters: { rules: { values: [
    { outputKey: 'dati', renameOutput: true, conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr('{{ $json.body.darbiba }}'), operator: { type: 'string', operation: 'equals' }, rightValue: 'dati' }], combinator: 'and' } },
    { outputKey: 'prece', renameOutput: true, conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr('{{ $json.body.darbiba }}'), operator: { type: 'string', operation: 'equals' }, rightValue: 'prece' }], combinator: 'and' } },
    { outputKey: 'kustiba', renameOutput: true, conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'loose' }, conditions: [{ leftValue: expr('{{ $json.body.darbiba }}'), operator: { type: 'string', operation: 'equals' }, rightValue: 'kustiba' }], combinator: 'and' } }
  ] }, options: { fallbackOutput: 'extra', renameFallbackOutput: 'nezināma' } } }
});
const nezinama = node({
  type: 'n8n-nodes-base.respondToWebhook', version: 1.5,
  config: { name: 'Atbildēt 400', parameters: { respondWith: 'json', responseBody: '{"ok":false,"kluda":"Nezināma darbība. Atļautās: dati, prece, kustiba."}', options: { responseCode: 400 } } }
});
const visasPreces = node({
  type: 'n8n-nodes-base.dataTable', version: 1.1,
  config: { name: 'Nolasīt preces', alwaysOutputData: true, parameters: { resource: 'row', operation: 'get', dataTableId: { __rl: true, mode: 'name', value: 'Noliktava_preces' }, returnAll: true } },
  output: [{ kods: 'KAB-015', atlikums: 125 }]
});
const pedejaKustiba = node({
  type: 'n8n-nodes-base.dataTable', version: 1.1,
  config: { name: 'Nolasīt kustību', alwaysOutputData: true, executeOnce: true, parameters: { resource: 'row', operation: 'get', dataTableId: { __rl: true, mode: 'name', value: 'Noliktava_kustiba' }, returnAll: false, limit: 1000, orderBy: true, orderByColumn: 'laiks', orderByDirection: 'DESC' } },
  output: [{ preces_kods: 'KAB-015', izmaina: -95 }]
});
const salikt = node({
  type: 'n8n-nodes-base.code', version: 2,
  config: { name: 'Salikt atbildi', parameters: { mode: 'runOnceForAllItems', language: 'javaScript', jsCode: `const preces = $('Nolasīt preces').all().map(i => i.json).filter(r => r.kods);
const kustiba = $input.all().map(i => i.json).filter(r => r.preces_kods);
return [{ json: { ok: true, preces, kustiba } }];` } },
  output: [{ ok: true, preces: [], kustiba: [] }]
});
const atbildetDatus = node({
  type: 'n8n-nodes-base.respondToWebhook', version: 1.5,
  config: { name: 'Atbildēt ar datiem', parameters: { respondWith: 'firstIncomingItem', options: {} } }
});
const atrastPreci = node({
  type: 'n8n-nodes-base.dataTable', version: 1.1,
  config: { name: 'Atrast preci pēc koda', alwaysOutputData: true, parameters: { resource: 'row', operation: 'get', dataTableId: { __rl: true, mode: 'name', value: 'Noliktava_preces' }, matchType: 'allConditions', filters: { conditions: [{ keyName: 'kods', condition: 'eq', keyValue: expr("{{ String($json.body.dati?.kods || '-').trim().toUpperCase() }}") }] }, returnAll: false, limit: 1 } },
  output: [{ kods: 'KAB-015', atlikums: 125 }]
});
const parbauditPreci = node({
  type: 'n8n-nodes-base.code', version: 2,
  config: { name: 'Pārbaudīt preces datus', parameters: { mode: 'runOnceForAllItems', language: 'javaScript', jsCode: `const d = $('Saņemt pieprasījumu').first().json.body.dati || {};
const esosa = $input.first().json;
const t = v => String(v == null ? '' : v).trim();
const p = { kods: t(d.kods).toUpperCase(), nosaukums: t(d.nosaukums), kategorija: t(d.kategorija), mervieniba: t(d.mervieniba), vieta: t(d.vieta).toUpperCase(), minimums: Number(d.minimums), aktiva: d.aktiva !== false, atlikums: esosa.kods ? Number(esosa.atlikums) : 0 };
const kluda = teksts => [{ json: { derigs: false, statuss: 422, kluda: teksts } }];
if (!/^[A-Z0-9-]{3,20}$/.test(p.kods)) return kluda('Kodā lieto 3–20 zīmes: latīņu burtus, ciparus un defisi.');
if (d.jauna === true && esosa.kods) return kluda('Prece ar kodu ' + p.kods + ' jau ir.');
if (d.jauna !== true && !esosa.kods) return kluda('Prece ar kodu ' + p.kods + ' nav atrasta.');
if (p.nosaukums.length < 2 || p.nosaukums.length > 80) return kluda('Nosaukumam jābūt 2–80 zīmes garam.');
if (!p.kategorija || !p.mervieniba) return kluda('Norādi kategoriju un mērvienību.');
if (!/^[A-Z]-[1-9]-[1-9]$/.test(p.vieta)) return kluda('Vietu raksti formā A-1-2 (plaukts, sekcija, līmenis).');
if (!Number.isFinite(p.minimums) || p.minimums < 0) return kluda('Minimums ir skaitlis, sākot no 0.');
if (!p.aktiva && p.atlikums !== 0) return kluda('Arhivēt var tikai preci, kuras atlikums ir 0.');
return [{ json: { derigs: true, ...p } }];` } },
  output: [{ derigs: true, kods: 'KAB-015', nosaukums: 'Kabelis', kategorija: 'Kabeļi', mervieniba: 'm', vieta: 'A-1-1', minimums: 200, atlikums: 125, aktiva: true, statuss: 422, kluda: '' }]
});
const preceDeriga = ifElse({
  version: 2.2,
  config: { name: 'Vai prece ir derīga?', parameters: { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'strict' }, conditions: [{ leftValue: expr('{{ $json.derigs }}'), operator: { type: 'boolean', operation: 'true', singleValue: true }, rightValue: '' }], combinator: 'and' } } }
});
const saglabatPreci = node({
  type: 'n8n-nodes-base.dataTable', version: 1.1,
  config: { name: 'Saglabāt preci', parameters: { resource: 'row', operation: 'upsert', dataTableId: { __rl: true, mode: 'name', value: 'Noliktava_preces' }, matchType: 'allConditions', filters: { conditions: [{ keyName: 'kods', condition: 'eq', keyValue: expr('{{ $json.kods }}') }] }, columns: { mappingMode: 'defineBelow', value: { kods: expr('{{ $json.kods }}'), nosaukums: expr('{{ $json.nosaukums }}'), kategorija: expr('{{ $json.kategorija }}'), mervieniba: expr('{{ $json.mervieniba }}'), vieta: expr('{{ $json.vieta }}'), minimums: expr('{{ $json.minimums }}'), atlikums: expr('{{ $json.atlikums }}'), aktiva: expr('{{ $json.aktiva }}') }, schema: [
    { id: 'kods', displayName: 'kods', type: 'string', required: false, defaultMatch: false, display: true, canBeUsedToMatch: true },
    { id: 'nosaukums', displayName: 'nosaukums', type: 'string', required: false, defaultMatch: false, display: true, canBeUsedToMatch: true },
    { id: 'kategorija', displayName: 'kategorija', type: 'string', required: false, defaultMatch: false, display: true, canBeUsedToMatch: true },
    { id: 'mervieniba', displayName: 'mervieniba', type: 'string', required: false, defaultMatch: false, display: true, canBeUsedToMatch: true },
    { id: 'vieta', displayName: 'vieta', type: 'string', required: false, defaultMatch: false, display: true, canBeUsedToMatch: true },
    { id: 'minimums', displayName: 'minimums', type: 'number', required: false, defaultMatch: false, display: true, canBeUsedToMatch: true },
    { id: 'atlikums', displayName: 'atlikums', type: 'number', required: false, defaultMatch: false, display: true, canBeUsedToMatch: true },
    { id: 'aktiva', displayName: 'aktiva', type: 'boolean', required: false, defaultMatch: false, display: true, canBeUsedToMatch: true }
  ] }, options: {} } },
  output: [{ kods: 'KAB-015', atlikums: 125 }]
});
const atrastKustibasPreci = node({
  type: 'n8n-nodes-base.dataTable', version: 1.1,
  config: { name: 'Atrast kustības preci', alwaysOutputData: true, parameters: { resource: 'row', operation: 'get', dataTableId: { __rl: true, mode: 'name', value: 'Noliktava_preces' }, matchType: 'allConditions', filters: { conditions: [{ keyName: 'kods', condition: 'eq', keyValue: expr("{{ String($json.body.dati?.kods || '-').trim().toUpperCase() }}") }] }, returnAll: false, limit: 1 } },
  output: [{ kods: 'KAB-015', atlikums: 125 }]
});
const aprekinat = node({
  type: 'n8n-nodes-base.code', version: 2,
  config: { name: 'Aprēķināt jauno atlikumu', parameters: { mode: 'runOnceForAllItems', language: 'javaScript', jsCode: `const d = $('Saņemt pieprasījumu').first().json.body.dati || {};
const p = $input.first().json;
const kluda = teksts => [{ json: { derigs: false, statuss: 422, kluda: teksts } }];
const apalot = x => Math.round(x * 1000) / 1000;
if (!p.kods || p.aktiva === false) return kluda('Prece nav atrasta vai ir arhivēta.');
const daudzums = apalot(Number(d.daudzums));
if (d.daudzums === '' || d.daudzums == null || !Number.isFinite(daudzums) || daudzums < 0 || daudzums > 1000000) return kluda('Norādi daudzumu kā skaitli no 0 līdz 1 000 000.');
const pirms = Number(p.atlikums);
let izmaina;
if (d.veids === 'sanemsana') izmaina = daudzums;
else if (d.veids === 'izsniegsana') izmaina = -daudzums;
else if (d.veids === 'inventarizacija') izmaina = apalot(daudzums - pirms);
else return kluda('Nezināms kustības veids.');
if (d.veids !== 'inventarizacija' && daudzums === 0) return kluda('Daudzumam jābūt lielākam par 0.');
const pec = apalot(pirms + izmaina);
if (pec < 0) return kluda('Nepietiek preces: noliktavā ir ' + pirms + ' ' + p.mervieniba + ', bet prasīts ' + daudzums + '.');
return [{ json: { derigs: true, kods: p.kods, veids: d.veids, izmaina, atlikums_pec: pec, piezime: String(d.piezime || '').trim().slice(0, 200), lietotajs: String(d.lietotajs || '').trim().slice(0, 40), laiks: new Date().toISOString() } }];` } },
  output: [{ derigs: true, kods: 'KAB-015', veids: 'izsniegsana', izmaina: -5, atlikums_pec: 120, piezime: '', lietotajs: 'demo', laiks: '2026-12-15T10:00:00.000Z', statuss: 422, kluda: '' }]
});
const kustibaDeriga = ifElse({
  version: 2.2,
  config: { name: 'Vai kustība ir derīga?', parameters: { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'strict' }, conditions: [{ leftValue: expr('{{ $json.derigs }}'), operator: { type: 'boolean', operation: 'true', singleValue: true }, rightValue: '' }], combinator: 'and' } } }
});
const pierakstit = node({
  type: 'n8n-nodes-base.dataTable', version: 1.1,
  config: { name: 'Pierakstīt kustību', parameters: { resource: 'row', operation: 'insert', dataTableId: { __rl: true, mode: 'name', value: 'Noliktava_kustiba' }, columns: { mappingMode: 'defineBelow', value: { preces_kods: expr('{{ $json.kods }}'), veids: expr('{{ $json.veids }}'), izmaina: expr('{{ $json.izmaina }}'), atlikums_pec: expr('{{ $json.atlikums_pec }}'), piezime: expr('{{ $json.piezime }}'), lietotajs: expr('{{ $json.lietotajs }}'), laiks: expr('{{ $json.laiks }}') }, schema: [
    { id: 'preces_kods', displayName: 'preces_kods', type: 'string', required: false, defaultMatch: false, display: true, canBeUsedToMatch: true },
    { id: 'veids', displayName: 'veids', type: 'string', required: false, defaultMatch: false, display: true, canBeUsedToMatch: true },
    { id: 'izmaina', displayName: 'izmaina', type: 'number', required: false, defaultMatch: false, display: true, canBeUsedToMatch: true },
    { id: 'atlikums_pec', displayName: 'atlikums_pec', type: 'number', required: false, defaultMatch: false, display: true, canBeUsedToMatch: true },
    { id: 'piezime', displayName: 'piezime', type: 'string', required: false, defaultMatch: false, display: true, canBeUsedToMatch: true },
    { id: 'lietotajs', displayName: 'lietotajs', type: 'string', required: false, defaultMatch: false, display: true, canBeUsedToMatch: true },
    { id: 'laiks', displayName: 'laiks', type: 'string', required: false, defaultMatch: false, display: true, canBeUsedToMatch: true }
  ] }, options: {} } },
  output: [{ preces_kods: 'KAB-015', atlikums_pec: 120 }]
});
const atjaunot = node({
  type: 'n8n-nodes-base.dataTable', version: 1.1,
  config: { name: 'Atjaunot atlikumu', parameters: { resource: 'row', operation: 'update', dataTableId: { __rl: true, mode: 'name', value: 'Noliktava_preces' }, matchType: 'allConditions', filters: { conditions: [{ keyName: 'kods', condition: 'eq', keyValue: expr("{{ $('Aprēķināt jauno atlikumu').first().json.kods }}") }] }, columns: { mappingMode: 'defineBelow', value: { atlikums: expr("{{ $('Aprēķināt jauno atlikumu').first().json.atlikums_pec }}") }, schema: [{ id: 'atlikums', displayName: 'atlikums', type: 'number', required: false, defaultMatch: false, display: true, canBeUsedToMatch: true }] }, options: {} } },
  output: [{ kods: 'KAB-015', atlikums: 120 }]
});
const atbildetSaglabats = node({
  type: 'n8n-nodes-base.respondToWebhook', version: 1.5,
  config: { name: 'Atbildēt: saglabāts', parameters: { respondWith: 'json', responseBody: expr('{{ JSON.stringify({ ok: true, prece: $json }) }}'), options: { responseCode: 200 } } }
});
const atbildetKludu = node({
  type: 'n8n-nodes-base.respondToWebhook', version: 1.5,
  config: { name: 'Atbildēt ar kļūdu', parameters: { respondWith: 'json', responseBody: expr('{{ JSON.stringify({ ok: false, kluda: $json.kluda }) }}'), options: { responseCode: expr('{{ $json.statuss }}') } } }
});
export default workflow('noliktava-api', 'Noliktava – API')
  .add(sanemt).to(jaukt).to(parbaudit.onTrue(izveleties
    .onCase(0, visasPreces.to(pedejaKustiba.to(salikt.to(atbildetDatus))))
    .onCase(1, atrastPreci.to(parbauditPreci.to(preceDeriga.onTrue(saglabatPreci.to(atbildetSaglabats)).onFalse(atbildetKludu))))
    .onCase(2, atrastKustibasPreci.to(aprekinat.to(kustibaDeriga.onTrue(pierakstit.to(atjaunot.to(atbildetSaglabats))).onFalse(atbildetKludu))))
    .onCase(3, nezinama)).onFalse(atteikt))
  .group('Piekļuves pārbaude', [jaukt, parbaudit, atteikt], { description: 'Salīdzina atslēgas SHA-256 ar darbplūsmā ierakstīto vērtību' })
  .group('Visu datu nolasīšana', [visasPreces, pedejaKustiba, salikt, atbildetDatus])
  .group('Preces saglabāšana', [atrastPreci, parbauditPreci, preceDeriga, saglabatPreci])
  .group('Kustības reģistrēšana', [atrastKustibasPreci, aprekinat, kustibaDeriga, pierakstit, atjaunot]);
