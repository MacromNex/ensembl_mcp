#!/usr/bin/env python3
"""
Final test to verify MCP server is working
"""

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

def test_server_import():
    """Test that the server can be imported without errors"""
    try:
        import sys
        sys.path.insert(0, str(PROJECT_ROOT / "src"))

        from server import mcp
        print("✅ Server imports successfully")

        # Test that job manager is available
        from jobs.manager import job_manager
        result = job_manager.list_jobs()
        if result.get("status") == "success":
            print("✅ Job manager is functional")
            return True
        else:
            print("❌ Job manager not working")
            return False

    except Exception as e:
        print(f"❌ Server import failed: {e}")
        return False

def main():
    print("🧪 Final MCP Server Test")
    print("=" * 30)

    if test_server_import():
        print("\n🎉 MCP Server is ready for use!")
        print("\nTo use with Claude Desktop, add this config:")
        print('{\n  "mcpServers": {\n    "ensembl": {\n      "command": "mamba",')
        print('      "args": ["run", "-p", "./env", "python", "src/server.py"]\n    }\n  }\n}')
        print("\nExample usage:")
        print('Use lookup_gene with gene_id "ENSG00000012048" and expand True')
        return 0
    else:
        print("\n❌ MCP Server has issues. Check the errors above.")
        return 1

if __name__ == "__main__":
    exit(main())
