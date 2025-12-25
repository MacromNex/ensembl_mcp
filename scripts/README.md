# MCP Scripts

Clean, self-contained scripts extracted from use cases for MCP tool wrapping.

## Design Principles

1. **Minimal Dependencies**: Only essential packages imported (requests, json, pathlib, typing)
2. **Self-Contained**: Functions inlined where possible to reduce repo dependencies
3. **Configurable**: Parameters in config files, not hardcoded
4. **MCP-Ready**: Each script has a main function ready for MCP wrapping

## Scripts

| Script | Description | Repo Dependent | Config |
|--------|-------------|----------------|--------|
| `gene_lookup.py` | Look up gene information | No | `configs/gene_lookup_config.json` |
| `sequence_retrieval.py` | Retrieve DNA sequences and translate | No | `configs/sequence_retrieval_config.json` |
| `batch_analysis.py` | Batch analysis of genes/regions | No | `configs/batch_analysis_config.json` |
| `variant_annotation.py` | Variant annotation and effect prediction | No | `configs/variant_annotation_config.json` |

## Usage

```bash
# Activate environment
mamba activate ./env  # or: conda activate ./env

# Gene lookup
python scripts/gene_lookup.py --gene BRCA1 --output results/brca1.json

# Sequence retrieval
python scripts/sequence_retrieval.py --region "chr17:43044295-43125364" --output results/brca1_seq.fasta

# DNA translation
python scripts/sequence_retrieval.py --translate ATGAAACGCTAA --output results/translation.json

# Batch analysis
python scripts/batch_analysis.py --gene-list BRCA1,BRCA2,TP53 --output results/batch.json

# Variant annotation
python scripts/variant_annotation.py --analyze rs2234693 --output results/variant.json

# With custom config
python scripts/gene_lookup.py --gene BRCA1 --config configs/gene_lookup_config.json --output results/gene.json
```

## Configuration

Each script can use custom configuration files:

```json
{
  "api": {
    "base_url": "https://rest.ensembl.org",
    "timeout": 30
  },
  "defaults": {
    "species": "homo_sapiens",
    "format": "json"
  }
}
```

## Shared Library

Common functions are in `scripts/lib/`:
- `io.py`: File loading/saving (JSON, FASTA, text)
- `utils.py`: General utilities (validation, HTTP helpers, parsing)

## Testing

All scripts have been tested with example data:

```bash
# Test gene lookup
python scripts/gene_lookup.py --gene ENSG00000012048 --verbose

# Test sequence translation
python scripts/sequence_retrieval.py --translate ATGAAACGCTAA --verbose

# Test batch analysis
python scripts/batch_analysis.py --gene-list ENSG00000012048,ENSG00000139618 --verbose
```

## For MCP Wrapping (Step 6)

Each script exports a main function that can be wrapped:

```python
# Example MCP wrapper
from scripts.gene_lookup import run_gene_lookup

@mcp.tool()
def lookup_gene(gene_id: str, species: str = "homo_sapiens", output_file: str = None):
    """Look up gene information from Ensembl."""
    return run_gene_lookup(
        gene_id=gene_id,
        species=species,
        output_file=output_file
    )
```

## Main Functions

Each script provides a main function for MCP integration:

- `gene_lookup.py`: `run_gene_lookup(gene_id, search_term, species, ...)`
- `sequence_retrieval.py`: `run_sequence_retrieval(region, gene_id, dna_sequence, ...)`
- `batch_analysis.py`: `run_batch_analysis(genes, regions, variants, ...)`
- `variant_annotation.py`: `run_variant_annotation(variant_id, variant_list, region, ...)`

## Dependencies Summary

All scripts use only standard library plus:
- `requests`: For HTTP API calls
- No repo dependencies
- Self-contained implementation

## Error Handling

All scripts provide consistent error handling:
- Network errors: `RuntimeError`
- Validation errors: `ValueError`
- File errors: `FileNotFoundError`
- Return structured results with metadata