#!/usr/bin/env python3
"""
Script: batch_analysis.py
Description: Batch analysis and high-throughput processing using Ensembl REST API

Original Use Case: examples/use_case_6_batch_analysis.py
Dependencies Removed: None (already minimal)

Usage:
    python scripts/batch_analysis.py --genes gene_list.txt --output results/batch_genes.json

Example:
    python scripts/batch_analysis.py --gene-list BRCA1,BRCA2,TP53 --output results/genes.json
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
import json
import time
from pathlib import Path
from typing import Dict, Any, Optional, Union, List
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
DEFAULT_CONFIG = {
    "base_url": "https://rest.ensembl.org",
    "gene_resolve_url": "https://mygene.info/v3/query",
    "species": "homo_sapiens",
    "timeout": 30,
    "user_agent": "Ensembl-MCP-Client/1.0.0",
    "max_genes_batch": 200,
    "max_homolog_genes": 5,  # /homology returns ~hundreds per gene; cap the batch
    "max_regions_batch": 50,
    "max_workers": 5,
    "request_delay": 0.1,  # Delay between requests to respect rate limits
    "gene_resolve_species_map": {
        "homo_sapiens": "9606",
        "mus_musculus": "10090",
        "rattus_norvegicus": "10116",
        "danio_rerio": "7955",
        "drosophila_melanogaster": "7227",
        "caenorhabditis_elegans": "6239",
        "saccharomyces_cerevisiae": "559292"
    }
}

# ==============================================================================
# Core Function (main logic extracted from use case)
# ==============================================================================
def _merge_config(user_config: Optional[Dict[str, Any]],
                  overrides: Dict[str, Any]) -> Dict[str, Any]:
    """Merge a user config file (documented nested format) into DEFAULT_CONFIG.

    The shipped configs/*.json use nested sections, e.g.::

        {"api": {"base_url": ..., "timeout": ...},
         "defaults": {"species": ..., "format": ...},
         "limits": {"max_...": ...}}

    while DEFAULT_CONFIG is a flat dict. Flatten every nested section one level
    so those files actually take effect (previously they were silently ignored),
    then apply explicit kwargs last. A few config keys are aliased to the flat
    names used by DEFAULT_CONFIG (format -> default_format, consequences /
    default_filter -> default_consequence_types).
    """
    flat: Dict[str, Any] = {}
    for section in (user_config or {}).values():
        if isinstance(section, dict):
            flat.update(section)
    for key, value in (user_config or {}).items():
        if not isinstance(value, dict) and not key.startswith("_"):
            flat[key] = value

    if "format" in flat:
        flat.setdefault("default_format", flat["format"])
    if "consequences" in flat:
        flat.setdefault("default_consequence_types", flat["consequences"])
    if "default_filter" in flat:
        flat["default_consequence_types"] = flat["default_filter"]

    return {**DEFAULT_CONFIG, **flat, **overrides}

def run_batch_analysis(
    genes: Optional[Union[str, Path, List[str]]] = None,
    regions: Optional[Union[str, Path, List[str]]] = None,
    variants: Optional[Union[str, Path, List[str]]] = None,
    species: str = "homo_sapiens",
    format_type: str = "json",
    max_workers: int = 5,
    include_sequences: bool = False,
    comprehensive: bool = False,
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Run batch analysis on multiple genes, regions, or variants.

    Args:
        genes: File path, list of gene IDs, or comma-separated string
        regions: File path, list of regions, or comma-separated string
        variants: File path, list of variant IDs, or comma-separated string
        species: Species name (default: homo_sapiens)
        format_type: Output format (json, fasta)
        max_workers: Maximum parallel workers
        include_sequences: Fetch sequences (with regions)
        comprehensive: Comprehensive analysis (genes + sequences + homologs)
        output_file: Path to save output (optional)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - result: Main computation result
            - output_file: Path to output file (if saved)
            - metadata: Execution metadata

    Example:
        >>> result = run_batch_analysis(genes=["BRCA1", "BRCA2"], output_file="batch.json")
        >>> print(result['result']['successful_lookups'])
    """
    # Setup
    config = _merge_config(config, kwargs)

    # Determine operation type and parse inputs
    operation_types = [genes, regions, variants]
    if sum(1 for op in operation_types if op is not None) != 1:
        raise ValueError("Exactly one operation must be specified: genes, regions, or variants")

    # Parse input data
    if genes:
        data_list = _parse_input(genes)
        operation_type = "genes"
    elif regions:
        data_list = _parse_input(regions)
        operation_type = "regions"
    elif variants:
        data_list = _parse_input(variants)
        operation_type = "variants"

    # Initialize HTTP session
    session = requests.Session()
    session.headers.update({
        'User-Agent': config['user_agent']
    })

    # Core processing
    try:
        if operation_type == "genes":
            if comprehensive:
                result = _comprehensive_gene_analysis(session, data_list, species, config)
            else:
                result = _batch_gene_lookup(session, data_list, species, config)
        elif operation_type == "regions":
            if include_sequences:
                result = _batch_sequence_fetch(session, data_list, species, format_type, config)
            else:
                # Just return the regions list for validation
                result = {"regions": data_list, "message": "Use --sequences flag to fetch sequence data"}
        elif operation_type == "variants":
            result = _batch_variant_analysis(session, data_list, species, config, max_workers)

    except requests.exceptions.RequestException as e:
        raise RuntimeError(f"Network error: {str(e)}")
    finally:
        session.close()

    # Save output if requested
    output_path = None
    if output_file:
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w') as f:
            json.dump(result, f, indent=2)

    return {
        "result": result,
        "output_file": str(output_path) if output_path else None,
        "metadata": {
            "operation_type": operation_type,
            "species": species,
            "format_type": format_type,
            "data_count": len(data_list),
            "comprehensive": comprehensive,
            "include_sequences": include_sequences,
            "config": config
        }
    }


def _parse_input(input_data: Union[str, Path, List[str]]) -> List[str]:
    """Parse input data from various formats."""
    if isinstance(input_data, list):
        return input_data
    elif isinstance(input_data, (str, Path)):
        input_path = Path(input_data)
        if input_path.exists():
            # Read from file
            with open(input_path, 'r') as f:
                return [
                    line.strip() for line in f
                    if line.strip() and not line.lstrip().startswith('#')
                ]
        else:
            # Assume comma-separated string
            return [item.strip() for item in str(input_data).split(',') if item.strip()]
    else:
        raise ValueError(f"Invalid input format: {type(input_data)}")


def _extract_ensembl_gene_id(value: Any) -> Optional[str]:
    """Extract an Ensembl gene ID from MyGene.info response values."""
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        for item in value:
            gene_id = _extract_ensembl_gene_id(item)
            if gene_id:
                return gene_id
    if isinstance(value, dict):
        return _extract_ensembl_gene_id(value.get("gene"))
    return None


def _resolve_gene_ids(session: requests.Session, gene_ids: List[str], species: str,
                      config: Dict[str, Any]) -> Dict[str, str]:
    """Resolve gene symbols to Ensembl IDs while leaving Ensembl IDs unchanged."""
    resolved = {
        gene_id: gene_id for gene_id in gene_ids
        if gene_id.upper().startswith("ENS")
    }
    symbols = [gene_id for gene_id in gene_ids if gene_id not in resolved]

    if not symbols:
        return resolved

    search_species = config.get("gene_resolve_species_map", {}).get(species, species)
    try:
        response = session.post(
            config["gene_resolve_url"],
            json={
                "q": symbols,
                "scopes": "symbol",
                "species": search_species,
                "fields": "symbol,ensembl.gene",
                "size": len(symbols)
            },
            timeout=config["timeout"]
        )
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        raise RuntimeError(f"Gene symbol resolution error: {str(e)}")

    payload = response.json()
    if not isinstance(payload, list):
        raise RuntimeError("Gene symbol resolution returned an unexpected response")

    for item in payload:
        if not isinstance(item, dict):
            continue
        query = item.get("query")
        ensembl_gene_id = _extract_ensembl_gene_id(item.get("ensembl"))
        if query in symbols and ensembl_gene_id:
            resolved[query] = ensembl_gene_id

    return resolved


def _batch_gene_lookup(session: requests.Session, gene_ids: List[str], species: str,
                       config: Dict[str, Any]) -> Dict[str, Any]:
    """Look up multiple genes simultaneously."""
    if len(gene_ids) > config['max_genes_batch']:
        raise ValueError(f"Maximum {config['max_genes_batch']} genes allowed per batch")

    resolved_ids = _resolve_gene_ids(session, gene_ids, species, config)
    if not resolved_ids:
        raise ValueError(f"Could not resolve any gene identifiers: {', '.join(gene_ids)}")

    lookup_ids = list(dict.fromkeys(resolved_ids.values()))
    url = f"{config['base_url']}/lookup/id"
    data = {"ids": lookup_ids}

    response = session.post(url, json=data, timeout=config['timeout'])
    response.raise_for_status()

    result = response.json()

    # Process results
    successful_ids = {gene_id for gene_id, gene_data in result.items() if gene_data}
    failed_ids = [
        gene_id for gene_id in gene_ids
        if resolved_ids.get(gene_id, gene_id) not in successful_ids
    ]

    return {
        "input_gene_count": len(gene_ids),
        "successful_lookups": len(successful_ids),
        "failed_lookups": failed_ids,
        "species": species,
        "genes": result,
        "resolved_ids": resolved_ids,
        "summary": _summarize_gene_batch(result, lookup_ids)
    }


def _batch_sequence_fetch(session: requests.Session, regions: List[str], species: str,
                          format_type: str, config: Dict[str, Any]) -> Dict[str, Any]:
    """Fetch sequences for multiple regions or features."""
    if len(regions) > config['max_regions_batch']:
        raise ValueError(f"Maximum {config['max_regions_batch']} regions allowed per batch")

    def fetch_single_sequence(region):
        """Fetch sequence for a single region."""
        time.sleep(config['request_delay'])  # Rate limiting

        # Determine URL based on region format
        if ":" in region and "-" in region:
            url = f"{config['base_url']}/sequence/region/{species}/{region}"
        else:
            url = f"{config['base_url']}/sequence/id/{region}"

        params = {"content-type": "application/json" if format_type == "json" else "text/x-fasta"}

        try:
            response = session.get(url, params=params, timeout=config['timeout'])
            response.raise_for_status()

            if format_type == "json":
                return {"region": region, "data": response.json(), "success": True}
            else:
                return {"region": region, "data": response.text, "success": True}
        except Exception as e:
            return {"region": region, "error": str(e), "success": False}

    # Process regions in parallel
    sequences = {}
    with ThreadPoolExecutor(max_workers=config['max_workers']) as executor:
        future_to_region = {executor.submit(fetch_single_sequence, region): region
                           for region in regions}

        for future in as_completed(future_to_region):
            result = future.result()
            sequences[result["region"]] = result

    return {
        "input_region_count": len(regions),
        "successful_fetches": sum(1 for r in sequences.values() if r.get("success", False)),
        "failed_fetches": sum(1 for r in sequences.values() if not r.get("success", False)),
        "species": species,
        "format": format_type,
        "sequences": sequences
    }


def _batch_variant_analysis(session: requests.Session, variant_ids: List[str], species: str,
                           config: Dict[str, Any], max_workers: int) -> Dict[str, Any]:
    """Analyze multiple variants simultaneously."""
    def analyze_single_variant(variant_id):
        """Analyze a single variant."""
        time.sleep(config['request_delay'])  # Rate limiting

        url = f"{config['base_url']}/variation/{species}/{variant_id}"
        params = {"content-type": "application/json"}

        try:
            response = session.get(url, params=params, timeout=config['timeout'])
            response.raise_for_status()
            return {"variant": variant_id, "data": response.json(), "success": True}
        except Exception as e:
            return {"variant": variant_id, "error": str(e), "success": False}

    # Process variants in parallel
    variants = {}
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_variant = {executor.submit(analyze_single_variant, variant_id): variant_id
                           for variant_id in variant_ids}

        for future in as_completed(future_to_variant):
            result = future.result()
            variants[result["variant"]] = result

    return {
        "input_variant_count": len(variant_ids),
        "successful_analyses": sum(1 for v in variants.values() if v.get("success", False)),
        "failed_analyses": sum(1 for v in variants.values() if not v.get("success", False)),
        "species": species,
        "variants": variants
    }


def _batch_homolog_analysis(session: requests.Session, gene_ids: List[str],
                            species: str, config: Dict[str, Any]) -> Dict[str, Any]:
    """Fetch orthologues for up to ``max_homolog_genes`` genes."""
    limit = int(config.get("max_homolog_genes", 5))
    selected = gene_ids[:limit]
    results: Dict[str, Any] = {}

    for gene_id in selected:
        url = f"{config['base_url']}/homology/id/{species}/{gene_id}"
        try:
            time.sleep(config.get("request_delay", 0.1))
            response = session.get(
                url,
                params={"type": "orthologues", "content-type": "application/json"},
                timeout=config["timeout"],
            )
            response.raise_for_status()
            payload = response.json()
            homologies = (payload.get("data") or [{}])[0].get("homologies", [])
            results[gene_id] = {
                "total_homologies": len(homologies),
                "target_species": sorted({
                    h.get("target", {}).get("species")
                    for h in homologies if h.get("target", {}).get("species")
                }),
                "sample": [
                    {
                        "target_gene_id": h.get("target", {}).get("id"),
                        "target_species": h.get("target", {}).get("species"),
                        "homology_type": h.get("type"),
                    }
                    for h in homologies[:5]
                ],
            }
        except Exception as e:
            results[gene_id] = {"error": str(e)}

    return {"genes_analyzed": selected, "results": results}


def _comprehensive_gene_analysis(session: requests.Session, gene_ids: List[str], species: str,
                                config: Dict[str, Any]) -> Dict[str, Any]:
    """Comprehensive analysis combining genes, sequences, and homologs."""
    # Start with basic gene lookup
    gene_result = _batch_gene_lookup(session, gene_ids, species, config)

    comprehensive_result = {
        "gene_analysis": gene_result,
        "sequence_analysis": None,
        "homolog_analysis": None,
        "comprehensive_summary": {}
    }

    # Add sequence analysis for successful genes
    successful_genes = [
        gene_id for gene_id, gene_data in gene_result["genes"].items()
        if gene_data
    ]
    if successful_genes:
        try:
            seq_result = _batch_sequence_fetch(session, successful_genes, species, "json", config)
            comprehensive_result["sequence_analysis"] = seq_result
        except Exception as e:
            comprehensive_result["sequence_analysis"] = {"error": str(e)}

    # Homolog analysis via /homology/id/:species/:id (the endpoint is
    # available; the earlier "step4" note was based on a wrong URL).
    if successful_genes:
        comprehensive_result["homolog_analysis"] = _batch_homolog_analysis(
            session, successful_genes, species, config
        )
    else:
        comprehensive_result["homolog_analysis"] = {"genes_analyzed": [], "results": {}}

    comprehensive_result["comprehensive_summary"] = {
        "total_genes_requested": len(gene_ids),
        "genes_found": gene_result["successful_lookups"],
        "sequences_fetched": (comprehensive_result["sequence_analysis"]["successful_fetches"]
                             if comprehensive_result["sequence_analysis"] and "successful_fetches" in comprehensive_result["sequence_analysis"]
                             else 0),
        "homologs_analyzed": len([
            g for g, data in comprehensive_result["homolog_analysis"]["results"].items()
            if "error" not in data
        ])
    }

    return comprehensive_result


def _summarize_gene_batch(genes: Dict[str, Any], requested_ids: List[str]) -> Dict[str, Any]:
    """Generate summary statistics for gene batch."""
    chromosomes = {}
    biotypes = {}
    total_length = 0

    for gene_data in genes.values():
        if isinstance(gene_data, dict):
            # Count chromosomes
            chr_name = gene_data.get('seq_region_name', 'unknown')
            chromosomes[chr_name] = chromosomes.get(chr_name, 0) + 1

            # Count biotypes
            biotype = gene_data.get('biotype', 'unknown')
            biotypes[biotype] = biotypes.get(biotype, 0) + 1

            # Calculate total length
            start = gene_data.get('start', 0)
            end = gene_data.get('end', 0)
            if start and end:
                total_length += abs(end - start)

    return {
        "total_genes": len(genes),
        "requested_genes": len(requested_ids),
        "success_rate": len(genes) / len(requested_ids) if requested_ids else 0,
        "chromosomes": chromosomes,
        "biotypes": biotypes,
        "total_genomic_length": total_length
    }


# ==============================================================================
# CLI Interface
# ==============================================================================
def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    # Main operation
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--genes", help="File with gene IDs (one per line)")
    group.add_argument("--gene-list", help="Comma-separated gene IDs")
    group.add_argument("--regions", help="File with genomic regions (one per line)")
    group.add_argument("--variants", help="File with variant IDs (one per line)")

    # Analysis options
    parser.add_argument("--sequences", action="store_true",
                       help="Fetch sequences (with --regions)")
    parser.add_argument("--comprehensive", action="store_true",
                       help="Comprehensive analysis (genes + sequences)")

    # Options
    parser.add_argument("--species", default="homo_sapiens",
                       help="Species name (default: homo_sapiens)")
    parser.add_argument("--format", choices=["json", "fasta"],
                       default="json", help="Output format for sequences")
    parser.add_argument("--max-workers", type=int, default=5,
                       help="Maximum parallel workers (default: 5)")
    parser.add_argument("--output", "-o", help="Output file path")
    parser.add_argument("--config", "-c", help="Config file (JSON)")
    parser.add_argument("--verbose", "-v", action="store_true",
                       help="Verbose output")

    args = parser.parse_args()

    for option, value in (
        ("--genes", args.genes),
        ("--regions", args.regions),
        ("--variants", args.variants),
    ):
        if value and not Path(value).is_file():
            parser.error(f"{option} file not found: {value}")

    # Load config if provided
    config = None
    if args.config:
        with open(args.config) as f:
            config = json.load(f)

    # Determine input data
    genes = args.genes or args.gene_list
    regions = args.regions
    variants = args.variants

    # Run
    try:
        result = run_batch_analysis(
            genes=genes,
            regions=regions,
            variants=variants,
            species=args.species,
            format_type=args.format,
            max_workers=args.max_workers,
            include_sequences=args.sequences,
            comprehensive=args.comprehensive,
            output_file=args.output,
            config=config
        )

        # Verbose output
        if args.verbose:
            metadata = result['metadata']
            print(f"✅ Batch {metadata['operation_type']} analysis completed")
            print(f"Species: {metadata['species']}")
            print(f"Data items: {metadata['data_count']}")

            if metadata['operation_type'] == "genes":
                gene_data = result['result']
                print(f"Successful lookups: {gene_data['successful_lookups']}")
                print(f"Failed lookups: {len(gene_data['failed_lookups'])}")

        # Output results if no file specified
        if not args.output:
            print(json.dumps(result['result'], indent=2))
        else:
            print(f"✅ Results saved to: {result['output_file']}")

    except (ValueError, RuntimeError, FileNotFoundError) as e:
        print(f"❌ Error: {e}")
        return 1

    return 0


if __name__ == '__main__':
    exit(main())
