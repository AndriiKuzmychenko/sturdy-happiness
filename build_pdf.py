"""Opcjonalna regeneracja prezentacji. Wymaga reportlab 4.4.9 i fontów Arial w Windows."""
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
for key,name in [('A','arial'),('B','arialbd')]:
    fm.registerFont(TTFont(key,'C:/Windows/Fonts/'+name+'.ttf'))
pdf=Canvas('prezentacja.pdf',pagesize=(960,540))
pdf.setTitle('Klasyfikacja instrumentów finansowych | SEC N-PORT')
ink='#132F46'
green='#00776D'
def write(x,y,s,size=19,font='A',color=ink):
    assert x+fm.stringWidth(s,font,size)<936 and y>12,s
    pdf.setFillColor(color)
    pdf.setFont(font,size)
    pdf.drawString(x,y,s)
def slide(section,title,rows,conclusion):
    write(48,494,'UEP    /    PODSTAWY SZTUCZNEJ INTELIGENCJI       •       '+section.upper(),13,'B',green)
    write(48,424,title,31,'B')
    y=358
    for label,desc in rows:
        write(48,y,label,18,'B',green)
        for line in simpleSplit(desc,'A',19,635):
            write(270,y,line)
            y-=25
        y-=18
    assert y>65
    for i,line in enumerate(simpleSplit(conclusion,'B',18,850)):
        write(48,85-24*i,line,18,'B')
    write(48,22,'Andrii Kuzmychenko     /     SEC N-PORT     /     2024 Q4',12)
    write(875,22,'%02d'%pdf.getPageNumber(),12,'B')
    pdf.showPage()
slide('Projekt indywidualny','Klasyfikacja instrumentów finansowych',[
('Pytanie','Czy można przypisać kategorię nowemu instrumentowi na podstawie samej nazwy?'),
('Dane','Raporty funduszy SEC N-PORT złożone w IV kwartale 2024 r.'),
('Autor','Andrii Kuzmychenko wybrał temat i cel projektu. Codex przygotował kod, wykonał obliczenia i opracował analizę oraz prezentację.')],
'Na teście model poprawnie sklasyfikował 8 908 z 9 565 instrumentów.')
slide('Problem biznesowy','Które wpisy powinien sprawdzić analityk?',[
('Sytuacja','Nowy wpis w bazie instrumentów nie ma kategorii. Analityk widzi nazwę, która może zawierać tylko nazwę emitenta.'),
('Przykład','CU INC w raporcie oznacza instrument dłużny. Model wskazał akcje. Sama nazwa spółki nie ujawnia rodzaju emisji.'),
('Cel','Porównać jakość podpowiedzi dla trzech klas przy użyciu reguł i dwóch modeli. Punktem odniesienia jest kategoria z raportu.')],
'Rozbieżność wskazuje przypadek do weryfikacji. Sama w sobie nie dowodzi błędu w raporcie.')
slide('Dane','Od pozycji w portfelu do jednej nazwy na kod',[
('5 080 041 pozycji','Tabela FUND_REPORTED_HOLDING. Po filtrze formatu CUSIP pozostało 3 128 698 pozycji i 357 207 różnych kodów.'),
('22 153 konflikty','Wyłączono kody o kilku zgłoszonych kategoriach. Dla każdego pozostałego kodu wybrano najczęstszą oczyszczoną nazwę.'),
('309 990 kodów','Po ograniczeniu do trzech klas i dostępnych opisów wybrano około 1/4 grup według skrótu prefiksu CUSIP.')],
'Próba liczy 75 574 kody. Wyniki nie obejmują instrumentów o sprzecznych etykietach.')
slide('EDA treningu','Akcje stanowią tylko 6,5% treningu',[
('DBT','26 077 instrumentów dłużnych. Mediana długości nazwy wynosi 29 znaków.'),
('ABS-MBS','19 137 papierów zabezpieczonych kredytami hipotecznymi. Mediana wynosi 21 znaków.'),
('EC','3 137 akcji zwykłych. Mediana wynosi 26 znaków.'),
('Powtórzenia','48 351 kodów ma tylko 25 305 różnych nazw. Ten sam opis może dotyczyć wielu emisji.')],
'Trafność ogólna może ukryć błędy dla akcji. Przy wyborze modelu każda klasa ma równą wagę.')
slide('Walidacja','Jak oddzieliliśmy nowe nazwy od znanych?',[
('Grupy','Pierwsze sześć znaków CUSIP łączy powiązane emisje. Skrót grupy wyznacza podział bez korzystania z kategorii.'),
('Nazwy','Usunięto 6 572 rekordy z nazwami powtarzającymi się między częściami. Kod sprawdza rozłączność nazw i prefiksów.'),
('Podział','48 351 rekordów do uczenia, 11 086 do wyboru metody i 9 565 do oceny końcowej. Tylko nazwa trafia do modelu.')],
'Test dotyczy nowych nazw z jednego kwartału. Nie mierzy skuteczności w przyszłych okresach.')
slide('Eksperyment','Trzy sposoby przypisania kategorii',[
('Reguły','Słownik szuka najpierw oznaczeń hipotecznych, potem długu. Gdy nie znajdzie wskazówki, wybiera EC.'),
('TF-IDF','Oba modele uczą się wag fragmentów słów długości 3–4 znaków. Słownik powstaje wyłącznie na treningu.'),
('Regresja logistyczna','Liniowa kombinacja cech określa względne szanse klas.'),
('Liniowy SVM','Szuka liniowych granic o dużym marginesie. Oba modele zwiększają wagę przykładów z mniej licznych klas.')],
'Porównanie dotyczy jednego słownika reguł. Inne reguły mogą osiągnąć lepszy wynik.')
slide('Miary','Jak mierzymy jakość podpowiedzi?',[
('Precyzja','Jaka część wskazań danej klasy zgadza się z raportem?'),
('Pełność','Jaką część instrumentów z danej klasy model rozpoznał?'),
('F1','Średnia harmoniczna precyzji i pełności. Niski wynik jednej z nich obniża F1.'),
('Macro F1','Średnia arytmetyczna F1 trzech klas. Na walidacji wybieramy metodę o największej wartości tej miary.')],
'Trafność to udział wszystkich zgodnych wskazań. Macierz pomyłek pokazuje kierunki błędów.')
slide('Wyniki','Oba modele uzyskały na teście Macro F1 około 0,896',[
('Metoda','Walidacja                         Test'),
('Reguły','0,3911                              0,3927'),
('Regresja logistyczna','0,8690                              0,8959'),
('Liniowy SVM','0,8834                              0,8958') ],
'Wybraliśmy SVM na walidacji. Różnica 0,0001 na teście nie daje podstaw do ogłoszenia przewagi regresji.')
slide('Macierz pomyłek SVM','368 instrumentów dłużnych trafiło do klasy akcji',[
('Raport / predykcja','EC                    DBT                  ABS-MBS'),
('EC','820                   88                     4'),
('DBT','368                   5 433                153'),
('ABS-MBS','1                       43                     2 655'),
('Akcje','Pełność wyniosła 89,9%, ale precyzja tylko 69,0%.') ],
'Z 1 189 wskazań akcji aż 369 odbiegało od raportu. Te wskazania wymagają kontroli.')
slide('Rekomendacja','SVM może podpowiadać kategorię analitykowi',[
('Pilotaż','Zacząć od ręcznego potwierdzania sugestii. Sprawdzić najpierw identyfikator instrumentu w bazie referencyjnej.'),
('Ograniczenia','Próba obejmuje tylko trzy klasy i jeden kwartał. Prefiks CUSIP nie rozdziela wszystkich powiązanych spółek.'),
('Drugi etap','Na nowych raportach zmierzyć czas kontroli i liczbę błędnych akceptacji. Osobno zbadać nazwy z konfliktami kategorii.')],
'Na podstawie obecnych wyników nie można oszacować oszczędności czasu pracy.')
slide('Źródła','Dane, metody i kod',[
('SEC N-PORT','www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets'),
('Kopia Parquet','huggingface.co/datasets/trader298/sec-nport • 2024 Q4. Sprawdzono skrót pliku kopii. Błąd HTTP 403 uniemożliwił porównanie z ZIP-em SEC.'),
('Miary i modele','scikit-learn.org/stable/modules/model_evaluation.html \nscikit-learn.org/stable/modules/feature_extraction.html'),
('Materiały UEP','Uczenie nadzorowane, wykład 4, slajd 47. Szablon raportu z projektu.')],
'Kod i wyniki znajdują się w dołączonym archiwum ZIP. README opisuje sposób odtworzenia eksperymentu.')
pdf.save()
