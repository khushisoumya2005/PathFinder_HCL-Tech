"""ML recommender - wraps TF-IDF + LinearSVC model for course prediction."""

import os
import re
import logging
from typing import List, Dict, Optional, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity

logger = logging.getLogger(__name__)

_MODEL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_DATA_DIR = os.path.join(_MODEL_DIR, "data")

_vectorizer = None
_classifier = None
_train_df = None
_Xtr = None
_course_to_positions: Dict[str, List[int]] = {}
_course_to_reviews: Dict[str, List[str]] = {}


def strip_course_name(text: str, course: str) -> str:
    """Remove course name mentions from a review."""
    pattern = re.compile(re.escape(course), re.IGNORECASE)
    return pattern.sub(" ", text)


def load_model(train_csv_path: Optional[str] = None) -> None:
    """Load vectorizer, classifier, and training data."""
    global _vectorizer, _classifier, _train_df, _Xtr
    global _course_to_positions, _course_to_reviews

    vec_path = os.path.join(_MODEL_DIR, "vectorizer.joblib")
    clf_path = os.path.join(_MODEL_DIR, "classifier.joblib")

    if train_csv_path is None:
        train_csv_path = os.path.join(_MODEL_DIR, "train.csv")

    # Load or train vectorizer + classifier
    if os.path.exists(vec_path) and os.path.exists(clf_path):
        logger.info("Loading existing vectorizer and classifier...")
        _vectorizer = joblib.load(vec_path)
        _classifier = joblib.load(clf_path)
    else:
        logger.info("Artifacts not found. Training from train.csv...")
        _train_model(train_csv_path)
        joblib.dump(_vectorizer, vec_path)
        joblib.dump(_classifier, clf_path)
        logger.info("Saved vectorizer.joblib and classifier.joblib")

    # Load training data and build TF-IDF matrix
    logger.info("Loading training data...")
    _train_df = pd.read_csv(train_csv_path)
    _train_df["Reviews_clean"] = [
        strip_course_name(text, course)
        for text, course in zip(_train_df["Reviews"], _train_df["Course"])
    ]

    logger.info("Transforming training reviews with TF-IDF...")
    _Xtr = _vectorizer.transform(_train_df["Reviews_clean"])

    # Precompute course-to-position index for fast slicing
    _course_to_positions = {}
    _course_to_reviews = {}
    for pos, (course, review) in enumerate(
        zip(_train_df["Course"].values, _train_df["Reviews"].values)
    ):
        _course_to_positions.setdefault(course, []).append(pos)
        _course_to_reviews.setdefault(course, []).append(review)

    logger.info(
        f"Model loaded: {len(_train_df)} training rows, "
        f"{len(_course_to_positions)} courses, "
        f"{_Xtr.shape[1]} TF-IDF features"
    )


def _train_model(train_csv_path: str) -> None:
    """Train TF-IDF + LinearSVC from scratch."""
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.svm import LinearSVC

    train = pd.read_csv(train_csv_path)
    train["Reviews_clean"] = [
        strip_course_name(text, course)
        for text, course in zip(train["Reviews"], train["Course"])
    ]

    _vectorizer.__class__  # will be set below
    vec = TfidfVectorizer(
        max_features=50_000, ngram_range=(1, 2), min_df=2, sublinear_tf=True
    )
    Xtr = vec.fit_transform(train["Reviews_clean"])

    clf = LinearSVC(C=1)
    clf.fit(Xtr, train["Course"])

    # Set globals
    import ml.recommender as mod
    mod._vectorizer = vec
    mod._classifier = clf


def predict_course(review_text: str) -> Tuple[str, np.ndarray]:
    """Predict the most relevant course for input text."""
    if _vectorizer is None or _classifier is None:
        raise RuntimeError("Model not loaded. Call load_model() first.")

    X = _vectorizer.transform([review_text])
    prediction = _classifier.predict(X)[0]
    scores = _classifier.decision_function(X)[0]

    return prediction, scores


def get_similar_reviews(
    review_text: str,
    course: Optional[str] = None,
    top_k: int = 10,
) -> List[Dict]:
    """Find similar training reviews for a given input."""
    if _vectorizer is None or _classifier is None:
        raise RuntimeError("Model not loaded. Call load_model() first.")

    if course is None:
        course, _ = predict_course(review_text)

    if course not in _course_to_positions:
        return []

    X_input = _vectorizer.transform([review_text])
    positions = _course_to_positions[course]
    sub_matrix = _Xtr[positions]
    sims = cosine_similarity(X_input, sub_matrix).ravel()

    top_local = np.argsort(-sims)[:top_k]
    train_index_vals = _train_df["Index"].values
    train_reviews = _train_df["Reviews"].values
    train_courses = _train_df["Course"].values

    results = []
    for j in top_local:
        pos = positions[j]
        results.append({
            "index": int(train_index_vals[pos]),
            "review": train_reviews[pos],
            "course": train_courses[pos],
            "similarity_score": round(float(sims[j]), 4),
        })

    return results


def get_recommendations(
    interest_text: str,
    top_k: int = 10,
) -> Dict:
    """Full recommendation pipeline: predict course, find similar reviews.

    Returns:
        Dict with keys: predicted_course, all_course_scores, similar_reviews
    """
    if _vectorizer is None or _classifier is None:
        raise RuntimeError("Model not loaded. Call load_model() first.")

    predicted_course, scores = predict_course(interest_text)
    similar = get_similar_reviews(interest_text, course=predicted_course, top_k=top_k)

    # Build course -> score mapping
    all_courses = _classifier.classes_
    course_scores = {
        course: round(float(score), 4)
        for course, score in zip(all_courses, scores)
    }

    # Top 5 courses by score
    top_courses = sorted(course_scores.items(), key=lambda x: -x[1])[:5]

    return {
        "predicted_course": predicted_course,
        "top_courses": [
            {"course": c, "score": s} for c, s in top_courses
        ],
        "similar_reviews": similar,
    }


def get_course_reviews(course_name: str, limit: int = 5) -> List[str]:
    """Get sample reviews for a specific course."""
    if course_name in _course_to_reviews:
        return _course_to_reviews[course_name][:limit]
    return []


def get_all_courses() -> List[str]:
    """Return list of all course names the model knows about."""
    if _classifier is None:
        return []
    return list(_classifier.classes_)


def get_training_stats() -> Dict:
    """Return basic stats about the training data."""
    if _train_df is None:
        return {}
    return {
        "total_reviews": len(_train_df),
        "total_courses": _train_df["Course"].nunique(),
        "courses": sorted(_train_df["Course"].unique().tolist()),
    }
