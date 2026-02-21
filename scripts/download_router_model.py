"""Download the router model to the local folder (./merged_model) with optional pinning.

Usage:
  python scripts/download_router_model.py --repo nlouis/pocket-ai-router --out ./merged_model
  python scripts/download_router_model.py --repo nlouis/pocket-ai-router --out ./merged_model --revision <commit-or-tag>
"""

from __future__ import annotations

import argparse
from huggingface_hub import snapshot_download

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=None, help="HF repo_id, e.g. nlouis/pocket-ai-router")
    ap.add_argument("--out", default="./merged_model", help="Destination directory in this repo")
    ap.add_argument("--revision", default=None, help="Optional pinned revision (commit hash or tag)")
    args = ap.parse_args()

    repo_id = args.repo
    if not repo_id:
        try:
            from config import HF_ROUTER_REPO  # type: ignore
            repo_id = HF_ROUTER_REPO
        except Exception:
            raise SystemExit("No --repo provided and could not import HF_ROUTER_REPO from config.py")

    kwargs = dict(repo_id=repo_id, local_dir=args.out, local_dir_use_symlinks=False)
    if args.revision:
        kwargs["revision"] = args.revision

    path = snapshot_download(**kwargs)
    print(f"Downloaded: {repo_id}")
    if args.revision:
        print(f"Revision pinned: {args.revision}")
    print(f"Local path: {path}")

if __name__ == "__main__":
    main()
