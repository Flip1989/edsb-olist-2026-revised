# Olist: late-delivery risk at order approval

Group project of the **Enterprise Data Science Bootcamp** (Postgraduate programme in
Enterprise Data Science and Analytics, NOVA IMS, 2026-27).

**Group 05** (EDSB26_G5)

| Student | Number |
|---|---|
| Daniel Belarmino | 20251628 |
| Filipe André | 20251644 |
| João Peixeiro | 20241341 |
| Miguel Luís | 20251627 |

## The problem

Olist is a Brazilian marketplace that connects small sellers to large e-commerce
channels. We report to the **Marketplace Operations Director**, who needs a system
that helps the team decide where to intervene.

**Core task:** at **order approval**, estimate the risk that a delivered order will
arrive **after its estimated delivery date**, and use that risk to **prioritise an
operational intervention**.

A risk model supports prioritisation; the historical data alone does not establish
that an intervention will prevent a delay or improve reviews.

## Main results

- **Data:** 96,189 delivered orders approved from January 2017 to August 2018, with 75
  candidate features known at approval. Temporal split: training up to April 2018,
  validation in May and June 2018, test in July and August 2018.
- **Model:** tuned gradient boosting (`HistGradientBoostingClassifier`, balanced class
  weights, 45 features), chosen by the mean PR-AUC over four temporal folds.
- **Validation:** PR-AUC of 0.175, against 0.117 for a business rule (shortest promised
  deadline relative to the usual delivery time of the route). The validation set keeps
  only orders whose estimated delivery date falls before the test period (7,290 orders),
  so that no outcome from the test period is used.
- **Test:** PR-AUC of 0.056 for the model, 0.141 for the business rule and 0.048 for a
  model without information. With 20 orders handled per day, the rule identifies 20.0%
  of the late orders and the model 10.5%. The test period shows a shift in the data:
  much shorter promised deadlines and a different geography of delays.
- **Recommendation:** use the business rule as the main system, supported by the model
  in two cases: to break ties between orders with the same slack, and to rank orders on
  routes with fewer than 10 previous deliveries, where the usual delivery time is not
  reliable. Retrain the model every month and compare it with the rule on new orders;
  the model only takes over if it stays ahead for several months in a row (for example,
  3). Monitor the promised deadline every week. Details in `notebooks/02_modelos.ipynb`,
  section 9, and in the Model Card (`models/README.md`).

## What is in this folder

```
.
|-- README.md                  this file
|-- requirements.txt           the packages the project needs
|-- .gitignore                 what Git must never track
|-- .env.example               the settings the project needs, without values
|-- data
|   |-- raw                    the nine Olist CSV files, as received. Not in Git
|   |-- processed              modelling table and data dictionary, made by notebook 01. Not in Git
|   |-- interim                (empty)
|   `-- external               (empty)
|-- notebooks
|   |-- 01_preparacao_dados.ipynb   business and data understanding, data preparation
|   `-- 02_modelos.ipynb            modelling, evaluation, interpretation and export
|-- models                     Model Card (README.md) and config.json. The model file
|                              (.skops) is made by notebook 02 and is not in Git
|-- app                        Gradio demo app (Hugging Face Space): daily priority list
|                              (business rule supported by the model); its data are made
|                              by notebook 02, section 8.5
|-- reports                    experiment log, attempts log, tuning grids, temporal
|   |                          validation, feature-delay relation, AI usage log
|   `-- generated              charts and data profiles, made by the code. Not in Git
|-- src                        project settings (config.py) and a raw-data check
|-- tests                      tests of the code in src
`-- references                 data source
```

The notebooks are written in Portuguese and committed as `.ipynb`, with their results.

## Set up

You need Python 3.13, Git and Visual Studio Code, as in the course installation guide.

1. Clone the repository (GitHub Desktop: File > Clone repository).
2. Build the environment. In VS Code: Ctrl+Shift+P > Python: Create Environment >
   Venv > Python 3.13, and tick `requirements.txt`. In a terminal:

   ```
   python -m venv .venv
   .venv\Scripts\activate            (Windows)
   source .venv/bin/activate         (Mac and Linux)
   python -m pip install -r requirements.txt
   ```

3. Put the nine Olist CSV files in `data/raw/` (see `references/README.md`).
   They are not in Git on purpose.
4. Copy `.env.example` to a file called `.env` and fill in your own values.

## Run

Run the two notebooks in order, with the `.venv` kernel:

1. `notebooks/01_preparacao_dados.ipynb` reads `data/raw/` and writes the modelling
   table to `data/processed/`.
2. `notebooks/02_modelos.ipynb` reads that table and writes the logs to `reports/`, the
   model to `models/` and the demo data to `app/`.

Two switches control the slow steps:

- `GERAR_PERFIS` (both notebooks): `True` regenerates the data profiles in
  `reports/generated/`; `False` keeps the existing ones.
- `REFAZER_AFINACAO` (notebook 02): `True` reruns the tuning grids; `False` reads the
  grids saved in `reports/`.

Other checks, from the project folder with the environment active:

| What | Command |
|---|---|
| A first look at the raw data | `python src/check_data.py` |
| Run the tests | `python -m unittest` |

The demo app runs locally with `pip install gradio==6.31.0 -r app/requirements.txt`
and `python app/app.py` (see `app/README.md`).

## How we work with Git

- `main` always works. Nobody commits directly to `main`.
- One branch per task (`feat/...`, `fix/...`, `docs/...`), merged through a pull
  request reviewed by another member.
- Each commit does one thing, with a message that says what it does.
- Notebooks are committed as `.ipynb`, with their results.
- Milestones (status reports, final delivery) are marked with a tag.

## Acknowledgments and references

| Component | Source | License |
|---|---|---|
| Project structure and conventions | EDSB class 3 practice project (H. Carreiro and J. Azambuja), based on Cookiecutter Data Science (DrivenData) | MIT (Cookiecutter Data Science) |
| General section of `.gitignore` | GitHub Python.gitignore template | CC0-1.0 |
| Data | Olist, Brazilian E-Commerce Public Dataset (Kaggle) | CC BY-NC-SA 4.0 |
