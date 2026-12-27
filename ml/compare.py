import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support
from sklearn.tree import DecisionTreeClassifier

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "backend"))
from detector import RULES  # same thresholds as the application

META = ["Source IP", "Destination IP", "Destination Port",
        "Protocol", "Timestamp", "Label"]
DROP = ["Flow ID", "Source IP", "Source Port", "Destination IP",
        "Destination Port", "Timestamp", "Label"]
rng = np.random.default_rng(42)
train_parts, test_parts = [], []

for f in sorted((ROOT / "data" / "cicids_full").glob("*.csv")):
    print("Processing", f.name)
    meta = pd.read_csv(f, encoding="latin-1", skipinitialspace=True,
                       usecols=lambda c: c.strip() in META, low_memory=False)
    meta.columns = meta.columns.str.strip()
    meta = meta.dropna(subset=["Label"])

    # Cut the seconds off the time to get one-minute windows
    minute = meta["Timestamp"].str.replace(r"^(\S+ \d+:\d+).*", r"\1", regex=True)
    pair = [meta["Source IP"], meta["Destination IP"], minute]
    tcp = meta["Protocol"] == 6

    ports = meta["Destination Port"].where(tcp).groupby(pair).transform("nunique")
    repeats = meta.groupby(pair + [meta["Destination Port"]])["Label"].transform("size")
    info = pd.DataFrame({
        "label": meta["Label"],
        "rule": tcp & ((ports >= RULES["port_scan"][0]) |
                       (repeats >= RULES["repeated_conn"][0])),
    })
    key = meta["Source IP"] + meta["Destination IP"] + minute
    is_test = pd.util.hash_pandas_object(key, index=False) % 10 < 3

    # Keep a sample: enough to train, and 10% of test traffic
    draw = pd.Series(rng.random(len(meta)), index=meta.index)
    attack = meta["Label"] != "BENIGN"
    keep_train = ~is_test & (draw < np.where(attack, 0.5, 0.08))
    keep_test = is_test & (draw < 0.1)

    for chunk in pd.read_csv(f, encoding="latin-1", skipinitialspace=True,
                             chunksize=100_000, low_memory=False):
        chunk.columns = chunk.columns.str.strip()
        for mask, parts in ((keep_train, train_parts), (keep_test, test_parts)):
            ids = chunk.index.intersection(mask[mask].index)
            X = chunk.loc[ids].drop(columns=DROP, errors="ignore")
            X = X.apply(pd.to_numeric, errors="coerce")
            X = X.replace([np.inf, -np.inf], np.nan).fillna(-1).astype("float32")
            parts.append(X.join(info.loc[ids]))

train, test = pd.concat(train_parts), pd.concat(test_parts)
features = [c for c in train.columns if c not in ("label", "rule")]
y_train, y_test = train["label"] != "BENIGN", test["label"] != "BENIGN"

tree = DecisionTreeClassifier(class_weight="balanced", random_state=42)
tree.fit(train[features], y_train)
ml = tree.predict(test[features])
rule = test["rule"].to_numpy(dtype=bool)

results = {}
for name, pred in {"Rules": rule, "Decision Tree": ml,
                   "Hybrid (either)": rule | ml}.items():
    p, r, f1, _ = precision_recall_fscore_support(
        y_test, pred, average="binary", zero_division=0)
    tn, fp, fn, tp = confusion_matrix(y_test, pred).ravel()
    results[name] = {"precision": p, "recall": r, "f1": f1,
                     "false_positive_rate": fp / (fp + tn)}

print("\nTest flows:", len(test), "| attacks:", int(y_test.sum()))
print(pd.DataFrame(results).T.round(4))
print("\nShare of each attack detected")
found = pd.DataFrame({"label": test["label"], "Rules": rule, "Tree": ml})
print(found[y_test.to_numpy()].groupby("label")[["Rules", "Tree"]].mean().round(3))

(ROOT / "ml" / "results" / "rules_vs_ml.json").write_text(
    json.dumps(results, indent=2))