# Ensembl MCP Examples

This directory contains standalone Python scripts that demonstrate how to interact with Ensembl's genomic databases for common bioinformatics use cases.

## Quick Start

All examples can be run using:
```bash
mamba run -p ./env python examples/script_name.py [arguments]
```

## Environment Setup

1. Ensure the environment is properly set up:
```bash
mamba install -p ./env requests -y
```

## Verified Examples

These examples have been tested and verified to work:

### 1. Gene Lookup and Information Retrieval
**File**: `use_case_1_gene_lookup.py`
**Purpose**: Look up gene information by Ensembl gene ID
**Status**: ✅ Working

```bash
# Look up BRCA1 gene by Ensembl ID (WORKING)
mamba run -p ./env python examples/use_case_1_gene_lookup.py --gene ENSG00000012048 --verbose

# Save gene information to JSON file
mamba run -p ./env python examples/use_case_1_gene_lookup.py --gene ENSG00000012048 --output brca1_info.json

# Get gene with transcript details
mamba run -p ./env python examples/use_case_1_gene_lookup.py --gene ENSG00000012048 --expand
```

**Note**: Symbol lookup works too — `--gene BRCA1` resolves via Ensembl `/lookup/symbol` (or pass an Ensembl ID like `ENSG00000012048`).

### 2. Genomic Sequence Retrieval and Translation
**File**: `use_case_2_sequence_retrieval.py`
**Purpose**: Retrieve DNA sequences from genomic coordinates and translate sequences
**Status**: ✅ Working

```bash
# Get sequence for BRCA1 genomic region (WORKING)
mamba run -p ./env python examples/use_case_2_sequence_retrieval.py --region "chr17:43044295-43125364" --output brca1_region.fasta

# Translate DNA to protein (WORKING)
mamba run -p ./env python examples/use_case_2_sequence_retrieval.py --translate ATGAAACGCTAA --output translation.json

# Get sequence in different formats
mamba run -p ./env python examples/use_case_2_sequence_retrieval.py --region "chr17:43044295-43125364" --format json
```

### 3. Comparative Genomics and Phylogenetics
**File**: `use_case_3_comparative_genomics.py`
**Purpose**: Find orthologs/paralogs, generate phylogenetic trees
**Status**: ✅ Working

```bash
# Find orthologues of BRCA1 (WORKING)
mamba run -p ./env python examples/use_case_3_comparative_genomics.py --gene ENSG00000012048 --homologs orthologues --output homologs.json

# Get the gene tree for BRCA1 (WORKING)
mamba run -p ./env python examples/use_case_3_comparative_genomics.py --gene ENSG00000012048 --tree --output tree.json
```

**Note**: Homology uses `/homology/id/:species/:id` and gene trees use
`/genetree/member/id/:species/:id`. (Earlier "API issues" were caused by those
URLs missing the species segment.)

### 4. Variant Annotation and Effect Prediction
**File**: `use_case_4_variant_annotation.py`
**Purpose**: Retrieve and analyze genetic variants
**Status**: ✅ Working

```bash
# Analyze single variant in detail (WORKING)
mamba run -p ./env python examples/use_case_4_variant_annotation.py --analyze rs2234693 --output variant_analysis.json

# Another working variant example
mamba run -p ./env python examples/use_case_4_variant_annotation.py --analyze rs4773857 --output rs4773857_analysis.json

# Region-based variant lookup (WORKING)
mamba run -p ./env python examples/use_case_4_variant_annotation.py --region "chr17:43044295-43125364" --output region_variants.json
```

**Note**: Both single-variant and region-based lookups work (regions use Ensembl `/overlap/region`).

### 5. Regulatory Feature Analysis
**File**: `use_case_5_regulatory_features.py`
**Purpose**: Analyze regulatory elements and transcription factor binding sites
**Status**: ✅ Working

```bash
# Regulatory landscape for the BRCA1 locus (WORKING)
mamba run -p ./env python examples/use_case_5_regulatory_features.py --region "chr17:43044295-43125364" --landscape --output regulatory_landscape.json

# Transcription-factor binding motifs only (WORKING)
mamba run -p ./env python examples/use_case_5_regulatory_features.py --region "chr17:43044295-43125364" --motifs --output motifs.json
```

**Note**: Regulatory elements and motifs are fetched from Ensembl `/overlap/region`
with `feature=regulatory` / `feature=motif`. (Earlier "API issues" were caused by
a non-existent `/regulatory/species/...` URL.)

### 6. Batch Analysis and High-Throughput Processing
**File**: `use_case_6_batch_analysis.py`
**Purpose**: High-throughput processing of multiple genes/regions/variants
**Status**: ✅ Working (with proper input data)

```bash
# Batch gene lookup with Ensembl IDs (WORKING)
# First create a file with only Ensembl gene IDs
grep "ENSG" examples/data/example_genes.txt > ensembl_ids_only.txt
mamba run -p ./env python examples/use_case_6_batch_analysis.py --genes ensembl_ids_only.txt --output batch_results.json

# Batch analysis with comprehensive output
mamba run -p ./env python examples/use_case_6_batch_analysis.py --genes ensembl_ids_only.txt --comprehensive --output comprehensive_analysis.json
```

**Note**: This example resolves only Ensembl gene IDs (`ENSG...`). Gene symbols are
reported as failed lookups (not a crash), and an all-symbol input exits non-zero;
for symbol resolution use `scripts/batch_analysis.py`.

## Troubleshooting

### Common Issues and Solutions

1. **Missing requests package**:
```bash
mamba install -p ./env requests -y
```

2. **Gene lookup failures**: Use Ensembl gene IDs (ENSG...) instead of gene symbols
3. **API endpoint errors**: Some Ensembl REST API endpoints may be temporarily unavailable
4. **Batch processing errors**: Filter input files to contain only valid Ensembl IDs

## Demo Data

### Gene Lists
- **`data/example_genes.txt`**: 20 important human genes including BRCA1, BRCA2, TP53, EGFR
- Contains both gene symbols and Ensembl IDs
- Covers various gene types: tumor suppressors, oncogenes, developmental genes

### Genomic Regions
- **`data/genomic_regions.txt`**: 9 well-characterized genomic regions
- Includes BRCA1/BRCA2 loci, TP53 region, EGFR locus
- Ranges from small test regions to large complex loci

### Variant IDs
- **`data/example_variants.txt`**: 16 clinically relevant variants
- Includes cancer-associated variants, pharmacogenomic markers
- Mix of common polymorphisms and pathogenic mutations

## Common Parameters

### Species Names
Most scripts support `--species` parameter:
- `homo_sapiens` (default)
- `mus_musculus` (mouse)
- `rattus_norvegicus` (rat)
- `danio_rerio` (zebrafish)
- `drosophila_melanogaster` (fruit fly)

### Output Formats
Scripts support various output formats:
- `json` (default): Structured data
- `fasta`: Sequence data
- `csv`: Tabular data (when applicable)
- Raw text for specific data types

### Input Types
- **Gene identifiers**: Ensembl IDs (ENSG...) or gene symbols (BRCA1)
- **Genomic regions**: Format `chr:start-end` (e.g., "chr17:43044295-43125364")
- **Variant IDs**: dbSNP IDs (rs numbers) or HGVS notation
- **Species names**: Ensembl species names (use underscores)

## Error Handling

All scripts include:
- **Rate limiting**: Respect Ensembl API limits (15 requests/second)
- **Timeout handling**: 30-second timeouts for API requests
- **Graceful error recovery**: Continue processing on individual failures
- **Detailed error messages**: Clear indication of what went wrong

## Performance Tips

1. **Batch operations**: Use batch scripts for multiple items
2. **Small regions**: Break large genomic regions into smaller chunks
3. **Rate limits**: Scripts automatically handle rate limiting
4. **Parallel processing**: Batch scripts use ThreadPoolExecutor for efficiency
5. **Output files**: Use `--output` to save large results to files

## Getting Help

Each script has detailed help available:
```bash
mamba run -p ./env python examples/use_case_1_gene_lookup.py --help
```

For verbose output and debugging, add the `--verbose` flag to any script.