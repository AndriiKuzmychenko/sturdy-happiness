# Klasyfikacja instrumentów finansowych na podstawie nazw

Czy analityk może wykorzystać nazwę nowego instrumentu do wstępnego przypisania kategorii? W próbie SEC N-PORT liniowy SVM osiągnął **Macro F1 0,8958**, ale tylko 820 z 1189 wskazań akcji zgadzało się z raportem. Warto sprawdzić podpowiedzi modelu w pilotażu z analitykiem.

[Prezentacja PDF](prezentacja.pdf) · [Kod i dane do pracy offline](projekt.zip)

## Etap I – eksperyment

| Metoda | Walidacja Macro F1 | Test Macro F1 |
|---|---:|---:|
| Reguły słownikowe | 0,3911 | 0,3927 |
| Regresja logistyczna | 0,8690 | 0,8959 |
| Liniowy SVM | 0,8834 | 0,8958 |

SVM wybrano na walidacji. Różnica na teście nie daje podstaw do stwierdzenia przewagi jednego z modeli. Reguły są prostym punktem odniesienia z domyślną klasą EC. Nie odtwarzają procesu konkretnej instytucji.

## Uruchomienie

Rozpakuj ZIP lub sklonuj repozytorium. Zapisane wyniki można przeczytać w PDF i notebookach. Do wykonania kodu użyj Pythona 3.13 w katalogu projektu. Instalacja zależności wymaga internetu. Przykład dla PowerShell:

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe build_notebooks.py
~~~

Skrypt wykonuje komórki i zapisuje od nowa cztery notebooki. Można je też otwierać osobno w JupyterLab w kolejności [EDA](01_eda.ipynb), [podział](02_split.ipynb), [walidacja](03_validation.ipynb), [test](04_test.ipynb). Funkcje modeli i reguły zawiera [experiment.py](experiment.py). Do treningu wystarcza dołączona próbka sample.csv.gz.

## Pochodzenie próby

[SEC N-PORT](https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets), kwartał złożenia raportów 2024 Q4, tabela FUND_REPORTED_HOLDING. Użyto [kopii Parquet](https://huggingface.co/datasets/trader298/sec-nport/tree/a9ace4083d364415e6e558c3514d9e6aa3519519/FUND_REPORTED_HOLDING/year=2024/quarter=4) i sprawdzono SHA-256 z metadanymi kopii. [Opis konwersji](https://github.com/ak2k/sec-nport). SEC zwróciła HTTP 403, więc nie porównano danych z oryginalnym ZIP-em. Opcjonalnie uruchom prepare.py, aby pobrać tę wersję i odtworzyć próbę.

Z 5 080 041 pozycji po filtrze formatu CUSIP pozostało 3 128 698. Filtr sprawdza składnię, bez cyfry kontrolnej. Wśród 357 207 kodów wyłączono 22 153 z wieloma kategoriami. Wybrano najczęstszy oczyszczony opis dla każdego kodu w trzech klasach. Z 309 990 rekordów wybrano około 1/4 grup według pierwszej cyfry skrótu MD5 prefiksu CUSIP. Skrót służy wyłącznie do powtarzalnego grupowania.

Druga cyfra dzieli grupy na trening, walidację i test. Z dalszych części usunięto 6572 obserwacje o nazwach widzianych wcześniej. Nazwy i prefiksy są rozłączne między próbami. Model widzi tylko ISSUER_TITLE. Oceniana jest zgodność z ASSET_CAT dla wybranych, jednoznacznie raportowanych kodów z jednego kwartału. Identyczne nazwy mogą nadal występować wewnątrz zbioru. Prefiks nie identyfikuje całej grupy kapitałowej.

## Etap II – plan rozwoju

Na niezależnym kwartale porównać dopasowanie po identyfikatorze, reguły i ML dla pozostałych rekordów. Na odrębnej walidacji ustalić próg kierowania przypadków do analityka. Zmierzyć liczbę błędnych akceptacji i wielkość kolejki. Nie wyciągać wniosków o oszczędnościach bez pomiaru czasu pracy.

Projekt indywidualny Andrii Kuzmychenko. Wybór tematu i celu po stronie autora. Kod, obliczenia oraz opracowanie analizy i prezentacji przygotowano z pomocą Codex.
