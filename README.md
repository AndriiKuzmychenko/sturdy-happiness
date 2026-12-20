# Klasyfikacja instrumentów finansowych na podstawie nazw

**Czy analityk, który może sprawdzić tylko co piąty wpis, znajdzie większość rozbieżności?** W teście z IV kwartału 2025 r. uszeregowanie wpisów według niepewności liniowego SVM pozwoliło objąć kontrolą **568 z 794 rozbieżności (71,5%)**. Losowa kontrola tej samej liczby wpisów objęłaby średnio około 159.

[Prezentacja PDF](prezentacja.pdf) · [Pobierz pakiet z kodem i danymi](https://github.com/AndriiKuzmychenko/sturdy-happiness/raw/refs/heads/main/projekt.zip) · [Protokół oceny](PROTOKOL.md)

## Co przewiduje model?

Po zakończeniu kwartału analityk uzupełnia kartotekę instrumentów. Do dyspozycji ma opis emisji (ISSUER_TITLE). Model wskazuje jedną z trzech kategorii zgłoszonych przez fundusze w polu ASSET_CAT formularza N-PORT.

| Oznaczenie | Kategoria w badaniu |
|---|---|
| EC | Akcje zwykłe |
| DBT | Instrumenty dłużne w kategorii DBT |
| ABS-MBS | Papiery zabezpieczone kredytami hipotecznymi, wydzielone w klasyfikacji N-PORT |

Jeden rekord odpowiada jednemu kodowi CUSIP. Weryfikujemy zgodność z raportem. Rozbieżność może wynikać z błędu modelu, niejednoznacznego opisu lub sposobu raportowania. Ostateczne rozstrzygnięcie wymaga niezależnego źródła.

## Porównanie metod

Wynikiem jest Macro F1, czyli średnia F1 z trzech klas. Większa wartość jest lepsza.

| Metoda | Walidacja 2024 | Test 2024 | Test zewnętrzny 2025 |
|---|---:|---:|---:|
| Zawsze DBT | 0,2542 | 0,2558 | 0,2550 |
| Proste reguły | 0,3911 | 0,3927 | 0,4323 |
| Słownik słów z treningu | 0,8105 | 0,8171 | 0,7231 |
| Regresja logistyczna | 0,8690 | 0,8959 | 0,9042 |
| **Liniowy SVM** | **0,8834** | **0,8958** | **0,9128** |

Wybór SVM wynika z walidacji. Wyniki pilotażu 2024 były już znane, więc [zasady sprawdzianu na nowym roczniku](https://github.com/AndriiKuzmychenko/sturdy-happiness/blob/9e9d059e908ddeb164afed45220bbe38dfa6ac41/PROTOKOL.md) zapisano przed analizą 2025. W teście zewnętrznym model poprawnie przypisał 11 530 z 12 324 kodów (93,6%). Najłatwiej o pomyłkę przy wskazaniu akcji. Tylko 1 183 z 1 416 wskazań EC pokrywało się z raportem.

**Jak powstała kolejka?** Dla każdego wpisu liczymy różnicę między dwoma najwyższymi wynikami SVM. Najpierw sprawdzamy najmniejsze różnice. To ranking, a nie oszacowanie prawdopodobieństwa. Limit 20% to jawne założenie dydaktyczne. Każdy wariant obejmuje 2 464 wpisy z tych samych predykcji SVM.

| Kolejność kontroli | Rozbieżności objęte kontrolą | Poza kolejką |
|---|---:|---:|
| Losowanie, wartość oczekiwana | 158,75 | 635,25 |
| Najpierw wszystkie wskazania EC, potem losowanie | 286,90 | 507,10 |
| Najmniejsza różnica SVM | **568** | **226** |

Rekomendacja dotyczy pilotażu z analitykiem. Przed wykorzystaniem w praktyce należy sprawdzać także losową część pozostałych pozycji. Nie zmierzono oszczędności czasu ani kosztów.

## Jak odtworzyć analizę

Po rozpakowaniu **projekt.zip** otwórz **analiza.html** w przeglądarce. Zawiera treść, kod, tabele i wykresy z czterech notebooków. Nie wymaga połączenia z internetem. Na GitHubie można również przeczytać notebooki osobno.

1. [Dane i EDA](01_eda.ipynb) wyjaśniają dobór klas, braki i powtórzenia nazw.
2. [Podział prób](02_split.ipynb) pokazuje zagrożenia losowego podziału wierszy i sprawdza rozłączność.
3. [Walidacja](03_validation.ipynb) porównuje słownik, reguły i modele na tych samych nazwach.
4. [Testy i kontrola wpisów](04_test.ipynb) pokazują błędy, krzywą precyzji i pełności oraz kolejkę analityka.

Do wykonania obliczeń potrzebny jest Python 3.13. Polecenia PowerShell uruchom w katalogu z rozpakowanym projektem. Instalacja bibliotek wymaga internetu. Dane do modeli są w paczce.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe experiment.py
.\.venv\Scripts\python.exe -m pytest -q
~~~

Na macOS i Linuksie zamień ścieżkę interpretera na .venv/bin/python. Skrypt [experiment.py](experiment.py) zapisuje [tabele wynikowe](results). Aby odświeżyć notebooki, uruchom tym samym interpreterem build_notebooks.py. Każdy notebook działa w oddzielnym jądrze. Ostatni zapisuje też wyniki eksperymentu. Opcjonalnie build_pdf.py odtwarza slajdy dla dostarczonych prób, a package.py generuje analizę HTML i ZIP. Po zmianie danych trzeba zaktualizować komentarze i prezentację.

## Skąd pochodzą dane?

[SEC, Form N-PORT Data Sets](https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets), tabela FUND_REPORTED_HOLDING z wydań 2024 Q4 oraz 2025 Q4. [Słownik pól](https://www.sec.gov/files/nport_readme.pdf) opisuje tabelę w punkcie 5.10. Kwartał określa wydanie danych, a nie wspólny dzień wyceny wszystkich instrumentów.

Po błędzie HTTP 403 przy próbie pobrania archiwum SEC wykorzystano [kopię w formacie Parquet](https://huggingface.co/datasets/trader298/sec-nport/tree/a9ace4083d364415e6e558c3514d9e6aa3519519/FUND_REPORTED_HOLDING). [Opis konwersji](https://github.com/ak2k/sec-nport) i sumy SHA-256 pozwalają zidentyfikować użyte pliki. Skróty pasują do metadanych kopii. Nie porównano jej rekord po rekordzie z archiwami SEC.

Opcjonalne uruchomienie [prepare.py](prepare.py) pobiera obie tabele (łącznie ok. 427 MB), sprawdza skróty i odtwarza próbki. Gdy pliki próbek już istnieją, skrypt sprawdza zgodność ich treści. Kolejne etapy filtracji zawiera [audyt](results/audit.csv).

- Zostają kody o przyjętym formacie i jednej raportowanej kategorii. Dla każdego kodu wybieramy najczęstszy oczyszczony opis, przy remisie pierwszy alfabetycznie. Do modelu trafia tylko tekst.
- [Prefiks CUSIP](https://www.cusip.com/identifiers.html?section=CUSIP) grupuje emisje. Skrót prefiksu służy wyłącznie do podziału. W 2024 r. wylosowano deterministycznie około jednej czwartej grup. Trening obejmuje 48 351 kodów, walidacja 11 086, test 9 565. Usunięto 6 572 wpisy z nazwami powtarzającymi się między częściami.
- Z edycji 2025 r. kwalifikujemy wyłącznie kody o prefiksach i nazwach niewystępujących w całej tabeli 2024 Q4. Prefiks nie gwarantuje rozłączności grup kapitałowych. Zmienione kryteria i skład próby ograniczają porównania w czasie.
- Kody z konfliktami kategorii, brakujące opisy i inne klasy pozostają poza zakresem. Gdy każda nazwa ma łącznie wagę 1, SVM osiąga Macro F1 0,9129 na nowej próbie.

## Dalszy rozwój po zaliczeniu

W drugim etapie można połączyć dopasowanie po identyfikatorze z kolejką niejednoznacznych przypadków i weryfikacją przez analityka. Warto osobno obsłużyć nieznane klasy oraz zmierzyć czas pracy i błędne akceptacje na nowej próbie.

Projekt indywidualny, Podstawy sztucznej inteligencji, UEP. Andrii Kuzmychenko wybrał temat i cel projektu. Codex przygotował kod, wykonał obliczenia oraz opracował analizę i prezentację.
