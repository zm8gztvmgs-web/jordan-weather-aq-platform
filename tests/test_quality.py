from src.quality import CRITICAL, result


def test_result_has_expected_fields():
    r = result("no_null_keys", "PASS", 0, 0, "run_1")
    assert r["check_name"] == "no_null_keys"
    assert r["status"] == "PASS"
    assert r["pipeline_run_id"] == "run_1"


def test_critical_checks_are_null_keys_and_duplicates():
    assert CRITICAL == {"no_null_keys", "no_duplicate_keys"}