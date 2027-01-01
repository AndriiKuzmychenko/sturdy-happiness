# Plan oceny na danych z IV kwartału 2025 r.

Kryteria oceny [zapisano przed testem](https://github.com/AndriiKuzmychenko/sturdy-happiness/blob/9e9d059e908ddeb164afed45220bbe38dfa6ac41/PROTOKOL.md). Wyniki z IV kwartału 2024 r. były już znane z [wcześniejszej analizy](https://github.com/AndriiKuzmychenko/sturdy-happiness/tree/317912990e2d8c0c87ccac854441a13b2a8de60c).

## Pytanie badawcze

Czy na podstawie nazwy instrumentu można rozpoznać jego kategorię trafniej niż przy użyciu prostego słownika? Badanie dotyczy uzupełniania kartoteki na koniec okresu. Nie oceniano klasyfikacji w dniu pierwszej emisji.

## Jak wybrano dane?

- Jeden wiersz odpowiada jednemu kodowi instrumentu (CUSIP). Uwzględniono akcje zwykłe (EC), instrumenty dłużne (DBT) i papiery zabezpieczone kredytami hipotecznymi (ABS-MBS). Kwartał określa wydanie danych.
- Tak jak we wcześniejszej analizie, sprawdzono format kodu i wybrano najczęstszą nazwę dla każdego kodu. Wyniki nie obejmują kodów, dla których raporty podawały różne kategorie.
- Do uczenia przeznaczono wyłącznie pierwotny zbiór uczący z 2024 r. Na walidacji najwyższy wynik Macro F1 uzyskał liniowy SVM i to jego wybrano do oceny końcowej. Zachowano wcześniejsze ustawienia obu modeli oraz sposób obliczania wag fragmentów nazw (TF-IDF).
- Test objął wszystkie tak wybrane instrumenty z IV kwartału 2025 r., dla których zarówno pierwsze sześć znaków kodu, jak i nazwa po ujednoliceniu pisowni były nowe. Powtórzeń szukano w całej tabeli z IV kwartału 2024 r., również w pozostałych kategoriach. Różne początki kodów mogą dotyczyć spółek z tej samej grupy kapitałowej.
- Przy przewidywaniu model otrzymał wyłącznie nazwę. Kod służył do łączenia i podziału danych, a kategoria z raportu do oceny odpowiedzi.

## Metody porównania

**Punkty odniesienia.** Uwzględniono najliczniejszą klasę zbioru uczącego, reguły ręczne z pilotażu i słownik zbudowany na zbiorze uczącym. Dane słowo liczono najwyżej raz dla danego instrumentu. Do słownika włączono słowa występujące w nazwach co najmniej 15 instrumentów, z których przynajmniej 90% należało do tej samej klasy. W przypadku kilku pasujących haseł o wyborze decydowały kolejno odsetek zgodnych przypisań, liczba obserwacji i kolejność alfabetyczna. Gdy żadne hasło nie pasowało, wybierano najliczniejszą kategorię. Progi były stałe.

**Modele i miary.** Porównano regresję logistyczną i liniowy SVM. Główną miarą była średnia z wyników F1 dla trzech kategorii (Macro F1). Każda kategoria liczyła się tak samo. Dodatkowo uwzględniono trafność, macierz pomyłek i miary dla każdej klasy. W dodatkowym obliczeniu Macro F1 każda nazwa ma łączną wagę 1, niezależnie od liczby wystąpień. Pozwala to sprawdzić wpływ powtarzających się nazw.

**Kolejność kontroli.** Założono możliwość weryfikacji 20% wpisów, z zaokrągleniem liczby kontroli w dół dla całego zbioru. Pierwszeństwo przyznano wpisom z najmniejszą różnicą między dwoma najwyższymi wynikami SVM. Przy remisach decydowała kolejność po przetasowaniu. Stałe ustawienie losowania (42) pozwala ją odtworzyć. Różnica ocen jest podana w punktach. Liczbę rozbieżności porównano z oczekiwaną liczbą przy losowaniu z całej próby oraz przy wyborze wszystkich wskazań „akcja” i losowaniu pozostałych wpisów.

**Interpretacja.** Wyniki obejmują liczebności, poprawę i spadki jakości. Po teście nie zmieniano wyboru modelu, jego ustawień ani reguł. Różnice między latami mogą wynikać również z innego sposobu doboru danych.
