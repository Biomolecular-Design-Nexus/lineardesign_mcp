#!/usr/bin/env python3
"""Direct (in-process) contract tests for the MCP tool functions.

Runs each synchronous tool and the job-management tools directly against the
real LinearDesign chain and reports a pass/fail table. Exits non-zero if any
test fails, so it is safe to use as a CI gate.
"""
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import server  # noqa: E402

RESULTS = []


def check(name, fn):
    try:
        fn()
    except Exception as exc:  # noqa: BLE001 - report every failure
        RESULTS.append((name, False, f"{type(exc).__name__}: {exc}"))
    else:
        RESULTS.append((name, True, ""))


def test_validate_protein_sequence():
    assert server.validate_protein_sequence("MNDTEAI")["valid"] is True
    assert server.validate_protein_sequence("XYZ123")["valid"] is False


def test_get_supported_organisms():
    res = server.get_supported_organisms()
    assert "human" in str(res).lower()


def test_get_example_data():
    res = server.get_example_data()
    assert res


def test_optimize_single_sequence():
    res = server.optimize_single_sequence(input_data="MNDTEAI")
    assert res["status"] == "success"
    assert res["result"]["mrna_sequence"] == "AUGAACGAUACGGAGGCGAUC"


def test_optimize_lambda_tuning():
    res = server.optimize_lambda_tuning(input_data="MNDTEAI", lambda_range=[0.0, 1.0, 0.5])
    assert res["status"] == "success"


def test_optimize_codon_usage():
    res = server.optimize_codon_usage(input_data="MNDTEAI", compare_organisms=True)
    assert res["status"] == "success"


def test_batch_process_small():
    res = server.batch_process_small(
        input_data="examples/data/small_proteins.fasta", output_format="json"
    )
    assert res["status"] == "success"


def test_job_management_roundtrip():
    submitted = server.submit_batch_processing(
        input_data="examples/data/small_proteins.fasta", output_format="json"
    )
    assert submitted["status"] == "submitted"
    job_id = submitted["job_id"]
    for _ in range(300):
        if server.get_job_status(job_id)["status"] in ("completed", "failed", "cancelled"):
            break
        time.sleep(0.2)
    assert server.get_job_status(job_id)["status"] == "completed"
    assert server.get_job_result(job_id)["status"] == "success"
    assert any(j["job_id"] == job_id for j in server.list_jobs()["jobs"])


def main():
    for name, fn in [
        ("validate_protein_sequence", test_validate_protein_sequence),
        ("get_supported_organisms", test_get_supported_organisms),
        ("get_example_data", test_get_example_data),
        ("optimize_single_sequence", test_optimize_single_sequence),
        ("optimize_lambda_tuning", test_optimize_lambda_tuning),
        ("optimize_codon_usage", test_optimize_codon_usage),
        ("batch_process_small", test_batch_process_small),
        ("job_management_roundtrip", test_job_management_roundtrip),
    ]:
        check(name, fn)

    passed = sum(1 for _, ok, _ in RESULTS if ok)
    for name, ok, err in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  -> {err}" if err else ""))
    print(f"\ndirect_tool_tests: {passed}/{len(RESULTS)} passed")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
