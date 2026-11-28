# Stochastic Systems Learning Lab

Streamlit app for exploring user-defined DTMC, CTMC, and M/M/1 queueing models.

## Run locally on Windows

```bat
cd /d D:\MMAIO\StochasticLab
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

If you want to use your existing environment instead of creating `.venv`, activate that environment and run the last two commands.

## Deploy to Streamlit Community Cloud

1. Create a GitHub repository.
2. Upload `app.py`, `requirements.txt`, and optionally `README.md`.
3. Push to `main`.
4. In Streamlit Community Cloud, create a new app.
5. Select the repository, `main` branch, and `app.py`.
6. Deploy.

## Current features

- User-defined state names and scenarios
- DTMC future-state calculation, P^n, convergence and stationary distribution
- CTMC user-defined rates, generator Q, holding times, embedded next-state probabilities, long-run distribution, event-path simulation
- M/M/1 user-defined arrivals/services, theoretical measures, simulation
