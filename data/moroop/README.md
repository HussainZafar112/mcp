---
license: cc-by-4.0
configs:
  - config_name: jobs
    data_files:
      - split: 2026_07_27_morning
        path: data/2026_07_27_morning/2026_07_27_morning_jobs.parquet
      - split: 2026_07_27_evening
        path: data/2026_07_27_evening/2026_07_27_evening_jobs.parquet
      - split: 2026_07_28_morning
        path: data/2026_07_28_morning/2026_07_28_morning_jobs.parquet
      - split: 2026_07_28_evening
        path: data/2026_07_28_evening/2026_07_28_evening_jobs.parquet
      - split: 2026_07_29_morning
        path: data/2026_07_29_morning/2026_07_29_morning_jobs.parquet
      - split: 2026_07_29_evening
        path: data/2026_07_29_evening/2026_07_29_evening_jobs.parquet
      - split: 2026_07_30_morning
        path: data/2026_07_30_morning/2026_07_30_morning_jobs.parquet
      - split: 2026_07_31_morning
        path: data/2026_07_31_morning/2026_07_31_morning_jobs.parquet
      - split: 2026_07_31_evening
        path: data/2026_07_31_evening/2026_07_31_evening_jobs.parquet
  - config_name: operations
    data_files:
      - split: 2026_07_27_morning
        path: data/2026_07_27_morning/2026_07_27_morning_operations.parquet
      - split: 2026_07_27_evening
        path: data/2026_07_27_evening/2026_07_27_evening_operations.parquet
      - split: 2026_07_28_morning
        path: data/2026_07_28_morning/2026_07_28_morning_operations.parquet
      - split: 2026_07_28_evening
        path: data/2026_07_28_evening/2026_07_28_evening_operations.parquet
      - split: 2026_07_29_morning
        path: data/2026_07_29_morning/2026_07_29_morning_operations.parquet
      - split: 2026_07_29_evening
        path: data/2026_07_29_evening/2026_07_29_evening_operations.parquet
      - split: 2026_07_30_morning
        path: data/2026_07_30_morning/2026_07_30_morning_operations.parquet
      - split: 2026_07_31_morning
        path: data/2026_07_31_morning/2026_07_31_morning_operations.parquet
      - split: 2026_07_31_evening
        path: data/2026_07_31_evening/2026_07_31_evening_operations.parquet
  - config_name: dispatch_events
    data_files:
      - split: 2026_07_27_morning
        path: data/2026_07_27_morning/2026_07_27_morning_dispatch_events.parquet
      - split: 2026_07_27_evening
        path: data/2026_07_27_evening/2026_07_27_evening_dispatch_events.parquet
      - split: 2026_07_28_morning
        path: data/2026_07_28_morning/2026_07_28_morning_dispatch_events.parquet
      - split: 2026_07_28_evening
        path: data/2026_07_28_evening/2026_07_28_evening_dispatch_events.parquet
      - split: 2026_07_29_morning
        path: data/2026_07_29_morning/2026_07_29_morning_dispatch_events.parquet
      - split: 2026_07_29_evening
        path: data/2026_07_29_evening/2026_07_29_evening_dispatch_events.parquet
      - split: 2026_07_30_morning
        path: data/2026_07_30_morning/2026_07_30_morning_dispatch_events.parquet
      - split: 2026_07_31_morning
        path: data/2026_07_31_morning/2026_07_31_morning_dispatch_events.parquet
      - split: 2026_07_31_evening
        path: data/2026_07_31_evening/2026_07_31_evening_dispatch_events.parquet
  - config_name: robot_state_raw
    data_files:
      - split: 2026_07_27_morning
        path: data/2026_07_27_morning/2026_07_27_morning_robot_state_raw.parquet
      - split: 2026_07_27_evening
        path: data/2026_07_27_evening/2026_07_27_evening_robot_state_raw.parquet
      - split: 2026_07_28_morning
        path: data/2026_07_28_morning/2026_07_28_morning_robot_state_raw.parquet
      - split: 2026_07_28_evening
        path: data/2026_07_28_evening/2026_07_28_evening_robot_state_raw.parquet
      - split: 2026_07_29_morning
        path: data/2026_07_29_morning/2026_07_29_morning_robot_state_raw.parquet
      - split: 2026_07_29_evening
        path: data/2026_07_29_evening/2026_07_29_evening_robot_state_raw.parquet
      - split: 2026_07_30_morning
        path: data/2026_07_30_morning/2026_07_30_morning_robot_state_raw.parquet
      - split: 2026_07_31_morning
        path: data/2026_07_31_morning/2026_07_31_morning_robot_state_raw.parquet
      - split: 2026_07_31_evening
        path: data/2026_07_31_evening/2026_07_31_evening_robot_state_raw.parquet
  - config_name: robot_state_cleaned
    data_files:
      - split: 2026_07_27_morning
        path: data/2026_07_27_morning/2026_07_27_morning_robot_state_cleaned.parquet
      - split: 2026_07_27_evening
        path: data/2026_07_27_evening/2026_07_27_evening_robot_state_cleaned.parquet
      - split: 2026_07_28_morning
        path: data/2026_07_28_morning/2026_07_28_morning_robot_state_cleaned.parquet
      - split: 2026_07_28_evening
        path: data/2026_07_28_evening/2026_07_28_evening_robot_state_cleaned.parquet
      - split: 2026_07_29_morning
        path: data/2026_07_29_morning/2026_07_29_morning_robot_state_cleaned.parquet
      - split: 2026_07_29_evening
        path: data/2026_07_29_evening/2026_07_29_evening_robot_state_cleaned.parquet
      - split: 2026_07_30_morning
        path: data/2026_07_30_morning/2026_07_30_morning_robot_state_cleaned.parquet
      - split: 2026_07_31_morning
        path: data/2026_07_31_morning/2026_07_31_morning_robot_state_cleaned.parquet
      - split: 2026_07_31_evening
        path: data/2026_07_31_evening/2026_07_31_evening_robot_state_cleaned.parquet
  - config_name: kits
    data_files:
      - split: catalog
        path: data/kits.parquet
  - config_name: qa
    data_files:
      - split: test
        path: data/qa.parquet
---

# MoRoOp: A Dataset of Autonomous Mobile Robot Operations in Production Logistics

MoRoOp contains 72 hours of operational data from an autonomous mobile robot (AMR). The data was recorded at the KTH IPU Lab as part of the Self-Organizing Production Logistics (SOPL) project. The operational data covers five consecutive days, 2026-07-27 through 2026-07-31, organized into morning and evening shifts. Release 1.1.0 adds a question-answer (QA) dataset with 200 evaluation questions about the MoRoOp data.

![MoRoOp experimental scenario](scenario.jpg)

## Data organization

All dataset tables are provided in Parquet format under `data/`. Operational records are grouped by shift; the shared kit catalogue and QA evaluation dataset are stored directly under `data/`.

### Operations data

The `data/` directory contains one folder for each of the nine recorded shifts. Every shift folder follows this naming pattern:

```text
data/YYYY_MM_DD_{morning|evening}/
  YYYY_MM_DD_{morning|evening}_jobs.parquet
  YYYY_MM_DD_{morning|evening}_operations.parquet
  YYYY_MM_DD_{morning|evening}_dispatch_events.parquet
  YYYY_MM_DD_{morning|evening}_robot_state_raw.parquet
  YYYY_MM_DD_{morning|evening}_robot_state_cleaned.parquet
```

- `jobs`: Job-level records, including payload, operation definitions, lifecycle state and outcome, termination reason, and release, start, due, finish, and creation timestamps.
- `operations`: Operation-level records linked to jobs by `job_id`, including state, outcome, payload, priority, dependencies, retries, termination reason, and timestamps.
- `dispatch_events`: [Operation Dispatcher](https://github.com/JaFeKl/OperationDispatcher) event logs, tracing the management of operations on the mobile robot. Includes event type, operation ID, job ID, and timestamps.
- `robot_state_raw`: Reindexed, postprocessed but unfiltered robot-state and diagnostic telemetry before postprocessing.
- `robot_state_cleaned`: Filtered and cleaned robot-state and diagnostic telemetry. Its IDs are retained from the raw data, so gaps identify removed records.

### Kits data

`data/kits.parquet` is a shared kit catalogue with the columns `kit_id`, `color`, `size`, and `quantity`. It applies across shifts and is available through the Hugging Face `kits` configuration with the `catalog` split.

### QA data

`data/qa.parquet` contains 200 evaluation questions: 100 answerable and 100 unanswerable. It is available through the Hugging Face `qa` configuration with the `test` split.

The columns are `id`, `question_variants`, `answer_type`, `answerable`, `topic`, `difficulty`, `difficulty_components`, `gold_answer`, `nl_gold_answer`, `flags`, `notes`, `unanswerable_category`, `expected_behavior`, `expected_response`, `unanswerable_reason`, and `trap_answer`. Detailed definitions and the evaluation methodology are covered in the dataset descriptor paper. Missing fields are stored as nulls; `gold_answer` is stored as JSON-encoded text.

The QA evaluation assumes a fixed reference time of **31 July 2026 at 23:00 UTC (`2026-07-31T23:00:00Z`)**. References to “now”, “currently”, and relative time windows are interpreted against this time, not the time at which the dataset is downloaded or queried. The cutoff is inclusive. The full operational dataset contains records after this point; these must not be used as evidence for answers about what was known by the cutoff, even when they reveal the outcome of an event that was still in the future.


## Code examples

Example code for loading and analyzing MoRoOp, together with scripts for reproducing the publication figures, is available in the [MoRoOp dataset toolkit](https://github.com/JaFeKl/moroop-dataset-toolkit).



## How to download the full dataset

The full dataset can be downloaded from the Hugging Face Hub using the following command:

```bash
huggingface-cli download --repo-type dataset Self-Organizing-Production-Logistics/MoRoOp --token <your_huggingface_token> --local-dir ./moroop_dataset
```

### Cite As

Klein, J. F., & Jeong, Y. (2026). Autonomous mobile robot operations logistics: a dataset of jobs, dispatch events and robot states. arXiv preprint arXiv:2610.02428 [https://doi.org/10.48550/arXiv.2610.02428](https://doi.org/10.48550/arXiv.2610.02428).
