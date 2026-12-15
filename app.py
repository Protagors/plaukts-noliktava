"""Plaukts – noliktavas uzskaite. Flask lietotne: lapas, pieteikšanās un publiskais REST API."""
import csv
import hashlib
import hmac
import io
import os
import secrets
import time
from collections import defaultdict
from datetime import datetime
from functools import wraps
from pathlib import Path
from zoneinfo import ZoneInfo

import markdown
from dotenv import load_dotenv
from flask import (Flask, Response, abort, flash, jsonify, redirect, render_template, request,
                   send_from_directory, session, url_for)
from markupsafe import Markup
from werkzeug.middleware.proxy_fix import ProxyFix

from krajums import N8nKrajums, SqliteKrajums
from noteikumi import VEIDI, UzskaitesKluda, ieteicamais_pasutijums, statuss

SAKNE = Path(__file__).parent
RIGA = ZoneInfo("Europe/Riga")
STATUSI = {"pietiek": "Pietiek", "zem": "Zem minimuma", "nav": "Nav noliktavā"}
MERVIENIBAS = ["gab.", "m", "iepak.", "pāris", "kg", "l"]
MEGINAJUMI, MEGINAJUMU_LOGS = 5, 15 * 60


def skaitla_teksts(x):
    teksts = f"{float(x):,.3f}".rstrip("0").rstrip(".")
    return teksts.replace(",", " ").replace(".", ",").replace("-", "−")


def izmainas_teksts(x):
    return ("+" if x > 0 else "") + skaitla_teksts(x)


def laika_teksts(iso):
    return datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(RIGA).strftime("%d.%m.%Y. %H:%M")


def drosa_adrese(adrese):
    """Pēc pieteikšanās ļauj doties tikai uz šīs pašas lapas adresēm."""
    return adrese if adrese and adrese.startswith("/") and not adrese.startswith(("//", "/\\")) else url_for("parskats")


def plauktu_skats(preces):
    """Sakārto preces plauktos: {plaukts: {"sekcijas": n, "limeni": n, "vietas": {(sekcija, līmenis): [preces]}}}"""
    plaukti = {}
    for p in preces:
        plaukts, sekcija, limenis = p["vieta"].split("-")
        r = plaukti.setdefault(plaukts, {"sekcijas": 4, "limeni": 3, "vietas": defaultdict(list)})
        r["sekcijas"], r["limeni"] = max(r["sekcijas"], int(sekcija)), max(r["limeni"], int(limenis))
        r["vietas"][int(sekcija), int(limenis)].append(p)
    return dict(sorted(plaukti.items()))


def atlikuma_likne(ieraksti, prece, platums=640, augstums=180):
    """Aprēķina pakāpienveida līknes punktus SVG zīmējumam."""
    if len(ieraksti) < 2:
        return None
    seciba = list(reversed(ieraksti))
    laiki = [datetime.fromisoformat(k["laiks"].replace("Z", "+00:00")).timestamp() for k in seciba]
    beigas = max(time.time(), laiki[-1])
    maks = max([k["atlikums_pec"] for k in seciba] + [prece["minimums"], 1]) * 1.1
    x = lambda t: round((t - laiki[0]) / max(beigas - laiki[0], 1) * platums, 1)
    y = lambda v: round(augstums - v / maks * augstums, 1)
    punkti, ieprieks = [], None
    for t, k in zip(laiki, seciba):
        if ieprieks is not None:
            punkti.append(f"{x(t)},{y(ieprieks)}")
        ieprieks = k["atlikums_pec"]
        punkti.append(f"{x(t)},{y(ieprieks)}")
    punkti.append(f"{platums},{y(ieprieks)}")
    return {"punkti": " ".join(punkti), "min_y": y(prece["minimums"]), "platums": platums, "augstums": augstums,
            "no": seciba[0]["laiks"], "maks": max(k["atlikums_pec"] for k in seciba)}


def izveidot_lietotni(krajums=None, **iestatijumi):
    load_dotenv(SAKNE / ".env")
    app = Flask(__name__)
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)
    publicets = bool(os.getenv("RENDER"))
    n8n_atslega = os.getenv("N8N_API_KEY", "")
    # Ja SECRET_KEY nav norādīta, to atvasina no API atslēgas, lai pēc pārstartēšanas nav jāpiesakās no jauna
    rezerves_atslega = hashlib.sha256(f"sesija:{n8n_atslega}".encode()).hexdigest() if n8n_atslega else secrets.token_hex(32)
    app.config.update(
        SECRET_KEY=os.getenv("SECRET_KEY") or rezerves_atslega,
        LIETOTAJS=os.getenv("ADMIN_LIETOTAJS", "noliktava"), PAROLE=os.getenv("ADMIN_PAROLE", ""),
        MCP_ADRESE=os.getenv("MCP_ADRESE", "https://zenons.app.n8n.cloud/mcp/noliktava"),
        SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=publicets,
        MAX_CONTENT_LENGTH=64 * 1024)
    app.config.update(iestatijumi)
    if krajums is None:
        adrese = os.getenv("N8N_API_URL")
        krajums = N8nKrajums(adrese, n8n_atslega.strip()) if adrese and n8n_atslega else SqliteKrajums(
            os.getenv("SQLITE_FAILS", SAKNE / "noliktava.db"))
    app.krajums = krajums
    neveiksmes = defaultdict(list)

    app.jinja_env.filters.update(sk=skaitla_teksts, izm=izmainas_teksts, laiks=laika_teksts)
    app.jinja_env.globals.update(VEIDI=VEIDI, STATUSI=STATUSI, statuss=statuss, pasutit=ieteicamais_pasutijums)

    # ---------- drošība ----------
    def csrf_zime():
        return session.setdefault("csrf", secrets.token_hex(16))

    @app.context_processor
    def kopigie():
        return {"csrf": csrf_zime, "lietotajs": session.get("lietotajs"), "krajums": app.krajums,
                "mcp_adrese": app.config["MCP_ADRESE"]}

    @app.before_request
    def parbaudit_csrf():
        if request.method == "POST" and not hmac.compare_digest(
                session.get("csrf", "-"), request.form.get("csrf", "")):
            raise UzskaitesKluda("Lapa bija atvērta pārāk ilgi. Atver to no jauna un mēģini vēlreiz.", 400)

    @app.after_request
    def galvenes(r):
        skripti = "'self' 'unsafe-inline'" if request.path == "/prezentacija" else "'self'"
        r.headers.setdefault("Content-Security-Policy",
                             f"default-src 'self'; script-src {skripti}; style-src 'self' 'unsafe-inline'; "
                             "img-src 'self' data:; font-src 'self' data:; frame-ancestors 'none'; form-action 'self'")
        r.headers["X-Content-Type-Options"] = "nosniff"
        r.headers["Referrer-Policy"] = "same-origin"
        return r

    def vajag_kontu(f):
        @wraps(f)
        def ietvars(*a, **k):
            if not session.get("lietotajs"):
                flash("Piesakies, lai mainītu datus.", "info")
                return redirect(url_for("pieteikties", uz=request.full_path.rstrip("?")))
            return f(*a, **k)
        return ietvars

    @app.errorhandler(UzskaitesKluda)
    def radit_kludu(e):
        if request.path.startswith("/api/"):
            return jsonify(kluda=e.teksts), e.statuss
        return render_template("kluda.html", virsraksts="Neizdevās", teksts=e.teksts), e.statuss

    @app.errorhandler(404)
    def nav_atrasts(_):
        if request.path.startswith("/api/"):
            return jsonify(kluda="Nav atrasts."), 404
        return render_template("kluda.html", virsraksts="Šādas lapas nav",
                               teksts="Pārbaudi adresi vai sameklē preci sarakstā."), 404

    # ---------- dati ----------
    def aktivas_preces():
        preces, kustiba = app.krajums.dati()
        return [p for p in preces if p["aktiva"]], kustiba

    def atrast(kods):
        preces, kustiba = app.krajums.dati()
        prece = next((p for p in preces if p["kods"] == kods.upper()), None) or abort(404)
        return prece, [k for k in kustiba if k["preces_kods"] == prece["kods"]]

    def atlasit(preces):
        q = request.args.get("q", "").strip().lower()
        kategorija, st = request.args.get("kategorija", ""), request.args.get("statuss", "")
        return [p for p in preces
                if all(v in f"{p['kods']} {p['nosaukums']} {p['kategorija']} {p['vieta']}".lower() for v in q.split())
                and (not kategorija or p["kategorija"] == kategorija)
                and (not st or statuss(p) == st or (st == "pasutit" and statuss(p) != "pietiek"))]

    def trukstosas(preces):
        return sorted((p for p in preces if statuss(p) != "pietiek"),
                      key=lambda p: p["atlikums"] / (p["minimums"] or 1))

    # ---------- publiskās lapas ----------
    @app.get("/")
    def parskats():
        preces, kustiba = aktivas_preces()
        return render_template("parskats.html", preces=preces, plaukti=plauktu_skats(preces),
                               trukst=trukstosas(preces), kustiba=kustiba[:8],
                               nosaukumi={p["kods"]: p["nosaukums"] for p in preces})

    @app.get("/preces")
    def preces():
        visas, _ = aktivas_preces()
        return render_template("preces.html", preces=atlasit(visas), kopa=len(visas),
                               kategorijas=sorted({p["kategorija"] for p in visas}))

    @app.get("/preces.csv")
    def preces_csv():
        visas, _ = aktivas_preces()
        fails = io.StringIO()
        raksta = csv.writer(fails, delimiter=";")
        raksta.writerow(["Kods", "Nosaukums", "Kategorija", "Vieta", "Atlikums", "Mērvienība", "Minimums", "Statuss"])
        drosi = lambda t: "'" + t if t[:1] in "=+-@" else t  # lai Excel tekstu neuztver kā formulu
        for p in atlasit(visas):
            raksta.writerow([p["kods"], drosi(p["nosaukums"]), drosi(p["kategorija"]), p["vieta"],
                             f"{p['atlikums']:g}".replace(".", ","), p["mervieniba"],
                             f"{p['minimums']:g}".replace(".", ","), STATUSI[statuss(p)]])
        return Response("﻿" + fails.getvalue(), mimetype="text/csv",
                        headers={"Content-Disposition": "attachment; filename=noliktava_atlikumi.csv"})

    @app.get("/prece/<kods>")
    def prece(kods):
        p, ieraksti = atrast(kods)
        return render_template("prece.html", p=p, ieraksti=ieraksti, likne=atlikuma_likne(ieraksti, p))

    @app.get("/kustiba")
    def kustiba():
        visas, ieraksti = app.krajums.dati()
        veids = request.args.get("veids", "")
        return render_template("kustiba.html", ieraksti=[k for k in ieraksti if veids in ("", k["veids"])][:200],
                               nosaukumi={p["kods"]: p for p in visas}, veids=veids)

    @app.get("/jautat")
    def jautat():
        return render_template("jautat.html")

    DOKUMENTI = {"apraksts": ("TEHNISKAIS_APRAKSTS.md", "Tehniskais apraksts"),
                 "pamaciba": ("LIETOTAJA_PAMACIBA.md", "Lietotāja pamācība")}

    @app.get("/<any(apraksts, pamaciba):kurs>")
    def dokuments(kurs):
        fails, virsraksts = DOKUMENTI[kurs]
        saturs = markdown.markdown((SAKNE / "docs" / fails).read_text("utf-8"),
                                   extensions=["tables", "fenced_code", "toc", "sane_lists"])
        return render_template("dokuments.html", saturs=Markup(saturs), virsraksts=virsraksts)

    @app.get("/arhitektura.svg")
    def arhitektura():
        return send_from_directory(SAKNE / "docs", "arhitektura.svg")

    @app.get("/prezentacija")
    def prezentacija():
        return send_from_directory(SAKNE / "docs", "Noliktavas_uzskaite_prezentacija.html")

    @app.get("/veseliba")
    def veseliba():
        return {"ok": True}

    # ---------- REST API (tikai lasīšanai) ----------
    def bez_lietotaja(k):
        return {x: v for x, v in k.items() if x in ("preces_kods", "veids", "izmaina", "atlikums_pec", "piezime", "laiks")}

    def api_prece(p):
        return {x: p[x] for x in ("kods", "nosaukums", "kategorija", "mervieniba", "vieta", "minimums", "atlikums")} | {
            "statuss": statuss(p), "ieteicams_pasutit": ieteicamais_pasutijums(p) if statuss(p) != "pietiek" else 0}

    @app.get("/api/preces")
    def api_preces():
        return jsonify([api_prece(p) for p in atlasit(aktivas_preces()[0])])

    @app.get("/api/preces/<kods>")
    def api_viena(kods):
        p, ieraksti = atrast(kods)
        return jsonify(api_prece(p) | {"kustiba": [bez_lietotaja(k) for k in ieraksti]})

    @app.get("/api/kustiba")
    def api_kustiba():
        return jsonify([bez_lietotaja(k) for k in app.krajums.dati()[1][:200]])

    # ---------- konts ----------
    @app.route("/pieteikties", methods=["GET", "POST"])
    def pieteikties():
        uz = drosa_adrese(request.values.get("uz"))
        kluda = None
        if request.method == "POST":
            ip, tagad = request.remote_addr, time.time()
            neveiksmes[ip] = [t for t in neveiksmes[ip] if tagad - t < MEGINAJUMU_LOGS]
            pareizi = bool(app.config["PAROLE"]) and all([
                hmac.compare_digest(request.form.get("lietotajs", "").strip().encode(), app.config["LIETOTAJS"].encode()),
                hmac.compare_digest(request.form.get("parole", "").encode(), app.config["PAROLE"].encode())])
            if len(neveiksmes[ip]) >= MEGINAJUMI:
                kluda = "Pārāk daudz mēģinājumu. Pamēģini pēc 15 minūtēm."
            elif not app.config["PAROLE"]:
                kluda = "Konts vēl nav izveidots: servera iestatījumos jānorāda ADMIN_PAROLE."
            elif pareizi:
                neveiksmes.pop(ip, None)
                session.clear()
                session["lietotajs"] = app.config["LIETOTAJS"]
                return redirect(uz)
            else:
                neveiksmes[ip].append(tagad)
                kluda = "Lietotājvārds vai parole nav pareiza."
        return render_template("pieteikties.html", uz=uz, kluda=kluda), 401 if kluda else 200

    @app.post("/iziet")
    def iziet():
        session.clear()
        return redirect(url_for("parskats"))

    # ---------- izmaiņas (tikai ar kontu) ----------
    @app.route("/kustiba/jauna", methods=["GET", "POST"])
    @vajag_kontu
    def jauna_kustiba():
        visas, _ = aktivas_preces()
        lauki = request.form if request.method == "POST" else request.args
        kluda = None
        if request.method == "POST":
            try:
                p = app.krajums.registret_kustibu({
                    "kods": lauki.get("kods"), "veids": lauki.get("veids"), "piezime": lauki.get("piezime"),
                    "daudzums": lauki.get("daudzums", "").replace(",", ".").replace(" ", ""),
                    "lietotajs": session["lietotajs"]})
                flash(f"Kustība reģistrēta. {p['nosaukums']}: {skaitla_teksts(p['atlikums'])} {p['mervieniba']}", "labi")
                return redirect(url_for("prece", kods=p["kods"]))
            except UzskaitesKluda as e:
                kluda = e.teksts
        return render_template("kustibas_forma.html", preces=visas, f=lauki, kluda=kluda), 422 if kluda else 200

    def preces_forma(esosa=None):
        visas, _ = app.krajums.dati()
        kluda, f = None, esosa or {"mervieniba": "gab."}
        if request.method == "POST":
            f = request.form.to_dict()
            dati = {k: f.get(k) for k in ("kods", "nosaukums", "kategorija", "mervieniba", "vieta")}
            dati |= {"minimums": f.get("minimums", "").replace(",", "."), "jauna": esosa is None,
                     "aktiva": "arhivet" not in f}
            if esosa:
                dati["kods"] = f["kods"] = esosa["kods"]
            try:
                if dati["minimums"].strip() == "":
                    raise UzskaitesKluda("Norādi minimālo atlikumu. Ja tas nav vajadzīgs, ieraksti 0.")
                p = app.krajums.saglabat_preci(dati)
                flash("Prece saglabāta." if p["aktiva"] else "Prece arhivēta.", "labi")
                return redirect(url_for("prece", kods=p["kods"]) if p["aktiva"] else url_for("preces"))
            except UzskaitesKluda as e:
                kluda = e.teksts
        return render_template("preces_forma.html", f=f, esosa=esosa, kluda=kluda, mervienibas=MERVIENIBAS,
                               kategorijas=sorted({p["kategorija"] for p in visas})), 422 if kluda else 200

    @app.route("/prece/jauna", methods=["GET", "POST"])
    @vajag_kontu
    def jauna_prece():
        return preces_forma()

    @app.route("/prece/<kods>/labot", methods=["GET", "POST"])
    @vajag_kontu
    def labot_preci(kods):
        return preces_forma(atrast(kods)[0])

    return app


if __name__ == "__main__":
    izveidot_lietotni().run(debug=False, port=5000)
