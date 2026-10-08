"""MCP Server for Ensembl-MCP-Server

Provides both synchronous and asynchronous (submit) APIs for Ensembl genomics tools.
"""

from fastmcp import FastMCP
from pathlib import Path
from typing import Optional, List, Union
import sys
from loguru import logger

# Setup paths
SCRIPT_DIR = Path(__file__).parent.resolve()
MCP_ROOT = SCRIPT_DIR.parent
SCRIPTS_DIR = MCP_ROOT / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(SCRIPTS_DIR))

from jobs.manager import job_manager

# Create MCP server
mcp = FastMCP("Ensembl-MCP-Server")

# ==============================================================================
# Job Management Tools (for async operations)
# ==============================================================================

@mcp.tool()
def get_job_status(job_id: str) -> dict:
    """
    Get the status of a submitted job.

    Args:
        job_id: The job ID returned from a submit_* function

    Returns:
        Dictionary with job status, timestamps, and any errors
    """
    return job_manager.get_job_status(job_id)

@mcp.tool()
def get_job_result(job_id: str) -> dict:
    """
    Get the results of a completed job.

    Args:
        job_id: The job ID of a completed job

    Returns:
        Dictionary with the job results or error if not completed
    """
    return job_manager.get_job_result(job_id)

@mcp.tool()
def get_job_log(job_id: str, tail: int = 50) -> dict:
    """
    Get log output from a running or completed job.

    Args:
        job_id: The job ID to get logs for
        tail: Number of lines from end (default: 50, use 0 for all)

    Returns:
        Dictionary with log lines and total line count
    """
    return job_manager.get_job_log(job_id, tail)

@mcp.tool()
def cancel_job(job_id: str) -> dict:
    """
    Cancel a running job.

    Args:
        job_id: The job ID to cancel

    Returns:
        Success or error message
    """
    return job_manager.cancel_job(job_id)

@mcp.tool()
def list_jobs(status: Optional[str] = None) -> dict:
    """
    List all submitted jobs.

    Args:
        status: Filter by status (pending, running, completed, failed, cancelled)

    Returns:
        List of jobs with their status
    """
    return job_manager.list_jobs(status)

# ==============================================================================
# Gene Lookup Tools
# ==============================================================================

@mcp.tool()
def lookup_gene(
    gene_id: Optional[str] = None,
    search_term: Optional[str] = None,
    species: str = "homo_sapiens",
    expand: bool = False,
    format_type: str = "json",
    limit: int = 25,
    output_file: Optional[str] = None
) -> dict:
    """
    Look up gene information or search genes from Ensembl REST API.

    Fast operation suitable for single gene lookups (~2-5 seconds).

    Args:
        gene_id: Ensembl gene ID or gene symbol (e.g., "BRCA1", "ENSG00000012048")
        search_term: Search term for gene search (alternative to gene_id)
        species: Species name (default: homo_sapiens)
        expand: Include transcript and exon details (default: False)
        format_type: Output format; the Ensembl lookup endpoint only supports "json"
        limit: Maximum search results (1-200)
        output_file: Optional path to save results

    Returns:
        Dictionary with gene information, metadata, and output_file path

    Example:
        Use lookup_gene with gene_id "BRCA1" and expand True
    """
    from gene_lookup import run_gene_lookup

    try:
        result = run_gene_lookup(
            gene_id=gene_id,
            search_term=search_term,
            species=species,
            expand=expand,
            output_file=output_file,
            format_type=format_type,
            limit=limit
        )
        return {"status": "success", **result}
    except ValueError as e:
        return {"status": "error", "error": f"Invalid input: {str(e)}"}
    except RuntimeError as e:
        return {"status": "error", "error": f"API error: {str(e)}"}
    except Exception as e:
        logger.error(f"Gene lookup failed: {e}")
        return {"status": "error", "error": str(e)}

# ==============================================================================
# Sequence Retrieval Tools
# ==============================================================================

@mcp.tool()
def retrieve_sequence(
    region: Optional[str] = None,
    gene_id: Optional[str] = None,
    transcript_id: Optional[str] = None,
    dna_sequence: Optional[str] = None,
    batch_file: Optional[str] = None,
    species: str = "homo_sapiens",
    format_type: str = "fasta",
    mask: Optional[str] = None,
    multiple_sequences: bool = False,
    genetic_code: int = 1,
    output_file: Optional[str] = None
) -> dict:
    """
    Retrieve DNA sequences or translate sequences using Ensembl REST API.

    Fast operation suitable for single sequence retrieval (~5-30 seconds).

    Args:
        region: Genomic region (e.g., "chr17:43044295-43125364")
        gene_id: Gene ID or symbol for gene sequence
        transcript_id: Transcript ID for CDS sequence
        dna_sequence: DNA sequence to translate (e.g., "ATGAAACGCTAA")
        batch_file: File with list of regions (one per line)
        species: Species name (default: homo_sapiens)
        format_type: Output format (json, fasta)
        mask: Repeat masking type (hard, soft)
        multiple_sequences: Return multiple sequences if applicable
        genetic_code: Genetic code table for translation
        output_file: Optional path to save results

    Returns:
        Dictionary with sequence data, metadata, and output_file path

    Example:
        Use retrieve_sequence with region "chr17:43044295-43125364" and format_type "fasta"
    """
    from sequence_retrieval import run_sequence_retrieval

    try:
        result = run_sequence_retrieval(
            region=region,
            gene_id=gene_id,
            transcript_id=transcript_id,
            dna_sequence=dna_sequence,
            batch_file=batch_file,
            species=species,
            format_type=format_type,
            mask=mask,
            multiple_sequences=multiple_sequences,
            genetic_code=genetic_code,
            output_file=output_file
        )
        return {"status": "success", **result}
    except ValueError as e:
        return {"status": "error", "error": f"Invalid input: {str(e)}"}
    except RuntimeError as e:
        return {"status": "error", "error": f"API error: {str(e)}"}
    except Exception as e:
        logger.error(f"Sequence retrieval failed: {e}")
        return {"status": "error", "error": str(e)}

# ==============================================================================
# Variant Annotation Tools
# ==============================================================================

@mcp.tool()
def annotate_variant(
    variant_id: Optional[str] = None,
    variant_list: Optional[str] = None,
    region: Optional[str] = None,
    species: str = "homo_sapiens",
    consequences: bool = False,
    consequence_filter: Optional[List[str]] = None,
    output_file: Optional[str] = None
) -> dict:
    """
    Annotate genetic variants and predict their effects.

    Fast operation suitable for single or small sets of variants (~5-30 seconds).

    Args:
        variant_id: Single variant ID to analyze (e.g., "rs2234693")
        variant_list: Comma-separated variant IDs (e.g., "rs2234693,rs4773857")
        region: Genomic region (chr:start-end) to find variants in
        species: Species name (default: homo_sapiens)
        consequences: Predict consequences using VEP
        consequence_filter: Filter by specific consequence types
        output_file: Optional path to save results

    Returns:
        Dictionary with variant annotations, effects, and metadata

    Example:
        Use annotate_variant with variant_id "rs2234693" and consequences True
    """
    from variant_annotation import run_variant_annotation

    try:
        # Parse variant_list into a list if provided
        variant_list_parsed = None
        if variant_list:
            variant_list_parsed = [v.strip() for v in variant_list.split(',')]

        result = run_variant_annotation(
            variant_id=variant_id,
            variant_list=variant_list_parsed,
            region=region,
            species=species,
            consequences=consequences,
            consequence_filter=consequence_filter,
            output_file=output_file
        )
        return {"status": "success", **result}
    except ValueError as e:
        return {"status": "error", "error": f"Invalid input: {str(e)}"}
    except RuntimeError as e:
        return {"status": "error", "error": f"API error: {str(e)}"}
    except Exception as e:
        logger.error(f"Variant annotation failed: {e}")
        return {"status": "error", "error": str(e)}

# ==============================================================================
# Batch Analysis Tools (Both Sync and Submit)
# ==============================================================================

@mcp.tool()
def analyze_batch(
    genes: Optional[str] = None,
    regions: Optional[str] = None,
    variants: Optional[str] = None,
    gene_list: Optional[str] = None,
    species: str = "homo_sapiens",
    format_type: str = "json",
    max_workers: int = 5,
    include_sequences: bool = False,
    comprehensive: bool = False,
    output_file: Optional[str] = None
) -> dict:
    """
    Run batch analysis on multiple genes, regions, or variants.

    Fast operation suitable for small to medium datasets (~1-5 minutes).
    For larger datasets, use submit_batch_analysis.

    Args:
        genes: File path with gene IDs (one per line)
        regions: File path with genomic regions (one per line)
        variants: File path with variant IDs (one per line)
        gene_list: Comma-separated gene IDs (alternative to genes file)
        species: Species name (default: homo_sapiens)
        format_type: Output format (json, fasta)
        max_workers: Maximum parallel workers
        include_sequences: Fetch sequences (with regions)
        comprehensive: Comprehensive analysis (genes + sequences + homologs)
        output_file: Optional path to save results

    Returns:
        Dictionary with batch analysis results, statistics, and metadata

    Example:
        Use analyze_batch with gene_list "BRCA1,BRCA2,TP53" and comprehensive True
    """
    from batch_analysis import run_batch_analysis

    try:
        # Handle gene_list parameter (convert to genes)
        genes_input = genes or gene_list

        result = run_batch_analysis(
            genes=genes_input,
            regions=regions,
            variants=variants,
            species=species,
            format_type=format_type,
            max_workers=max_workers,
            include_sequences=include_sequences,
            comprehensive=comprehensive,
            output_file=output_file
        )
        return {"status": "success", **result}
    except ValueError as e:
        return {"status": "error", "error": f"Invalid input: {str(e)}"}
    except RuntimeError as e:
        return {"status": "error", "error": f"API error: {str(e)}"}
    except Exception as e:
        logger.error(f"Batch analysis failed: {e}")
        return {"status": "error", "error": str(e)}

# ==============================================================================
# Submit Tools (for long-running operations)
# ==============================================================================

@mcp.tool()
def submit_batch_analysis(
    genes: Optional[str] = None,
    regions: Optional[str] = None,
    variants: Optional[str] = None,
    gene_list: Optional[str] = None,
    species: str = "homo_sapiens",
    format_type: str = "json",
    max_workers: int = 5,
    include_sequences: bool = False,
    comprehensive: bool = False,
    output_dir: Optional[str] = None,
    job_name: Optional[str] = None
) -> dict:
    """
    Submit batch analysis for background processing.

    Use this for large datasets that may take more than 5 minutes.
    Returns a job_id for tracking progress.

    Args:
        genes: File path with gene IDs (one per line)
        regions: File path with genomic regions (one per line)
        variants: File path with variant IDs (one per line)
        gene_list: Comma-separated gene IDs (alternative to genes file)
        species: Species name (default: homo_sapiens)
        format_type: Output format (json, fasta)
        max_workers: Maximum parallel workers
        include_sequences: Fetch sequences (with regions)
        comprehensive: Comprehensive analysis (genes + sequences + homologs)
        output_dir: Directory to save outputs
        job_name: Optional name for the job (for easier tracking)

    Returns:
        Dictionary with job_id for tracking. Use:
        - get_job_status(job_id) to check progress
        - get_job_result(job_id) to get results when completed
        - get_job_log(job_id) to see execution logs

    Example:
        Submit batch analysis for genes file "large_gene_list.txt" with comprehensive analysis
    """
    script_path = str(SCRIPTS_DIR / "batch_analysis.py")

    # gene_list is a comma-separated string (batch_analysis.py --gene-list),
    # while genes is a FILE path (batch_analysis.py --genes). They are NOT
    # interchangeable: passing a comma list to --genes fails file validation.
    if gene_list:
        operation = "gene-list"
        data_input = gene_list
    elif genes:
        operation = "genes"
        data_input = genes
    elif regions:
        operation = "regions"
        data_input = regions
    elif variants:
        operation = "variants"
        data_input = variants
    else:
        return {"status": "error", "error": "Must specify genes, regions, or variants"}

    args = {
        operation: data_input,
        "species": species,
        "format": format_type,
        "max_workers": max_workers
    }

    if include_sequences:
        args["sequences"] = True
    if comprehensive:
        args["comprehensive"] = True
    if output_dir:
        args["output_dir"] = output_dir

    return job_manager.submit_job(
        script_path=script_path,
        args=args,
        job_name=job_name or f"batch_{operation}"
    )

# ==============================================================================
# Entry Point
# ==============================================================================

if __name__ == "__main__":
    mcp.run()