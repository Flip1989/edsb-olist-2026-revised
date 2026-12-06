# Olist: late-delivery risk at order approval

Group project of the **Enterprise Data Science Bootcamp** (Postgraduate programme in
Enterprise Data Science and Analytics, NOVA IMS, 2026-27).

**Group 05** (EDSB26_G5)

| Student | Number |
|---|---|
| Daniel Belarmino | 20251628 |
| Filipe Jorge | 20251644 |
| João Peixeiro | 20241341 |
| Miguel Luís | 20251627 |

**Repository:** [github.com/Flip1989/edsb-olist-2026-revised](https://github.com/Flip1989/edsb-olist-2026-revised), the version assessed by the professors (shared with the course professors). The ZIP submitted on Moodle contains a copy of the final commit, without the data and generated files (see "Set up" and "Run").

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
  in two cases: to break ties between orders with the same slack (to the hundredth of a
  day), and to rank orders on routes with fewer than 10 previous deliveries, where the
  usual delivery time is not reliable. Each day, the team receives the orders approved
  the day before, ranked this way, and handles the first *k* according to its capacity. Two randomly drawn
  days per week are evaluation days with no intervention: the rule, the model and the
  combined ranking run in parallel without deciding, so that the rankings can be
  compared every month on outcomes not affected by the intervention, and the real
  effect of intervening can be measured. The ranking in use is only replaced if another
  one stays ahead over several months (for example, 3) by a margin set in advance.
  Retrain the model every month on delivered orders without intervention, and monitor
  the promised deadline every week. Details in `notebooks/02_modelos.ipynb`, sections
  7.3 and 9, and in the Model Card (`models/README.md`).

**Live demo:** [Hugging Face Space](https://huggingface.co/spaces/FilipeJorge/G5-demo-priorizacao), the daily priority list replaying the test period (July–August 2018).

## What is in this folder

```
.
|-- README.md                  this file
|-- requirements.txt           the packages the project needs
|-- .gitignore                 what Git must never track
|-- data
|   |-- raw                    the nine Olist CSV files, as received. Not in Git
|   `-- processed              modelling table and data dictionary, made by notebook 01. Not in Git
|-- notebooks
|   |-- 01_preparacao_dados.ipynb   business and data understanding, data preparation
|   `-- 02_modelos.ipynb            modelling, evaluation, interpretation and export
|-- models                     Model Card (README.md) and config.json. The model file
|                              (.skops) is made by notebook 02 and is not in Git
|-- app                        Gradio demo app (Hugging Face Space): daily priority list
|                              (business rule supported by the model); its data are made
|                              by notebook 02, section 8.4
|-- reports                    experiment log, attempts log, tuning grids, temporal
|   |                          validation, feature-delay relation, AI usage log
|   `-- generated              charts and data profiles, made by the code. Not in Git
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
