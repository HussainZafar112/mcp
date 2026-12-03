
from huggingface_hub import snapshot_download

path = snapshot_download(
    repo_id="Self-Organizing-Production-Logistics/MoRoOp",
    repo_type="dataset",
    local_dir="./data/moroop"
)

print("Dataset downloaded to:", path)
