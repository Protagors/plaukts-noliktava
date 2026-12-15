"""Datu glabātavas. Abām ir vienādas metodes: dati(), saglabat_preci(), registret_kustibu()."""
import sqlite3
import threading
import time
from contextlib import contextmanager

import requests

import sakumdati
from noteikumi import UzskaitesKluda, aprekinat_kustibu, parbaudit_preci

SHEMA = """
CREATE TABLE IF NOT EXISTS preces (
  kods TEXT PRIMARY KEY, nosaukums TEXT NOT NULL, kategorija TEXT NOT NULL, mervieniba TEXT NOT NULL,
  vieta TEXT NOT NULL, minimums REAL NOT NULL CHECK (minimums >= 0),
  atlikums REAL NOT NULL DEFAULT 0 CHECK (atlikums >= 0), aktiva INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS kustiba (
  id INTEGER PRIMARY KEY AUTOINCREMENT, preces_kods TEXT NOT NULL REFERENCES preces(kods),
  veids TEXT NOT NULL, izmaina REAL NOT NULL, atlikums_pec REAL NOT NULL,
  piezime TEXT NOT NULL DEFAULT '', lietotajs TEXT NOT NULL DEFAULT '', laiks TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS kustiba_kods ON kustiba(preces_kods, laiks);
"""
PRECES_LAUKI = "kods, nosaukums, kategorija, mervieniba, vieta, minimums, atlikums, aktiva"
KUSTIBAS_LAUKI = "preces_kods, veids, izmaina, atlikums_pec, piezime, lietotajs, laiks"


class SqliteKrajums:
    """Vietējais režīms: darbojas bez interneta un bez n8n."""

    nosaukums = "SQLite (vietējais režīms)"
    novecojis = False

    def __init__(self, cels):
        self.cels = str(cels)
        with self._savienot() as db:
            db.executescript(SHEMA)
            if not db.execute("SELECT 1 FROM preces LIMIT 1").fetchone():
                preces, kustiba = sakumdati.ieladet()
                db.executemany(f"INSERT INTO preces ({PRECES_LAUKI}) VALUES "
                               "(:kods,:nosaukums,:kategorija,:mervieniba,:vieta,:minimums,:atlikums,:aktiva)", preces)
                db.executemany(f"INSERT INTO kustiba ({KUSTIBAS_LAUKI}) VALUES "
                               "(:preces_kods,:veids,:izmaina,:atlikums_pec,:piezime,:lietotajs,:laiks)", kustiba)

    @contextmanager
    def _savienot(self):
        """Atver datubāzi; ja viss izdodas, saglabā, ja ne, atceļ izmaiņas."""
        db = sqlite3.connect(self.cels, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys = ON")
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def _prece(db, kods):
        r = db.execute("SELECT * FROM preces WHERE kods = ?", (str(kods or "").strip().upper(),)).fetchone()
        return {**dict(r), "aktiva": bool(r["aktiva"])} if r else None

    def dati(self):
        with self._savienot() as db:
            preces = [{**dict(r), "aktiva": bool(r["aktiva"])} for r in db.execute("SELECT * FROM preces ORDER BY kods")]
            kustiba = [dict(r) for r in db.execute("SELECT * FROM kustiba ORDER BY laiks DESC, id DESC LIMIT 1000")]
        return preces, kustiba

    def saglabat_preci(self, dati):
        with self._savienot() as db:
            prece = parbaudit_preci(dati, self._prece(db, dati.get("kods")))
            db.execute(f"INSERT INTO preces ({PRECES_LAUKI}) VALUES "
                       "(:kods,:nosaukums,:kategorija,:mervieniba,:vieta,:minimums,:atlikums,:aktiva) "
                       "ON CONFLICT(kods) DO UPDATE SET nosaukums=excluded.nosaukums, kategorija=excluded.kategorija, "
                       "mervieniba=excluded.mervieniba, vieta=excluded.vieta, minimums=excluded.minimums, "
                       "aktiva=excluded.aktiva", prece)
        return prece

    def registret_kustibu(self, dati):
        with self._savienot() as db:
            db.execute("BEGIN IMMEDIATE")  # vienlaikus raksta tikai viens
            prece = self._prece(db, dati.get("kods"))
            k = aprekinat_kustibu(dati, prece)
            db.execute(f"INSERT INTO kustiba ({KUSTIBAS_LAUKI}) VALUES "
                       "(:preces_kods,:veids,:izmaina,:atlikums_pec,:piezime,:lietotajs,:laiks)", k)
            db.execute("UPDATE preces SET atlikums = ? WHERE kods = ?", (k["atlikums_pec"], k["preces_kods"]))
        return {**prece, "atlikums": k["atlikums_pec"]}


class N8nKrajums:
    """Publicētais režīms: dati glabājas n8n datu tabulās, un tos lasa arī MCP serveris."""

    nosaukums = "n8n datu tabulas"

    def __init__(self, adrese, atslega, kesa_sekundes=60, sesija=None):
        self.adrese, self.atslega, self.kesa_sekundes = adrese, atslega, kesa_sekundes
        self.sesija = sesija or requests.Session()
        self._slegs = threading.Lock()
        self._kess, self._kesa_laiks = None, float("-inf")
        self.novecojis = False

    def _sutit(self, darbiba, dati=None):
        try:
            r = self.sesija.post(self.adrese, json={"darbiba": darbiba, "dati": dati or {}},
                                 headers={"X-Api-Key": self.atslega}, timeout=25)
            atbilde = r.json()
        except (requests.RequestException, ValueError):
            raise UzskaitesKluda("Datu serveris neatbild. Pamēģini vēlreiz pēc brīža.", 502) from None
        if r.status_code == 401:
            raise UzskaitesKluda("Lapa nevar piekļūt datiem: nepareiza N8N_API_KEY vērtība.", 502)
        if not atbilde.get("ok"):
            raise UzskaitesKluda(atbilde.get("kluda") or "Datu serveris ziņoja par kļūdu.",
                                 422 if r.status_code == 422 else 502)
        return atbilde

    def dati(self):
        with self._slegs:
            if self._kess and time.monotonic() - self._kesa_laiks < self.kesa_sekundes:
                return self._kess
            try:
                a = self._sutit("dati")
            except UzskaitesKluda:
                if self._kess:  # labāk iepriekšējie atlikumi ar brīdinājumu nekā tukša lapa
                    self.novecojis = True
                    return self._kess
                raise
            self._kess = (sorted(a["preces"], key=lambda p: p["kods"]),
                          sorted(a["kustiba"], key=lambda k: (k["laiks"], k.get("id", 0)), reverse=True))
            self._kesa_laiks, self.novecojis = time.monotonic(), False
            return self._kess

    def _mainit(self, darbiba, dati):
        with self._slegs:  # izmaiņas sūta pa vienai, lai atlikums nesajūk
            try:
                return self._sutit(darbiba, dati)["prece"]
            finally:
                self._kesa_laiks = float("-inf")

    def saglabat_preci(self, dati):
        return self._mainit("prece", dati)

    def registret_kustibu(self, dati):
        return self._mainit("kustiba", dati)
