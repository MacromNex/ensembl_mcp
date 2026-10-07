#!/usr/bin/env python3
"""
Simple test script to verify MCP server functionality
"""

import subprocess
import sys
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

def test_gene_lookup():
    """Test the gene lookup functionality"""
    print("Testing gene lookup...")

    # Test with a known gene
    try:
        # Import the function directly for testing
        sys.path.insert(0, str(PROJECT_ROOT / "scripts"))
        from gene_lookup import run_gene_lookup

        result = run_gene_lookup(
            gene_id="BRCA1",
            species="homo_sapiens"
        )

        if result and "result" in result:
            print(f"✅ Gene lookup successful: Found gene {result['result'].get('display_name', 'Unknown')}")
            return True
        else:
            print("❌ Gene lookup failed: No result returned")
            return False

    except Exception as e:
        print(f"❌ Gene lookup failed: {e}")
        return False

def test_sequence_retrieval():
    """Test sequence retrieval functionality"""
    print("Testing sequence retrieval...")

    try:
        sys.path.insert(0, str(PROJECT_ROOT / "scripts"))
        from sequence_retrieval import run_sequence_retrieval

        # Test with a small region
        result = run_sequence_retrieval(
            region="1:1000000-1000100",  # Small 100bp region
            species="homo_sapiens",
            format_type="json"
        )

        if result and "result" in result:
            sequence_data = result['result']
            if 'seq' in sequence_data or 'sequence' in sequence_data:
                print(f"✅ Sequence retrieval successful: Got sequence data")
                return True
            else:
                print("❌ Sequence retrieval failed: No sequence in result")
                return False
        else:
            print("❌ Sequence retrieval failed: No result returned")
            return False

    except Exception as e:
        print(f"❌ Sequence retrieval failed: {e}")
        return False

def test_job_manager():
    """Test job manager functionality"""
    print("Testing job manager...")

    try:
        sys.path.insert(0, str(PROJECT_ROOT / "src"))
        from jobs.manager import job_manager

        # Test job listing (should work even with no jobs)
        result = job_manager.list_jobs()

        if result and "status" in result and result["status"] == "success":
            job_count = result.get("total", 0)
            print(f"✅ Job manager functional: Found {job_count} jobs")
            return True
        else:
            print("❌ Job manager failed: No valid response")
            return False

    except Exception as e:
        print(f"❌ Job manager failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🧪 Testing MCP Server Components")
    print("=" * 50)

    tests = [
        ("Job Manager", test_job_manager),
        ("Gene Lookup", test_gene_lookup),
        ("Sequence Retrieval", test_sequence_retrieval),
    ]

    results = []
    for test_name, test_func in tests:
        print(f"\n🔍 {test_name}:")
        success = test_func()
        results.append((test_name, success))

    print("\n" + "=" * 50)
    print("📊 Test Results:")

    passed = 0
    for test_name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"  {test_name}: {status}")
        if success:
            passed += 1

    print(f"\n🏆 Overall: {passed}/{len(tests)} tests passed")

    if passed == len(tests):
        print("🎉 All tests passed! MCP server is ready.")
        return 0
    else:
        print("⚠️  Some tests failed. Check the issues above.")
        return 1

if __name__ == "__main__":
    exit(main())
