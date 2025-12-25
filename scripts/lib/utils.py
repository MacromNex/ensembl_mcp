"""General utilities for MCP scripts.

These are extracted and simplified from repo code to minimize dependencies.
"""
import time
from typing import Dict, Any, List, Optional, Union
import requests


def parse_comma_separated(input_str: str) -> List[str]:
    """Parse comma-separated string into list of trimmed strings."""
    return [item.strip() for item in input_str.split(',') if item.strip()]


def validate_species(species: str) -> str:
    """Validate and normalize species name."""
    # Simple validation - could be enhanced
    species = species.lower().replace(' ', '_')
    return species


def validate_genomic_region(region: str) -> bool:
    """Validate genomic region format (chr:start-end)."""
    try:
        if ':' not in region or '-' not in region:
            return False

        chr_part, coord_part = region.split(':', 1)
        start, end = coord_part.split('-', 1)

        # Check if coordinates are integers
        int(start)
        int(end)

        return True
    except (ValueError, IndexError):
        return False


def create_session(user_agent: str = "Ensembl-MCP-Client/1.0.0") -> requests.Session:
    """Create configured requests session."""
    session = requests.Session()
    session.headers.update({
        'Content-Type': 'application/json',
        'User-Agent': user_agent
    })
    return session


def safe_request(session: requests.Session, method: str, url: str,
                timeout: int = 30, retry_count: int = 3,
                delay: float = 0.1, **kwargs) -> requests.Response:
    """Make HTTP request with retries and error handling."""
    last_exception = None

    for attempt in range(retry_count):
        try:
            if attempt > 0:
                time.sleep(delay * (attempt + 1))  # Exponential backoff

            if method.upper() == 'GET':
                response = session.get(url, timeout=timeout, **kwargs)
            elif method.upper() == 'POST':
                response = session.post(url, timeout=timeout, **kwargs)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")

            response.raise_for_status()
            return response

        except requests.exceptions.RequestException as e:
            last_exception = e
            if attempt == retry_count - 1:
                break

    # If we get here, all retries failed
    raise RuntimeError(f"Request failed after {retry_count} attempts: {last_exception}")


def format_error_message(error: Exception, context: str = "") -> str:
    """Format error message with context."""
    error_type = type(error).__name__
    error_msg = str(error)

    if context:
        return f"{context}: {error_type} - {error_msg}"
    else:
        return f"{error_type}: {error_msg}"


def merge_configs(default_config: Dict[str, Any],
                 user_config: Optional[Dict[str, Any]] = None,
                 **kwargs) -> Dict[str, Any]:
    """Merge configuration dictionaries with priority: kwargs > user_config > default_config."""
    config = default_config.copy()

    if user_config:
        # Deep merge for nested dictionaries
        for key, value in user_config.items():
            if key in config and isinstance(config[key], dict) and isinstance(value, dict):
                config[key] = {**config[key], **value}
            else:
                config[key] = value

    # Override with kwargs
    for key, value in kwargs.items():
        config[key] = value

    return config


def calculate_success_rate(successful: int, total: int) -> float:
    """Calculate success rate as percentage."""
    if total == 0:
        return 0.0
    return (successful / total) * 100


def create_summary_stats(data: List[Dict[str, Any]],
                        count_field: Optional[str] = None) -> Dict[str, Any]:
    """Create summary statistics from list of data objects."""
    total_items = len(data)

    stats = {
        "total_items": total_items,
        "summary_created": time.strftime("%Y-%m-%d %H:%M:%S")
    }

    if count_field and data:
        # Count occurrences of field values
        field_counts = {}
        for item in data:
            if isinstance(item, dict):
                value = item.get(count_field, 'unknown')
                field_counts[value] = field_counts.get(value, 0) + 1
        stats[f"{count_field}_distribution"] = field_counts

    return stats


def chunk_list(input_list: List[Any], chunk_size: int) -> List[List[Any]]:
    """Split list into chunks of specified size."""
    return [input_list[i:i + chunk_size] for i in range(0, len(input_list), chunk_size)]