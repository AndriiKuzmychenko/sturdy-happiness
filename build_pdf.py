"""Odśwież prezentację po wykonaniu eksperymentu. Treść dotyczy dołączonych prób."""
from pathlib import Path
import math
import pandas as pd
import matplotlib
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont

base = Path(__file__).resolve().parent
fonts = Path(matplotlib.get_data_path()) / 'fonts/ttf'
for font, suffix in [('A', ''), ('B', '-Bold')]:
    fm.registerFont(TTFont(font, str(fonts / f'DejaVuSans{suffix}.ttf')))

pdf = Canvas(str(base / 'prezentacja.pdf'), pagesize=(1080, 608), invariant=True)
pdf.setAuthor('Andrii Kuzmychenko')
pdf.setTitle('Klasyfikacja instrumentów finansowych na podstawie nazw')
navy, teal, rust = '#122E49', '#006F64', '#AA4521'
grey, muted, line = '#354E62', '#4D6475', '#CAD6DE'
white = '#FFFFFF'
L, R = 56, 1024
repo = 'https://github.com/AndriiKuzmychenko/sturdy-happiness'
raw = pd.read_csv(base / 'results/audit.csv', index_col=0)
train_all = pd.read_csv(base / 'sample.csv.gz', keep_default_na=False)
train = train_all[train_all.grp.str[1].isin(list('0123456789'))]
counts = train.category.value_counts()
metrics = pd.read_csv(base / 'results/metrics.csv', index_col=[0,1])
by_class = pd.read_csv(base / 'results/by_class.csv', index_col=[0,1])
cm = pd.read_csv(base / 'results/matrix.csv', index_col=[0,1]).loc['test_2025']
review = pd.read_csv(base / 'results/review.csv', index_col=[0,1]).loc['test_2025']
# Przerwij, jeśli zmieniono dane. Komentarze do liczb wymagają wtedy nowej interpretacji.
assert len(train) == 48351 and cm.values.sum() == 12324
assert cm.loc['DBT','EC'] == 207 and cm.EC.sum() == 1416
assert review.wykryte.iloc[-1] == 568 and cm.values.trace() == 11530
assert math.isclose(metrics.loc[('test_2025','SVM'), 'macro_f1'], .9128, abs_tol=.00005)


def num(n):
    return f'{n:,.0f}'.replace(',', ' ')


def dec(v, digits=4):
    return f'{v:.{digits}f}'.replace('.', ',')


def pct(v):
    return dec(v*100, 1) + '%'


def text(x, y, value, size=20, font='A', color=navy, right=False, width=None):
    value = str(value)
    w = fm.stringWidth(value, font, size)
    if right:
        x -= w
    if x < L-1 or x+w > R+1 or y < 15 or y+size > 600 or (width and w>width):
        raise ValueError((pdf.getPageNumber(), value, x, w, width))
    pdf.setFillColor(color)
    pdf.setFont(font, size)
    pdf.drawString(x, y, value)


def para(x, y, value, width, size=19, font='A', color=grey, maxlines=3):
    lines = simpleSplit(value, font, size, width)
    if len(lines)>maxlines:
        raise ValueError((pdf.getPageNumber(), lines))
    for k, s in enumerate(lines):
        text(x, y-k*size*1.38, s, size, font, color, width=width)


def rule(y, start=L, end=R):
    pdf.setStrokeColor(line)
    pdf.setLineWidth(.9)
    pdf.line(start, y, end, y)


def page(title, intro):
    pdf.bookmarkPage(str(pdf.getPageNumber()))
    pdf.addOutlineEntry(title, str(pdf.getPageNumber()))
    text(L, 521, title, 32, 'B')
    para(L, 475, intro, R-L, 19, maxlines=2)


def finish(source):
    rule(49)
    text(L, 24, source, 11, 'A', muted)
    text(R, 24, str(pdf.getPageNumber()), 12, 'B', navy, True)
    pdf.showPage()


def item(y, label, explanation):
    text(L,y,label,20,'B',teal,width=292)
    para(366,y,explanation,R-366,19,maxlines=3)


def note(value):
    para(L,121,value,R-L,19,'B',navy,2)


def table(headers, rows, xpos, top=392, dy=48, highlight=None):
    for i, row in enumerate([headers]+rows):
        y = top-i*dy
        accent = (i == highlight)
        color = teal if accent else (muted if not i else navy)
        for j, s in enumerate(row):
            text(xpos[j], y, s, 16 if not i else 20,
                 'B' if accent or not i else 'A',color,j>0)
        rule(y-14)


def bars(values, maximum, top=373, dy=78, start=319, end=898):
    for i,(name, val, desc, color) in enumerate(values):
        y = top-i*dy
        text(L,y,name,19,'B',color,width=start-L-10)
        width = (end-start)*val/maximum
        pdf.setFillColor(color)
        pdf.rect(start,y-4,width,23,stroke=0,fill=1)
        text(start+width+13,y,desc,18,'B',color)


def link(x,y,label,url):
    text(x, y, label, 17, 'B', teal)
    w = fm.stringWidth(label,'B',17)
    pdf.linkURL(url,(x,y-4,x+w,y+20),relative=0,thickness=0)


# Okładka
pdf.setFillColor(navy)
pdf.rect(0,0,1080,608,fill=1,stroke=0)
text(L,535,'Uniwersytet Ekonomiczny w Poznaniu',19,'A',white)
text(L,501,'Podstawy sztucznej inteligencji',19,'A','#A9DED1')
text(L,363,'Klasyfikacja instrumentów',50,'B',white)
text(L,298,'finansowych na podstawie nazw',50,'B',white)
text(L,227,'Porównanie metod na danych funduszy z raportów SEC N-PORT',23,'A',white)
text(L,81,'Andrii Kuzmychenko',22,'B',white)
pdf.showPage()

page('Jak uzupełnić brakującą kategorię?', 'Analityk zna nazwę instrumentu w kartotece funduszu. Potrzebuje podpowiedzi, którą kategorię przypisać i które wpisy sprawdzić w pierwszej kolejności.')
item(376,'Przykład','Dla nazwy FANNIE MAE POOL FN DD1888 model wskazał klasę hipoteczną. W raporcie funduszu widnieje ogólna kategoria długu.')
item(272,'Cel badania','Porównać zgodność podpowiedzi z raportami funduszy i sprawdzić, ile rozbieżności obejmie kontrola jednej piątej wpisów.')
item(161,'Projekt indywidualny','Andrii Kuzmychenko wybrał temat i cel badania. Codex przygotował kod, wykonał obliczenia oraz opracował analizę i prezentację.')
finish('Przykład z testu zewnętrznego, IV kw. 2025 r. Limit kontroli to założenie dydaktyczne.')

page('Co oznacza jeden rekord?', 'Fundusze raportują pozycje w portfelach. Ten sam instrument może występować w wielu raportach, dlatego jednostką analizy jest jeden kod CUSIP.')
item(375,'Wejście modelu','Nazwa emisji lub opis inwestycji z pola ISSUER_TITLE. Pytanie dotyczy kartoteki przygotowanej po zakończeniu kwartału.')
item(267,'Odpowiedź','Pole ASSET_CAT rozróżnia m.in. akcje zwykłe (EC), instrumenty dłużne (DBT) i papiery zabezpieczone kredytami hipotecznymi (ABS-MBS).')
item(154,'Zakres','Badanie obejmuje te trzy klasy. N-PORT wyodrębnia ABS-MBS, choć ekonomicznie są to również instrumenty dłużne.')
finish('SEC, Form N-PORT Data Sets, tabela 5.10. CUSIP Global Services, opis identyfikatora.')

page('Od raportów do próby badawczej', 'W obu wydaniach filtr formatu wymaga ośmiu liter lub cyfr i cyfry na końcu. Pomijamy prefiksy 000000 i 999999 oraz kody o sprzecznych kategoriach.')
table(['Etap','IV kw. 2024','IV kw. 2025'],
      [[label, num(raw.loc[2024,k]),num(raw.loc[2025,k])]
       for k,label in [('pozycje','Pozycje w raportach'),('format_CUSIP','Pozycje po filtrze CUSIP'),
                       ('kody','Odrębne kody'),('konflikty','W tym kody z konfliktem kategorii'),
                       ('kwalifikacja','Kody z jednej z trzech klas i z opisem')]],
      [L,790,R],top=393,dy=45,highlight=5)
note('Dla każdego kodu wybieramy najczęstszy oczyszczony opis. Przy remisie decyduje kolejność alfabetyczna.')
finish('SEC N-PORT, wydania kwartalne 2024 i 2025. Filtr sprawdza format bez weryfikacji cyfry kontrolnej.')

page('Jak oddzieliliśmy nowe nazwy od znanych?', 'Pierwszych sześć znaków CUSIP łączy powiązane emisje. Skrót prefiksu przypisuje całą grupę do jednej części. Model otrzymuje wyłącznie tekst.')
item(378,'Próba 2024','Wybraliśmy 75 574 kody z około jednej czwartej grup. Z walidacji i testu wykluczyliśmy 6 572 wpisy o nazwach widzianych wcześniej.')
item(260,'Podział 2024','Trening obejmuje 48 351 kodów, walidacja 11 086, a test 9 565. Słownik i wagi fragmentów tekstu powstają tylko na treningu.')
item(154,'Nowa próba 2025','Pozostaje 12 324 kodów, których prefiks i wybrana nazwa nie pojawiły się w całej tabeli z IV kwartału 2024 r.')
finish('Wyniki 2024 były znane z pilotażu. Protokół oceny na danych z 2025 r. zapisano przed nowym testem.')

page('Akcje stanowią 6,5% zbioru treningowego', 'Udział każdej klasy wśród 48 351 instrumentów treningowych. Model wybierający zawsze DBT miałby ponad połowę trafień, ale pominąłby wszystkie akcje.')
bars([(name,counts[k]/len(train),pct(counts[k]/len(train)),color) for k,name,color in
      [('DBT','Dług (DBT)',navy),('ABS-MBS','Hipoteczne (ABS-MBS)',teal),('EC','Akcje (EC)',rust)]],.6)
note('Każda klasa otrzymuje równą wagę w ocenie Macro F1. Podczas uczenia modele nadają większą wagę przykładom z rzadszych klas.')
finish('SEC N-PORT, IV kw. 2024 r. Trening obejmuje 26 077 DBT, 19 137 ABS-MBS oraz 3 137 EC.')

page('Jedna nazwa może opisywać wiele emisji', 'W treningu 48 351 kodom odpowiada 25 305 różnych nazw. Ten sam tekst bywa wspólny dla różnych rodzajów instrumentów.')
item(371,'2 764 kody','Tyle razy pojawia się FANNIE MAE POOL. Przy losowym podziale treningu 54,9% wierszy w wydzielonej próbie miało nazwę obecną po drugiej stronie.')
item(260,'128 nazw','Tyle nazw występuje pod różnymi kodami w kilku klasach. Przykładem jest ORIX CORP.')
item(151,'Konsekwencja','Przy identycznych opisach model zwraca tę samą klasę. Analityk może potrzebować dokumentacji emisji.')
finish('SEC N-PORT, IV kw. 2024 r. Powtórzenie nazwy pod różnymi kodami to inna sytuacja niż konflikt klas dla jednego kodu.')

page('Czy proste reguły wystarczą?', 'Każda metoda rozwiązuje to samo zadanie na tych samych nazwach. Najmocniejszym prostym punktem odniesienia jest słownik 978 słów z treningu.')
item(373,'Klasa większościowa','Każdy rekord otrzymuje DBT, czyli najczęstszą klasę treningową.')
item(284,'Ręczne reguły','Najpierw szukamy oznaczeń hipotecznych, później długu lub roku. Przy braku wskazówki wybieramy EC. Ta reguła często myli dług z akcjami.')
item(166,'Słownik z treningu','Słowo musi wystąpić w co najmniej 15 opisach, z których co najmniej 90% ma tę samą klasę. Wygrywa największa zgodność. Bez hasła wybieramy DBT.')
finish('Przykład z treningu. Wśród 7 438 kodów ze słowem POOL odsetek ABS-MBS wynosi 95,5%.')

page('Jak model rozpoznaje fragmenty nazw?', 'TF-IDF przypisuje wagi fragmentom słów o długości 3 lub 4 znaków. W słowie BOND model widzi m.in. BON, OND i BOND. Częste fragmenty dostają niższą wagę IDF.')
item(366,'Regresja logistyczna','Z ważonej sumy cech dla każdej klasy model wyznacza prawdopodobieństwa. Wskazuje klasę z największą wartością.')
item(257,'Liniowy SVM','Dla każdej klasy maszyna wektorów nośnych szuka granicy z dużym marginesem względem pozostałych klas. Wygrywa najwyższy wynik.')
item(150,'Założenia','Oba modele zakładają liniowe granice w przestrzeni cech. Kara L2 ogranicza wielkość współczynników. Siłę regularyzacji określa C = 1.')
finish('Scikit-learn, TfidfVectorizer, LogisticRegression i LinearSVC. Słownik zawiera 18 000 fragmentów.')

page('Jak oceniamy podpowiedzi?', 'Dla każdej kategorii osobno liczymy precyzję i pełność. Odpowiadają one na dwa różne pytania o te same poprawne rozpoznania.')
item(380,'Precyzja','Ile spośród wszystkich wskazań akcji zgadza się z raportem? Mianownikiem jest liczba wskazań modelu.')
item(279,'Pełność','Ile spośród wszystkich akcji w raportach rozpoznaje model? Mianownikiem jest liczba raportowanych akcji.')
item(177,'F1 i Macro F1','F1 to średnia harmoniczna precyzji i pełności. Macro F1 to średnia arytmetyczna F1 trzech klas. Najwyższy wynik na walidacji decyduje o wyborze modelu.')
finish('Scikit-learn, Classification metrics. Trafność oznacza udział poprawnych odpowiedzi we wszystkich rekordach.')

page('SVM osiągnął najwyższy wynik na walidacji', 'W każdej kolumnie porównujemy Macro F1 metod na wspólnym zbiorze. Po wyborze modelu parametry pozostały bez zmian.')
names = [('Większość','Zawsze DBT'),('Reguły','Reguły ręczne'),('Słownik','Słownik z treningu'),
         ('Regresja','Regresja logistyczna'),('SVM','Liniowy SVM')]
table(['Metoda','Walidacja 2024','Test 2024','Test 2025'],
      [[label]+[dec(metrics.loc[(p,k),'macro_f1']) for p in ['walidacja','test_2024','test_2025']]
       for k,label in names], [L,609,815,R], top=400,dy=45,highlight=5)
note('Na teście 2024 oba modele dały niemal identyczny wynik. W 2025 r. SVM wyprzedził słownik o 0,190 punktu Macro F1.')
finish('Walidacja obejmuje 11 086 kodów, test 2024 obejmuje 9 565 kodów, a test 2025 obejmuje 12 324 kody.')

page('Wynik zależy od kategorii instrumentu', 'Test zewnętrzny z IV kwartału 2025 r. Liniowy SVM przypisał kategorię zgodną z raportem w 11 530 z 12 324 przypadków. Trafność wyniosła 93,6%.')
table(['Klasa','Liczba kodów','Precyzja','Pełność','F1'],
      [[key, num(row.liczba),pct(row.precyzja),pct(row.pelnosc),dec(row.f1,3)]
       for key,row in by_class.loc['test_2025'].iterrows()], [L,426,650,855,R],top=385,dy=54,highlight=1)
note('Dla akcji precyzja była najniższa. Na 1 416 wskazań EC raport potwierdzał 1 183. Liczbę 233 pomyłek znamy dopiero po porównaniu z raportem.')
finish('SEC N-PORT, IV kw. 2025 r. Każdy kod ma taką samą wagę przy liczeniu trafności.')

page('Jakie pomyłki zdarzały się najczęściej?', 'Macierz pomyłek SVM. Wiersze oznaczają klasy z raportów, a kolumny wskazania modelu. Na przekątnej widać zgodne odpowiedzi.')
table(['Raport','Model wskazał EC','DBT','ABS-MBS'],
      [[key]+[num(x) for x in row] for key,row in cm.iterrows()], [L,518,760,R],top=380,dy=51)
note('Model uznał 207 instrumentów DBT za akcje i 203 papiery ABS-MBS za DBT. Te dwa kierunki odpowiadają łącznie za 410 z 794 rozbieżności.')
finish('SEC N-PORT, IV kw. 2025 r. Rozbieżność z raportem wymaga sprawdzenia w niezależnej kartotece.')

page('Które wpisy sprawdzić w pierwszej kolejności?', 'Im mniejsza różnica dwóch najwyższych wyników SVM, tym trudniej rozstrzygnąć między klasami. Wykorzystujemy tę różnicę do ustalenia kolejności kontroli.')
item(372,'Budżet kontroli','Analityk może sprawdzić 20% wpisów, czyli 2 464 z 12 324 po zaokrągleniu w dół. To założenie do ćwiczenia.')
item(262,'Dwie alternatywy','Analityk losuje wpisy z całej próby albo sprawdza 1 416 wskazań akcji, a następnie losuje 1 048 innych wpisów.')
item(151,'Ocena','Liczymy rozbieżności z raportem objęte kontrolą. Dla kolejek z losowaniem podajemy oczekiwaną liczbę wykryć przy tej samej liczbie kontroli.')
finish('Wyniki SVM służą do szeregowania przypadków. Nie interpretujemy ich jako prawdopodobieństw.')

page('W kolejce znalazło się 71,5% rozbieżności', 'Liczba rozbieżności z kategorią w raporcie wśród 2 464 wpisów skierowanych do kontroli. Model i budżet są takie same dla każdej kolejki.')
bars([('Losowanie',review.wykryte.iloc[0],'ok. 159',grey),
      ('Najpierw akcje',review.wykryte.iloc[1],'ok. 287',navy),
      ('Mała różnica SVM',review.wykryte.iloc[2],'568',teal)],600,top=370,dy=80)
note('Poza kolejką pozostało 226 z 794 rozbieżności. Wynik uzasadnia pilotaż z udziałem analityka. Nie daje podstaw do automatycznej akceptacji reszty.')
finish('Test zewnętrzny 2025. Przy losowaniu oczekujemy 2 464 × 794 / 12 324 = 158,75 rozbieżności.')

page('Co ogranicza wiarygodność wyniku?', 'Test odpowiada na pytanie o trzy kategorie i nowe nazwy w dwóch wydaniach N-PORT. Nie obejmuje wszystkich instrumentów ani wszystkich sposobów zapisu.')
item(373,'Powtórzenia','W 2025 r. 12 324 kodom odpowiadało 9 496 nazw. Gdy każda nazwa dostaje łącznie wagę 1, Macro F1 SVM wynosi 0,9129 zamiast 0,9128.')
item(260,'Dobór próby','Pomijamy kody ze sprzecznymi etykietami. Prefiks może nie rozdzielać całych grup kapitałowych. Warunki kwalifikacji do obu testów są różne.')
item(152,'Kolejny krok','W pilotażu analityk powinien sprawdzać także losową część pozostałych wpisów, potwierdzać kategorie w innym źródle i mierzyć czas pracy.')
finish('Nie znamy kosztu błędów ani faktycznego czasu kontroli. Wyników nie przeliczamy na oszczędności.')

page('Źródła i materiały do odtworzenia wyników', 'Odnośniki prowadzą do dokumentacji, użytej kopii danych oraz kodu. Zakres raportu odpowiada szablonowi projektu i wykładowi 4 z przedmiotu Podstawy sztucznej inteligencji.')
sk = 'https://scikit-learn.org/stable/modules/'
links = [
    ('U.S. SEC', 'Dane N-PORT', 'https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets',
     'Definicje pól, tabela 5.10','https://www.sec.gov/files/nport_readme.pdf'),
    ('Dane wejściowe', 'Kopia Parquet', 'https://huggingface.co/datasets/trader298/sec-nport/tree/'+
     'a9ace4083d364415e6e558c3514d9e6aa3519519/FUND_REPORTED_HOLDING',
     'Opis konwersji z SEC','https://github.com/ak2k/sec-nport'),
    ('Identyfikacja', 'Struktura CUSIP','https://www.cusip.com/identifiers.html?section=CUSIP',
     'Kategorie aktywów','https://sec-api.io/docs/n-port-data-api'),
    ('Scikit-learn', 'Miary jakości',sk+'model_evaluation.html#classification-metrics',
     'TF-IDF', sk+'generated/sklearn.feature_extraction.text.TfidfVectorizer.html'),
    ('Modele','Regresja logistyczna',sk+'generated/sklearn.linear_model.LogisticRegression.html',
     'Liniowy SVM',sk+'generated/sklearn.svm.LinearSVC.html'),
    ('Projekt','Kod i notebooki',repo,'Plan oceny zewnętrznej',repo+'/blob/9e9d059e908ddeb164afed45220bbe38dfa6ac41/PROTOKOL.md')]
for i,(label,a,url,b,url2) in enumerate(links):
    y = 389 - i*43
    text(L,y,label,17,'B')
    link(360,y,a,url)
    link(704,y,b,url2)
note('Sumy SHA-256 obu plików zgadzają się z metadanymi kopii. Po błędzie 403 przy pobieraniu danych z SEC użyliśmy kopii bez porównania z oryginałami.')
finish('Obliczenia w Pythonie 3.13 i scikit-learn 1.9.1. Załącznik z kodem zawiera obie próby i wyniki.')
pdf.save()
