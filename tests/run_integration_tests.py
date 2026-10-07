#!/usr/bin/env python3
"""Automated integration test runner for Ensembl MCP server."""

import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Any

class MCPTestRunner:
    """Test runner for MCP server integration tests."""

    def __init__(self, server_path: str):
        self.server_path = Path(server_path).resolve()
        self.project_root = self.server_path.parent.parent
        self.scripts_dir = self.project_root / "scripts"
        self.results = {
            "test_date": datetime.now().isoformat(),
            "server_path": str(server_path),
            "tests": {},
            "issues": [],
            "summary": {}
        }

    def test_server_startup(self) -> bool:
        """Test that server starts without errors."""
        try:
            # Test import
            cmd = [
                sys.executable, "-c",
                (
                    "import asyncio; from src.server import mcp; "
                    "print(len(asyncio.run(mcp.list_tools())))"
                )
            ]
            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=30,
                cwd=self.project_root
            )
            success = result.returncode == 0 and result.stdout.strip().isdigit()

            self.results["tests"]["server_startup"] = {
                "status": "passed" if success else "failed",
                "tools_found": result.stdout.strip() if success else "0",
                "output": result.stdout,
                "error": result.stderr
            }
            return success
        except Exception as e:
            self.results["tests"]["server_startup"] = {
                "status": "error",
                "error": str(e)
            }
            return False

    def test_gene_lookup(self) -> bool:
        """Test gene lookup functionality."""
        try:
            # Test both Ensembl ID and symbol search
            test_cases = [
                ("ensembl_id", {"gene_id": "ENSG00000012048", "expand": True}),
                ("symbol_search", {"search_term": "BRCA1", "species": "homo_sapiens"})
            ]

            results = {}
            for test_name, params in test_cases:
                cmd = [
                    sys.executable, "-c",
                    f"""
import sys
sys.path.append('{self.scripts_dir}')
from gene_lookup import run_gene_lookup
result = run_gene_lookup(**{params})
print('SUCCESS' if 'result' in result else 'FAILED')
                    """.strip()
                ]

                result = subprocess.run(
                    cmd, capture_output=True, text=True, timeout=30
                )
                results[test_name] = result.returncode == 0 and "SUCCESS" in result.stdout

            success = all(results.values())
            self.results["tests"]["gene_lookup"] = {
                "status": "passed" if success else "failed",
                "test_cases": results
            }
            return success

        except Exception as e:
            self.results["tests"]["gene_lookup"] = {
                "status": "error",
                "error": str(e)
            }
            return False

    def test_sequence_retrieval(self) -> bool:
        """Test sequence retrieval functionality."""
        try:
            cmd = [
                sys.executable, "-c",
                f"""
import sys
sys.path.append('{self.scripts_dir}')
from sequence_retrieval import run_sequence_retrieval
result = run_sequence_retrieval(region='chr17:43044295-43125364', format_type='fasta')
print('SUCCESS' if 'result' in result else 'FAILED')
                """.strip()
            ]

            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=60
            )
            success = result.returncode == 0 and "SUCCESS" in result.stdout

            self.results["tests"]["sequence_retrieval"] = {
                "status": "passed" if success else "failed",
                "output": result.stdout,
                "error": result.stderr
            }
            return success

        except Exception as e:
            self.results["tests"]["sequence_retrieval"] = {
                "status": "error",
                "error": str(e)
            }
            return False

    def test_variant_annotation(self) -> bool:
        """Test variant annotation functionality."""
        try:
            cmd = [
                sys.executable, "-c",
                f"""
import sys
sys.path.append('{self.scripts_dir}')
from variant_annotation import run_variant_annotation
result = run_variant_annotation(variant_id='rs2234693', consequences=True)
print('SUCCESS' if 'result' in result else 'FAILED')
                """.strip()
            ]

            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=60
            )
            success = result.returncode == 0 and "SUCCESS" in result.stdout

            self.results["tests"]["variant_annotation"] = {
                "status": "passed" if success else "failed",
                "output": result.stdout,
                "error": result.stderr
            }
            return success

        except Exception as e:
            self.results["tests"]["variant_annotation"] = {
                "status": "error",
                "error": str(e)
            }
            return False

    def test_batch_analysis(self) -> bool:
        """Test batch analysis functionality."""
        try:
            cmd = [
                sys.executable, "-c",
                f"""
import sys
sys.path.append('{self.scripts_dir}')
from batch_analysis import run_batch_analysis
result = run_batch_analysis(genes='ENSG00000012048,ENSG00000139618')
print('SUCCESS' if 'result' in result else 'FAILED')
                """.strip()
            ]

            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=120
            )
            success = result.returncode == 0 and "SUCCESS" in result.stdout

            self.results["tests"]["batch_analysis"] = {
                "status": "passed" if success else "failed",
                "output": result.stdout,
                "error": result.stderr
            }
            return success

        except Exception as e:
            self.results["tests"]["batch_analysis"] = {
                "status": "error",
                "error": str(e)
            }
            return False

    def test_job_management(self) -> bool:
        """Test job management system."""
        try:
            cmd = [
                sys.executable, "-c",
                f"""
import sys
import time
sys.path.append('{self.project_root / "src"}')
from jobs.manager import JobManager

job_manager = JobManager()

# Submit test job
result = job_manager.submit_job(
    script_path='{self.scripts_dir}/batch_analysis.py',
    args={{'gene_list': 'ENSG00000012048', 'format': 'json'}},
    job_name='integration_test'
)

job_id = result['job_id']

# Wait for completion
for i in range(30):
    time.sleep(1)
    status = job_manager.get_job_status(job_id)
    if status['status'] not in ('pending', 'running'):
        break

# Check final status
final_status = job_manager.get_job_status(job_id)
print('SUCCESS' if final_status['status'] == 'completed' else f"FAILED: {{final_status['status']}}")
                """.strip()
            ]

            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=180,
                cwd=self.project_root
            )
            success = result.returncode == 0 and "SUCCESS" in result.stdout

            self.results["tests"]["job_management"] = {
                "status": "passed" if success else "failed",
                "output": result.stdout,
                "error": result.stderr
            }
            return success

        except Exception as e:
            self.results["tests"]["job_management"] = {
                "status": "error",
                "error": str(e)
            }
            return False

    def run_all_tests(self) -> Dict[str, Any]:
        """Run all integration tests."""
        print("Running Ensembl MCP Server Integration Tests...")
        print("=" * 50)

        tests = [
            ("Server Startup", self.test_server_startup),
            ("Gene Lookup", self.test_gene_lookup),
            ("Sequence Retrieval", self.test_sequence_retrieval),
            ("Variant Annotation", self.test_variant_annotation),
            ("Batch Analysis", self.test_batch_analysis),
            ("Job Management", self.test_job_management)
        ]

        passed_tests = 0
        for test_name, test_func in tests:
            print(f"\n🧪 Testing {test_name}...")
            try:
                success = test_func()
                if success:
                    print(f"✅ {test_name}: PASSED")
                    passed_tests += 1
                else:
                    print(f"❌ {test_name}: FAILED")
                    self.results["issues"].append(f"{test_name} test failed")
            except Exception as e:
                print(f"💥 {test_name}: ERROR - {str(e)}")
                self.results["issues"].append(f"{test_name} test error: {str(e)}")

        # Calculate summary
        total_tests = len(tests)
        self.results["summary"] = {
            "total_tests": total_tests,
            "passed": passed_tests,
            "failed": total_tests - passed_tests,
            "pass_rate": f"{passed_tests/total_tests*100:.1f}%" if total_tests > 0 else "N/A",
            "ready_for_production": passed_tests == total_tests
        }

        print("\n" + "=" * 50)
        print("🏁 Test Summary:")
        print(f"   Total Tests: {total_tests}")
        print(f"   Passed: {passed_tests}")
        print(f"   Failed: {total_tests - passed_tests}")
        print(f"   Pass Rate: {self.results['summary']['pass_rate']}")
        print(f"   Ready for Production: {'✅ YES' if self.results['summary']['ready_for_production'] else '❌ NO'}")

        if self.results["issues"]:
            print(f"\n⚠️  Issues Found:")
            for issue in self.results["issues"]:
                print(f"   - {issue}")

        return self.results

    def save_results(self, output_file: str = "reports/integration_test_results.json"):
        """Save test results to file."""
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w') as f:
            json.dump(self.results, f, indent=2)

        print(f"\n📄 Results saved to: {output_path}")

def main():
    """Main entry point."""
    server_path = "src/server.py"

    runner = MCPTestRunner(server_path)
    results = runner.run_all_tests()
    runner.save_results()

    # Exit with error code if tests failed
    if not results["summary"]["ready_for_production"]:
        sys.exit(1)

if __name__ == "__main__":
    main()
