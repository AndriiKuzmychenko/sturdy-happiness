"""Testy kontroli danych, reguł i obliczeń. Polecenie uruchomienia testów to python -m pytest -q."""
import hashlib
from zipfile import ZipFile

import duckdb
import numpy as np
import pandas as pd
import pytest

from experiment import (ROOT, check_disjoint, dictionary_predict, read_sample,
                        review, review_order, split, word_dictionary)
from prepare import HASHES, prepare_period, read_sec


def test_cusip_conflict_and_unseen_data():
    # Dla pierwszego kodu występują różne kategorie, dla drugiego dwie równie częste nazwy.
    # Ostatni kod ma nieprawidłowy format.
    with duckdb.connect() as db:
        db.execute("""CREATE TEMP TABLE raw(issuer_cusip VARCHAR, issuer_title VARCHAR, asset_cat VARCHAR);
            INSERT INTO raw VALUES ('000001AA1','x-co','EC'),('000001AA1','X CO','DBT'),
                ('000002AA2','Gamma','DBT'),('000002AA2','Alpha','DBT'),
                ('bad','Zeta','DBT'),('000003AA3','ABC','LON')""")
        a, counts = prepare_period(db, 2024)
        assert counts['konflikty'] == 1
        assert db.execute('SELECT title FROM eligible').fetchall() == [('ALPHA',)]
        db.execute("""DELETE FROM raw;
            INSERT INTO raw VALUES ('000002AB2','Other','EC'),('000004AB3','  gAmma','EC'),
                ('000005AA4','X CO','DBT'),('000006BB3','ZETA','ABS-MBS'),
                ('000007AC1','NEW','DBT'),('000007AC1','NEW','DBT')""")
        b, _ = prepare_period(db, 2025)
        assert b.title.tolist() == ['NEW']
        check_disjoint(a, b)


def test_train_valid_test_external_are_separate():
    data = read_sample('sample.csv.gz')
    a, b, c = split(data)
    external = read_sample('external.csv.gz')
    assert [len(x) for x in (a, b, c, external)] == [48351, 11086, 9565, 12324]
    check_disjoint(data, external)
    for left, right in [(a, b), (a, c), (b, c)]:
        for column in ('grp', 'title'):
            assert not set(left[column]).intersection(right[column])


@pytest.mark.parametrize('bad', ['title', 'grp'])
def test_overlap_is_rejected(bad):
    a = pd.DataFrame({'grp': ['a'], 'title': ['XYZ']})
    b = pd.DataFrame({'grp': ['b'], 'title': ['ABC']})
    b[bad] = a[bad]
    with pytest.raises(ValueError, match=bad):
        check_disjoint(a, b)


def test_dictionary_boundaries_and_token_repetitions():
    df = pd.DataFrame({'title': ['A A'] * 14 + ['B'] * 20 + ['C'] * 15 + ['D'] * 20,
                       'category': ['EC'] * 14 + ['DBT'] * 18 + ['EC'] * 17 +
                       ['DBT'] * 17 + ['EC'] * 3})
    table = word_dictionary(df)
    assert table.word.to_list() == ['C', 'B']
    assert table.iloc[1].share == pytest.approx(0.9)
    titles = pd.Series(['A', 'B', 'B C', 'D'])
    assert dictionary_predict(titles, table, 'ABS-MBS').tolist() == ['ABS-MBS','DBT','EC','ABS-MBS']


def test_review_budget_and_expected_counts():
    pred = np.array(['EC'] + ['DBT'] * 10)
    y = np.array(['DBT', 'EC', 'EC'] + ['DBT'] * 8)
    q = review(y, pred, np.arange(11))
    assert q.kontrole.eq(2).all()
    assert q.wykryte.to_numpy() == pytest.approx([6/11, 1.2, 2])
    assert (q.wykryte + q.poza_kolejka).eq(3).all()
    assert np.array_equal(review_order([1] * 11), review_order([1] * 11))
    only_ec = review(y, ['EC'] * 11, np.arange(11))
    assert only_ec.wykryte.iloc[1] == pytest.approx(18/11)


@pytest.mark.parametrize('label,n', [('walidacja',11086), ('test_2024',9565), ('test_2025',12324)])
def test_reconcile_published_tables(label, n):
    def get(file):
        return pd.read_csv(ROOT / 'results' / (file+'.csv'), index_col=[0,1]).loc[label]
    matrix = get('matrix')
    assert matrix.columns.tolist() == matrix.index.tolist()
    m = matrix.to_numpy()
    assert m.sum() == n
    correct = np.diag(m)
    stats = get('by_class')
    assert stats.index.tolist() == matrix.index.tolist()
    np.testing.assert_allclose(stats.precyzja, correct / m.sum(axis=0))
    np.testing.assert_allclose(stats.pelnosc, correct / m.sum(axis=1))
    f = 2 * correct / (m.sum(axis=0) + m.sum(axis=1))
    np.testing.assert_allclose(stats.f1, f)
    svm = get('metrics').loc['SVM']
    assert svm.macro_f1 == pytest.approx(f.mean())
    assert svm.trafnosc == pytest.approx(correct.sum() / n)
    q = get('review')
    assert q.kontrole.eq(n // 5).all()
    errors = n - correct.sum()
    np.testing.assert_allclose(q.wykryte + q.poza_kolejka, errors)
    np.testing.assert_allclose(q.udzial_wykrytych, q.wykryte / errors)
    assert q.wykryte.iloc[0] == pytest.approx((n // 5) * errors / n)


def test_missing_category_needs_a_usable_description():
    with duckdb.connect() as db:
        db.execute("""CREATE TEMP TABLE raw(issuer_cusip VARCHAR, issuer_title VARCHAR, asset_cat VARCHAR);
            INSERT INTO raw VALUES ('000001AA1', NULL, NULL), ('000002AA2', 'Unknown', ''),
                ('000003AA3','ABC plc',NULL), ('000004AA4',NULL,'DBT')""")
        _, audit = prepare_period(db, 2024)
        assert audit['brak_kategorii'] == 3
        assert audit['brak_kategorii_z_opisem'] == 1
        assert audit['brak_nazwy'] == 2


def test_review_order_ignores_reported_categories():
    from experiment import review_examples
    part = pd.DataFrame({'title': ['XYZ', 'FIGMA INC', 'ALEANNA INC'],
                         'category': ['EC', 'DBT', 'ABS-MBS']})
    pred = pd.DataFrame({'SVM': ['EC', 'EC', 'DBT']})
    gap = np.array([0.1, 0.4, 0.2])
    a = review_examples(part, pred, gap)
    b = review_examples(part.assign(category='DBT'), pred, gap)
    pd.testing.assert_frame_equal(a.drop(columns='category'), b.drop(columns='category'))
    assert a['rank'].tolist() == [2, 3]


def test_sec_uses_text_fields_and_correct_report_keys(tmp_path, monkeypatch):
    z = tmp_path / '2025q4_nport.zip'
    with ZipFile(z, 'w') as archive:
        archive.writestr('FUND_REPORTED_HOLDING.tsv',
                         'ACCESSION_NUMBER\tISSUER_CUSIP\tISSUER_TITLE\tASSET_CAT\n'
                         '0011\t001234567\t"XYZ" INC\tEC\n'
                         '0012\t001234568\t\t\n')
        archive.writestr('FUND_REPORTED_INFO.tsv',
                         'ACCESSION_NUMBER\tSERIES_ID\n0011\tS000000001\n0012\tS000000002\n')
    monkeypatch.setitem(HASHES, 2025, hashlib.sha256(z.read_bytes()).hexdigest())
    with duckdb.connect() as db:
        read_sec(db, tmp_path, 2025, with_funds=True)
        assert db.sql("""SELECT issuer_cusip, issuer_title, asset_cat, series_id
                         FROM raw JOIN funds USING(accession_number) ORDER BY 1""").fetchall() == [
            ('001234567', '"XYZ" INC', 'EC', 'S000000001'), ('001234568', None, None, 'S000000002')]
        read_sec(db, tmp_path, 2025)
        assert db.sql('SELECT * FROM raw ORDER BY 1').fetchall()[0] == ('001234567', '"XYZ" INC', 'EC')


def test_sec_rejects_missing_or_changed_input(tmp_path):
    with duckdb.connect() as db:
        with pytest.raises(FileNotFoundError, match='2024q4_nport.zip'):
            read_sec(db, tmp_path, 2024)
        (tmp_path / '2024q4_nport.zip').write_bytes(b'wrong input')
        with pytest.raises(ValueError, match='SHA-256'):
            read_sec(db, tmp_path, 2024)
