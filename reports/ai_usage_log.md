# AI usage log

How the group used AI assistants in the project. AI was used as a support tool: the
group decided the approach, ran all the code and checked every result before using it.
The data are the public Olist dataset (Kaggle); no personal or confidential data were
shared.

| Period | Tool | What it was used for | How the result was checked |
|---|---|---|---|
| Oct–Dec 2026 | Claude | **Text review:** proofreading of the notebooks, the README files, the Model Card and the presentation (clarity, consistency of terms, spelling) | Every number in the text checked against the output of the code; changes reviewed by the group |
| Oct–Dec 2026 | Claude | **Text organisation and cross-referencing:** structure of the result readings and section conclusions, with each statement pointing to the section where the supporting result is shown (e.g. "the rule was the most robust on the test (7.1)") | Each reference checked against the section headings and the outputs it cites |
| Oct–Dec 2026 | Claude | **Code organisation:** repository structure, notebook structure following the class notebooks, comments and docstrings | Notebooks rerun end to end; results unchanged |
| Nov–Dec 2026 | Claude | **Help with more complex functions** (e.g. point-in-time history with cumulative sums, temporal folds, daily top-k evaluation) | Functions tested on samples against direct counts and rerun in the notebooks; outputs checked by the group |
| Nov–Dec 2026 | Claude | **Help with optimising charts** (layout, colours, labels and readability of the plotly charts and the presentation visuals) | Charts checked against the tables they represent |
| Dec 2026 | Claude | **Help with the demo app** (Gradio interface on a Hugging Face Space, reading the scores exported by notebook 02) | App results reproduce the notebook (same late orders caught with k = 20); tested in the Space |
