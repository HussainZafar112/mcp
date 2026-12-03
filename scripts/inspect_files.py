
from pathlib import Path

import pandas as pd


DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "moroop" / "data"


def load_category(category):
    frames = []
    for path in sorted(DATA_DIR.glob(f"*/*_{category}.parquet")):
        frame = pd.read_parquet(path)
        frame.insert(0, "shift_id", path.parent.name)
        frames.append(frame)
    if not frames:
        raise FileNotFoundError(f"No Parquet files found for {category} in {DATA_DIR}")
    return pd.concat(frames, ignore_index=True)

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
job_keys = set(zip(jobs["shift_id"], jobs["id"]))
operation_keys = set(zip(operations["shift_id"], operations["id"]))
print("Operations with missing parent jobs:",
      sum((shift, job_id) not in job_keys
          for shift, job_id in zip(operations["shift_id"], operations["job_id"])
          if pd.notna(job_id)))

print("Events with missing operation IDs:",
      sum((shift, operation_id) not in operation_keys
          for shift, operation_id in zip(events["shift_id"], events["operation_id"])
          if pd.notna(operation_id)))

print("\n--- JOB OUTCOMES ---")
print(jobs["outcome"].value_counts(dropna=False))

print("\n--- OPERATION OUTCOMES ---")
print(operations["outcome"].value_counts(dropna=False))
