#!/usr/bin/env python3
"""
Script: variant_annotation.py
Description: Variant annotation and effect prediction using Ensembl REST API

Original Use Case: examples/use_case_4_variant_annotation.py
Dependencies Removed: None (already minimal)

Usage:
    python scripts/variant_annotation.py --analyze rs2234693 --output results/variant.json

Example:
    python scripts/variant_annotation.py --variants rs2234693,rs4773857 --output results/variants.json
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
    "default_consequence_types": ["missense_variant", "stop_gained", "stop_lost", "frameshift_variant"]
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

def run_variant_annotation(
    variant_id: Optional[str] = None,
    variant_list: Optional[Union[str, List[str]]] = None,
    region: Optional[str] = None,
    species: str = "homo_sapiens",
    consequences: bool = False,
    consequence_filter: Optional[List[str]] = None,
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Annotate genetic variants and predict their effects.

    Args:
        variant_id: Single variant ID to analyze in detail
        variant_list: List of variant IDs or comma-separated string
        region: Genomic region (chr:start-end) to find variants in
        species: Species name (default: homo_sapiens)
        consequences: Predict consequences using VEP
        consequence_filter: Filter by specific consequence types
        output_file: Path to save output (optional)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - result: Main computation result
            - output_file: Path to output file (if saved)
            - metadata: Execution metadata

    Example:
        >>> result = run_variant_annotation(variant_id="rs2234693", consequences=True)
        >>> print(result['result']['variant_id'])
    """
    # Setup
    config = _merge_config(config, kwargs)

    # Determine operation type
    operation_types = [variant_id, variant_list, region]
    if sum(1 for op in operation_types if op is not None) != 1:
        raise ValueError("Exactly one operation must be specified: variant_id, variant_list, or region")

    # Initialize HTTP session
    session = requests.Session()
    session.headers.update({
        'Content-Type': 'application/json',
        'User-Agent': config['user_agent']
    })

    # Core processing
    try:
        if variant_id:
            result = _analyze_single_variant(session, variant_id, species, consequences, config)
            operation_type = "single_variant"
        elif variant_list:
            variants = _parse_variant_list(variant_list)
            if consequences:
                result = _get_variant_consequences(session, variants, species, config)
            else:
                result = _get_multiple_variants(session, variants, species, config)
            operation_type = "multiple_variants"
        elif region:
            result = _get_variants_in_region(session, region, species, consequence_filter, config)
            operation_type = "region_variants"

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
            "consequences": consequences,
            "config": config
        }
    }


def _parse_variant_list(variant_list: Union[str, List[str]]) -> List[str]:
    """Parse variant list from string or list format."""
    if isinstance(variant_list, list):
        return variant_list
    elif isinstance(variant_list, str):
        return [v.strip() for v in variant_list.split(',') if v.strip()]
    else:
        raise ValueError(f"Invalid variant list format: {type(variant_list)}")


def _analyze_single_variant(session: requests.Session, variant_id: str, species: str,
                           consequences: bool, config: Dict[str, Any]) -> Dict[str, Any]:
    """Analyze a single variant in detail."""
    # Get basic variant information
    url = f"{config['base_url']}/variation/{species}/{variant_id}"
    params = {"content-type": "application/json"}

    try:
        response = session.get(url, params=params, timeout=config['timeout'])
        response.raise_for_status()
        variant_data = response.json()

        result = {
            "variant_id": variant_id,
            "species": species,
            "basic_info": variant_data,
            "consequences": None
        }

        # Get consequences if requested
        if consequences:
            try:
                consequence_data = _get_variant_consequences(session, [variant_id], species, config)
                result["consequences"] = consequence_data
            except Exception as e:
                result["consequences"] = {"error": f"Consequence prediction failed: {str(e)}"}

        return result

    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            raise ValueError(f"Variant '{variant_id}' not found for species '{species}'")
        else:
            raise RuntimeError(f"API error: {e.response.status_code} - {e.response.text}")


def _get_multiple_variants(session: requests.Session, variants: List[str], species: str,
                          config: Dict[str, Any]) -> Dict[str, Any]:
    """Get information for multiple variants."""
    results = {}
    failed_variants = []

    for variant_id in variants:
        try:
            url = f"{config['base_url']}/variation/{species}/{variant_id}"
            params = {"content-type": "application/json"}

            response = session.get(url, params=params, timeout=config['timeout'])
            response.raise_for_status()
            results[variant_id] = response.json()

        except Exception as e:
            failed_variants.append({"variant": variant_id, "error": str(e)})

    return {
        "requested_variants": len(variants),
        "successful_variants": len(results),
        "failed_variants": failed_variants,
        "species": species,
        "variants": results
    }


def _get_variant_consequences(session: requests.Session, variants: List[str], species: str,
                             config: Dict[str, Any]) -> Dict[str, Any]:
    """Predict consequences of variants using VEP."""
    url = f"{config['base_url']}/vep/{species}/id"
    data = {"ids": variants}

    try:
        response = session.post(url, json=data, timeout=config['timeout'])
        response.raise_for_status()
        consequence_data = response.json()

        return {
            "input_variants": variants,
            "predicted_consequences": len(consequence_data),
            "species": species,
            "vep_results": consequence_data,
            "summary": _summarize_consequences(consequence_data)
        }

    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 400:
            # VEP endpoint may have issues with certain input formats
            raise RuntimeError(f"VEP analysis failed: {e.response.status_code} - {e.response.text}")
        else:
            raise RuntimeError(f"API error: {e.response.status_code} - {e.response.text}")


def _get_variants_in_region(session: requests.Session, region: str, species: str,
                           consequence_filter: Optional[List[str]], config: Dict[str, Any]) -> Dict[str, Any]:
    """Get genetic variants in a genomic region."""
    # Ensembl exposes variants-in-region via /overlap (the /variation/region
    # path does not exist and returns "species 'region'"). consequence_filter
    # is applied client-side because /overlap has no consequence_type param.
    url = f"{config['base_url']}/overlap/region/{species}/{region}"
    params = {"feature": "variation", "content-type": "application/json"}

    try:
        response = session.get(url, params=params, timeout=config['timeout'])
        response.raise_for_status()
        variant_data = response.json()

        if consequence_filter:
            wanted = set(consequence_filter)
            variant_data = [v for v in variant_data if v.get("consequence_type") in wanted]

        return {
            "region": region,
            "species": species,
            "consequence_filter": consequence_filter,
            "total_variants": len(variant_data),
            "variants": variant_data,
            "summary": _summarize_variants(variant_data)
        }

    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            raise ValueError(f"Region '{region}' not found for species '{species}'")
        else:
            raise RuntimeError(f"API error: {e.response.status_code} - {e.response.text}")


def _summarize_variants(variants: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Generate summary statistics for variants."""
    if not variants:
        return {"total": 0}

    consequence_counts = {}
    variant_types = {}
    clinical_significance = {}

    for variant in variants:
        # Count consequence types
        consequences = (variant.get('consequence_type')
                        or variant.get('most_severe_consequence') or 'unknown')
        if consequences:
            consequence_counts[consequences] = consequence_counts.get(consequences, 0) + 1

        # Count variant types
        var_type = variant.get('var_class') or variant.get('feature_type') or 'unknown'
        variant_types[var_type] = variant_types.get(var_type, 0) + 1

        # Count clinical significance
        clinical_data = variant.get('clinical_significance', [])
        if clinical_data:
            for sig in clinical_data:
                clinical_significance[sig] = clinical_significance.get(sig, 0) + 1

    return {
        "total": len(variants),
        "consequence_types": consequence_counts,
        "variant_types": variant_types,
        "clinical_significance": clinical_significance
    }


def _summarize_consequences(consequences: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Generate summary statistics for consequence predictions."""
    if not consequences:
        return {"total": 0}

    impact_counts = {"HIGH": 0, "MODERATE": 0, "LOW": 0, "MODIFIER": 0}
    consequence_counts = {}

    for consequence in consequences:
        transcript_consequences = consequence.get('transcript_consequences', [])
        for tc in transcript_consequences:
            # Count impact levels
            impact = tc.get('impact', 'MODIFIER')
            if impact in impact_counts:
                impact_counts[impact] += 1

            # Count consequence types
            consequences_list = tc.get('consequence_terms', [])
            for cons in consequences_list:
                consequence_counts[cons] = consequence_counts.get(cons, 0) + 1

    return {
        "total_predictions": len(consequences),
        "impact_distribution": impact_counts,
        "consequence_distribution": consequence_counts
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
    group.add_argument("--analyze", help="Single variant ID to analyze in detail")
    group.add_argument("--variants", help="Comma-separated variant IDs")
    group.add_argument("--region", help="Genomic region (chr:start-end)")

    # Options
    parser.add_argument("--species", default="homo_sapiens",
                       help="Species name (default: homo_sapiens)")
    parser.add_argument("--consequences", action="store_true",
                       help="Predict consequences using VEP")
    parser.add_argument("--filter-consequence", nargs='+',
                       help="Filter by consequence types")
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
        result = run_variant_annotation(
            variant_id=args.analyze,
            variant_list=args.variants,
            region=args.region,
            species=args.species,
            consequences=args.consequences,
            consequence_filter=args.filter_consequence,
            output_file=args.output,
            config=config
        )

        # Verbose output
        if args.verbose:
            metadata = result['metadata']
            print(f"✅ Variant {metadata['operation_type']} analysis completed")
            print(f"Species: {metadata['species']}")

            if metadata['operation_type'] == "single_variant":
                variant_info = result['result']
                print(f"Variant: {variant_info['variant_id']}")
            elif metadata['operation_type'] == "region_variants":
                region_info = result['result']
                print(f"Region: {region_info['region']}")
                print(f"Total variants: {region_info['total_variants']}")

        # Output results if no file specified
        if not args.output:
            print(json.dumps(result['result'], indent=2))
        else:
            print(f"✅ Results saved to: {result['output_file']}")

    except (ValueError, RuntimeError) as e:
        print(f"❌ Error: {e}")
        return 1

    return 0


if __name__ == '__main__':
    exit(main())