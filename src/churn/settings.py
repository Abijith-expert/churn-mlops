"""Typed, validated settings read from params.yaml.

A typo in params.yaml fails here, at start-up, with a clear message, instead of
crashing (or silently running with a wrong value) halfway through training.

    from churn.settings import load_settings
    settings = load_settings()          # reads and validates params.yaml
    settings.train.test_size            # 0.2
"""
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from churn.config import load_params


class _Section(BaseModel):
    # Unknown keys are kept, so params.yaml can grow without breaking old code.
    model_config = ConfigDict(extra="allow")


class DataPaths(_Section):
    raw: Path
    train: Path
    test: Path
    model: Path


class RandomForestParams(_Section):
    n_estimators: int = Field(gt=0)
    max_depth: int | None = Field(default=None, gt=0)
    min_samples_leaf: int = Field(default=1, ge=1)


class LogisticRegressionParams(_Section):
    C: float = Field(default=1.0, gt=0)


class TrainSettings(_Section):
    # Below 0.5: the model must train on more rows than it is tested on.
    test_size: float = Field(gt=0, lt=0.5)
    model: Literal["random_forest", "logistic_regression"]
    random_forest: RandomForestParams
    logistic_regression: LogisticRegressionParams


class Settings(_Section):
    seed: int = Field(ge=0)
    data: DataPaths
    train: TrainSettings


def load_settings(path: str | Path = "params.yaml") -> Settings:
    """Read params.yaml and validate it. Raises pydantic.ValidationError if invalid."""
    return Settings.model_validate(load_params(path))
