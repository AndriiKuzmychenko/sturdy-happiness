"""Zapisz wersję czterech notebooków do czytania offline oraz paczkę na Moodle."""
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
    'package.py', 'prezentacja.pdf', 'results/audit.csv', 'results/metrics.csv',
    'results/matrix.csv', 'results/by_class.csv', 'results/review.csv',
]

HEADER = """<!doctype html>
<html lang="pl"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Klasyfikacja instrumentów finansowych</title>
<style>
*{box-sizing:border-box} body{max-width:920px;margin:3rem auto;padding:0 5%;
font:17px/1.6 system-ui,sans-serif;color:#142f48} h1,h2{line-height:1.24}
h1{margin-top:2.5rem} h2{margin-top:2rem;font-size:1.36rem}
a,summary{color:#00695d} summary{cursor:pointer;font-weight:600}
pre{overflow:auto;background:#f2f5f7;padding:1em;font-size:14px;line-height:1.5}
img{max-width:100%;height:auto} section{border-top:1px solid #c5d0da;margin-top:3rem}
@media print{section{break-before:page}pre{white-space:pre-wrap} details{display:none}}
</style>
<body><header><h1>Klasyfikacja instrumentów finansowych</h1>
<p>Andrii Kuzmychenko, Podstawy sztucznej inteligencji, UEP</p>
<p>Wykresy i wyniki są zapisane w tym pliku. Kliknij „Kod”, aby rozwinąć obliczenia.</p>
<nav><ol>"""

# Opisy w kolejności wykresów w notebookach.
CAPTIONS = ['Udział trzech klas w treningu', 'Macro F1 metod na walidacji',
            'Udział wykrytych rozbieżności a udział kontroli', 'Precyzja i pełność kolejki SVM']


def offline():
    labels = ['Dane i EDA', 'Podział prób', 'Walidacja', 'Testy i kolejka kontroli']
    out = [HEADER] + [f'<li><a href="#n{i}">{s}</a></li>' for i, s in enumerate(labels, 1)]
    out.append('</ol></nav></header>')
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
                raise ValueError(f'Najpierw wykonaj {file}')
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
        raise ValueError('Brakuje wykresów')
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
