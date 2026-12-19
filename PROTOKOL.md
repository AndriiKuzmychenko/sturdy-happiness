# Plan sprawdzenia na nowym roczniku

Wersja przed odczytem wyników za IV kwartał 2025 r. Pierwsze wyniki z IV kwartału 2024 r. były już znane w [wersji pilotażowej](https://github.com/AndriiKuzmychenko/sturdy-happiness/tree/317912990e2d8c0c87ccac854441a13b2a8de60c). Traktujemy je jako punkt wyjścia. Nie dostrajamy modeli do żadnego z testów.

## Hipoteza i jednostka obserwacji

Czy nazwa instrumentu pozwala przewidzieć jedną z trzech kategorii z raportu N-PORT lepiej niż prosty słownik? Jeden rekord reprezentuje jeden kod CUSIP. Klasy to EC, DBT i ABS-MBS. Dane opisują zgłoszenia za dany kwartał publikacji. Pytanie dotyczy uzupełniania brakującej kategorii w przygotowanej kartotece na koniec okresu, a nie pierwszego dnia emisji.

- Zachowujemy filtr formatu, wybór najczęstszej nazwy oraz warunek jednej raportowanej kategorii z pilotażu. Wykluczenie konfliktów ogranicza zakres wnioskowania.
- Uczymy wyłącznie na oryginalnym treningu 2024. Wybór według Macro F1 na oryginalnej walidacji pozostaje bez zmian. Liniowy SVM jest wybranym modelem. Parametry TF-IDF i obu klasyfikatorów pozostają takie jak w pilotażu.
- Ocena zewnętrzna obejmuje wszystkie kwalifikujące się kody w wydaniu 2025 Q4, których ani prefiksu (6 znaków), ani wybranej znormalizowanej nazwy nie było w tabeli z 2024 Q4. Stosujemy całą tabelę odniesienia, łącznie z pozostałymi klasami. To celowo wymagająca próba. Nie zakładamy, że grupy kapitałowe są rozłączne.
- Cechą jest tylko nazwa. Klucze, daty, kategoria i pola specyficzne dla typu aktywa nie wchodzą do modelu.

## Porównania

1. Klasa większościowa treningu i pierwotne ręczne reguły. Dodatkowo słownik na podstawie treningu. Dla każdego słowa liczymy instrumenty zawierające je co najmniej raz. Wymagamy przynajmniej 15 instrumentów i 90% zgodności co do klasy. Przy kilku słowach wybieramy największy odsetek zgodności, potem największą liczbę obserwacji i porządek alfabetyczny. Bez wskazówki stosujemy klasę większościową. To progi robocze, bez optymalizacji.
2. Regresja logistyczna i liniowy SVM. Główna miara to nieważona średnia F1 po trzech klasach. Podajemy również trafność, macierz pomyłek i miary według klas. Dodatkowo sprawdzamy wrażliwość na częste powtarzanie tej samej nazwy, nadając każdej nazwie w sumie wagę 1.
3. Scenariusz ograniczonej kontroli. Na każdą setkę pozycji można sprawdzić 20 (założenie dydaktyczne, zaokrąglenie w dół dla całego zbioru). Kierujemy najpierw przypadki z najmniejszą różnicą między dwoma najlepszymi wynikami SVM. Remisy rozstrzygamy po losowym przetasowaniu z ziarnem 42. Liczbę znalezionych rozbieżności porównujemy z wartością oczekiwaną dla kontroli losowej i kontroli najpierw wskazań EC (losowanie w grupach). Nie utożsamiamy wyniku SVM z prawdopodobieństwem.
4. Odnotowujemy spadki jakości i liczebności. Nowy test nie służy do zmiany parametrów, reguł ani wyboru innego modelu. Różnice względem 2024 r. mogą wynikać zarówno z upływu czasu, jak i z innych kryteriów kwalifikacji.
