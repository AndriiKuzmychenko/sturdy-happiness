# Klasyfikacja instrumentów finansowych na podstawie nazw

Uniwersytet Ekonomiczny w Poznaniu, Podstawy sztucznej inteligencji

**Autor projektu** — Andrii Kuzmychenko

[Prezentacja PDF](prezentacja.pdf) · [Kod, dane i analiza w pliku ZIP](https://github.com/AndriiKuzmychenko/sturdy-happiness/raw/refs/heads/main/projekt.zip) · [Plan oceny](PROTOKOL.md)

## Materiały do oceny

Aby zapoznać się z pełną analizą, proszę pobrać i rozpakować plik **projekt.zip**, a następnie otworzyć **analiza.html** w przeglądarce. Plik zawiera opisy, kod, tabele i wykresy. Można go przeglądać bez instalowania Pythona i bez dostępu do internetu.

## Cel projektu

W kartotece funduszu może brakować informacji o rodzaju instrumentu. W projekcie sprawdzono, czy na podstawie samej nazwy można odtworzyć kategorię podaną w raporcie funduszu. Zbadano również, w jakiej kolejności warto weryfikować wpisy, jeżeli czas pozwala na sprawdzenie co piątego z nich.

**Na 12 324 nowych instrumentach uzyskano 93,6% zgodności z raportami.** Przy limicie 2 464 kontroli w pierwszej kolejności wybrano przypadki, w których modelowi najtrudniej było rozróżnić dwie klasy. W ten sposób do kontroli trafiło 568 z 794 rozbieżności (71,5%).

## Dane i zakres analizy

Jeden rekord odpowiada jednemu kodowi CUSIP. Do klasyfikacji wykorzystano wyłącznie opis emisji lub inwestycji z pola `ISSUER_TITLE`. Wyniki porównano z kategorią podaną w polu `ASSET_CAT` formularza N-PORT.

| Oznaczenie | Kategoria w badaniu |
|---|---|
| EC | Akcje zwykłe |
| DBT | Instrumenty dłużne zaklasyfikowane w raporcie jako DBT |
| ABS-MBS | Papiery zabezpieczone kredytami hipotecznymi, stanowiące odrębną kategorię w N-PORT |

Przyjęto, że klasyfikacja odbywa się po zebraniu raportów za dany okres. Dla każdej emisji wybrano najczęściej występującą nazwę po ujednoliceniu pisowni. W przypadku remisu decydowała kolejność alfabetyczna. Wykluczono kody o sprzecznych kategoriach oraz obserwacje bez użytecznego opisu.

### Podział danych

- **IV kwartał 2024 r.** Na podstawie skrótu pierwszych sześciu znaków [CUSIP](https://www.cusip.com/identifiers.html?section=CUSIP) wybrano około jednej czwartej grup emisji. Z walidacji i testu usunięto 6 572 wpisy o nazwach występujących już w innych częściach danych. Do uczenia pozostało 48 351 kodów, do walidacji 11 086, a do testu wewnętrznego 9 565.
- **IV kwartał 2025 r.** Do testu zewnętrznego włączono 12 324 kody. Ani ich prefiksy, ani wybrane nazwy po ujednoliceniu pisowni nie występowały w całej tabeli z IV kwartału 2024 r. Rozdzielenie prefiksów nie gwarantuje rozdzielenia wszystkich spółek z tej samej grupy kapitałowej.

Wyniki pilotażu z 2024 r. były już znane, dlatego przed oceną danych z 2025 r. zapisano [plan testu zewnętrznego](https://github.com/AndriiKuzmychenko/sturdy-happiness/blob/9e9d059e908ddeb164afed45220bbe38dfa6ac41/PROTOKOL.md). Zachowano pierwotny wybór modelu i jego ustawienia.

## Porównanie metod

Do wyboru metody wykorzystano **Macro F1**. Jest to średnia wartości F1 dla trzech klas. Każda klasa ma w niej jednakową wagę, choć akcje stanowią jedynie 6,5% zbioru uczącego.

| Metoda | Walidacja 2024 | Test wewnętrzny 2024 | Test zewnętrzny 2025 |
|---|---:|---:|---:|
| Zawsze DBT | 0,2542 | 0,2558 | 0,2550 |
| Reguły ręczne | 0,3911 | 0,3927 | 0,4323 |
| Słownik ze zbioru uczącego | 0,8105 | 0,8171 | 0,7231 |
| Regresja logistyczna | 0,8690 | 0,8959 | 0,9042 |
| **Liniowy SVM** | **0,8834** | **0,8958** | **0,9128** |

Na walidacji najwyższy wynik uzyskano dla liniowego SVM. W teście wewnętrznym wyniki obu modeli były niemal identyczne. W teście zewnętrznym SVM poprawnie rozpoznał 11 530 instrumentów. Najniższą precyzję odnotowano dla akcji. Spośród 1 416 wskazań tej klasy 1 183 zgadzały się z raportem.

Wynik sprawdzono również po nadaniu każdej unikalnej nazwie łącznej wagi 1. W tym wariancie Macro F1 dla SVM wyniosło 0,9129. Powtórzenia nazw miały więc niewielki wpływ na wynik zewnętrzny.

## Które wpisy warto sprawdzić w pierwszej kolejności?

Dla każdego wpisu obliczono różnicę między dwoma najwyższymi wynikami SVM. Mała różnica oznacza, że model przypisał dwóm klasom zbliżone wyniki. Takie przypadki uzyskały pierwszeństwo. Różnica służy wyłącznie do ustalenia kolejności kontroli.

Przyjęto limit 20% wpisów i zaokrąglono liczbę kontroli w dół do 2 464. W każdym wariancie oceniano te same wskazania SVM. Dla dwóch metod z losowaniem podano wartości oczekiwane.

| Kolejność kontroli | Rozbieżności objęte kontrolą | Pozostałe rozbieżności |
|---|---:|---:|
| Losowanie z całej próby | 158,75 | 635,25 |
| Najpierw wskazania EC, potem losowanie | 286,90 | 507,10 |
| Od najmniejszej różnicy wyników SVM | **568** | **226** |

**Rekomendacja.** Warto przeprowadzić pilotaż, w którym SVM podpowiada kolejność kontroli, a analityk weryfikuje kategorie w niezależnym źródle. Poza kolejką pozostało 226 rozbieżności, dlatego część pozostałych pozycji również powinna podlegać kontroli losowej. Nie zmierzono oszczędności czasu ani kosztów.

## Przebieg analizy

1. [Analiza eksploracyjna danych](01_eda.ipynb) obejmuje jakość danych, liczebność klas i powtarzalność nazw.
2. [Podział danych](02_split.ipynb) wyjaśnia ryzyko zapamiętania nazw i sposób sprawdzenia rozłączności prób.
3. [Walidacja](03_validation.ipynb) przedstawia sposób budowy słownika, cechy tekstowe i porównanie metod.
4. [Ocena końcowa](04_test.ipynb) zawiera macierz pomyłek, analizę rozbieżności i ocenę kolejności kontroli.

## Instrukcja odtworzenia obliczeń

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

## Źródła i ograniczenia

Dane pochodzą z [SEC Form N-PORT Data Sets](https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets). Opis tabeli `FUND_REPORTED_HOLDING` podano w punkcie 5.10 [dokumentacji SEC](https://www.sec.gov/files/nport_readme.pdf). Kwartał określa wydanie danych. Daty wyceny poszczególnych pozycji mogą się różnić.

Po błędzie HTTP 403 przy próbie pobrania archiwum SEC wykorzystano [publiczną kopię Parquet](https://huggingface.co/datasets/trader298/sec-nport/tree/a9ace4083d364415e6e558c3514d9e6aa3519519/FUND_REPORTED_HOLDING). [Opis konwersji](https://github.com/ak2k/sec-nport) oraz sumy SHA-256 pozwalają zidentyfikować użyte pliki. Potwierdzono zgodność z metadanymi kopii. Nie porównano jej rekord po rekordzie z archiwami SEC.

Skrypt [prepare.py](prepare.py) pobiera łącznie około 427 MB, sprawdza sumy kontrolne i odtwarza obie próby. Jeżeli pliki próbek już istnieją, porównuje ich treść z odtworzonymi danymi. Liczebności na poszczególnych etapach zapisano w [tabeli audytu](results/audit.csv).

Wyniki dotyczą wyłącznie kodów z jednoznaczną kategorią w obrębie trzech badanych klas. Na podstawie dwóch różnych prób nie można stwierdzić, czy jakość klasyfikacji rośnie w czasie. W dalszych pracach warto uwzględnić powiązanie z kartoteką instrumentów, obsługę innych kategorii oraz pomiar czasu weryfikacji.

## Zakres pracy

Projekt przygotowano indywidualnie. Temat i cel badania wybrano samodzielnie. Do przygotowania kodu, wykonania obliczeń oraz opracowania analizy i prezentacji wykorzystano narzędzie Codex. Układ i grafiki prezentacji pochodzą z szablonu UEP udostępnionego na zajęciach.
