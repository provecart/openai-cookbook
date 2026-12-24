"""Check the Cookbook notebook with only Python's standard library."""

import hashlib
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch
from uuid import uuid4


def main(path):
    raw = path.read_bytes()
    print(f"Notebook SHA-256: {hashlib.sha256(raw).hexdigest()}")
    cells = {cell["id"]: "".join(cell["source"]) for cell in json.loads(raw)["cells"]}
    context = {"os": os, "LIVE_MODE": False}
    with patch("socket.socket.connect", side_effect=AssertionError("this replay is offline")):
        for name in ("open-cell-04", "open-cell-06", "open-cell-07", "open-regression-route"):
            exec(compile(cells[name], f"{path.name}:{name}", "exec"), context)
        post = context["pc_post"]
        build = context["cart_subject"]
        permit = context["permits_exact_checkout"]
        signed = context["mandate"]
        correct = context["final_cart"]
        wrong = context["wrong_cart"]
        receipt = context["res2"]
        key = context["API_KEY"]
        previous = context["res"]["record_id"]
        unchanged = build(signed["id"], context["MERCHANT"], wrong, 431,
                          previous_record_id=previous, charges=context["charges"])

        assert context["unchanged"]["verdict"] == "BLOCK"
        assert not permit(key, context["unchanged"], unchanged)
        assert not permit(key, receipt, dict(correct, items=wrong))
        assert permit(key, receipt, correct)
        assert post("/verify", unchanged, key, attempt_id=str(uuid4()))[0] == 422
        assert not permit(key, {"verdict": "MATCH", "record_id": receipt["record_id"]}, correct)
        for label, proposed in (
            ("wrong seller", dict(correct, merchant={"name": "Other", "domain": "other.example"})),
            ("unaccounted shipping", dict(correct, shipping=70)),
            ("incomplete charges", dict(correct, charges_complete=False)),
        ):
            status, result = post("/verify", dict(proposed, previous_record_id=None), key,
                                  attempt_id=str(uuid4()))
            assert status == 200 and result["verdict"] != "MATCH", (label, result)
        print("PASS wrong retry blocked, actual correction permitted, changed final cart denied")
        print("PASS missing receipt, stale attempt, wrong seller, and invalid charges denied")


if __name__ == "__main__":
    notebook = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("conformity_check_before_payment.ipynb")
    main(notebook)
