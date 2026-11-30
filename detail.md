# Ensembl-MCP-Server MCP

> Genomics data analysis and retrieval MCP server providing comprehensive access to Ensembl REST API capabilities for gene lookup, sequence retrieval, variant annotation, and batch processing.

## Table of Contents
- [Overview](#overview)
- [Installation](#installation)
- [Local Usage (Scripts)](#local-usage-scripts)
- [MCP Server Installation](#mcp-server-installation)
- [Using with Claude Code](#using-with-claude-code)
- [Using with Gemini CLI](#using-with-gemini-cli)
- [Available Tools](#available-tools)
- [Examples](#examples)
- [Demo Data](#demo-data)
- [Configuration Files](#configuration-files)
- [Troubleshooting](#troubleshooting)
- [Development](#development)

## Overview

The Ensembl-MCP-Server provides seamless access to Ensembl's genomics databases through both standalone scripts and an MCP (Model Context Protocol) server. It enables gene lookups, sequence retrieval, variant annotation, and high-throughput batch analysis workflows.

### Features
- **Gene Information Lookup**: Search genes by symbol or Ensembl ID with detailed metadata
- **Sequence Retrieval**: Extract genomic sequences with translation capabilities
- **Variant Annotation**: Annotate genetic variants with consequence predictions
- **Batch Processing**: High-throughput analysis with job management system
- **Async Operations**: Submit long-running jobs with progress tracking
- **Comprehensive Error Handling**: Structured error responses and retry logic

### Directory Structure
```
./
├── README.md               # This file
├── env/                    # Conda environment
├── src/
│   ├── server.py           # MCP server
│   └── jobs/
│       └── manager.py      # Job management system
├── scripts/
│   ├── gene_lookup.py      # Gene information lookup
│   ├── sequence_retrieval.py # DNA sequence retrieval and translation
│   ├── variant_annotation.py # Variant annotation and effects
│   ├── batch_analysis.py   # Batch processing capabilities
│   └── lib/                # Shared utilities
│       ├── io.py           # File I/O utilities
│       └── utils.py        # General utilities
├── examples/
│   └── data/               # Demo data for testing
│       ├── example_genes.txt     # Sample gene list
│       ├── example_variants.txt  # Sample variant list
│       ├── genomic_regions.txt   # Sample genomic regions
│       └── sample_genes.txt      # Additional gene samples
├── configs/                # Configuration files
│   ├── gene_lookup_config.json
│   ├── sequence_retrieval_config.json
│   ├── variant_annotation_config.json
│   ├── batch_analysis_config.json
│   └── default_config.json
```

---

## Installation

### Prerequisites
- Conda or Mamba (mamba recommended for faster installation)
- Python 3.10+
- Internet connection for accessing Ensembl REST API

### Quick Setup

The easiest way to set up the environment is using the provided setup script:

```bash
cd ensembl_mcp
bash quick_setup.sh
```

This will automatically create the environment and install all dependencies.

### Manual Installation (Alternative)

If you prefer manual installation:

```bash
# Create conda environment
mamba create -p ./env python=3.10 -y
mamba activate ./env

# Install essential packages
pip install requests  # pathlib/typing/argparse are stdlib in Python 3.10

# Install MCP dependencies
pip install fastmcp loguru --ignore-installed
```

---

## Local Usage (Scripts)

You can use the scripts directly without MCP for local processing.

### Available Scripts

| Script | Description | Example |
|--------|-------------|---------|
| `scripts/gene_lookup.py` | Look up detailed gene information by Ensembl ID or symbol | See below |
| `scripts/sequence_retrieval.py` | Retrieve DNA sequences and translate to proteins | See below |
| `scripts/variant_annotation.py` | Annotate genetic variants with effect predictions | See below |
| `scripts/batch_analysis.py` | Batch analysis and high-throughput processing | See below |

### Script Examples

#### Gene Lookup

```bash
# Activate environment
mamba activate ./env

# Look up gene by symbol
python scripts/gene_lookup.py \
  --gene BRCA1 \
  --expand \
  --output results/brca1_info.json

# Look up by Ensembl ID
python scripts/gene_lookup.py \
  --gene ENSG00000012048 \
  --expand \
  --output results/brca1_detailed.json

# Search for genes
python scripts/gene_lookup.py \
  --search BRCA \
  --limit 10 \
  --output results/brca_search.json
```

**Parameters:**
- `--gene`: Gene symbol or Ensembl ID (e.g., "BRCA1", "ENSG00000012048")
- `--search`: Search term for gene search (alternative to --gene)
- `--expand`: Include transcript and exon details
- `--output, -o`: Output file path (default: stdout)
- `--species`: Species name (default: homo_sapiens)

#### Sequence Retrieval

```bash
# Retrieve genomic sequence
python scripts/sequence_retrieval.py \
  --region "chr17:43044295-43125364" \
  --format fasta \
  --output results/brca1_sequence.fasta

# Translate DNA sequence
python scripts/sequence_retrieval.py \
  --translate ATGAAACGCTAA \
  --output results/protein.json

# Get gene sequence
python scripts/sequence_retrieval.py \
  --gene ENSG00000012048 \
  --format fasta \
  --output results/brca1_gene.fasta
```

**Parameters:**
- `--region`: Genomic region (e.g., "chr17:43044295-43125364")
- `--gene`: Gene ID or symbol for gene sequence
- `--translate`: DNA sequence to translate
- `--format`: Output format (json, fasta)
- `--output, -o`: Output file path (default: stdout)

#### Variant Annotation

```bash
# Annotate single variant
python scripts/variant_annotation.py \
  --analyze rs2234693 \
  --consequences \
  --output results/variant_analysis.json

# Analyze multiple variants
python scripts/variant_annotation.py \
  --variants "rs2234693,rs4773857,rs1801133" \
  --consequences \
  --output results/multi_variant.json
```

**Parameters:**
- `--analyze`: Single variant ID to analyze
- `--variants`: Comma-separated variant IDs
- `--consequences`: Include consequence predictions using VEP
- `--output, -o`: Output file path (default: stdout)

#### Batch Analysis

```bash
# Batch gene analysis from file
python scripts/batch_analysis.py \
  --genes examples/data/example_genes.txt \
  --comprehensive \
  --output results/batch_genes.json

# Batch analysis from gene list
python scripts/batch_analysis.py \
  --gene-list "BRCA1,BRCA2,TP53,EGFR" \
  --comprehensive \
  --output results/batch_list.json
```

**Parameters:**
- `--genes`: File with gene IDs (one per line)
- `--gene-list`: Comma-separated gene IDs
- `--comprehensive`: Include detailed analysis
- `--output, -o`: Output file path (default: stdout)
- `--max-workers`: Maximum parallel workers (default: 5)

---

## MCP Server Installation

### Option 1: Using fastmcp (Recommended)

```bash
# Install MCP server for Claude Code
fastmcp install claude-code src/server.py --name Ensembl-MCP-Server --with loguru --with requests
```

### Option 2: Manual Installation for Claude Code

```bash
# Add MCP server to Claude Code
claude mcp add Ensembl-MCP-Server -- $(pwd)/env/bin/python $(pwd)/src/server.py

# Verify installation
claude mcp list
```

### Option 3: Configure via project `.mcp.json`

Claude Code does not read `mcpServers` from `~/.claude/settings.json`. Add the
entry to `.mcp.json` at the repository root (replace `<PROJECT_ROOT>` with the
absolute path of this repository), then approve the server once in Claude Code:

```json
{
  "mcpServers": {
    "Ensembl-MCP-Server": {
      "command": "<PROJECT_ROOT>/env/bin/python",
      "args": ["<PROJECT_ROOT>/src/server.py"]
    }
  }
}
```

---

## Using with Claude Code

After installing the MCP server, you can use it directly in Claude Code.

### Quick Start

```bash
# Start Claude Code
claude
```

### Example Prompts

#### Tool Discovery
```
What tools are available from Ensembl-MCP-Server?
```

#### Gene Lookup
```
Use lookup_gene with gene_id "BRCA1" and expand True
```

#### Sequence Retrieval
```
Use retrieve_sequence with region "chr17:43044295-43125364" and format_type "fasta"
```

#### Variant Analysis
```
Use annotate_variant with variant_id "rs2234693" and consequences True
```

#### Batch Processing
```
Use analyze_batch with gene_list "BRCA1,BRCA2,TP53" and comprehensive True
```

#### Long-Running Tasks (Submit API)
```
Submit batch analysis for @examples/data/example_genes.txt and check the job status
```

#### Working with Files
```
Process genes from @examples/data/example_genes.txt using batch analysis
```

### Using @ References

In Claude Code, use `@` to reference files and directories:

| Reference | Description |
|-----------|-------------|
| `@examples/data/example_genes.txt` | Reference gene list file |
| `@examples/data/genomic_regions.txt` | Reference regions file |
| `@configs/default_config.json` | Reference config file |
| `@results/` | Reference output directory |

---

## Using with Gemini CLI

### Configuration

Add to `~/.gemini/settings.json` (replace `<PROJECT_ROOT>` with the absolute path of this repository):

```json
{
  "mcpServers": {
    "Ensembl-MCP-Server": {
      "command": "<PROJECT_ROOT>/env/bin/python",
      "args": ["<PROJECT_ROOT>/src/server.py"]
    }
  }
}
```

### Example Prompts

```bash
# Start Gemini CLI
gemini

# Example prompts (same as Claude Code)
> What tools are available?
> Use lookup_gene with gene_id "BRCA1" and expand True
> Process examples/data/example_genes.txt with batch analysis
```

---

## Available Tools

### Quick Operations (Sync API)

These tools return results immediately (< 5 minutes):

| Tool | Description | Runtime | Parameters |
|------|-------------|---------|------------|
| `lookup_gene` | Gene information lookup/search | ~2-5 sec | `gene_id`, `search_term`, `species`, `expand`, `limit` |
| `retrieve_sequence` | DNA sequence retrieval/translation | ~5-30 sec | `region`, `gene_id`, `dna_sequence`, `format_type` |
| `annotate_variant` | Variant annotation and effects | ~5-30 sec | `variant_id`, `variant_list`, `consequences` |
| `analyze_batch` | Small-scale batch analysis | ~1-5 min | `gene_list`, `comprehensive`, `max_workers` |

### Long-Running Tasks (Submit API)

These tools return a job_id for tracking (> 5 minutes):

| Tool | Description | Runtime | Parameters |
|------|-------------|---------|------------|
| `submit_batch_analysis` | Large-scale batch analysis | >5 min | `genes`, `comprehensive`, `job_name`, `output_dir` |

### Job Management Tools

| Tool | Description |
|------|-------------|
| `get_job_status` | Check job progress |
| `get_job_result` | Get results when completed |
| `get_job_log` | View execution logs |
| `cancel_job` | Cancel running job |
| `list_jobs` | List all jobs |

---

## Examples

### Example 1: Gene Investigation Workflow

**Goal:** Investigate BRCA1 gene and retrieve its sequence

**Using Script:**
```bash
# Look up gene information
python scripts/gene_lookup.py \
  --gene BRCA1 \
  --expand \
  --output results/brca1_info.json

# Retrieve gene sequence
python scripts/sequence_retrieval.py \
  --gene ENSG00000012048 \
  --format fasta \
  --output results/brca1_sequence.fasta
```

**Using MCP (in Claude Code):**
```
1. Use lookup_gene with gene_id "BRCA1" and expand True
2. Use retrieve_sequence with gene_id "ENSG00000012048" and format_type "fasta"
```

**Expected Output:**
- Gene information with biotype, location, and transcript details
- FASTA formatted genomic sequence

### Example 2: Variant Analysis Workflow

**Goal:** Analyze clinical significance of variants

**Using Script:**
```bash
python scripts/variant_annotation.py \
  --analyze rs2234693 \
  --consequences \
  --output results/variant_analysis.json
```

**Using MCP (in Claude Code):**
```
Use annotate_variant with variant_id "rs2234693" and consequences True
```

**Expected Output:**
- Variant location and allele information
- Predicted consequences and clinical annotations

### Example 3: Batch Processing

**Goal:** Process multiple genes at once

**Using Script:**
```bash
python scripts/batch_analysis.py \
  --genes examples/data/example_genes.txt \
  --comprehensive \
  --output results/batch_analysis.json
```

**Using MCP (in Claude Code):**
```
Submit batch analysis for @examples/data/example_genes.txt with comprehensive True
```

**Expected Output:**
- Analysis results for 20 genes
- Success/failure statistics
- Comprehensive metadata for each gene

---

## Demo Data

The `examples/data/` directory contains sample data for testing:

| File | Description | Use With |
|------|-------------|----------|
| `example_genes.txt` | 20 human genes including BRCA1, BRCA2, TP53 | Gene lookup, batch analysis |
| `example_variants.txt` | 16 clinically relevant variants (rs numbers) | Variant annotation |
| `genomic_regions.txt` | 9 genomic regions including BRCA1/BRCA2 loci | Sequence retrieval |
| `sample_genes.txt` | Alternative gene list for testing | Batch processing |

### Sample Gene List (example_genes.txt)
```
BRCA1
BRCA2
TP53
EGFR
MYC
KRAS
PIK3CA
...
```

### Sample Variants (example_variants.txt)
```
rs2234693
rs4773857
rs1801133
rs1042522
...
```

---

## Configuration Files

The `configs/` directory contains configuration templates:

| Config | Description | Parameters |
|--------|-------------|------------|
| `gene_lookup_config.json` | Gene lookup API settings | `base_url`, `timeout`, `species` |
| `sequence_retrieval_config.json` | Sequence retrieval settings | `default_format`, `genetic_code` |
| `variant_annotation_config.json` | Variant analysis parameters | `consequence_filters`, `vep_settings` |
| `batch_analysis_config.json` | Batch processing limits | `max_workers`, `rate_limits` |
| `default_config.json` | Shared default values | `api_settings`, `general_defaults` |

### Config Example

```json
{
  "api": {
    "base_url": "https://rest.ensembl.org",
    "timeout": 30,
    "user_agent": "Ensembl-MCP-Client/1.0.0"
  },
  "defaults": {
    "species": "homo_sapiens",
    "format": "json"
  },
  "limits": {
    "max_workers": 5,
    "rate_limit": 15
  }
}
```

---

## Troubleshooting

### Environment Issues

**Problem:** Environment not found
```bash
# Recreate environment
mamba create -p ./env python=3.10 -y
mamba activate ./env
pip install fastmcp loguru requests
```

**Problem:** Import errors
```bash
# Verify installation
python -c "from src.server import mcp"
python -c "import requests, fastmcp, loguru"
```

### MCP Issues

**Problem:** Server not found in Claude Code
```bash
# Check MCP registration
claude mcp list

# Re-add if needed
claude mcp remove Ensembl-MCP-Server
claude mcp add Ensembl-MCP-Server -- $(pwd)/env/bin/python $(pwd)/src/server.py
```

**Problem:** Tools not working
```bash
# Test server directly
python -c "
import asyncio
from src.server import mcp
print([t.name for t in asyncio.run(mcp.list_tools())])
"
```

### API Issues

**Problem:** Ensembl API errors
- Check internet connection
- Verify gene IDs/symbols are valid
- API may be temporarily unavailable

**Problem:** Gene symbol not found
```
# Use gene search first
Use lookup_gene with search_term "BRCA" to find valid IDs
```

### Job Issues

**Problem:** Job stuck in pending
```bash
# Check job directory
ls -la jobs/

# View job log
cat jobs/<job_id>/job.log
```

**Problem:** Job failed
```
Use get_job_log with job_id "<job_id>" and tail 100 to see error details
```

### Script Issues

**Problem:** Script fails to run
```bash
# Check if file exists
ls -la scripts/gene_lookup.py

# Verify Python path
which python

# Test with minimal command
python scripts/gene_lookup.py --help
```

---

## Development

### Running Tests

```bash
# Activate environment
mamba activate ./env

# Test individual scripts
python scripts/gene_lookup.py --gene BRCA1 --verbose
python scripts/sequence_retrieval.py --translate ATGAAACGCTAA --verbose

# Test MCP server
python src/server.py &
# Server should start without errors
```

### Starting Dev Server

```bash
# Run MCP server in dev mode
fastmcp dev inspector src/server.py
```

### Adding New Tools

1. Create script in `scripts/`
2. Add configuration in `configs/`
3. Add MCP tool wrapper in `src/server.py`
4. Update this README

---

## Performance Notes

### Ensembl REST API Limits
- Rate limited to ~15 requests/second
- Batch endpoints preferred for multiple items
- Automatic retry with exponential backoff
- Request delays to respect API limits

### Memory Usage
- Batch jobs process items in chunks
- Streaming for large sequences
- Job results cached on disk
- Automatic cleanup of old job data

### Response Times
- Gene lookup: ~2-5 seconds
- Sequence retrieval: ~5-30 seconds
- Variant annotation: ~5-30 seconds
- Batch analysis (25 genes): ~30-45 seconds

---

## License

This project is based on genomics research tools and Ensembl data access. Please respect Ensembl's terms of service and rate limits.

## Credits

- **Ensembl REST API**: [https://rest.ensembl.org](https://rest.ensembl.org)
- **FastMCP Framework**: For MCP server implementation
- **Original Scripts**: Based on Ensembl API examples and use cases

---

**Last Updated**: 2024-12-24
**Version**: 1.0.0
**Tested With**: Claude Code, Gemini CLI, Python 3.10+
