#!/usr/bin/env python3
"""
Use Case 5: Regulatory Feature Analysis
=======================================

This script demonstrates how to retrieve regulatory elements like enhancers,
promoters, and transcription factor binding sites from Ensembl's regulatory data.

Example Usage:
    python examples/use_case_5_regulatory_features.py --region "chr17:43044295-43125364"
    python examples/use_case_5_regulatory_features.py --region "chr1:1000000-2000000" --feature-type enhancer
    python examples/use_case_5_regulatory_features.py --region "chr6:28000000-30000000" --cell-type GM12878
"""

import argparse
import json
import sys
from pathlib import Path
import requests
from typing import Dict, Any, Optional, List


class EnsemblRegulatoryAnalysis:
    """Client for regulatory feature analysis using Ensembl REST API."""

    def __init__(self):
        self.base_url = "https://rest.ensembl.org"
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json',
            'User-Agent': 'Ensembl-MCP-Client/1.0.0'
        })

    def get_regulatory_features(self, region: str, species: str = "homo_sapiens",
                              feature_type: Optional[str] = None,
                              cell_type: Optional[str] = None) -> Dict[str, Any]:
        """
        Get regulatory elements in genomic region.

        Args:
            region: Genomic region (chr:start-end)
            species: Species name (default: homo_sapiens)
            feature_type: Regulatory feature type filter
            cell_type: Cell type context filter

        Returns:
            Regulatory feature data as dictionary
        """
        # /regulatory/species/... does not exist; use the /overlap endpoint.
        # It cannot filter by feature_type/cell_type, so filter client-side
        # (feature_type matches the "description" field, e.g. "enhancer").
        url = f"{self.base_url}/overlap/region/{species}/{region}"
        params = {"feature": "regulatory", "content-type": "application/json"}

        try:
            response = self.session.get(url, params=params)
            response.raise_for_status()

            result = response.json()
            if feature_type:
                wanted = feature_type.lower()
                result = [f for f in result if wanted in (f.get("description") or "").lower()]

            # Process and summarize regulatory features
            processed_result = {
                "region": region,
                "species": species,
                "filter_feature_type": feature_type,
                "filter_cell_type": cell_type,
                "total_features": len(result),
                "features": result,
                "summary": self._summarize_regulatory_features(result)
            }

            return processed_result

        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                raise ValueError(f"Region '{region}' not found for species '{species}'")
            else:
                raise RuntimeError(f"API error: {e.response.status_code} - {e.response.text}")
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"Network error: {str(e)}")

    def get_motif_features(self, region: str, species: str = "homo_sapiens",
                          binding_matrix: Optional[str] = None) -> Dict[str, Any]:
        """
        Get transcription factor binding motifs in genomic region.

        Args:
            region: Genomic region (chr:start-end)
            species: Species name (default: homo_sapiens)
            binding_matrix: Specific binding matrix filter

        Returns:
            Motif feature data as dictionary
        """
        # /regulatory/species/... does not exist; motif features come from
        # /overlap with feature=motif. binding_matrix is filtered client-side.
        url = f"{self.base_url}/overlap/region/{species}/{region}"
        params = {"feature": "motif", "content-type": "application/json"}

        try:
            response = self.session.get(url, params=params)
            response.raise_for_status()

            result = response.json()
            if binding_matrix:
                result = [m for m in result if m.get("binding_matrix_stable_id") == binding_matrix]

            # Process motif data
            processed_result = {
                "region": region,
                "species": species,
                "binding_matrix_filter": binding_matrix,
                "total_motifs": len(result),
                "motifs": result,
                "summary": self._summarize_motif_features(result)
            }

            return processed_result

        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"Motif retrieval error: {str(e)}")

    def analyze_regulatory_landscape(self, region: str, species: str = "homo_sapiens") -> Dict[str, Any]:
        """
        Comprehensive regulatory landscape analysis.

        Args:
            region: Genomic region (chr:start-end)
            species: Species name (default: homo_sapiens)

        Returns:
            Comprehensive regulatory analysis
        """
        try:
            # Get all regulatory features
            reg_features = self.get_regulatory_features(region, species)

            # Get motif features
            try:
                motif_features = self.get_motif_features(region, species)
            except Exception as e:
                motif_features = {"error": str(e), "motifs": [], "summary": {}}

            # Combine analysis
            landscape = {
                "region": region,
                "species": species,
                "regulatory_features": reg_features,
                "motif_features": motif_features,
                "integrated_summary": self._create_integrated_summary(reg_features, motif_features)
            }

            return landscape

        except Exception as e:
            raise RuntimeError(f"Regulatory landscape analysis error: {str(e)}")

    def _summarize_regulatory_features(self, features: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Summarize regulatory feature data."""
        summary = {
            "total_count": len(features),
            "feature_types": {},
            "activity_levels": {},
            "chromosomes": {},
            "size_distribution": []
        }

        for feature in features:
            # Feature types
            feature_type = feature.get("description") or feature.get("feature_type", "unknown")
            summary["feature_types"][feature_type] = summary["feature_types"].get(feature_type, 0) + 1

            # Activity levels
            activity = feature.get("activity", "unknown")
            summary["activity_levels"][activity] = summary["activity_levels"].get(activity, 0) + 1

            # Chromosomes
            chromosome = feature.get("seq_region_name", "unknown")
            summary["chromosomes"][chromosome] = summary["chromosomes"].get(chromosome, 0) + 1

            # Size distribution
            start = feature.get("start")
            end = feature.get("end")
            if start and end:
                size = end - start + 1
                summary["size_distribution"].append(size)

        # Calculate size statistics
        if summary["size_distribution"]:
            sizes = summary["size_distribution"]
            summary["size_stats"] = {
                "min": min(sizes),
                "max": max(sizes),
                "mean": sum(sizes) / len(sizes),
                "median": sorted(sizes)[len(sizes) // 2]
            }

        return summary

    def _summarize_motif_features(self, motifs: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Summarize transcription factor binding motif data."""
        summary = {
            "total_count": len(motifs),
            "binding_matrices": {},
            "transcription_factors": {},
            "score_distribution": []
        }

        for motif in motifs:
            # Binding matrices
            binding_matrix = motif.get("binding_matrix_stable_id", "unknown")
            summary["binding_matrices"][binding_matrix] = summary["binding_matrices"].get(binding_matrix, 0) + 1

            # Transcription factors
            tf_name = (motif.get("transcription_factor_complex")
                       or motif.get("transcription_factor") or "unknown")
            summary["transcription_factors"][tf_name] = summary["transcription_factors"].get(tf_name, 0) + 1

            # Score distribution
            score = motif.get("score")
            if score is not None:
                summary["score_distribution"].append(score)

        # Calculate score statistics
        if summary["score_distribution"]:
            scores = summary["score_distribution"]
            summary["score_stats"] = {
                "min": min(scores),
                "max": max(scores),
                "mean": sum(scores) / len(scores)
            }

        return summary

    def _create_integrated_summary(self, reg_features: Dict[str, Any],
                                  motif_features: Dict[str, Any]) -> Dict[str, Any]:
        """Create integrated summary of regulatory landscape."""
        integrated = {
            "total_regulatory_elements": reg_features.get("total_features", 0),
            "total_tf_motifs": motif_features.get("total_motifs", 0),
            "regulatory_density": 0,
            "motif_density": 0,
            "feature_overlap": {}
        }

        # Calculate densities (features per kb)
        region = reg_features["region"]
        if ":" in region and "-" in region:
            try:
                _, coords = region.split(":")
                start, end = map(int, coords.split("-"))
                region_size_kb = (end - start + 1) / 1000

                integrated["regulatory_density"] = integrated["total_regulatory_elements"] / region_size_kb
                integrated["motif_density"] = integrated["total_tf_motifs"] / region_size_kb
                integrated["region_size_kb"] = region_size_kb
            except:
                pass

        # Feature type distributions
        reg_summary = reg_features.get("summary", {})
        motif_summary = motif_features.get("summary", {})

        integrated["top_regulatory_types"] = dict(sorted(
            reg_summary.get("feature_types", {}).items(),
            key=lambda x: x[1], reverse=True
        )[:5])

        integrated["top_transcription_factors"] = dict(sorted(
            motif_summary.get("transcription_factors", {}).items(),
            key=lambda x: x[1], reverse=True
        )[:10])

        return integrated


def main():
    """Main function with command line argument parsing."""
    parser = argparse.ArgumentParser(
        description="Regulatory feature analysis using Ensembl",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    # Get all regulatory features in region
    python %(prog)s --region "chr17:43044295-43125364"

    # Get enhancers only
    python %(prog)s --region "chr1:1000000-2000000" --feature-type enhancer

    # Get cell-type specific features
    python %(prog)s --region "chr6:28000000-30000000" --cell-type GM12878

    # Get transcription factor binding motifs
    python %(prog)s --region "chr17:43044295-43125364" --motifs

    # Comprehensive regulatory landscape analysis
    python %(prog)s --region "chr1:1000000-2000000" --landscape
        """
    )

    # Main operation
    parser.add_argument("--region", required=True, help="Genomic region (chr:start-end)")

    # Analysis type
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--motifs", action="store_true",
                      help="Get transcription factor binding motifs")
    group.add_argument("--landscape", action="store_true",
                      help="Comprehensive regulatory landscape analysis")

    # Options
    parser.add_argument("--species", default="homo_sapiens",
                       help="Species name (default: homo_sapiens)")
    parser.add_argument("--feature-type",
                       help="Regulatory feature type filter (enhancer, promoter, etc.)")
    parser.add_argument("--cell-type",
                       help="Cell type context filter")
    parser.add_argument("--binding-matrix",
                       help="Specific binding matrix for motif search")
    parser.add_argument("--output", help="Output file path")
    parser.add_argument("--verbose", "-v", action="store_true",
                       help="Verbose output")

    args = parser.parse_args()

    # Initialize client
    client = EnsemblRegulatoryAnalysis()

    try:
        # Perform operation
        if args.motifs:
            if args.verbose:
                print(f"Retrieving transcription factor motifs in region: {args.region}")

            result = client.get_motif_features(
                region=args.region,
                species=args.species,
                binding_matrix=args.binding_matrix
            )

            if args.verbose:
                print(f"Found {result['total_motifs']} motifs")

        elif args.landscape:
            if args.verbose:
                print(f"Analyzing regulatory landscape for region: {args.region}")

            result = client.analyze_regulatory_landscape(
                region=args.region,
                species=args.species
            )

            if args.verbose:
                integrated = result["integrated_summary"]
                print(f"Regulatory elements: {integrated['total_regulatory_elements']}")
                print(f"TF motifs: {integrated['total_tf_motifs']}")

        else:
            if args.verbose:
                print(f"Retrieving regulatory features in region: {args.region}")

            result = client.get_regulatory_features(
                region=args.region,
                species=args.species,
                feature_type=args.feature_type,
                cell_type=args.cell_type
            )

            if args.verbose:
                print(f"Found {result['total_features']} regulatory features")
                if result["summary"]["feature_types"]:
                    print(f"Feature types: {list(result['summary']['feature_types'].keys())}")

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