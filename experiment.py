"""Eksperyment dla trzech kategorii N-PORT. Dane wejściowe to wyłącznie nazwy."""
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.pipeline import make_pipeline
from sklearn.metrics import classification_report, confusion_matrix, f1_score

classes = ['EC', 'DBT', 'ABS-MBS']


def split(data):
    # Drugi znak skrótu przydziela całe grupy do jednego zbioru.
    bucket = data.grp.str[1].map(lambda c: int(c, 16))
    train = data[bucket < 10]
    valid = data[bucket.between(10, 12) & ~data.title.isin(train.title)]
    test = data[(bucket > 12) & ~data.title.isin(data[bucket <= 12].title)]
    for col in ['grp', 'title']:
        assert not set(train[col]) & set(valid[col])
        assert not set(test[col]) & set(pd.concat([train, valid])[col])
    return train, valid, test


def rules(titles):
    mortgage = titles.str.contains(r'\b(?:MORTGAGE|MBS|CMBS|RMBS|FNMA|FHLMC|GNMA|FANNIE|FREDDIE|GNR)\b')
    debt = titles.str.contains(r'\b(?:BOND|BONDS|NOTE|NOTES|TREASURY|DEBENTURE|DUE|SR|20[2-9]\d)\b')
    return np.select([mortgage, debt], ['ABS-MBS', 'DBT'], default='EC')


def compare(train, evaluation):
    # Te same cechy dla obu modeli. Słownik i IDF powstają tylko na treningu.
    predictions = {'Reguły': rules(evaluation.title)}
    for name, estimator in [
        ('Regresja', LogisticRegression(max_iter=500, class_weight='balanced')),
        ('SVM', LinearSVC(class_weight='balanced', random_state=42))
    ]:
        model = make_pipeline(TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 4),
                                              min_df=3, max_features=18000),
                              estimator)
        model.fit(train.title, train.category)
        predictions[name] = model.predict(evaluation.title)
    scores = {}
    for name, pred in predictions.items():
        scores[name] = f1_score(evaluation.category, pred, average='macro')
        print(name, round(scores[name], 4))
    return scores, predictions


def details(data, pred):
    print(classification_report(data.category, pred, labels=classes, digits=3))
    print(pd.DataFrame(confusion_matrix(data.category, pred, labels=classes),
                       index=classes, columns=classes))
    print(data.assign(pred=pred).query('category != pred')[['title','category','pred']]
          .sample(6, random_state=42).to_string(index=False))

