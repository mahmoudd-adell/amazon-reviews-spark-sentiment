FROM quay.io/jupyter/pyspark-notebook:spark-3.5.3

RUN pip install --no-cache-dir kagglehub && mkdir -p /home/jovyan/kaggle

ENV KAGGLEHUB_CACHE=/home/jovyan/kaggle