import json
from pathlib import Path
import matplotlib.pyplot as plt

from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, classification_report, ConfusionMatrixDisplay

from features import featurize

SENT_PATH = Path("sentences.jsonl")
SPLIT_PATH = Path("split.json")


def load_split_data():
    """Return (train_records, test_records), filtered by split.json paper IDs."""
    with SPLIT_PATH.open(encoding="utf-8") as f:
        split = json.load(f)
    train_papers = set(split["train"])
    test_papers = set(split["test"])

    train_recs, test_recs = [], []
    with SENT_PATH.open(encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if r["paper"] in train_papers:
                train_recs.append(r)
            elif r["paper"] in test_papers:
                test_recs.append(r)
            # dev papers are ignored
    return train_recs, test_recs


def to_Xy(records):
    """Turn records into (feature-dict list, label list)."""
    # enable the w (unigram) and chem (word shape) features
    X = [featurize(record, opts={"w", "chem"}) for record in records]
    y = [record["label"] for record in records]
    return X, y


def main():
    train_recs, test_recs = load_split_data()
    print(f"train: {len(train_recs)} sentences   test: {len(test_recs)} sentences")

    X_train_dicts, y_train = to_Xy(train_recs)
    X_test_dicts, y_test = to_Xy(test_recs)

    # fit the vectorizer on train, transform on test
    vec = DictVectorizer()
    X_train = vec.fit_transform(X_train_dicts)
    X_test = vec.transform(X_test_dicts)
    print(f"vocab size (train features): {len(vec.vocabulary_)}")
    print(f"X_train: {X_train.shape}   X_test: {X_test.shape}")

    # keep only logistic regression
    model = LogisticRegression(max_iter=1000)
    model.fit(X_train, y_train)
    preds = model.predict(X_test)

    # compute overall metrics
    acc = accuracy_score(y_test, preds) * 100
    mf1 = f1_score(y_test, preds, average="macro") * 100
    print(f"\nLogistic Regression (w + chem)")
    print(f"Test Acc: {acc:.2f}% | Test Macro-F1: {mf1:.2f}%\n")

    # print detailed report per class (includes recall)
    print("=== Classification Report ===")
    print(classification_report(y_test, preds, digits=4))

    # plot confusion matrix
    print("Generating confusion matrix...")
    fig, ax = plt.subplots(figsize=(9, 9))

    # pass labels in the specified order
    label_order = ["Bac", "Mot", "Goa", "Obj", "Hyp", "Met", "Exp", "Mod", "Obs", "Res", "Con"]

    ConfusionMatrixDisplay.from_predictions(
        y_test,
        preds,
        labels=label_order,
        xticks_rotation=45,
        cmap="Blues",
        ax=ax
    )

    plt.tight_layout()
    plt.savefig("confusion_matrix.png", dpi=200)
    print("Saved to confusion_matrix.png")


if __name__ == "__main__":
    main()