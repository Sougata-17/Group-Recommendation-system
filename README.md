# HITHarmony — Group Recommendation System

A modular group restaurant recommendation system that balances individual member preferences, hard constraints (dietary requirements, distance limits), aggregation strategies, and group fairness.

## Project Structure

```text
Group-Recommendation-system/
├── README.md
├── requirements.txt
├── .gitignore
│
├── src/
│   ├── __init__.py
│   ├── main.py                  # FastAPI backend entry point
│   ├── app.py                   # Streamlit frontend UI
│   ├── config.py                # Centralized paths, column aliases, weights & parameters
│   ├── database.py              # SQLite storage for saved groups & recommendation history
│   ├── service.py               # Connects recommendation algorithms to the API
│   ├── schemas.py               # Pydantic request/response validation models
│   │
│   └── algorithms/
│       ├── __init__.py
│       ├── aggregation.py       # Average, Least Misery, Most Pleasure, Borda
│       ├── explain.py           # Plain-language recommendation explanations
│       ├── fairness.py          # Satisfaction, gap fairness, std dev & Jain index
│       ├── matching.py          # Hard constraints & Haversine distance calculation
│       ├── preprocessing.py     # Dataset loading, normalization & cleaning
│       ├── ranker.py            # End-to-end ranking pipeline & strategy comparison
│       └── scoring.py           # Individual user-restaurant scoring (1–5 scale)
│
├── scripts/
│   └── run_demo.py              # Standalone CLI demo script
│
├── evaluation/
│   └── evaluate.py              # Multi-strategy simulation & benchmark plotting
│
├── data/
│   ├── database/
│   │   └── hitharmony.db        # SQLite database (groups & recommendations)
│   ├── datasets/
│   │   ├── restaurant_dataset.xlsx
│   │   └── restaurants_clean.csv
│   └── results/
│       ├── raw_results.csv
│       ├── summary_by_group_size.csv
│       └── summary_overall.csv
│
└── assets/
    ├── group_size_effect.png
    └── strategy_comparison.png
```

## Setup

```bash
pip install -r requirements.txt
```

> **Note:** If you run the Streamlit frontend (`src/app.py`), install `streamlit` as well (`pip install streamlit`), as it is not listed in `requirements.txt`.

## Running the Project

Run all commands from the **repository root**:

### 1. Start the FastAPI Backend

```bash
uvicorn src.main:app --reload
```

Interactive API documentation: `http://127.0.0.1:8000/docs`

### 2. Start the Streamlit Frontend

In a second terminal (while the API is running):

```bash
streamlit run src/app.py
```

### 3. Run the CLI Demo

```bash
python scripts/run_demo.py
```

*(or `python -m scripts.run_demo`)*

### 4. Run Data Preprocessing Directly

```bash
python -m src.algorithms.preprocessing
```

### 5. Run Evaluation Benchmarks

```bash
python evaluation/evaluate.py --groups 100
```

Generated CSV tables are saved to `data/results/`, and comparison plots are saved to `assets/`.
