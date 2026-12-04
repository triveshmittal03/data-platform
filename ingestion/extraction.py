import os
from dotenv import load_dotenv 
from pathlib import Path
from google.cloud import bigquery
load_dotenv(Path(__file__).resolve().parents[1] / ".env")

PROJECT = os.environ["GCP_PROJECT"]
BUCKET = os.environ.get("LANDING_BUCKET", f"{PROJECT}-landing")
SRC_DATASET = "bigquery-public-data.thelook_ecommerce"
TABLES = ["users", "orders", "order_items", "products"]

client = bigquery.Client(project=PROJECT, location="US")

for table in TABLES:
    uri = f"gs://{BUCKET}/thelook/{table}/{table}-*.parquet"

    # 1. Extract: public table -> GCS (Parquet)
    extract_cfg = bigquery.ExtractJobConfig(destination_format="PARQUET")
    client.extract_table(f"{SRC_DATASET}.{table}", uri, job_config=extract_cfg).result()

    # 2. Load: GCS -> raw dataset, replacing the table so reruns are idempotent
    load_cfg = bigquery.LoadJobConfig(
        source_format=bigquery.SourceFormat.PARQUET,
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
    )
    client.load_table_from_uri(uri, f"{PROJECT}.raw.{table}", job_config=load_cfg).result()

    n = client.get_table(f"{PROJECT}.raw.{table}").num_rows
    print(f"{table}: {n} rows loaded")