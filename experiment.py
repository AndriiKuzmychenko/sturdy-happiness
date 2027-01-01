"""Porównanie pięciu metod. Przy przewidywaniu każda metoda korzysta tylko z nazwy."""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from threadpoolctl import threadpool_limits
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_recall_fscore_support

classes = ['EC', 'DBT', 'ABS-MBS']


ROOT = Path(__file__).resolve().parent


def read_sample(name):
    df = pd.read_csv(ROOT / name, dtype=str, keep_default_na=False)
    if list(df.columns) != ['grp', 'title', 'category']:
        raise ValueError('Nieoczekiwany układ kolumn')
    if not df.grp.str.fullmatch('[a-f0-9]{32}').all():
        raise ValueError('Niepoprawny klucz grupy')
    if not df.title.str.strip().str.len().ge(3).all() or set(df.category) != set(classes):
        raise ValueError('Niepoprawna nazwa lub kategoria')
    return df


def check_disjoint(first, second):
    for col in ['grp', 'title']:
        if not set(first[col]).isdisjoint(second[col]):
            raise ValueError(f'Wspólne wartości w kolumnie {col}')


def split(data):
    # Drugi znak klucza grp wyznacza zbiór dla całej grupy instrumentów.
    bucket = data.grp.str[1].map(lambda c: int(c, 16))
    train = data[bucket < 10]
    # Najpierw zachowujemy nazwy z treningu, potem z walidacji. W teście zostają nowe nazwy.
    valid = data[bucket.between(10, 12) & ~data.title.isin(train.title)]
    test = data[(bucket > 12) & ~data.title.isin(data[bucket <= 12].title)]
    check_disjoint(train, valid)
    check_disjoint(pd.concat([train, valid]), test)
    return train, valid, test


def rules(titles):
    mortgage = titles.str.contains(r'\b(?:MORTGAGE|MBS|CMBS|RMBS|FNMA|FHLMC|GNMA|FANNIE|FREDDIE|GNR)\b')
    debt = titles.str.contains(r'\b(?:BOND|BONDS|NOTE|NOTES|TREASURY|DEBENTURE|DUE|SR|20[2-9]\d)\b')
    return np.select([mortgage, debt], ['ABS-MBS', 'DBT'], default='EC')


def word_dictionary(train):
    """Powtórzenie słowa w jednej nazwie nie zwiększa liczby instrumentów z tym słowem."""
    words = train[['title', 'category']].reset_index(drop=True)
    words['word'] = words.title.str.split().map(lambda x: sorted(set(x)))
    counts = words.explode('word').groupby(['word', 'category']).size().unstack(fill_value=0)
    total = counts.sum(axis=1)
    purity = counts.max(axis=1) / total
    table = pd.DataFrame({'class': counts.idxmax(axis=1), 'n': total, 'share': purity})
    return table[(total >= 15) & (purity >= 0.90)].reset_index().sort_values(
        ['share', 'n', 'word'], ascending=[False, False, True], ignore_index=True)


def dictionary_predict(titles, table, fallback):
    order = dict(zip(table.word, table.index))
    labels = dict(zip(table.word, table['class']))

    # Wcześniejszy wiersz słownika ma pierwszeństwo, gdy nazwa zawiera kilka znanych słów.
    def classify(title):
        found = [w for w in title.split() if w in labels]
        return labels[min(found, key=order.get)] if found else fallback

    return titles.map(classify).to_numpy()


def fit(train):
    """Jednorazowe dopasowanie słownika i obu modeli na zbiorze uczącym."""
    vec = TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 4),
                          min_df=3, max_features=18000)
    x = vec.fit_transform(train.title)
    models = {
        'Regresja': LogisticRegression(max_iter=500, class_weight='balanced'),
        'SVM': LinearSVC(class_weight='balanced', random_state=42),
    }
    with threadpool_limits(limits=1):
        for model in models.values():
            model.fit(x, train.category)
    return vec, models, word_dictionary(train), train.category.mode().iloc[0]


def predict(fitted, titles):
    """Klasyfikacja wyłącznie na podstawie nazw."""
    vec, models, table, majority = fitted
    x = vec.transform(titles)
    answer = pd.DataFrame({
        'Większość': majority,
        'Reguły': rules(titles),
        'Słownik': dictionary_predict(titles, table, majority),
        **{name: model.predict(x) for name, model in models.items()}
    }, index=titles.index)
    # Dwie największe oceny znajdują się na końcu posortowanego wiersza.
    scores = np.sort(models['SVM'].decision_function(x), axis=1)
    margin = scores[:, -1] - scores[:, -2]
    return answer, margin


def metrics(data, predictions):
    rows = []
    # W dodatkowym wariancie łączna waga każdej unikalnej nazwy wynosi 1.
    weights = 1 / data.title.map(data.title.value_counts())
    for name, pred in predictions.items():
        rows.append({
            'metoda': name,
            'macro_f1': f1_score(data.category, pred, labels=classes, average='macro'),
            'trafnosc': accuracy_score(data.category, pred),
            'macro_f1_nazwy': f1_score(data.category, pred, labels=classes,
                                        average='macro', sample_weight=weights)
        })
    return pd.DataFrame(rows).set_index('metoda')


def detail(y, pred):
    cm = pd.DataFrame(confusion_matrix(y, pred, labels=classes), index=classes, columns=classes)
    cm.index.name = 'raport'
    p, r, f, n = precision_recall_fscore_support(y, pred, labels=classes, zero_division=0)
    by_class = pd.DataFrame({'precyzja': p, 'pelnosc': r, 'f1': f, 'liczba': n}, index=classes)
    return cm, by_class


def review_order(margin):
    """Najpierw najmniejsze różnice ocen. Tasowanie zmienia tylko kolejność w obrębie remisów."""
    shuffled = np.random.default_rng(42).permutation(len(margin))
    return shuffled[np.argsort(np.asarray(margin)[shuffled], kind='stable')]


def review(y, pred, margin):
    """Te same prognozy SVM i ten sam limit kontroli. Różni się tylko wybór wpisów."""
    y, pred, margin = np.asarray(y), np.asarray(pred), np.asarray(margin)
    if not (len(y) == len(pred) == len(margin) and len(y) >= 5 and np.isfinite(margin).all()):
        raise ValueError('Nieprawidłowe dane wejściowe do ustalenia kolejności kontroli.')
    k = len(y) // 5
    error = pred != y
    ec = pred == 'EC'
    # Przy pierwszeństwie akcji wolne miejsca po wskazaniach EC zajmują inne wpisy.
    # Oczekiwana liczba rozbieżności w grupie to liczba kontroli razy ich udział w grupie.
    ec_first = 0.0
    for group, quota in [(ec, min(k, ec.sum())), (~ec, max(0, k - ec.sum()))]:
        if quota:
            ec_first += quota * error[group].mean()
    order = review_order(margin)
    found = {'Losowo': k * error.mean(), 'Najpierw EC': ec_first,
             'Mała różnica SVM': int(error[order[:k]].sum())}
    result = pd.DataFrame({'wykryte': found})
    result['kontrole'] = k
    result['poza_kolejka'] = error.sum() - result.wykryte
    result['udzial_wykrytych'] = result.wykryte / error.sum() if error.any() else np.nan
    return result


def evaluate(part, fitted):
    predictions, margin = predict(fitted, part.title)
    scores = metrics(part, predictions)
    cm, classes_svm = detail(part.category, predictions.SVM)
    queue = review(part.category, predictions.SVM, margin)
    return {'metrics': scores, 'matrix': cm, 'by_class': classes_svm, 'review': queue}, predictions, margin


def export(results):
    """Zapis tabel dla prezentacji i testów. Jeden wiersz na metodę lub kategorię."""
    folder = ROOT / 'results'
    folder.mkdir(exist_ok=True)
    for name in ['metrics', 'matrix', 'by_class', 'review']:
        tables = {part: tables[name] for part, tables in results.items()}
        table = pd.concat(tables, names=['zbior', 'wariant'])
        table.to_csv(folder / (name + '.csv'), float_format='%.10f', lineterminator='\n')


def review_examples(part, predictions, margin):
    """Pozycje trzech przykładów pochodzą z kolejki obejmującej cały test."""
    # argsort przypisuje każdemu wierszowi miejsce w kolejce. Numeracja zaczyna się od 1.
    rank = review_order(margin).argsort() + 1
    frame = pd.DataFrame({'title': part.title, 'model': predictions.SVM,
                          'gap': margin, 'rank': rank, 'category': part.category})
    names = ['ALEANNA INC', 'FIGMA INC', 'FANNIE MAE POOL FN DD1888']
    return frame[frame.title.isin(names)].sort_values('rank')


def run():
    data = read_sample('sample.csv.gz')
    train, valid, test = split(data)
    external = read_sample('external.csv.gz')
    check_disjoint(data, external)
    fitted = fit(train)
    results = {}
    for key, part in [('walidacja', valid), ('test_2024', test), ('test_2025', external)]:
        results[key], predictions, margin = evaluate(part, fitted)
        if key == 'test_2025':
            examples = review_examples(part, predictions, margin)
        print(key, len(part))
        print(results[key]['metrics'].round(4))
        print(results[key]['review'].round(2))
    export(results)
    examples.to_csv(ROOT / 'results/examples.csv', index=False, float_format='%.8f', lineterminator='\n')


if __name__ == '__main__':
    run()
