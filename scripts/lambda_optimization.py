#!/usr/bin/env python3
"""
Script: lambda_optimization.py
Description: Multiple sequence optimization with lambda parameter tuning

Original Use Case: examples/use_case_2_lambda_optimization.py
Dependencies Removed: None (all were standard library)
Dependencies Inlined: All parsing and formatting functions

Usage:
    python scripts/lambda_optimization.py --input <input_file> --output <output_file>

Example:
    python scripts/lambda_optimization.py --sequences MNDTEAI,MLDQVNKLKYPEVSLT --lambda 3.0 --output results.csv
    python scripts/lambda_optimization.py --input examples/data/test_sequences.fasta --lambda-range 0 5 1 --output results.csv
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
import subprocess
import sys
import os
import csv
from pathlib import Path
from lib.utils import jsonable_config
from typing import Union, Optional, Dict, Any, List

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
DEFAULT_CONFIG = {
    "repo_path": "repo/LinearDesign",
    "binary_command": "python2",
    "script_name": "lineardesign",
    "validate_sequences": True,
    "valid_amino_acids": set('ACDEFGHIKLMNPQRSTVWY*'),
    "default_lambda_range": {
        "start": 0.0,
        "stop": 5.0,
        "step": 1.0
    }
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


def run_lambda_optimization(
    input_data: Union[str, Path, List[str]],
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Optimize multiple protein sequences with lambda parameter tuning.

    Args:
        input_data: List of sequences OR path to FASTA file OR comma-separated sequence string
        output_file: Path to save output CSV (optional)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters:
            - sequences: comma-separated protein sequences
            - lambda_value: single lambda value
            - lambda_range: list [start, stop, step] for lambda range
            - repo_path: path to LinearDesign repository

    Returns:
        Dict containing:
            - results: flat list of optimization results (one per sequence per
              lambda value; each record carries its own ``lambda``)
            - lambda_values: List of lambda values used
            - output_file: Path to output file (if saved)
            - metadata: Execution metadata

    Example:
        >>> result = run_lambda_optimization(["MNDTEAI", "MLDQVNKLKYPEVSLT"], lambda_value=3.0)
        >>> print(len(result['results']))
        >>>
        >>> result = run_lambda_optimization("examples/data/test_sequences.fasta",
        ...                                 lambda_range=[0, 5, 1], output_file="results.csv")
    """
    # Setup
    config = {**DEFAULT_CONFIG, **(config or {}), **kwargs}

    # Parse input sequences
    sequences = _parse_input_sequences(input_data, kwargs)

    # Parse lambda values
    lambda_values = _parse_lambda_values(kwargs, config)

    print(f"Processing {len(sequences)} sequences with λ values: {lambda_values}")

    # Run optimization for each lambda value
    all_results = []
    for lambda_val in lambda_values:
        print(f"Running with λ={lambda_val}...")
        results = _run_lineardesign_lambda(sequences, lambda_val, config)
        all_results.append(results)

    # Format output
    if len(lambda_values) > 1:
        formatted_output = _format_comparative_results(all_results)
    else:
        formatted_output = _format_single_lambda_results(all_results[0])

    # Save to CSV if requested
    output_path = None
    if output_file:
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        _save_results_csv(all_results, output_path)

    # Public payload: flatten to one list of results (each carries its own
    # `lambda`); the per-lambda grouping is kept internally for formatting/CSV.
    flat_results = [record for group in all_results for record in group]

    return {
        "results": flat_results,
        "lambda_values": lambda_values,
        "formatted_output": formatted_output,
        "output_file": str(output_path) if output_path else None,
        "metadata": {
            "input_sequences": sequences,
            "config": jsonable_config(config)
        }
    }

def _parse_input_sequences(input_data: Union[str, Path, List[str]], kwargs: Dict[str, Any]) -> List[str]:
    """Parse input sequences from various input formats."""
    if kwargs.get('sequences'):
        # Comma-separated sequences from command line
        return [seq.strip() for seq in kwargs['sequences'].split(',')]
    elif isinstance(input_data, list):
        # Direct list of sequences
        return input_data
    elif os.path.exists(str(input_data)):
        # FASTA file
        return _read_fasta_file(input_data)
    elif _looks_like_a_path(str(input_data)):
        raise FileNotFoundError(f"Input file not found: {input_data}")
    else:
        # Single sequence string
        return [str(input_data).strip()]

def _parse_lambda_values(kwargs: Dict[str, Any], config: Dict[str, Any]) -> List[float]:
    """Parse lambda values from arguments."""
    # An explicit range wins over the (always-present) single-value default:
    # the MCP tool passes lambda_value=0.0 even when only lambda_range is set.
    if kwargs.get('lambda_range'):
        start, stop, step = kwargs['lambda_range']
        if step <= 0:
            raise ValueError("lambda_range step must be positive")
        lambda_values = []
        current = start
        while current <= stop + 1e-9:
            lambda_values.append(round(current, 10))
            current += step
        return lambda_values or [float(kwargs.get('lambda_value') or 0.0)]
    elif kwargs.get('lambda_value') is not None:
        return [kwargs['lambda_value']]
    else:
        # Default single lambda
        return [0.0]

def _run_lineardesign_lambda(sequences: List[str], lambda_val: float, config: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Run LinearDesign with specific lambda value for multiple sequences.
    Inlined and simplified from original run_lineardesign_lambda function.
    """
    # Resolve the LinearDesign directory (the binary must run from there)
    original_dir = os.getcwd()
    lineardesign_dir = os.path.join(original_dir, config['repo_path'])

    if not os.path.exists(lineardesign_dir):
        raise FileNotFoundError(f"LinearDesign directory not found: {lineardesign_dir}")

    # Do NOT os.chdir() into it: the working directory is process-global
    # and races when tools run in parallel -- the binary only needs its
    # own cwd, so pass cwd= to the subprocess instead (BUG-DE).
    # Create temporary input in FASTA format
    input_text = ""
    for i, seq in enumerate(sequences):
        input_text += f">seq{i+1}\n{seq}\n"

    # Construct command
    cmd = [config['binary_command'], config['script_name'], "--lambda", str(lambda_val)]

    # Run LinearDesign
    process = subprocess.Popen(
        cmd,
        cwd=lineardesign_dir,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    stdout, stderr = process.communicate(input=input_text)

    if process.returncode != 0:
        raise RuntimeError(f"LinearDesign failed: {stderr}")

    # Parse output
    results = _ensure_mrna_present(_parse_multiple_output(stdout, sequences, lambda_val))

    return results


def _parse_multiple_output(output: str, input_sequences: List[str], lambda_val: float) -> List[Dict[str, Any]]:
    """
    Parse LinearDesign output for multiple sequences.
    Inlined from original parse_multiple_output function.
    """
    results = []
    lines = output.strip().split('\n')
    current_result = {}
    seq_index = 0

    for line in lines:
        if line.startswith('>seq'):
            # Starting new sequence result
            if current_result:
                results.append(current_result)
            current_result = {
                'sequence_id': line.strip(),
                'input_protein': input_sequences[seq_index] if seq_index < len(input_sequences) else '',
                'lambda': lambda_val
            }
            seq_index += 1
        elif line.startswith('mRNA sequence:'):
            current_result['mrna_sequence'] = line.split(':')[1].strip()
        elif line.startswith('mRNA structure:'):
            current_result['mrna_structure'] = line.split(':')[1].strip()
        elif 'folding free energy:' in line and 'mRNA CAI:' in line:
            # Parse energy and CAI
            parts = line.split(';')
            energy_part = parts[0].split(':')[1].strip()
            cai_part = parts[1].split(':')[1].strip()

            current_result['folding_free_energy'] = float(energy_part.split()[0])
            current_result['energy_units'] = 'kcal/mol'
            current_result['cai'] = float(cai_part)

    # Add the last result
    if current_result:
        results.append(current_result)

    return results

def _read_fasta_file(filename: Union[str, Path]) -> List[str]:
    """
    Read protein sequences from FASTA file.
    Inlined from original read_fasta_file function.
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

def _save_results_csv(all_results: List[List[Dict[str, Any]]], filename: Union[str, Path]) -> None:
    """Save results to CSV file. Inlined from original save_results_csv."""
    if not all_results:
        return

    fieldnames = ['sequence_id', 'input_protein', 'lambda', 'mrna_sequence',
                  'mrna_structure', 'folding_free_energy', 'cai']

    with open(filename, 'w', newline='') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()

        for result_set in all_results:
            for result in result_set:
                # Only write the specified fields
                row = {field: result.get(field, '') for field in fieldnames}
                writer.writerow(row)

def _format_comparative_results(all_results: List[List[Dict[str, Any]]]) -> str:
    """Format results for comparative analysis. Inlined from original."""
    output = []
    output.append("="*80)
    output.append("LinearDesign Lambda Optimization - Comparative Results")
    output.append("="*80)

    # Group results by sequence
    by_sequence = {}
    for result_set in all_results:
        for result in result_set:
            seq_id = result['sequence_id']
            if seq_id not in by_sequence:
                by_sequence[seq_id] = []
            by_sequence[seq_id].append(result)

    for seq_id, seq_results in by_sequence.items():
        output.append(f"\n{seq_id}: {seq_results[0]['input_protein']}")
        output.append("-" * 60)
        output.append(f"{'Lambda':<8} {'MFE (kcal/mol)':<15} {'CAI':<8} {'mRNA Length':<12}")
        output.append("-" * 60)

        for result in seq_results:
            mfe = result['folding_free_energy']
            cai = result['cai']
            mrna_len = len(result['mrna_sequence'])
            lambda_val = result['lambda']

            output.append(f"{lambda_val:<8} {mfe:<15.2f} {cai:<8.3f} {mrna_len:<12}")

        # Show best lambda for different criteria
        best_cai = max(seq_results, key=lambda x: x['cai'])
        best_mfe = min(seq_results, key=lambda x: x['folding_free_energy'])

        output.append("")
        output.append(f"Best CAI: λ={best_cai['lambda']} (CAI={best_cai['cai']:.3f})")
        output.append(f"Best MFE: λ={best_mfe['lambda']} (MFE={best_mfe['folding_free_energy']:.2f})")

    output.append("="*80)
    return '\n'.join(output)

def _format_single_lambda_results(results: List[Dict[str, Any]]) -> str:
    """Format results for single lambda value. Inlined from original."""
    output = []
    output.append("="*80)
    output.append(f"LinearDesign Results (λ={results[0]['lambda']})")
    output.append("="*80)

    for result in results:
        output.append(f"\n{result['sequence_id']}: {result['input_protein']}")
        output.append(f"mRNA sequence:  {result['mrna_sequence']}")
        output.append(f"mRNA structure: {result['mrna_structure']}")
        output.append(f"MFE: {result['folding_free_energy']} kcal/mol; CAI: {result['cai']}")

    output.append("="*80)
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
    input_group.add_argument('--sequences', '-s', type=str,
                            help='Comma-separated protein sequences')
    input_group.add_argument('--input', '-i', type=str,
                            help='Input FASTA file with protein sequences')

    # Lambda options
    lambda_group = parser.add_mutually_exclusive_group(required=True)
    lambda_group.add_argument('--lambda', '-l', type=float, dest='lambda_value',
                             help='Lambda value (balances MFE vs CAI)')
    lambda_group.add_argument('--lambda-range', nargs=3, type=float,
                             metavar=('START', 'STOP', 'STEP'),
                             help='Lambda range: start stop step')

    # Output and config options
    output_group = parser.add_mutually_exclusive_group()
    output_group.add_argument('--output', '-o', type=str,
                        help='Output CSV file to save results')
    parser.add_argument('--verbose', '-v', action='store_true', default=None,
                        help='Print detailed output including runtime')
    output_group.add_argument('--output-dir', type=str,
                        help='Directory for results (default file: lambda_optimization_results.csv)')
    parser.add_argument('--config', '-c', help='Config file (JSON)')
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

    if args.sequences:
        kwargs['sequences'] = args.sequences
        input_data = ""  # Not used when sequences provided directly
    else:
        input_data = args.input

    if not input_data and not kwargs.get('protein') and not kwargs.get('sequences'):
        print("Error: No input sequence or file provided (the value was empty)",
              file=sys.stderr)
        return 1

    if args.lambda_value is not None:
        kwargs['lambda_value'] = args.lambda_value
    elif args.lambda_range:
        kwargs['lambda_range'] = args.lambda_range

    try:
        # Run optimization
        result = run_lambda_optimization(
            input_data=input_data,
            output_file=resolve_output_target(args, 'lambda_optimization_results.csv'),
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
