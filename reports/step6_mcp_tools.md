# Step 6: MCP Tools Documentation

## Server Information
- **Server Name**: Ensembl-MCP-Server
- **Version**: 1.0.0
- **Created Date**: 2024-12-24
- **Server Path**: `src/server.py`
- **Dependencies**: fastmcp, loguru, requests

## Job Management Tools

The server includes comprehensive job management for asynchronous operations:

| Tool | Description | Parameters |
|------|-------------|------------|
| `get_job_status` | Check job progress and status | `job_id` (str) |
| `get_job_result` | Get completed job results | `job_id` (str) |
| `get_job_log` | View job execution logs | `job_id` (str), `tail` (int, default: 50) |
| `cancel_job` | Cancel running job | `job_id` (str) |
| `list_jobs` | List all jobs with optional filtering | `status` (str, optional) |

## Sync Tools (Fast Operations < 5 min)

These tools return results immediately and are suitable for quick operations:

| Tool | Description | Source Script | Est. Runtime |
|------|-------------|---------------|--------------|
| `lookup_gene` | Gene information lookup/search | `scripts/gene_lookup.py` | ~2-5 sec |
| `retrieve_sequence` | DNA sequence retrieval/translation | `scripts/sequence_retrieval.py` | ~5-30 sec |
| `annotate_variant` | Variant annotation and effect prediction | `scripts/variant_annotation.py` | ~5-30 sec |
| `analyze_batch` | Small-scale batch analysis | `scripts/batch_analysis.py` | ~1-5 min |

### Tool Details

#### lookup_gene
- **Description**: Look up gene information or search genes from Ensembl REST API
- **Source Script**: `scripts/gene_lookup.py`
- **Estimated Runtime**: ~2-5 seconds

**Parameters:**
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| gene_id | str | No | None | Ensembl gene ID or symbol (e.g., "BRCA1", "ENSG00000012048") |
| search_term | str | No | None | Search term for gene search (alternative to gene_id) |
| species | str | No | homo_sapiens | Species name |
| expand | bool | No | False | Include transcript and exon details |
| format_type | str | No | json | Output format; the Ensembl /lookup endpoint supports json only |
| limit | int | No | 25 | Maximum search results (1-200) |
| output_file | str | No | None | Optional path to save results |

**Example:**
```
Use lookup_gene with gene_id "ENSG00000012048" and expand True
```

**Returns:**
```json
{
  "status": "success",
  "result": {
    "id": "ENSG00000012048",
    "display_name": "BRCA1",
    "description": "BRCA1 DNA repair associated",
    "biotype": "protein_coding",
    "seq_region_name": "17",
    "start": 43044295,
    "end": 43125364
  },
  "output_file": null,
  "metadata": {
    "operation_type": "lookup",
    "species": "homo_sapiens",
    "format_type": "json"
  }
}
```

---

#### retrieve_sequence
- **Description**: Retrieve DNA sequences or translate sequences using Ensembl REST API
- **Source Script**: `scripts/sequence_retrieval.py`
- **Estimated Runtime**: ~5-30 seconds

**Parameters:**
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| region | str | No | None | Genomic region (e.g., "chr17:43044295-43125364") |
| gene_id | str | No | None | Gene ID or symbol for gene sequence |
| transcript_id | str | No | None | Transcript ID for CDS sequence |
| dna_sequence | str | No | None | DNA sequence to translate |
| species | str | No | homo_sapiens | Species name |
| format_type | str | No | fasta | Output format (json, fasta) |
| output_file | str | No | None | Optional path to save results |

**Example:**
```
Use retrieve_sequence with region "chr17:43044295-43045000" and format_type "fasta"
```

---

#### annotate_variant
- **Description**: Annotate genetic variants and predict their effects
- **Source Script**: `scripts/variant_annotation.py`
- **Estimated Runtime**: ~5-30 seconds

**Parameters:**
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| variant_id | str | No | None | Single variant ID (e.g., "rs2234693") |
| variant_list | str | No | None | Comma-separated variant IDs |
| region | str | No | None | Genomic region to find variants in |
| species | str | No | homo_sapiens | Species name |
| consequences | bool | No | False | Predict consequences using VEP |
| output_file | str | No | None | Optional path to save results |

**Example:**
```
Use annotate_variant with variant_id "rs2234693" and consequences True
```

---

#### analyze_batch
- **Description**: Run batch analysis on multiple genes, regions, or variants
- **Source Script**: `scripts/batch_analysis.py`
- **Estimated Runtime**: ~1-5 minutes

**Parameters:**
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| genes | str | No | None | File path with gene IDs (one per line) |
| gene_list | str | No | None | Comma-separated gene IDs |
| regions | str | No | None | File path with genomic regions |
| variants | str | No | None | File path with variant IDs |
| species | str | No | homo_sapiens | Species name |
| comprehensive | bool | No | False | Comprehensive analysis |
| output_file | str | No | None | Optional path to save results |

**Example:**
```
Use analyze_batch with gene_list "ENSG00000012048,ENSG00000141510,ENSG00000000419" and comprehensive True
```

---

## Submit Tools (Long Operations > 5 min)

These tools return a job_id for tracking long-running operations:

| Tool | Description | Source Script | Est. Runtime | Batch Support |
|------|-------------|---------------|--------------|---------------|
| `submit_batch_analysis` | Large-scale batch analysis | `scripts/batch_analysis.py` | >5 min | ✅ Yes |

### Tool Details

#### submit_batch_analysis
- **Description**: Submit batch analysis for background processing
- **Source Script**: `scripts/batch_analysis.py`
- **Estimated Runtime**: >5 minutes for large datasets
- **Supports Batch**: ✅ Yes

**Parameters:**
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| genes | str | No | None | File path with gene IDs |
| gene_list | str | No | None | Comma-separated gene IDs |
| species | str | No | homo_sapiens | Species name |
| comprehensive | bool | No | False | Comprehensive analysis |
| job_name | str | No | auto | Custom job name |
| output_dir | str | No | None | Directory to save outputs |

**Example:**
```
Submit batch analysis for genes file "examples/data/sample_genes.txt" with comprehensive True
```

**Returns:**
```json
{
  "status": "submitted",
  "job_id": "abc12345",
  "message": "Job submitted. Use get_job_status('abc12345') to check progress."
}
```

---

## Workflow Examples

### Quick Gene Analysis (Sync)
```
1. Use lookup_gene with gene_id "ENSG00000012048" and expand True
   → Returns: Gene details with transcripts immediately

2. Use retrieve_sequence with gene_id "ENSG00000012048" and format_type "fasta"
   → Returns: Gene sequence in FASTA format immediately
```

### Batch Analysis (Small - Sync)
```
Use analyze_batch with gene_list "ENSG00000012048,ENSG00000141510" and comprehensive True
→ Returns results for 2 genes immediately (< 1 minute)
```

### Large-scale Analysis (Submit API)
```
1. Submit: submit_batch_analysis with genes "examples/data/large_gene_list.txt"
   → Returns: {"job_id": "abc123", "status": "submitted"}

2. Check: get_job_status with job_id "abc123"
   → Returns: {"status": "running", "started_at": "2024-12-24T22:30:00"}

3. Monitor: get_job_log with job_id "abc123" and tail 10
   → Returns: Recent log lines showing progress

4. Result: get_job_result with job_id "abc123"
   → Returns: Full analysis results when completed
```

---

## Error Handling

All tools return structured error responses:

```json
{
  "status": "error",
  "error": "API error: 404 - Gene 'INVALID' not found for species 'homo_sapiens'"
}
```

Common error types:
- **Invalid input**: Missing required parameters or invalid values
- **API error**: Ensembl REST API errors (network, not found, etc.)
- **File not found**: Input files don't exist
- **Job not found**: Invalid job_id provided

---

## API Design Decisions

### Sync vs Submit Classification
- **Sync API**: Operations completing in <5 minutes
  - Gene lookups (single or search)
  - Sequence retrieval (single regions)
  - Variant annotation (small sets)
  - Small batch analysis (<50 items)

- **Submit API**: Operations taking >5 minutes
  - Large batch analysis (>50 items)
  - Comprehensive analysis with multiple data types
  - High-throughput processing

### Job Management Features
- **Persistent storage**: Jobs survive server restarts
- **Structured logging**: Detailed execution logs
- **Status tracking**: Real-time progress monitoring
- **Background execution**: Non-blocking job processing
- **Error recovery**: Graceful handling of failures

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

### Concurrent Processing
- ThreadPoolExecutor for parallel requests
- Configurable worker limits (default: 5)
- Rate limiting across all workers
- Progress tracking per job

---

## Testing Results

✅ **Job Manager**: Functional - job submission, tracking, and listing working
✅ **Sequence Retrieval**: Working - successfully retrieves genomic sequences
⚠️  **Gene Lookup**: Requires valid Ensembl IDs (gene symbols need search first)

### Example Valid Inputs
- Gene IDs: `ENSG00000012048` (BRCA1), `ENSG00000141510` (TP53)
- Regions: `chr17:43044295-43125364`, `1:1000000-1000100`
- Variants: `rs2234693`, `rs4773857`

---

## Files Created

1. **`src/server.py`**: Main MCP server with all tools
2. **`src/jobs/manager.py`**: Job management system
3. **`src/jobs/__init__.py`**: Job module initialization
4. **`src/tools/__init__.py`**: Tools module initialization
5. **`examples/data/sample_genes.txt`**: Sample input data
6. **`test_server.py`**: Server functionality tests

## Success Criteria ✅

- [x] MCP server created at `src/server.py`
- [x] Job manager implemented for async operations
- [x] Sync tools created for fast operations (<5 min)
- [x] Submit tools created for long-running operations (>5 min)
- [x] Batch processing support for applicable tools
- [x] Job management tools working (status, result, log, cancel, list)
- [x] All tools have clear descriptions for LLM use
- [x] Error handling returns structured responses
- [x] Server starts without errors: `mamba run -p ./env python src/server.py`