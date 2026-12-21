"""Local project checks; does not call any API."""

import ast
import importlib
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
if Path.cwd().resolve() != root:
    raise SystemExit("Run this command from the project root containing README.md.")
if sys.version_info < (3, 12):
    raise SystemExit("Python 3.12 or newer is required.")

from dotenv import dotenv_values

print("Python:", sys.version.split()[0])

for requirement in (root / "requirements.txt").read_text().splitlines():
    if requirement.startswith(("#", "-")) or not requirement.strip():
        continue
    name = requirement.split("==")[0]
    module = {"openai-agents": "agents", "python-dotenv": "dotenv"}.get(name, name)
    importlib.import_module(module)
    print("Import OK:", module)

for folder in ("src", "evals", "scripts", "tests"):
    for path in sorted((root / folder).rglob("*.py")):
        ast.parse(path.read_text(encoding="utf-8"), filename=str(path.relative_to(root)))
print("Python syntax OK")

for path in sorted((root / "evals" / "data").glob("sample_*.jsonl")):
    rows = [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert rows and all(
        isinstance(row.get("item"), dict) and "input" in row["item"] for row in rows
    )
    print("Dataset:", path.name, len(rows), "rows")

promptfoo_package = root / "node_modules" / "promptfoo" / "package.json"
if promptfoo_package.is_file():
    version = json.loads(promptfoo_package.read_text(encoding="utf-8")).get("version")
    print("Promptfoo:", version)

env = dotenv_values(root / ".env")
key = env.get("MODEL_API_KEY")
print(
    "MODEL_API_KEY:",
    "present (access unverified)" if key else "missing; set it in .env before model calls",
)
print("No API calls made.")
