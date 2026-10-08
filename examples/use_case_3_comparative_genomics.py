#!/usr/bin/env python3
"""
Use Case 3: Comparative Genomics - Homology and Phylogenetic Analysis
=====================================================================

This script demonstrates how to find orthologs, paralogs, and phylogenetic relationships
across species using Ensembl's comparative genomics data.

Example Usage:
    python examples/use_case_3_comparative_genomics.py --gene TP53 --homologs orthologues
    python examples/use_case_3_comparative_genomics.py --gene BRCA1 --tree --format newick
    python examples/use_case_3_comparative_genomics.py --gene ENSG00000141510 --target-species mus_musculus
"""

import argparse
import json
import sys
from pathlib import Path
import requests
from typing import Dict, Any, Optional, List


class EnsemblComparativeGenomics:
    """Client for comparative genomics analysis using Ensembl REST API."""

    def __init__(self):
        self.base_url = "https://rest.ensembl.org"
        self.session = requests.Session()
        # NB: do not preset Content-Type here; it would override the
        # per-request `content-type` param (needed for phyloxml trees).
        self.session.headers.update({
            'User-Agent': 'Ensembl-MCP-Client/1.0.0'
        })

    def get_homologs(self, gene_id: str, species: str = "homo_sapiens",
                    target_species: Optional[str] = None, homolog_type: str = "all",
                    format_type: str = "json") -> Dict[str, Any]:
        """
        Find orthologous and paralogous genes across species.

        Args:
            gene_id: Ensembl gene ID
            species: Source species name (default: homo_sapiens)
            target_species: Target species to search (optional)
            homolog_type: Homolog type (orthologues, paralogues, all)
            format_type: Output format (json, xml)

        Returns:
            Homolog data as dictionary
        """
        # Ensembl requires the species in the path: /homology/id/:species/:id
        url = f"{self.base_url}/homology/id/{species}/{gene_id}"
        params = {"content-type": "application/json"}

        if target_species:
            params["target_species"] = target_species
        if homolog_type != "all":
            params["type"] = homolog_type

        try:
            response = self.session.get(url, params=params)
            response.raise_for_status()

            result = response.json()

            # Process and filter results
            processed_result = {
                "gene_id": gene_id,
                "species": species,
                "homolog_type": homolog_type,
                "target_species": target_species,
                "homologies": []
            }

            # Ensembl answers 200 with {"data": []} for an unknown gene id;
            # treat that as "not found" instead of silently returning no hits.
            if not result.get("data"):
                raise ValueError(f"Gene '{gene_id}' not found for species '{species}'")

            homologies = result["data"][0].get("homologies", [])

            if homologies:
                for homology in homologies:
                    processed_homolog = {
                        "target_gene_id": homology.get("target", {}).get("id"),
                        "target_species": homology.get("target", {}).get("species"),
                        "homology_type": homology.get("type"),
                        "method_link_type": homology.get("method_link_type"),
                        "taxonomy_level": homology.get("taxonomy_level"),
                        "perc_id": homology.get("target", {}).get("perc_id"),
                        "perc_pos": homology.get("target", {}).get("perc_pos"),
                        "dn_ds": homology.get("dn_ds"),
                        "target_protein_id": homology.get("target", {}).get("protein_id"),
                        "source_protein_id": homology.get("source", {}).get("protein_id"),
                    }
                    processed_result["homologies"].append(processed_homolog)

                # Sort by taxonomic level and percentage identity
                processed_result["homologies"].sort(
                    key=lambda x: (x.get("perc_id", 0), x.get("perc_pos", 0)),
                    reverse=True
                )

            return processed_result

        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                raise ValueError(f"Gene '{gene_id}' not found for species '{species}'")
            else:
                raise RuntimeError(f"API error: {e.response.status_code} - {e.response.text}")
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"Network error: {str(e)}")

    def get_gene_tree(self, gene_id: str, species: str = "homo_sapiens",
                     format_type: str = "json", clusterset_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Get phylogenetic tree for gene family.

        Args:
            gene_id: Ensembl gene ID
            species: Species name (default: homo_sapiens)
            format_type: Tree format; the Ensembl gene-tree endpoint supports 'json' and 'phyloxml'
            clusterset_id: Specific clusterset ID (optional)

        Returns:
            Gene tree data as dictionary
        """
        # /genetree/id expects a gene-tree ID (ENSGT...); for a gene id use the member endpoint
        content_types = {"json": "application/json", "phyloxml": "text/x-phyloxml"}
        if format_type not in content_types:
            raise ValueError(
                f"format_type '{format_type}' is not supported by the Ensembl "
                "gene-tree endpoint (json, phyloxml)"
            )

        url = f"{self.base_url}/genetree/member/id/{species}/{gene_id}"
        params = {"content-type": content_types[format_type]}

        if clusterset_id:
            params["clusterset_id"] = clusterset_id

        try:
            response = self.session.get(url, params=params)
            response.raise_for_status()

            if format_type == "json":
                result = response.json()

                # Process tree data
                processed_result = {
                    "gene_id": gene_id,
                    "species": species,
                    "tree_format": format_type,
                    "tree_data": result
                }

                # Extract some tree statistics if available
                tree = result.get("tree")
                if tree:
                    processed_result["tree_stats"] = self._analyze_tree_structure(tree)

                return processed_result
            else:
                # For newick or phyloxml format
                return {
                    "gene_id": gene_id,
                    "species": species,
                    "tree_format": format_type,
                    "tree_content": response.text
                }

        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"Gene tree error: {str(e)}")

    def _analyze_tree_structure(self, tree_node: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze phylogenetic tree structure to extract statistics."""
        stats = {
            "total_nodes": 0,
            "leaf_nodes": 0,
            "internal_nodes": 0,
            "species_count": 0,
            "gene_count": 0,
            "species_list": set(),
            "duplication_nodes": 0,
            "speciation_nodes": 0
        }

        def traverse_tree(node):
            stats["total_nodes"] += 1

            # Check if leaf node
            children = node.get("children", [])
            if not children:
                stats["leaf_nodes"] += 1

                # Extract species information from leaf
                sequence = node.get("sequence", {})
                if sequence:
                    species = sequence.get("species", {}).get("scientific_name")
                    if species:
                        stats["species_list"].add(species)
                        stats["gene_count"] += 1
            else:
                stats["internal_nodes"] += 1

                # Check node type
                events = node.get("events", {})
                if events:
                    event_type = events.get("type")
                    if event_type == "duplication":
                        stats["duplication_nodes"] += 1
                    elif event_type == "speciation":
                        stats["speciation_nodes"] += 1

                # Traverse children
                for child in children:
                    traverse_tree(child)

        traverse_tree(tree_node)
        stats["species_count"] = len(stats["species_list"])
        stats["species_list"] = sorted(list(stats["species_list"]))

        return stats

    def compare_species_orthologs(self, gene_id: str, source_species: str = "homo_sapiens",
                                target_species_list: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Compare orthologs across multiple species.

        Args:
            gene_id: Ensembl gene ID
            source_species: Source species name
            target_species_list: List of target species to compare

        Returns:
            Comparison results as dictionary
        """
        if target_species_list is None:
            target_species_list = [
                "mus_musculus", "rattus_norvegicus", "canis_lupus_familiaris",
                "macaca_mulatta", "pan_troglodytes", "danio_rerio"
            ]

        comparison_result = {
            "source_gene": gene_id,
            "source_species": source_species,
            "ortholog_comparison": {},
            "summary": {
                "total_species_checked": len(target_species_list),
                "orthologs_found": 0,
                "avg_identity": 0,
                "avg_positional": 0
            }
        }

        identities = []
        positionals = []
        errors = []

        for target_species in target_species_list:
            try:
                homologs = self.get_homologs(
                    gene_id=gene_id,
                    species=source_species,
                    target_species=target_species,
                    homolog_type="orthologues"
                )

                orthologs = [h for h in homologs["homologies"] if h["homology_type"] == "ortholog_one2one"]

                if orthologs:
                    best_ortholog = orthologs[0]  # Already sorted by identity
                    comparison_result["ortholog_comparison"][target_species] = {
                        "found": True,
                        "ortholog_gene_id": best_ortholog["target_gene_id"],
                        "perc_id": best_ortholog["perc_id"],
                        "perc_pos": best_ortholog["perc_pos"],
                        "taxonomy_level": best_ortholog["taxonomy_level"]
                    }

                    identities.append(best_ortholog["perc_id"])
                    positionals.append(best_ortholog["perc_pos"])
                    comparison_result["summary"]["orthologs_found"] += 1
                else:
                    comparison_result["ortholog_comparison"][target_species] = {
                        "found": False,
                        "reason": "No one-to-one ortholog found"
                    }

            except Exception as e:
                errors.append(str(e))
                comparison_result["ortholog_comparison"][target_species] = {
                    "found": False,
                    "error": str(e)
                }

        # If no target species could be queried at all, the source gene is
        # invalid (or the API is down) -> surface it instead of returning an
        # all-empty "success" (R17).
        if errors and len(errors) == len(target_species_list):
            raise ValueError(errors[0])

        # Calculate averages
        if identities:
            comparison_result["summary"]["avg_identity"] = sum(identities) / len(identities)
            comparison_result["summary"]["avg_positional"] = sum(positionals) / len(positionals)

        return comparison_result


def main():
    """Main function with command line argument parsing."""
    parser = argparse.ArgumentParser(
        description="Comparative genomics analysis using Ensembl",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    # Find orthologs of TP53
    python %(prog)s --gene TP53 --homologs orthologues

    # Get phylogenetic tree for BRCA1
    python %(prog)s --gene BRCA1 --tree --format newick

    # Compare gene across specific species
    python %(prog)s --gene ENSG00000141510 --target-species mus_musculus

    # Compare orthologs across multiple model organisms
    python %(prog)s --gene TP53 --compare-species

    # Get all homologs (orthologs + paralogs)
    python %(prog)s --gene BRCA1 --homologs all
        """
    )

    # Main operation
    parser.add_argument("--gene", required=True, help="Gene ID or symbol")

    # Operations
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--homologs", choices=["orthologues", "paralogues", "all"],
                      help="Find homologs of specified type")
    group.add_argument("--tree", action="store_true",
                      help="Get phylogenetic tree")
    group.add_argument("--compare-species", action="store_true",
                      help="Compare orthologs across model organisms")

    # Options
    parser.add_argument("--species", default="homo_sapiens",
                       help="Source species name (default: homo_sapiens)")
    parser.add_argument("--target-species", help="Target species for homolog search")
    parser.add_argument("--format", choices=["json", "phyloxml"], default="json",
                       help="Output format for trees (Ensembl gene trees: json, phyloxml)")
    parser.add_argument("--output", help="Output file path")
    parser.add_argument("--verbose", "-v", action="store_true",
                       help="Verbose output")

    args = parser.parse_args()

    # Default operation if none specified
    if not any([args.homologs, args.tree, args.compare_species]):
        args.homologs = "orthologues"

    # Initialize client
    client = EnsemblComparativeGenomics()

    try:
        # Perform operation
        if args.homologs:
            if args.verbose:
                print(f"Finding {args.homologs} for gene: {args.gene}")

            result = client.get_homologs(
                gene_id=args.gene,
                species=args.species,
                target_species=args.target_species,
                homolog_type=args.homologs
            )

            if args.verbose:
                homolog_count = len(result["homologies"])
                print(f"Found {homolog_count} homologs")

        elif args.tree:
            if args.verbose:
                print(f"Getting phylogenetic tree for gene: {args.gene}")

            result = client.get_gene_tree(
                gene_id=args.gene,
                species=args.species,
                format_type=args.format
            )

            if args.verbose and "tree_stats" in result:
                stats = result["tree_stats"]
                print(f"Tree nodes: {stats['total_nodes']}")
                print(f"Species: {stats['species_count']}")
                print(f"Genes: {stats['gene_count']}")

        else:  # compare_species
            if args.verbose:
                print(f"Comparing orthologs across species for gene: {args.gene}")

            result = client.compare_species_orthologs(
                gene_id=args.gene,
                source_species=args.species
            )

            if args.verbose:
                summary = result["summary"]
                print(f"Orthologs found in {summary['orthologs_found']}/{summary['total_species_checked']} species")
                if summary["avg_identity"] > 0:
                    print(f"Average identity: {summary['avg_identity']:.1f}%")

        # Output results
        if args.output:
            output_path = Path(args.output)
            output_path.parent.mkdir(parents=True, exist_ok=True)

            if args.format == "json" or args.homologs or args.compare_species:
                with open(output_path, 'w') as f:
                    json.dump(result, f, indent=2)
                print(f"Results saved to: {output_path}")
            else:
                with open(output_path, 'w') as f:
                    f.write(result.get("tree_content", ""))
                print(f"Tree saved to: {output_path}")
        else:
            if args.format == "json" or args.homologs or args.compare_species:
                print(json.dumps(result, indent=2))
            else:
                print(result.get("tree_content", ""))

    except (ValueError, RuntimeError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nOperation cancelled", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()