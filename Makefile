.PHONY: help install data train all

help:  ## Show the available commands
	@echo "make install  - create .venv with the exact versions from uv.lock"
	@echo "make data     - generate data/raw/customers.csv, then split it into train/test"
	@echo "make train    - train the pipeline, print the metrics, save models/model.joblib"
	@echo "make all      - install + data + train"

install:
	uv sync

data:
	uv run python -m churn.data --n 5000 --seed 42 --out data/raw/customers.csv
	uv run python -m churn.prepare

train:
	uv run python -m churn.train

all: install data train
