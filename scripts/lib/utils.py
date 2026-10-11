"""General utilities for MCP scripts.

NOTE: `merge_configs`, `safe_float` and `safe_int` have no callers anywhere
in this repository; the scripts merge configs inline
(`{**DEFAULT_CONFIG, **(config or {}), **kwargs}`). Kept rather than
deleted, per the LD-007 precedent.

These are extracted and simplified from repo code to minimize dependencies.
"""
from typing import Dict, Any, Set
import time

def validate_protein_sequence(sequence: str, valid_amino_acids: Set[str] = None) -> bool:
    """
    Validate protein sequence contains only valid amino acid codes.

    Args:
        sequence: Protein sequence to validate
        valid_amino_acids: Set of valid amino acid characters

    Returns:
        bool: True if sequence is valid
    """
    if valid_amino_acids is None:
        valid_amino_acids = set('ACDEFGHIKLMNPQRSTVWY*')

    if sequence is None:
        return False
    # An empty sequence is not a protein (the configs declare min_length 1),
    # and all() over "" would otherwise report it as valid. Surrounding
    # whitespace is tolerated because that is how sequences arrive from files.
    cleaned = sequence.strip()
    if not cleaned:
        return False
    return all(aa.upper() in valid_amino_acids for aa in cleaned)

def format_runtime(seconds: float) -> str:
    """
    Format runtime in human-readable format.

    Args:
        seconds: Runtime in seconds

    Returns:
        str: Formatted runtime string
    """
    if seconds < 60:
        return f"{seconds:.3f} seconds"
    elif seconds < 3600:
        minutes = int(seconds // 60)
        remaining_seconds = seconds % 60
        return f"{minutes}m {remaining_seconds:.1f}s"
    else:
        hours = int(seconds // 3600)
        remaining_minutes = int((seconds % 3600) // 60)
        remaining_seconds = seconds % 60
        return f"{hours}h {remaining_minutes}m {remaining_seconds:.1f}s"

def calculate_structure_metrics(structure: str) -> Dict[str, Any]:
    """
    Calculate basic structural metrics from dot-bracket notation.

    Args:
        structure: RNA structure in dot-bracket notation

    Returns:
        dict: Structure metrics
    """
    if not structure:
        return {}

    # Count different types of positions
    paired_count = structure.count('(') + structure.count(')')
    unpaired_count = structure.count('.')
    total_count = len(structure)

    metrics = {
        'total_positions': total_count,
        'base_pairs': paired_count // 2,  # Each pair counted twice
        'paired_positions': paired_count,
        'unpaired_positions': unpaired_count,
        'paired_ratio': paired_count / total_count if total_count > 0 else 0,
        'unpaired_ratio': unpaired_count / total_count if total_count > 0 else 0,
        'structure_complexity': len([c for c in structure if c in '()'])
    }

    return metrics

def jsonable_config(config: Dict[str, Any]) -> Dict[str, Any]:
    """Return a JSON-serialisable copy of a config mapping.

    ``valid_amino_acids`` is held as a ``set`` for fast membership tests; a set
    is not JSON-serialisable and, when stringified, has a process-dependent
    order. Convert sets to sorted lists (recursively) before embedding a config
    in a tool payload.
    """
    out: Dict[str, Any] = {}
    for key, value in config.items():
        if isinstance(value, set):
            out[key] = sorted(value)
        elif isinstance(value, dict):
            out[key] = jsonable_config(value)
        else:
            out[key] = value
    return out


def flatten_config(config: Dict[str, Any]) -> Dict[str, Any]:
    """Flatten nested config sections into a single level.

    ``configs/*.json`` group settings under section keys such as
    ``sequence_validation.valid_amino_acids`` or ``output.include_runtime``.
    The scripts merge config at the top level, so flattening the sections lets
    those documented keys actually take effect (BUG-I). Keys starting with
    ``_`` (``_description``, ``_source``) are dropped.
    """
    flat: Dict[str, Any] = {}
    for key, value in config.items():
        if isinstance(key, str) and key.startswith("_"):
            continue
        if isinstance(value, dict):
            flat.update(flatten_config(value))
        else:
            flat[key] = value
    return flat


def merge_configs(*configs) -> Dict[str, Any]:
    """
    Merge multiple configuration dictionaries.
    Later configs override earlier ones.

    Args:
        *configs: Configuration dictionaries to merge

    Returns:
        dict: Merged configuration
    """
    result = {}
    for config in configs:
        if config:
            result.update(config)
    return result

def safe_float(value: Any, default: float = 0.0) -> float:
    """
    Safely convert value to float with default fallback.

    Args:
        value: Value to convert
        default: Default value if conversion fails

    Returns:
        float: Converted value or default
    """
    try:
        return float(value)
    except (ValueError, TypeError):
        return default

def safe_int(value: Any, default: int = 0) -> int:
    """
    Safely convert value to int with default fallback.

    Args:
        value: Value to convert
        default: Default value if conversion fails

    Returns:
        int: Converted value or default
    """
    try:
        return int(value)
    except (ValueError, TypeError):
        return default

class Timer:
    """Simple timer context manager."""

    def __init__(self):
        self.start_time = None
        self.end_time = None

    def __enter__(self):
        self.start_time = time.time()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.end_time = time.time()

    @property
    def elapsed(self) -> float:
        """Get elapsed time in seconds."""
        if self.start_time is None:
            return 0.0
        end_time = self.end_time or time.time()
        return end_time - self.start_time

    def __str__(self) -> str:
        return format_runtime(self.elapsed)