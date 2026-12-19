"""Budowa próby z tabeli SEC. Uruchom z katalogu projektu."""
from pathlib import Path
import hashlib
import urllib.request
import duckdb

url = ('https://huggingface.co/datasets/trader298/sec-nport/resolve/'
       'a9ace4083d364415e6e558c3514d9e6aa3519519/'
       'FUND_REPORTED_HOLDING/year=2024/quarter=4/data.parquet')
path = Path('data/q4.parquet')
path.parent.mkdir(exist_ok=True)
if not path.exists():
    urllib.request.urlretrieve(url, path)
with path.open('rb') as f:
    digest = hashlib.file_digest(f, 'sha256').hexdigest()
if digest != 'f367ac8a2b3c00dc629faaa1709996ecfe9a4257ffcee3f117a19e11161224aa':
    raise ValueError('Niezgodna suma SHA-256 pliku Parquet')

# Jeden opis na kod. Wybór najczęstszego opisu, remisy alfabetycznie.
db = duckdb.connect()
db.execute("SET threads=4")
db.execute("""
create view raw as select * from 'data/q4.parquet';
create temp table clean as
select issuer_cusip as id, asset_cat as y,
 trim(regexp_replace(upper(issuer_title),'[^A-Z0-9]+',' ','g')) as title
from raw where regexp_full_match(issuer_cusip,'[A-Z0-9]{8}[0-9]')
and left(issuer_cusip,6) not in ('000000','999999');
create temp table labels as
select id,min(y) as y,count(distinct y) as n from clean group by id;
create temp table sample as
select id, title, labels.y as category
from clean join labels using(id)
where n=1 and labels.y in ('EC','DBT','ABS-MBS')
and length(title)>=3 and title not in ('NONE','UNKNOWN','NOT AVAILABLE')
group by id,title,labels.y
qualify row_number() over(partition by id order by count(*) desc,title)=1;
""")
for query in ['from raw','from clean','from labels','from labels where n>1','from sample']:
    print(query,db.execute('select count(*) '+query).fetchone()[0])
# Losowanie deterministyczne na poziomie prefiksu, bez użycia etykiety.
db.execute("""
copy (select md5(left(id,6)) as grp, title, category
from sample where left(md5(left(id,6)),1) in ('0','1','2','3')
order by id) to 'sample.csv.gz' (header,compression gzip)
""")

