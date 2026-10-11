#!/usr/bin/env python3
"""
Direct tool testing for LinearDesign MCP server.

This script tests the MCP tools by calling them via the underlying function implementations
to validate functionality before testing through the MCP protocol.
"""

import json
import sys
import time
from pathlib import Path

# Add paths for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
sys.path.insert(0, str(Path(__file__).parent.parent))

def test_script_imports():
    """Test that we can import the underlying script functions."""
    try:
        from single_optimization import run_single_optimization
        from lambda_optimization import run_lambda_optimization
        from codon_usage_optimization import run_codon_usage_optimization
        from batch_processing import run_batch_processing
        print("✅ Successfully imported script functions")
        return True
    except ImportError as e:
        print(f"❌ Failed to import scripts: {e}")
        return False

def test_job_manager():
    """Test the job manager functionality."""
    try:
        from src.jobs.manager import job_manager

        # Test listing jobs (should work even with no jobs)
        result = job_manager.list_jobs()
        print(f"✅ Job manager works: found {result.get('total_jobs', 0)} jobs")
        return True
    except Exception as e:
        print(f"❌ Job manager failed: {e}")
        return False

def test_single_optimization():
    """Test single sequence optimization."""
    try:
        from single_optimization import run_single_optimization

        result = run_single_optimization(
            input_data="MNDTEAI",
            verbose=True
        )

        if "result" in result and "mrna_sequence" in result["result"]:
            print(f"✅ Single optimization works: {result['result']['mrna_sequence'][:20]}...")
            return True
        else:
            print(f"❌ Single optimization failed: {result}")
            return False

    except Exception as e:
        print(f"❌ Single optimization error: {e}")
        return False

def test_lambda_optimization():
    """Test lambda parameter optimization."""
    try:
        from lambda_optimization import run_lambda_optimization

        result = run_lambda_optimization(
            input_data=["MNDTEAI"],
            lambda_value=2.0,
            verbose=True
        )

        if "results" in result:
            print(f"✅ Lambda optimization works: {len(result['results'])} results")
            return True
        else:
            print(f"❌ Lambda optimization failed: {result}")
            return False

    except Exception as e:
        print(f"❌ Lambda optimization error: {e}")
        return False

def test_batch_processing():
    """Test batch processing."""
    try:
        from batch_processing import run_batch_processing

        # Test with small data
        sequences = ["MNDTEAI", "MLDQ"]

        result = run_batch_processing(
            input_data=sequences,
            lambda_value=0.0,
            format="json",
            verbose=True
        )

        if "results" in result:
            print(f"✅ Batch processing works: {len(result['results'])} results")
            return True
        else:
            print(f"❌ Batch processing failed: {result}")
            return False

    except Exception as e:
        print(f"❌ Batch processing error: {e}")
        return False

def test_file_operations():
    """Test file-based operations."""
    try:
        from single_optimization import run_single_optimization

        # Test with example file
        data_dir = Path(__file__).parent.parent / "examples" / "data"
        single_protein = data_dir / "single_protein.txt"

        if single_protein.exists():
            result = run_single_optimization(
                input_data=str(single_protein),
                verbose=True
            )

            if "result" in result:
                print(f"✅ File operations work: processed {single_protein}")
                return True
            else:
                print(f"❌ File operation failed: {result}")
                return False
        else:
            print(f"⚠️ Test file not found: {single_protein}")
            return False

    except Exception as e:
        print(f"❌ File operations error: {e}")
        return False

def test_job_submission():
    """Test job submission workflow."""
    try:
        from src.jobs.manager import job_manager

        # Submit a test job
        script_path = str(Path(__file__).parent.parent / "scripts" / "single_optimization.py")
        args = {
            "input": "MNDTEAI",
            "verbose": True
        }

        result = job_manager.submit_job(
            script_path=script_path,
            args=args,
            job_name="test_job"
        )

        if result.get("status") == "submitted":
            job_id = result.get("job_id")
            print(f"✅ Job submission works: {job_id}")

            # Wait a moment and check status
            time.sleep(2)
            status = job_manager.get_job_status(job_id)
            print(f"   Job status: {status.get('status')}")

            return True
        else:
            print(f"❌ Job submission failed: {result}")
            return False

    except Exception as e:
        print(f"❌ Job submission error: {e}")
        return False

def main():
    """Run all direct tests."""
    print("🧪 Running Direct Tool Tests for LinearDesign MCP")
    print("=" * 55)

    tests = [
        ("Script Imports", test_script_imports),
        ("Job Manager", test_job_manager),
        ("Single Optimization", test_single_optimization),
        ("Lambda Optimization", test_lambda_optimization),
        ("Batch Processing", test_batch_processing),
        ("File Operations", test_file_operations),
        ("Job Submission", test_job_submission)
    ]

    passed = 0
    total = len(tests)

    for test_name, test_func in tests:
        print(f"\n🔍 Testing {test_name}...")
        try:
            if test_func():
                passed += 1
            else:
                print(f"   ❌ {test_name} failed")
        except Exception as e:
            print(f"   💥 {test_name} crashed: {e}")

    print("\n" + "=" * 55)
    print(f"📊 Results: {passed}/{total} tests passed")

    if passed == total:
        print("🎉 All direct tests passed! Core functionality works.")
        return 0
    else:
        print("❌ Some tests failed. Check the implementation.")
        return 1

if __name__ == "__main__":
    sys.exit(main())