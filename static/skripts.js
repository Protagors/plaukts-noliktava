// Jaunā atlikuma priekšskats kustības formā
const forma = document.querySelector('#kustibas-forma');
if (forma) {
  const izvade = document.querySelector('#aprekins');
  const uzraksts = document.querySelector('#daudzuma-nosaukums');
  const formats = new Intl.NumberFormat('lv-LV', { maximumFractionDigits: 3 });
  const atjaunot = () => {
    const prece = forma.kods.selectedOptions[0];
    const veids = forma.veids.value;
    const teksts = forma.daudzums.value.trim().replace(/\s/g, '').replace(',', '.');
    const mervieniba = prece?.dataset.mervieniba;
    uzraksts.textContent = (veids === 'inventarizacija' ? 'Saskaitītais daudzums' : 'Daudzums') + (mervieniba ? `, ${mervieniba}` : '');
    const daudzums = Number(teksts);
    izvade.hidden = !mervieniba;
    if (!mervieniba) return;
    const pirms = Number(prece.dataset.atlikums);
    if (!teksts || !Number.isFinite(daudzums)) {
      izvade.textContent = `Tagad noliktavā: ${formats.format(pirms)} ${mervieniba}.`;
      izvade.className = 'aprekins';
      return;
    }
    const pec = veids === 'sanemsana' ? pirms + daudzums : veids === 'izsniegsana' ? pirms - daudzums : daudzums;
    const maz = pec < Number(prece.dataset.minimums);
    izvade.className = 'aprekins' + (maz ? ' slikti' : '');
    izvade.textContent = pec < 0
      ? `Nepietiek: noliktavā ir tikai ${formats.format(pirms)} ${mervieniba}.`
      : `Atlikums mainīsies no ${formats.format(pirms)} uz ${formats.format(pec)} ${mervieniba}${maz ? ', tas ir zem minimuma' : ''}.`;
  };
  forma.addEventListener('input', atjaunot);
  forma.addEventListener('submit', () => { forma.querySelector('button[type=submit]').disabled = true; });
  window.addEventListener('pageshow', () => { forma.querySelector('button[type=submit]').disabled = false; });
  atjaunot();
}

document.querySelectorAll('[data-kopet]').forEach((poga) => poga.addEventListener('click', async () => {
  const mērķis = document.querySelector(poga.dataset.kopet);
  try {
    await navigator.clipboard.writeText(mērķis.textContent);
    poga.textContent = 'Nokopēts';
  } catch {
    getSelection().selectAllChildren(mērķis);
  }
}));
