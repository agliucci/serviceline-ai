#!/usr/bin/env python3
"""Upload and run Retell simulation cases. Requires RETELL_API_KEY. Docs: 2026-08-12 OpenAPI."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

CASES = Path(__file__).resolve().parents[1] / "config" / "retell" / "test-cases" / "simulation-cases.json"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["upload", "run", "summarize"])
    parser.add_argument("--conversation-flow-id", required=True)
    parser.add_argument("--version", type=float, default=None)
    args = parser.parse_args()
    api_key = os.environ.get("RETELL_API_KEY")
    if not api_key:
        print("RETELL_API_KEY is required. This script does not run against production without it.", file=sys.stderr)
        return 2
    from retell import Retell

    client = Retell(api_key=api_key)
    cases = json.loads(CASES.read_text())
    engine = {
        "type": "conversation-flow",
        "conversation_flow_id": args.conversation_flow_id,
    }
    if args.version is not None:
        engine["version"] = args.version

    if args.command == "upload":
        ids = []
        for case in cases:
            created = client.tests.create_test_case_definition(
                name=case["id"],
                user_prompt=case["user_prompt"],
                metrics=case["metrics"],
                response_engine=engine,
            )
            ids.append(created.test_case_definition_id)
            print(case["id"], created.test_case_definition_id)
        (CASES.parent / "uploaded-ids.json").write_text(json.dumps(ids, indent=2))
        return 0

    if args.command == "run":
        ids = json.loads((CASES.parent / "uploaded-ids.json").read_text())
        batch = client.tests.create_batch_test(
            response_engine=engine,
            test_case_definition_ids=ids,
        )
        job_id = batch.test_case_batch_job_id
        while True:
            job = client.tests.get_batch_test(job_id)
            if getattr(job, "status", None) == "complete":
                print(json.dumps(job.model_dump() if hasattr(job, "model_dump") else job.__dict__, default=str))
                return 0
            time.sleep(5)

    print("unknown command")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
