"""
LinearDesign MCP Scripts Library

Shared utilities for LinearDesign MCP scripts extracted from use cases.
These functions are extracted and simplified from repo code to minimize dependencies.
"""

__version__ = "1.0.0"
__author__ = "Extracted from LinearDesign use cases"

# Re-export commonly used functions
from .io import load_json, save_json, read_fasta_file, write_fasta_file
from .utils import validate_protein_sequence, format_runtime, calculate_structure_metrics

__all__ = [
    'load_json', 'save_json', 'read_fasta_file', 'write_fasta_file',
    'validate_protein_sequence', 'format_runtime', 'calculate_structure_metrics'
]