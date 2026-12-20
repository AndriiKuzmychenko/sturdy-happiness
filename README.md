# Klasyfikacja instrumentów finansowych na podstawie nazw

Andrii Kuzmychenko · Uniwersytet Ekonomiczny w Poznaniu · Podstawy sztucznej inteligencji

[Raport PDF](prezentacja.pdf) · [Kod i dane w ZIP](https://github.com/AndriiKuzmychenko/sturdy-happiness/raw/refs/heads/main/projekt.zip) · [Pola w plikach](#pola-w-plikach) · [Słownik skrótów](#słownik-skrótów) · [Wyniki](#wyniki) · [Uruchomienie](#uruchomienie)

## Co można odczytać z samej nazwy?

Fundusz prowadzi listę swoich inwestycji. Przy jednej z nich widnieje nazwa `FIGMA INC`, ale brakuje informacji o rodzaju inwestycji. Czy fundusz kupił akcję, czyli udział w spółce, czy na przykład obligację, czyli pożyczył pieniądze emitentowi?

W badaniu zasymulowano taki brak. W raportach funduszy kategorie były znane. Na czas przewidywania ukryto je, a potem porównano odpowiedzi modelu z zapisami w raportach.

| Nazwa widoczna dla modelu | Odpowiedź modelu | Zapis w raporcie funduszu |
|---|---|---|
| `FIGMA INC` | Akcja zwykła | Akcja zwykła |
| `ALEANNA INC` | Instrument dłużny | Akcja zwykła |

Oba przykłady pochodzą z testu z 2025 r. W drugim przypadku odpowiedzi się różnią. Taki wpis warto sprawdzić w dodatkowym źródle. Sama rozbieżność nie przesądza, kto się pomylił.

**Wynik w skrócie.** W 11 530 z 12 324 przypadków model wskazał tę samą kategorię co fundusz (93,6%). Gdyby można było sprawdzić tylko co piąty wpis, od których warto zacząć? [Porównanie trzech sposobów wyboru](#kolejność-kontroli) pokazuje, ile rozbieżności dałoby się w ten sposób znaleźć.

## Pola w plikach

Fundusze przekazują informacje o swoich inwestycjach w formularzu **N-PORT**. Publiczne dane udostępnia amerykańska komisja nadzorująca rynek papierów wartościowych (**SEC**). W [tabeli pozycji portfeli](https://www.sec.gov/files/nport_readme.pdf#page=18) jeden wiersz opisuje pozycję z jednego raportu. Ten sam instrument może wystąpić w wielu raportach.

Z 22 kolumn tabeli `FUND_REPORTED_HOLDING` wykorzystano trzy. Poniżej pokazano, jak z rzeczywistego wpisu przygotowano dane do badania.

| Pole w raporcie | Wartość w raporcie | Kolumna w pliku projektu | Do czego służy? |
|---|---|---|---|
| `ISSUER_CUSIP` | `316841105` | `grp` → `29a66f2a…` | Kod pozwala połączyć wpisy o tym samym instrumencie. Z jego pierwszych sześciu znaków powstaje klucz grupy do podziału danych. |
| `ISSUER_TITLE` | `Figma Inc` | `title` → `FIGMA INC` | Opis inwestycji po ujednoliceniu pisowni. **Tylko tę kolumnę otrzymuje model przy przewidywaniu.** |
| `ASSET_CAT` | `EC` | `category` → `EC` | Kategoria podana przez fundusz. Podczas nauki jest przykładem prawidłowej odpowiedzi, a podczas testu służy do oceny. |

W wydaniu z IV kwartału 2025 r. kod `316841105` pojawił się **169 razy w 11 wariantach pisowni**. Po zamianie liter na wielkie i usunięciu różnic w interpunkcji najczęstszą nazwą była `FIGMA INC` (84 wystąpienia). Do testu trafił jeden wiersz dla tego instrumentu.

Oba pliki danych, [sample.csv.gz](sample.csv.gz) i [external.csv.gz](external.csv.gz), to skompresowane tabele tekstowe. Tak wygląda pełny wiersz po rozpakowaniu drugiego pliku, razem z nagłówkiem.

~~~csv
grp,title,category
29a66f2a8573e5b8cefc2f63ce2da7c4,FIGMA INC,EC
~~~

`grp` może się powtarzać, gdy kilka instrumentów ma wspólne pierwsze sześć znaków kodu. Kwota inwestycji, waluta i udział w portfelu pozostają poza modelem.

## Jak powstaje odpowiedź?

```mermaid
flowchart TD
    A["Wiersz z pliku testowego"] --> B["grp · grupa instrumentów"]
    A --> C["title · FIGMA INC"]
    A --> D["category · akcja według funduszu"]
    B --> E["Sprawdzenie podziału danych"]
    C --> F["Model wskazuje akcję"]
    F --> G["Porównanie odpowiedzi"]
    D --> G
    G --> H["W tym przykładzie obie odpowiedzi są zgodne"]
```

## Słownik skrótów

| Skrót w danych lub kodzie | Znaczenie |
|---|---|
| **SEC** | U.S. Securities and Exchange Commission. Amerykański urząd, który publikuje dane z raportów funduszy. |
| **N-PORT** | Nazwa formularza, w którym fundusze wykazują m.in. skład portfela. |
| **CUSIP** | Dziewięcioznakowy identyfikator instrumentu. Pozwala rozpoznać tę samą emisję pod różnymi nazwami. |
| **EC** | Akcje zwykłe. Akcja daje udział w spółce. |
| **DBT** | Instrumenty dłużne, np. obligacje. Emitent zobowiązuje się do spłaty długu. |
| **ABS-MBS** | Papiery zabezpieczone kredytami hipotecznymi. Spłaty kredytów stanowią źródło wypłat. W formularzu mają własną kategorię, odrębną od DBT. |
| **EDA** | Analiza eksploracyjna danych. Sprawdza się m.in. braki, powtórzenia i liczebność kategorii. |
| **TF-IDF** | Sposób zamiany tekstu na liczby. Fragment nazwy obecny w niemal każdym opisie dostaje mniejszą wagę niż fragment charakterystyczny dla niewielu opisów. |
| **SVM** | Maszyna wektorów nośnych (ang. *support vector machine*). Model uczy się rozdzielać kategorie na podstawie przykładów. |
| **F1 i Macro F1** | F1 to średnia harmoniczna precyzji i pełności dla jednej kategorii. Macro F1 to średnia wyników F1, w której każda kategoria liczy się tak samo. |

## Jak podzielono dane?

W każdym wydaniu pozostawiono po jednym wierszu na kod instrumentu. Pominięto m.in. kody z różnymi kategoriami w raportach oraz wpisy bez użytecznej nazwy. Przy remisie między najczęstszymi nazwami decydowała kolejność alfabetyczna. Kwartał określa wydanie danych.

| Etap | Wydanie | Liczba instrumentów | Zastosowanie |
|---|---|---:|---|
| Uczenie | IV kw. 2024 | 48 351 | Nauka związku między nazwami i kategoriami |
| Walidacja | IV kw. 2024 | 11 086 | Wybór metody |
| Test wewnętrzny | IV kw. 2024 | 9 565 | Sprawdzenie wyboru na odłożonych danych z tego samego wydania |
| Test zewnętrzny | IV kw. 2025 | 12 324 | Ocena na nowych nazwach i grupach instrumentów |

**Dlaczego nie wystarczyło losowanie wierszy?** W zbiorze uczącym na 48 351 instrumentów przypadało tylko 25 305 różnych nazw. Ten sam opis mógłby trafić do nauki i do testu. Model mógłby go wtedy zapamiętać.

Z wydania z 2024 r. wybrano około jednej czwartej grup. Całe grupy przydzielono do jednej części danych, a z walidacji i testu usunięto 6 572 wpisy z powtarzającymi się między częściami nazwami. W teście z 2025 r. pominięto każdy instrument, którego grupę **lub** ujednoliconą nazwę znaleziono w pełnej tabeli z 2024 r. Takie kryterium nadal dopuszcza podobne nazwy i spółki powiązane kapitałowo.

## Wyniki

Sprawdzono pięć sposobów przypisywania kategorii. Najprostszy zawsze wybiera najliczniejszą kategorię. Reguły ręczne szukają z góry ustalonych słów, a słownik korzysta ze słów typowych dla kategorii w danych uczących. Dwa modele uczą się też na fragmentach słów o długości trzech i czterech znaków. Słownik i sposób nadawania wag fragmentom tekstu (TF-IDF) ustalono wyłącznie na danych uczących.

**Dlaczego Macro F1?** Akcje stanowiły tylko 6,5% zbioru uczącego. Sama trafność, czyli odsetek zgodnych odpowiedzi, mogłaby ukryć trudności z ich rozpoznawaniem. W Macro F1 każda z trzech kategorii odpowiada za jedną trzecią wyniku. Im bliżej 1, tym lepiej.

| Metoda | Walidacja 2024 | Test wewnętrzny 2024 | Test zewnętrzny 2025 |
|---|---:|---:|---:|
| Zawsze instrument dłużny | 0,2542 | 0,2558 | 0,2550 |
| Reguły ręczne | 0,3911 | 0,3927 | 0,4323 |
| Słownik ze zbioru uczącego | 0,8105 | 0,8171 | 0,7231 |
| Regresja logistyczna | 0,8690 | 0,8959 | 0,9042 |
| **Liniowa maszyna wektorów nośnych (SVM)** | **0,8834** | **0,8958** | **0,9128** |

**Wybór modelu.** Na walidacji wygrał liniowy SVM. W teście wewnętrznym regresja uzyskała nieznacznie lepszy wynik. Zgodnie z [planem oceny](PROTOKOL.md) przed testem z 2025 r. zachowano wcześniejszy wybór i ustawienia. Różne warunki doboru prób utrudniają porównanie lat.

**Przykład dla akcji w 2025 r.** Spośród 1 416 wskazań modelu „akcja” z raportem zgadzały się 1 183. To **precyzja** (83,5%). Fundusze zgłosiły łącznie 1 364 akcje, z których model rozpoznał te same 1 183. To **pełność** (86,7%). [Definicje miar](https://scikit-learn.org/stable/modules/model_evaluation.html#classification-metrics) i [wyniki dla każdej kategorii](results/by_class.csv) pozwalają sprawdzić obliczenia.

## Kolejność kontroli

Model przyznaje każdej kategorii wynik. Gdy dwa najlepsze wyniki są bliskie, trudniej wskazać jedną odpowiedź. Takie wpisy skierowano do kontroli w pierwszej kolejności. Kolejność ustalono przed porównaniem odpowiedzi z raportami.

Przy limicie 20% z 12 324 wpisów można sprawdzić 2 464. We wszystkich wariantach oceniano te same wskazania SVM. W [czwartym notatniku](04_test.ipynb) odtworzono też oba przykłady z początku opisu. `ALEANNA INC` zajęła 113. miejsce, a `FIGMA INC` zajęła 543. miejsce. Oba wpisy trafiłyby do kontroli, choć tylko w jednym wystąpiła rozbieżność.

| Które wpisy wybrano? | Ile z 794 rozbieżności trafiło do kontroli? |
|---|---:|
| Losowe wpisy | Średnio 159 |
| Najpierw wszystkie wskazania „akcja”, pozostałe losowo | Średnio 287 |
| Najpierw wpisy o najbardziej zbliżonych wynikach | **568** |

W dwóch pierwszych wariantach podano zaokrąglone wartości oczekiwane. W trzecim wybrano **71,5% wszystkich rozbieżności** (568 z 794). Wśród samych sprawdzonych wpisów rozbieżności stanowiły **23,1%** (568 z 2 464).

**Rekomendacja.** W pilotażu warto powierzyć modelowi ustalanie kolejności, a analitykowi potwierdzanie kategorii w niezależnym źródle. Poza wybraną grupą pozostało 226 rozbieżności. Dlatego warto sprawdzać także losową próbę pozostałych wpisów i mierzyć czas pracy. W badaniu nie mierzono oszczędności.

## Uruchomienie

Aby przejrzeć obliczenia bez instalowania Pythona, proszę pobrać i rozpakować **projekt.zip**, a następnie otworzyć **analiza.html** w przeglądarce. Plik działa bez internetu.

1. [Analiza eksploracyjna danych](01_eda.ipynb) obejmuje jakość danych, liczebność klas i powtarzalność nazw.
2. [Podział danych](02_split.ipynb) wyjaśnia ryzyko zapamiętania nazw i sposób sprawdzenia rozłączności prób.
3. [Walidacja](03_validation.ipynb) przedstawia sposób budowy słownika, cechy tekstowe i porównanie metod.
4. [Ocena końcowa](04_test.ipynb) zawiera macierz pomyłek, analizę rozbieżności i ocenę kolejności kontroli.

<details>
<summary>Odtworzenie obliczeń w Pythonie</summary>

Do samodzielnego uruchomienia analizy potrzebny jest Python 3.13. W systemie Windows proszę otworzyć PowerShell w katalogu rozpakowanego projektu i wykonać poniższe polecenia. Instalacja bibliotek wymaga połączenia z internetem. Obie próby danych dołączono do archiwum.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe experiment.py
.\.venv\Scripts\python.exe -m pytest -q
~~~

W systemach macOS i Linux ścieżka do interpretera to `.venv/bin/python`. Skrypt [experiment.py](experiment.py) zapisuje [tabele wynikowe](results). Dodatkowe skrypty można uruchomić tym samym interpreterem.

| Plik | Przeznaczenie |
|---|---|
| `build_notebooks.py` | Wykonanie czterech notatników w osobnych jądrach Pythona i zapis wyników |
| `build_pdf.py` | Odtworzenie prezentacji dla dołączonych danych w układzie szablonu UEP |
| `package.py` | Przygotowanie dokumentu HTML oraz archiwum ZIP |
| `prepare.py` | Opcjonalne pobranie pełnych tabel i sprawdzenie zgodności próbek |

</details>

## Źródła i zakres pracy

Dane pochodzą z [SEC Form N-PORT Data Sets](https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets). Opis tabeli `FUND_REPORTED_HOLDING` podano w punkcie 5.10 [dokumentacji SEC](https://www.sec.gov/files/nport_readme.pdf). Kwartał określa wydanie danych. Daty wyceny poszczególnych pozycji mogą się różnić.

Po błędzie HTTP 403 przy próbie pobrania archiwum SEC wykorzystano [publiczną kopię Parquet](https://huggingface.co/datasets/trader298/sec-nport/tree/a9ace4083d364415e6e558c3514d9e6aa3519519/FUND_REPORTED_HOLDING). [Opis konwersji](https://github.com/ak2k/sec-nport) oraz sumy SHA-256 pozwalają zidentyfikować użyte pliki. Potwierdzono zgodność z metadanymi kopii. Nie porównano jej rekord po rekordzie z archiwami SEC.

Skrypt [prepare.py](prepare.py) pobiera łącznie około 427 MB, sprawdza sumy kontrolne i odtwarza obie próby. Jeżeli pliki próbek już istnieją, porównuje ich treść z odtworzonymi danymi. Liczebności na poszczególnych etapach zapisano w [tabeli audytu](results/audit.csv).

[Opis identyfikatora CUSIP](https://www.cusip.com/identifiers.html?section=CUSIP) · [Kody kategorii](https://sec-api.io/docs/n-port-data-api) · [Plan zapisany przed testem](https://github.com/AndriiKuzmychenko/sturdy-happiness/blob/9e9d059e908ddeb164afed45220bbe38dfa6ac41/PROTOKOL.md)

Projekt przygotowano indywidualnie. Temat i cel badania wybrano samodzielnie. Do przygotowania kodu, wykonania obliczeń oraz opracowania analizy i prezentacji wykorzystano narzędzie Codex. Układ i grafiki prezentacji pochodzą z szablonu UEP udostępnionego na zajęciach.
