"""Uzskaites noteikumi: datu pārbaude un jaunā atlikuma aprēķins.

Tie paši noteikumi ir arī n8n darbplūsmā "Noliktava – API".
Šeit tos izmanto vietējais SQLite režīms un testi.
"""
import re
from datetime import datetime, timezone

VEIDI = {"sanemsana": "Saņemšana", "izsniegsana": "Izsniegšana", "inventarizacija": "Inventarizācija"}


class UzskaitesKluda(Exception):
    """Kļūda, kuras tekstu drīkst rādīt lietotājam."""

    def __init__(self, teksts, statuss=422):
        super().__init__(teksts)
        self.teksts = teksts
        self.statuss = statuss


def skaitlis(vertiba):
    """Pārvērš "2,5" vai "2.5" par skaitli; kļūdas gadījumā atgriež None."""
    try:
        x = float(str(vertiba).strip().replace(" ", "").replace(",", "."))
    except ValueError:
        return None
    return round(x, 3) if abs(x) < 1e12 else None


def statuss(prece):
    if prece["atlikums"] <= 0:
        return "nav"
    return "zem" if prece["atlikums"] < prece["minimums"] else "pietiek"


def ieteicamais_pasutijums(prece):
    """Papildina krājumu līdz divkāršam minimumam."""
    return max(0, round(2 * prece["minimums"] - prece["atlikums"], 3))


def parbaudit_preci(dati, esosa):
    t = lambda k: str(dati.get(k) or "").strip()
    prece = {
        "kods": t("kods").upper(), "nosaukums": t("nosaukums"), "kategorija": t("kategorija"),
        "mervieniba": t("mervieniba"), "vieta": t("vieta").upper(),
        "minimums": skaitlis(dati.get("minimums")), "aktiva": dati.get("aktiva") is not False,
        "atlikums": esosa["atlikums"] if esosa else 0,
    }
    if not re.fullmatch(r"[A-Z0-9-]{3,20}", prece["kods"]):
        raise UzskaitesKluda("Kodā lieto 3–20 zīmes: latīņu burtus, ciparus un defisi.")
    if dati.get("jauna") and esosa:
        raise UzskaitesKluda(f"Prece ar kodu {prece['kods']} jau ir.")
    if not dati.get("jauna") and not esosa:
        raise UzskaitesKluda(f"Prece ar kodu {prece['kods']} nav atrasta.")
    if not 2 <= len(prece["nosaukums"]) <= 80:
        raise UzskaitesKluda("Nosaukumam jābūt 2–80 zīmes garam.")
    if not prece["kategorija"] or not prece["mervieniba"]:
        raise UzskaitesKluda("Norādi kategoriju un mērvienību.")
    if not re.fullmatch(r"[A-Z]-[1-9]-[1-9]", prece["vieta"]):
        raise UzskaitesKluda("Vietu raksti formā A-1-2 (plaukts, sekcija, līmenis).")
    if prece["minimums"] is None or prece["minimums"] < 0:
        raise UzskaitesKluda("Minimums ir skaitlis, sākot no 0.")
    if not prece["aktiva"] and prece["atlikums"] != 0:
        raise UzskaitesKluda("Arhivēt var tikai preci, kuras atlikums ir 0.")
    return prece


def aprekinat_kustibu(dati, prece):
    """Atgriež kustības ierakstu ar izmaiņu un jauno atlikumu."""
    if not prece or not prece["aktiva"]:
        raise UzskaitesKluda("Prece nav atrasta vai ir arhivēta.")
    daudzums = skaitlis(dati.get("daudzums"))
    if daudzums is None or not 0 <= daudzums <= 1_000_000:
        raise UzskaitesKluda("Norādi daudzumu kā skaitli no 0 līdz 1 000 000.")
    veids, pirms = dati.get("veids"), prece["atlikums"]
    if veids == "sanemsana":
        izmaina = daudzums
    elif veids == "izsniegsana":
        izmaina = -daudzums
    elif veids == "inventarizacija":
        izmaina = round(daudzums - pirms, 3)
    else:
        raise UzskaitesKluda("Nezināms kustības veids.")
    if veids != "inventarizacija" and daudzums == 0:
        raise UzskaitesKluda("Daudzumam jābūt lielākam par 0.")
    pec = round(pirms + izmaina, 3)
    if pec < 0:
        raise UzskaitesKluda(
            f"Nepietiek preces: noliktavā ir {pirms:g} {prece['mervieniba']}, bet prasīts {daudzums:g}.")
    return {
        "preces_kods": prece["kods"], "veids": veids, "izmaina": izmaina, "atlikums_pec": pec,
        "piezime": str(dati.get("piezime") or "").strip()[:200],
        "lietotajs": str(dati.get("lietotajs") or "").strip()[:40],
        "laiks": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
    }
