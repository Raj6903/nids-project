import json
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")  # save charts to files, no window
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (ConfusionMatrixDisplay, accuracy_score,
                             classification_report,
                             precision_recall_fscore_support)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

ROOT = Path(__file__).parent.parent
OUT = ROOT / "ml" / "results"
OUT.mkdir(exist_ok=True)
# Identifiers are removed so the model learns behaviour, not addresses
DROP = ["Flow ID", "Source IP", "Source Port", "Destination IP",
        "Destination Port", "Timestamp", "Label"]


def family(label):
    if label.startswith("DoS"):
        return "DoS"
    if label.startswith("Web Attack"):
        return "WebAttack"
    if label.endswith("Patator"):
        return "BruteForce"
    return label


parts = []
for f in sorted((ROOT / "data" / "cicids").glob("*.csv")):
    print("Reading", f.name)
    for chunk in pd.read_csv(f, encoding="latin-1", chunksize=100_000,
                             skipinitialspace=True, low_memory=False):
        chunk.columns = chunk.columns.str.strip()
        chunk = chunk.dropna(subset=["Label"])
        normal = chunk["Label"] == "BENIGN"
        parts.append(pd.concat([chunk[normal].sample(frac=0.1, random_state=42),
                                chunk[~normal]]))

raw = pd.concat(parts, ignore_index=True)
df = raw.drop(columns=DROP, errors="ignore").apply(pd.to_numeric, errors="coerce")
df["Label"] = raw["Label"].map(family)
df = df.replace([np.inf, -np.inf], np.nan).dropna().drop_duplicates()

# Limit large classes and drop classes too rare to evaluate
df = pd.concat(
    g.sample(min(len(g), 60000 if name == "BENIGN" else 20000), random_state=42)
    for name, g in df.groupby("Label") if len(g) >= 100
)
print(df["Label"].value_counts())

X, y = df.drop(columns="Label"), df["Label"]
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.3, stratify=y, random_state=42)

models = {
    "Logistic Regression": make_pipeline(
        StandardScaler(),
        LogisticRegression(max_iter=1000, class_weight="balanced")),
    "Decision Tree": DecisionTreeClassifier(
        class_weight="balanced", random_state=42),
    "Random Forest": RandomForestClassifier(
        n_estimators=100, class_weight="balanced", n_jobs=-1, random_state=42),
}

results, best_name, best_f1 = {}, None, 0
for name, model in models.items():
    print(f"\nTraining {name}...")
    model.fit(X_train, y_train)
    pred = model.predict(X_test)
    p, r, f1, _ = precision_recall_fscore_support(
        y_test, pred, average="macro", zero_division=0)
    results[name] = {"accuracy": accuracy_score(y_test, pred),
                     "precision": p, "recall": r, "f1": f1}
    print(classification_report(y_test, pred, digits=3, zero_division=0))
    ConfusionMatrixDisplay.from_predictions(y_test, pred, xticks_rotation=45)
    plt.title(name)
    plt.tight_layout()
    plt.savefig(OUT / f"cm_{name.replace(' ', '_')}.png", dpi=150)
    plt.close()
    if f1 > best_f1:
        best_name, best_f1 = name, f1

forest = models["Random Forest"]
pd.Series(forest.feature_importances_, index=X.columns).nlargest(15).plot.barh()
plt.gca().invert_yaxis()
plt.tight_layout()
plt.savefig(OUT / "feature_importance.png", dpi=150)

(OUT / "results.json").write_text(json.dumps(results, indent=2))
joblib.dump({"model": models[best_name], "features": list(X.columns)},
            ROOT / "ml" / "model.joblib")
# Unseen test rows, for the upload demo later
X_test.assign(Label=y_test).sample(500, random_state=42).to_csv(
    ROOT / "data" / "flows_test.csv", index=False)
print("\nBest model:", best_name)