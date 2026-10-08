#!/usr/bin/env python3
"""
Use Case 1: Gene Lookup and Information Retrieval
==================================================

This script demonstrates how to look up detailed gene information using Ensembl's REST API.
It supports gene IDs, gene symbols, and includes options for transcript and exon details.

Example Usage:
    python examples/use_case_1_gene_lookup.py --gene BRCA1 --species homo_sapiens
    python examples/use_case_1_gene_lookup.py --gene ENSG00000012048 --expand
    python examples/use_case_1_gene_lookup.py --gene TP53 --format json --output results.json
"""

import argparse
import json
import sys
from pathlib import Path
import requests
from typing import Dict, Any, Optional


# MyGene.info endpoint for symbol search (Ensembl REST has no /search endpoint).
MYGENE_SEARCH_URL = "https://mygene.info/v3/query"
MYGENE_SPECIES_MAP = {
    "homo_sapiens": "9606",
    "mus_musculus": "10090",
    "rattus_norvegicus": "10116",
    "danio_rerio": "7955",
    "drosophila_melanogaster": "7227",
    "caenorhabditis_elegans": "6239",
    "saccharomyces_cerevisiae": "559292",
}


def _extract_ensembl_gene_id(value: Any) -> Optional[str]:
    """Extract an Ensembl gene ID from a MyGene ``ensembl`` field.

    MyGene returns this as a str, a dict ({"gene": ...}), a list of such
    dicts (multiple mappings), or None.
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


class EnsemblGeneLookup:
    """Client for looking up gene information from Ensembl REST API."""

    def __init__(self):
        self.base_url = "https://rest.ensembl.org"
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json',
            'User-Agent': 'Ensembl-MCP-Client/1.0.0'
        })

    def lookup_gene(self, gene_id: str, species: str = "homo_sapiens",
                   expand: bool = False, format_type: str = "json") -> Dict[str, Any]:
        """
        Look up detailed gene information by stable ID or symbol.

        Args:
            gene_id: Ensembl gene ID or gene symbol (e.g., ENSG00000139618, BRCA2)
            species: Species name (default: homo_sapiens)
            expand: Include transcript and exon details (default: False)
            format_type: Output format; the Ensembl lookup endpoint only supports 'json'

        Returns:
            Gene information as dictionary
        """
        if format_type != "json":
            raise ValueError(
                f"format_type '{format_type}' is not supported by the Ensembl lookup "
                "endpoint (json only): /lookup returns gene metadata, not sequences"
            )

        # /lookup/id takes a stable ID; symbols need /lookup/symbol/:species/:symbol
        if gene_id.upper().startswith("ENS"):
            url = f"{self.base_url}/lookup/id/{gene_id}"
            params = {"species": species}
        else:
            url = f"{self.base_url}/lookup/symbol/{species}/{gene_id}"
            params = {}

        if expand:
            params["expand"] = "1"

        # Make API request
        try:
            response = self.session.get(url, params=params)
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
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"Network error: {str(e)}")

    def search_genes(self, query: str, species: str = "homo_sapiens",
                    feature: str = "gene", limit: int = 25) -> Dict[str, Any]:
        """
        Search for genes by name, description, or identifier.

        Args:
            query: Search term (gene name, description, or partial match)
            species: Species name (default: homo_sapiens)
            feature: Feature type to search (gene, transcript)
            limit: Maximum results (1-200)

        Returns:
            Search results as dictionary
        """
        # Ensembl REST has no /search endpoint; use MyGene.info (same source
        # as scripts/gene_lookup.py). `feature` is kept for CLI compatibility
        # but MyGene symbol search is gene-oriented.
        mygene_species = MYGENE_SPECIES_MAP.get(species, species)
        params = {
            "q": f"symbol:{query}*",
            "species": mygene_species,
            "fields": "symbol,name,entrezgene,ensembl.gene",
            "size": min(max(int(limit), 1), 200),
        }

        try:
            response = self.session.get(MYGENE_SEARCH_URL, params=params)
            response.raise_for_status()
            payload = response.json()
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"Search error: {str(e)}")

        results = []
        for hit in payload.get("hits", []):
            ensembl_gene_id = _extract_ensembl_gene_id(hit.get("ensembl"))
            primary_id = ensembl_gene_id or hit.get("entrezgene") or hit.get("_id")
            results.append({
                "id": primary_id,
                "symbol": hit.get("symbol"),
                "name": hit.get("name"),
                "ensembl_gene_id": ensembl_gene_id,
                "entrezgene": hit.get("entrezgene"),
                "source": "mygene.info",
            })

        return {"results": results, "total_found": len(results), "source": "mygene.info"}


def main():
    """Main function with command line argument parsing."""
    parser = argparse.ArgumentParser(
        description="Look up gene information from Ensembl",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    # Look up BRCA1 gene in human
    python %(prog)s --gene BRCA1

    # Look up gene with full transcript details
    python %(prog)s --gene ENSG00000012048 --expand

    # Search for insulin-related genes
    python %(prog)s --search insulin --limit 10

    # Look up gene in mouse
    python %(prog)s --gene Tp53 --species mus_musculus
        """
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
    parser.add_argument("--output", help="Output file path")
    parser.add_argument("--verbose", "-v", action="store_true",
                       help="Verbose output")

    args = parser.parse_args()

    # Initialize client
    client = EnsemblGeneLookup()

    try:
        # Perform operation
        if args.gene:
            if args.verbose:
                print(f"Looking up gene: {args.gene} (species: {args.species})")

            result = client.lookup_gene(
                gene_id=args.gene,
                species=args.species,
                expand=args.expand,
                format_type=args.format
            )

            if args.verbose and args.format == "json":
                print(f"Found gene: {result.get('display_name', 'N/A')}")
                print(f"Description: {result.get('description', 'N/A')}")
                print(f"Location: {result.get('seq_region_name', 'N/A')}:"
                      f"{result.get('start', 'N/A')}-{result.get('end', 'N/A')}")

        else:  # search
            if args.verbose:
                print(f"Searching genes: {args.search} (species: {args.species})")

            result = client.search_genes(
                query=args.search,
                species=args.species,
                limit=args.limit
            )

            if args.verbose:
                results_count = len(result.get("results", []))
                print(f"Found {results_count} results")

        # Output results
        if args.output:
            output_path = Path(args.output)
            output_path.parent.mkdir(parents=True, exist_ok=True)

            if args.format == "json":
                with open(output_path, 'w') as f:
                    json.dump(result, f, indent=2)
                print(f"Results saved to: {output_path}")
            else:
                with open(output_path, 'w') as f:
                    f.write(result.get("raw_content", ""))
                print(f"Results saved to: {output_path}")
        else:
            if args.format == "json":
                print(json.dumps(result, indent=2))
            else:
                print(result.get("raw_content", ""))

    except (ValueError, RuntimeError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nOperation cancelled", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()