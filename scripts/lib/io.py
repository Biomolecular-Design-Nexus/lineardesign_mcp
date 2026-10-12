"""Shared I/O functions for MCP scripts.

NOTE: this module is uncalled. Nothing imports ``lib.io`` except this
package's own ``scripts/lib/__init__.py`` re-export, so all six helpers --
``load_json``, ``save_json``, ``read_fasta_file``, ``read_fasta_with_ids``,
``write_fasta_file`` and ``ensure_output_dir`` -- have no callers anywhere in
this repository (checked with ``git grep`` for importers of this module -- the
only match is the package re-export in ``scripts/lib/__init__.py``). The
scripts keep FASTA parsing inlined (``_read_fasta_file``) and create output
directories inline. Kept rather than deleted, per the LD-007 precedent.

These are extracted and simplified from repo code to minimize dependencies.
"""
from pathlib import Path
from typing import Union, Any, List, Tuple
import json

def load_json(file_path: Union[str, Path]) -> dict:
    """Load JSON file."""
    with open(file_path) as f:
        return json.load(f)

def save_json(data: dict, file_path: Union[str, Path]) -> None:
    """Save data to JSON file."""
    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with open(file_path, 'w') as f:
        json.dump(data, f, indent=2)

def read_fasta_file(filename: Union[str, Path]) -> List[str]:
    """
    Read protein sequences from FASTA file.
    Returns list of sequences only (no IDs).
    """
    sequences = []
    current_seq = ""

    with open(filename, 'r') as f:
        for line in f:
            line = line.strip()
            if line.startswith('>'):
                if current_seq:
                    sequences.append(current_seq)
                    current_seq = ""
            else:
                current_seq += line

    if current_seq:
        sequences.append(current_seq)

    return sequences

def read_fasta_with_ids(filename: Union[str, Path]) -> List[Tuple[str, str]]:
    """
    Read protein sequences from FASTA file with IDs.
    Returns list of (seq_id, sequence) tuples.
    """
    sequences = []
    current_seq = ""
    current_id = None  # None until a header is seen (plain text has none)

    with open(filename, 'r') as f:
        for line in f:
            line = line.strip()
            if line.startswith('>'):
                if current_seq and current_id is not None:
                    sequences.append((current_id, current_seq))
                # A bare ">" header is accepted -- the upstream binary echoes it
                # -- so keep an empty id instead of raising IndexError (BUG-DB).
                header = line[1:].strip()
                current_id = header.split()[0] if header else ""
                current_seq = ""
            else:
                current_seq += line

    if current_seq and current_id is not None:
        sequences.append((current_id, current_seq))

    return sequences

def write_fasta_file(sequences: List[Union[str, Tuple[str, str]]], filename: Union[str, Path]) -> None:
    """
    Write sequences to FASTA file.

    Args:
        sequences: List of sequences or (id, sequence) tuples
        filename: Output file path
    """
    file_path = Path(filename)
    file_path.parent.mkdir(parents=True, exist_ok=True)

    with open(file_path, 'w') as f:
        for i, item in enumerate(sequences):
            if isinstance(item, tuple):
                seq_id, seq = item
            else:
                seq_id = f"seq{i+1}"
                seq = item

            f.write(f">{seq_id}\n{seq}\n")

def ensure_output_dir(file_path: Union[str, Path]) -> Path:
    """Ensure output directory exists and return Path object."""
    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    return file_path