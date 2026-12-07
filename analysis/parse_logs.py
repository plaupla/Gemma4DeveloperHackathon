"""Rebuild results/per_issue_runs.csv from the notebooks and console logs listed in results/run_manifest.csv.

Run from the repository root:  python analysis/parse_logs.py
"""
import csv, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PATTERN = re.compile(
    r"Evaluating ([A-Za-z]+_\d+) \(.*?\)\.\.\.(.*?)-> resolved=(\w+), exit_code=(-?\d+), "
    r"patch_chars=(\d+), tool_calls=(\d+), duration=([\d.]+)s",
    re.S,
)


def read_text(path: Path) -> str:
    """Return the printed output of a run (notebook outputs, or the file as text)."""
    if path.suffix == ".ipynb":
        nb = json.loads(path.read_text(encoding="utf-8"))
        parts = []
        for cell in nb["cells"]:
            for out in cell.get("outputs", []):
                text = out.get("text") or out.get("data", {}).get("text/plain")
                if text:
                    parts.append("".join(text) if isinstance(text, list) else text)
        return "\n".join(parts)
    return path.read_text(encoding="utf-8", errors="ignore")


def main() -> None:
    rows = []
    with open(ROOT / "results" / "run_manifest.csv", newline="", encoding="utf-8") as fh:
        for run in csv.DictReader(fh):
            found = PATTERN.findall(read_text(ROOT / run["source"]))
            assert len(found) == 20, f"{run['run']}: expected 20 issues, found {len(found)}"
            for issue, _, resolved, exit_code, patch_chars, tool_calls, duration in found:
                rows.append({
                    "run": run["run"], "agent": run["agent"], "model": run["model"],
                    "issue": issue, "repo": issue.split("_")[0],
                    "resolved": int(resolved == "True"),
                    "patched": int(int(patch_chars) > 0),
                    "exit_code": int(exit_code), "patch_chars": int(patch_chars),
                    "tool_calls": int(tool_calls), "duration_s": float(duration),
                    "source_file": run["source"],
                })
    out = ROOT / "results" / "per_issue_runs.csv"
    with open(out, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows to {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
