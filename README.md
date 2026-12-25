# Scalable Sentiment Analysis of Amazon Reviews Using Apache Spark

An open-source pipeline that stores about 4 million Amazon reviews in HDFS, cleans them with Spark, and classifies each one as positive or negative. It also measures whether training on more data is worth the extra time.

**Authors:** Ibrahim Abdellatif, Mahmoud Adel Khalil, Donya Mousa (Nile University, Egypt)
**Course:** CSCI461 Introduction to Big Data

## Results

Both models are tested on the same 399,999 reviews.

| Training data | Logistic Regression F1 | Naive Bayes F1 | TF-IDF time (shared) | LR fit | NB fit |
|---:|---:|---:|---:|---:|---:|
| 10% | 0.8745 | 0.8177 | 13.5 s | 6.6 s | 1.3 s |
| 50% | 0.8965 | 0.8265 | 34.3 s | 9.5 s | 2.1 s |
| 100% | **0.9006** | 0.8279 | 70.0 s | 18.7 s | 3.6 s |

Going from 50% to 100% of the data adds only 0.42 F1 points for Logistic Regression, so half the data is enough for many uses.

![Effect of training size](figures/scalability.png)

These numbers come from one run with Spark 3.5.3, `local[6]`, a 5 GB driver and local storage. They measure data-size scaling on one machine, not cluster speedup. Your timings will differ.

## Contents

| Path | What it is |
|---|---|
| `notebooks/` | The executed Spark notebook |
| `results/`, `figures/` | Measured metrics and charts |
| `scripts/build_paper_results.py` | Rebuilds the paper's result tables, summaries and scalability chart |
| `paper/` | IEEE paper source (compile `main.tex`) |
| `planning/` | Objective, plan, risks and Gantt chart |
| `docker-compose.yml`, `Dockerfile`, `config/` | HDFS, Spark and Jupyter environment |

## Run it

You need Docker Desktop, about 30 GB of free disk space and preferably 16 GB of RAM.

1. Start everything from this folder:
   ```
   docker compose up -d --build
   ```
2. Wait about a minute for HDFS to start. Check that http://127.0.0.1:9871 shows one live node.
3. Open http://127.0.0.1:8899/lab/tree/work/CSCI461_Final_Submission.ipynb?token=bigdata and choose **Run > Run All Cells**. The first cell's output must say `Storage: HDFS`. The data downloads automatically.
4. Bring the new results into the paper:
   ```
   docker compose exec spark python /home/jovyan/project/scripts/build_paper_results.py --source /home/jovyan/work/member2_results/full
   ```
5. Upload the `paper/` folder to Overleaf and compile `main.tex`. The tables and result summaries update automatically. By hand, update the sentences in `main.tex` that describe the run (six threads, 5 GB driver, local storage), any wording that no longer matches the results, and the table above.

To use more cores or memory, set `PROJECT_SPARK_MASTER` (for example `local[6]`) and `PROJECT_DRIVER_MEMORY` (for example `5g`) before step 1.

To stop: `docker compose down`. Do not add `-v`, which deletes the stored data.

## Use it with your own reviews

1. Prepare `train.csv` and `test.csv` with the columns `class_index` (1 = negative, 2 = positive), `review_title` and `review_text`.
2. Put them in HDFS under `/project/raw/`. Clear `/project/final/` if you already ran the Amazon data.
3. In the notebook, set the row counts in `EXPECTED` to your counts after cleaning. This check stops the run if any rows are unexpectedly lost.

The cleaning rules and stop words are for English. Other languages need their own.

## Responsible use

- About 1 in 10 reviews is misclassified. Use the output to support people, not to remove reviews or penalize sellers automatically.
- The pipeline does not detect fake reviews.
- Links, emails and phone-like numbers are removed, but names inside a review may remain. Do not publish raw or cleaned review text.

## Data and licence

Data: [Amazon Reviews for Senti-Analysis Binary](https://www.kaggle.com/datasets/yacharki/amazon-reviews-for-sa-binary-negative-positive-csv) by Y. Acharki, based on the corpus of Zhang, Zhao and LeCun (2015). The reviews are not included here; follow the source's terms.

Code: [MIT License](LICENSE).

## Contributing

Issues and pull requests are welcome. Useful next steps are word pairs, Arabic or multilingual cleaning, repeated timings and a multi-node cluster.
