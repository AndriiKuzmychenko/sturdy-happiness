"""Raport w formacie 4:3 według szablonu UEP z zajęć z podstaw sztucznej inteligencji."""
from pathlib import Path
import base64
import io
import json
from importlib.metadata import distribution
import re
import pandas as pd
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont

base = Path(__file__).resolve().parent
for key, weight in [('A', 'Regular'), ('B', 'Bold')]:
    font = distribution('font-roboto').locate_file(f'font_roboto/files/Roboto-{weight}.ttf')
    fm.registerFont(TTFont(key, str(font)))

pdf = Canvas(str(base / 'prezentacja.pdf'), pagesize=(720, 540), invariant=True)
pdf.setAuthor('Andrii Kuzmychenko')
pdf.setTitle('Klasyfikacja instrumentów finansowych na podstawie nazw')
repo = 'https://github.com/AndriiKuzmychenko/sturdy-happiness'
raw = pd.read_csv(base / 'results/audit.csv', index_col=0)
train_all = pd.read_csv(base / 'sample.csv.gz', keep_default_na=False)
train = train_all[train_all.grp.str[1].isin(list('0123456789'))]
counts = train.category.value_counts()
metrics = pd.read_csv(base / 'results/metrics.csv', index_col=[0, 1])
by_class = pd.read_csv(base / 'results/by_class.csv', index_col=[0, 1])
cm = pd.read_csv(base / 'results/matrix.csv', index_col=[0, 1]).loc['test_2025']
review = pd.read_csv(base / 'results/review.csv', index_col=[0, 1]).loc['test_2025']
# Komentarze i przykłady odnoszą się do dostarczonych prób.
assert len(train) == 48351 and cm.values.sum() == 12324
assert cm.loc['DBT','EC'] == 207 and cm.EC.sum() == 1416
assert list(review.kontrole) == [2464]*3 and int(review.wykryte.iloc[-1]) == 568
assert cm.values.trace() == 11530 and round(metrics.loc[('test_2025','SVM'),'macro_f1'],4) == .9128

ink, green, grey = '#15221B', '#174F2B', '#40584D'
light, faded, warm, rule = '#E5F0E7', '#F3F6F4', '#994724', '#BFCEC2'
L, R = 43, 677
width = fm.stringWidth


def num(n):
    return f'{n:,.0f}'.replace(',', ' ')


def dec(v, digits=4):
    return f'{v:.{digits}f}'.replace('.', ',')


def pct(v):
    return dec(v*100, 1)+'%'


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
    pdf.drawImage(str(base/'szablon/naglowek.jpg'),8.5,540-85.25,711.5,76.125)
    text(362.8,73,title,size,'A','#111111','center',453)
    text(L,131,subtitle,22,'B',green)


def finish(source):
    bar(L,496,R-L,.7,rule)
    text(L,517,source,10.5,'A',grey,limit=600)
    text(R,518,pdf.getPageNumber(),12,'B',green,'right')
    pdf.showPage()


def point(top,title,body):
    text(L,top,title,17,'B',green,limit=171)
    para(226,top,body,451,size=17,lines=4)


def note(value,y=432):
    bar(L,y-16,3,44,green)
    para(L+14,y,value,620,17,'B',ink,2)


def table(headers, rows, xpos, top=164, dy=39, highlight=None, matrix=False):
    for i, row in enumerate([headers]+rows):
        y = top + dy*i
        accent = (i == highlight)
        bar(L,y,R-L,dy,green if i==0 else (light if accent else faded if i%2 else '#FFFFFF'))
        for j,s in enumerate(row):
            diagonal = matrix and i and i==j
            if diagonal:
                start = 222 if j == 1 else xpos[j-1]+12
                bar(start,y,xpos[j]+12-start,dy,'#D6EAD9')
            font = 'B' if accent or not i or diagonal else 'A'
            color = '#FFFFFF' if not i else green if accent or diagonal else ink
            size = 14.5 if not i else 16.5
            text(xpos[j],y+dy/2+size*.35,s,size,font,color,'right' if j else 'left')
        bar(L,y+dy,R-L,.5,rule)


def bars(values, maximum, top=220, step=57, start=218, end=596):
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


# 1. Strona tytułowa
pdf.drawImage(str(base/'szablon/okladka.jpg'),0,301,720,239)
text(360,277,'Raport z realizacji projektu',20,'A',green,'center')
text(360,337,'Klasyfikacja instrumentów',36,'B','#303330','center')
text(360,380,'finansowych na podstawie nazw',36,'B','#303330','center')
text(360,465,'Przedmiot: podstawy sztucznej inteligencji',20,'A','#111111','center')
pdf.showPage()

# 2. Autor i faktyczny podział pracy
page('Autor projektu','Projekt indywidualny')
text(L,196,'Andrii Kuzmychenko',31,'A',ink)
text(L,227,'Uniwersytet Ekonomiczny w Poznaniu',18,'A',grey)
bar(L,265,R-L,1,rule)
point(309,'Wybór tematu','Samodzielnie wybrano temat projektu i określono cel badania.')
point(405,'Wsparcie AI','Kod, obliczenia, analizę i prezentację przygotowano z wykorzystaniem narzędzia Codex.')
finish('Podstawy sztucznej inteligencji. Raport z realizacji projektu.')

# 3. Pytanie badawcze
page('Opis problemu','Czy z nazwy można odtworzyć kategorię instrumentu?')
para(L,177,'W kartotece funduszu dostępny jest opis emisji, ale brakuje jej kategorii. W projekcie sprawdzono, czy na podstawie samego opisu można wskazać klasę zgodną z raportem funduszu.',lines=3)
text(L,273,'Przykład z testu zewnętrznego',17,'B',green)
table(['Nazwa instrumentu','Wskazanie SVM','Raport funduszu'],
      [['FANNIE MAE POOL FN DD1888','ABS-MBS','DBT']], [55,484,665],top=289,dy=41)
note('Model wskazał papiery hipoteczne, a fundusz zgłosił ogólną kategorię długu. Które takie wpisy warto sprawdzić w pierwszej kolejności?',419)
finish('Źródło: wydanie SEC N-PORT z IV kwartału 2025 r. Kolumny ISSUER_TITLE i ASSET_CAT.')

# 4–7. Eksploracyjna analiza danych
page('EDA: analiza danych','Jeden kod CUSIP odpowiada jednej obserwacji')
para(L,177,'Wykorzystano publiczne raporty funduszy N-PORT udostępniane przez amerykańską komisję nadzoru nad rynkiem papierów wartościowych (SEC). Pozycje z tym samym kodem CUSIP połączono w jeden rekord.',lines=3)
table(['Pole w raporcie','Rola w analizie'],[
    ['ISSUER_CUSIP','Identyfikacja instrumentu i grupowanie emisji'],
    ['ISSUER_TITLE','Opis instrumentu, jedyna cecha modelu'],
    ['ASSET_CAT','Kategoria podana przez fundusz']],
    [55,665],top=244,dy=37)
note('Dla każdego kodu wybrano najczęstszy opis po ujednoliceniu pisowni. W przypadku remisu decydowała kolejność alfabetyczna.')
finish('Źródło: SEC, Form N-PORT Data Sets. Tabela FUND_REPORTED_HOLDING, punkt 5.10 dokumentacji.')

page('EDA: jakość danych','Od pozycji w portfelach do zbioru instrumentów')
table(['Etap kwalifikacji','IV kw. 2024','IV kw. 2025'],
      [[label,num(raw.loc[2024,k]),num(raw.loc[2025,k])]
       for k,label in [('pozycje','Pozycje w raportach'),('format_CUSIP','Pozycje po sprawdzeniu formatu CUSIP'),
                       ('kody','Odrębne kody'),('konflikty','W tym kody o sprzecznych kategoriach'),
                       ('kwalifikacja','Kody z opisem w trzech badanych klasach')]],
      [55,525,665],top=151,dy=38,highlight=5)
note('Jeśli temu samemu kodowi przypisano różne kategorie, nie można było ustalić jednej poprawnej odpowiedzi. Takie przypadki pominięto.',422)
finish('Źródło: SEC N-PORT. Sprawdzono format kodu z pominięciem cyfry kontrolnej. Kwartał oznacza wydanie danych.')

page('EDA: struktura klas','Akcje stanowiły 6,5% zbioru uczącego')
text(L,171,'Udział trzech klas wśród 48 351 instrumentów z IV kwartału 2024 r.',16,'A',grey)
bars([(name,counts[k]/len(train),pct(counts[k]/len(train)),color) for k,name,color in
      [('DBT','Dług (DBT)',green),('ABS-MBS','Hipoteczne (ABS-MBS)','#447965'),('EC','Akcje (EC)',warm)]],.6)
para(L,379,'W formularzu N-PORT papiery zabezpieczone kredytami hipotecznymi (ABS-MBS) stanowią odrębną kategorię.',size=15,color=grey,lines=2)
note('Przypisanie DBT każdemu wpisowi dałoby ponad połowę trafień mimo pominięcia wszystkich akcji. Dlatego każda klasa ma równą wagę w Macro F1.',447)
finish('Źródło: zbiór uczący. Liczebności klas wynoszą 26 077 dla DBT, 19 137 dla ABS-MBS i 3 137 dla EC.')

page('EDA: nazwy instrumentów','Na 48 351 kodów przypadało 25 305 różnych nazw',30)
point(192,'Powtarzalność','Opis FANNIE MAE POOL wystąpił w zbiorze uczącym 2 764 razy. Inne emisje mogą więc mieć dokładnie tę samą nazwę.')
point(293,'Niejednoznaczność','W 128 przypadkach pod jedną nazwą wystąpiły różne kody i kategorie. Przykładem jest ORIX CORP. Sam opis nie wystarcza do rozróżnienia takich emisji.')
note('Przy losowym podziale zbioru uczącego na części 80% i 20% aż 54,9% wpisów w mniejszej części miało nazwę obecną również w większej.',428)
finish('Źródło: demonstracja na zbiorze uczącym z 2024 r. Właściwy podział przeprowadzono według grup emisji.')

# 8. Miary
page('Ocena wyników','Jak interpretować jakość klasyfikacji?')
point(185,'Precyzja','Jaki odsetek wpisów oznaczonych przez model jako akcje stanowią akcje według raportów funduszy?')
point(260,'Pełność','Jaki odsetek wszystkich akcji zgłoszonych przez fundusze model rozpoznał prawidłowo?')
point(334,'F1 i Macro F1','F1 to średnia harmoniczna precyzji i pełności. Macro F1 to średnia arytmetyczna F1 trzech klas. Na tej podstawie wybrano model na zbiorze walidacyjnym.')
note('Trafność określa udział poprawnych wskazań we wszystkich rekordach. Największy wpływ na trafność mają klasy z największą liczbą obserwacji.',441)
finish('Źródło: dokumentacja scikit-learn, Classification metrics. Odnośniki do definicji znajdują się na końcu raportu.')

# 9–10. Metody
page('Opis zastosowanych metod','Z czym porównano modele?',30)
point(184,'Najliczniejsza klasa','Każdemu instrumentowi przypisano DBT. To najczęstsza kategoria w zbiorze uczącym.')
point(260,'Reguły ręczne','Szukano m.in. skrótu MBS, a następnie słów BOND lub NOTE oraz oznaczeń roku. Gdy nie znaleziono wskazówki, przypisywano EC.')
point(353,'Słownik','Uwzględniono słowa występujące w co najmniej 15 nazwach, z których przynajmniej 90% należało do jednej klasy. W przypadku braku hasła wybierano DBT.')
para(L,455,'Przykład: słowo POOL wystąpiło przy 7 438 kodach. W 95,5% przypadków w raporcie widniała kategoria ABS-MBS.',size=15,font='B',color=green,lines=2)
finish('Słownik zbudowano wyłącznie na zbiorze uczącym. Zawiera 978 haseł.')

page('Opis zastosowanych metod','Jak zamieniono opis instrumentu na liczby?',30)
para(L,177,'Za pomocą TF-IDF przekształcono nazwy w cechy liczbowe. Uwzględniono częstość fragmentów słów w danej nazwie (TF) i zmniejszono wagę fragmentów powszechnych w całym zbiorze uczącym (IDF).',lines=3)
text(L,260,'Przykład',17,'B',green)
text(226,260,'W słowie BOND występują m.in. BON, OND i BOND.',17)
point(318,'Regresja logistyczna','Z ważonej sumy cech model wyznacza prawdopodobieństwa klas. Wygrywa klasa o najwyższym prawdopodobieństwie.')
point(407,'Liniowy SVM','Maszyna wektorów nośnych szuka granicy z dużym marginesem między każdą klasą a pozostałymi. Wybiera klasę o najwyższym wyniku.')
finish('Oba modele mają liniowe granice w przestrzeni 18 000 cech TF-IDF. Zastosowano regularyzację L2, C = 1.')

# 11–12. Eksperymenty
page('Eksperymenty','Jak ograniczono ryzyko zapamiętania nazw?')
para(L,178,'Pierwszych sześć znaków CUSIP łączy powiązane emisje. Każdą grupę przypisano w całości do jednej części danych. Z walidacji i testu usunięto 6 572 wpisy z nazwami obecnymi już w innych częściach.',lines=3)
table(['Część próby 2024','Liczba kodów','Zastosowanie'],[
    ['Zbiór uczący','48 351','Budowa słownika i uczenie modeli'],
    ['Walidacja','11 086','Wybór metody według Macro F1'],
    ['Test wewnętrzny','9 565','Ocena na wydzielonych kodach']],
    [55,341,665],top=252,dy=35)
note('Model otrzymywał tylko tekst. Prefiks służył do podziału danych, a rzeczywista kategoria do uczenia i późniejszej oceny.',432)
finish('Źródło: wydanie SEC N-PORT z IV kwartału 2024 r. Wybrano 75 574 kody z około jednej czwartej grup.')

page('Eksperymenty','Jak sprawdzono model na nowych instrumentach?')
point(186,'Punkt wyjścia','Wyniki z 2024 r. były już znane z pilotażu. Przed oceną kolejnego okresu zapisano kryteria testu i zachowano ustawienia obu modeli.')
point(281,'Nowe kody i nazwy','Spośród 320 550 kodów z 2025 r. wybrano 12 324. Ani ich prefiksy, ani wybrane nazwy po ujednoliceniu pisowni nie występowały w całej tabeli z 2024 r.')
point(391,'Wpływ powtórzeń','W dodatkowym porównaniu każda nazwa miała łącznie wagę 1. Jeżeli występowała przy pięciu kodach, każdy z nich otrzymywał wagę 1/5.')
finish('Źródło: plan testu zewnętrznego oraz wydania SEC N-PORT z IV kwartału 2024 i 2025 r.')

# 13–17. Wyniki
page('Analiza uzyskanych wyników','SVM uzyskał najwyższe Macro F1 na walidacji',29)
names = [('Większość','Zawsze DBT'),('Reguły','Reguły ręczne'),('Słownik','Słownik ze zbioru uczącego'),
         ('Regresja','Regresja logistyczna'),('SVM','Liniowy SVM')]
table(['Metoda','Walidacja 2024','Test 2024','Test 2025'],
      [[label]+[dec(metrics.loc[(p,k),'macro_f1']) for p in ['walidacja','test_2024','test_2025']]
       for k,label in names], [55,415,540,665], top=155,dy=39,highlight=5)
note('W teście z 2024 r. oba modele osiągnęły niemal identyczny wynik. W 2025 r. Macro F1 dla SVM było o 0,1897 wyższe niż dla słownika.',428)
finish('Źródło: wyniki eksperymentu. W obrębie każdej kolumny wszystkie metody oceniono na tych samych kodach.')

page('Analiza uzyskanych wyników','Jakie pomyłki zdarzały się najczęściej?',29)
para(L,173,'Wiersze oznaczają klasy zgłoszone przez fundusze, a kolumny wskazania SVM. Zielone pola na przekątnej pokazują zgodne odpowiedzi.',size=16,lines=2)
table(['Kategoria w raporcie','Model: EC','Model: DBT','Model: ABS-MBS'],
      [[key]+[num(x) for x in row] for key,row in cm.iterrows()], [55,351,489,665],top=223,dy=40,matrix=True)
note('W 207 przypadkach model wskazał akcje zamiast DBT, a w 203 przypadkach DBT zamiast ABS-MBS. To łącznie 410 z 794 rozbieżności.',429)
finish('Źródło: macierz pomyłek liniowego SVM, test zewnętrzny z IV kwartału 2025 r., 12 324 instrumenty.')

page('Analiza uzyskanych wyników','Dlaczego precyzja i pełność dla akcji są różne?',29)
table(['Klasa','Liczba kodów','Precyzja','Pełność','F1'],
      [[key, num(row.liczba),pct(row.precyzja),pct(row.pelnosc),dec(row.f1,3)]
       for key,row in by_class.loc['test_2025'].iterrows()], [55,288,426,552,665],top=161,dy=37,highlight=1)
point(357,'Precyzja 83,5%','Model wskazał 1 416 akcji. Z tej liczby 1 183 wskazania zgadzały się z raportem.')
point(432,'Pełność 86,7%','W raportach wystąpiły 1 364 akcje. Spośród nich model rozpoznał 1 183.')
finish('Źródło: test zewnętrzny 2025. Łącznie 11 530 poprawnych wskazań na 12 324 instrumenty, czyli 93,6% trafności.')

page('Analiza uzyskanych wyników','Jak ustalono kolejność kontroli?',29)
para(L,179,'Dla każdego wpisu obliczono różnicę między dwoma najwyższymi wynikami SVM. Im mniejsza różnica, tym mniej jednoznaczne wskazanie. Wpisy z najmniejszą różnicą trafiały do kontroli jako pierwsze.')
table(['Przykład','Najwyższy wynik','Drugi wynik','Różnica'],
      [['Wpis A','1,05','1,02','0,03'],['Wpis B','1,05','0,10','0,95']],
      [55,347,514,665],top=268,dy=36,highlight=1)
note('W tym przykładzie pierwszeństwo ma wpis A. Różnica 0,03 opisuje odstęp między wynikami. Nie oznacza 3% prawdopodobieństwa błędu.',421)
finish('Przykład ilustracyjny. W badaniu kolejność ustalono wyłącznie na podstawie wyników modelu.')

page('Analiza uzyskanych wyników','Kontrola 20% wpisów objęła 71,5% rozbieżności',29)
para(L,175,'Założono możliwość sprawdzenia 2 464 z 12 324 wpisów. Poniżej podano liczbę rozbieżności objętych kontrolą w trzech wariantach.',size=16,lines=2)
bars([('Losowanie',review.wykryte.iloc[0],'ok. 159','#65776D'),
      ('Najpierw akcje',review.wykryte.iloc[1],'ok. 287','#427B64'),
      ('Mała różnica SVM',review.wykryte.iloc[2],'568',green)],600,top=239,step=52,start=213)
para(L,384,'W wariancie z pierwszeństwem akcji sprawdzono wszystkie 1 416 wskazań EC i doliczono oczekiwany wynik losowania 1 048 innych wpisów.',size=14.5,color=grey,lines=2)
note('W kolejce SVM znalazło się 568 z 794 rozbieżności. Przy tej samej liczbie kontroli to około 281 więcej niż w wariancie z pierwszeństwem akcji.',451)
finish('Test zewnętrzny 2025. Dla obu wariantów z losowaniem podano wartości oczekiwane. Limit przyjęto do ćwiczenia.')

# 18. Krzywa z czwartego notatnika zawiera pomiary dla wszystkich rozmiarów kolejki.
page('Analiza uzyskanych wyników','Co oznacza 568 rozbieżności w praktyce?',29)
book = json.loads((base/'04_test.ipynb').read_text('utf8'))
curve = next(output['data']['image/png'] for c in book['cells'] if 'cumsum()' in ''.join(c['source']) for output in c.get('outputs',[])
             if 'image/png' in output.get('data',{}))
picture = ImageReader(io.BytesIO(base64.b64decode(curve)))
w, h = picture.getSize()
pdf.drawImage(picture,90,540-147-540*h/w,540,540*h/w,mask='auto')
note('Kontrolą objęto 568 z 794 rozbieżności (71,5%). Te same 568 przypadków stanowiło 23,1% spośród 2 464 sprawdzonych wpisów.',442)
finish('Źródło: test zewnętrzny 2025. Linia przerywana przedstawia oczekiwany wynik losowania przy danej liczbie kontroli.')

# 19–20. Rekomendacja
page('Rekomendacja','Model może wspierać wybór wpisów do kontroli')
point(189,'Co się udało?','Na nowej próbie obie metody uczenia maszynowego osiągnęły wyższe Macro F1 niż słownik. Dla SVM po wyrównaniu wag nazw wynik zmienił się z 0,9128 na 0,9129.')
point(306,'Ograniczenia','Poza wybraną grupą pozostało 226 rozbieżności. Zgodność z raportem funduszu również nie gwarantuje prawidłowej klasyfikacji ekonomicznej.')
note('Zaleca się pilotaż, w którym SVM ustala kolejność sprawdzania wpisów, a analityk potwierdza kategorię w niezależnej kartotece.',430)
finish('Wnioski dotyczą trzech klas i kodów z jednoznaczną kategorią. Nie mierzono czasu pracy ani kosztów pomyłek.')

page('Rekomendacja','Co należy sprawdzić w kolejnym etapie?')
point(183,'Zakres danych','W badaniu pominięto sprzeczne zgłoszenia i pozostałe kategorie aktywów. Takie przypadki wymagają odrębnej procedury weryfikacji.')
point(282,'Kontrola jakości','Oprócz wpisów wybranych przez model warto sprawdzać losową próbę pozostałych pozycji. Pozwoli to oszacować liczbę przeoczonych pomyłek.')
point(388,'Ocena pilotażu','Należy porównać czas pracy i liczbę błędnych akceptacji przy tej samej liczbie kontroli. Trudniejsze przypadki mogą wymagać dłuższej analizy.')
finish('Zmiana składu próby i kryteriów kwalifikacji ogranicza możliwość wnioskowania o trendzie na podstawie dwóch lat.')

# 21. Odnośniki
page('Źródła','Dane, definicje miar i materiały do projektu')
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
    ('Projekt','Kod i notatniki',repo,'Plan oceny zewnętrznej',repo+'/blob/9e9d059e908ddeb164afed45220bbe38dfa6ac41/PROTOKOL.md')]
for i,(label,a,url,b,url2) in enumerate(links):
    y = 181+i*38
    text(L,y,label,16,'B')
    link(228,y,a,url)
    link(456,y,b,url2)
para(L,418,'Po błędzie HTTP 403 przy pobieraniu danych z SEC wykorzystano publiczną kopię. Sprawdzono sumy SHA-256 obu plików względem metadanych kopii. Nie porównano jej rekord po rekordzie z oryginalnymi archiwami.',size=15.5,color=grey,lines=3)
finish('Szablon UEP i materiały z zajęć z podstaw sztucznej inteligencji. Obliczenia w Pythonie 3.13, scikit-learn 1.9.1.')
pdf.save()
