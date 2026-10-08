#!/usr/bin/env python3
"""
Use Case 4: Variant Annotation and Effect Prediction
====================================================

This script demonstrates how to retrieve genetic variants in genomic regions
and predict their consequences on genes and transcripts using Ensembl's variant data.

Example Usage:
    python examples/use_case_4_variant_annotation.py --region "chr17:43044295-43125364"
    python examples/use_case_4_variant_annotation.py --variants rs2234693,rs4773857
    python examples/use_case_4_variant_annotation.py --region "1:1000000-2000000" --consequences
"""

import argparse
import json
import sys
from pathlib import Path
import requests
from typing import Dict, Any, Optional, List


class EnsemblVariantAnnotation:
    """Client for variant annotation using Ensembl REST API."""

    def __init__(self):
        self.base_url = "https://rest.ensembl.org"
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json',
            'User-Agent': 'Ensembl-MCP-Client/1.0.0'
        })

    def get_variants(self, region: str, species: str = "homo_sapiens",
                    format_type: str = "json", consequence_types: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Get genetic variants in a genomic region.

        Args:
            region: Genomic region (chr:start-end)
            species: Species name (default: homo_sapiens)
            format_type: Output format; the Ensembl /variation endpoint only supports 'json'
            consequence_types: Filter by consequence types

        Returns:
            Variant data as dictionary
        """
        # Ensembl exposes variants-in-region via /overlap (the /variation/region
        # path does not exist and returns "species 'region'"). consequence_types
        # is applied client-side because /overlap has no consequence_type param.
        url = f"{self.base_url}/overlap/region/{species}/{region}"
        params = {"feature": "variation", "content-type": "application/json"}

        try:
            response = self.session.get(url, params=params)
            response.raise_for_status()

            result = response.json()

            if consequence_types:
                wanted = set(consequence_types)
                result = [v for v in result if v.get("consequence_type") in wanted]

            # Process and summarize variants
            processed_result = {
                "region": region,
                "species": species,
                "total_variants": len(result),
                "variants": result,
                "summary": self._summarize_variants(result)
            }

            return processed_result

        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                raise ValueError(f"Region '{region}' not found for species '{species}'")
            else:
                raise RuntimeError(f"API error: {e.response.status_code} - {e.response.text}")
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"Network error: {str(e)}")

    def get_variant_consequences(self, variants: List[str], species: str = "homo_sapiens") -> Dict[str, Any]:
        """
        Predict consequences of variants on genes and transcripts.

        Args:
            variants: Variant IDs or HGVS notation
            species: Species name (default: homo_sapiens)

        Returns:
            Variant consequences as dictionary
        """
        # For batch variant consequence prediction, we'll use the VEP endpoint
        url = f"{self.base_url}/vep/{species}/id"

        # Prepare data for POST request
        data = {"ids": variants}

        try:
            response = self.session.post(url, json=data)
            response.raise_for_status()

            result = response.json()

            # Process consequences
            processed_result = {
                "input_variants": variants,
                "species": species,
                "predictions": result,
                "summary": self._summarize_consequences(result)
            }

            return processed_result

        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"Variant consequence prediction error: {str(e)}")

    def analyze_variant_by_id(self, variant_id: str, species: str = "homo_sapiens") -> Dict[str, Any]:
        """
        Analyze a specific variant by its ID (e.g., rs number).

        Args:
            variant_id: Variant ID (e.g., rs2234693)
            species: Species name (default: homo_sapiens)

        Returns:
            Detailed variant analysis as dictionary
        """
        url = f"{self.base_url}/variation/{species}/{variant_id}"
        params = {"pops": "1", "population_genotypes": "1"}

        try:
            response = self.session.get(url, params=params)
            response.raise_for_status()

            result = response.json()

            # Extract key information
            processed_result = {
                "variant_id": variant_id,
                "species": species,
                "name": result.get("name"),
                "source": result.get("source"),
                "var_class": result.get("var_class"),
                "ancestral_allele": result.get("ancestral_allele"),
                "minor_allele": result.get("minor_allele"),
                "MAF": result.get("MAF"),
                "clinical_significance": result.get("clinical_significance", []),
                "synonyms": result.get("synonyms", []),
                "mappings": result.get("mappings", []),
                "phenotypes": result.get("phenotypes", []),
                "populations": result.get("populations", []),
                "raw_data": result
            }

            # Analyze mappings for genomic context
            if processed_result["mappings"]:
                mapping = processed_result["mappings"][0]
                processed_result["genomic_location"] = {
                    "chromosome": mapping.get("seq_region_name"),
                    "start": mapping.get("start"),
                    "end": mapping.get("end"),
                    "strand": mapping.get("strand"),
                    "assembly": mapping.get("assembly_name"),
                    "allele_string": mapping.get("allele_string")
                }

            return processed_result

        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"Variant analysis error: {str(e)}")

    def _summarize_variants(self, variants: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Summarize variant data for overview."""
        summary = {
            "total_count": len(variants),
            "variant_classes": {},
            "consequence_types": {},
            "sources": {},
            "chromosomes": {},
            "allele_frequencies": []
        }

        for variant in variants:
            # Variant class distribution
            var_class = variant.get("var_class") or variant.get("feature_type") or "unknown"
            summary["variant_classes"][var_class] = summary["variant_classes"].get(var_class, 0) + 1

            # Consequence types
            most_severe = variant.get("consequence_type") or variant.get("most_severe_consequence")
            if most_severe:
                summary["consequence_types"][most_severe] = summary["consequence_types"].get(most_severe, 0) + 1

            # Sources
            source = variant.get("source", "unknown")
            summary["sources"][source] = summary["sources"].get(source, 0) + 1

            # Chromosomes
            chromosome = variant.get("seq_region_name", "unknown")
            summary["chromosomes"][chromosome] = summary["chromosomes"].get(chromosome, 0) + 1

            # Allele frequency
            maf = variant.get("MAF")
            if maf is not None:
                summary["allele_frequencies"].append(maf)

        # Calculate MAF statistics
        if summary["allele_frequencies"]:
            mafs = summary["allele_frequencies"]
            summary["maf_stats"] = {
                "min": min(mafs),
                "max": max(mafs),
                "mean": sum(mafs) / len(mafs),
                "count": len(mafs)
            }

        return summary

    def _summarize_consequences(self, consequence_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Summarize variant consequence predictions."""
        summary = {
            "total_predictions": len(consequence_data),
            "consequence_terms": {},
            "impact_levels": {},
            "gene_consequences": {},
            "transcript_consequences": 0
        }

        for prediction in consequence_data:
            transcript_consequences = prediction.get("transcript_consequences", [])
            summary["transcript_consequences"] += len(transcript_consequences)

            for tc in transcript_consequences:
                # Consequence terms
                for consequence in tc.get("consequence_terms", []):
                    summary["consequence_terms"][consequence] = summary["consequence_terms"].get(consequence, 0) + 1

                # Impact levels
                impact = tc.get("impact")
                if impact:
                    summary["impact_levels"][impact] = summary["impact_levels"].get(impact, 0) + 1

                # Gene consequences
                gene_id = tc.get("gene_id")
                if gene_id:
                    summary["gene_consequences"][gene_id] = summary["gene_consequences"].get(gene_id, 0) + 1

        return summary

    def filter_variants_by_consequence(self, variants_data: Dict[str, Any],
                                     consequence_filter: List[str]) -> Dict[str, Any]:
        """Filter variants by consequence type."""
        filtered_variants = []

        for variant in variants_data["variants"]:
            most_severe = variant.get("consequence_type") or variant.get("most_severe_consequence")
            if most_severe and most_severe in consequence_filter:
                filtered_variants.append(variant)

        return {
            "region": variants_data["region"],
            "species": variants_data["species"],
            "filter_applied": consequence_filter,
            "total_variants_before_filter": len(variants_data["variants"]),
            "total_variants_after_filter": len(filtered_variants),
            "variants": filtered_variants,
            "summary": self._summarize_variants(filtered_variants)
        }


def main():
    """Main function with command line argument parsing."""
    parser = argparse.ArgumentParser(
        description="Variant annotation using Ensembl",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    # Get variants in genomic region
    python %(prog)s --region "chr17:43044295-43125364"

    # Predict consequences for specific variants
    python %(prog)s --variants rs2234693,rs4773857 --consequences

    # Analyze specific variant by ID
    python %(prog)s --analyze rs4773857

    # Filter variants by consequence type
    python %(prog)s --region "1:1000000-2000000" --filter-consequence missense_variant

    # Get high-impact variants only
    python %(prog)s --region "chr1:1000000-5000000" --filter-consequence stop_gained,frameshift_variant
        """
    )

    # Main operation
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--region", help="Genomic region (chr:start-end)")
    group.add_argument("--variants", help="Comma-separated variant IDs")
    group.add_argument("--analyze", help="Single variant ID to analyze in detail")

    # Options
    parser.add_argument("--species", default="homo_sapiens",
                       help="Species name (default: homo_sapiens)")
    parser.add_argument("--format", choices=["json"], default="json",
                       help="Output format (Ensembl /variation supports json only)")
    parser.add_argument("--consequences", action="store_true",
                       help="Predict variant consequences (with --variants)")
    parser.add_argument("--filter-consequence",
                       help="Filter variants by consequence types (comma-separated)")
    parser.add_argument("--output", help="Output file path")
    parser.add_argument("--verbose", "-v", action="store_true",
                       help="Verbose output")

    args = parser.parse_args()

    # Initialize client
    client = EnsemblVariantAnnotation()

    try:
        # Perform operation
        if args.region:
            if args.verbose:
                print(f"Retrieving variants in region: {args.region}")

            # Parse consequence filter if provided
            consequence_filter = None
            if args.filter_consequence:
                consequence_filter = [c.strip() for c in args.filter_consequence.split(",")]

            result = client.get_variants(
                region=args.region,
                species=args.species,
                format_type=args.format,
                consequence_types=consequence_filter
            )

            # Apply additional filtering if specified
            if args.filter_consequence and not consequence_filter:
                filter_list = [c.strip() for c in args.filter_consequence.split(",")]
                result = client.filter_variants_by_consequence(result, filter_list)

            if args.verbose:
                print(f"Found {result['total_variants']} variants")
                if "summary" in result:
                    print(f"Variant classes: {list(result['summary']['variant_classes'].keys())}")

        elif args.variants:
            variant_list = [v.strip() for v in args.variants.split(",")]

            if args.consequences:
                if args.verbose:
                    print(f"Predicting consequences for variants: {variant_list}")

                result = client.get_variant_consequences(
                    variants=variant_list,
                    species=args.species
                )

                if args.verbose:
                    print(f"Got predictions for {result['summary']['total_predictions']} variants")
            else:
                # Get basic variant information
                if args.verbose:
                    print(f"Analyzing variants: {variant_list}")

                results = {}
                for variant_id in variant_list:
                    try:
                        variant_data = client.analyze_variant_by_id(variant_id, args.species)
                        results[variant_id] = variant_data
                    except Exception as e:
                        results[variant_id] = {"error": str(e)}

                if results and all("error" in v for v in results.values()):
                    raise RuntimeError(
                        f"All {len(results)} variants failed; first error: "
                        f"{next(iter(results.values()))['error']}"
                    )

                result = {
                    "variants_analyzed": variant_list,
                    "species": args.species,
                    "results": results
                }

        else:  # analyze single variant
            if args.verbose:
                print(f"Analyzing variant: {args.analyze}")

            result = client.analyze_variant_by_id(
                variant_id=args.analyze,
                species=args.species
            )

            if args.verbose:
                print(f"Variant class: {result.get('var_class', 'N/A')}")
                if result.get("clinical_significance"):
                    print(f"Clinical significance: {result['clinical_significance']}")

        # Output results
        if args.output:
            output_path = Path(args.output)
            output_path.parent.mkdir(parents=True, exist_ok=True)

            with open(output_path, 'w') as f:
                json.dump(result, f, indent=2)
            print(f"Results saved to: {output_path}")
        else:
            print(json.dumps(result, indent=2))

    except (ValueError, RuntimeError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nOperation cancelled", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()