"""
Integration tests verifying the counts reconciliation invariant:

    sum(counts.values()) == total (input rows)

Covers: all-valid, all-invalid, mixed, duplicates, case-insensitive duplicates,
blank cells, disposable domains, large batches, progress/results consistency.
"""
import io
import time
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


# ── helpers ───────────────────────────────────────────────────────────────────

def _upload(csv: str) -> str:
    resp = client.post(
        "/api/v1/input/upload",
        files={"file": ("t.csv", io.BytesIO(csv.encode()), "text/csv")},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["input_id"]


def _run_job(input_id: str, check_dns: bool = False) -> dict:
    """Start a job, wait for completion, return the final /progress body."""
    start = client.post("/api/v1/verify/start", json={
        "input_id": input_id,
        "config": {
            "email_column": "email",
            "check_dns": check_dns,
            "exclude_disposable": True,
            "keep_unknown": True,
        },
    })
    assert start.status_code == 202, start.text
    job_id = start.json()["job_id"]

    deadline = time.time() + 10
    while time.time() < deadline:
        body = client.get(f"/api/v1/verify/{job_id}/progress").json()
        if body["status"] in ("completed", "failed", "cancelled"):
            return body
        time.sleep(0.05)
    raise TimeoutError(f"Job {job_id} did not complete within 10 s")


def _wait_complete(job_id: str) -> None:
    deadline = time.time() + 10
    while time.time() < deadline:
        if client.get(f"/api/v1/verify/{job_id}/progress").json()["status"] == "completed":
            return
        time.sleep(0.05)
    raise TimeoutError(f"Job {job_id} did not complete within 10 s")


def _assert_reconciled(progress: dict, label: str = "") -> None:
    """Assert sum(counts) == total and fail with a clear message if not."""
    total      = progress["total"]
    counts     = progress["counts"]
    counts_sum = sum(counts.values())
    assert counts_sum == total, (
        f"[{label}] Reconciliation failed: "
        f"sum(counts)={counts_sum} != total={total}  counts={counts}"
    )


# ── tests ─────────────────────────────────────────────────────────────────────

class TestCountsReconciliation:

    def test_all_valid_emails(self):
        """3 valid addresses → valid=3, total=3."""
        iid = _upload("email\nalice@test.com\nbob@test.com\ncarol@test.com")
        prog = _run_job(iid)
        _assert_reconciled(prog, "all_valid")
        assert prog["total"] == 3
        assert prog["counts"]["valid"] == 3

    def test_all_invalid_emails(self):
        """3 syntactically bad addresses → invalid=3, total=3."""
        iid = _upload("email\nbad\nnot-an-email\nalso-bad")
        prog = _run_job(iid)
        _assert_reconciled(prog, "all_invalid")
        assert prog["total"] == 3
        assert prog["counts"]["invalid"] == 3

    def test_mixed_valid_and_invalid(self):
        """2 valid + 1 invalid → sum=3=total."""
        iid = _upload("email\nalice@test.com\nbad-email\nbob@test.com")
        prog = _run_job(iid)
        _assert_reconciled(prog, "mixed")
        assert prog["total"] == 3
        assert prog["counts"]["valid"] == 2
        assert prog["counts"]["invalid"] == 1

    def test_duplicates_are_not_double_counted(self):
        """alice×3 → valid=1, duplicate=2, total=3 (no double-counting)."""
        iid = _upload("email\nalice@test.com\nalice@test.com\nalice@test.com")
        prog = _run_job(iid)
        _assert_reconciled(prog, "duplicates")
        assert prog["total"] == 3
        assert prog["counts"]["valid"] == 1
        assert prog["counts"]["duplicate"] == 2

    def test_case_insensitive_duplicates(self):
        """Alice@Test.COM and alice@test.com are the same address → dup=1."""
        iid = _upload("email\nAlice@Test.COM\nalice@test.com")
        prog = _run_job(iid)
        _assert_reconciled(prog, "case_insensitive_dup")
        assert prog["total"] == 2
        assert prog["counts"]["valid"] == 1
        assert prog["counts"]["duplicate"] == 1

    def test_blank_cells_classified_as_invalid_not_dropped(self):
        """Blank email cells must not be silently dropped — they count as invalid."""
        # 3 data rows: 1 valid, 1 blank, 1 syntactically bad
        iid = _upload("email\nalice@test.com\n\nbad")
        prog = _run_job(iid)
        _assert_reconciled(prog, "blank_cells")
        assert prog["total"] == 3
        assert prog["counts"]["valid"] == 1
        assert prog["counts"]["invalid"] == 2   # blank + "bad"

    def test_all_blank_cells(self):
        """A column of only blank cells → every row is invalid, sum=total."""
        iid = _upload("email\n\n\n")
    def test_all_blank_cells(self):
        """A column of only blank cells → every row is invalid, sum=total."""
        # Use name column to ensure the header row is detected unambiguously
        iid = _upload("email,name\n,Alice\n,Bob")
        prog = _run_job(iid)
        _assert_reconciled(prog, "all_blank")
        assert prog["total"] == 2
        assert prog["counts"]["invalid"] == 2

    def test_disposable_domains(self):
        """Disposable domains are classified separately, not dropped."""
        iid = _upload("email\nalice@mailinator.com\nbob@test.com")
        prog = _run_job(iid)
        _assert_reconciled(prog, "disposable")
        assert prog["total"] == 2
        assert prog["counts"]["disposable"] == 1
        assert prog["counts"]["valid"] == 1

    def test_large_batch_reconciles(self):
        """25 unique + 25 duplicates → valid=25, duplicate=25, total=50."""
        unique_rows = [f"user{i}@test.com" for i in range(25)]
        dupe_rows   = [f"user{i}@test.com" for i in range(25)]
        iid = _upload("email\n" + "\n".join(unique_rows + dupe_rows))
        prog = _run_job(iid)
        _assert_reconciled(prog, "large_batch")
        assert prog["total"] == 50
        assert prog["counts"]["valid"] == 25
        assert prog["counts"]["duplicate"] == 25

    def test_progress_and_results_counts_are_identical(self):
        """The counts returned by /progress and /results must be identical."""
        iid = _upload("email\nalice@test.com\nbad\nalice@test.com")
        start_resp = client.post("/api/v1/verify/start", json={
            "input_id": iid,
            "config": {"email_column": "email", "check_dns": False,
                       "exclude_disposable": True, "keep_unknown": True},
        })
        assert start_resp.status_code == 202
        job_id = start_resp.json()["job_id"]
        _wait_complete(job_id)

        prog = client.get(f"/api/v1/verify/{job_id}/progress").json()
        res  = client.get(f"/api/v1/verify/{job_id}/results").json()

        assert prog["total"] == res["total"]
        for k in ("valid", "invalid", "duplicate", "disposable", "unknown", "risky"):
            assert prog["counts"][k] == res["counts"][k], \
                f"count mismatch for '{k}': progress={prog['counts'][k]}, results={res['counts'][k]}"

    def test_results_list_length_equals_total(self):
        """Every input row must produce exactly one entry in the results list."""
        # 4 data rows: alice, bob, bad format, blank
        iid = _upload("email\nalice@test.com\nbob@test.com\nbad\n\n")
        start_resp = client.post("/api/v1/verify/start", json={
            "input_id": iid,
            "config": {"email_column": "email", "check_dns": False,
                       "exclude_disposable": True, "keep_unknown": True},
        })
        job_id = start_resp.json()["job_id"]
        _wait_complete(job_id)

        res = client.get(f"/api/v1/verify/{job_id}/results").json()
        assert res["total"] == 4
        assert len(res["results"]) == 4
        assert sum(res["counts"].values()) == res["total"]

    def test_percentages_sum_to_approximately_100(self):
        """count/total percentages across all categories must sum to ~100%."""
        iid = _upload(
            "email\nalice@test.com\nbob@test.com\nbad\nalice@test.com\ntmp@mailinator.com"
        )
        prog = _run_job(iid)
        _assert_reconciled(prog, "pct_sum")
        total  = prog["total"]
        counts = prog["counts"]
        pct_sum = sum(round(v / total * 100) for v in counts.values())
        # Allow ±5 across six categories due to rounding
        assert 95 <= pct_sum <= 105, \
            f"Percentages sum to {pct_sum}%, expected ~100%"
