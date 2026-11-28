"""Feature engineering and model definition, packed into one scikit-learn Pipeline.

Keeping preprocessing and model in the same object guarantees that training and serving
apply exactly the same transformations (no training/serving skew).
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

TARGET = "churn"  # 1 if the customer left, 0 otherwise
ID_COLUMN = "customer_id"  # an identifier: never a feature

# The explicit list of inputs is a contract: a new CRM column never enters the model
# silently, and the column order is always the same.
NUMERIC_FEATURES = ["tenure_months", "monthly_charges", "total_charges", "support_calls"]
CATEGORICAL_FEATURES = ["contract", "payment_method", "internet_service"]
BINARY_FEATURES = ["is_senior"]
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES + BINARY_FEATURES


class RatioFeatures(BaseEstimator, TransformerMixin):
    """Fill missing total charges, then add average monthly spend and calls per year."""

    def fit(self, X: pd.DataFrame, y: Any = None) -> RatioFeatures:
        return self  # domain rules, nothing learned from the data

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        X = X.copy()  # never modify the caller's DataFrame
        # A missing total means "not billed yet": tenure x price (0 for a new customer).
        estimate = X["tenure_months"] * X["monthly_charges"]
        X["total_charges"] = X["total_charges"].astype(float).fillna(estimate)
        tenure = X["tenure_months"].clip(lower=1)  # no division by zero at tenure 0
        X["avg_monthly_spend"] = X["total_charges"] / tenure
        X["calls_per_year"] = X["support_calls"] / (tenure / 12.0)
        return X


def build_preprocessor() -> ColumnTransformer:
    """Scale the numbers, one-hot encode the categories, keep the binary flag as is."""
    numeric = NUMERIC_FEATURES + ["avg_monthly_spend", "calls_per_year"]
    return ColumnTransformer(
        [
            ("num", StandardScaler(), numeric),
            # An unseen category becomes all zeros instead of an error: the API keeps
            # answering, and drift monitoring is responsible for noticing it.
            ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_FEATURES),
            ("bin", "passthrough", BINARY_FEATURES),
        ]
    )


def build_model(train_params: dict[str, Any], seed: int) -> BaseEstimator:
    """The classifier named in params.yaml, with its hyperparameters and the seed."""
    name = train_params["model"]
    hyper = train_params.get(name, {})  # the section of params.yaml named after the model
    if name == "logistic_regression":
        return LogisticRegression(max_iter=1000, random_state=seed, **hyper)
    if name == "random_forest":
        return RandomForestClassifier(random_state=seed, n_jobs=-1, **hyper)
    raise ValueError(f"unknown model: {name!r}")


def build_pipeline(train_params: dict[str, Any], seed: int) -> Pipeline:
    """Raw columns in, churn probability out: one object for training and serving."""
    return Pipeline(
        [
            ("ratios", RatioFeatures()),
            ("preprocess", build_preprocessor()),
            ("model", build_model(train_params, seed)),
        ]
    )


def split_xy(df: pd.DataFrame) -> tuple[pd.DataFrame, np.ndarray]:
    """Keep only the model features (the id never reaches the model)."""
    return df[FEATURES], df[TARGET].to_numpy()
