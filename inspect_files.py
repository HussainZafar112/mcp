
import pandas as pd
import glob
import os

files = glob.glob("./data/moroop/data/**/*.parquet", recursive=True)

def load_category(category):
    matches = [
        f for f in files
        if os.path.basename(f).endswith(f"_{category}.parquet")
    ]
    return pd.concat([pd.read_parquet(f) for f in matches], ignore_index=True)

jobs = load_category("jobs")
operations = load_category("operations")
events = load_category("dispatch_events")

print("\n--- JOBS ---")
print("Unique job IDs:", jobs["id"].nunique())
print("Sample job:")
print(jobs.iloc[0].to_dict())

print("\n--- OPERATIONS ---")
print("Unique operation IDs:", operations["id"].nunique())
print("Sample operation:")
print(operations.iloc[0].to_dict())

print("\n--- EVENTS ---")
print("Unique event IDs:", events["id"].nunique())
print("Sample event:")
print(events.iloc[0].to_dict())

print("\n--- RELATIONSHIP CHECKS ---")
print("Operations with missing job IDs:",
      (~operations["job_id"].isin(jobs["id"])).sum())

print("Events with missing operation IDs:",
      (~events["operation_id"].isin(operations["id"])).sum())

print("\n--- JOB OUTCOMES ---")
print(jobs["outcome"].value_counts(dropna=False))

print("\n--- OPERATION OUTCOMES ---")
print(operations["outcome"].value_counts(dropna=False))
