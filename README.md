<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.svg">
  <img src="assets/hero-light.svg" alt="Divyansh. Data Science and AI. I build forecasting systems, and the apps that put them to work." width="100%">
</picture>

</div>

I'm a third-year BSc Data Science & AI student. I like problems where the answer is a number with an honest error bar, and I like building the interface that lets someone act on it. Most of what's below is forecasting, machine learning and the web apps around them.

## Things I've built

**[DemandLens: retail demand forecasting](https://github.com/divyaanshhh/retail-demand-forecasting)**
28-day forecasts for 3,200 products from one global LightGBM model, with conformal prediction intervals, a promotion what-if simulator and an inventory planner, all in a Streamlit app. On a 3-fold rolling backtest it cut MAE by 42% against a seasonal-naive baseline and by 22% against a 4-week weekday average. The data is synthetic, and the README says so up front.
`Python` `LightGBM` `ARIMA` `Streamlit`

**ModelForge AI**
A full-stack AutoML platform. Upload a dataset, train models, then look at SHAP explanations, drift detection and experiment tracking in one place.
`Python` `FastAPI` `JavaScript`

**HORIZON**
A complete clothing-brand website with its own vivid red design system. I enjoy the design side as much as the modelling side.
`HTML` `CSS` `JavaScript`

## Experience

**AI/ML Engineer intern (backend), MultiTV Tech Solution, May to June 2026**
Worked in a team on three projects: subject-aware video reframing (landscape 16:9 to portrait 9:16) that was delivered to a news broadcaster, automatic highlight generation from sports matches, and a retrieval-augmented chatbot for Indian Railways questions.
`FastAPI` `OpenCV` `FFmpeg` `Sentence embeddings` `Vector database` `Docker`

## Building now

A customer churn prediction API with FastAPI, XGBoost, MLflow and Docker, with a Streamlit front end on top.

## This chart forecasts my own commits

<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/commit-forecast-dark.svg">
  <img src="assets/commit-forecast-light.svg" alt="Bar chart of my daily GitHub contributions over the last twelve weeks, followed by an orange forecast for the next 28 days with range marks." width="100%">
</picture>

</div>

It's a small joke that doubles as a real model. A GitHub Action pulls my contribution history every night, forecasts the next 28 days from the same-weekday average of the last eight weeks, and sizes the range by replaying that forecast over the past year. No chart widgets and no third-party services; it's one standard-library Python file, [`scripts/forecast_contributions.py`](scripts/forecast_contributions.py). The footer under the chart reports how the model did against a flat-average guess, including the weeks it did worse.

## What I work with

| | |
|---|---|
| Modelling | LightGBM, XGBoost, scikit-learn, statsmodels (ARIMA), SHAP |
| Data | Python, Pandas, NumPy |
| Serving | FastAPI, Docker, MLflow, Git |
| Interfaces | Streamlit, Plotly, HTML, CSS, JavaScript |
| Vision and language | OpenCV, FFmpeg, sentence embeddings, retrieval-augmented generation |

## Get in touch

I'm looking for AI/ML and data science internships and entry-level roles.
[divyanshmallikk@gmail.com](mailto:divyanshmallikk@gmail.com) · [LinkedIn](https://www.linkedin.com/in/divyansh-malik-40231a323)
