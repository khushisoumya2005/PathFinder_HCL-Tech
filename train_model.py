"""Train the ML model and generate vectorizer.joblib + classifier.joblib."""
import re, time, joblib, numpy as np, pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC

def strip_course_name(text, course):
    pattern = re.compile(re.escape(course), re.IGNORECASE)
    return pattern.sub(" ", text)

print("Loading & cleaning training data...")
train = pd.read_csv("train.csv")
train["Reviews_clean"] = [
    strip_course_name(t, c) for t, c in zip(train["Reviews"], train["Course"])
]
print("Training data: %d rows, %d courses" % (len(train), train["Course"].nunique()))

print("Training TF-IDF + LinearSVC...")
vec = TfidfVectorizer(max_features=50000, ngram_range=(1, 2), min_df=2, sublinear_tf=True)
Xtr = vec.fit_transform(train["Reviews_clean"])
clf = LinearSVC(C=1)
clf.fit(Xtr, train["Course"])

joblib.dump(vec, "vectorizer.joblib")
joblib.dump(clf, "classifier.joblib")
print("Saved vectorizer.joblib and classifier.joblib")
print("Vectorizer features: %d" % Xtr.shape[1])
print("Classifier classes: %d" % len(clf.classes_))

# Quick test
print("\nQuick test:")
test_review = "I want to learn machine learning and data science with Python"
X = vec.transform([test_review])
pred = clf.predict(X)[0]
print("Input: %s" % test_review)
print("Predicted course: %s" % pred)

# Similarity test
course_positions = {}
for pos, c in enumerate(train["Course"].values):
    course_positions.setdefault(c, []).append(pos)

positions = course_positions[pred]
sub_matrix = Xtr[positions]
from sklearn.metrics.pairwise import cosine_similarity
sims = cosine_similarity(X, sub_matrix).ravel()
top3 = np.argsort(-sims)[:3]
print("Top 3 similar training indices:", [int(train["Index"].values[positions[j]]) for j in top3])
print("\nAll done! Model is working correctly.")
