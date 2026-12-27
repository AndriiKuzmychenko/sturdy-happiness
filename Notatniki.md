# Cztery notatniki projektu

[Opis projektu](README.md) · [Raport PDF](prezentacja.pdf)

Poniżej zebrano wszystkie obliczenia i wyniki. Kod można rozwinąć przy każdej komórce. W ostatniej kolumnie można otworzyć wybrany plik Jupyter osobno.

| Etap | Pytanie | Osobny notatnik |
|---|---|---|
| [1. Analiza danych](#n1) | Jak powstaje jeden wpis na instrument? | [01_eda.ipynb](01_eda.ipynb) |
| [2. Podział danych](#n2) | Jak uniknąć zapamiętywania nazw? | [02_split.ipynb](02_split.ipynb) |
| [3. Porównanie metod](#n3) | Która metoda wygrywa na walidacji? | [03_validation.ipynb](03_validation.ipynb) |
| [4. Wyniki i kolejność kontroli](#n4) | Co warto sprawdzić w pierwszej kolejności? | [04_test.ipynb](04_test.ipynb) |

<a name="n1"></a>

# 1. Analiza eksploracyjna danych

**Decyzja analityka.** Po zamknięciu kwartału trzeba uzupełnić rodzaj inwestycji w kartotece funduszu. Gdy kod prowadzi do wiarygodnego wpisu, wystarczy pobrać kategorię. Model może się przydać, gdy takiego dopasowania brakuje, a pozostał opis. Sprawdzono dwie rzeczy. Czy z nazwy można odtworzyć kategorię? Jeśli da się sprawdzić tylko część propozycji, od których zacząć?

**Jak to sprawdzono?** Wzięto rekordy, dla których znano odpowiedź funduszu. Podczas testu ukryto ją przed modelem. Po ustaleniu kolejności porównano wskazania z raportami. Rozbieżność oznacza dwie różne odpowiedzi. Potwierdzenie błędu wymaga niezależnego źródła.

Dane pochodzą z formularzy [N-PORT](https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets). Fundusze opisują w nich skład portfela. Informacje publikuje amerykański urząd nadzorujący rynek papierów wartościowych (SEC). [Dokumentacja w punkcie 5.10](https://www.sec.gov/files/nport_readme.pdf#page=18) opisuje pola źródłowe. Z archiwów SEC za IV kwartał 2024 r. i IV kwartał 2025 r. odczytano tabelę `FUND_REPORTED_HOLDING.tsv`. Przykładowy wpis opisano w [README](README.md).

## Co oznaczają trzy kolumny?

- **`grp` oznacza grupę instrumentów.** Ten sam instrument może wystąpić w wielu raportach pod różnymi nazwami. Wpisy połączono według dziewięcioznakowego kodu instrumentu (`ISSUER_CUSIP`). Z jego pierwszych sześciu znaków utworzono klucz do podziału danych. W jednej grupie może być wiele instrumentów.
- **`title` to nazwa po ujednoliceniu pisowni.** Pochodzi z pola `ISSUER_TITLE`. Tylko na jej podstawie model wskazuje kategorię.
- **`category` to odpowiedź funduszu.** Z pola `ASSET_CAT` wybrano trzy kategorie. Są to akcje zwykłe (EC), instrumenty dłużne (DBT) i papiery zabezpieczone kredytami hipotecznymi (ABS-MBS). W formularzu papiery hipoteczne stanowią odrębną kategorię.

Po przygotowaniu danych jeden wiersz odpowiada jednemu instrumentowi. Poniżej pokazano po dwa przykłady z każdej kategorii w zbiorze uczącym. Klucze grup skrócono wyłącznie na potrzeby wyświetlania.

<details><summary>Kod w Pythonie (1)</summary>

~~~python
import pandas as pd
from experiment import ROOT, read_sample, split

data = read_sample('sample.csv.gz')
train, _, _ = split(data)
print('Liczba instrumentów w zbiorze uczącym:', len(train))
print('Liczba braków w próbie po filtrach:', train.eq('').sum().sum())
examples = train.groupby('category').head(2).copy()
examples['grp'] = examples.grp.str[:8] + '…'
print(examples.to_string(index=False))
~~~

</details>

~~~text
Liczba instrumentów w zbiorze uczącym: 48351
Liczba braków w próbie po filtrach: 0
      grp                                                                                                                                               title category
27701bd8…                                                                                                                                           SAFRAN SA       EC
2959f1ae…                                                                                                                            SVENSKA CELLULOSA AB SCA       EC
150a73ed… ABAG FINANCE AUTHORITY FOR NON PROFIT CORPORATIONS CALIFORNIA SPECIAL TAX BONDS COMMUNITY FACILITIES DISTRICT 2004 1 SEISMIC SAFETY IMPROVEMENTS 69      DBT
150a73ed… ABAG FINANCE AUTHORITY FOR NON PROFIT CORPORATIONS CALIFORNIA SPECIAL TAX BONDS COMMUNITY FACILITIES DISTRICT 2004 1 SEISMIC SAFETY IMPROVEMENTS 69      DBT
35cd3f2d…                                                                                                                          AFC HOME EQUITY LOAN TRUST  ABS-MBS
35cd3f2d…                                                                                                            AFC HOME EQUITY LOAN TRUST AFC 1997 3 2A  ABS-MBS
~~~

## Od pozycji w portfelu do jednej nazwy na kod

Najpierw sprawdzono, czy w źródle występują puste kategorie z przydatnym opisem. W obu wydaniach przed filtrowaniem kodów zliczono puste kategorie i sprawdzono, ile z nich miało opis po oczyszczeniu (co najmniej trzy znaki, z pominięciem NONE, UNKNOWN i NOT AVAILABLE). W skrypcie `prepare.py` sprawdzono format kodów, wykluczono kody o sprzecznych kategoriach oraz pominięto nieużyteczne opisy. Po ujednoliceniu wielkości liter i usunięciu interpunkcji każdemu kodowi przypisano najczęściej występującą nazwę. Przy remisie decydowała kolejność alfabetyczna.

<details><summary>Kod w Pythonie (2)</summary>

~~~python
audit = pd.read_csv(ROOT / 'results/audit.csv').set_index('rok')
print(audit[['pozycje', 'brak_kategorii', 'brak_kategorii_z_opisem']].to_string())
print('Przygotowanie próby z 2024 r.')
print(audit.loc[2024, ['kody', 'konflikty', 'kwalifikacja', 'próba']].to_string())
print(f"Udział kodów z konfliktem: {audit.loc[2024, 'konflikty'] / audit.loc[2024, 'kody']:.2%}")
~~~

</details>

~~~text
      pozycje  brak_kategorii  brak_kategorii_z_opisem
rok
2024  5080041             440                        0
2025  5105506               8                        0
Przygotowanie próby z 2024 r.
kody            357207
konflikty        22153
kwalifikacja    309990
próba            75574
Udział kodów z konfliktem: 6.20%
~~~

**Dlaczego symulacja?** W 2024 r. kategorii brakowało w 440 wierszach, a w 2025 r. w ośmiu. W żadnym z nich nie było użytecznego opisu. Model oparty na nazwie nie miałby z czego skorzystać. W badaniu można ocenić odtwarzanie znanych kategorii. Skuteczność przy rzeczywistych brakach w systemie firmy pozostaje do sprawdzenia.

W przypadku kodu o kilku różnych kategoriach nie da się ustalić jednej odpowiedzi na podstawie samych raportów. Z tego powodu wyłączono 22 153 kody z wydania z 2024 r. i 22 620 z wydania z 2025 r. Oznacza to, że wyniki mogą być zbyt optymistyczne dla kartoteki zawierającej nierozwiązane konflikty.

Weryfikacja CUSIP dotyczy układu znaków, bez sprawdzania cyfry kontrolnej.

## Jak często występuje każda z klas?

<details><summary>Kod w Pythonie (3)</summary>

~~~python
summary = train.groupby('category').agg(instrumenty=('title','size'), nazwy=('title','nunique'))
summary['udział (%)'] = 100 * summary.instrumenty / len(train)
summary['mediana znaków'] = train.groupby('category').title.apply(lambda x: x.str.len().median())
summary.sort_values('instrumenty', ascending=False).round(2)
~~~

</details>

<table class="dataframe">
  <thead>
    <tr>
      <th></th>
      <th>instrumenty</th>
      <th>nazwy</th>
      <th>udział (%)</th>
      <th>mediana znaków</th>
    </tr>
    <tr>
      <th>category</th>
      <th></th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>DBT</th>
      <td>26077</td>
      <td>12567</td>
      <td>53.93</td>
      <td>29.0</td>
    </tr>
    <tr>
      <th>ABS-MBS</th>
      <td>19137</td>
      <td>9793</td>
      <td>39.58</td>
      <td>21.0</td>
    </tr>
    <tr>
      <th>EC</th>
      <td>3137</td>
      <td>3073</td>
      <td>6.49</td>
      <td>26.0</td>
    </tr>
  </tbody>
</table>

<details><summary>Kod w Pythonie (4)</summary>

~~~python
import matplotlib.pyplot as plt
plt.rcParams.update({'figure.figsize': (8, 3.2), 'axes.spines.top': False,
                     'axes.spines.right': False, 'font.size': 11})
grey, green, orange = '#536A5D', '#175634', '#994724'
shares = summary['udział (%)'].sort_values()
fig, ax = plt.subplots()
bars = ax.barh(shares.index, shares, color=[orange,green,grey], height=.58)
ax.bar_label(bars, labels=[f'{v:.1f}%'.replace('.', ',') for v in shares], padding=5)
ax.set(xlim=(0,64), xlabel='Udział w zbiorze uczącym (%)')
plt.tight_layout()
plt.show()
~~~

</details>

![Udział trzech klas w zbiorze uczącym](results/wykres-1.png)

Instrumenty DBT stanowią ponad połowę zbioru uczącego, a akcje zwykłe tylko 6,5%. Przypisanie DBT każdemu wpisowi dałoby zatem ponad połowę trafień mimo pominięcia wszystkich akcji. Z tego względu do porównania metod wybrano Macro F1, w którym każda klasa ma taką samą wagę.

## Czy jedna nazwa odpowiada jednej kategorii?

<details><summary>Kod w Pythonie (5)</summary>

~~~python
names = pd.crosstab(train.title, train.category)
ambiguous = names[(names > 0).sum(axis=1) > 1]
print('Różne nazwy:', len(names))
print('Nazwy w kilku klasach:', len(ambiguous))
print(train.title.value_counts().head(5))
ambiguous.loc[ambiguous.sum(axis=1).nlargest(5).index]
~~~

</details>

~~~text
Różne nazwy: 25305
Nazwy w kilku klasach: 128
title
FANNIE MAE POOL                             2764
FREDDIE MAC POOL                             917
FREDDIE MAC GOLD POOL                        642
GOVERNMENT NATIONAL MORTGAGE ASSOCIATION     548
GINNIE MAE I POOL                            479
Name: count, dtype: int64
~~~

<table class="dataframe">
  <thead>
    <tr>
      <th>category</th>
      <th>ABS-MBS</th>
      <th>DBT</th>
      <th>EC</th>
    </tr>
    <tr>
      <th>title</th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>FEDERAL HOME LOAN MORTGAGE CORP</th>
      <td>118</td>
      <td>1</td>
      <td>0</td>
    </tr>
    <tr>
      <th>CITIGROUP INC</th>
      <td>0</td>
      <td>66</td>
      <td>1</td>
    </tr>
    <tr>
      <th>BANK OF MONTREAL</th>
      <td>0</td>
      <td>25</td>
      <td>2</td>
    </tr>
    <tr>
      <th>ENBRIDGE INC</th>
      <td>0</td>
      <td>25</td>
      <td>1</td>
    </tr>
    <tr>
      <th>FANNIE MAE INTEREST STRIP</th>
      <td>20</td>
      <td>1</td>
      <td>0</td>
    </tr>
  </tbody>
</table>

W zbiorze uczącym 48 351 kodom odpowiada 25 305 różnych nazw. Opis FANNIE MAE POOL występuje 2 764 razy. Z kolei 128 nazw pojawia się w więcej niż jednej kategorii pod różnymi kodami. Gdy opis jest identyczny, model oparty wyłącznie na tekście zwróci tę samą odpowiedź. W takich sytuacjach rozpoznanie instrumentu może wymagać dodatkowych informacji.

W ocenie końcowej sprawdzono również, czy częste powtarzanie się nazw wpływa na wynik.

[Wróć do spisu](#cztery-notatniki-projektu)

<a name="n2"></a>

# 2. Podział danych i ryzyko wycieku informacji

**Czy model potrafi ocenić nazwę, której wcześniej nie widział?** Przykładowo 169 pozycji dotyczących tego samego papieru Figma nie powinno dawać 169 oddzielnych szans na rozpoznanie go w teście. Po połączeniu wpisów po kodzie nadal trzeba sprawdzić, czy identyczne nazwy nie kryją się pod innymi kodami.

Model powinien rozpoznawać nowe instrumenty. Gdyby ten sam opis występował po obu stronach podziału, wysoki wynik mógłby świadczyć o zapamiętaniu nazwy. Z tego względu całe grupy powiązanych emisji rozdzielono według pierwszych sześciu znaków [CUSIP](https://www.cusip.com/identifiers.html?section=CUSIP). Kolumna `grp` zawiera skrót tego prefiksu i służy wyłącznie do podziału danych. Różne prefiksy nie gwarantują rozdzielenia wszystkich spółek należących do jednej grupy kapitałowej.

## Co się dzieje przy losowym podziale wierszy?

Na potrzeby demonstracji wyłącznie zbiór uczący podzielono losowo w proporcji 80% do 20%. Następnie obliczono, jaki odsetek wpisów w mniejszej części ma nazwę lub prefiks występujący również w większej części.

<details><summary>Kod w Pythonie (1)</summary>

~~~python
import pandas as pd
from sklearn.model_selection import train_test_split
from experiment import read_sample, split, check_disjoint
data = read_sample('sample.csv.gz')
train, valid, test = split(data)
left, right = train_test_split(train, test_size=.2, random_state=42)
for key in ['grp', 'title']:
    print(key, f'{right[key].isin(left[key]).mean():.1%} wpisów z wartością występującą także w większej części')
~~~

</details>

~~~text
grp 89.4% wpisów z wartością występującą także w większej części
title 54.9% wpisów z wartością występującą także w większej części
~~~

Po losowym podziale 54,9% wierszy w mniejszej części miało nazwę obecną również w większej części. W przypadku grup emisji odsetek ten wyniósł 89,4%. Taki podział utrudniałby ocenę skuteczności dla nowych nazw.

## Właściwy podział danych z 2024 r.

W pilotażu wybrano grupy, w których pierwszym znakiem skrótu jest 0, 1, 2 lub 3. Odpowiada to w przybliżeniu jednej czwartej grup. Drugi znak przyjmuje 16 możliwych wartości. Pierwszych 10 wartości przypisuje grupę do zbioru uczącego, kolejne 3 do walidacji, a ostatnie 3 do testu. Liczba instrumentów w grupach jest różna, więc proporcje wierszy mogą odbiegać od tych udziałów.

<details><summary>Kod w Pythonie (2)</summary>

~~~python
bucket = data.grp.str[1].map(lambda c: int(c, 16))
before = [sum(bucket < 10), sum(bucket.between(10,12)), sum(bucket > 12)]
after = [len(train), len(valid), len(test)]
counts = pd.DataFrame({'przed': before, 'po': after}, index=['trening','walidacja','test'])
counts['wyłączone'] = counts.przed - counts.po
counts
~~~

</details>

<table class="dataframe">
  <thead>
    <tr>
      <th></th>
      <th>przed</th>
      <th>po</th>
      <th>wyłączone</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>trening</th>
      <td>48351</td>
      <td>48351</td>
      <td>0</td>
    </tr>
    <tr>
      <th>walidacja</th>
      <td>14521</td>
      <td>11086</td>
      <td>3435</td>
    </tr>
    <tr>
      <th>test</th>
      <td>12702</td>
      <td>9565</td>
      <td>3137</td>
    </tr>
  </tbody>
</table>

Z walidacji i testu wyłączono łącznie 6 572 wpisy o nazwach widzianych wcześniej. Nazw występujących w zbiorze uczącym nie ma w walidacji ani w teście. Dodatkowo z testu usunięto nazwy obecne w walidacji.

## Test zewnętrzny na danych z 2025 r.

W wydaniu z IV kwartału 2025 r. pozostawiono wyłącznie kody o nowych prefiksach i nowych nazwach. W skrypcie `prepare.py` porównano je z całą tabelą z IV kwartału 2024 r., łącznie z wariantami opisów odrzuconymi podczas przygotowania starszej próby. To ostrzejszy warunek niż w teście wewnętrznym. Wyniki dotyczą tak wybranej grupy instrumentów.

<details><summary>Kod w Pythonie (3)</summary>

~~~python
external = read_sample('external.csv.gz')
check_disjoint(train, valid)
check_disjoint(train, test)
check_disjoint(valid, test)
check_disjoint(data, external)
print('Brak wspólnych prefiksów i nazw między częściami.')
print('Liczba obserwacji w teście zewnętrznym:', len(external))
~~~

</details>

~~~text
Brak wspólnych prefiksów i nazw między częściami.
Liczba obserwacji w teście zewnętrznym: 12324
~~~

## Jakie dane są dostępne w momencie decyzji?

Wybór najczęstszego wariantu nazwy wymaga zebrania raportów za cały okres. Dlatego wnioski dotyczą kartoteki przygotowanej po zakończeniu kwartału. Nie można ich bezpośrednio przenieść na dzień pierwszej emisji.

Do modelu trafia wyłącznie nazwa. Pominięto identyfikatory, typ jednostki, wartość pozycji i pola wypełniane tylko dla niektórych klas. Do budowy słownika i wyznaczenia wag TF-IDF wykorzystano wyłącznie zbiór uczący.

Wyniki pilotażu z 2024 r. były już znane w chwili opracowania [planu testu zewnętrznego](PROTOKOL.md). Kryteria oceny zapisano przed analizą wyników z 2025 r.

[Wróć do spisu](#cztery-notatniki-projektu)

<a name="n3"></a>

# 3. Porównanie metod na zbiorze walidacyjnym

**Czy warto uczyć model, skoro można szukać znanych słów?** Zestawiono metody wymagające jedynie prostych reguł z metodami uczonymi na przykładach. Szczególnie istotne są wpisy, w których słownik nie rozpoznaje żadnego słowa.

Wszystkie metody oceniono na tych samych 11 086 instrumentach. Kryterium wyboru było Macro F1. Do wyboru modelu nie wykorzystano żadnego z dwóch zbiorów testowych.

## Punkty odniesienia

1. **Klasa większościowa.** Każdemu wpisowi przypisano DBT, czyli najczęstszą klasę w zbiorze uczącym.
2. **Reguły ręczne.** W nazwie wyszukiwano najpierw oznaczenia papierów hipotecznych, później długu lub roku. Przy braku wskazówki przypisywano EC. Taka reguła może zbyt często wskazywać akcje.
3. **Słownik ze zbioru uczącego.** Uwzględniono słowa występujące w nazwach co najmniej 15 instrumentów, z których przynajmniej 90% należało do jednej klasy. Każde słowo liczono najwyżej raz dla danego kodu. Przy kilku pasujących hasłach decydowały kolejno odsetek zgodnych przypisań, liczba obserwacji i kolejność alfabetyczna. W przypadku braku hasła przypisywano DBT. Progi przyjęto przed testem zewnętrznym, bez ich optymalizacji.

<details><summary>Kod w Pythonie (1)</summary>

~~~python
from experiment import read_sample, split, fit, predict, metrics, dictionary_predict, rules, detail
train, valid, _ = split(read_sample('sample.csv.gz'))
fitted = fit(train)
vec, models, dictionary, majority = fitted
print('Liczba haseł:', len(dictionary))
dictionary[dictionary.word.isin(['COMMON', 'STOCK', 'POOL', 'REVENUE', 'CITY'])].round(4)
~~~

</details>

~~~text
Liczba haseł: 978
~~~

<table class="dataframe">
  <thead>
    <tr>
      <th></th>
      <th>word</th>
      <th>class</th>
      <th>n</th>
      <th>share</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0</th>
      <td>REVENUE</td>
      <td>DBT</td>
      <td>2635</td>
      <td>1.0000</td>
    </tr>
    <tr>
      <th>678</th>
      <td>CITY</td>
      <td>DBT</td>
      <td>2658</td>
      <td>0.9981</td>
    </tr>
    <tr>
      <th>681</th>
      <td>STOCK</td>
      <td>EC</td>
      <td>827</td>
      <td>0.9976</td>
    </tr>
    <tr>
      <th>696</th>
      <td>COMMON</td>
      <td>EC</td>
      <td>830</td>
      <td>0.9952</td>
    </tr>
    <tr>
      <th>845</th>
      <td>POOL</td>
      <td>ABS-MBS</td>
      <td>7438</td>
      <td>0.9548</td>
    </tr>
  </tbody>
</table>

Słowo POOL występuje w 7 438 opisach ze zbioru uczącego. Około 95,5% z nich należy do ABS-MBS. To dobry przykład łatwej do wyjaśnienia wskazówki. Ograniczeniem słownika jest konieczność znalezienia dokładnie takiego słowa.

## Zamiana tekstu na cechy liczbowe

W metodzie TF-IDF wykorzystano fragmenty słów o długości trzech lub czterech znaków, z uwzględnieniem granic słowa. Fragmenty obecne w wielu opisach otrzymują niższą wagę IDF. Pozostawiono fragmenty występujące w co najmniej trzech opisach i ograniczono liczbę cech do 18 000. Słownik fragmentów i ich wagi wyznaczono wyłącznie na podstawie zbioru uczącego.

<details><summary>Kod w Pythonie (2)</summary>

~~~python
print('Przykładowe fragmenty:', vec.build_analyzer()('BOND'))
print('Rozmiar słownika TF-IDF:', len(vec.vocabulary_))
print('Liczba iteracji:', {name: model.n_iter_ for name, model in models.items()})
~~~

</details>

~~~text
Przykładowe fragmenty: [' bo', 'bon', 'ond', 'nd ', ' bon', 'bond', 'ond ']
Rozmiar słownika TF-IDF: 18000
Liczba iteracji: {'Regresja': array([43], dtype=int32), 'SVM': 114}
~~~

## Założenia modeli

**Regresja logistyczna** wyznacza liniowy wynik dla każdej klasy, a następnie przelicza wyniki na prawdopodobieństwa. Wskazuje klasę o największym prawdopodobieństwie. Logarytm ilorazu prawdopodobieństw dwóch klas jest liniową funkcją cech.

**Liniowa maszyna wektorów nośnych (SVM)** porównuje każdą klasę z pozostałymi. Wyznacza granicę o dużym marginesie, dopuszczając błędy z karą. Wybiera klasę o najwyższym wyniku. Wynik ten nie jest prawdopodobieństwem.

W obu modelach zastosowano regularyzację L2 z parametrem C = 1. Klasom nadano wagi odwrotnie proporcjonalne do ich liczebności w zbiorze uczącym. Dzięki temu pojedyncza obserwacja z mniej licznej klasy EC ma większy wpływ na uczenie. Szczegóły implementacji zawiera plik [experiment.py](experiment.py).

## Miary oceny

Precyzja określa, jaka część wskazań danej klasy zgadza się z raportem. Pełność określa, jaką część wszystkich raportowanych pozycji tej klasy rozpoznano. F1 to średnia harmoniczna precyzji i pełności. Macro F1 to średnia arytmetyczna F1 trzech klas. Trafność oznacza udział poprawnych wskazań we wszystkich przypadkach.

[Definicje miar w dokumentacji scikit-learn](https://scikit-learn.org/stable/modules/model_evaluation.html#classification-metrics)

<details><summary>Kod w Pythonie (3)</summary>

~~~python
pred, margin = predict(fitted, valid.title)
scores = metrics(valid, pred)
winner = scores.macro_f1.idxmax()
print('Najwyższe Macro F1:', winner)
scores[['macro_f1','trafnosc']].round(4)
~~~

</details>

~~~text
Najwyższe Macro F1: SVM
~~~

<table class="dataframe">
  <thead>
    <tr>
      <th></th>
      <th>macro_f1</th>
      <th>trafnosc</th>
    </tr>
    <tr>
      <th>metoda</th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Większość</th>
      <td>0.2542</td>
      <td>0.6165</td>
    </tr>
    <tr>
      <th>Reguły</th>
      <td>0.3911</td>
      <td>0.3522</td>
    </tr>
    <tr>
      <th>Słownik</th>
      <td>0.8105</td>
      <td>0.9111</td>
    </tr>
    <tr>
      <th>Regresja</th>
      <td>0.8690</td>
      <td>0.9168</td>
    </tr>
    <tr>
      <th>SVM</th>
      <td>0.8834</td>
      <td>0.9287</td>
    </tr>
  </tbody>
</table>

<details><summary>Kod w Pythonie (4)</summary>

~~~python
import matplotlib.pyplot as plt
plt.rcParams.update({'figure.figsize': (8, 3.2), 'axes.spines.top': False,
                     'axes.spines.right': False, 'font.size': 11})
grey, green, orange = '#536A5D', '#175634', '#994724'
ax = scores.macro_f1.plot.barh(color=[grey,grey,grey,green,green], width=.63)
ax.set(xlim=(0,1.05), xlabel='Macro F1 na walidacji', ylabel='')
ax.bar_label(ax.containers[0], labels=[f'{v:.4f}'.replace('.', ',') for v in scores.macro_f1], padding=4)
plt.tight_layout()
plt.show()
~~~

</details>

![Macro F1 metod na walidacji](results/wykres-2.png)

Najwyższe Macro F1 na walidacji uzyskano dla SVM (0,8834). Dla słownika wynik wyniósł 0,8105, chociaż jego trafność przekroczyła 91%. Różnica między miarami uzasadnia osobną ocenę każdej klasy.

## Co się dzieje, gdy w nazwie brakuje hasła ze słownika?

W obu grupach porównano trafność słownika i SVM. Podział na grupy zależy wyłącznie od występowania znanego słowa w nazwie.

<details><summary>Kod w Pythonie (5)</summary>

~~~python
has_word = valid.title.str.split().apply(set(dictionary.word).isdisjoint).eq(False)
for name, mask in [('z hasłem',has_word), ('bez hasła',~has_word)]:
    group = pred.loc[mask, ['Słownik', 'SVM']]
    print(name, len(group))
    print(group.eq(valid.loc[mask, 'category'], axis=0).mean().round(3))
cm, table = detail(valid.category, pred.SVM)
print(cm)
table.round(3)
~~~

</details>

~~~text
z hasłem 9874
Słownik    0.955
SVM        0.961
dtype: float64
bez hasła 1212
Słownik    0.555
SVM        0.663
dtype: float64
          EC   DBT  ABS-MBS
raport
EC       811   100        3
DBT      395  6230      209
ABS-MBS   43    40     3255
~~~

<table class="dataframe">
  <thead>
    <tr>
      <th></th>
      <th>precyzja</th>
      <th>pelnosc</th>
      <th>f1</th>
      <th>liczba</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>EC</th>
      <td>0.649</td>
      <td>0.887</td>
      <td>0.750</td>
      <td>914</td>
    </tr>
    <tr>
      <th>DBT</th>
      <td>0.978</td>
      <td>0.912</td>
      <td>0.944</td>
      <td>6834</td>
    </tr>
    <tr>
      <th>ABS-MBS</th>
      <td>0.939</td>
      <td>0.975</td>
      <td>0.957</td>
      <td>3338</td>
    </tr>
  </tbody>
</table>

W 1 212 nazwach nie wystąpiło żadne hasło ze słownika. W tej grupie domyślne przypisanie DBT dało 55,5% trafień. SVM poprawnie rozpoznał 66,3% tych samych instrumentów. Fragmenty słów dostarczyły zatem informacji przydatnych również dla części nazw bez dopasowania słownikowego.

Na walidacji najniższą precyzję odnotowano dla akcji. W teście zewnętrznym porównano więc m.in. dwa sposoby ustalania kolejności kontroli. W pierwszym pierwszeństwo mają wskazania akcji. W drugim pierwszeństwo mają przypadki, w których SVM przypisuje dwóm klasom zbliżone wyniki.

[Wróć do spisu](#cztery-notatniki-projektu)

<a name="n4"></a>

# 4. Ocena końcowa i kolejność kontroli

**Jak rozdzielić ograniczony czas analityka?** Najpierw oceniono, jak często model odtwarza kategorię funduszu. Następnie dla tych samych prognoz zmieniano tylko kolejność sprawdzania wpisów. Limit 20% to założenie o liczbie kontroli. Pojedyncze sprawy mogą wymagać różnej ilości czasu.

Do oceny końcowej wybrano liniową maszynę wektorów nośnych (SVM) na podstawie wyniku walidacji. Aby notatnik działał samodzielnie, powtórzono uczenie na tych samych 48 351 instrumentach. Do zbioru uczącego nie dodano danych walidacyjnych. Wyniki testu wewnętrznego z 2024 r. były znane z pilotażu. Nową ocenę przeprowadzono na próbie z 2025 r. zgodnie z [wcześniej zapisanym planem](PROTOKOL.md).

<details><summary>Kod w Pythonie (1)</summary>

~~~python
import pandas as pd
import numpy as np
from experiment import (read_sample, split, check_disjoint, fit, evaluate, review_order)

data = read_sample('sample.csv.gz')
train, valid, test = split(data)
external = read_sample('external.csv.gz')
check_disjoint(data, external)
print(pd.read_csv('results/audit.csv').set_index('rok').T)
parts = {'walidacja':valid, 'test_2024':test, 'test_2025':external}
pd.DataFrame({key: x.category.value_counts() for key,x in parts.items()})
~~~

</details>

~~~text
rok                         2024     2025
pozycje                  5080041  5105506
brak_nazwy                   440        8
brak_kategorii               440        8
brak_kategorii_z_opisem        0        0
format_CUSIP             3128698  3251330
kody                      357207   369336
konflikty                  22153    22620
kwalifikacja              309990   320550
próba                      75574    12324
~~~

<table class="dataframe">
  <thead>
    <tr>
      <th></th>
      <th>walidacja</th>
      <th>test_2024</th>
      <th>test_2025</th>
    </tr>
    <tr>
      <th>category</th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>DBT</th>
      <td>6834</td>
      <td>5954</td>
      <td>7636</td>
    </tr>
    <tr>
      <th>ABS-MBS</th>
      <td>3338</td>
      <td>2699</td>
      <td>3324</td>
    </tr>
    <tr>
      <th>EC</th>
      <td>914</td>
      <td>912</td>
      <td>1364</td>
    </tr>
  </tbody>
</table>

W wydaniu z IV kwartału 2025 r. po wstępnej kwalifikacji pozostało 320 550 kodów. Warunek nowej nazwy i nowego prefiksu spełniły 12 324 kody (3,8%). Wyniki testu dotyczą tylko tej grupy. Przy porównywaniu okresów znaczenie mają również różnice w składzie klas i częstości powtórzeń nazw.

<details><summary>Kod w Pythonie (2)</summary>

~~~python
fitted = fit(train)
results = {}
for key, part in parts.items():
    results[key], predictions, margin = evaluate(part, fitted)
    if key == 'test_2025':
        pred25, gap25 = predictions, margin
comparison = pd.DataFrame({key:r['metrics'].macro_f1 for key,r in results.items()})
comparison.round(4)
~~~

</details>

<table class="dataframe">
  <thead>
    <tr>
      <th></th>
      <th>walidacja</th>
      <th>test_2024</th>
      <th>test_2025</th>
    </tr>
    <tr>
      <th>metoda</th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Większość</th>
      <td>0.2542</td>
      <td>0.2558</td>
      <td>0.2550</td>
    </tr>
    <tr>
      <th>Reguły</th>
      <td>0.3911</td>
      <td>0.3927</td>
      <td>0.4323</td>
    </tr>
    <tr>
      <th>Słownik</th>
      <td>0.8105</td>
      <td>0.8171</td>
      <td>0.7231</td>
    </tr>
    <tr>
      <th>Regresja</th>
      <td>0.8690</td>
      <td>0.8959</td>
      <td>0.9042</td>
    </tr>
    <tr>
      <th>SVM</th>
      <td>0.8834</td>
      <td>0.8958</td>
      <td>0.9128</td>
    </tr>
  </tbody>
</table>

W teście wewnętrznym wyniki regresji logistycznej i SVM były niemal identyczne. W teście zewnętrznym Macro F1 wyniosło 0,9128 dla SVM, 0,9042 dla regresji i 0,7231 dla słownika. Oba modele uzyskały wyższy wynik niż słownik. Na podstawie jednego nowego okresu nie można przesądzić, czy niewielka różnica między nimi się utrzyma.

## Wpływ powtarzających się nazw

Każdemu z n kodów o tej samej nazwie nadano wagę 1/n. W ten sposób wszystkie wystąpienia danej nazwy mają łącznie wagę 1. Następnie ponownie obliczono Macro F1 na podstawie ważonych liczb trafień i pomyłek. Nie zmieniano modelu.

<details><summary>Kod w Pythonie (3)</summary>

~~~python
final = results['test_2025']
print('Różne nazwy:', external.title.nunique())
print('Różne prefiksy:', external.grp.nunique())
final['metrics'].round(4)
~~~

</details>

~~~text
Różne nazwy: 9496
Różne prefiksy: 5577
~~~

<table class="dataframe">
  <thead>
    <tr>
      <th></th>
      <th>macro_f1</th>
      <th>trafnosc</th>
      <th>macro_f1_nazwy</th>
    </tr>
    <tr>
      <th>metoda</th>
      <th></th>
      <th></th>
      <th></th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>Większość</th>
      <td>0.2550</td>
      <td>0.6196</td>
      <td>0.2430</td>
    </tr>
    <tr>
      <th>Reguły</th>
      <td>0.4323</td>
      <td>0.3957</td>
      <td>0.4660</td>
    </tr>
    <tr>
      <th>Słownik</th>
      <td>0.7231</td>
      <td>0.8408</td>
      <td>0.7157</td>
    </tr>
    <tr>
      <th>Regresja</th>
      <td>0.9042</td>
      <td>0.9250</td>
      <td>0.9068</td>
    </tr>
    <tr>
      <th>SVM</th>
      <td>0.9128</td>
      <td>0.9356</td>
      <td>0.9129</td>
    </tr>
  </tbody>
</table>

Po zmianie wag Macro F1 dla SVM wyniosło 0,9129. Wniosek o przewadze nad słownikiem nie zależy tu od wielokrotnych wystąpień tych samych nazw.

## Jak odczytać macierz pomyłek?

Wiersze oznaczają klasy zgłoszone przez fundusze, a kolumny wskazania SVM. Na przekątnej znajdują się przypadki zgodności. Każda komórka poza przekątną wskazuje konkretny rodzaj pomyłki.

<details><summary>Kod w Pythonie (4)</summary>

~~~python
print(final['matrix'])
final['by_class'].round(4)
~~~

</details>

~~~text
           EC   DBT  ABS-MBS
raport
EC       1183   170       11
DBT       207  7252      177
ABS-MBS    26   203     3095
~~~

<table class="dataframe">
  <thead>
    <tr>
      <th></th>
      <th>precyzja</th>
      <th>pelnosc</th>
      <th>f1</th>
      <th>liczba</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>EC</th>
      <td>0.8355</td>
      <td>0.8673</td>
      <td>0.8511</td>
      <td>1364</td>
    </tr>
    <tr>
      <th>DBT</th>
      <td>0.9511</td>
      <td>0.9497</td>
      <td>0.9504</td>
      <td>7636</td>
    </tr>
    <tr>
      <th>ABS-MBS</th>
      <td>0.9427</td>
      <td>0.9311</td>
      <td>0.9369</td>
      <td>3324</td>
    </tr>
  </tbody>
</table>

<details><summary>Kod w Pythonie (5)</summary>

~~~python
wrong = pred25.SVM.ne(external.category)
examples = external.assign(predykcja=pred25.SVM).loc[wrong, ['title','category','predykcja']]
print('Rozbieżności:', len(examples))
examples.groupby(['category','predykcja']).sample(n=1, random_state=42).sort_values('category')
~~~

</details>

~~~text
Rozbieżności: 794
~~~

<table class="dataframe">
  <thead>
    <tr>
      <th></th>
      <th>title</th>
      <th>category</th>
      <th>predykcja</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>23</th>
      <td>ARI FLEET LEASE TRUST 2025 B</td>
      <td>ABS-MBS</td>
      <td>DBT</td>
    </tr>
    <tr>
      <th>6849</th>
      <td>NCMF TRUST 2025 MFS</td>
      <td>ABS-MBS</td>
      <td>EC</td>
    </tr>
    <tr>
      <th>2926</th>
      <td>FANNIE MAE POOL FN DD1888</td>
      <td>DBT</td>
      <td>ABS-MBS</td>
    </tr>
    <tr>
      <th>10524</th>
      <td>CASSA DEPOSITI E PRESTIT CASSA DEPOSITI E PRESTIT</td>
      <td>DBT</td>
      <td>EC</td>
    </tr>
    <tr>
      <th>9552</th>
      <td>VIRTUS NEWFLEET CMBS MACS</td>
      <td>EC</td>
      <td>ABS-MBS</td>
    </tr>
    <tr>
      <th>11522</th>
      <td>MINERVA SA WARRANTS MAY 2025</td>
      <td>EC</td>
      <td>DBT</td>
    </tr>
  </tbody>
</table>

Spośród 1 416 wskazań akcji 1 183 zgadzały się z raportem. Precyzja dla EC wyniosła zatem 83,5% i była najniższa spośród trzech klas. Z kolei spośród 1 364 raportowanych akcji rozpoznano 86,7%. To pełność.

W raporcie obie nazwy z przykładu, FIGMA INC i ALEANNA INC, oznaczają akcje. Dla pierwszej model wskazał akcję, dla drugiej instrument dłużny. Rozbieżność jest powodem do weryfikacji. Sama nazwa nie pozwala ustalić, czy przypisanie w raporcie jest prawidłowe.

## Jak wykorzystać ograniczoną liczbę kontroli?

Przyjęto możliwość sprawdzenia jednej piątej wpisów. Mała różnica między dwoma najwyższymi wynikami SVM oznacza niejednoznaczny wybór. W porównaniu zachowano ten sam zestaw wskazań SVM i tę samą liczbę kontroli.

Dla losowania z całej próby oraz dla wariantu z pierwszeństwem EC podano wartości oczekiwane. W tym drugim wariancie kontrola obejmuje wszystkie 1 416 wskazań EC i 1 048 wpisów wylosowanych spośród pozostałych.

<details><summary>Kod w Pythonie (6)</summary>

~~~python
queue = final['review']
print(queue.round(2).to_string())
k = len(external) // 5
ec = pred25.SVM.eq('EC')
expected = wrong[ec].sum() + (k-ec.sum()) * wrong[~ec].mean()
print('Najpierw EC, oczekiwana liczba rozbieżności:', round(expected, 1))
order = review_order(gap25)
assert wrong.to_numpy()[order[:k]].sum() == queue.loc['Mała różnica SVM','wykryte']

# Trzy przykłady po ustaleniu miejsc w całej kolejce.
from experiment import ROOT, review_examples
cases = review_examples(external, pred25, gap25)
print(cases.round(3).to_string(index=False))
published = pd.read_csv(ROOT / 'results/examples.csv')
pd.testing.assert_frame_equal(cases.reset_index(drop=True), published, atol=1e-8)
~~~

</details>

~~~text
                  wykryte  kontrole  poza_kolejka  udzial_wykrytych
Losowo             158.75      2464        635.25              0.20
Najpierw EC        286.90      2464        507.10              0.36
Mała różnica SVM   568.00      2464        226.00              0.72
Najpierw EC, oczekiwana liczba rozbieżności: 286.9
                    title   model   gap  rank category
              ALEANNA INC     DBT 0.078   113       EC
                FIGMA INC      EC 0.323   543       EC
FANNIE MAE POOL FN DD1888 ABS-MBS 1.673  3547      DBT
~~~

**Dlaczego właśnie taka kolejność?** Kolumna `gap` pokazuje różnicę między dwiema najwyższymi ocenami. Im mniejsza różnica, tym wcześniejsze miejsce w kolejce (`rank`). Różnica 0,078 to odstęp w punktach, a nie prawdopodobieństwo błędu.

- **ALEANNA INC** zajęła 113. miejsce. Model wskazał dług, a fundusz akcję. Tę rozbieżność objęłaby kontrola.
- **FIGMA INC** zajęła 543. miejsce. Obie odpowiedzi wskazywały akcję. Sprawdzenie wpisu również wymagałoby czasu.
- **FANNIE MAE POOL FN DD1888** zajęła 3 547. miejsce. Model wskazał papier hipoteczny, a fundusz dług. Ta rozbieżność znalazła się poza limitem 2 464 kontroli.

Przykłady wybrano po obliczeniu wyników, aby pokazać trzy różne sytuacje. Ocenę przeprowadzono na wszystkich 12 324 wpisach.

<details><summary>Kod w Pythonie (7)</summary>

~~~python
import matplotlib.pyplot as plt
plt.rcParams.update({'figure.figsize': (8, 3.2), 'axes.spines.top': False,
                     'axes.spines.right': False, 'font.size': 11})
grey, green, orange = '#536A5D', '#175634', '#994724'
x = 100 * np.arange(len(order)+1) / len(order)
y = 100 * np.r_[0, wrong.to_numpy()[order].cumsum()] / wrong.sum()
fig, ax = plt.subplots(figsize=(8,4))
ax.plot(x,y, color=green, lw=2.6, label='Według różnicy wyników SVM')
ax.plot([0,100],[0,100], '--', color=grey, label='Losowo (średnio)')
ax.scatter(x[k], y[k], color=orange, zorder=4)
ax.annotate(f'{k:,} kontroli\n{y[k]:.1f}% rozbieżności'.replace(',', ' ').replace('.', ','), (x[k],y[k]), xytext=(26,55),
            textcoords='data', color=orange, arrowprops={'arrowstyle':'-', 'color':orange})
ax.set(xlim=(0,100), ylim=(0,105), xlabel='Odsetek sprawdzonych wpisów (%)',
       ylabel='Wykryte rozbieżności (%)')
ax.legend(loc='lower right', frameon=False)
plt.tight_layout()
plt.show()
~~~

</details>

![Udział wykrytych rozbieżności a udział kontroli](results/wykres-3.png)

## Precyzja i pełność wykrywania rozbieżności

Na tym wykresie oceniono odrębne zadanie binarne. Przypadkiem dodatnim jest rozbieżność między wskazaniem SVM i raportem, niezależnie od kategorii instrumentu. Do ustalenia kolejności użyto różnicy dwóch najwyższych wyników SVM ze zmienionym znakiem. Dzięki temu najmniej jednoznaczne wpisy zajmują pierwsze miejsca.

Każdy punkt krzywej odpowiada innemu progowi. AP (Average Precision) to średnia precyzja ważona przyrostami pełności. Wniosek biznesowy dotyczy ustalonego wcześniej limitu 20%.

<details><summary>Kod w Pythonie (8)</summary>

~~~python
from sklearn.metrics import precision_recall_curve, average_precision_score
p, r, _ = precision_recall_curve(wrong, -gap25)
ap = average_precision_score(wrong, -gap25)
fig, ax = plt.subplots()
ax.plot(r, p, color=green, label=f'Ranking SVM (AP = {ap:.3f})'.replace('.', ','))
ax.axhline(wrong.mean(), ls='--', color=grey, label='Udział rozbieżności')
ax.set(xlabel='Pełność', ylabel='Precyzja', xlim=(0,1), ylim=(0,1.04))
ax.legend(frameon=False)
plt.tight_layout()
plt.show()
~~~

</details>

![Precyzja i pełność wykrywania rozbieżności](results/wykres-4.png)

Średnia precyzja rankingu (AP) wyniosła 0,307. Odsetek rozbieżności w całej próbie wyniósł 6,4%.

Przy 2 464 kontrolach wybór najmniejszych różnic wyników SVM objął 568 z 794 rozbieżności (71,5%). Oznacza to, że 23,1% skontrolowanych pozycji było niezgodnych z raportem. Dla tej samej liczby kontroli przy losowaniu oczekiwano około 159 rozbieżności, a przy pierwszeństwie wskazań EC około 287.

**Decyzja biznesowa.** Wynik uzasadnia pilotaż. Najpierw warto ustalić, ile spraw pozostaje po dopasowaniu po kodzie. Wśród nich należy porównać obecną procedurę z podpowiedziami modelu przy tym samym czasie pracy. Kategorie powinien potwierdzić analityk na podstawie niezależnej dokumentacji. Warto mierzyć czas na wpis i liczbę potwierdzonych pomyłek.

**Ograniczenia.** Poza kolejką pozostało 226 rozbieżności, dlatego warto losowo sprawdzać również dalsze wpisy. W badaniu wybrano trzy kategorie na podstawie raportów. Model zawsze wskaże jedną z nich, nawet dla innego rodzaju inwestycji. W praktyce przed użyciem modelu trzeba zatem ustalić, które wpisy z nazwą należą do badanego zakresu. Nie mierzono oszczędności czasu ani kosztów.

[Wróć do spisu](#cztery-notatniki-projektu)
