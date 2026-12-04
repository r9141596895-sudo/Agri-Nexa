"""
Reusable scikit-learn compatible feature engineering transformers for Raita Mitra.
Defined in an importable module so joblib artifacts serialize and deserialize cleanly.
"""

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

BASE_CROP_FEATURES = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]
ENGINEERED_CROP_FEATURES = [
    "N",
    "P",
    "K",
    "temperature",
    "humidity",
    "ph",
    "rainfall",
    "npk_total",
    "n_to_p_ratio",
    "n_to_k_ratio",
    "p_to_k_ratio",
    "temp_humidity_index",
    "moisture_aridity_index",
    "ph_neutrality_dev",
]


class AgronomicFeatureEngineer(BaseEstimator, TransformerMixin):
    """
    Transforms raw soil & climate readings (N, P, K, temperature, humidity, ph, rainfall)
    into enriched agronomic features capturing nutrient balance and climate stress.
    """

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        if isinstance(X, pd.DataFrame):
            df = X[BASE_CROP_FEATURES].copy()
        else:
            df = pd.DataFrame(X, columns=BASE_CROP_FEATURES)

        N = df["N"].astype(float)
        P = df["P"].astype(float)
        K = df["K"].astype(float)
        temp = df["temperature"].astype(float)
        hum = df["humidity"].astype(float)
        ph = df["ph"].astype(float)
        rain = df["rainfall"].astype(float)

        out = df.copy()
        out["npk_total"] = N + P + K
        out["n_to_p_ratio"] = N / (P + 1.0)
        out["n_to_k_ratio"] = N / (K + 1.0)
        out["p_to_k_ratio"] = P / (K + 1.0)
        out["temp_humidity_index"] = (temp * hum) / 100.0
        out["moisture_aridity_index"] = rain / (np.maximum(temp, 0.0) + 10.0)
        out["ph_neutrality_dev"] = np.abs(ph - 6.8)
        return out[ENGINEERED_CROP_FEATURES].values

    def get_feature_names_out(self, input_features=None):
        return np.array(ENGINEERED_CROP_FEATURES)
