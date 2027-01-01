"""Raport w formacie 4:3 według szablonu UEP z zajęć z podstaw sztucznej inteligencji."""
import re
from importlib.metadata import distribution
from pathlib import Path

import pandas as pd
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont

from experiment import read_sample, split, check_disjoint

base = Path(__file__).resolve().parent
for key, weight in [('A', 'Regular'), ('B', 'Bold')]:
    font = distribution('font-roboto').locate_file(f'font_roboto/files/Roboto-{weight}.ttf')
    fm.registerFont(TTFont(key, str(font)))

# ImageReader uniezależnia identyfikatory grafik od lokalizacji projektu.
cover = ImageReader(str(base / 'szablon/okladka.jpg'))
header = ImageReader(str(base / 'szablon/naglowek.jpg'))
pdf = Canvas(str(base / 'prezentacja.pdf'), pagesize=(720, 540), invariant=True)
pdf.setAuthor('Andrii Kuzmychenko')
pdf.setTitle('Klasyfikacja instrumentów finansowych na podstawie nazw')
source = 'https://www.sec.gov/files/nport_readme.pdf#page=18'
archives = 'https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets'
definitions = 'https://scikit-learn.org/stable/modules/model_evaluation.html#classification-metrics'
sample = read_sample('sample.csv.gz')
train, valid, test = split(sample)
external = read_sample('external.csv.gz')
check_disjoint(sample, external)
metrics = pd.read_csv(base / 'results/metrics.csv', index_col=[0, 1])
cm = pd.read_csv(base / 'results/matrix.csv', index_col=[0, 1]).loc['test_2025']
review = pd.read_csv(base / 'results/review.csv', index_col=[0, 1]).loc['test_2025']
audit = pd.read_csv(base / 'results/audit.csv', index_col='rok')
correct = int(cm.values.trace())
errors = len(external) - correct
limit = len(external) // 5
found = int(review.loc['Mała różnica SVM', 'wykryte'])

# Przed złożeniem raportu kod sprawdza, czy tekst pasuje do tabel wynikowych.
assert [len(x) for x in (train, valid, test, external)] == [48351, 11086, 9565, 12324]
assert train.title.nunique() == 25305 and train.category.eq('EC').sum() == 3137
assert audit.pozycje.sum() == 10185547 and audit.brak_kategorii_z_opisem.sum() == 0
assert audit.brak_kategorii.sum() == 448
assert audit.loc[2025, 'kwalifikacja'] == 320550 and audit.loc[2025, 'próba'] == len(external)
assert round(100 * len(external) / audit.loc[2025, 'kwalifikacja'], 1) == 3.8
assert round(100 * found / limit, 1) == 23.1 and round(100 * found / errors, 1) == 71.5
assert round(review.loc['Losowo', 'wykryte']) == 159 and round(review.loc['Najpierw EC', 'wykryte']) == 287
assert list(review.kontrole) == [limit] * 3 and found == 568
assert (correct, errors, errors - found) == (11530, 794, 226)
assert cm.loc['EC', 'EC'] == 1183 and cm.EC.sum() == 1416 and cm.loc['EC'].sum() == 1364
assert external[external.title.isin(['FIGMA INC', 'ALEANNA INC'])].category.tolist() == ['EC', 'EC']

ink, green, grey = '#15221B', '#174F2B', '#40584D'
light, faded, rule = '#E5F0E7', '#F3F6F4', '#BFCEC2'
L, R = 43, 677
width = fm.stringWidth


def num(n):
    return f'{n:,.0f}'.replace(',', ' ')


def dec(v, digits=4):
    return f'{v:.{digits}f}'.replace('.', ',')


def text(x, y, value, size=17, font='A', color=ink, align='left', limit=634):
    """Współrzędne liczone od górnej krawędzi. Wartość y wyznacza linię bazową."""
    value = str(value)
    w = width(value, font, size)
    x -= {'left': 0, 'right': w, 'center': w/2}[align]
    if x < L-1 or x+w > R+1 or y > 525 or w > limit+.1:
        raise ValueError((pdf.getPageNumber(), value, x, w, limit))
    pdf.setFillColor(color)
    pdf.setFont(font, size)
    pdf.drawString(x, 540-y, value)


def wrap(value, size, font, cap):
    # Liczby z grupami tysięcy i krótkie przyimki pozostają w jednym wierszu.
    value = re.sub(r'(?<=\d) (?=\d{3}\b)', '\xa0', value)
    value = re.sub(r'\b([aiouwzAIoUWZ]) ', r'\1'+'\xa0', value)
    lines = []
    line = ''
    for token in value.split(' '):
        candidate = (line+' '+token).strip()
        if line and width(candidate,font,size) > cap:
            lines.append(line)
            line = token
        else:
            line = candidate
    lines.append(line)
    return lines


def para(x,y,value,cap=634,size=17,font='A',color=ink,lines=3,leading=None):
    rows = wrap(value,size,font,cap)
    if len(rows)>lines:
        raise ValueError((pdf.getPageNumber(),rows))
    for k,s in enumerate(rows):
        text(x, y+k*(leading or size*1.27), s, size, font, color, limit=cap)


def bar(x, top, w, h, color):
    pdf.setFillColor(color)
    pdf.rect(x,540-top-h,w,h,stroke=0,fill=1)


def page(title, subtitle, size=32):
    i = pdf.getPageNumber()
    pdf.bookmarkPage(str(i))
    pdf.addOutlineEntry(subtitle, str(i))
    # Położenie i rozmiar grafiki ze wzorca UEP, w punktach PowerPoint.
    pdf.drawImage(header,8.5,540-85.25,711.5,76.125)
    text(362.8,73,title,size,'A','#111111','center',453)
    text(L,131,subtitle,22,'B',green)


def point(top, title, body, x=230):
    text(L, top, title, 17, 'B', green, limit=x-L-9)
    para(x, top, body, R-x, size=17, lines=4)


def table(headers, rows, xpos, top, dy, highlight=None, left=(0,)):
    """Pozycje określają lewy brzeg kolumn opisowych i prawy brzeg liczbowych."""
    for i, row in enumerate([headers] + rows):
        y = top + dy*i
        accent = i == highlight
        bg = green if not i else light if accent else faded if i % 2 else '#FFFFFF'
        bar(L, y, R-L, dy, bg)
        font = 'B' if accent or not i else 'A'
        color = '#FFFFFF' if not i else green if accent else ink
        size = 14.5 if not i else 16
        end = L
        for j, value in enumerate(row):
            w = width(value, font, size)
            x = xpos[j] if j in left else xpos[j]-w
            if x-end < 8:
                raise ValueError(('Zbyt wąska kolumna', pdf.getPageNumber(), value, x-end))
            text(x, y+dy/2+size*.35, value, size, font, color)
            end = x+w
        bar(L, y+dy, R-L, .5, rule)


def bars(values, maximum, top=220, step=57, start=267, end=568):
    for i,(name, val, desc, color) in enumerate(values):
        y = top+i*step
        text(L,y,name,16,'B',ink,limit=start-L-6)
        w = (end-start)*val/maximum
        bar(start,y-15,w,19,color)
        text(start+w+10,y,desc,16,'B',color)


def link(x,y,label,url):
    text(x,y,label,15.5,'B',green)
    w=width(label,'B',15.5)
    bar(x,y+3,w,.65,green)
    pdf.linkURL(url,(x,540-y-5,x+w,540-y+16),relative=0,thickness=0)


# 1. Dane autora i zakres pracy na stronie tytułowej.
pdf.drawImage(cover, 0, 301, 720, 239)
text(360, 268, 'Podstawy sztucznej inteligencji', 19, 'A', green, 'center')
text(360, 320, 'Klasyfikacja instrumentów', 34, 'B', ink, 'center')
text(360, 360, 'finansowych na podstawie nazw', 34, 'B', ink, 'center')
text(360, 409, 'Andrii Kuzmychenko', 21, 'B', green, 'center')
text(360, 448, 'Projekt indywidualny. Temat i cel badania wybrano samodzielnie.', 15, 'A', grey, 'center')
text(360, 470, 'Kod, obliczenia, analizę i raport przygotowano z pomocą narzędzia Codex.', 15, 'A', grey, 'center')
pdf.showPage()

# 2. Kolejność kontroli ustalono przed porównaniem z kategoriami.
page('Cel badania', 'Kiedy analitykowi przyda się podpowiedź modelu?')
para(L, 174, 'Analityk zna nazwę inwestycji, ale nie odnalazł jej w rejestrze po kodzie. Jak często model odgadnie kategorię z samej nazwy? Które odpowiedzi warto sprawdzić w pierwszej kolejności?', lines=3)
para(L, 259, 'Żaden z 448 wpisów bez kategorii nie miał użytecznej nazwy. Dlatego w symulacji ukryto znane kategorie i porównano je z odpowiedziami modelu.', lines=2)
examples = pd.read_csv(base / 'results/examples.csv').sort_values('rank')
assert examples['rank'].tolist() == [113, 543, 3547]
labels = {'DBT': 'Dług', 'EC': 'Akcja', 'ABS-MBS': 'Papier hipoteczny'}
table(['Miejsce', 'Nazwa', 'Różnica', 'Model', 'Fundusz'],
      [[num(r.rank), r.title, dec(r.gap, 3), labels[r.model], labels[r.category]]
       for r in examples.itertuples()],
      [55, 123, 365, 439, 584], top=305, dy=32, left=(0, 1, 2, 3, 4))
para(L, 467, 'Im mniejsza różnica między dwiema najwyższymi ocenami modelu, tym wcześniejsze miejsce w kolejce. Limit kontroli wyniósł 20% wpisów.', font='B', color=green, lines=2)
pdf.showPage()

# 3. Pola i źródło danych.
page('Dane z raportów', 'Jak z wielu zapisów powstaje jeden wiersz?')
para(L, 175, 'Fundusze wykazują inwestycje w formularzach N-PORT. Amerykański urząd nadzorujący rynek papierów wartościowych (SEC) publikuje te dane. Z dwóch archiwów odczytano 10 185 547 pozycji.', lines=3)
link(L, 256, 'Opis pól w formularzu', source)
link(260, 256, 'Archiwa SEC z danymi N-PORT', archives)
link(525, 256, 'Wszystkie notatniki',
     'https://github.com/AndriiKuzmychenko/sturdy-happiness/blob/main/Notatniki.md')
table(['Pole w raporcie', 'Przykład', 'Rola w badaniu'],
      [['ISSUER_CUSIP', '316841105', 'Kod do łączenia wpisów o tej emisji'],
       ['ISSUER_TITLE', 'Figma Inc', 'Nazwa przekazana modelowi'],
       ['ASSET_CAT', 'EC', 'Kategoria z raportu (tu akcja zwykła)']],
      [55, 217, 363], top=287, dy=35, highlight=2, left=(0, 1, 2))
para(L, 465, 'Dla tego kodu zebrano 169 wpisów i 11 wersji nazwy. Po ujednoliceniu pisowni zachowano jeden wpis z najczęstszą nazwą, FIGMA INC.', lines=2)
pdf.showPage()

# 4. Analiza danych i rozdzielenie prób.
page('Podział danych', 'Jak ograniczono zapamiętywanie nazw?')
para(L, 171, 'W zbiorze uczącym na 48 351 instrumentów przypadało 25 305 różnych nazw. Między zbiorami nie powtarzały się ani ujednolicone nazwy, ani grupy instrumentów o tych samych pierwszych sześciu znakach kodu.', lines=3)
categories = [('Akcje zwykłe', 'EC'), ('Instrumenty dłużne', 'DBT'),
              ('Papiery hipoteczne', 'ABS-MBS')]
parts = [train, valid, test, external]
rows = [[label] + [num(d.category.eq(key).sum()) for d in parts] for label, key in categories]
rows.append(['Razem'] + [num(len(d)) for d in parts])
table(['Rodzaj inwestycji', 'Nauka 2024', 'Walidacja 2024', 'Test 2024', 'Test 2025'],
      rows, [55, 318, 452, 555, 665], top=240, dy=33, highlight=4)
para(L, 436, 'Pominięto kody o sprzecznych kategoriach. Po wstępnym wyborze w 2025 r. zostało 320 550 instrumentów. Tylko 3,8% miało nazwę i grupę kodów, które nie wystąpiły w wydaniu z IV kwartału 2024 r.', lines=3)
pdf.showPage()

# 5. Metody i przebieg eksperymentu.
page('Porównane metody', 'Czego modele uczą się z nazw?')
para(L, 176, 'Modele porównano z trzema prostymi metodami. Pierwsza zawsze wskazywała dług. Druga szukała słów wybranych ręcznie. Trzecia używała słownika słów typowych dla danej klasy w zbiorze uczącym.', lines=3)
para(L, 266, 'Oba modele uczyły się na fragmentach słów o długości trzech lub czterech znaków. W nazwie ALEANNA są to np. ALE i LEAN. Fragmenty spotykane w wielu nazwach otrzymały niższą wagę.', lines=3)
point(357, 'Regresja logistyczna', 'Na podstawie fragmentów nazwy model szacuje prawdopodobieństwo każdej kategorii i wybiera tę najbardziej prawdopodobną.')
point(440, 'Liniowy SVM', 'Maszyna wektorów nośnych wyznacza liniową granicę między każdą klasą a pozostałymi. Wygrywa najwyższa z trzech ocen. Oceny są podane w punktach.')
pdf.showPage()

# 6. Miary z konkretnymi mianownikami.
page('Ocena jakości', 'Dlaczego sam odsetek trafień nie wystarcza?', 31)
para(L, 174, 'Akcje stanowiły tylko 6,5% zbioru uczącego. Nawet przy wysokiej trafności, czyli dużym odsetku odpowiedzi zgodnych z raportem, model może pomijać wiele akcji.', lines=3)
link(L, 237, 'Definicje miar w dokumentacji scikit-learn', definitions)
text(L, 293, 'Jak SVM rozpoznawał akcje w teście z 2025 r.?', 18, 'B', green)
point(334, 'Precyzja 83,5%', 'Spośród 1 416 wskazań modelu „akcja” w 1 183 przypadkach fundusz podał tę samą kategorię.', x=202)
point(398, 'Pełność 86,7%', 'Fundusze zgłosiły 1 364 akcje. Model rozpoznał 1 183 z nich.', x=202)
point(453, 'Macro F1', 'F1 to średnia harmoniczna precyzji i pełności. O wyborze modelu decydowała średnia F1 z trzech kategorii. Każda miała taką samą wagę.', x=202)
pdf.showPage()

# 7. Walidacja i dwa testy.
page('Wyniki', 'Na podstawie walidacji wybrano liniowy SVM')
para(L, 175, 'Walidacja służyła do wyboru metody z najwyższym Macro F1. Wyniki testu z 2024 r. były znane z wcześniejszej analizy. Na nowych danych z 2025 r. oceniono modele bez zmiany ustawień.', lines=3)
methods = [('Najczęstsza kategoria', 'Większość'), ('Reguły ręczne', 'Reguły'),
           ('Słownik', 'Słownik'), ('Regresja logistyczna', 'Regresja'), ('Liniowy SVM', 'SVM')]
scores = [[label] + [dec(metrics.loc[(p, key), 'macro_f1'])
          for p in ['walidacja', 'test_2024', 'test_2025']] for label, key in methods]
table(['Metoda i wynik Macro F1', 'Walidacja 2024', 'Test 2024', 'Test 2025'],
      scores, [55, 403, 536, 665], top=247, dy=31, highlight=5)
para(L, 471, 'W teście z 2025 r. SVM uzyskał nieco wyższy wynik niż regresja. Z raportem zgadzało się 11 530 z 12 324 odpowiedzi SVM (93,6%).', lines=2)
pdf.showPage()

# 8. Interpretacja przy jednakowej liczbie kontroli.
page('Rekomendacja', 'Które wpisy warto sprawdzić najpierw?')
para(L, 172, 'Najpierw warto sprawdzić wpisy, dla których SVM ocenił dwie kategorie podobnie. Dla ALEANNA INC dług uzyskał 0,136 pkt, a akcja 0,058 pkt. Różnica 0,078 pkt dała tej nazwie 113. miejsce.', lines=3)
text(L, 263, 'Rozbieżności wśród 2 464 wybranych wpisów z 2025 r.', 18, 'B', green)
bars([('Losowanie', review.loc['Losowo', 'wykryte'], 'średnio 159', grey),
      ('Najpierw wskazania „akcja”', review.loc['Najpierw EC', 'wykryte'], 'średnio 287', grey),
      ('Najmniejsza różnica ocen', found, num(found), green)],
     maximum=600, top=307, step=42, start=266, end=571)
para(L, 438, 'Kontrola objęła 568 z 794 rozbieżności (71,5%). Poza limitem zostało 226.', font='B', color=green, lines=2)
para(L, 474, 'W 23,1% sprawdzonych wpisów model i fundusz wskazali różne kategorie. Sama rozbieżność nie dowodzi błędu funduszu. W pilotażu można porównać czas pracy analityka z modelem i bez niego.', lines=3)
pdf.showPage()
pdf.save()
