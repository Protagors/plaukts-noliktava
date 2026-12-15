import pytest
import requests
from conftest import sutit

from krajums import N8nKrajums
from noteikumi import UzskaitesKluda


def atlikums(krajums, kods):
    return next(p["atlikums"] for p in krajums.dati()[0] if p["kods"] == kods)


# ---------- uzskaites noteikumi ----------
def test_katras_preces_atlikums_sakrit_ar_kustibas_summu(krajums):
    preces, kustiba = krajums.dati()
    assert len(preces) == 26
    for p in preces:
        assert p["atlikums"] == sum(k["izmaina"] for k in kustiba if k["preces_kods"] == p["kods"])


@pytest.mark.parametrize("veids, daudzums, gaidits", [
    ("sanemsana", "10", 135), ("izsniegsana", "25", 100), ("inventarizacija", "130", 130), ("izsniegsana", "0.5", 124.5)])
def test_kustiba_maina_atlikumu(krajums, veids, daudzums, gaidits):
    krajums.registret_kustibu({"kods": "KAB-015", "veids": veids, "daudzums": daudzums})
    assert atlikums(krajums, "KAB-015") == gaidits
    assert krajums.dati()[1][0]["atlikums_pec"] == gaidits


@pytest.mark.parametrize("dati", [
    {"veids": "izsniegsana", "daudzums": "126"}, {"veids": "izsniegsana", "daudzums": "0"},
    {"veids": "sanemsana", "daudzums": "-5"}, {"veids": "sanemsana", "daudzums": "daudz"},
    {"veids": "sanemsana", "daudzums": "nan"}, {"veids": "zadziba", "daudzums": "1"}])
def test_nederiga_kustiba_neko_nemaina(krajums, dati):
    pirms = len(krajums.dati()[1])
    with pytest.raises(UzskaitesKluda):
        krajums.registret_kustibu({"kods": "KAB-015", **dati})
    assert atlikums(krajums, "KAB-015") == 125 and len(krajums.dati()[1]) == pirms


def test_preci_ar_atlikumu_nevar_arhivet(krajums):
    prece = next(p for p in krajums.dati()[0] if p["kods"] == "KAB-015")
    with pytest.raises(UzskaitesKluda):
        krajums.saglabat_preci({**prece, "aktiva": False})


# ---------- piekļuve un drošība ----------
@pytest.mark.parametrize("adrese", ["/", "/preces", "/prece/KAB-015", "/kustiba", "/jautat", "/apraksts", "/pamaciba",
                                    "/prezentacija", "/api/preces", "/api/preces/KAB-015", "/api/kustiba", "/veseliba"])
def test_publiskas_lapas_ir_atvertas(klients, adrese):
    assert klients.get(adrese).status_code == 200


@pytest.mark.parametrize("adrese", ["/kustiba/jauna", "/prece/jauna", "/prece/KAB-015/labot"])
def test_izmainam_vajag_kontu(klients, adrese):
    assert "/pieteikties" in klients.get(adrese).location


def test_nepareiza_parole_un_meginajumu_limits(klients):
    for _ in range(5):
        assert sutit(klients, "/pieteikties", lietotajs="noliktava", parole="nē").status_code == 401
    r = sutit(klients, "/pieteikties", lietotajs="noliktava", parole="testa-parole")
    assert r.status_code == 401 and "Pārāk daudz" in r.text


def test_bez_csrf_zimes_neko_nepienem(darbinieks, krajums):
    r = darbinieks.post("/kustiba/jauna", data={"kods": "KAB-015", "veids": "sanemsana", "daudzums": "5"})
    assert r.status_code == 400 and atlikums(krajums, "KAB-015") == 125


def test_pec_pieteiksanas_neved_uz_svesu_lapu(klients):
    r = sutit(klients, "/pieteikties", lietotajs="noliktava", parole="testa-parole", uz="//cita-lapa.example")
    assert r.location == "/"


def test_publiskais_api_neatklaj_lietotaju(klients):
    assert "lietotajs" not in klients.get("/api/kustiba").json[0]


# ---------- formas ----------
def test_kustiba_caur_formu(darbinieks, krajums):
    r = sutit(darbinieks, "/kustiba/jauna", kods="KAB-015", veids="izsniegsana", daudzums="2,5", piezime="Objekts")
    assert r.location == "/prece/KAB-015" and atlikums(krajums, "KAB-015") == 122.5


def test_jauna_prece_un_teksta_drosiba(darbinieks):
    lauki = dict(kods="jau-001", nosaukums="<script>alert(1)</script>", kategorija="Kabeļi", mervieniba="m",
                 vieta="c-4-1", minimums="5")
    assert sutit(darbinieks, "/prece/jauna", **lauki).location == "/prece/JAU-001"
    assert "<script>alert(1)" not in darbinieks.get("/prece/JAU-001").text
    assert "jau ir" in sutit(darbinieks, "/prece/jauna", **lauki).text


def test_atlase_un_csv(klients):
    assert len(klients.get("/api/preces?statuss=pasutit").json) == 6
    assert [p["kods"] for p in klients.get("/api/preces?q=noplūdes").json] == ["NOP-030"]
    assert klients.get("/preces.csv").text.count("\r\n") == 27


# ---------- n8n savienojums (bez interneta) ----------
class Atbilde:
    def __init__(self, dati, statuss=200):
        self.dati, self.status_code = dati, statuss

    def json(self):
        return self.dati


class ViltusSesija:
    def __init__(self, *atbildes):
        self.atbildes, self.izsaukumi = list(atbildes), []

    def post(self, adrese, json, headers, timeout):
        self.izsaukumi.append((json["darbiba"], headers["X-Api-Key"]))
        a = self.atbildes.pop(0)
        if isinstance(a, Exception):
            raise a
        return a


DATI = {"ok": True, "preces": [{"kods": "A", "aktiva": True}], "kustiba": []}


def test_n8n_kess_un_atslega():
    s = ViltusSesija(Atbilde(DATI), Atbilde({"ok": True, "prece": {"kods": "A"}}), Atbilde(DATI))
    k = N8nKrajums("https://n8n.example", "slepena", sesija=s)
    k.dati(), k.dati()
    assert s.izsaukumi == [("dati", "slepena")]
    k.registret_kustibu({"kods": "A"})
    k.dati()
    assert [d for d, _ in s.izsaukumi] == ["dati", "kustiba", "dati"]


def test_n8n_partraukums_rada_pedejos_datus():
    k = N8nKrajums("https://n8n.example", "x", kesa_sekundes=0,
                   sesija=ViltusSesija(Atbilde(DATI), requests.ConnectionError()))
    pirmie = k.dati()
    assert k.dati() == pirmie and k.novecojis


def test_n8n_kludas_teksts_nonak_lidz_lietotajam():
    k = N8nKrajums("https://n8n.example", "x", sesija=ViltusSesija(Atbilde({"ok": False, "kluda": "Nepietiek preces"}, 422)))
    with pytest.raises(UzskaitesKluda, match="Nepietiek") as e:
        k.registret_kustibu({})
    assert e.value.statuss == 422


def test_kess_atjaunojas_ari_tikko_palaista_serveri(monkeypatch):
    monkeypatch.setattr("krajums.time.monotonic", lambda: 5.0)
    s = ViltusSesija(Atbilde(DATI), Atbilde({"ok": True, "prece": {"kods": "A"}}), Atbilde(DATI))
    k = N8nKrajums("https://n8n.example", "x", sesija=s)
    k.dati(), k.registret_kustibu({}), k.dati()
    assert [d for d, _ in s.izsaukumi] == ["dati", "kustiba", "dati"]
