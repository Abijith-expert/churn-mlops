"""Load project settings from params.yaml."""
from pathlib import Path

import yaml


def load_params(path: str | Path = "params.yaml") -> dict:
    """Read params.yaml and return it as a dictionary."""
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)
