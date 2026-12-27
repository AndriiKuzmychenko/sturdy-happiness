# Klasyfikacja instrumentów finansowych na podstawie nazw

**Które propozycje modelu analityk powinien sprawdzić najpierw?**

Po zakończeniu kwartału analityk uzupełnia listę inwestycji funduszu. Gdy kod instrumentu prowadzi do wiarygodnej kartoteki, wystarczy pobrać z niej kategorię. Co zrobić, jeśli dopasowanie po kodzie się nie udało, a dostępna jest tylko nazwa?

W symulacji model proponował jedną z trzech kategorii i ustawiał wpisy w kolejności do sprawdzenia. Analityk mógł skontrolować najwyżej 20% z 12 324 wpisów. **W pierwszych 2 464 pozycjach znalazło się 568 z 794 rozbieżności z raportami funduszy (71,5%).** Przy losowym wyborze tej samej liczby wpisów oczekiwano około 159 rozbieżności.

**[Wszystkie cztery notatniki na jednej stronie](Notatniki.md)** · [Raport PDF](prezentacja.pdf) · [Kod i dane w ZIP](https://github.com/AndriiKuzmychenko/sturdy-happiness/raw/refs/heads/main/projekt.zip)

[Pola w plikach](#pola-w-plikach) · [Słownik skrótów](#słownik-skrótów) · [Wyniki](#wyniki) · [Uruchomienie](#uruchomienie)

Andrii Kuzmychenko · Uniwersytet Ekonomiczny w Poznaniu · Podstawy sztucznej inteligencji

## Jak wygląda decyzja analityka?

W teście ukryto znane kategorie. Model zobaczył same nazwy i każdej z trzech kategorii przyznał punkty. Wybrał najwyżej ocenioną. **Im bliżej siebie były dwa najlepsze wyniki, tym wcześniej wpis trafiał do kontroli.** Dopiero potem porównano propozycje z raportami.

| Miejsce w kolejce | Nazwa | Propozycja modelu | Zapis funduszu | W limicie 2 464? |
|---:|---|---|---|---|
| 113 | ALEANNA INC | Instrument dłużny | Akcja | Tak |
| 543 | FIGMA INC | Akcja | Akcja | Tak |
| 3 547 | FANNIE MAE POOL FN DD1888 | Papier hipoteczny | Instrument dłużny | Nie |

W pierwszym przypadku kontrola objęłaby rozbieżność. W drugim analityk poświęciłby czas na sprawdzenie zgodnej odpowiedzi. W trzecim rozbieżność pozostałaby poza kolejką. [Dane do przykładu](results/examples.csv) pochodzą z pełnego testu z 2025 r.

## Po co model, skoro fundusz już podał odpowiedź?

Jeśli obie tabele mają kategorię i wspólny kod, wystarczy bezpośrednio porównać wpisy. W badaniu odpowiedź funduszu służyła do nauki na starszych danych oraz do oceny prognoz na nowych. **Rozbieżność to różnica między prognozą a zapisem funduszu.** O tym, która kategoria jest właściwa, może rozstrzygnąć np. dokumentacja emisji.

**To symulacja.** W źródle z IV kwartału 2024 r. kategorii brakowało w 440 wierszach, a w wydaniu z IV kwartału 2025 r. w ośmiu. Żaden z nich nie miał użytecznej nazwy. [Kontrola kompletności](results/audit.csv) pokazuje, dlaczego na potrzeby testu zasłonięto znane odpowiedzi. Wynik nie określa skuteczności na rzeczywistych brakach u konkretnego pracodawcy.

Przykład z praktyki opisuje [europejski nadzór nad rynkiem papierów wartościowych (ESMA, s. 32 pliku PDF)](https://www.esma.europa.eu/sites/default/files/library/ESMA50-165-2391_MMF_market_2023.pdf#page=32). W raportach funduszy rynku pieniężnego stwierdzono m.in. nieprawidłowe oznaczenia sektora emitenta. Do weryfikacji wykorzystywano identyfikatory i dane z innych źródeł. To przykład potrzeby kontroli jakości danych. Projekt bada inne pole, czyli rodzaj instrumentu.

## Pola w plikach

Fundusze przekazują informacje o swoich inwestycjach w formularzu **N-PORT**. Publiczne dane udostępnia amerykańska komisja nadzorująca rynek papierów wartościowych (**SEC**). W [tabeli pozycji portfeli](https://www.sec.gov/files/nport_readme.pdf#page=18) jeden wiersz opisuje pozycję z jednego raportu. Ten sam instrument może wystąpić w wielu raportach.

Z 22 kolumn tabeli `FUND_REPORTED_HOLDING` wykorzystano trzy. Poniżej pokazano, jak z rzeczywistego wpisu przygotowano dane do badania.

| Pole w raporcie | Wartość w raporcie | Kolumna w pliku projektu | Do czego służy? |
|---|---|---|---|
| `ISSUER_CUSIP` | `316841105` | `grp` → `29a66f2a…` | Kod pozwala połączyć wpisy o tym samym instrumencie. Z jego pierwszych sześciu znaków powstaje klucz grupy do podziału danych. |
| `ISSUER_TITLE` | `Figma Inc` | `title` → `FIGMA INC` | Opis inwestycji po ujednoliceniu pisowni. **Tylko tę kolumnę otrzymuje model przy przewidywaniu.** |
| `ASSET_CAT` | `EC` | `category` → `EC` | Kategoria podana przez fundusz. Podczas nauki model poznaje powiązanie nazwy z kategorią. W teście kategorię ujawnia się dopiero przy ocenie. |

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
    A["Wpis z testu"] --> B["grp · grupa kodów"]
    A --> C["title · ALEANNA INC"]
    A --> D["category · odpowiedź ukryta"]
    B --> E["Kontrola podziału danych"]
    C --> F["Model proponuje dług"]
    F --> G["Miejsce 113 w kolejce"]
    G --> H["Porównanie po ustaleniu kolejności"]
    D -->|Akcja| H
    H --> I["Rozbieżność do wyjaśnienia"]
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

**Których instrumentów dotyczy wynik?** W wydaniu z 2025 r. po wstępnym wyborze pozostało 320 550 instrumentów z użyteczną nazwą i jedną z trzech zgodnie raportowanych kategorii. Tylko 12 324 z nich (3,8%) spełniły oba warunki nowości względem wydania z 2024 r. W całej tabeli z 2024 r. nie wystąpiła wcześniej ani ich nazwa, ani grupa kodów.

**Dlaczego nie wystarczyło losowanie wierszy?** W zbiorze uczącym na 48 351 instrumentów przypadało tylko 25 305 różnych nazw. Ten sam opis mógłby trafić do nauki i do testu. Model mógłby go wtedy zapamiętać.

Z wydania z 2024 r. wybrano około jednej czwartej grup. Całe grupy przydzielono do jednej części danych, a z walidacji i testu usunięto 6 572 wpisy z powtarzającymi się między częściami nazwami. Różne grupy kodów i różne nazwy nadal mogą dotyczyć spółek powiązanych kapitałowo.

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

**Zgodność w teście z 2025 r.** W 11 530 z 12 324 przypadków model wskazał kategorię z raportu (93,6%). Pozostałe 794 odpowiedzi to rozbieżności.

**Przykład dla akcji w 2025 r.** Spośród 1 416 wskazań modelu „akcja” z raportem zgadzały się 1 183. To **precyzja** (83,5%). Fundusze zgłosiły łącznie 1 364 akcje, z których model rozpoznał te same 1 183. To **pełność** (86,7%). [Definicje miar](https://scikit-learn.org/stable/modules/model_evaluation.html#classification-metrics) i [wyniki dla każdej kategorii](results/by_class.csv) pozwalają sprawdzić obliczenia.

## Kolejność kontroli

W [czwartym notatniku](04_test.ipynb) porównano trzy sposoby wyboru pozycji do sprawdzenia. Założono, że można skontrolować najwyżej 20% z 12 324 wpisów. Po zaokrągleniu w dół daje to 2 464 miejsca. Kolejność zależy od samych wyników modelu. Różnica 0,078 punktu dla ALEANNA INC nie oznacza 7,8% ryzyka błędu.

| Które wpisy wybrano? | Ile z 794 rozbieżności trafiło do kontroli? |
|---|---:|
| Losowe wpisy | Średnio 159 |
| Najpierw wszystkie wskazania „akcja”, pozostałe losowo | Średnio 287 |
| Najpierw wpisy o najbardziej zbliżonych wynikach | **568** |

W dwóch pierwszych wariantach podano zaokrąglone wartości oczekiwane. W trzecim wybrano **71,5% wszystkich rozbieżności** (568 z 794). Wśród samych sprawdzonych wpisów rozbieżności stanowiły **23,1%** (568 z 2 464).

## Jak sprawdzić przydatność modelu w pracy analityka?

1. **Ustalić zakres.** Do pilotażu warto wybrać zestawienie obejmujące tylko trzy badane rodzaje inwestycji. Jeśli po sprawdzeniu kodu nadal brakuje kategorii, do modelu trafia nazwa. Model zawsze wskaże jedną z trzech klas, nawet gdy instrument jest innego rodzaju.
2. **Porównać pracę z modelem i bez niego.** Podobne przypadki należy losowo podzielić między obie procedury. Analityk potwierdza kategorię w niezależnym źródle, np. w dokumentacji emisji. Przy tym samym czasie pracy warto porównać liczbę poprawnie uzupełnionych wpisów i liczbę potwierdzonych pomyłek.
3. **Powtórzyć ocenę w kolejnym kwartale.** Spadek jakości dla jednej z kategorii może być niewidoczny w łącznym wyniku. Dlatego oprócz Macro F1 warto śledzić precyzję i pełność każdej klasy oraz sprawdzać losową próbę wpisów spoza kolejki.

**Ograniczenia.** Poza kolejką pozostało 226 rozbieżności. Kody o sprzecznych kategoriach oraz wpisy bez użytecznej nazwy wymagają osobnej obsługi. W badaniu nie mierzono oszczędności czasu ani kosztów.

## Uruchomienie

**W przeglądarce** można otworzyć [wszystkie notatniki z wynikami i wykresami](Notatniki.md) lub wybrać pojedynczy plik Jupyter poniżej. Kod każdej komórki można rozwinąć na wspólnej stronie.

**Bez internetu** proszę rozpakować `projekt.zip` i otworzyć `analiza.html`. Na początku strony można wybrać jeden z czterech notatników, przejrzeć całą analizę albo porównać trzy propozycje modelu z zapisami funduszy. Do czytania wystarczy przeglądarka.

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

W systemach macOS i Linux ścieżka do interpretera to `.venv/bin/python`. Skrypt [experiment.py](experiment.py) zapisuje [tabele wynikowe](results). Do odtworzenia całego pakietu po obliczeniach służą kolejno `build_notebooks.py`, `build_pdf.py` i `package.py`. Wszystkie trzy skrypty korzystają z tego samego interpretera.

| Plik | Przeznaczenie |
|---|---|
| `build_notebooks.py` | Wykonanie czterech notatników w osobnych jądrach Pythona i zapis wyników |
| `build_pdf.py` | Odtworzenie prezentacji dla dołączonych danych w układzie szablonu UEP |
| `package.py` | Odtworzenie strony z notatnikami, wykresów oraz plików HTML w ZIP |
| `prepare.py` | Opcjonalne odtworzenie i sprawdzenie próbek z archiwów SEC |

</details>

## Źródła i zakres pracy

Dane pochodzą z [SEC Form N-PORT Data Sets](https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets). Opis tabeli `FUND_REPORTED_HOLDING` podano w punkcie 5.10 [dokumentacji SEC](https://www.sec.gov/files/nport_readme.pdf). Kwartał określa wydanie danych. Daty wyceny poszczególnych pozycji mogą się różnić.

Z tabeli `FUND_REPORTED_HOLDING.tsv` w obu archiwach odczytano łącznie **10 185 547 pozycji**. Zapis kolejnych etapów selekcji zawiera [tabela audytu](results/audit.csv).

| Archiwum SEC | Pozycje w raportach | Instrumenty w pliku projektu | Plik |
|---|---:|---:|---|
| `2024q4_nport.zip` | 5 080 041 | 75 574 | `sample.csv.gz` |
| `2025q4_nport.zip` | 5 105 506 | 12 324 | `external.csv.gz` |

<details>
<summary>Jak odtworzyć próbki z archiwów SEC?</summary>

Do analizy wystarczą dwie próbki dołączone do projektu. Aby sprawdzić ich pochodzenie, proszę pobrać ze [strony SEC](https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets) wydania **2024 Q4** i **2025 Q4**, umieścić oba pliki ZIP bez rozpakowywania w katalogu `data/sec` i wykonać poniższe polecenie po instalacji bibliotek.

~~~powershell
.\.venv\Scripts\python.exe prepare.py
~~~

Jeśli archiwa znajdują się w innym katalogu, można podać jego ścieżkę jako argument `--archives "ścieżka do katalogu"`. Skrypt [prepare.py](prepare.py) sprawdza sumy kontrolne SHA-256, odczytuje potrzebne kolumny jako tekst i porównuje każdy wiersz z dołączonymi próbkami. Jeśli pliki próbek nie istnieją, tworzy je od początku.

</details>

[Opis identyfikatora CUSIP](https://www.cusip.com/identifiers.html?section=CUSIP) · [Kody kategorii](https://sec-api.io/docs/n-port-data-api) · [Plan zapisany przed testem](https://github.com/AndriiKuzmychenko/sturdy-happiness/blob/9e9d059e908ddeb164afed45220bbe38dfa6ac41/PROTOKOL.md)

Projekt przygotowano indywidualnie. Temat i cel badania wybrano samodzielnie. Do przygotowania kodu, wykonania obliczeń oraz opracowania analizy i prezentacji wykorzystano narzędzie Codex. Układ i grafiki prezentacji pochodzą z szablonu UEP udostępnionego na zajęciach.
