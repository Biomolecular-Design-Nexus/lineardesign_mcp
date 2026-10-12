#!/usr/bin/env python3
"""
Script: single_optimization.py
Description: Single protein sequence mRNA optimization using LinearDesign

Original Use Case: examples/use_case_1_single_optimization.py
Dependencies Removed: None (all were standard library)
Dependencies Inlined: parse_lineardesign_output, format_results

Usage:
    python scripts/single_optimization.py --input <input_file> --output <output_file>

Example:
    python scripts/single_optimization.py --protein MNDTEAI --output results/output.txt
    python scripts/single_optimization.py --input examples/data/single_protein.txt --output results/output.txt
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
import subprocess
import sys
import os
from pathlib import Path
from lib.utils import jsonable_config
from typing import Union, Optional, Dict, Any

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
DEFAULT_CONFIG = {
    "repo_path": "repo/LinearDesign",
    "binary_command": "python2",
    "script_name": "lineardesign",
    "verbose": False,
    "validate_sequences": True,
    "valid_amino_acids": set('ACDEFGHIKLMNPQRSTVWY*')
}

# ==============================================================================
# Core Function (main logic extracted from use case)
# ==============================================================================
def _looks_like_a_path(value: str) -> bool:
    """True when a missing input names a file rather than a bare sequence.

    A protein sequence only contains amino-acid letters, so '/', '\\' or a
    dotted suffix means the caller meant a path (BUG-CX).
    """
    return any(sep in value for sep in ("/", "\\")) or bool(Path(value).suffix)


def run_single_optimization(
    input_data: Union[str, Path],
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Optimize single protein sequence for mRNA design using LinearDesign.

    Args:
        input_data: Protein sequence string OR path to input file
        output_file: Path to save output (optional)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters (protein=str, verbose=bool)

    Returns:
        Dict containing:
            - result: Optimization results (dict with mrna_sequence, mrna_structure, etc.)
            - output_file: Path to output file (if saved)
            - metadata: Execution metadata

    Example:
        >>> result = run_single_optimization("MNDTEAI")
        >>> print(result['result']['mrna_sequence'])
        >>>
        >>> result = run_single_optimization("examples/data/single_protein.txt", "results/output.txt")
        >>> print(result['output_file'])
    """
    # Setup
    config = {**DEFAULT_CONFIG, **(config or {}), **kwargs}

    # Handle input - either protein sequence string or file path
    if kwargs.get('protein'):
        protein_sequence = kwargs['protein'].strip()
    elif os.path.exists(str(input_data)):
        # Input is a file
        with open(Path(input_data), 'r') as f:
            protein_sequence = f.read().strip()
    elif _looks_like_a_path(str(input_data)):
        raise FileNotFoundError(f"Input file not found: {input_data}")
    else:
        # Input is a protein sequence string
        protein_sequence = str(input_data).strip()

    # Validate protein sequence
    if config['validate_sequences']:
        if not all(aa.upper() in config['valid_amino_acids'] for aa in protein_sequence):
            raise ValueError("Invalid protein sequence. Use single letter amino acid codes.")

    # Run LinearDesign optimization
    optimization_results = _run_lineardesign_subprocess(protein_sequence, config)

    # Format results
    formatted_output = _format_optimization_results(optimization_results)

    # Save output if requested
    output_path = None
    if output_file:
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w') as f:
            f.write(formatted_output)

    return {
        "result": optimization_results,
        "formatted_output": formatted_output,
        "output_file": str(output_path) if output_path else None,
        "metadata": {
            "input_protein": protein_sequence,
            "config": jsonable_config(config)
        }
    }

def _run_lineardesign_subprocess(protein_sequence: str, config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Run LinearDesign subprocess for single protein sequence.
    Inlined and simplified from original run_lineardesign function.
    """
    # Resolve the LinearDesign directory (the binary must run from there)
    original_dir = os.getcwd()
    lineardesign_dir = os.path.join(original_dir, config['repo_path'])

    if not os.path.exists(lineardesign_dir):
        raise FileNotFoundError(f"LinearDesign directory not found: {lineardesign_dir}")

    # Do NOT os.chdir() into it: the working directory is process-global
    # and races when tools run in parallel -- the binary only needs its
    # own cwd, so pass cwd= to the subprocess instead (BUG-DE).
    # Construct command
    cmd = [config['binary_command'], config['script_name']]
    if config['verbose']:
        cmd.append("--verbose")

    # Run LinearDesign
    process = subprocess.Popen(
        cmd,
        cwd=lineardesign_dir,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    stdout, stderr = process.communicate(input=protein_sequence)

    if process.returncode != 0:
        raise RuntimeError(f"LinearDesign failed: {stderr}")

    # Parse output (inlined from parse_lineardesign_output)
    results = _ensure_mrna_present(_parse_lineardesign_output(stdout, config['verbose']))
    results['input_protein'] = protein_sequence

    return results


def _parse_lineardesign_output(output: str, verbose: bool = False) -> Dict[str, Any]:
    """
    Parse LinearDesign output to extract results.
    Inlined from original parse_lineardesign_output function.
    """
    results = {}
    lines = output.strip().split('\n')

    for line in lines:
        if line.startswith('mRNA sequence:'):
            results['mrna_sequence'] = line.split(':')[1].strip()
        elif line.startswith('mRNA structure:'):
            results['mrna_structure'] = line.split(':')[1].strip()
        elif 'folding free energy:' in line and 'mRNA CAI:' in line:
            # Parse energy and CAI from line like:
            # "mRNA folding free energy: -1.10 kcal/mol; mRNA CAI: 0.695"
            parts = line.split(';')
            energy_part = parts[0].split(':')[1].strip()
            cai_part = parts[1].split(':')[1].strip()

            results['folding_free_energy'] = float(energy_part.split()[0])
            results['energy_units'] = 'kcal/mol'
            results['cai'] = float(cai_part)
        elif verbose and line.startswith('Runtime:'):
            runtime_str = line.split(':')[1].strip()
            results['runtime'] = runtime_str

    return results

def _format_optimization_results(results: Dict[str, Any]) -> str:
    """
    Format results for display.
    Inlined from original format_results function.
    """
    output = []
    output.append("="*60)
    output.append("LinearDesign Single Sequence Optimization Results")
    output.append("="*60)
    output.append(f"Input protein: {results['input_protein']}")
    output.append(f"mRNA sequence: {results['mrna_sequence']}")
    output.append(f"mRNA structure: {results['mrna_structure']}")
    output.append(f"Folding free energy: {results['folding_free_energy']} {results['energy_units']}")
    output.append(f"Codon Adaptation Index (CAI): {results['cai']}")

    if 'runtime' in results:
        output.append(f"Runtime: {results['runtime']}")

    output.append("="*60)
    return '\n'.join(output)

# ==============================================================================
# CLI Interface
# ==============================================================================
def resolve_output_target(args, default_filename):
    """Return the output file path for --output / --output-dir (mutually exclusive)."""
    if getattr(args, "output_dir", None):
        out_dir = Path(args.output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        return str(out_dir / default_filename)
    return args.output


def _ensure_mrna_present(parsed):
    """Raise a clear error when LinearDesign returned no mRNA sequence.

    The upstream binary emits no result (and still exits 0) for very long
    inputs: a 300 aa sequence works, ~600 aa exceeds 200 s, and a 1273 aa
    spike prints only the "Input protein" line. Without this check the caller
    saw a bare KeyError: 'mrna_sequence'.
    """
    records = parsed if isinstance(parsed, list) else [parsed]
    if not records or any("mrna_sequence" not in record for record in records):
        raise RuntimeError(
            "LinearDesign produced no mRNA sequence for at least one input; the "
            "algorithm returns no output for very long sequences (a 300 aa "
            "sequence works; longer inputs may hang or yield nothing)"
        )
    return parsed


def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    # Input options
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument('--protein', '-p', type=str,
                           help='Protein sequence (single letter amino acid codes)')
    input_group.add_argument('--input', '-i', type=str,
                           help='Input file containing protein sequence')

    # Output and config options
    output_group = parser.add_mutually_exclusive_group()
    output_group.add_argument('--output', '-o', type=str,
                        help='Output file to save results')
    output_group.add_argument('--output-dir', type=str,
                        help='Directory for results (default file: single_optimization_results.txt)')
    parser.add_argument('--config', '-c', help='Config file (JSON)')
    parser.add_argument('--verbose', '-v', action='store_true', default=None,
                        help='Print detailed output including runtime')
    parser.add_argument('--repo-path', type=str, default=None,
                        help='Path to LinearDesign repository')

    args = parser.parse_args()

    # Load config if provided
    config = None
    if args.config:
        import json
        from lib.utils import flatten_config
        with open(args.config) as f:
            config = flatten_config(json.load(f))

    # Prepare arguments
    # Only forward flags the user actually passed, so --config can supply the
    # rest (precedence: DEFAULT_CONFIG < config file < explicit CLI flag).
    kwargs = {}
    if args.verbose is not None:
        kwargs['verbose'] = args.verbose
    if args.repo_path is not None:
        kwargs['repo_path'] = args.repo_path

    if args.protein:
        kwargs['protein'] = args.protein
        input_data = ""  # Not used when protein is provided directly
    else:
        input_data = args.input

    if not input_data and not kwargs.get('protein') and not kwargs.get('sequences'):
        print("Error: No input sequence or file provided (the value was empty)",
              file=sys.stderr)
        return 1

    try:
        # Run optimization
        result = run_single_optimization(
            input_data=input_data,
            output_file=resolve_output_target(args, 'single_optimization_results.txt'),
            config=config,
            **kwargs
        )

        print(result['formatted_output'])

        if result['output_file']:
            print(f"\nResults saved to: {result['output_file']}")

        return 0

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

if __name__ == '__main__':
    sys.exit(main())
