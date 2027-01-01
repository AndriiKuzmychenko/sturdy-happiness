"""Generowanie strony na GitHubie i plików offline z wyników czterech notatników."""
import base64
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

HEAD = """<!doctype html>
<html lang="pl"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Klasyfikacja instrumentów finansowych na podstawie nazw</title>
<style>
*{box-sizing:border-box} html{border-top:6px solid #185738}
body{max-width:850px;margin:2rem auto;padding:0 clamp(16px,4vw,36px) 3rem;
font:17px/1.63 system-ui,sans-serif;color:#202e27;overflow-wrap:anywhere}
h1,h2{line-height:1.2;color:#123e2c;letter-spacing:-.02em}
h1{font:700 clamp(1.72rem,4.6vw,2.5rem)/1.14 Georgia,serif;letter-spacing:-.02em;
text-wrap:balance;margin:1.55rem 0 .65rem}
h2,h3{text-wrap:balance}
:focus-visible{outline:3px solid #22735a;outline-offset:4px}
::selection{background:#c9ebd9;color:#123e2c}
a:hover,summary:hover{color:#07301e;text-decoration-thickness:2px}
html{scrollbar-color:#819f8a #eff4f1;scroll-padding-top:12px}
a{font-weight:550}
table,pre{font-variant-numeric:tabular-nums}
.toc{padding-left:0;list-style-position:inside;margin:1.35rem 0 1.7rem}
.toc li{border-bottom:1px solid #bbcec1;margin:0;padding:.58rem 0}
.toc li::marker{font-variant-numeric:tabular-nums;color:#446253}
.toc .single{float:right;font-size:.94rem}
.links{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;font-size:.97rem}
.links a{padding:.35rem 0}
section .links{margin-bottom:1.5rem}
section details{margin-top:1.5rem}
section summary{padding:.36rem 0}
section pre{margin:.5rem 0 1rem;border-radius:4px;scrollbar-color:#819f8a #eff4f1}
section details pre{background:#173c30;color:#f3fff8}
.output{overflow-x:auto;margin:1rem 0 1.5rem}
.output table{width:max-content;min-width:100%;max-width:100%;overflow-wrap:normal}
.output td,.output th{text-align:right}
.output th:first-child{text-align:left}
.output tbody th{color:#123e2c;background:#e6f0ea}
.output td{white-space:nowrap}
@media(max-width:570px){
 .toc .single{float:none;display:block;margin-left:1.3rem;padding:.27rem 0}
 .toc li{padding:.42rem 0}
 .links{gap:4px 18px}
 body{font-size:16px;margin-top:1rem}
}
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
@media print{section+section{break-before:page}pre{white-space:pre-wrap}
 .links,nav,header details,details:not([open]){display:none}
 .output table{width:100%}.output th,.output td{font-size:9pt;padding:3pt}}
article{margin:2rem 0;border-block:1px solid #bbcec1;padding:0 0 1.3rem}
article h2{margin-top:1.3rem}
article details{border-top:1px solid #d5e0d9;padding:.72rem 0}
article summary{color:#193c2a}article summary span{font-weight:400}
article summary small{display:block;color:#446253;font-weight:400;margin-left:1rem}
article details p{margin:.5rem 1rem 0}article details[open]{background:#f2f7f3}
@media print{article{display:none}}
</style>
<body>
"""

INTRO = """<header><h1>Klasyfikacja instrumentów finansowych na podstawie nazw</h1>
<p>Andrii Kuzmychenko, Podstawy sztucznej inteligencji, UEP</p>
<p>Czy z samej nazwy można rozpoznać rodzaj inwestycji? W teście z 2025 r. ukryto kategorie podane przez fundusze. Model wskazał tę samą kategorię co fundusz w 93,6% przypadków. Sprawdzono też, od których wpisów warto zacząć kontrolę.</p>
<p>Na tej stronie zebrano wszystkie cztery notatniki. Każdy można też otworzyć osobno z widocznym kodem. Obie wersje działają bez internetu.</p>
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
    """Odpowiedź funduszu jest ukryta do chwili rozwinięcia przykładu."""
    labels = {'EC': 'akcja', 'DBT': 'instrument dłużny', 'ABS-MBS': 'papier hipoteczny'}
    with (ROOT / 'results/examples.csv').open(encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    out = ['<article><h2>Trzy wpisy z kolejki</h2>',
           '<p>Model przyznaje punkty każdej z trzech kategorii. Wygrywa najwyżej oceniona. '
           'Im mniejsza różnica między dwiema najwyższymi ocenami, tym wcześniej wpis trafia '
           'do kontroli. Limit to 20% listy, czyli 2 464 z 12 324 wpisów.</p>'
           '<p>Aby zobaczyć kategorię z raportu funduszu, proszę rozwinąć wybrany wpis.</p>']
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
               '(71,5%). Przy losowaniu oczekiwano około 159. Sama rozbieżność nie dowodzi '
               'błędu funduszu. Analityk może sprawdzić kategorię w dokumentacji emisji.</p></article>')
    return ''.join(out)


LABELS = ['Analiza danych', 'Podział danych', 'Porównanie metod', 'Wyniki i kolejność kontroli']
PAGES = [Path(file).stem + '.html' for file in NOTEBOOKS]


def render_book(file, pictures):
    """Wspólna treść komórek dla widoku GitHub i przeglądarki offline."""
    book = nbformat.read(ROOT / file, as_version=4)
    nbformat.validate(book)
    html, md = [], []
    for cell in book.cells:
        if cell.cell_type == 'markdown':
            html.append(mistune.html(cell.source))
            md.append(cell.source)
            continue
        if cell.cell_type != 'code' or cell.execution_count is None:
            raise ValueError(f'Proszę sprawdzić wykonanie komórek w pliku {file}.')
        title = f'Kod w Pythonie ({cell.execution_count})'
        start = f'<details><summary>{title}</summary>'
        html.append(f'{start}<pre><code>{escape(cell.source)}</code></pre></details>')
        md.append(f'{start}\n\n~~~python\n{cell.source}\n~~~\n\n</details>')
        for obj in cell.outputs:
            if obj.output_type == 'error':
                raise ValueError(f'Błąd w {file}')
            data = obj.get('data', {})
            if 'image/png' in data:
                alt = CAPTIONS[len(pictures)]
                path = f'results/wykres-{len(pictures)+1}.png'
                pictures[path] = base64.b64decode(data['image/png'])
                html.append(f'<img alt="{alt}" src="data:image/png;base64,{data["image/png"]}">')
                md.append(f'![{alt}]({path})')
            elif '<table' in data.get('text/html', ''):
                # Tabela zachowuje zawartość z Jupytera i korzysta ze stylów strony.
                source = data['text/html']
                table = source[source.index('<table'):source.index('</table>')+8]
                table = table.replace(' border="1"', '').replace(' style="text-align: right;"', '')
                html.append(f'<div class="output" tabindex="0">{table}</div>')
                md.append(table)
            else:
                value = obj.get('text', data.get('text/plain', '')).rstrip()
                if value:
                    html.append('<pre>' + escape(value) + '</pre>')
                    md.append('~~~text\n' + value + '\n~~~')
    return '\n'.join(html), '\n\n'.join(md)


def pages():
    """Jedna strona na GitHubie, pełna analiza offline i osobne strony notatników."""
    pictures, files = {}, {}
    md = ['# Cztery notatniki projektu', '[Opis projektu](README.md) · [Raport PDF](prezentacja.pdf)',
          'Poniżej zebrano wszystkie obliczenia i wyniki. Kod można rozwinąć przy każdej komórce. '
          'W ostatniej kolumnie można otworzyć wybrany plik Jupyter osobno.',
          '| Etap | Pytanie | Osobny notatnik |\n|---|---|---|']
    questions = ['Jak powstaje jeden wpis na instrument?', 'Jak uniknąć zapamiętywania nazw?',
                 'Która metoda wygrywa na walidacji?', 'Co warto sprawdzić w pierwszej kolejności?']
    out = [HEAD, INTRO, '<nav id="spis" aria-label="Notatniki"><ol class="toc">']
    for i, label in enumerate(LABELS):
        md[-1] += f'\n| [{i+1}. {label}](#n{i+1}) | {questions[i]} | [{NOTEBOOKS[i]}]({NOTEBOOKS[i]}) |'
        out.append(f'<li><a href="#n{i+1}">{label}</a> '
                   f'<a class="single" href="{PAGES[i]}" aria-label="Otwórz osobno. {label}">Otwórz osobno</a></li>')
    out.extend(['</ol></nav>', *guide(), '</header>', demonstration()])
    for i, file in enumerate(NOTEBOOKS):
        html, markdown = render_book(file, pictures)
        md.extend([f'<a name="n{i+1}"></a>', markdown, '[Wróć do spisu](#cztery-notatniki-projektu)'])
        out.append(f'<section id="n{i+1}">{html}<div class="links"><a href="#spis">Spis notatników</a>'
                   f'<a href="{PAGES[i]}">Otwórz osobno z kodem</a></div></section>')
        title = escape(LABELS[i])
        head = HEAD.replace('<title>', f'<title>{i+1}. {title} | ')
        back = '<a href="analiza.html#spis">Wszystkie notatniki</a>'
        more = (f'<a href="{PAGES[i+1]}">Dalej · {LABELS[i+1]}</a>' if i+1 < len(PAGES)
                else '<a href="prezentacja.pdf">Raport PDF</a>')
        links = f'<nav class="links">{back}{more}</nav>'
        expanded = html.replace('<details>', '<details open>')
        files[PAGES[i]] = (head + links + '<section>' + expanded + '</section>' + links +
                           '</body></html>').encode()
    if len(pictures) != len(CAPTIONS):
        raise ValueError('Brak wymaganych wykresów')
    files['analiza.html'] = '\n'.join(out + ['</body></html>']).encode()
    lines = '\n\n'.join(md).splitlines()
    files['Notatniki.md'] = ('\n'.join(line.rstrip() for line in lines) + '\n').encode()
    files.update(pictures)
    return files


def package():
    generated = pages()
    for name, body in generated.items():
        if not name.endswith('.html'):
            (ROOT / name).write_bytes(body)
    path = ROOT / 'projekt.zip'
    with ZipFile(path, 'w') as archive:
        for name in FILES + list(generated):
            contents = generated[name] if name in generated else (ROOT / name).read_bytes()
            if name.endswith(('.md', '.py', '.ipynb', '.csv', '.txt')):
                contents = contents.replace(b'\r\n', b'\n')
            archive.writestr(ZipInfo(name), contents, compress_type=ZIP_DEFLATED)
    with ZipFile(path) as archive:
        assert archive.testzip() is None
        print(len(archive.namelist()), 'plików w', path.name)


if __name__ == '__main__':
    package()
