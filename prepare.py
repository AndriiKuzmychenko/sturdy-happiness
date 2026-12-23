"""Opcjonalne odtworzenie obu prób. Wymaga dostępu do plików Parquet."""
from pathlib import Path
import gzip
import hashlib
import shutil
import urllib.request

import duckdb

ROOT = Path(__file__).resolve().parent
VERSION = "a9ace4083d364415e6e558c3514d9e6aa3519519"
SOURCE = f"https://huggingface.co/datasets/trader298/sec-nport/resolve/{VERSION}"
HASHES = {
    2024: "f367ac8a2b3c00dc629faaa1709996ecfe9a4257ffcee3f117a19e11161224aa",
    2025: "b43245dfc257a5761ab473960e11c3ae41d22e4db183a7a44c2719f09e868580",
}


def source_file(year):
    path = ROOT / "data" / f"{year}q4.parquet"
    path.parent.mkdir(exist_ok=True)
    if not path.exists():
        url = f"{SOURCE}/FUND_REPORTED_HOLDING/year={year}/quarter=4/data.parquet"
        with urllib.request.urlopen(url, timeout=120) as src, path.with_suffix(".part").open("wb") as dst:
            shutil.copyfileobj(src, dst)
        path.with_suffix(".part").replace(path)
    with path.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    if digest != HASHES[year]:
        raise ValueError(f"Niezgodna suma SHA-256. Proszę sprawdzić plik {path.name}.")
    return path


def prepare_period(db, year):
    """Widok raw zawiera jedno wydanie. Etykiety są ustalane osobno dla każdego roku."""
    db.execute("""
        CREATE OR REPLACE TEMP TABLE normalized AS
        SELECT issuer_cusip AS id, asset_cat AS y,
               trim(regexp_replace(upper(issuer_title), '[^A-Z0-9]+', ' ', 'g')) AS title
        FROM raw;

        CREATE OR REPLACE TEMP VIEW clean AS
        SELECT * FROM normalized
        WHERE regexp_full_match(id, '[A-Z0-9]{8}[0-9]')
          AND left(id, 6) NOT IN ('000000','999999');

        CREATE OR REPLACE TEMP TABLE labels AS
        SELECT id, min(y) AS category, count(DISTINCT y) AS n
        FROM clean GROUP BY id;

        CREATE OR REPLACE TEMP TABLE eligible AS
        SELECT id, title, category
        FROM clean JOIN labels USING(id)
        WHERE n = 1 AND category IN ('EC','DBT','ABS-MBS')
          AND length(title) >= 3 AND title NOT IN ('NONE','UNKNOWN','NOT AVAILABLE')
        GROUP BY id, title, category
        QUALIFY row_number() OVER (PARTITION BY id ORDER BY count(*) DESC, title) = 1;
    """)
    # Przy wykluczaniu znanych nazw liczą się również opisy z odrzuconych rekordów.
    if year == 2024:
        db.execute("""
            CREATE TEMP TABLE old_groups AS
            SELECT DISTINCT left(id,6) AS prefix FROM normalized;
            CREATE TEMP TABLE old_titles AS
            SELECT DISTINCT title FROM normalized;
            CREATE TEMP TABLE selected AS
            SELECT * FROM eligible WHERE left(md5(left(id,6)),1) IN ('0','1','2','3');
        """)
    else:
        db.execute("""
            CREATE OR REPLACE TEMP TABLE selected AS
            SELECT e.* FROM eligible e
            ANTI JOIN old_groups g ON left(e.id,6) = g.prefix
            ANTI JOIN old_titles t ON e.title = t.title;
        """)
    # Skrót grupy służy wyłącznie do podziału i kontroli rozłączności.
    counts = {"rok": year}
    for key, query in [
        ("pozycje", "normalized"), ("brak_nazwy", "normalized WHERE title IS NULL OR title = ''"),
        ("brak_kategorii", "normalized WHERE coalesce(trim(y), '') = ''"),
        ("brak_kategorii_z_opisem", """normalized WHERE coalesce(trim(y), '') = ''
            AND length(title) >= 3 AND title NOT IN ('NONE','UNKNOWN','NOT AVAILABLE')"""),
        ("format_CUSIP", "clean"), ("kody", "labels"), ("konflikty", "labels WHERE n > 1"),
        ("kwalifikacja", "eligible"), ("próba", "selected"),
    ]:
        counts[key] = db.execute("SELECT count(*) FROM " + query).fetchone()[0]
    sample = db.execute("""
        SELECT md5(left(id,6)) AS grp, title, category FROM selected ORDER BY id
    """).df()
    return sample, counts


def main():
    import pandas as pd

    audit = []
    with duckdb.connect() as db:
        db.execute("SET threads=4")
        for year, filename in [(2024, "sample.csv.gz"), (2025, "external.csv.gz")]:
            db.read_parquet(str(source_file(year))).create_view("raw", replace=True)
            data, counts = prepare_period(db, year)
            print(counts)
            audit.append(counts)
            path = ROOT / filename
            # Istniejąca próbka podlega porównaniu bez nadpisywania pliku.
            if path.exists():
                pd.testing.assert_frame_equal(data, pd.read_csv(path, keep_default_na=False, dtype=str))
            else:
                csv = data.to_csv(index=False, lineterminator="\n").encode()
                path.write_bytes(gzip.compress(csv, mtime=0))
    (ROOT / "results").mkdir(exist_ok=True)
    pd.DataFrame(audit).to_csv(ROOT / "results/audit.csv", index=False, lineterminator="\n")


if __name__ == "__main__":
    main()
