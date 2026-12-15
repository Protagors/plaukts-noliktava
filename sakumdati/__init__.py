"""Nolasa izdomātos paraugdatus no preces.txt un kustiba.txt."""
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

MAPE = Path(__file__).parent
OBJEKTI = ["Skolas iela", "Ostas noliktava", "Parka māja"]


def ieladet(tagad=None):
    tagad = tagad or datetime.now(timezone.utc)
    atlikumi, kustiba, pavadzime = {}, [], 1001
    for i, rinda in enumerate((MAPE / "kustiba.txt").read_text("utf-8").split()):
        kods, *soli = rinda.split(";")
        atlikums = 0
        for solis in soli:
            dienas, zime, daudzums = re.fullmatch(r"(\d+)([+=-])([\d.]+)", solis).groups()
            daudzums = float(daudzums)
            izmaina = {"+": daudzums, "-": -daudzums, "=": daudzums - atlikums}[zime]
            atlikums += izmaina
            laiks = (tagad - timedelta(days=int(dienas))).replace(
                hour=6 + i % 9, minute=(i * 7) % 60, second=0, microsecond=0)
            if zime == "+":
                veids, piezime = "sanemsana", f"Pavadzīme PV-{pavadzime}"
                pavadzime += 1
            elif zime == "-":
                veids, piezime = "izsniegsana", f"Objekts {OBJEKTI[(i + len(soli) + 1) % 3]}"
            else:
                veids, piezime = "inventarizacija", "Skaitīšana plauktā"
            kustiba.append({"preces_kods": kods, "veids": veids, "izmaina": izmaina, "atlikums_pec": atlikums,
                            "piezime": piezime, "lietotajs": "demo",
                            "laiks": laiks.isoformat(timespec="milliseconds").replace("+00:00", "Z")})
        atlikumi[kods] = atlikums
    preces = []
    for rinda in (MAPE / "preces.txt").read_text("utf-8").splitlines():
        kods, nosaukums, kategorija, mervieniba, vieta, minimums = rinda.split("|")
        preces.append({"kods": kods, "nosaukums": nosaukums, "kategorija": kategorija, "mervieniba": mervieniba,
                       "vieta": vieta, "minimums": float(minimums), "atlikums": atlikumi[kods], "aktiva": True})
    return preces, sorted(kustiba, key=lambda k: k["laiks"])
