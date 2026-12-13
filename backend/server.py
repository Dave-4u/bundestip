"""BundesTip local backend: serves the stored predictions as JSON.

Built only with the Python standard library (http.server and sqlite3).
Endpoints:
  GET /api/health
  GET /api/models                -> model list with test accuracy, default model flag
  GET /api/predictions           -> predictions of the default model (or ?model=XGBoost / ?model=all)
  GET /api/predictions/{id}      -> one record plus the other models' numbers for the same fixture
Run: python server.py [port]   (default 8000, listens on all interfaces so a phone on the same network can reach it)
"""
import json, sqlite3, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

DB = Path(__file__).resolve().parent / "bundestip.db"
FIELDS = "id, fixture_date, kickoff, home, away, p_home, p_draw, p_away, model, updated"


def q(sql, args=()):
    con = sqlite3.connect(DB); con.row_factory = sqlite3.Row
    rows = [dict(r) for r in con.execute(sql, args)]
    con.close(); return rows


def default_model():
    r = q("SELECT model FROM model_info WHERE is_default=1")
    return r[0]["model"] if r else None


class Handler(BaseHTTPRequestHandler):
    def send(self, code, obj):
        body = json.dumps(obj, indent=1).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path); parts = [p for p in u.path.split("/") if p]
        if parts == ["api", "health"]:
            return self.send(200, {"status": "ok", "records": q("SELECT COUNT(*) AS n FROM predictions")[0]["n"]})
        if parts == ["api", "models"]:
            return self.send(200, q("SELECT * FROM model_info ORDER BY model"))
        if parts == ["api", "predictions"]:
            model = parse_qs(u.query).get("model", [default_model()])[0]
            if model == "all":
                rows = q(f"SELECT {FIELDS} FROM predictions ORDER BY fixture_date, kickoff, home, model")
            else:
                rows = q(f"SELECT {FIELDS} FROM predictions WHERE model=? ORDER BY fixture_date, kickoff, home", (model,))
            return self.send(200, {"model": model, "count": len(rows), "predictions": rows})
        if len(parts) == 3 and parts[:2] == ["api", "predictions"] and parts[2].isdigit():
            r = q(f"SELECT {FIELDS} FROM predictions WHERE id=?", (int(parts[2]),))
            if not r:
                return self.send(404, {"error": "not found"})
            rec = r[0]
            others = q(f"SELECT {FIELDS} FROM predictions WHERE fixture_date=? AND home=? AND away=? ORDER BY model",
                       (rec["fixture_date"], rec["home"], rec["away"]))
            return self.send(200, {"prediction": rec, "all_models": others, "models": q("SELECT * FROM model_info ORDER BY model")})
        self.send(404, {"error": "unknown path"})

    def log_message(self, fmt, *args):
        sys.stderr.write("[backend] " + fmt % args + "\n")


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"BundesTip backend on http://0.0.0.0:{port}")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
