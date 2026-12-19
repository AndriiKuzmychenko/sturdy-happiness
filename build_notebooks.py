"""Zapisz cztery samodzielne notebooki wraz z wynikami kodu."""
import contextlib
import io
from pathlib import Path
import nbformat as nb
from threadpoolctl import threadpool_limits

start = """from experiment import *
data = pd.read_csv('sample.csv.gz')
train, valid, test = split(data)
"""
selection = """scores, predictions = compare(train, valid)
winner = max(scores, key=scores.get)
print('Wybór na podstawie walidacji:', winner)
"""
parts = [
('01_eda', 'Jakie nazwy otrzymuje analityk?',
 'Jednostką jest jeden kod CUSIP z jedną raportowaną kategorią. Oglądamy tylko trening.',
 start + """print(train.groupby('category').title.agg(['size','nunique']))
print(train.groupby('category').title.apply(lambda x: x.str.len().median()))
print(train.groupby('category').head(3)[['title','category']].to_string(index=False))
print('Różne nazwy:', train.title.nunique())
print('Nazwy w kilku klasach:', (train.groupby('title').category.nunique()>1).sum())""",
 'EC jest najmniejszą klasą. Zwykła trafność może ukryć błędy dla akcji. Różne emisje mogą mieć identyczne nazwy, więc sam tekst czasem nie wystarczy.'),
('02_split','Jak sprawdzić generalizację?',
 'prepare.py buduje próbę z Parquet. Pierwsze sześć znaków CUSIP grupuje powiązane emisje. Ten podział nie gwarantuje rozłączności całych grup kapitałowych.',
 start + """print('Próba:', len(data))
print('Trening, walidacja, test:', len(train),len(valid),len(test))
print('Wyłączone powtórzenia nazw:',len(data)-len(train)-len(valid)-len(test))
assert not data.isna().any().any()
import inspect
print(inspect.getsource(split))""",
 'Odrzucamy z późniejszych części nazwy widziane wcześniej. Test mierzy jakość dla nowych nazw w tym samym kwartale.'),
('03_validation','Która metoda rozpoznaje nowe nazwy?',
 'Reguły przypisują EC w razie braku wskazówki. Regresja modeluje względne szanse klas, liniowy SVM szuka granic z dużym marginesem. W obu przypadkach używamy ważenia klas i TF-IDF fragmentów słów długości 3–4 znaków.',
 start + selection + 'details(valid, predictions[winner])',
 'Wybieramy największy średni F1 z trzech klas. Wynik reguł zależy od słownika i klasy domyślnej.'),
('04_test','Czy wybrana metoda działa poza walidacją?',
 'Powtarzamy ustalony wybór. Porównujemy zamrożone konfiguracje na tym samym teście bez ponownego wyboru zwycięzcy.',
 start + selection + """print('Test')
test_scores, output = compare(train, test)
details(test, output[winner])""",
 'Wiersze macierzy to kategorie raportowane, kolumny to predykcje. Rozbieżność wskazuje przypadek do sprawdzenia. Nie dowodzi błędu w zgłoszeniu.')
]
for file,title,intro,code,end in parts:
    log = io.StringIO()
    with contextlib.redirect_stdout(log), threadpool_limits(limits=1):
        exec(code,{})
    print(file,log.getvalue())
    v = nb.v4
    cell = v.new_code_cell(code,execution_count=1,outputs=[v.new_output('stream',name='stdout',text=log.getvalue())])
    book = v.new_notebook(cells=[v.new_markdown_cell('# '+title+'\\n\\n'+intro),cell,v.new_markdown_cell(end)])
    nb.validate(book)
    nb.write(book,Path(file+'.ipynb'))

