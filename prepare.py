"""Odtworzenie obu prób bezpośrednio z archiwów SEC Form N-PORT."""
import argparse
import gzip
import hashlib
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import duckdb

ROOT = Path(__file__).resolve().parent
HASHES = {
    2024: '449963cd187fc40774dd947c6302863c9d958369f747b196d957eab999501465',
    2025: '4ebb169e6cc0745b4cc65de4e83ea4916c7ad39146c383007e078b6223af8dea',
}


def archive_dir():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archives', type=Path, default=ROOT / 'data/sec',
                        help='Folder z plikami 2024q4_nport.zip i 2025q4_nport.zip')
    return parser.parse_args().archives


def read_sec(db, folder, year, *, with_funds=False):
    """Sprawdza wersję archiwum i wczytuje tylko potrzebne pola jako tekst."""
    path = folder / f'{year}q4_nport.zip'
    if not path.is_file():
        raise FileNotFoundError(f'Brak {path}. Proszę wskazać katalog archiwów opcją --archives.')
    with path.open('rb') as src:
        if hashlib.file_digest(src, 'sha256').hexdigest() != HASHES[year]:
            raise ValueError(f'Niezgodna suma SHA-256. Proszę sprawdzić plik {path.name}.')
    columns = 'issuer_cusip, issuer_title, asset_cat'
    if with_funds:
        columns += ', accession_number'
    tables = [('HOLDING', 'raw', columns)]
    if with_funds:
        tables.append(('INFO', 'funds', 'accession_number, series_id'))
    with ZipFile(path) as archive, TemporaryDirectory() as tmp:
        for suffix, table, fields in tables:
            name = f'FUND_REPORTED_{suffix}.tsv'
            if archive.namelist().count(name) != 1:
                raise ValueError(f'W {path.name} oczekiwano dokładnie jednej tabeli {name}.')
            tsv = Path(tmp) / name
            with archive.open(name) as src, tsv.open('wb') as dst:
                shutil.copyfileobj(src, dst, length=1024**2)
            # Wartości mogą zawierać cudzysłowy i początkowe zera.
            db.execute(f"""
                CREATE OR REPLACE TEMP TABLE {table} AS
                SELECT {fields} FROM read_csv(?, delim='\t', quote='', header=true,
                                              all_varchar=true, sample_size=5000)
            """, [str(tsv)])


def prepare_period(db, year):
    """Tabela raw zawiera jedno wydanie. Kategorie ustala się osobno dla każdego roku."""
    # Konflikty pod tym samym kodem liczymy przed ograniczeniem danych do trzech klas.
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
    # Porównanie z rokiem 2024 obejmuje wszystkie nazwy, także te odrzucone przy wyborze próby.
    if year == 2024:
        # Cztery z szesnastu wartości pierwszego znaku skrótu wybierają około 1/4 grup.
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
    # W próbce pozostaje klucz grupy do podziału danych. Model otrzyma tylko kolumnę title.
    sample = db.execute("""
        SELECT md5(left(id,6)) AS grp, title, category FROM selected ORDER BY id
    """).df()
    return sample, counts


def main():
    import pandas as pd

    folder = archive_dir()
    audit = []
    with duckdb.connect() as db:
        db.execute("SET threads=4")
        for year, filename in [(2024, "sample.csv.gz"), (2025, "external.csv.gz")]:
            read_sec(db, folder, year)
            data, counts = prepare_period(db, year)
            print(counts)
            audit.append(counts)
            path = ROOT / filename
            # Istniejąca próbka podlega porównaniu bez nadpisywania pliku.
            if path.exists():
                pd.testing.assert_frame_equal(data, pd.read_csv(path, keep_default_na=False, dtype=str))
            else:
                csv = data.to_csv(index=False, lineterminator="\n").encode()
                path.write_bytes(gzip.compress(csv, compresslevel=9, mtime=0))
    (ROOT / "results").mkdir(exist_ok=True)
    pd.DataFrame(audit).to_csv(ROOT / "results/audit.csv", index=False, lineterminator="\n")


if __name__ == "__main__":
    main()
