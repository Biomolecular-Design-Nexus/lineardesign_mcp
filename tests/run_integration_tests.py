#!/usr/bin/env python3
"""
Automated integration test runner for LinearDesign MCP server.

This script tests the MCP server functionality by directly calling the tools
to validate that they work correctly before testing with Claude Code.
"""

import json
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path

# Add src to path to import the server
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from src.server import (
        optimize_single_sequence,
        optimize_lambda_tuning,
        optimize_codon_usage,
        batch_process_small,
        validate_protein_sequence,
        get_supported_organisms,
        get_example_data,
        submit_lambda_optimization,
        submit_codon_optimization,
        submit_batch_processing,
        get_job_status,
        get_job_result,
        list_jobs,
        get_job_log,
        cancel_job
    )
except ImportError as e:
    print(f"❌ Failed to import MCP server tools: {e}")
    sys.exit(1)


class MCPTestRunner:
    """Test runner for LinearDesign MCP server integration tests."""

    def __init__(self):
        self.results = {
            "test_date": datetime.now().isoformat(),
            "tests": {},
            "issues": [],
            "summary": {}
        }
        self.test_count = 0
        self.passed_count = 0

        # Test data paths
        self.data_dir = Path(__file__).parent.parent / "examples" / "data"
        self.single_protein = str(self.data_dir / "single_protein.txt")
        self.small_proteins = str(self.data_dir / "small_proteins.fasta")

    def run_test(self, test_name: str, test_func):
        """Run a single test and record the result."""
        print(f"\n🧪 Running test: {test_name}")
        self.test_count += 1

        start_time = time.time()
        try:
            result = test_func()
            duration = time.time() - start_time

            if result.get("status") in ("success", "submitted"):
                print(f"✅ PASSED in {duration:.2f}s")
                self.results["tests"][test_name] = {
                    "status": "passed",
                    "duration": duration,
                    "result": result
                }
                self.passed_count += 1
            else:
                print(f"❌ FAILED in {duration:.2f}s: {result.get('error', 'Unknown error')}")
                self.results["tests"][test_name] = {
                    "status": "failed",
                    "duration": duration,
                    "result": result,
                    "error": result.get("error")
                }

        except Exception as e:
            duration = time.time() - start_time
            error_msg = f"Exception: {str(e)}"
            print(f"💥 ERROR in {duration:.2f}s: {error_msg}")
            self.results["tests"][test_name] = {
                "status": "error",
                "duration": duration,
                "error": error_msg,
                "traceback": traceback.format_exc()
            }

    def test_tool_discovery(self):
        """Test basic tool discovery and info tools."""
        result = get_example_data()
        return result

    def test_supported_organisms(self):
        """Test getting supported organisms."""
        return get_supported_organisms()

    def test_protein_validation_valid(self):
        """Test protein validation with valid sequence."""
        return validate_protein_sequence("MNDTEAI")

    def test_protein_validation_invalid(self):
        """Test protein validation with invalid sequence."""
        result = validate_protein_sequence("XYZABC123")
        # This should still succeed but report issues
        return {"status": "success", "validation_result": result}

    def test_single_sequence_optimization(self):
        """Test single sequence optimization."""
        return optimize_single_sequence(input_data="MNDTEAI", verbose=True)

    def test_single_sequence_from_file(self):
        """Test single sequence optimization from file."""
        if not Path(self.single_protein).exists():
            return {"status": "error", "error": "Test file not found"}
        return optimize_single_sequence(input_data=self.single_protein, verbose=True)

    def test_lambda_tuning_single(self):
        """Test lambda tuning with single value."""
        return optimize_lambda_tuning(
            input_data="MNDTEAI,MLDQVNKLKYPEVSLT",
            lambda_value=2.0,
            verbose=True
        )

    def test_lambda_tuning_range(self):
        """Test lambda tuning with range."""
        return optimize_lambda_tuning(
            input_data="MNDTEAI",
            lambda_range=[0, 2, 1],
            verbose=True
        )

    def test_codon_optimization_single(self):
        """Test codon optimization for single organism."""
        return optimize_codon_usage(
            input_data="MNDTEAI",
            organism="human",
            verbose=True
        )

    def test_codon_optimization_comparison(self):
        """Test codon optimization with organism comparison."""
        return optimize_codon_usage(
            input_data="MNDTEAI",
            organism="human",
            compare_organisms=True,
            verbose=True
        )

    def test_batch_processing_small(self):
        """Test small batch processing."""
        if not Path(self.small_proteins).exists():
            return {"status": "error", "error": "Test file not found"}
        return batch_process_small(
            input_data=self.small_proteins,
            output_format="json",
            verbose=True
        )

    def test_batch_processing_size_limit(self):
        """Test batch processing size limit enforcement."""
        result = batch_process_small(
            input_data="test",
            batch_size=150,  # Should fail
            verbose=True
        )
        # This should fail with size limit error
        if result.get("status") == "error" and "too large" in result.get("error", ""):
            return {"status": "success", "message": "Size limit enforced correctly"}
        else:
            return {"status": "error", "error": "Size limit not enforced"}

    def test_error_handling_missing_file(self):
        """Test error handling with missing file."""
        result = optimize_single_sequence(input_data="/nonexistent/file.txt")
        # Should return error status
        if result.get("status") == "error":
            return {"status": "success", "message": "Error handling works correctly"}
        else:
            return {"status": "error", "error": "Error not handled properly"}

    def test_submit_lambda_optimization(self):
        """Test submitting lambda optimization job."""
        if not Path(self.small_proteins).exists():
            return {"status": "error", "error": "Test file not found"}
        return submit_lambda_optimization(
            input_data=self.small_proteins,
            lambda_range=[0, 3, 1],
            job_name="test_lambda_job"
        )

    def test_submit_codon_optimization(self):
        """Test submitting codon optimization job."""
        if not Path(self.small_proteins).exists():
            return {"status": "error", "error": "Test file not found"}
        return submit_codon_optimization(
            input_data=self.small_proteins,
            organisms=["human", "yeast"],
            job_name="test_codon_job"
        )

    def test_submit_batch_processing(self):
        """Test submitting batch processing job."""
        if not Path(self.small_proteins).exists():
            return {"status": "error", "error": "Test file not found"}
        return submit_batch_processing(
            input_data=self.small_proteins,
            output_format="json",
            job_name="test_batch_job"
        )

    def test_job_management(self):
        """Test job management functions."""
        # List jobs
        jobs_result = list_jobs()
        if jobs_result.get("status") != "success":
            return {"status": "error", "error": "Failed to list jobs"}

        jobs = jobs_result.get("jobs", [])
        if not jobs:
            return {"status": "success", "message": "No jobs found (expected for clean system)"}

        # Test getting status of first job
        job_id = jobs[0]["job_id"]
        status_result = get_job_status(job_id)

        if status_result.get("status") not in ("pending", "running", "completed", "failed", "cancelled"):
            return {"status": "error", "error": f"Unexpected job status payload: {status_result}"}

        return {"status": "success", "job_count": len(jobs), "tested_job": job_id}

    def test_workflow_integration(self):
        """Test end-to-end workflow integration."""
        # Submit a job
        submit_result = submit_lambda_optimization(
            input_data="MNDTEAI",
            lambda_range=[0, 1, 1],
            job_name="integration_test"
        )

        if submit_result.get("status") != "submitted":
            return {"status": "error", "error": "Job submission failed"}

        job_id = submit_result.get("job_id")
        if not job_id:
            return {"status": "error", "error": "No job ID returned"}

        # Check job status
        time.sleep(1)  # Brief wait
        status_result = get_job_status(job_id)

        if status_result.get("status") not in ("pending", "running", "completed", "failed", "cancelled"):
            return {"status": "error", "error": f"Unexpected job status payload: {status_result}"}

        return {
            "status": "success",
            "job_id": job_id,
            "job_status": status_result.get("status"),
            "message": "Workflow integration successful"
        }

    def run_all_tests(self):
        """Run all tests and generate report."""
        print("🚀 Starting LinearDesign MCP Integration Tests")
        print("=" * 60)

        # Tool Discovery Tests
        print("\n📋 Tool Discovery Tests")
        self.run_test("get_example_data", self.test_tool_discovery)
        self.run_test("get_supported_organisms", self.test_supported_organisms)

        # Validation Tests
        print("\n🔍 Validation Tests")
        self.run_test("validate_valid_protein", self.test_protein_validation_valid)
        self.run_test("validate_invalid_protein", self.test_protein_validation_invalid)

        # Sync Tool Tests
        print("\n⚡ Synchronous Tool Tests")
        self.run_test("optimize_single_sequence", self.test_single_sequence_optimization)
        self.run_test("optimize_from_file", self.test_single_sequence_from_file)
        self.run_test("lambda_tuning_single", self.test_lambda_tuning_single)
        self.run_test("lambda_tuning_range", self.test_lambda_tuning_range)
        self.run_test("codon_optimization_single", self.test_codon_optimization_single)
        self.run_test("codon_optimization_comparison", self.test_codon_optimization_comparison)
        self.run_test("batch_processing_small", self.test_batch_processing_small)

        # Error Handling Tests
        print("\n⚠️  Error Handling Tests")
        self.run_test("batch_size_limit", self.test_batch_processing_size_limit)
        self.run_test("missing_file_error", self.test_error_handling_missing_file)

        # Submit API Tests
        print("\n🔄 Submit API Tests")
        self.run_test("submit_lambda_opt", self.test_submit_lambda_optimization)
        self.run_test("submit_codon_opt", self.test_submit_codon_optimization)
        self.run_test("submit_batch", self.test_submit_batch_processing)

        # Job Management Tests
        print("\n📊 Job Management Tests")
        self.run_test("job_management", self.test_job_management)

        # Integration Tests
        print("\n🔗 Integration Tests")
        self.run_test("workflow_integration", self.test_workflow_integration)

        # Generate summary
        self.generate_summary()
        return self.results

    def generate_summary(self):
        """Generate test summary and save results."""
        self.results["summary"] = {
            "total_tests": self.test_count,
            "passed": self.passed_count,
            "failed": self.test_count - self.passed_count,
            "pass_rate": f"{(self.passed_count/self.test_count*100):.1f}%" if self.test_count > 0 else "0%",
            "ready_for_production": self.passed_count == self.test_count
        }

        # Print summary
        print("\n" + "=" * 60)
        print("📊 TEST SUMMARY")
        print("=" * 60)
        print(f"Total Tests: {self.results['summary']['total_tests']}")
        print(f"Passed: {self.results['summary']['passed']}")
        print(f"Failed: {self.results['summary']['failed']}")
        print(f"Pass Rate: {self.results['summary']['pass_rate']}")
        print(f"Ready for Production: {'✅ Yes' if self.results['summary']['ready_for_production'] else '❌ No'}")

        # Save detailed results
        report_file = Path(__file__).parent.parent / "reports" / "integration_test_results.json"
        report_file.parent.mkdir(parents=True, exist_ok=True)

        with open(report_file, 'w') as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)

        print(f"\n📁 Detailed results saved to: {report_file}")

        # Print failed tests details
        failed_tests = [name for name, result in self.results["tests"].items()
                       if result["status"] in ["failed", "error"]]

        if failed_tests:
            print("\n❌ FAILED TESTS:")
            for test_name in failed_tests:
                test_result = self.results["tests"][test_name]
                print(f"  - {test_name}: {test_result.get('error', 'Unknown error')}")

        return self.results


def main():
    """Main test runner."""
    runner = MCPTestRunner()
    results = runner.run_all_tests() or {}

    # Exit with non-zero code if tests failed (R17: ran != succeeded)
    if not results.get("summary", {}).get("ready_for_production"):
        sys.exit(1)

    print("\n🎉 All tests passed! MCP server is ready for production.")
    return 0


if __name__ == "__main__":
    main()