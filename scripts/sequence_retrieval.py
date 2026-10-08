#!/usr/bin/env python3
"""
Script: sequence_retrieval.py
Description: Retrieve DNA sequences from Ensembl REST API with translation capabilities

Original Use Case: examples/use_case_2_sequence_retrieval.py
Dependencies Removed: None (already minimal)

Usage:
    python scripts/sequence_retrieval.py --region "chr17:43044295-43125364" --output results/sequence.fasta

Example:
    python scripts/sequence_retrieval.py --translate ATGAAACGCTAA --output results/translation.json
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
import json
from pathlib import Path
from typing import Dict, Any, Optional, Union, List
import requests

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
DEFAULT_CONFIG = {
    "base_url": "https://rest.ensembl.org",
    "species": "homo_sapiens",
    "timeout": 30,
    "user_agent": "Ensembl-MCP-Client/1.0.0",
    "default_format": "fasta",
    "max_batch_size": 50,
    "genetic_code": 1
}

# Standard genetic code table
CODON_TABLE = {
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

# ==============================================================================
# Core Functions (main logic extracted from use case)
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

def run_sequence_retrieval(
    region: Optional[str] = None,
    gene_id: Optional[str] = None,
    transcript_id: Optional[str] = None,
    dna_sequence: Optional[str] = None,
    batch_file: Optional[Union[str, Path]] = None,
    species: str = "homo_sapiens",
    format_type: str = "fasta",
    mask: Optional[str] = None,
    multiple_sequences: bool = False,
    genetic_code: int = 1,
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Retrieve DNA sequences or translate sequences using Ensembl REST API.

    Args:
        region: Genomic region (chr:start-end)
        gene_id: Gene ID or symbol
        transcript_id: Transcript ID for CDS sequence
        dna_sequence: DNA sequence to translate
        batch_file: File with list of regions (one per line)
        species: Species name (default: homo_sapiens)
        format_type: Output format (json, fasta)
        mask: Repeat masking type (hard, soft)
        multiple_sequences: Return multiple sequences if applicable
        genetic_code: Genetic code table for translation
        output_file: Path to save output (optional)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - result: Main computation result
            - output_file: Path to output file (if saved)
            - metadata: Execution metadata

    Example:
        >>> result = run_sequence_retrieval(region="chr17:43044295-43125364", output_file="seq.fasta")
        >>> print(result['metadata']['operation_type'])
    """
    # Setup
    config = _merge_config(config, kwargs)

    # Determine operation type
    operation_types = [region, gene_id, transcript_id, dna_sequence, batch_file]
    if sum(1 for op in operation_types if op is not None) != 1:
        raise ValueError("Exactly one operation must be specified: region, gene_id, transcript_id, dna_sequence, or batch_file")

    # Core processing
    try:
        if dna_sequence:
            result = _translate_sequence(dna_sequence, genetic_code)
            operation_type = "translate"
        elif batch_file:
            result = _batch_sequence_fetch(batch_file, species, format_type, config)
            operation_type = "batch"
        else:
            # Initialize HTTP session for API calls
            session = requests.Session()
            session.headers.update({
                'User-Agent': config['user_agent']
            })

            try:
                if region:
                    result = _get_sequence(session, region, species, format_type, mask, multiple_sequences, config)
                    operation_type = "region"
                elif gene_id:
                    result = _get_sequence(session, gene_id, species, format_type, mask, multiple_sequences, config)
                    operation_type = "gene"
                elif transcript_id:
                    result = _get_cds_sequence(session, transcript_id, species, format_type, config)
                    operation_type = "cds"
            finally:
                session.close()

    except requests.exceptions.RequestException as e:
        raise RuntimeError(f"Network error: {str(e)}")

    # Save output if requested
    output_path = None
    if output_file:
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        if format_type == "json" or operation_type == "translate":
            with open(output_path, 'w') as f:
                json.dump(result, f, indent=2)
        else:
            content = result.get("sequence", "") if isinstance(result, dict) else str(result)
            with open(output_path, 'w') as f:
                f.write(content)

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


def _get_sequence(session: requests.Session, region: str, species: str,
                  format_type: str, mask: Optional[str], multiple_sequences: bool,
                  config: Dict[str, Any]) -> Dict[str, Any]:
    """Get DNA sequence for genomic coordinates or gene/transcript ID."""
    # Determine if region is coordinates or feature ID
    if ":" in region and "-" in region:
        # Genomic coordinates
        url = f"{config['base_url']}/sequence/region/{species}/{region}"
    else:
        # Feature ID
        url = f"{config['base_url']}/sequence/id/{region}"

    params = {"content-type": "application/json" if format_type == "json" else "text/x-fasta"}

    if mask:
        params["mask"] = mask
    if multiple_sequences:
        params["multiple_sequences"] = "1"

    try:
        response = session.get(url, params=params, timeout=config['timeout'])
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


def _get_cds_sequence(session: requests.Session, transcript_id: str, species: str,
                      format_type: str, config: Dict[str, Any]) -> Dict[str, Any]:
    """Get coding sequence (CDS) for a transcript."""
    url = f"{config['base_url']}/sequence/id/{transcript_id}"
    params = {
        "content-type": "application/json" if format_type == "json" else "text/x-fasta",
        "type": "cds"
    }

    response = session.get(url, params=params, timeout=config['timeout'])
    response.raise_for_status()

    if format_type == "json":
        return response.json()
    else:
        return {"sequence": response.text, "format": format_type}


def _translate_sequence(sequence: str, genetic_code: int = 1) -> Dict[str, Any]:
    """Translate DNA sequence to protein sequence."""
    # Clean up sequence (remove whitespace and convert to uppercase)
    clean_sequence = ''.join(sequence.split()).upper()

    # Validate sequence contains only valid DNA bases
    valid_bases = set("ATCGN")
    if not set(clean_sequence).issubset(valid_bases):
        invalid_chars = set(clean_sequence) - valid_bases
        raise ValueError(f"Invalid DNA bases found: {invalid_chars}")

    # Translate using codon table
    protein = ""
    for i in range(0, len(clean_sequence) - 2, 3):
        codon = clean_sequence[i:i+3]
        if len(codon) == 3:
            amino_acid = CODON_TABLE.get(codon, 'X')
            protein += amino_acid

    return {
        "input_sequence": clean_sequence,
        "protein_sequence": protein,
        "genetic_code": genetic_code,
        "length": len(protein),
        "stop_codons": protein.count('*')
    }


def _batch_sequence_fetch(batch_file: Union[str, Path], species: str,
                          format_type: str, config: Dict[str, Any]) -> Dict[str, Any]:
    """Fetch sequences for multiple regions or features."""
    batch_path = Path(batch_file)
    if not batch_path.exists():
        raise FileNotFoundError(f"Batch file not found: {batch_file}")

    # Read regions from file
    with open(batch_path, 'r') as f:
        regions = [line.strip() for line in f if line.strip()]

    if len(regions) > config['max_batch_size']:
        raise ValueError(f"Maximum {config['max_batch_size']} regions allowed per batch")

    # Process each region
    session = requests.Session()
    session.headers.update({
        'User-Agent': config['user_agent']
    })

    results = {}
    try:
        for region in regions:
            try:
                result = _get_sequence(session, region, species, format_type, None, False, config)
                results[region] = result
            except Exception as e:
                results[region] = {"error": str(e)}
    finally:
        session.close()

    if results and all(isinstance(v, dict) and "error" in v for v in results.values()):
        raise RuntimeError(
            f"All {len(results)} items failed; first error: "
            f"{next(iter(results.values()))['error']}"
        )

    return results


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
        result = run_sequence_retrieval(
            region=args.region,
            gene_id=args.gene,
            transcript_id=args.cds,
            dna_sequence=args.translate,
            batch_file=args.batch,
            species=args.species,
            format_type=args.format,
            mask=args.mask,
            multiple_sequences=args.multiple,
            genetic_code=args.genetic_code,
            output_file=args.output,
            config=config
        )

        # Verbose output
        if args.verbose:
            metadata = result['metadata']
            print(f"✅ {metadata['operation_type'].title()} operation completed for species: {metadata['species']}")

            if metadata['operation_type'] == "translate":
                translation = result['result']
                print(f"Input length: {len(translation['input_sequence'])} bases")
                print(f"Protein length: {translation['length']} amino acids")
                print(f"Stop codons: {translation['stop_codons']}")

        # Output results if no file specified
        if not args.output:
            if args.format == "json" or args.translate:
                print(json.dumps(result['result'], indent=2))
            else:
                if isinstance(result['result'], dict):
                    print(result['result'].get("sequence", ""))
                else:
                    print(result['result'])
        else:
            print(f"✅ Results saved to: {result['output_file']}")

    except (ValueError, RuntimeError, FileNotFoundError) as e:
        print(f"❌ Error: {e}")
        return 1

    return 0


if __name__ == '__main__':
    exit(main())