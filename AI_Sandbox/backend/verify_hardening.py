"""
System Hardening Verification Script
Tests all implemented features to ensure production readiness.
"""

import sys
import traceback


def test_deterministic_mode():
    """Test 1: Deterministic mode initialization"""
    try:
        from security_scanner import SecurityScanner

        # Test normal mode
        scanner_normal = SecurityScanner(deterministic=False)
        assert scanner_normal.scan_seed is None, "Normal mode should have no seed"

        # Test deterministic mode
        scanner_det = SecurityScanner(deterministic=True)
        assert scanner_det.scan_seed == 42, "Deterministic mode should have seed 42"
        assert scanner_det.VERSION == "1.0.0", "Version should be 1.0.0"
        assert (
            scanner_det.POLICY_VERSION == "2025-12-30"
        ), "Policy version should be 2025-12-30"

        # Test helper methods exist
        assert hasattr(
            scanner_det, "_compute_module_hash"
        ), "Should have _compute_module_hash method"
        assert hasattr(
            scanner_det, "_generate_scan_id"
        ), "Should have _generate_scan_id method"

        print("[PASS] Test 1: Deterministic mode initialization")
        return True
    except Exception as e:
        print(f"[FAIL] Test 1: {e}")
        traceback.print_exc()
        return False


def test_posture_scorer():
    """Test 2: Defense posture scoring"""
    try:
        from posture_scorer import calculate_posture_score, format_posture_report

        # Test with no findings (perfect score)
        score_perfect = calculate_posture_score([])
        assert score_perfect["score"] == 100, "Empty findings should give 100"
        assert score_perfect["rating"] == "Excellent", "100 should be Excellent"

        # Test with missing HSTS
        findings_hsts = [{"title": "Missing HSTS", "severity": "INFO"}]
        score_hsts = calculate_posture_score(findings_hsts)
        assert score_hsts["score"] == 85, "Missing HSTS should deduct 15 points"
        assert score_hsts["rating"] == "Excellent", "85 should still be Excellent"

        # Test with multiple issues
        findings_multi = [
            {"title": "Missing HSTS", "severity": "INFO"},
            {"title": "Missing CSP", "severity": "INFO"},
            {"title": "Missing X-Frame-Options", "severity": "MISCONFIGURATION"},
        ]
        score_multi = calculate_posture_score(findings_multi)
        assert (
            score_multi["score"] == 67
        ), "Multiple issues should deduct 33 points total"
        assert (
            score_multi["rating"] == "Needs Improvement"
        ), "67 should be Needs Improvement"

        # Test report formatting
        report = format_posture_report(score_multi)
        assert "67/100" in report, "Report should include score"
        assert "Needs Improvement" in report, "Report should include rating"

        print("[PASS] Test 2: Defense posture scoring")
        return True
    except Exception as e:
        print(f"[FAIL] Test 2: {e}")
        traceback.print_exc()
        return False


def test_drift_detector():
    """Test 3: Drift detection"""
    try:
        from drift_detector import detect_drift, format_drift_report

        # Test first scan (no previous)
        current_scan = {
            "mode": "defense",
            "target_url": "http://example.com",
            "findings": [],
            "user_id": "user123",
        }

        drift_first = detect_drift("user123", "http://example.com", current_scan, None)
        assert drift_first["is_first_scan"] == True, "Should detect first scan"
        assert drift_first["has_drift"] == False, "First scan has no drift"

        # Test validation: wrong mode
        try:
            bad_scan = {"mode": "attack", "target_url": "http://example.com"}
            detect_drift("user123", "http://example.com", bad_scan, None)
            assert False, "Should reject Attack mode"
        except ValueError:
            pass  # Expected

        # Test validation: cross-user
        try:
            prev = {
                "mode": "defense",
                "target_url": "http://example.com",
                "user_id": "user1",
            }
            curr = {
                "mode": "defense",
                "target_url": "http://example.com",
                "user_id": "user2",
            }
            detect_drift("user2", "http://example.com", curr, prev)
            assert False, "Should reject cross-user comparison"
        except ValueError:
            pass  # Expected

        print("[PASS] Test 3: Drift detection")
        return True
    except Exception as e:
        print(f"[FAIL] Test 3: {e}")
        traceback.print_exc()
        return False


def test_report_generator():
    """Test 4: Executive summary generation"""
    try:
        from report_generator import (
            generate_executive_summary,
            get_not_tested_section,
            format_executive_summary_markdown,
        )

        # Test basic summary
        scan_results = {
            "findings": [
                {
                    "title": "SQL Injection",
                    "severity": "CRITICAL",
                    "affected_url": "http://example.com/login",
                    "confidence": "HIGH",
                    "remediation": "Use parameterized queries",
                },
                {
                    "title": "Missing HSTS",
                    "severity": "INFO",
                    "affected_url": "http://example.com",
                    "confidence": "HIGH",
                    "remediation": "Add HSTS header",
                },
            ],
            "target_url": "http://example.com",
            "mode": "attack",
            "intensity": "active",
        }

        summary = generate_executive_summary(scan_results)

        assert "scan_metadata" in summary, "Should have scan metadata"
        assert "findings_summary" in summary, "Should have findings summary"
        assert "top_3_priorities" in summary, "Should have top priorities"
        assert summary["findings_summary"]["total"] == 2, "Should count 2 findings"
        assert (
            summary["findings_summary"]["highest_risk"]["severity"] == "CRITICAL"
        ), "Should identify CRITICAL as highest risk"

        # Test Not Tested section
        not_tested = get_not_tested_section()
        assert "Business Logic" in not_tested, "Should mention Business Logic"
        assert "Zero-Day" in not_tested, "Should mention Zero-Day"
        assert "NOT tested" in not_tested, "Should say NOT tested"

        # Test markdown formatting
        markdown = format_executive_summary_markdown(summary)
        assert "# Security Scan - Executive Summary" in markdown, "Should have title"
        assert "Not Tested" in markdown, "Should include Not Tested section"

        print("[PASS] Test 4: Executive summary generation")
        return True
    except Exception as e:
        print(f"[FAIL] Test 4: {e}")
        traceback.print_exc()
        return False


def test_scanresult_metadata():
    """Test 5: ScanResult metadata field"""
    try:
        from security_scanner import ScanResult

        result = ScanResult(
            vuln_type="sql_injection",
            severity="CRITICAL",
            title="SQL Injection Found",
            description="Test description",
            affected_url="http://example.com",
        )

        assert hasattr(result, "metadata"), "ScanResult should have metadata field"
        assert isinstance(result.metadata, dict), "Metadata should be a dictionary"

        # Test to_dict includes metadata
        result_dict = result.to_dict()
        assert "metadata" in result_dict, "to_dict should include metadata"

        print("[PASS] Test 5: ScanResult metadata field")
        return True
    except Exception as e:
        print(f"[FAIL] Test 5: {e}")
        traceback.print_exc()
        return False


def test_false_positive_suite():
    """Test 6: False-positive test suite exists"""
    try:
        import sys

        sys.path.insert(0, "tests")
        from test_false_positives import TestFalsePositives, TestReproducibility

        # Check test class exists
        test_fp = TestFalsePositives()
        test_repro = TestReproducibility()

        # Check test methods exist
        assert hasattr(
            test_fp, "test_hardened_site_no_vulns"
        ), "Should have hardened site test"
        assert hasattr(test_fp, "test_csp_strict_no_xss"), "Should have CSP test"
        assert hasattr(test_fp, "test_https_only_no_tls_issues"), "Should have TLS test"
        assert hasattr(
            test_repro, "test_same_scan_twice_identical"
        ), "Should have reproducibility test"

        print("[PASS] Test 6: False-positive test suite exists")
        return True
    except Exception as e:
        print(f"[FAIL] Test 6: {e}")
        traceback.print_exc()
        return False


def main():
    """Run all verification tests"""
    print("=" * 60)
    print("SYSTEM HARDENING VERIFICATION")
    print("=" * 60)
    print()

    results = []

    # Run all tests
    results.append(("Deterministic Mode", test_deterministic_mode()))
    results.append(("Posture Scorer", test_posture_scorer()))
    results.append(("Drift Detector", test_drift_detector()))
    results.append(("Report Generator", test_report_generator()))
    results.append(("ScanResult Metadata", test_scanresult_metadata()))
    results.append(("False-Positive Suite", test_false_positive_suite()))

    print()
    print("=" * 60)
    print("VERIFICATION SUMMARY")
    print("=" * 60)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for name, result in results:
        status = "PASS" if result else "FAIL"
        icon = "[+]" if result else "[X]"
        print(f"{icon} {name}: {status}")

    print()
    print(f"Results: {passed}/{total} tests passed")

    if passed == total:
        print()
        print("[SUCCESS] ALL TESTS PASSED - PRODUCTION READY")
        return 0
    else:
        print()
        print("[ERROR] SOME TESTS FAILED - NEEDS FIXES")
        return 1


if __name__ == "__main__":
    sys.exit(main())
