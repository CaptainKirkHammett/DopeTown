"""Report where the live BigQuery views differ from bigquery-views.sql. Read-only."""
import json
import os
import re
import subprocess
import sys

project, dataset = os.environ["PROJECT_ID"], os.environ["DATASET_ID"]


def normalise(sql):
    sql = re.sub(r"--[^\n]*", "", sql).replace("`", "")
    sql = sql.replace(f"{project}.", "").replace("PROJECT_ID.", "").replace("DATASET_ID", dataset)
    return re.sub(r"\s+", " ", sql).strip().rstrip(";").strip()


source = open(sys.argv[1], encoding="utf-8").read()
views = re.findall(r"CREATE OR REPLACE VIEW `[^`]*\.(\w+)` AS\n(.*?);", source, re.S)
if not views:
    sys.exit("No views found in the SQL file")

drifted = 0
for name, expected in views:
    shown = subprocess.run(
        ["bq", "show", f"--project_id={project}", "--format=json", f"{dataset}.{name}"],
        capture_output=True, text=True,
    )
    if shown.returncode:
        drifted += 1
        print(f"UNREADABLE {name}: {(shown.stdout + shown.stderr).strip()}")
        continue
    live = json.loads(shown.stdout)["view"]["query"]
    if normalise(live) == normalise(expected):
        print(f"MATCHES    {name}")
    else:
        drifted += 1
        print(f"DIFFERS    {name}; live definition:\n{live}\n--- end {name}")

print(f"{len(views) - drifted} of {len(views)} views match the repo")
