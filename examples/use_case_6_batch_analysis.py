#!/usr/bin/env python3
"""
Use Case 6: Batch Analysis and High-Throughput Processing
=========================================================

This script demonstrates batch processing capabilities for analyzing multiple
genes, regions, or variants simultaneously using Ensembl's batch endpoints.

Example Usage:
    python examples/use_case_6_batch_analysis.py --genes examples/data/example_genes.txt
    python examples/use_case_6_batch_analysis.py --regions examples/data/genomic_regions.txt --sequences
    python examples/use_case_6_batch_analysis.py --variants examples/data/example_variants.txt
"""

import argparse
import json
import sys
from pathlib import Path
import requests
from typing import Dict, Any, Optional, List
import time
from concurrent.futures import ThreadPoolExecutor, as_completed


class EnsemblBatchAnalysis:
    """Client for batch analysis using Ensembl REST API."""

    def __init__(self, max_workers: int = 5):
        self.base_url = "https://rest.ensembl.org"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Ensembl-MCP-Client/1.0.0'
        })
        self.max_workers = max_workers
        self.request_delay = 0.1  # Delay between requests to respect rate limits

    def batch_gene_lookup(self, gene_ids: List[str], species: str = "homo_sapiens",
                         format_type: str = "json") -> Dict[str, Any]:
        """
        Look up multiple genes simultaneously.

        Args:
            gene_ids: List of gene IDs (max 200)
            species: Species name (default: homo_sapiens)
            format_type: Output format (json, xml)

        Returns:
            Batch gene lookup results
        """
        if len(gene_ids) > 200:
            raise ValueError("Maximum 200 genes allowed per batch")

        url = f"{self.base_url}/lookup/id"
        data = {"ids": gene_ids}

        try:
            response = self.session.post(url, json=data)
            response.raise_for_status()

            result = response.json() or {}

            # /lookup/id returns null for ids it cannot resolve (e.g. gene
            # symbols); count those as failed instead of crashing.
            successful_ids = {gid for gid, data in result.items() if data}
            failed_ids = [gid for gid in gene_ids if gid not in successful_ids]

            # R17: an all-failed batch must fail loudly, not report success.
            if not successful_ids:
                raise ValueError(
                    "Could not resolve any gene identifiers: "
                    + ", ".join(gene_ids)
                    + " (this endpoint takes Ensembl IDs, not symbols)"
                )

            processed_result = {
                "input_gene_count": len(gene_ids),
                "successful_lookups": len(successful_ids),
                "failed_lookups": failed_ids,
                "species": species,
                "genes": result,
                "summary": self._summarize_gene_batch(result, gene_ids)
            }

            return processed_result

        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"Batch gene lookup error: {str(e)}")

    def batch_sequence_fetch(self, regions: List[str], species: str = "homo_sapiens",
                           format_type: str = "fasta") -> Dict[str, Any]:
        """
        Fetch sequences for multiple regions or features.

        Args:
            regions: List of regions or feature IDs (max 50)
            species: Species name (default: homo_sapiens)
            format_type: Output format (json, fasta)

        Returns:
            Batch sequence results
        """
        if len(regions) > 50:
            raise ValueError("Maximum 50 regions allowed per batch")

        # For batch sequence fetching, we'll process them individually
        # but in parallel to respect API limits
        results = {}
        failed_regions = []

        def fetch_single_sequence(region):
            try:
                time.sleep(self.request_delay)  # Rate limiting

                # Determine URL based on region format
                if ":" in region and "-" in region:
                    url = f"{self.base_url}/sequence/region/{species}/{region}"
                else:
                    url = f"{self.base_url}/sequence/id/{region}"

                params = {"content-type": "text/x-fasta" if format_type == "fasta" else "application/json"}
                response = self.session.get(url, params=params)
                response.raise_for_status()

                if format_type == "fasta":
                    return region, {"sequence": response.text, "format": "fasta"}
                else:
                    return region, response.json()

            except Exception as e:
                return region, {"error": str(e)}

        # Process in parallel
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_region = {executor.submit(fetch_single_sequence, region): region
                              for region in regions}

            for future in as_completed(future_to_region):
                region, result = future.result()
                results[region] = result

                if "error" in result:
                    failed_regions.append(region)

        if regions and len(failed_regions) == len(regions):
            first_err = next((r["error"] for r in results.values() if "error" in r), "unknown error")
            raise RuntimeError(f"All {len(regions)} regions failed; first error: {first_err}")

        return {
            "input_region_count": len(regions),
            "successful_fetches": len([r for r in results.values() if "error" not in r]),
            "failed_fetches": len(failed_regions),
            "failed_regions": failed_regions,
            "species": species,
            "sequences": results,
            "summary": self._summarize_sequence_batch(results)
        }

    def batch_variant_analysis(self, variant_ids: List[str], species: str = "homo_sapiens") -> Dict[str, Any]:
        """
        Analyze multiple variants simultaneously.

        Args:
            variant_ids: List of variant IDs
            species: Species name (default: homo_sapiens)

        Returns:
            Batch variant analysis results
        """
        results = {}
        failed_variants = []

        def analyze_single_variant(variant_id):
            try:
                time.sleep(self.request_delay)  # Rate limiting

                url = f"{self.base_url}/variation/{species}/{variant_id}"
                params = {"pops": "1", "population_genotypes": "1"}
                response = self.session.get(url, params=params)
                response.raise_for_status()

                return variant_id, response.json()

            except Exception as e:
                return variant_id, {"error": str(e)}

        # Process in parallel
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_variant = {executor.submit(analyze_single_variant, variant): variant
                               for variant in variant_ids}

            for future in as_completed(future_to_variant):
                variant_id, result = future.result()
                results[variant_id] = result

                if "error" in result:
                    failed_variants.append(variant_id)

        return {
            "input_variant_count": len(variant_ids),
            "successful_analyses": len([r for r in results.values() if "error" not in r]),
            "failed_analyses": len(failed_variants),
            "failed_variants": failed_variants,
            "species": species,
            "variants": results,
            "summary": self._summarize_variant_batch(results)
        }

    def comprehensive_gene_analysis(self, gene_ids: List[str], species: str = "homo_sapiens") -> Dict[str, Any]:
        """
        Comprehensive analysis combining gene lookup, sequences, and homologs.

        Args:
            gene_ids: List of gene IDs
            species: Species name (default: homo_sapiens)

        Returns:
            Comprehensive gene analysis results
        """
        # Step 1: Batch gene lookup
        print(f"Step 1/3: Looking up {len(gene_ids)} genes...")
        gene_lookup = self.batch_gene_lookup(gene_ids, species)

        successful_genes = list(gene_lookup["genes"].keys())
        print(f"Successfully found {len(successful_genes)} genes")

        # Step 2: Get sequences for successful genes (limited to first 10)
        print("Step 2/3: Fetching sequences...")
        sequence_genes = successful_genes[:10]  # Limit for demo
        sequence_results = {}

        if sequence_genes:
            sequence_batch = self.batch_sequence_fetch(sequence_genes, species)
            sequence_results = sequence_batch["sequences"]

        # Step 3: Get homologs for a subset (limited to first 5)
        print("Step 3/3: Finding homologs...")
        homolog_genes = successful_genes[:5]  # Limit for demo
        homolog_results = {}

        def get_homologs_for_gene(gene_id):
            try:
                time.sleep(self.request_delay)
                # Ensembl requires the species in the path: /homology/id/:species/:id
                url = f"{self.base_url}/homology/id/{species}/{gene_id}"
                response = self.session.get(url, params={"content-type": "application/json"})
                response.raise_for_status()
                return gene_id, response.json()
            except Exception as e:
                return gene_id, {"error": str(e)}

        if homolog_genes:
            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                future_to_gene = {executor.submit(get_homologs_for_gene, gene): gene
                                for gene in homolog_genes}

                for future in as_completed(future_to_gene):
                    gene_id, result = future.result()
                    homolog_results[gene_id] = result

        return {
            "analysis_type": "comprehensive_gene_analysis",
            "input_genes": gene_ids,
            "species": species,
            "gene_lookup": gene_lookup,
            "sequence_analysis": {
                "genes_analyzed": sequence_genes,
                "results": sequence_results
            },
            "homolog_analysis": {
                "genes_analyzed": homolog_genes,
                "results": homolog_results
            },
            "summary": self._create_comprehensive_summary(gene_lookup, sequence_results, homolog_results)
        }

    def _summarize_gene_batch(self, genes: Dict[str, Any], requested_ids: List[str]) -> Dict[str, Any]:
        """Summarize batch gene lookup results."""
        found = {gid: data for gid, data in genes.items() if isinstance(data, dict)}
        summary = {
            "success_rate": (len(found) / len(requested_ids) * 100) if requested_ids else 0,
            "biotypes": {},
            "chromosomes": {},
            "species_distribution": {}
        }

        for gene_data in found.values():
            # Biotypes
            biotype = gene_data.get("biotype", "unknown")
            summary["biotypes"][biotype] = summary["biotypes"].get(biotype, 0) + 1

            # Chromosomes
            chromosome = gene_data.get("seq_region_name", "unknown")
            summary["chromosomes"][chromosome] = summary["chromosomes"].get(chromosome, 0) + 1

            # Species
            species = gene_data.get("species", "unknown")
            summary["species_distribution"][species] = summary["species_distribution"].get(species, 0) + 1

        return summary

    def _summarize_sequence_batch(self, sequences: Dict[str, Any]) -> Dict[str, Any]:
        """Summarize batch sequence results."""
        summary = {
            "success_count": len([s for s in sequences.values() if "error" not in s]),
            "error_count": len([s for s in sequences.values() if "error" in s]),
            "sequence_lengths": []
        }

        for seq_data in sequences.values():
            if "sequence" in seq_data and seq_data["sequence"]:
                # Count non-whitespace characters in sequence
                seq_clean = ''.join(seq_data["sequence"].split())
                if seq_clean and not seq_clean.startswith(">"):
                    summary["sequence_lengths"].append(len(seq_clean))

        if summary["sequence_lengths"]:
            lengths = summary["sequence_lengths"]
            summary["length_stats"] = {
                "min": min(lengths),
                "max": max(lengths),
                "mean": sum(lengths) / len(lengths)
            }

        return summary

    def _summarize_variant_batch(self, variants: Dict[str, Any]) -> Dict[str, Any]:
        """Summarize batch variant results."""
        summary = {
            "success_count": len([v for v in variants.values() if "error" not in v]),
            "error_count": len([v for v in variants.values() if "error" in v]),
            "variant_classes": {},
            "clinical_significance": {}
        }

        for variant_data in variants.values():
            if "error" not in variant_data:
                # Variant classes
                var_class = variant_data.get("var_class", "unknown")
                summary["variant_classes"][var_class] = summary["variant_classes"].get(var_class, 0) + 1

                # Clinical significance
                clin_sig = variant_data.get("clinical_significance", [])
                for sig in clin_sig:
                    summary["clinical_significance"][sig] = summary["clinical_significance"].get(sig, 0) + 1

        return summary

    def _create_comprehensive_summary(self, gene_lookup: Dict[str, Any],
                                    sequences: Dict[str, Any],
                                    homologs: Dict[str, Any]) -> Dict[str, Any]:
        """Create comprehensive analysis summary."""
        return {
            "genes_found": gene_lookup["successful_lookups"],
            "genes_requested": gene_lookup["input_gene_count"],
            "sequences_retrieved": len([s for s in sequences.values() if "error" not in s]),
            "homologs_analyzed": len([h for h in homologs.values() if "error" not in h]),
            "overall_success_rate": gene_lookup["summary"]["success_rate"],
            "dominant_biotype": max(gene_lookup["summary"]["biotypes"].items(), key=lambda x: x[1])[0] if gene_lookup["summary"]["biotypes"] else "unknown"
        }


def main():
    """Main function with command line argument parsing."""
    parser = argparse.ArgumentParser(
        description="Batch analysis using Ensembl",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    # Batch gene lookup
    python %(prog)s --genes examples/data/example_genes.txt

    # Batch sequence retrieval
    python %(prog)s --regions examples/data/genomic_regions.txt --sequences

    # Batch variant analysis
    python %(prog)s --variants examples/data/example_variants.txt

    # Comprehensive gene analysis
    python %(prog)s --genes examples/data/example_genes.txt --comprehensive

    # Batch with custom gene list
    python %(prog)s --gene-list BRCA1,BRCA2,TP53,EGFR
        """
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
                       help="Comprehensive analysis (genes + sequences + homologs)")

    # Options
    parser.add_argument("--species", default="homo_sapiens",
                       help="Species name (default: homo_sapiens)")
    parser.add_argument("--format", choices=["json", "fasta"],
                       default="json", help="Output format for sequences")
    parser.add_argument("--max-workers", type=int, default=5,
                       help="Maximum parallel workers (default: 5)")
    parser.add_argument("--output", help="Output file path")
    parser.add_argument("--verbose", "-v", action="store_true",
                       help="Verbose output")

    args = parser.parse_args()

    # Initialize client
    client = EnsemblBatchAnalysis(max_workers=args.max_workers)

    try:
        # Read input data
        if args.genes:
            with open(args.genes, 'r') as f:
                gene_ids = [line.strip() for line in f if line.strip() and not line.startswith('#')]
        elif args.gene_list:
            gene_ids = [g.strip() for g in args.gene_list.split(',')]
        elif args.regions:
            with open(args.regions, 'r') as f:
                regions = [line.strip() for line in f if line.strip() and not line.startswith('#')]
        elif args.variants:
            with open(args.variants, 'r') as f:
                variant_ids = [line.strip() for line in f if line.strip() and not line.startswith('#')]

        # Perform operation
        if args.genes or args.gene_list:
            if args.comprehensive:
                if args.verbose:
                    print(f"Starting comprehensive analysis for {len(gene_ids)} genes...")

                result = client.comprehensive_gene_analysis(
                    gene_ids=gene_ids,
                    species=args.species
                )

                if args.verbose:
                    summary = result["summary"]
                    print(f"Analysis complete: {summary['genes_found']}/{summary['genes_requested']} genes found")

            else:
                if args.verbose:
                    print(f"Batch gene lookup for {len(gene_ids)} genes...")

                result = client.batch_gene_lookup(
                    gene_ids=gene_ids,
                    species=args.species
                )

                if args.verbose:
                    print(f"Found {result['successful_lookups']}/{result['input_gene_count']} genes")

        elif args.regions:
            if args.verbose:
                print(f"Batch processing {len(regions)} regions...")

            if args.sequences:
                result = client.batch_sequence_fetch(
                    regions=regions,
                    species=args.species,
                    format_type=args.format
                )
            else:
                # Just analyze regions (could add regulatory features, variants, etc.)
                result = {"message": "Region analysis not implemented yet", "regions": regions}

            if args.verbose and args.sequences:
                print(f"Retrieved sequences for {result['successful_fetches']}/{result['input_region_count']} regions")

        else:  # variants
            if args.verbose:
                print(f"Batch variant analysis for {len(variant_ids)} variants...")

            result = client.batch_variant_analysis(
                variant_ids=variant_ids,
                species=args.species
            )

            if args.verbose:
                print(f"Analyzed {result['successful_analyses']}/{result['input_variant_count']} variants")

        # Output results
        if args.output:
            output_path = Path(args.output)
            output_path.parent.mkdir(parents=True, exist_ok=True)

            with open(output_path, 'w') as f:
                json.dump(result, f, indent=2)
            print(f"Results saved to: {output_path}")
        else:
            print(json.dumps(result, indent=2))

    except (ValueError, RuntimeError, FileNotFoundError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nOperation cancelled", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()