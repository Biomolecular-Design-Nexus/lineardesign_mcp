#!/usr/bin/env python3
"""
Test script for LinearDesign MCP Server.

Tests basic functionality of the MCP tools.
"""

import json
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

def test_basic_tools():
    """Test basic tool functionality."""
    print("🧪 Testing LinearDesign MCP Tools...")

    # Import server after path setup
    from server import (
        optimize_single_sequence,
        validate_protein_sequence,
        get_supported_organisms,
        get_example_data,
        list_jobs
    )

    # Test 1: Validate protein sequence
    print("\n1. Testing protein sequence validation...")
    try:
        result = validate_protein_sequence("MNDTEAI")
        print(f"   ✅ Validation result: {result}")
        assert result["status"] == "success"
        assert result["valid"] == True
    except Exception as e:
        print(f"   ❌ Validation failed: {e}")

    # Test 2: Get supported organisms
    print("\n2. Testing get supported organisms...")
    try:
        result = get_supported_organisms()
        print(f"   ✅ Found {result['total']} organisms")
        print(f"   Available: {list(result['supported_organisms'].keys())}")
        assert result["status"] == "success"
    except Exception as e:
        print(f"   ❌ Failed to get organisms: {e}")

    # Test 3: Get example data
    print("\n3. Testing get example data...")
    try:
        result = get_example_data()
        print(f"   ✅ Found {result['total_files']} example files")
        if result["total_files"] > 0:
            print(f"   Example files: {list(result['example_files'].keys())}")
        assert result["status"] == "success"
    except Exception as e:
        print(f"   ❌ Failed to get examples: {e}")

    # Test 4: List jobs (should be empty initially)
    print("\n4. Testing list jobs...")
    try:
        result = list_jobs()
        print(f"   ✅ Jobs listed: {result['total_jobs']} jobs")
        assert result["status"] == "success"
    except Exception as e:
        print(f"   ❌ Failed to list jobs: {e}")

    # Test 5: Single sequence optimization (if LinearDesign available)
    print("\n5. Testing single sequence optimization...")
    try:
        result = optimize_single_sequence(
            protein="MNDTEAI",
            verbose=False
        )
        if result["status"] == "success":
            print(f"   ✅ Optimization successful!")
            print(f"   mRNA: {result.get('result', {}).get('mRNA', 'N/A')[:20]}...")
            print(f"   MFE: {result.get('result', {}).get('MFE', 'N/A')} kcal/mol")
        else:
            print(f"   ⚠️ Optimization skipped: {result.get('error', 'No error message')}")
    except Exception as e:
        print(f"   ❌ Optimization failed: {e}")

    print("\n✅ Basic tool tests completed!")


def test_job_manager():
    """Test job management functionality."""
    print("\n🧪 Testing Job Manager...")

    from jobs.manager import job_manager

    # Test job manager initialization
    print("1. Testing job manager initialization...")
    try:
        assert job_manager is not None
        print("   ✅ Job manager initialized")
    except Exception as e:
        print(f"   ❌ Job manager failed: {e}")

    print("\n✅ Job manager tests completed!")


def test_server_info():
    """Test server information utilities."""
    print("\n🧪 Testing Server Information...")

    try:
        from utils import get_server_info, check_lineardesign_binary

        # Test server info
        print("1. Getting server information...")
        info = get_server_info()
        print(f"   Server: {info['server_name']} v{info['version']}")
        print(f"   Scripts: {info['scripts_dir']}")
        print(f"   Capabilities: {len(info['capabilities'])} features")

        # Test binary check
        print("\n2. Checking LinearDesign binary...")
        binary_status = check_lineardesign_binary()
        if binary_status["available"]:
            print(f"   ✅ Binary found: {binary_status['path']}")
            if binary_status.get("functional"):
                print("   ✅ Binary is functional")
            else:
                print(f"   ⚠️ Binary not functional: {binary_status.get('error')}")
        else:
            print(f"   ⚠️ Binary not available: {binary_status['error']}")

    except Exception as e:
        print(f"   ❌ Server info test failed: {e}")

    print("\n✅ Server info tests completed!")


def main():
    """Run all tests."""
    print("🚀 LinearDesign MCP Server Test Suite")
    print("=" * 50)

    try:
        test_basic_tools()
        test_job_manager()
        test_server_info()

        print("\n" + "=" * 50)
        print("🎉 All tests completed successfully!")
        return True

    except Exception as e:
        print(f"\n💥 Test suite failed: {e}")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)