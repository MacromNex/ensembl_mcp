#!/usr/bin/env python3
"""
Use Case 2: Genomic Sequence Retrieval
========================================

This script demonstrates how to retrieve DNA sequences from Ensembl using genomic coordinates
or feature IDs. It supports different output formats and repeat masking options.

Example Usage:
    python examples/use_case_2_sequence_retrieval.py --region "chr17:43044295-43125364"
    python examples/use_case_2_sequence_retrieval.py --gene BRCA1 --format fasta
    python examples/use_case_2_sequence_retrieval.py --region "1:1000000-2000000" --mask soft
"""

import argparse
import json
import sys
from pathlib import Path
import requests
from typing import Dict, Any, Optional


class EnsemblSequenceRetrieval:
    """Client for retrieving sequences from Ensembl REST API."""

    def __init__(self):
        self.base_url = "https://rest.ensembl.org"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Ensembl-MCP-Client/1.0.0'
        })

    def get_sequence(self, region: str, species: str = "homo_sapiens",
                    format_type: str = "fasta", mask: Optional[str] = None,
                    multiple_sequences: bool = False) -> Dict[str, Any]:
        """
        Get DNA sequence for genomic coordinates or gene/transcript ID.

        Args:
            region: Genomic region (chr:start-end) or feature ID
            species: Species name (default: homo_sapiens)
            format_type: Output format (json, fasta)
            mask: Repeat masking type (hard, soft)
            multiple_sequences: Return multiple sequences if applicable

        Returns:
            Sequence data as dictionary
        """
        # Determine if region is coordinates or feature ID
        if ":" in region and "-" in region:
            # Genomic coordinates
            url = f"{self.base_url}/sequence/region/{species}/{region}"
        else:
            # Feature ID
            url = f"{self.base_url}/sequence/id/{region}"

        params = {"content-type": "application/json" if format_type == "json" else "text/x-fasta"}

        if mask:
            params["mask"] = mask
        if multiple_sequences:
            params["multiple_sequences"] = "1"

        try:
            response = self.session.get(url, params=params)
            response.raise_for_status()

            if format_type == "json":
                return response.json()
            else:
                return {"sequence": response.text, "format": format_type}

        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                raise ValueError(f"Region/feature '{region}' not found for species '{species}'")
            else:
                raise RuntimeError(f"API error: {e.response.status_code} - {e.response.text}")
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"Network error: {str(e)}")

    def get_cds_sequence(self, transcript_id: str, species: str = "homo_sapiens",
                        format_type: str = "fasta") -> Dict[str, Any]:
        """
        Get coding sequence (CDS) for a transcript.

        Args:
            transcript_id: Ensembl transcript ID
            species: Species name (default: homo_sapiens)
            format_type: Output format (json, fasta)

        Returns:
            CDS sequence data as dictionary
        """
        url = f"{self.base_url}/sequence/id/{transcript_id}"
        params = {
            "content-type": "application/json" if format_type == "json" else "text/x-fasta",
            "type": "cds"
        }

        try:
            response = self.session.get(url, params=params)
            response.raise_for_status()

            if format_type == "json":
                return response.json()
            else:
                return {"sequence": response.text, "format": format_type}

        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"CDS retrieval error: {str(e)}")

    def translate_sequence(self, sequence: str, genetic_code: int = 1) -> Dict[str, Any]:
        """
        Translate DNA sequence to protein sequence.

        Args:
            sequence: DNA sequence to translate
            genetic_code: Genetic code table (default: 1 for standard)

        Returns:
            Translation result as dictionary
        """
        # Clean up sequence (remove whitespace and convert to uppercase)
        clean_sequence = ''.join(sequence.split()).upper()

        # Validate sequence contains only valid DNA bases
        valid_bases = set("ATCGN")
        if not set(clean_sequence).issubset(valid_bases):
            invalid_chars = set(clean_sequence) - valid_bases
            raise ValueError(f"Invalid DNA bases found: {invalid_chars}")

        # Simple translation (could use BioPython for more accuracy)
        codon_table = {
            'TTT': 'F', 'TTC': 'F', 'TTA': 'L', 'TTG': 'L',
            'TCT': 'S', 'TCC': 'S', 'TCA': 'S', 'TCG': 'S',
            'TAT': 'Y', 'TAC': 'Y', 'TAA': '*', 'TAG': '*',
            'TGT': 'C', 'TGC': 'C', 'TGA': '*', 'TGG': 'W',
            'CTT': 'L', 'CTC': 'L', 'CTA': 'L', 'CTG': 'L',
            'CCT': 'P', 'CCC': 'P', 'CCA': 'P', 'CCG': 'P',
            'CAT': 'H', 'CAC': 'H', 'CAA': 'Q', 'CAG': 'Q',
            'CGT': 'R', 'CGC': 'R', 'CGA': 'R', 'CGG': 'R',
            'ATT': 'I', 'ATC': 'I', 'ATA': 'I', 'ATG': 'M',
            'ACT': 'T', 'ACC': 'T', 'ACA': 'T', 'ACG': 'T',
            'AAT': 'N', 'AAC': 'N', 'AAA': 'K', 'AAG': 'K',
            'AGT': 'S', 'AGC': 'S', 'AGA': 'R', 'AGG': 'R',
            'GTT': 'V', 'GTC': 'V', 'GTA': 'V', 'GTG': 'V',
            'GCT': 'A', 'GCC': 'A', 'GCA': 'A', 'GCG': 'A',
            'GAT': 'D', 'GAC': 'D', 'GAA': 'E', 'GAG': 'E',
            'GGT': 'G', 'GGC': 'G', 'GGA': 'G', 'GGG': 'G',
        }

        protein = ""
        for i in range(0, len(clean_sequence) - 2, 3):
            codon = clean_sequence[i:i+3]
            if len(codon) == 3:
                amino_acid = codon_table.get(codon, 'X')
                protein += amino_acid

        return {
            "input_sequence": clean_sequence,
            "protein_sequence": protein,
            "genetic_code": genetic_code,
            "length": len(protein),
            "stop_codons": protein.count('*')
        }

    def batch_sequence_fetch(self, regions: list, species: str = "homo_sapiens",
                           format_type: str = "fasta") -> Dict[str, Any]:
        """
        Fetch sequences for multiple regions or features.

        Args:
            regions: List of regions or feature IDs (max 50)
            species: Species name (default: homo_sapiens)
            format_type: Output format (json, fasta)

        Returns:
            Batch sequence data as dictionary
        """
        if len(regions) > 50:
            raise ValueError("Maximum 50 regions allowed per batch")

        results = {}
        for region in regions:
            try:
                result = self.get_sequence(region, species, format_type)
                results[region] = result
            except Exception as e:
                results[region] = {"error": str(e)}

        if results and all(isinstance(v, dict) and "error" in v for v in results.values()):
            raise RuntimeError(
                f"All {len(results)} items failed; first error: "
                f"{next(iter(results.values()))['error']}"
            )

        return results


def main():
    """Main function with command line argument parsing."""
    parser = argparse.ArgumentParser(
        description="Retrieve DNA sequences from Ensembl",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    # Get sequence for genomic region
    python %(prog)s --region "chr17:43044295-43125364"

    # Get gene sequence
    python %(prog)s --gene BRCA1 --format fasta

    # Get sequence with soft masking
    python %(prog)s --region "1:1000000-2000000" --mask soft

    # Get CDS sequence for transcript
    python %(prog)s --cds ENST00000380152

    # Translate DNA sequence to protein
    python %(prog)s --translate ATGAAACGCTAA

    # Batch fetch multiple regions
    python %(prog)s --batch examples/data/regions.txt
        """
    )

    # Main operation
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--region", help="Genomic region (chr:start-end)")
    group.add_argument("--gene", help="Gene ID or symbol")
    group.add_argument("--cds", help="Transcript ID for CDS sequence")
    group.add_argument("--translate", help="DNA sequence to translate")
    group.add_argument("--batch", help="File with list of regions (one per line)")

    # Options
    parser.add_argument("--species", default="homo_sapiens",
                       help="Species name (default: homo_sapiens)")
    parser.add_argument("--format", choices=["json", "fasta"],
                       default="fasta", help="Output format")
    parser.add_argument("--mask", choices=["hard", "soft"],
                       help="Repeat masking type")
    parser.add_argument("--multiple", action="store_true",
                       help="Return multiple sequences if applicable")
    parser.add_argument("--genetic-code", type=int, default=1,
                       help="Genetic code table for translation (default: 1)")
    parser.add_argument("--output", help="Output file path")
    parser.add_argument("--verbose", "-v", action="store_true",
                       help="Verbose output")

    args = parser.parse_args()

    # Initialize client
    client = EnsemblSequenceRetrieval()

    try:
        # Perform operation
        if args.region:
            if args.verbose:
                print(f"Retrieving sequence for region: {args.region}")

            result = client.get_sequence(
                region=args.region,
                species=args.species,
                format_type=args.format,
                mask=args.mask,
                multiple_sequences=args.multiple
            )

        elif args.gene:
            if args.verbose:
                print(f"Retrieving sequence for gene: {args.gene}")

            result = client.get_sequence(
                region=args.gene,
                species=args.species,
                format_type=args.format,
                mask=args.mask
            )

        elif args.cds:
            if args.verbose:
                print(f"Retrieving CDS sequence for transcript: {args.cds}")

            result = client.get_cds_sequence(
                transcript_id=args.cds,
                species=args.species,
                format_type=args.format
            )

        elif args.translate:
            if args.verbose:
                print(f"Translating sequence: {args.translate[:50]}...")

            result = client.translate_sequence(
                sequence=args.translate,
                genetic_code=args.genetic_code
            )

        else:  # batch
            if args.verbose:
                print(f"Batch retrieving sequences from: {args.batch}")

            # Read regions from file
            regions = []
            with open(args.batch, 'r') as f:
                regions = [line.strip() for line in f if line.strip()]

            result = client.batch_sequence_fetch(
                regions=regions,
                species=args.species,
                format_type=args.format
            )

        # Output results
        if args.output:
            output_path = Path(args.output)
            output_path.parent.mkdir(parents=True, exist_ok=True)

            if args.format == "json" or args.translate:
                with open(output_path, 'w') as f:
                    json.dump(result, f, indent=2)
                print(f"Results saved to: {output_path}")
            else:
                with open(output_path, 'w') as f:
                    f.write(result.get("sequence", ""))
                print(f"Sequence saved to: {output_path}")
        else:
            if args.format == "json" or args.translate:
                print(json.dumps(result, indent=2))
            else:
                print(result.get("sequence", ""))

    except (ValueError, RuntimeError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except FileNotFoundError as e:
        print(f"File not found: {e}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nOperation cancelled", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()