import json
from io import BytesIO
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ML = Path(__file__).parent.parent / "ml"


def load_metrics():
    return json.loads((ML / "results" / "results.json").read_text())


def predict_csv(data: bytes):
    bundle = joblib.load(ML / "model.joblib")
    df = pd.read_csv(BytesIO(data), skipinitialspace=True)
    df.columns = df.columns.str.strip()
    missing = [c for c in bundle["features"] if c not in df.columns]
    if missing:
        raise ValueError(f"{len(missing)} columns are missing, e.g. {missing[0]}")
    X = df[bundle["features"]].apply(pd.to_numeric, errors="coerce")
    X = X.replace([np.inf, -np.inf], np.nan)
    good = X.notna().all(axis=1)
    if not good.any():
        raise ValueError("No usable rows in this file")
    predicted = bundle["model"].predict(X[good]).tolist()
    actual = (df.loc[good, "Label"].astype(str).tolist()
              if "Label" in df else [None] * len(predicted))
    return list(zip(predicted, actual))