# Ensembl MCP

**Gene lookup, sequence retrieval, and variant annotation from the Ensembl REST API via Docker**

An MCP (Model Context Protocol) server that gives access to Ensembl genomics data through the public [Ensembl REST API](https://rest.ensembl.org), with quick lookups plus background jobs for high-throughput analyses:
- Look up gene information by Ensembl ID or search genes
- Retrieve genomic DNA sequences and translate sequences
- Annotate genetic variants and predict their consequences
- Run batch analyses over multiple genes, regions, or variants
- Submit large batch analyses as background jobs with full job tracking

## Quick Start with Docker

### Approach 1: Pull Pre-built Image from GitHub
```bash
docker pull ghcr.io/macromnex/ensembl_mcp:latest
claude mcp add ensembl -- docker run -i --rm --user `id -u`:`id -g` -v `pwd`:`pwd` ghcr.io/macromnex/ensembl_mcp:latest
```

### Approach 2: Build Docker Image Locally
```bash
git clone https://github.com/MacromNex/ensembl_mcp.git
cd ensembl_mcp
docker build -t ensembl_mcp:latest .
claude mcp add ensembl -- docker run -i --rm --user `id -u`:`id -g` -v `pwd`:`pwd` ensembl_mcp:latest
```

**Note:** Run from your project directory; `` `pwd` `` is mounted so the server can read your inputs and write outputs.
Use absolute paths under that directory for input and output files.
API-only image; requires network access to rest.ensembl.org.

**Requirements:**
- Docker
- Outbound network access to rest.ensembl.org
- Claude Code installed
- Git (for Approach 2, to clone the repository)

**About the Docker Flags:**
- `-i` — Interactive mode for Claude Code
- `--rm` — Automatically remove container after exit
- `` --user `id -u`:`id -g` `` — Runs the container as your current user, so output files are owned by you (not root)
- `-v` — Mounts your project directory so the container can access your data

---

## Verify Installation

After adding the MCP server, you can verify it's working:

```bash
# List registered MCP servers
claude mcp list

# You should see 'ensembl' in the output
```

In Claude Code, you can now use all 10 Ensembl tools:
- `lookup_gene` — Look up gene information or search genes from Ensembl REST API
- `retrieve_sequence` — Retrieve DNA sequences or translate sequences using Ensembl REST API
- `annotate_variant` — Annotate genetic variants and predict their effects
- `analyze_batch` — Run batch analysis on multiple genes, regions, or variants
- `submit_batch_analysis` — Submit batch analysis for background processing
- `get_job_status` — Get the status of a submitted job
- `get_job_result` — Get the results of a completed job
- `get_job_log` — Get log output from a running or completed job
- `cancel_job` — Cancel a running job
- `list_jobs` — List all submitted jobs

---

## Next Steps

- **Detailed documentation**: See [detail.md](detail.md) for comprehensive guides on:
  - Local conda environment setup (alternative to Docker)
  - Standalone scripts (gene lookup, sequence retrieval, variant annotation, batch analysis)
  - MCP server installation options and Gemini CLI configuration
  - Available tools with parameters and runtimes
  - Example workflows, demo data, and configuration files
  - Troubleshooting, development, and Ensembl REST API performance notes

---

## Usage Examples

Once registered, you can use the Ensembl tools directly in Claude Code. Here are some common workflows:

### Example 1: Gene Lookup by Ensembl ID

```
Use lookup_gene to look up the human gene ENSG00000012048 (BRCA1) and tell me its chromosome, start and end coordinates, and genome assembly.
```

### Example 2: Detailed Gene Record Saved to File

```
Look up ENSG00000141510 (TP53) with lookup_gene using expand=true, save the full record to /path/to/results/tp53.json, and list its transcripts.
```

### Example 3: Background Batch Analysis

```
I have a list of Ensembl gene IDs in /path/to/gene_ids.txt (one per line). Can you submit them for batch analysis using submit_batch_analysis with output_dir /path/to/results/batch/, track the job with get_job_status, and summarize the results when it completes?
```

---

## Troubleshooting

**Docker not found?**
```bash
docker --version  # Install Docker if missing
```

**Claude Code not found?**
```bash
# Install Claude Code
npm install -g @anthropic-ai/claude-code
```

**`lookup_gene` returns "API error: 400 - ID BRCA1 not found"?**
- Pass Ensembl IDs (e.g. `ENSG00000012048`), not gene symbols, as `gene_id`. The lookup uses Ensembl's ID endpoint.

**Batch job results disappear after the session?**
- Batch outputs are written inside the container unless `output_dir` is under your mounted project directory.

**Requests fail or are slow?**
- The container needs network access to rest.ensembl.org, which is rate-limited (about 15 requests per second). Retry after a short wait.

---

## License

Based on [Ensembl-MCP-Server](https://github.com/ensembl/ensembl-mcp-server) by Augmented Nature — licensed for personal, non-commercial use only (see `repo/Ensembl-MCP-Server/LICENSE`). Data access is subject to Ensembl's terms of service and rate limits.
