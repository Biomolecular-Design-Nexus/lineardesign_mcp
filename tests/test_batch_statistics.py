"""batch_process_small's statistics must be the real numbers (numerical guard).

Verified by hand today: means/max/min match the records, `std_*` is the SAMPLE
stdev (n-1; guarded to 0 for a single sequence), and sequences_per_second is
records/total_time. Pin it so a future refactor cannot silently change the
maths.
"""
import statistics
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import server  # noqa: E402


def _payload():
    return server.batch_process_small(
        input_data="examples/data/small_proteins.fasta", output_format="json")


def test_batch_statistics_match_the_records():
    payload = _payload()
    recs, s = payload["results"], payload["statistics"]
    cais = [r["cai"] for r in recs]
    mfes = [r["folding_free_energy"] for r in recs]

    assert s["avg_cai"] == pytest.approx(statistics.mean(cais))
    assert s["max_cai"] == pytest.approx(max(cais))
    assert s["min_cai"] == pytest.approx(min(cais))
    assert s["std_cai"] == pytest.approx(statistics.stdev(cais))  # sample stdev

    assert s["avg_mfe"] == pytest.approx(statistics.mean(mfes))
    assert s["max_mfe"] == pytest.approx(max(mfes))
    assert s["min_mfe"] == pytest.approx(min(mfes))
    assert s["std_mfe"] == pytest.approx(statistics.stdev(mfes))

    assert s["total_sequences"] == len(recs)
    assert s["avg_protein_length"] == pytest.approx(
        statistics.mean(r["input_length"] for r in recs))


def test_sequences_per_second_is_records_over_the_measured_time():
    payload = _payload()
    s = payload["statistics"]
    total_time = payload["metadata"]["total_time"]
    assert isinstance(total_time, float)
    assert s["sequences_per_second"] == pytest.approx(
        payload["metadata"]["total_sequences"] / total_time)


def test_single_sequence_batch_reports_zero_spread():
    payload = server.batch_process_small(input_data=["MNDTEAI"], output_format="json")
    assert payload["statistics"]["std_cai"] == 0
    assert payload["statistics"]["std_mfe"] == 0
