# Network Intrusion Detection and Traffic Monitoring System

Analyses network traffic using detection rules and machine learning.

## Features
- PCAP upload with rule-based alerts
- Flow CSV classification with a trained model
- Dashboard, alert review and CSV report export

## Setup (Windows)
Backend:

    cd backend
    python -m venv .venv
    .\.venv\Scripts\python -m pip install -r requirements.txt

Frontend:

    cd frontend
    npm install

## Model training
Datasets are not included. Put CIC-IDS2017 files in:
- `data/cicids` (MachineLearningCSV), then run `ml/train.py`
- `data/cicids_full` (GeneratedLabelledFlows), then run `ml/compare.py`

Run scripts from the project folder with `backend\.venv\Scripts\python`.

## Run
In `backend`: `.\.venv\Scripts\python -m uvicorn main:app --reload`

In `frontend`: `npm run dev`, then open http://localhost:5173

## Tests
In `backend`: `.\.venv\Scripts\python -m pytest -v`