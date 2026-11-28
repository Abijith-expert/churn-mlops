"""Features and model, built as one scikit-learn pipeline."""
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

TARGET = "churn"
ID_COL = "customer_id"

NUMERIC = ["tenure_months", "monthly_charges", "total_charges", "support_calls"]
CATEGORICAL = ["contract", "payment_method", "internet_service"]
BINARY = ["is_senior"]
FEATURES = NUMERIC + CATEGORICAL + BINARY  # the 8 input columns
DERIVED = ["avg_monthly_spend", "calls_per_year"]


class RatioFeatures(BaseEstimator, TransformerMixin):
    """Fill missing total_charges and add two ratio columns. Learns nothing."""

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        X = X.copy()
        X["total_charges"] = X["total_charges"].fillna(X["tenure_months"] * X["monthly_charges"])
        months = X["tenure_months"].clip(lower=1)
        X["avg_monthly_spend"] = X["total_charges"] / months
        X["calls_per_year"] = X["support_calls"] / months * 12
        return X


def build_preprocessor() -> ColumnTransformer:
    return ColumnTransformer([
        ("num", StandardScaler(), NUMERIC + DERIVED),
        ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
        ("bin", "passthrough", BINARY),
    ])


def build_model(params: dict):
    seed = params["seed"]
    train = params["train"]
    name = train["model"]
    if name == "random_forest":
        return RandomForestClassifier(**train["random_forest"], random_state=seed, n_jobs=-1)
    if name == "logistic_regression":
        return LogisticRegression(**train["logistic_regression"], max_iter=1000, random_state=seed)
    raise ValueError(f"Unknown model '{name}'. Use 'random_forest' or 'logistic_regression'.")


def build_pipeline(params: dict) -> Pipeline:
    return Pipeline([
        ("ratios", RatioFeatures()),
        ("preprocess", build_preprocessor()),
        ("model", build_model(params)),
    ])


def split_xy(df: pd.DataFrame):
    return df[FEATURES], df[TARGET]
