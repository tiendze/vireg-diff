"""Kaggle driver for Phase 4 (Task 4.7-4.8): classify + evaluate several configs in one GPU session.

Run inside the Kaggle notebook after the code is cloned and installed:
    !python scripts/kaggle_phase4.py --data-branch data/kaggle-parsed --push-branch exp/classify-dev-runs \
        --configs trial_7b trial_14b c1 c2 b1
--data-branch: data/parsed is not in git on the work branches, so it is read from a branch that holds
only data/parsed. Each config runs in its own process (frees GPU memory between models); a failing
config is reported and skipped. Writes /kaggle/working/out.zip (cache/llm + runs). --push-branch
commits runs/ to that branch so the results can be fetched without a download; add --push-cache to
commit cache/llm too (for re-running with --cache-only on a machine without GPU).
The GitHub token comes from the Kaggle secret GITHUB_TOKEN and is never printed.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path


def run(cmd: list[str]) -> tuple[int, float, str]:
    t = time.time()
    r = subprocess.run(cmd, check=False, capture_output=True, text=True)
    return r.returncode, time.time() - t, (r.stdout + r.stderr)[-3000:]


REPO = "github.com/tiendze/vireg-diff.git"


def _token() -> str:
    from kaggle_secrets import UserSecretsClient

    return UserSecretsClient().get_secret("GITHUB_TOKEN").strip()


def fetch_data(branch: str) -> None:
    dst = "/kaggle/working/_data_branch"
    shutil.rmtree(dst, ignore_errors=True)  # a rerun in the same session must not fail on the old clone
    url = f"https://x-access-token:{_token()}@{REPO}"
    r = subprocess.run(["git", "clone", "-q", "--depth", "1", "-b", branch, url, dst], check=False)
    if r.returncode != 0:
        sys.exit(f"cannot clone data branch {branch}")
    shutil.copytree(f"{dst}/data/parsed", "data/parsed", dirs_exist_ok=True)
    print("data/parsed:", sorted(os.listdir("data/parsed")), flush=True)


def push_runs(branch: str, message: str, with_cache: bool = False) -> None:
    git = ["git", "-c", "user.name=kaggle-run", "-c", "user.email=kaggle-run@users.noreply.github.com"]
    subprocess.run([*git, "checkout", "-q", "-B", branch], check=True)
    subprocess.run([*git, "add", "-f", "runs", *(["cache/llm"] if with_cache else [])], check=True)
    subprocess.run([*git, "commit", "-q", "-m", message], check=False)
    url = f"https://x-access-token:{_token()}@{REPO}"
    r = subprocess.run([*git, "push", "-q", "-f", url, f"HEAD:refs/heads/{branch}"], check=False,
                       capture_output=True, text=True)
    print("push", branch, "ok" if r.returncode == 0 else "FAILED", flush=True)


def summary(name: str) -> dict:
    m = json.loads(Path(f"runs/{name}/metrics.json").read_text(encoding="utf-8"))
    cls, ops = m.get("classification") or {}, m.get("ops", {}).get("all", {})
    return {
        "n_gold": m["n_gold"],
        "macro_f1": cls.get("all", {}).get("macro_f1"),
        "coarse_acc": cls.get("all", {}).get("coarse_accuracy"),
        "citation_valid": (m.get("citation") or {}).get("all", {}).get("valid_rate"),
        "ops": ops,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--configs", nargs="+", required=True)
    ap.add_argument("--out", default="/kaggle/working/phase4_results.jsonl")
    ap.add_argument("--data-branch")
    ap.add_argument("--push-branch")
    ap.add_argument("--push-cache", action="store_true")
    args = ap.parse_args()
    if args.data_branch:
        fetch_data(args.data_branch)
    for name in args.configs:
        cfg = f"configs/{name}.yaml"
        code, secs, tail = run([sys.executable, "-m", "vireg", "run", "--config", cfg, "--stage", "classify"])
        row = {"config": name, "classify_rc": code, "classify_s": round(secs, 1)}
        if code == 0:
            code, _, tail = run([sys.executable, "-m", "vireg", "run", "--config", cfg, "--stage", "evaluate"])
            row["evaluate_rc"] = code
            if code == 0:
                row.update(summary(name))
        if code != 0:
            row["log_tail"] = tail
        print(json.dumps(row, ensure_ascii=False), flush=True)
        with open(args.out, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    with zipfile.ZipFile("/kaggle/working/out.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for folder in ["cache/llm", "runs"]:
            for root, _, files in os.walk(folder):
                for fn in files:
                    z.write(os.path.join(root, fn))
        z.write(args.out, "phase4_results.jsonl")
    print("wrote /kaggle/working/out.zip")
    if args.push_branch:
        push_runs(args.push_branch, f"exp(classify): Kaggle runs {' '.join(args.configs)}", args.push_cache)


if __name__ == "__main__":
    main()
