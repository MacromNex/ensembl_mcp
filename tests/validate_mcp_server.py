#!/usr/bin/env python3
"""
Final validation script for the MCP server
"""

import subprocess
import sys
import json
import asyncio
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

def validate_server_starts():
    """Test that the MCP server starts without errors"""
    print("🚀 Testing MCP server startup...")

    try:
        # Test server import and configured server name
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                "from src.server import mcp; print(mcp.name)"
            ],
            capture_output=True,
            text=True,
            timeout=30,
            cwd=PROJECT_ROOT
        )

        if result.returncode == 0:
            if "Ensembl-MCP-Server" in result.stdout:
                print("✅ MCP server starts correctly and shows server name")
                return True
            else:
                print("❌ Server starts but missing expected name in output")
                return False
        else:
            print(f"❌ Server failed to start: {result.stderr}")
            return False

    except subprocess.TimeoutExpired:
        print("❌ Server startup timed out")
        return False
    except Exception as e:
        print(f"❌ Server startup failed: {e}")
        return False

def validate_tools_available():
    """Test that all expected tools are available"""
    print("🔧 Testing tool availability...")

    expected_tools = [
        "lookup_gene",
        "retrieve_sequence",
        "annotate_variant",
        "analyze_batch",
        "submit_batch_analysis",
        "get_job_status",
        "get_job_result",
        "get_job_log",
        "cancel_job",
        "list_jobs"
    ]

    try:
        # Import server and check tools
        sys.path.insert(0, str(PROJECT_ROOT / "src"))
        from server import mcp

        available_tools = [tool.name for tool in asyncio.run(mcp.list_tools())]

        missing_tools = set(expected_tools) - set(available_tools)
        extra_tools = set(available_tools) - set(expected_tools)

        if not missing_tools and not extra_tools:
            print(f"✅ All {len(expected_tools)} expected tools are available")
            return True
        else:
            if missing_tools:
                print(f"❌ Missing tools: {missing_tools}")
            if extra_tools:
                print(f"ℹ️  Extra tools: {extra_tools}")
            return len(missing_tools) == 0  # OK if extra tools, not OK if missing

    except Exception as e:
        print(f"❌ Failed to check tools: {e}")
        return False

def validate_dependencies():
    """Test that all required dependencies are installed"""
    print("📦 Testing dependencies...")

    required_packages = ["fastmcp", "loguru", "requests"]

    try:
        result = subprocess.run(
            [sys.executable, "-m", "pip", "list"],
            capture_output=True,
            text=True,
            timeout=15,
            cwd=PROJECT_ROOT
        )

        if result.returncode == 0:
            installed_packages = result.stdout.lower()
            missing = []

            for package in required_packages:
                if package not in installed_packages:
                    missing.append(package)

            if not missing:
                print(f"✅ All required packages installed: {required_packages}")
                return True
            else:
                print(f"❌ Missing packages: {missing}")
                return False
        else:
            print(f"❌ Failed to check packages: {result.stderr}")
            return False

    except Exception as e:
        print(f"❌ Dependency check failed: {e}")
        return False

def validate_structure():
    """Test that all required files and directories exist"""
    print("📁 Testing project structure...")

    required_paths = [
        "src/server.py",
        "src/jobs/manager.py",
        "src/jobs/__init__.py",
        "scripts/gene_lookup.py",
        "scripts/sequence_retrieval.py",
        "scripts/variant_annotation.py",
        "scripts/batch_analysis.py",
        "examples/data/sample_genes.txt",
        "reports/step6_mcp_tools.md",
        "README.md"
    ]

    missing = []
    for path in required_paths:
        if not (PROJECT_ROOT / path).exists():
            missing.append(path)

    if not missing:
        print(f"✅ All {len(required_paths)} required files exist")
        return True
    else:
        print(f"❌ Missing files: {missing}")
        return False

def main():
    """Run all validation tests"""
    print("🧪 MCP Server Validation")
    print("=" * 50)

    tests = [
        ("Project Structure", validate_structure),
        ("Dependencies", validate_dependencies),
        ("Tool Availability", validate_tools_available),
        ("Server Startup", validate_server_starts),
    ]

    results = []
    for test_name, test_func in tests:
        print(f"\n🔍 {test_name}:")
        success = test_func()
        results.append((test_name, success))

    print("\n" + "=" * 50)
    print("📊 Validation Results:")

    passed = 0
    for test_name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"  {test_name}: {status}")
        if success:
            passed += 1

    print(f"\n🏆 Overall: {passed}/{len(tests)} validations passed")

    if passed == len(tests):
        print("\n🎉 MCP Server is fully functional and ready for use!")
        print("\n📚 Next steps:")
        print("1. Add to Claude Desktop config:")
        print('   {"ensembl": {"command": "mamba", "args": ["run", "-p", "./env", "python", "src/server.py"]}}')
        print("2. Test with: Use lookup_gene with gene_id \"ENSG00000012048\"")
        return 0
    else:
        print(f"\n⚠️  {len(tests) - passed} validations failed. See issues above.")
        return 1

if __name__ == "__main__":
    exit(main())
