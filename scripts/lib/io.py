"""Shared I/O functions for MCP scripts.

These are extracted and simplified from repo code to minimize dependencies.
"""
import json
from pathlib import Path
from typing import Union, Any, Dict, List


def load_json(file_path: Union[str, Path]) -> Dict[str, Any]:
    """Load JSON file."""
    with open(file_path) as f:
        return json.load(f)


def save_json(data: Dict[str, Any], file_path: Union[str, Path]) -> None:
    """Save data to JSON file."""
    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with open(file_path, 'w') as f:
        json.dump(data, f, indent=2)


def load_text_lines(file_path: Union[str, Path]) -> List[str]:
    """Load text file and return lines (stripped of whitespace)."""
    with open(file_path) as f:
        return [line.strip() for line in f if line.strip()]


def save_text(content: str, file_path: Union[str, Path]) -> None:
    """Save text content to file."""
    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with open(file_path, 'w') as f:
        f.write(content)


def load_fasta_simple(file_path: Union[str, Path]) -> Dict[str, str]:
    """Load FASTA file into simple dict {header: sequence}."""
    sequences = {}
    current_header = None
    current_seq = []

    with open(file_path) as f:
        for line in f:
            line = line.strip()
            if line.startswith('>'):
                if current_header:
                    sequences[current_header] = ''.join(current_seq)
                current_header = line[1:]  # Remove '>'
                current_seq = []
            elif line and current_header:
                current_seq.append(line)

    # Don't forget the last sequence
    if current_header:
        sequences[current_header] = ''.join(current_seq)

    return sequences


def save_fasta(sequences: Dict[str, str], file_path: Union[str, Path]) -> None:
    """Save sequences as FASTA file."""
    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)

    with open(file_path, 'w') as f:
        for header, sequence in sequences.items():
            f.write(f">{header}\n")
            # Break sequence into 80-character lines
            for i in range(0, len(sequence), 80):
                f.write(sequence[i:i+80] + '\n')


def ensure_output_dir(file_path: Union[str, Path]) -> Path:
    """Ensure output directory exists and return Path object."""
    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    return file_path