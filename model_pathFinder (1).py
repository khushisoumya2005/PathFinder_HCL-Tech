import re
import time

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, recall_score
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.model_selection import train_test_split
from sklearn.svm import LinearSVC

TRAIN_PATH = "train.csv"
TEST_PATH = "test.csv"
SUBMISSION_PATH = "submission.csv"

RANDOM_STATE = 42
TOP_K = 10


def strip_course_name(text: str, course: str) -> str:
    """Remove literal course-name mentions from a review (case-insensitive)."""
    pattern = re.compile(re.escape(course), re.IGNORECASE)
    return pattern.sub(" ", text)


def load_and_clean_train(path: str) -> pd.DataFrame:
    train = pd.read_csv(path)
    train["Reviews_clean"] = [
        strip_course_name(text, course)
        for text, course in zip(train["Reviews"], train["Course"])
    ]
    return train


def validate_model(train: pd.DataFrame) -> None:
    """Quick sanity check: train/val split, report accuracy + macro recall."""
    X_train, X_val, y_train, y_val = train_test_split(
        train["Reviews_clean"],
        train["Course"],
        test_size=0.15,
        stratify=train["Course"],
        random_state=RANDOM_STATE,
    )
    vec = TfidfVectorizer(max_features=50_000, ngram_range=(1, 2), min_df=2,
                           sublinear_tf=True)
    Xtr = vec.fit_transform(X_train)
    Xval = vec.transform(X_val)

    clf = LinearSVC(C=1)
    clf.fit(Xtr, y_train)
    pred = clf.predict(Xval)

    acc = accuracy_score(y_val, pred)
    macro_recall = recall_score(y_val, pred, average="macro")
    print(f"[validation] accuracy={acc:.4f}  macro_recall={macro_recall:.4f}")


def train_final_model(train: pd.DataFrame):
    """Fit TF-IDF + LinearSVC on the FULL training set."""
    vec = TfidfVectorizer(max_features=50_000, ngram_range=(1, 2), min_df=2,
                           sublinear_tf=True)
    Xtr = vec.fit_transform(train["Reviews_clean"])

    clf = LinearSVC(C=1)
    clf.fit(Xtr, train["Course"])

    return vec, clf, Xtr


def build_recommendations(train: pd.DataFrame, test: pd.DataFrame,
                           vec: TfidfVectorizer, clf: LinearSVC,
                           Xtr) -> pd.DataFrame:
    """Predict course per test review, then rank same-course train reviews
    by cosine similarity to build the top-10 Index_list."""

    Xtest = vec.transform(test["Reviews"])
    pred_course = clf.predict(Xtest)

    # Precompute train row positions per course for fast slicing
    course_to_positions = {}
    for pos, c in enumerate(train["Course"].values):
        course_to_positions.setdefault(c, []).append(pos)

    train_index_vals = train["Index"].values

    index_lists = []
    t0 = time.time()
    for i in range(Xtest.shape[0]):
        course = pred_course[i]
        positions = course_to_positions[course]
        sub_matrix = Xtr[positions]
        sims = cosine_similarity(Xtest[i], sub_matrix).ravel()
        top_local = np.argsort(-sims)[:TOP_K]
        top_positions = [positions[j] for j in top_local]
        top_indices = [int(train_index_vals[p]) for p in top_positions]
        index_lists.append(top_indices)
        if i % 2000 == 0:
            print(f"  {i}/{Xtest.shape[0]} recommendations built "
                  f"({time.time() - t0:.1f}s)")

    result = pd.DataFrame({
        "Index": test["Index"].values,
        "Index_list": index_lists,
    })
    return result


def main():
    print("Loading & cleaning training data...")
    train = load_and_clean_train(TRAIN_PATH)


    RUN_VALIDATION = False
    if RUN_VALIDATION:
        print("Validating model on held-out split...")
        validate_model(train)

    print("Training final model on full training data...")
    vec, clf, Xtr = train_final_model(train)
    joblib.dump(vec, "vectorizer.joblib")
    joblib.dump(clf, "classifier.joblib")

    print("Loading test data & building recommendations...")
    test = pd.read_csv(TEST_PATH)
    submission = build_recommendations(train, test, vec, clf, Xtr)

    submission.to_csv(SUBMISSION_PATH, index=False)
    print(f"Wrote {SUBMISSION_PATH} with shape {submission.shape}")


if __name__ == "__main__":
    main()
