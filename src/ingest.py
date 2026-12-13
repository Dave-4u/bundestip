"""Step 1: data acquisition. Downloads the D1 season files and the fixtures file.

If a download fails (for example a network or TLS error), the existing local copy is
kept and the failure is written to the log, so the pipeline never silently invents data.
"""
import json, datetime, urllib.request, shutil
from common import RAW, SEASONS, FIXTURES_URL


def fetch(url, dest):
    tmp = dest.with_suffix(".tmp")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "BundesTip/1.0"})
        with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
            shutil.copyfileobj(r, f)
        tmp.replace(dest)
        return "downloaded"
    except Exception as e:  # keep local copy
        if tmp.exists():
            tmp.unlink()
        return f"download failed ({type(e).__name__}: {e}); kept local copy" if dest.exists() else f"download failed and no local copy: {e}"


def main():
    log = {"run_at": datetime.datetime.now().isoformat(timespec="seconds"), "files": {}}
    for code, (label, url) in SEASONS.items():
        dest = RAW / f"D1_{code}.csv"
        log["files"][dest.name] = {"season": label, "url": url, "status": fetch(url, dest)}
    dest = RAW / "fixtures_all.csv"
    log["files"][dest.name] = {"url": FIXTURES_URL, "status": fetch(FIXTURES_URL, dest)}
    (RAW / "ingest_log.json").write_text(json.dumps(log, indent=2))
    print(json.dumps(log, indent=2))


if __name__ == "__main__":
    main()
