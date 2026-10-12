#!/usr/bin/env python3
"""
Script: codon_usage_optimization.py
Description: Organism-specific codon usage optimization using LinearDesign

Original Use Case: examples/use_case_3_codon_usage_optimization.py
Dependencies Removed: None (all were standard library)
Dependencies Inlined: All parsing, formatting and codon table handling functions

Usage:
    python scripts/codon_usage_optimization.py --input <input_file> --output <output_file>

Example:
    python scripts/codon_usage_optimization.py --protein MNDTEAI --organism yeast --output results.txt
    python scripts/codon_usage_optimization.py --input examples/data/small_proteins.fasta --compare-organisms --output results.txt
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
from typing import Union, Optional, Dict, Any, List, Tuple

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
DEFAULT_CONFIG = {
    "repo_path": "repo/LinearDesign",
    "binary_command": "python2",
    "script_name": "lineardesign",
    "lambda_value": 0.0,
    "validate_sequences": True,
    "valid_amino_acids": set('ACDEFGHIKLMNPQRSTVWY*'),
    "supported_organisms": ["human", "yeast"],  # == codon_table_map (bundled)
    "codon_table_map": {
        "human": "examples/data/codon_usage_freq_table_human.csv",
        "yeast": "examples/data/codon_usage_freq_table_yeast.csv",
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


def run_codon_usage_optimization(
    input_data: Union[str, Path, List[str]],
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Optimize protein sequences with organism-specific codon usage tables.

    Args:
        input_data: Protein sequence(s) string OR path to input file OR list of sequences
        output_file: Path to save output (optional)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters:
            - protein: single protein sequence
            - organism: organism type (human, yeast, etc.)
            - codon_table: path to custom codon table file
            - compare_organisms: bool, compare multiple organisms
            - lambda_value: lambda parameter value

    Returns:
        Dict containing:
            - results: List of optimization results
            - organisms: List of organisms used
            - output_file: Path to output file (if saved)
            - metadata: Execution metadata

    Example:
        >>> result = run_codon_usage_optimization("MNDTEAI", organism="yeast")
        >>> print(result['results'][0]['cai'])
        >>>
        >>> result = run_codon_usage_optimization("examples/data/small_proteins.fasta",
        ...                                      compare_organisms=True, output_file="results.txt")
    """
    # Setup
    config = {**DEFAULT_CONFIG, **(config or {}), **kwargs}

    # Parse input sequences
    sequences = _parse_input_sequences(input_data, kwargs)

    # Determine organisms and codon tables to use
    organisms, codon_tables = _determine_organisms_and_tables(config, kwargs)

    print(f"Processing {len(sequences)} sequences with {len(organisms)} organism(s): {organisms}")

    # Run optimization for each organism
    all_results = []
    for org, codon_table in zip(organisms, codon_tables):
        print(f"Running optimization for {org}...")
        results = _run_lineardesign_codon_usage(sequences, codon_table, config)

        # Add organism info to results
        for result in results:
            result['organism'] = org

        all_results.extend(results)

    # Format output
    if len(organisms) > 1:
        formatted_output = _format_comparison_results(all_results, organisms)
    else:
        formatted_output = _format_single_organism_results(all_results)

    # Save output if requested
    output_path = None
    if output_file:
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w') as f:
            f.write(formatted_output)

    return {
        "results": all_results,
        "organisms": organisms,
        "formatted_output": formatted_output,
        "output_file": str(output_path) if output_path else None,
        "metadata": {
            "input_sequences": sequences,
            "codon_tables": codon_tables,
            "config": jsonable_config(config)
        }
    }

def _parse_input_sequences(input_data: Union[str, Path, List[str]], kwargs: Dict[str, Any]) -> List[Tuple[str, str]]:
    """Parse input sequences from various input formats. Returns list of (seq_id, sequence) tuples."""
    if kwargs.get('protein'):
        # Single protein sequence from command line
        return [("protein", kwargs['protein'].strip())]
    elif isinstance(input_data, list):
        # Direct list of sequences
        return [(f"seq{i+1}", seq) for i, seq in enumerate(input_data)]
    elif os.path.exists(str(input_data)):
        # FASTA file
        return _read_fasta_file_with_ids(input_data)
    elif _looks_like_a_path(str(input_data)):
        raise FileNotFoundError(f"Input file not found: {input_data}")
    else:
        # Single sequence string
        return [("sequence", str(input_data).strip())]

def _determine_organisms_and_tables(config: Dict[str, Any], kwargs: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    """Determine which organisms and codon tables to use."""
    if kwargs.get('organisms'):
        # Explicit organism list from the CLI / submit tool
        organisms = list(kwargs['organisms'])
        missing = [org for org in organisms if org not in config['codon_table_map']]
        if missing:
            raise ValueError(
                f"Unsupported organism(s): {missing}. "
                f"Supported: {list(config['codon_table_map'].keys())}"
            )
        codon_tables = [config['codon_table_map'][org] for org in organisms]
    elif kwargs.get('compare_organisms'):
        # Compare all supported organisms
        organisms = list(config['codon_table_map'].keys())
        codon_tables = [config['codon_table_map'][org] for org in organisms]
    elif kwargs.get('codon_table'):
        # Custom codon table
        organisms = ["custom"]
        codon_tables = [kwargs['codon_table']]
    elif kwargs.get('organism'):
        # Single organism
        org = kwargs['organism']
        if org in config['codon_table_map']:
            organisms = [org]
            codon_tables = [config['codon_table_map'][org]]
        else:
            raise ValueError(f"Unsupported organism: {org}. Supported: {list(config['codon_table_map'].keys())}")
    else:
        # Default to human
        organisms = ["human"]
        codon_tables = [config['codon_table_map']['human']]

    return organisms, codon_tables

def _run_lineardesign_codon_usage(sequences: List[Tuple[str, str]], codon_table_file: str, config: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Run LinearDesign with custom codon usage table.
    Inlined and simplified from original run_lineardesign_codon_usage function.
    """
    # Resolve the LinearDesign directory (the binary must run from there)
    original_dir = os.getcwd()
    lineardesign_dir = os.path.join(original_dir, config['repo_path'])

    if not os.path.exists(lineardesign_dir):
        raise FileNotFoundError(f"LinearDesign directory not found: {lineardesign_dir}")

    # Verify codon table file exists
    codon_table_path = os.path.join(original_dir, codon_table_file)
    if not os.path.exists(codon_table_path):
        raise FileNotFoundError(f"Codon usage table not found: {codon_table_path}")

    # Do NOT os.chdir() into it: the working directory is process-global
    # and races when tools run in parallel -- the binary only needs its
    # own cwd, so pass cwd= to the subprocess instead (BUG-DE).
    # Create temporary input in FASTA format
    input_text = ""
    for seq_id, seq in sequences:
        input_text += f">{seq_id}\n{seq}\n"

    # Construct command with codon usage table
    cmd = [
        config['binary_command'],
        config['script_name'],
        "--lambda", str(config['lambda_value']),
        "--codonusage", codon_table_path
    ]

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
    results = _ensure_mrna_present(_parse_codon_usage_output(stdout, sequences, config['lambda_value']))

    return results


def _parse_codon_usage_output(output: str, input_sequences: List[Tuple[str, str]], lambda_val: float) -> List[Dict[str, Any]]:
    """
    Parse LinearDesign output for codon usage optimization.
    Similar to _parse_multiple_output but adapted for codon usage.
    """
    results = []
    lines = output.strip().split('\n')
    current_result = {}
    seq_index = 0
    sequence_map = {seq_id: seq for seq_id, seq in input_sequences}

    for line in lines:
        if line.startswith('>'):
            # Starting new sequence result
            if current_result:
                results.append(current_result)

            seq_id = line[1:].strip()  # Remove '>' prefix
            current_result = {
                'sequence_id': seq_id,
                'input_protein': sequence_map.get(seq_id, ''),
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

def _read_fasta_file_with_ids(filename: Union[str, Path]) -> List[Tuple[str, str]]:
    """
    Read protein sequences from FASTA file with sequence IDs.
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

def _format_single_organism_results(results: List[Dict[str, Any]]) -> str:
    """Format results for single organism optimization."""
    if not results:
        return "No results to display."

    organism = results[0].get('organism', 'unknown')
    output = []
    output.append("="*80)
    output.append(f"LinearDesign Codon Usage Optimization - {organism.title()}")
    output.append("="*80)

    for result in results:
        output.append(f"\nSequence ID: {result['sequence_id']}")
        output.append(f"Input protein: {result['input_protein']}")
        output.append(f"mRNA sequence:  {result['mrna_sequence']}")
        output.append(f"mRNA structure: {result['mrna_structure']}")
        output.append(f"MFE: {result['folding_free_energy']} kcal/mol; CAI: {result['cai']}")

    output.append("="*80)
    return '\n'.join(output)

def _format_comparison_results(all_results: List[Dict[str, Any]], organisms: List[str]) -> str:
    """Format results for organism comparison."""
    output = []
    output.append("="*80)
    output.append("LinearDesign Codon Usage Optimization - Organism Comparison")
    output.append("="*80)

    # Group results by sequence
    by_sequence = {}
    for result in all_results:
        seq_id = result['sequence_id']
        if seq_id not in by_sequence:
            by_sequence[seq_id] = []
        by_sequence[seq_id].append(result)

    for seq_id, seq_results in by_sequence.items():
        output.append(f"\nSequence ID: {seq_id} - {seq_results[0]['input_protein']}")
        output.append("-" * 70)
        output.append(f"{'Organism':<12} {'MFE (kcal/mol)':<15} {'CAI':<8} {'mRNA Length':<12}")
        output.append("-" * 70)

        for result in seq_results:
            org = result.get('organism', 'unknown')
            mfe = result['folding_free_energy']
            cai = result['cai']
            mrna_len = len(result['mrna_sequence'])

            output.append(f"{org:<12} {mfe:<15.2f} {cai:<8.3f} {mrna_len:<12}")

        # Show best organism for different criteria
        best_cai = max(seq_results, key=lambda x: x['cai'])
        best_mfe = min(seq_results, key=lambda x: x['folding_free_energy'])

        output.append("")
        output.append(f"Best CAI: {best_cai['organism']} (CAI={best_cai['cai']:.3f})")
        output.append(f"Best MFE: {best_mfe['organism']} (MFE={best_mfe['folding_free_energy']:.2f})")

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
    input_group.add_argument('--protein', '-p', type=str,
                           help='Single protein sequence (single letter amino acid codes)')
    input_group.add_argument('--input', '-i', type=str,
                           help='Input FASTA file with protein sequences')

    # Organism/codon table options
    codon_group = parser.add_mutually_exclusive_group()
    codon_group.add_argument('--organism', type=str, choices=['human', 'yeast'],
                           help='Organism type for codon usage optimization')
    codon_group.add_argument('--codon-table', type=str,
                           help='Path to custom codon usage frequency table (CSV)')
    codon_group.add_argument('--compare-organisms', action='store_true',
                           help='Compare optimization across different organisms')
    codon_group.add_argument('--organisms', type=str,
                           help='Comma-separated organisms to compare (e.g. human,yeast)')

    # Output and config options
    output_group = parser.add_mutually_exclusive_group()
    output_group.add_argument('--output', '-o', type=str,
                        help='Output file to save results')
    parser.add_argument('--verbose', '-v', action='store_true', default=None,
                        help='Print detailed output including runtime')
    output_group.add_argument('--output-dir', type=str,
                        help='Directory for results (default file: codon_usage_optimization_results.txt)')
    parser.add_argument('--config', '-c', help='Config file (JSON)')
    parser.add_argument('--lambda', type=float, default=None,
                        help='Lambda parameter value (default: 0.0)')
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
    if getattr(args, 'lambda') is not None:
        kwargs['lambda_value'] = getattr(args, 'lambda')

    if args.protein:
        kwargs['protein'] = args.protein
        input_data = ""  # Not used when protein provided directly
    else:
        input_data = args.input

    if not input_data and not kwargs.get('protein') and not kwargs.get('sequences'):
        print("Error: No input sequence or file provided (the value was empty)",
              file=sys.stderr)
        return 1

    if args.organism:
        kwargs['organism'] = args.organism
    elif args.codon_table:
        kwargs['codon_table'] = args.codon_table
    elif args.organisms:
        kwargs['organisms'] = [o.strip() for o in args.organisms.split(',') if o.strip()]
    elif args.compare_organisms:
        kwargs['compare_organisms'] = True
    else:
        # Default to human
        kwargs['organism'] = 'human'

    try:
        # Run optimization
        result = run_codon_usage_optimization(
            input_data=input_data,
            output_file=resolve_output_target(args, 'codon_usage_optimization_results.txt'),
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
