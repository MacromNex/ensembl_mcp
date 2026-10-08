#!/usr/bin/env python3
"""
Script: gene_lookup.py
Description: Look up detailed gene information from Ensembl REST API

Original Use Case: examples/use_case_1_gene_lookup.py
Dependencies Removed: None (already minimal)

Usage:
    python scripts/gene_lookup.py --gene BRCA1 --output results/gene_info.json

Example:
    python scripts/gene_lookup.py --gene ENSG00000012048 --expand --output results/brca1.json
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
import json
from pathlib import Path
from typing import Dict, Any, Optional, Union
import requests

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
DEFAULT_CONFIG = {
    "base_url": "https://rest.ensembl.org",
    "search_url": "https://mygene.info/v3/query",
    "species": "homo_sapiens",
    "timeout": 30,
    "user_agent": "Ensembl-MCP-Client/1.0.0",
    "default_format": "json",
    "max_search_limit": 200,
    "search_species_map": {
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

def run_gene_lookup(
    gene_id: Optional[str] = None,
    search_term: Optional[str] = None,
    species: str = "homo_sapiens",
    expand: bool = False,
    output_file: Optional[Union[str, Path]] = None,
    format_type: str = "json",
    limit: int = 25,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Look up gene information or search genes from Ensembl REST API.

    Args:
        gene_id: Ensembl gene ID or gene symbol
        search_term: Search term for gene search (alternative to gene_id)
        species: Species name (default: homo_sapiens)
        expand: Include transcript and exon details (default: False)
        output_file: Path to save output (optional)
        format_type: Output format; the Ensembl lookup endpoint only supports 'json'
        limit: Maximum search results (1-200)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - result: Main computation result
            - output_file: Path to output file (if saved)
            - metadata: Execution metadata

    Example:
        >>> result = run_gene_lookup(gene_id="ENSG00000012048", output_file="brca1.json")
        >>> print(result['result']['display_name'])
    """
    # Setup
    config = _merge_config(config, kwargs)

    if not gene_id and not search_term:
        raise ValueError("Either gene_id or search_term must be provided")

    # Initialize HTTP session
    session = requests.Session()
    session.headers.update({
        'Content-Type': 'application/json',
        'User-Agent': config['user_agent']
    })

    # Core processing
    try:
        if gene_id:
            result = _lookup_gene(session, gene_id, species, expand, format_type, config)
            operation_type = "lookup"
        else:
            result = _search_genes(session, search_term, species, limit, config)
            operation_type = "search"

    except requests.exceptions.RequestException as e:
        raise RuntimeError(f"Network error: {str(e)}")
    finally:
        session.close()

    # Save output if requested
    output_path = None
    if output_file:
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        if format_type == "json":
            with open(output_path, 'w') as f:
                json.dump(result, f, indent=2)
        else:
            with open(output_path, 'w') as f:
                f.write(result.get("raw_content", ""))

    return {
        "result": result,
        "output_file": str(output_path) if output_path else None,
        "metadata": {
            "operation_type": operation_type,
            "species": species,
            "format_type": format_type,
            "config": config
        }
    }


def _lookup_gene(session: requests.Session, gene_id: str, species: str,
                 expand: bool, format_type: str, config: Dict[str, Any]) -> Dict[str, Any]:
    """Look up gene information by ID or symbol."""
    if format_type != "json":
        raise ValueError(
            f"format_type '{format_type}' is not supported by the Ensembl lookup "
            "endpoint (json only): /lookup returns gene metadata, not sequences"
        )
    if gene_id.upper().startswith("ENS"):
        url = f"{config['base_url']}/lookup/id/{gene_id}"
        params = {"species": species}
    else:
        url = f"{config['base_url']}/lookup/symbol/{species}/{gene_id}"
        params = {}

    if expand:
        params["expand"] = "1"

    try:
        response = session.get(url, params=params, timeout=config['timeout'])
        response.raise_for_status()

        if format_type == "json":
            return response.json()
        else:
            return {"raw_content": response.text, "format": format_type}

    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            raise ValueError(f"Gene '{gene_id}' not found for species '{species}'")
        else:
            raise RuntimeError(f"API error: {e.response.status_code} - {e.response.text}")


def _extract_ensembl_gene_id(value: Any) -> Optional[str]:
    """Extract an Ensembl gene ID from a MyGene.info ``ensembl`` field.

    MyGene returns this field in several shapes depending on the record:
    a bare string, a dict like {"gene": "ENSG..."}, a list of such dicts
    (multiple mappings), or None. Return the first usable ID.
    """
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


def _search_genes(session: requests.Session, query: str, species: str,
                  limit: int, config: Dict[str, Any]) -> Dict[str, Any]:
    """Search for genes by partial symbol using MyGene.info."""
    search_species = config.get("search_species_map", {}).get(species, species)
    params = {
        "q": f"symbol:{query}*",
        "species": search_species,
        "fields": "symbol,name,entrezgene,ensembl.gene",
        "size": min(max(int(limit), 1), config["max_search_limit"])
    }

    response = session.get(
        config["search_url"],
        params=params,
        timeout=config["timeout"]
    )
    response.raise_for_status()
    payload = response.json()

    search_results = []
    for hit in payload.get("hits", []):
        ensembl_gene_id = _extract_ensembl_gene_id(hit.get("ensembl"))

        primary_id = ensembl_gene_id or hit.get("entrezgene") or hit.get("_id")
        search_results.append({
            "id": primary_id,
            "type": "gene",
            "dbname": "Ensembl" if ensembl_gene_id else "EntrezGene",
            "display_id": hit.get("symbol"),
            "primary_id": primary_id,
            "description": hit.get("name"),
            "symbol": hit.get("symbol"),
            "ensembl_gene_id": ensembl_gene_id,
            "entrezgene": hit.get("entrezgene"),
            "source": "mygene.info"
        })

    return {
        "search_results": search_results,
        "total_found": len(search_results),
        "source": "mygene.info"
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
    group.add_argument("--gene", help="Gene ID or symbol to lookup")
    group.add_argument("--search", help="Search term for gene search")

    # Options
    parser.add_argument("--species", default="homo_sapiens",
                       help="Species name (default: homo_sapiens)")
    parser.add_argument("--expand", action="store_true",
                       help="Include transcript and exon details (for lookup)")
    parser.add_argument("--format", choices=["json"], default="json",
                       help="Output format (Ensembl /lookup supports json only)")
    parser.add_argument("--limit", type=int, default=25,
                       help="Maximum search results (1-200)")
    parser.add_argument("--output", "-o", help="Output file path")
    parser.add_argument("--config", "-c", help="Config file (JSON)")
    parser.add_argument("--verbose", "-v", action="store_true",
                       help="Verbose output")

    args = parser.parse_args()

    # Load config if provided
    config = None
    if args.config:
        with open(args.config) as f:
            config = json.load(f)

    # Run
    try:
        result = run_gene_lookup(
            gene_id=args.gene,
            search_term=args.search,
            species=args.species,
            expand=args.expand,
            output_file=args.output,
            format_type=args.format,
            limit=args.limit,
            config=config
        )

        # Verbose output
        if args.verbose:
            metadata = result['metadata']
            print(f"✅ {metadata['operation_type'].title()} completed for species: {metadata['species']}")

            if args.gene and metadata['format_type'] == "json":
                gene_info = result['result']
                print(f"Gene: {gene_info.get('display_name', 'N/A')}")
                print(f"Description: {gene_info.get('description', 'N/A')[:100]}...")
                print(f"Location: {gene_info.get('seq_region_name', 'N/A')}:"
                      f"{gene_info.get('start', 'N/A')}-{gene_info.get('end', 'N/A')}")
            elif args.search:
                search_results = result['result']
                count = len(search_results.get("results", []))
                print(f"Found {count} results for '{args.search}'")

        # Output results if no file specified
        if not args.output:
            if args.format == "json":
                print(json.dumps(result['result'], indent=2))
            else:
                print(result['result'].get("raw_content", ""))
        else:
            print(f"✅ Results saved to: {result['output_file']}")

    except (ValueError, RuntimeError) as e:
        print(f"❌ Error: {e}")
        return 1

    return 0


if __name__ == '__main__':
    exit(main())
