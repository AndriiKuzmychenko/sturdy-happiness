# Plan oceny na danych z IV kwartału 2025 r.

Niniejszy tekst stanowi redakcję językową [planu zapisanego przed testem](https://github.com/AndriiKuzmychenko/sturdy-happiness/blob/9e9d059e908ddeb164afed45220bbe38dfa6ac41/PROTOKOL.md). Zachowano pierwotne kryteria. Wyniki z IV kwartału 2024 r. były już znane z [pilotażu](https://github.com/AndriiKuzmychenko/sturdy-happiness/tree/317912990e2d8c0c87ccac854441a13b2a8de60c).

## Pytanie badawcze

Czy na podstawie nazwy instrumentu można rozpoznać jego kategorię trafniej niż przy użyciu prostego słownika? Badanie dotyczy uzupełniania kartoteki na koniec okresu. Nie oceniano klasyfikacji w dniu pierwszej emisji.

## Warunki włączenia do próby

- Jedną obserwacją jest jeden kod CUSIP. Uwzględniono klasy EC, DBT i ABS-MBS. Kwartał określa wydanie danych.
- Zachowano filtr formatu kodu i regułę wyboru najczęstszej nazwy z pilotażu. Wykluczono kody o sprzecznych kategoriach. Ogranicza to zakres wnioskowania.
- Do uczenia przeznaczono wyłącznie pierwotny zbiór uczący z 2024 r. Na podstawie Macro F1 na walidacji wybrano liniowy SVM. Ustawienia TF-IDF i obu modeli pozostały takie jak w pilotażu.
- Do testu zewnętrznego zakwalifikowano wszystkie kody z wydania 2025 Q4 spełniające powyższe kryteria, dla których w całej tabeli z wydania 2024 Q4 nie wystąpił ani sześcioznakowy prefiks, ani wybrana nazwa po ujednoliceniu pisowni. W porównaniu uwzględniono również rekordy z innych klas. Różne prefiksy mogą należeć do tej samej grupy kapitałowej.
- Jedyną cechą wejściową jest nazwa. Pominięto identyfikatory, daty, kategorię oraz pola charakterystyczne dla poszczególnych typów aktywów.

## Metody porównania

**Punkty odniesienia.** Uwzględniono najliczniejszą klasę zbioru uczącego, reguły ręczne z pilotażu i słownik zbudowany na zbiorze uczącym. Dane słowo liczono najwyżej raz dla danego instrumentu. Do słownika włączono słowa występujące w nazwach co najmniej 15 instrumentów, z których przynajmniej 90% należało do tej samej klasy. W przypadku kilku pasujących haseł o wyborze decydowały kolejno odsetek zgodnych przypisań, liczba obserwacji i kolejność alfabetyczna. W przypadku braku hasła przypisywano klasę większościową. Progów nie optymalizowano.

**Modele i miary.** Porównano regresję logistyczną i liniowy SVM. Za główną miarę przyjęto nieważoną średnią F1 dla trzech klas. Dodatkowo uwzględniono trafność, macierz pomyłek i miary dla każdej klasy. Aby sprawdzić wpływ powtarzających się opisów, zaplanowano ponowne obliczenie Macro F1 po nadaniu każdej unikalnej nazwie łącznej wagi 1.

**Kolejność kontroli.** Założono możliwość weryfikacji 20% wpisów, z zaokrągleniem liczby kontroli w dół dla całego zbioru. Pierwszeństwo przyznano wpisom z najmniejszą różnicą między dwoma najwyższymi wynikami SVM. Remisy rozstrzygnięto przez losowe przetasowanie z ziarnem 42. Różnica wyników nie stanowi prawdopodobieństwa. Liczbę wykrytych rozbieżności zestawiono z wartościami oczekiwanymi dla dwóch wariantów losowania. W pierwszym losowano z pełnej próby, a w drugim pierwszeństwo miały wskazania EC.

**Interpretacja.** Przyjęto zasadę raportowania liczebności i zmian jakości, w tym ewentualnych spadków. Wykluczono ponowny wybór modelu, zmianę parametrów i korektę reguł na podstawie testu. Na różnice między latami mogą wpływać zarówno upływ czasu, jak i odmienne warunki włączenia do próby.
