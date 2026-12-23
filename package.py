"""Przygotowanie wersji HTML i archiwum ZIP do złożenia na platformie Moodle."""
import csv
from html import escape
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

import mistune
import nbformat

from build_notebooks import NOTEBOOKS

ROOT = Path(__file__).resolve().parent
FILES = NOTEBOOKS + [
    'README.md', 'PROTOKOL.md', 'requirements.txt', 'sample.csv.gz', 'external.csv.gz',
    'experiment.py', 'prepare.py', 'test_project.py', 'build_notebooks.py', 'build_pdf.py',
    'package.py', 'prezentacja.pdf', 'szablon/naglowek.jpg', 'szablon/okladka.jpg', 'results/audit.csv', 'results/metrics.csv',
    'results/examples.csv', 'results/matrix.csv', 'results/by_class.csv', 'results/review.csv',
]

HEADER = """<!doctype html>
<html lang="pl"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Klasyfikacja instrumentów finansowych na podstawie nazw</title>
<style>
*{box-sizing:border-box} html{border-top:6px solid #185738}
body{max-width:925px;margin:2.6rem auto;padding:0 5% 3rem;
font:17px/1.63 system-ui,sans-serif;color:#202e27;overflow-wrap:anywhere}
h1,h2{line-height:1.2;color:#123e2c;letter-spacing:-.02em}
h1{margin-top:2rem;font-size:clamp(1.7rem,4vw,2.25rem)}
h2{margin-top:2.2rem;font-size:1.35rem}
a,summary{color:#125938;text-underline-offset:.19em}
nav,li{margin-block:.5em}summary{cursor:pointer;font-weight:600}
pre{overflow:auto;background:#f2f6f3;padding:1em;font-size:14px;line-height:1.5}
img{display:block;max-width:100%;height:auto;margin:1.4rem auto}
section{border-top:1px solid #bbcec1;margin-top:3rem;padding-top:.7rem}
header>p:first-of-type{color:#445a4e}
header details{margin:1rem 0}
table{width:100%;border-collapse:collapse;font-size:.94rem;line-height:1.45}
th,td{text-align:left;vertical-align:top;padding:.65rem;border-bottom:1px solid #c6d6cc}
th{background:#174f2b;color:white}tr:nth-child(even){background:#f3f6f4}
header td code{white-space:nowrap}
@media(max-width:720px){
 th,td{font-size:.92rem;padding:.45rem}
 header details:first-of-type table,header details:first-of-type tbody{display:block}
 header details:first-of-type thead{position:absolute;width:1px;height:1px;overflow:hidden}
 header details:first-of-type tr{display:block;border-bottom:1px solid #bbcec1;padding-block:.5rem}
 header details:first-of-type td{display:block;border:none;padding:.25rem .4rem}
 header details:first-of-type td::before{font-weight:600;color:#174f2b}
 header details:first-of-type td:nth-child(1)::before{content:"Pole w raporcie  "}
 header details:first-of-type td:nth-child(2)::before{content:"Przykład  "}
 header details:first-of-type td:nth-child(3)::before{content:"W pliku projektu  "}
 header details:last-of-type td:first-child{width:7rem}
}
@media print{section{break-before:page}pre{white-space:pre-wrap} details{display:none}}
article{margin:2rem 0;border-block:1px solid #bbcec1;padding:0 0 1.3rem}
article h2{margin-top:1.3rem}
article details{border-top:1px solid #d5e0d9;padding:.72rem 0}
article summary{color:#193c2a}article summary span{font-weight:400}
article summary small{display:block;color:#446253;font-weight:400;margin-left:1rem}
article details p{margin:.5rem 1rem 0}article details[open]{background:#f2f7f3}
@media print{article{display:none}}
</style>
<body><header><h1>Klasyfikacja instrumentów finansowych na podstawie nazw</h1>
<p>Andrii Kuzmychenko, Podstawy sztucznej inteligencji, UEP</p>
<p><strong>Które propozycje modelu analityk powinien sprawdzić najpierw?</strong> Jeśli kod pozwala odnaleźć kategorię w wiarygodnej kartotece, wystarczy ją pobrać. W badaniu zasymulowano sytuację, w której pozostała tylko nazwa.</p>
<p>Ukryto znane odpowiedzi funduszy. Model zaproponował kategorię dla każdego wpisu i ustalił kolejność kontroli. Pierwszeństwo miały nazwy, przy których dwie najwyższe oceny były zbliżone.</p>
<p>Wyniki i wykresy można przeglądać bez połączenia z internetem. Aby sprawdzić sposób wykonania obliczeń, proszę rozwinąć odpowiednią sekcję „Kod”.</p>
"""

# Opisy w kolejności wykresów w notatnikach.
CAPTIONS = ['Udział trzech klas w zbiorze uczącym', 'Macro F1 metod na walidacji',
            'Udział wykrytych rozbieżności a udział kontroli', 'Precyzja i pełność wykrywania rozbieżności']


def guide():
    """Te same definicje w instrukcji na GitHubie i w analizie bez internetu."""
    readme = (ROOT / 'README.md').read_text(encoding='utf-8')
    render = mistune.create_markdown(plugins=['table'])
    headings = ('Pola w plikach', 'Słownik skrótów')
    for heading in headings:
        body = readme.split('## ' + heading + '\n', 1)[1].split('\n## ', 1)[0]
        yield f'<details><summary>{heading}</summary>{render(body)}</details>'


def demonstration():
    """Trzy przypadki z testu. Ujawnienie odpowiedzi zmienia tylko widok."""
    labels = {'EC': 'akcja', 'DBT': 'instrument dłużny', 'ABS-MBS': 'papier hipoteczny'}
    with (ROOT / 'results/examples.csv').open(encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    out = ['<article><h2>Trzy wpisy z kolejki</h2>',
           '<p>Limit wynosi 2 464 z 12 324 wpisów. Im mniejsza różnica ocen, tym wcześniej '
           'wypada kontrola. Aby zobaczyć odpowiedź funduszu, proszę rozwinąć wybrany wpis.</p>']
    for row in rows:
        rank = int(row['rank'])
        status = 'w limicie' if rank <= 2464 else 'poza limitem'
        gap = f"{float(row['gap']):.3f}".replace('.', ',')
        match = row['category'] == row['model']
        result = ('Zgodność. Sprawdzenie tej pozycji również zajmuje czas.' if match else
                  'Rozbieżność. Wpis trafiłby do analityka.' if rank <= 2464 else
                  'Rozbieżność. Ten wpis pozostałby poza kontrolą.')
        out.append(f'<details><summary>{rank}. {escape(row["title"])} '
                   f'<span>({status})</span><small>Propozycja modelu — {labels[row["model"]]}. '
                   f'Różnica ocen — {gap} pkt.</small></summary>'
                   f'<p><strong>W raporcie funduszu — {labels[row["category"]]}.</strong> '
                   f'{result}</p></details>')
    out.append('<p><strong>W całym teście</strong> do kontroli trafiło 568 z 794 rozbieżności '
               '(71,5%). Przy losowaniu oczekiwano około 159. Różnica zdań z modelem nie dowodzi '
               'błędu funduszu. Potrzebna jest niezależna weryfikacja.</p></article>')
    return ''.join(out)


def offline():
    labels = ['Analiza eksploracyjna danych', 'Podział prób', 'Walidacja', 'Wyniki i kolejność kontroli']
    out = [HEADER, *guide(), '<nav><ol>'] + [f'<li><a href="#n{i}">{s}</a></li>' for i, s in enumerate(labels, 1)]
    out.append('</ol></nav></header>')
    out.append(demonstration())
    captions = iter(CAPTIONS)
    for n, file in enumerate(NOTEBOOKS, 1):
        book = nbformat.read(ROOT / file, as_version=4)
        nbformat.validate(book)
        out.append(f'<section id="n{n}">')
        for cell in book.cells:
            if cell.cell_type == 'markdown':
                out.append(mistune.html(cell.source))
                continue
            if cell.execution_count is None:
                raise ValueError(f'Brak wyników w pliku {file}. Proszę najpierw uruchomić build_notebooks.py.')
            out.append('<details><summary>Kod</summary><pre>' + escape(cell.source) + '</pre></details>')
            for obj in cell.outputs:
                if obj.output_type == 'error':
                    raise ValueError(f'Błąd w {file}')
                data = obj.get('data', {})
                if 'image/png' in data:
                    out.append(f'<img alt="{next(captions)}" src="data:image/png;base64,{data["image/png"]}">')
                else:
                    content = obj.get('text', data.get('text/plain', ''))
                    out.append('<pre>' + escape(content) + '</pre>')
        out.append('</section>')
    if list(captions):
        raise ValueError('Brak wymaganych wykresów')
    return '\n'.join(out + ['</body></html>']).encode('utf-8')


def package():
    html = offline()
    path = ROOT / 'projekt.zip'
    with ZipFile(path, 'w') as archive:
        for name in FILES + ['analiza.html']:
            contents = html if name == 'analiza.html' else (ROOT / name).read_bytes()
            if name.endswith(('.md', '.py', '.ipynb', '.csv', '.txt')):
                contents = contents.replace(b'\r\n', b'\n')
            archive.writestr(ZipInfo(name), contents, compress_type=ZIP_DEFLATED)
    with ZipFile(path) as archive:
        assert archive.testzip() is None
        print(len(archive.namelist()), 'plików w', path.name)


if __name__ == '__main__':
    package()
