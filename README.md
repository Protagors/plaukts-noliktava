# Plaukts – noliktavas uzskaite ar MCP serveri

**Lapa:** https://plaukts-noliktava.onrender.com (pēc dīkstāves pirmā atvēršana ilgst apmēram minūti)

Preces, to kustība un minimālais atlikums tīmekļa lapā. Claude par atlikumiem atbild caur MCP rīkiem.

- [Tehniskais apraksts](docs/TEHNISKAIS_APRAKSTS.md)
- [Lietotāja pamācība](docs/LIETOTAJA_PAMACIBA.md)
- [Prezentācija](docs/Noliktavas_uzskaite_prezentacija.html) (atver pārlūkā)

## Ātrā palaišana

```bash
pip install -r requirements-dev.txt
python app.py        # http://127.0.0.1:5000, vietējā SQLite datubāze ar paraugdatiem
python -m pytest
```

Lai mainītu datus, nokopē `.env.example` par `.env` un ieraksti `ADMIN_PAROLE`.

MCP serveris: `https://zenons.app.n8n.cloud/mcp/noliktava` (tikai lasa)

Uzņēmums, preces un objekti ir izdomāti.
