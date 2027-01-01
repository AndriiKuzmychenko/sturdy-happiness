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

**Zadanie analityka.** Po zamknięciu kwartału analityk uzupełnia listę inwestycji funduszu. Jeśli kod pozwala odnaleźć instrument w sprawdzonym rejestrze, wystarczy odczytać jego kategorię. W badaniu rozważono przypadek, w którym analityk ma do dyspozycji tylko nazwę.

1. Jak często model odtworzy kategorię z raportu funduszu?
2. Które propozycje warto sprawdzić najpierw, jeśli można skontrolować najwyżej 20% wpisów?

**Jak to sprawdzono?** W teście ukryto znane kategorie. Po ustaleniu kolejności kontroli porównano propozycje modelu z raportami. Różnicę między nimi nazwano rozbieżnością. Żeby stwierdzić, która odpowiedź jest prawidłowa, potrzebne jest niezależne źródło, np. dokumentacja emisji.

Dane pochodzą z formularzy [N-PORT](https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets). Fundusze opisują w nich skład portfela. Informacje publikuje amerykański urząd nadzorujący rynek papierów wartościowych (SEC). [Dokumentacja w punkcie 5.10](https://www.sec.gov/files/nport_readme.pdf#page=18) opisuje pola źródłowe. Z archiwów SEC za IV kwartał 2024 r. i IV kwartał 2025 r. odczytano tabelę `FUND_REPORTED_HOLDING.tsv`. Przykładowy wpis opisano w [README](README.md).

## Co oznaczają trzy kolumny?

- **`grp` oznacza grupę instrumentów.** Ten sam instrument może wystąpić w wielu raportach pod różnymi nazwami. Wpisy połączono według dziewięcioznakowego kodu CUSIP (`ISSUER_CUSIP`). Z jego pierwszych sześciu znaków utworzono klucz do podziału danych. W jednej grupie może być wiele instrumentów.
- **`title` to nazwa po ujednoliceniu pisowni.** Pochodzi z pola `ISSUER_TITLE`. Tylko na jej podstawie model wskazuje kategorię.
- **`category` to rodzaj inwestycji podany w raporcie.** Z pola `ASSET_CAT` wybrano trzy kategorie. Są to akcje zwykłe (EC), instrumenty dłużne (DBT) i papiery zabezpieczone kredytami hipotecznymi (ABS-MBS). W formularzu papiery hipoteczne stanowią odrębną kategorię.

Po przygotowaniu danych jeden wiersz odpowiada jednemu instrumentowi. Poniżej pokazano po dwa przykłady z każdej kategorii w zbiorze uczącym. Klucze grup skrócono wyłącznie na potrzeby wyświetlania.

<details><summary>Kod w Pythonie (1)</summary>

~~~python
import pandas as pd
from experiment import ROOT, read_sample, split

data = read_sample('sample.csv.gz')
train, _, _ = split(data)
print('Liczba instrumentów w zbiorze uczącym:', len(train))
print('Puste pola w zbiorze uczącym:', train.eq('').sum().sum())
examples = train.groupby('category').head(2).copy()
examples['grp'] = examples.grp.str[:8] + '…'
print(examples.to_string(index=False))
~~~

</details>

~~~text
Liczba instrumentów w zbiorze uczącym: 48351
Puste pola w zbiorze uczącym: 0
      grp                                                                                                                                               title category
27701bd8…                                                                                                                                           SAFRAN SA       EC
2959f1ae…                                                                                                                            SVENSKA CELLULOSA AB SCA       EC
150a73ed… ABAG FINANCE AUTHORITY FOR NON PROFIT CORPORATIONS CALIFORNIA SPECIAL TAX BONDS COMMUNITY FACILITIES DISTRICT 2004 1 SEISMIC SAFETY IMPROVEMENTS 69      DBT
150a73ed… ABAG FINANCE AUTHORITY FOR NON PROFIT CORPORATIONS CALIFORNIA SPECIAL TAX BONDS COMMUNITY FACILITIES DISTRICT 2004 1 SEISMIC SAFETY IMPROVEMENTS 69      DBT
35cd3f2d…                                                                                                                          AFC HOME EQUITY LOAN TRUST  ABS-MBS
35cd3f2d…                                                                                                            AFC HOME EQUITY LOAN TRUST AFC 1997 3 2A  ABS-MBS
~~~

## Od pozycji w portfelu do jednego wiersza na instrument

Najpierw policzono wiersze z pustą kategorią. Sprawdzono, ile z nich miało użyteczną nazwę. Po ujednoliceniu pisowni nazwa musiała liczyć co najmniej trzy znaki. Pominięto opisy `NONE`, `UNKNOWN` i `NOT AVAILABLE`.

Skrypt [prepare.py](prepare.py) wykonał te same czynności dla obu wydań.

1. Pozostawił dziewięcioznakowe kody złożone z wielkich liter i cyfr, zakończone cyfrą. Odrzucił kody rozpoczynające się od sześciu zer lub sześciu dziewiątek. Ten filtr sprawdza format. Nie sprawdza cyfry kontrolnej.
2. Zebrał wszystkie kategorie dla każdego kodu. Jeśli pod tym samym kodem wystąpiły różne kategorie, wyłączył cały kod. Dopiero potem ograniczył zbiór do trzech badanych klas.
3. Zamienił litery na wielkie, zastąpił ciągi znaków spoza zakresu A-Z i 0-9 pojedynczą spacją i usunął skrajne spacje. Dla każdego kodu wybrał najczęstszą użyteczną nazwę. Przy remisie decydowała kolejność alfabetyczna.

W poniższej tabeli `pozycje` to liczba wierszy w raportach. Od wiersza `kody` liczone są unikalne kody instrumentów. Wiersz `kwalifikacja` podaje liczbę kodów po zastosowaniu opisanych zasad, a `próba` liczbę kodów wybranych do badania.

<details><summary>Kod w Pythonie (2)</summary>

~~~python
audit = pd.read_csv(ROOT / 'results/audit.csv').set_index('rok')
print(audit.T.to_string())
conflict_share = 100 * audit['konflikty'] / audit['kody']
print('Odsetek kodów ze sprzecznymi kategoriami (%)')
print(conflict_share.round(2).to_string())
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
Odsetek kodów ze sprzecznymi kategoriami (%)
rok
2024    6.20
2025    6.12
~~~

**Dlaczego symulacja?** Kategorii brakowało w 440 wierszach z 2024 r. i w ośmiu z 2025 r. Żaden z tych 448 wpisów nie miał użytecznej nazwy. Żeby ocenić model, w teście celowo ukryto znane kategorie. Wynik opisuje odtwarzanie zapisów z raportu. Na rzeczywistych brakach w firmie skuteczność może być inna.

**Co wykluczono?** Pod jednym kodem pojawiały się różne kategorie w 22 153 przypadkach z 2024 r. i w 22 620 z 2025 r. Takich sporów nie da się rozstrzygnąć na podstawie samej nazwy. Po ich wykluczeniu badanie dotyczy łatwiejszego zadania, w którym dla każdego kodu istnieje jedna kategoria odniesienia.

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

W zbiorze uczącym 48 351 kodom odpowiada 25 305 różnych nazw. Opis FANNIE MAE POOL występuje przy 2 764 różnych kodach. Z kolei 128 nazw pojawia się w więcej niż jednej kategorii pod różnymi kodami. Gdy opis jest identyczny, model oparty wyłącznie na tekście zwróci tę samą odpowiedź. W takich sytuacjach rozpoznanie instrumentu może wymagać dodatkowych informacji.

W ocenie końcowej sprawdzono również, czy częste powtarzanie się nazw wpływa na wynik.

[Wróć do spisu](#cztery-notatniki-projektu)

<a name="n2"></a>

# 2. Podział danych i ryzyko wycieku informacji

**Czy model potrafi ocenić nazwę, której wcześniej nie widział?** W raportach odnaleziono 169 wpisów z tym samym kodem akcji Figma. W teście ten instrument występuje raz. Po połączeniu wpisów po kodzie nadal trzeba sprawdzić, czy taka sama nazwa występuje przy innych kodach.

Gdyby identyczne nazwy występowały w zbiorze uczącym i testowym, wysoki wynik mógłby wynikać z ich zapamiętania. Z tego względu całe grupy powiązanych emisji rozdzielono według pierwszych sześciu znaków kodu CUSIP. Te sześć znaków to prefiks. Z każdego prefiksu powstaje stały klucz `grp`, który służy do wyboru, podziału i kontroli prób. Różne prefiksy nie gwarantują rozdzielenia wszystkich spółek należących do jednej grupy kapitałowej.

## Co się dzieje przy losowym podziale wierszy?

Na potrzeby demonstracji zbiór uczący podzielono ponownie, tym razem losowo w proporcji 80% do 20%. Następnie obliczono, jaki odsetek wpisów w mniejszej części ma nazwę lub prefiks występujący również w większej części.

<details><summary>Kod w Pythonie (1)</summary>

~~~python
import pandas as pd
from sklearn.model_selection import train_test_split
from experiment import read_sample, split, check_disjoint
data = read_sample('sample.csv.gz')
train, valid, test = split(data)
left, right = train_test_split(train, test_size=.2, random_state=42)
for key, label in [('grp', 'Grupa kodów'), ('title', 'Nazwa')]:
    share = right[key].isin(left[key]).mean()
    print(f'{label} obecna również w większej części: {share:.1%}'.replace('.', ','))
~~~

</details>

~~~text
Grupa kodów obecna również w większej części: 89,4%
Nazwa obecna również w większej części: 54,9%
~~~

Po losowym podziale 54,9% wierszy w mniejszej części miało nazwę obecną również w większej części. W przypadku grup emisji odsetek ten wyniósł 89,4%. Taki podział utrudniałby ocenę skuteczności dla nowych nazw.

## Właściwy podział danych z 2024 r.

Zachowano wybór z badania wstępnego. Zamiast losować każdy wiersz osobno, użyto dwóch znaków klucza `grp`. Każdy znak może przyjąć 16 wartości od 0 do 9 oraz od a do f.

- Pierwszy znak wybiera grupy do próby z 2024 r. Wartości 0, 1, 2 lub 3 obejmują około jednej czwartej grup.
- Drugi znak przypisuje całą grupę do jednej części. Cyfry 0 do 9 oznaczają uczenie, litery a, b, c walidację, a d, e, f test.

Przykładowo klucz rozpoczynający się od `2b` oznacza grupę wybraną do walidacji. Tę samą regułę można odtworzyć przy każdym uruchomieniu. Grupy różnią się liczebnością, więc proporcje wierszy nie muszą być takie same jak proporcje grup.

<details><summary>Kod w Pythonie (2)</summary>

~~~python
# W zapisie szesnastkowym litera b oznacza 11.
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

Kolumny `przed` i `po` pokazują liczebności przed usunięciem i po usunięciu wspólnych nazw. Z walidacji i testu wyłączono łącznie 6 572 wpisy. Nazw występujących w zbiorze uczącym nie ma w walidacji ani w teście. Dodatkowo z testu usunięto nazwy obecne w walidacji.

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

Do modelu trafia wyłącznie nazwa. Pominięto identyfikatory, typ jednostki, wartość pozycji i pola wypełniane tylko dla niektórych klas. Słownik i wagi fragmentów nazw (TF-IDF) wyznaczono na zbiorze uczącym. Opis tych wag znajduje się w trzecim notatniku.

Wyniki pilotażu z 2024 r. były już znane w chwili opracowania [planu testu zewnętrznego](PROTOKOL.md). Kryteria oceny zapisano przed analizą wyników z 2025 r.

[Wróć do spisu](#cztery-notatniki-projektu)

<a name="n3"></a>

# 3. Porównanie metod na zbiorze walidacyjnym

**Czy warto uczyć model, skoro można szukać znanych słów?** Zestawiono metody wymagające jedynie prostych reguł z metodami uczonymi na przykładach. Szczególnie istotne są wpisy, w których żadne słowo nie występuje w słowniku.

Wszystkie metody oceniono na tych samych 11 086 instrumentach. Kryterium wyboru było Macro F1. Do wyboru modelu nie wykorzystano żadnego z dwóch zbiorów testowych.

## Punkty odniesienia

1. **Klasa większościowa.** Każdemu wpisowi przypisano DBT, czyli najczęstszą klasę w zbiorze uczącym.
2. **Reguły ręczne.** W nazwie wyszukiwano najpierw oznaczenia papierów hipotecznych, później słów związanych z długiem lub roku z przedziału od 2020 do 2099. Przy braku wskazówki przypisywano EC. Taka reguła może zbyt często wskazywać akcje.
3. **Słownik ze zbioru uczącego.** Uwzględniono słowa występujące w nazwach co najmniej 15 instrumentów, z których przynajmniej 90% należało do jednej klasy. Każde słowo liczono najwyżej raz dla danego kodu. Przy kilku pasujących hasłach decydowały kolejno odsetek zgodnych przypisań, liczba obserwacji i kolejność alfabetyczna. W przypadku braku hasła przypisywano DBT. Progi przyjęto przed testem zewnętrznym, bez ich optymalizacji.

<details><summary>Kod w Pythonie (1)</summary>

~~~python
from experiment import read_sample, split, fit, predict, metrics, detail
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

Słowo POOL wystąpiło w nazwach 7 438 instrumentów w zbiorze uczącym. W 95,5% przypadków fundusze podały kategorię ABS-MBS. Dlatego słowo POOL znalazło się w słowniku. Słownik rozpoznaje tylko pełne słowa.

## Zamiana tekstu na cechy liczbowe

Modele korzystają również z części słów. Na przykład w słowie BOND występują fragmenty BON i OND. W poniższym wyniku spacja oznacza początek lub koniec słowa.

Metoda TF-IDF zamienia nazwę na zestaw liczb. TF uwzględnia liczbę wystąpień fragmentu w danej nazwie. IDF zmniejsza wagę fragmentów powtarzających się w wielu nazwach. Na koniec każdy niezerowy wektor przeskalowano do długości 1, aby sam rozmiar opisu nie przesądzał o wielkości jego wartości.

Użyto fragmentów o długości trzech i czterech znaków, które wystąpiły w co najmniej trzech opisach. Limit wynosił 18 000 cech. Listę fragmentów i ich wagi wyznaczono wyłącznie na zbiorze uczącym.

<details><summary>Kod w Pythonie (2)</summary>

~~~python
print('Przykładowe fragmenty:', vec.build_analyzer()('BOND'))
print('Rozmiar słownika TF-IDF:', len(vec.vocabulary_))
print('Liczba iteracji uczenia:', {name: model.n_iter_ for name, model in models.items()})
~~~

</details>

~~~text
Przykładowe fragmenty: [' bo', 'bon', 'ond', 'nd ', ' bon', 'bond', 'ond ']
Rozmiar słownika TF-IDF: 18000
Liczba iteracji uczenia: {'Regresja': array([43], dtype=int32), 'SVM': 114}
~~~

## Jak oba modele wybierają kategorię?

Każdy model uczy się, które fragmenty nazwy przemawiają za daną kategorią. Przy przewidywaniu mnoży wartości cech przez wyuczone współczynniki, sumuje je i dodaje stałą. To założenie liniowości.

**Regresja logistyczna** przelicza trzy wyniki na oszacowania prawdopodobieństwa o sumie 1. Wybiera kategorię z najwyższą wartością.

**Liniowa maszyna wektorów nośnych (SVM)** osobno porównuje każdą klasę z pozostałymi. Szuka granicy z możliwie szerokim odstępem między klasami, uwzględniając koszt błędów. Wygrywa najwyższa z trzech ocen. Oceny mogą być ujemne i nie są prawdopodobieństwami.

W obu modelach regularyzacja L2 ogranicza nadmiernie duże współczynniki. Zachowano ustawienie C = 1. Wagi klas są odwrotnie proporcjonalne do liczby przykładów w zbiorze uczącym. Dzięki temu pojedyncza akcja ma większą wagę w uczeniu niż pojedynczy instrument dłużny. Szczegóły zawiera [experiment.py](experiment.py).

## Miary oceny

- **Trafność** określa udział wszystkich wskazań zgodnych z raportem.
- **Precyzja** odpowiada np. na pytanie, ile spośród wskazań „akcja” potwierdzają raporty.
- **Pełność** określa, jaką część wszystkich akcji z raportów model rozpoznał.
- **F1** łączy precyzję i pełność jednej klasy za pomocą średniej harmonicznej. Niska wartość jednej z miar obniża F1.
- **Macro F1** to średnia arytmetyczna trzech wyników F1. Każda klasa ma tę samą wagę, dlatego ta miara służy do wyboru metody.

[Definicje miar w dokumentacji scikit-learn](https://scikit-learn.org/stable/modules/model_evaluation.html#classification-metrics)

<details><summary>Kod w Pythonie (3)</summary>

~~~python
pred, _ = predict(fitted, valid.title)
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
grey, green = '#536A5D', '#175634'
ax = scores.macro_f1.plot.barh(color=[grey,grey,grey,green,green], width=.63)
ax.set(xlim=(0,1.05), xlabel='Macro F1 na walidacji', ylabel='')
ax.bar_label(ax.containers[0], labels=[f'{v:.4f}'.replace('.', ',') for v in scores.macro_f1], padding=4)
plt.tight_layout()
plt.show()
~~~

</details>

![Macro F1 metod na walidacji](results/wykres-2.png)

Najwyższe Macro F1 na walidacji uzyskano dla SVM (0,8834). Słownik osiągnął trafność 91,1% i Macro F1 równe 0,8105. Trafność liczy każdy instrument tak samo, więc najliczniejsza klasa ma na nią największy wpływ. Macro F1 daje taką samą wagę również rzadkim akcjom.

## Co się dzieje, gdy w nazwie brakuje hasła ze słownika?

W obu grupach porównano trafność słownika i SVM. Podział na grupy zależy wyłącznie od występowania znanego słowa w nazwie.

<details><summary>Kod w Pythonie (5)</summary>

~~~python
known_words = set(dictionary.word)
has_word = valid.title.str.split().map(lambda words: bool(known_words.intersection(words)))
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

W nazwach 1 212 instrumentów nie wystąpiło żadne hasło ze słownika. W tej grupie domyślne przypisanie DBT dało 55,5% trafień. SVM poprawnie rozpoznał 66,3% tych samych instrumentów. Fragmenty słów dostarczyły zatem informacji przydatnych również dla części nazw bez dopasowania słownikowego.

Na walidacji najniższą precyzję odnotowano dla akcji. Dlatego jednym z punktów odniesienia w teście zewnętrznym było sprawdzenie najpierw wskazań „akcja”. Porównano je z losowaniem oraz z pierwszeństwem najmniej jednoznacznych wskazań SVM.

[Wróć do spisu](#cztery-notatniki-projektu)

<a name="n4"></a>

# 4. Ocena końcowa i kolejność kontroli

**Jak wybrać wpisy do sprawdzenia?** Najpierw oceniono, jak często model odtwarza kategorię funduszu. Następnie dla tych samych prognoz zmieniano tylko kolejność sprawdzania wpisów. Limit 20% to założenie o liczbie kontroli. Sprawdzenie poszczególnych wpisów może trwać różnie. Limit nie określa procentu czasu pracy.

Do oceny końcowej wybrano liniową maszynę wektorów nośnych (SVM) na podstawie wyniku walidacji. Aby notatnik działał samodzielnie, powtórzono uczenie na tych samych 48 351 instrumentach. Do zbioru uczącego nie dodano danych walidacyjnych. Wyniki testu wewnętrznego z 2024 r. były znane z pilotażu. Nową ocenę przeprowadzono na próbie z 2025 r. zgodnie z [wcześniej zapisanym planem](PROTOKOL.md).

<details><summary>Kod w Pythonie (1)</summary>

~~~python
import pandas as pd
import numpy as np
from experiment import (ROOT, read_sample, split, check_disjoint, fit, evaluate,
                        review_order, review_examples)

data = read_sample('sample.csv.gz')
train, valid, test = split(data)
external = read_sample('external.csv.gz')
check_disjoint(data, external)
print(pd.read_csv(ROOT / 'results/audit.csv').set_index('rok').T)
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

W wydaniu z IV kwartału 2025 r. po wstępnej kwalifikacji pozostało 320 550 kodów. W przypadku 12 324 kodów (3,8%) w wydaniu sprzed roku nie wystąpiła ani wybrana nazwa, ani grupa wyznaczona przez pierwsze sześć znaków kodu. Wyniki testu dotyczą tylko tej grupy. Przy porównywaniu okresów znaczenie mają również różnice w składzie klas i częstości powtórzeń nazw.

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

Jeśli ten sam opis dotyczy np. dziesięciu kodów, każdy dostaje wagę 1/10. W ten sposób wszystkie wystąpienia danej nazwy mają łącznie wagę 1. Następnie ponownie obliczono Macro F1 na podstawie ważonych liczb trafień i pomyłek. Nie zmieniano modelu.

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

Po zmianie wag Macro F1 dla SVM wyniosło 0,9129 wobec 0,9128 przy równej wadze kodów. Wniosek o przewadze nad słownikiem nie zależy tu od wielokrotnych wystąpień tych samych nazw.

## Jak odczytać macierz pomyłek?

Wiersze oznaczają klasy zgłoszone przez fundusze, a kolumny wskazania SVM. Na przekątnej znajduje się 11 530 zgodnych odpowiedzi. Przykładowo 170 w wierszu EC i kolumnie DBT oznacza, że model przypisał kategorię długu 170 instrumentom opisanym w raportach jako akcje.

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

W danych dla FIGMA INC i ALEANNA INC fundusze zgłosiły akcje. Dla pierwszej nazwy model wskazał akcję, dla drugiej instrument dłużny. Rozbieżność jest powodem do weryfikacji. Sama nazwa nie pozwala ustalić, czy przypisanie w raporcie jest prawidłowe.

## Jak wykorzystać ograniczoną liczbę kontroli?

Przyjęto możliwość sprawdzenia jednej piątej wpisów. Mała różnica między dwoma najwyższymi wynikami SVM oznacza niejednoznaczny wybór. W porównaniu zachowano ten sam zestaw wskazań SVM i tę samą liczbę kontroli.

Dla obu wariantów losowych obliczono średni wynik, jakiego można się spodziewać przy wielokrotnym losowaniu. Przy pierwszeństwie akcji do kolejki wchodzą wszystkie wskazania EC (1 416). Zawierają one 233 rozbieżności. Pozostałe 1 048 miejsc przypada losowym wpisom z innych klas.

W wariancie SVM jedynym kryterium kolejności jest różnica ocen. Przy identycznej różnicy decyduje losowanie ze stałym ustawieniem (42). Pozwala to uzyskać tę samą kolejność przy każdym uruchomieniu na tych samych danych.

<details><summary>Kod w Pythonie (6)</summary>

~~~python
queue = final['review']
k = len(external) // 5
order = review_order(gap25)
found = wrong.to_numpy()[order[:k]].sum()
assert found == queue.loc['Mała różnica SVM', 'wykryte']
print(queue[['kontrole', 'wykryte', 'poza_kolejka']].round(2).to_string())

# Remis w miejscu, w którym kończy się limit kontroli.
cutoff = gap25[order[k - 1]]
tied = gap25 == cutoff
print('Wcześniejsze pozycje:', int((gap25 < cutoff).sum()))
print('Pozycje z tą samą różnicą ocen:', int(tied.sum()))
print('Rozbieżności wśród nich:', int(wrong[tied].sum()))

# Odczyt ocen trzech klas w kolejności zwracanej przez SVM.
cases = review_examples(external, pred25, gap25)
published = pd.read_csv(ROOT / 'results/examples.csv')
pd.testing.assert_frame_equal(cases.reset_index(drop=True), published, atol=1e-8)
vectorizer, models, _, _ = fitted
svm = models['SVM']
scores = pd.DataFrame(svm.decision_function(vectorizer.transform(cases.title)),
                      columns=svm.classes_, index=cases.index)
assert scores.idxmax(axis=1).equals(cases.model)
print(cases.join(scores)[['title', 'EC', 'DBT', 'ABS-MBS', 'gap', 'rank', 'category']]
      .round(3).to_string(index=False))
~~~

</details>

~~~text
                  kontrole  wykryte  poza_kolejka
Losowo                2464   158.75        635.25
Najpierw EC           2464   286.90        507.10
Mała różnica SVM      2464   568.00        226.00
Wcześniejsze pozycje: 2461
Pozycje z tą samą różnicą ocen: 7
Rozbieżności wśród nich: 0
                    title     EC    DBT  ABS-MBS   gap  rank category
              ALEANNA INC  0.058  0.136   -1.461 0.078   113       EC
                FIGMA INC -0.002 -0.805   -0.325 0.323   543       EC
FANNIE MAE POOL FN DD1888 -1.893 -0.854    0.819 1.673  3547      DBT
~~~

**Jak powstało 113. miejsce ALEANNA INC?** W kolumnach EC, DBT i ABS-MBS są oceny modelu. Najwyższa to 0,136 dla długu, druga to 0,058 dla akcji. Różnica (`gap`) wynosi około 0,078 punktu. W kolejce uporządkowanej od najmniejszej różnicy przed tym wpisem znalazło się 112 innych. Kolumna `rank` oznacza miejsce w kolejce, a `category` zawiera odpowiedź funduszu.

- **ALEANNA INC, miejsce 113.** Model wskazał dług, a fundusz akcję. Kontrola objęła rozbieżność.
- **FIGMA INC, miejsce 543.** Wszystkie trzy oceny były ujemne. Najwyższą otrzymała akcja. Zapis funduszu był taki sam. Kontrola zajęła jedno miejsce w limicie.
- **FANNIE MAE POOL FN DD1888, miejsce 3 547.** Model wskazał papier hipoteczny, a fundusz dług. Duża różnica ocen nie zagwarantowała zgodności. Wpis znalazł się poza limitem.

**Czy remis miał wpływ na wynik?** Po 2 461 wpisach zostały trzy miejsca. Siedem kolejnych instrumentów miało identyczną różnicę ocen. Dla każdego model zgadzał się z raportem. Każdy wybór trzech z tych siedmiu wpisów dałby więc 568 rozbieżności.

Przykłady wybrano po obliczeniu wyników. Ocenę przeprowadzono na wszystkich 12 324 wpisach.

## Ile rozbieżności obejmuje kontrola?

Na osi poziomej odczytuje się, jaką część wpisów już sprawdzono. Oś pionowa pokazuje, jaka część wszystkich rozbieżności znalazła się w tej grupie. Przerywana linia przedstawia średni wynik losowania.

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

Tym razem oceniany jest wybór wpisów do kontroli. Każda rozbieżność liczy się tak samo, bez względu na kategorię instrumentu.

- **Precyzja** odpowiada na pytanie, jaki odsetek sprawdzonych wpisów zawiera rozbieżność.
- **Pełność** odpowiada na pytanie, jaki odsetek wszystkich rozbieżności objęto kontrolą.

Każdy punkt krzywej odpowiada innej granicy różnicy ocen. Funkcja obliczająca krzywą traktuje większy wynik jako silniejszy sygnał rozbieżności. Dlatego w kodzie użyto `-gap25`. W ten sposób mniejsza różnica ocen daje wyższy priorytet. Przy jednym progu wszystkie wpisy o identycznym wyniku wchodzą razem. Wariant z limitem 2 464 miejsc rozstrzyga taki remis losowo.

AP (ang. *average precision*) łączy wyniki dla różnych progów, ważąc precyzję przyrostem pełności. To miara całej kolejności. Precyzję przy ustalonym limicie obliczono osobno.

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

**Wynik dla całej kolejności.** Średnia precyzja (AP) wyniosła 0,307. Dla porównania, rozbieżności stanowiły 6,4% wszystkich wpisów.

**Wynik przy limicie 2 464 kontroli.** W kolejce znalazło się 568 z 794 rozbieżności. Pełność wyniosła 71,5% (568 z 794), a precyzja 23,1% (568 z 2 464). Przy losowaniu oczekiwano około 159 rozbieżności, przy pierwszeństwie wskazań EC około 287. Poza limitem zostało 226 rozbieżności wśród 9 860 wpisów (2,3%).

**Rekomendacja.** W teście z 2025 r. najwyższe Macro F1 uzyskał liniowy SVM. Najwięcej rozbieżności objęła kontrola wpisów o najmniejszej różnicy ocen. Analityk może w ten sposób ustalić kolejność kontroli. Kategorię powinien potwierdzić w niezależnym źródle, np. w dokumentacji emisji.

**Zakres wniosku.** Model zawsze wskazuje jedną z trzech klas. Zastosowanie wymaga więc listy inwestycji ograniczonej do tych klas. Pominięto kody o sprzecznych kategoriach. W badaniu zmierzono zgodność z raportami. Nie mierzono liczby pomyłek funduszy, czasu pracy ani oszczędności.

[Wróć do spisu](#cztery-notatniki-projektu)
