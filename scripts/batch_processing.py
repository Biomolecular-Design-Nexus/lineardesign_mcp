#!/usr/bin/env python3
"""
Script: batch_processing.py
Description: High-throughput batch processing with detailed analysis and statistics

Original Use Case: examples/use_case_4_batch_processing.py
Dependencies Removed: None (all were standard library)
Dependencies Inlined: All parsing, formatting, analysis and export functions

Usage:
    python scripts/batch_processing.py --input <input_file> --output <output_file>

Example:
    python scripts/batch_processing.py --input examples/data/test_sequences.fasta --format csv --output results.csv
    python scripts/batch_processing.py --input examples/data/test_sequences.fasta --lambda 2.5 --format json --output results/
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
import subprocess
import sys
import os
import csv
import json
import time
from pathlib import Path
from lib.utils import jsonable_config
from datetime import datetime
from typing import Union, Optional, Dict, Any, List, Tuple
import statistics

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
    "batch_size": 100,
    "verbose": False,
    "supported_formats": ["csv", "json", "text"],
    "calculate_statistics": True
}

# ==============================================================================
# Core Function (main logic extracted from use case)
# ==============================================================================
def _resolve_lambda_values(config: Dict[str, Any]) -> List[float]:
    """Return the lambda values to run: a swept range, else the single lambda."""
    rng = config.get("lambda_range")
    if not rng:
        return [float(config.get("lambda_value", 0.0))]
    start, stop, step = (float(x) for x in rng)
    if step <= 0:
        raise ValueError("lambda_range step must be positive")
    values, value = [], start
    while value <= stop + 1e-9:
        values.append(round(value, 10))
        value += step
    return values or [float(config.get("lambda_value", 0.0))]


def run_batch_processing(
    input_data: Union[str, Path, List[str]],
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    High-throughput batch processing of protein sequences with detailed analysis.

    Args:
        input_data: Path to FASTA file OR directory with FASTA files OR list of sequences
        output_file: Path/directory to save output (optional)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters:
            - lambda_value: lambda parameter value
            - format: output format (csv, json, text)
            - batch_size: number of sequences to process at once
            - verbose: include detailed output

    Returns:
        Dict containing:
            - results: List of optimization results with detailed metrics
            - statistics: Summary statistics
            - output_files: Dict of output file paths
            - metadata: Execution metadata

    Example:
        >>> result = run_batch_processing("examples/data/test_sequences.fasta", format="csv")
        >>> print(f"Processed {len(result['results'])} sequences")
        >>> print(f"Average CAI: {result['statistics']['avg_cai']:.3f}")
    """
    # Setup
    config = {**DEFAULT_CONFIG, **(config or {}), **kwargs}

    # Parse input sequences
    sequences = _parse_batch_input(input_data, config)
    if not sequences:
        raise ValueError("No sequences found in the input")

    print(f"Processing {len(sequences)} sequences...")
    start_time = time.time()

    # Process sequences in batches, sweeping lambda values when requested.
    all_results = []
    batch_size = config['batch_size']
    lambda_values = _resolve_lambda_values(config)
    if len(lambda_values) > 1:
        print(f"Sweeping lambda values: {lambda_values}")

    for lam in lambda_values:
        config['lambda_value'] = lam
        for i in range(0, len(sequences), batch_size):
            batch = sequences[i:i+batch_size]
            print(f"Processing batch {i//batch_size + 1}/{(len(sequences) + batch_size - 1)//batch_size}")

            batch_results = _run_lineardesign_batch(batch, config)
            for record in batch_results:
                record.setdefault('lambda', lam)
            all_results.extend(batch_results)

    total_time = time.time() - start_time

    # Calculate statistics
    statistics_data = _calculate_batch_statistics(all_results, total_time)

    # Format output
    formatted_output = _format_batch_results(all_results, statistics_data)

    # Save output files if requested
    output_files = {}
    if output_file:
        output_files = _save_batch_output(all_results, statistics_data, output_file, config,
                                          output_is_dir=bool(config.get('output_is_dir')))

    return {
        "results": all_results,
        "statistics": statistics_data,
        "formatted_output": formatted_output,
        "output_files": output_files,
        "metadata": {
            "total_sequences": len(sequences),
            "total_time": total_time,
            "config": jsonable_config(config)
        }
    }

def _parse_batch_input(input_data: Union[str, Path, List[str]], config: Dict[str, Any]) -> List[Tuple[str, str]]:
    """Parse input for batch processing. Returns list of (seq_id, sequence) tuples."""
    if isinstance(input_data, list):
        # Direct list of sequences
        return [(f"seq{i+1}", seq) for i, seq in enumerate(input_data)]
    elif os.path.isdir(str(input_data)):
        # Directory with FASTA files
        return _read_directory_fasta(input_data)
    elif os.path.isfile(str(input_data)):
        # Single FASTA file
        return _read_fasta_file_with_ids(input_data)
    else:
        raise ValueError(f"Input not found or not supported: {input_data}")

def _run_lineardesign_batch(sequences: List[Tuple[str, str]], config: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Run LinearDesign for a batch of sequences with detailed metrics.
    Inlined and enhanced from original run_lineardesign_batch function.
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
    for seq_id, seq in sequences:
        input_text += f">{seq_id}\n{seq}\n"

    # Construct command
    cmd = [config['binary_command'], config['script_name'], "--lambda", str(config['lambda_value'])]
    if config['verbose']:
        cmd.append("--verbose")

    # Run LinearDesign and measure time
    batch_start_time = time.time()
    process = subprocess.Popen(
        cmd,
        cwd=lineardesign_dir,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    stdout, stderr = process.communicate(input=input_text)
    batch_runtime = time.time() - batch_start_time

    if process.returncode != 0:
        raise RuntimeError(f"LinearDesign failed: {stderr}")

    # Parse output with enhanced metrics
    results = _ensure_mrna_present(_parse_batch_output(stdout, sequences, config['lambda_value'], batch_runtime, config))

    return results


def _parse_batch_output(output: str, input_sequences: List[Tuple[str, str]], lambda_val: float, batch_runtime: float, config: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Parse LinearDesign output for batch processing with enhanced metrics.
    Enhanced version with detailed structural analysis.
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
                # Calculate additional metrics before appending
                current_result = _enhance_result_metrics(current_result)
                results.append(current_result)

            seq_id = line[1:].strip()
            current_result = {
                'sequence_id': seq_id,
                'input_protein': sequence_map.get(seq_id, ''),
                'input_length': len(sequence_map.get(seq_id, '')),
                'lambda': lambda_val,
                'timestamp': datetime.now().isoformat()
            }
            seq_index += 1
        elif line.startswith('mRNA sequence:'):
            current_result['mrna_sequence'] = line.split(':')[1].strip()
            current_result['mrna_length'] = len(current_result['mrna_sequence'])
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
        elif line.startswith('Runtime:') and config.get('verbose'):
            runtime_str = line.split(':')[1].strip()
            current_result['individual_runtime'] = runtime_str

    # Add the last result
    if current_result:
        current_result = _enhance_result_metrics(current_result)
        results.append(current_result)

    # Add batch timing info
    avg_time_per_seq = batch_runtime / len(results) if results else 0
    for result in results:
        result['avg_batch_time'] = avg_time_per_seq

    return results

def _enhance_result_metrics(result: Dict[str, Any]) -> Dict[str, Any]:
    """Add enhanced structural and sequence metrics to result."""
    if 'mrna_structure' in result:
        structure = result['mrna_structure']

        # Count paired and unpaired nucleotides
        paired_count = structure.count('(') + structure.count(')')
        unpaired_count = structure.count('.')
        total_count = len(structure)

        result['base_pairs'] = paired_count // 2  # Each pair counted twice
        result['paired_ratio'] = paired_count / total_count if total_count > 0 else 0
        result['unpaired_ratio'] = unpaired_count / total_count if total_count > 0 else 0

        # Structure complexity (simple measure)
        result['structure_complexity'] = len([c for c in structure if c in '()'])

    return result

def _read_fasta_file_with_ids(filename: Union[str, Path]) -> List[Tuple[str, str]]:
    """Read protein sequences from FASTA file with sequence IDs."""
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

def _read_directory_fasta(directory: Union[str, Path]) -> List[Tuple[str, str]]:
    """Read all FASTA files from a directory."""
    import glob

    sequences = []
    fasta_files = glob.glob(os.path.join(str(directory), "*.fasta")) + \
                  glob.glob(os.path.join(str(directory), "*.fa"))

    for fasta_file in fasta_files:
        file_sequences = _read_fasta_file_with_ids(fasta_file)
        # Add filename prefix to sequence IDs
        filename = Path(fasta_file).stem
        prefixed_sequences = [(f"{filename}_{seq_id}", seq) for seq_id, seq in file_sequences]
        sequences.extend(prefixed_sequences)

    return sequences

def _calculate_batch_statistics(results: List[Dict[str, Any]], total_time: float) -> Dict[str, Any]:
    """Calculate comprehensive statistics for batch results."""
    if not results:
        return {}

    # Extract numeric values
    cai_values = [r['cai'] for r in results if 'cai' in r]
    mfe_values = [r['folding_free_energy'] for r in results if 'folding_free_energy' in r]
    mrna_lengths = [r['mrna_length'] for r in results if 'mrna_length' in r]
    protein_lengths = [r['input_length'] for r in results if 'input_length' in r]

    stats = {
        'total_sequences': len(results),
        'total_runtime': f"{total_time:.3f} seconds",
        'avg_runtime_per_sequence': f"{total_time / len(results):.6f} seconds",

        # CAI statistics
        'avg_cai': statistics.mean(cai_values) if cai_values else 0,
        'min_cai': min(cai_values) if cai_values else 0,
        'max_cai': max(cai_values) if cai_values else 0,
        'std_cai': statistics.stdev(cai_values) if len(cai_values) > 1 else 0,

        # MFE statistics
        'avg_mfe': statistics.mean(mfe_values) if mfe_values else 0,
        'min_mfe': min(mfe_values) if mfe_values else 0,
        'max_mfe': max(mfe_values) if mfe_values else 0,
        'std_mfe': statistics.stdev(mfe_values) if len(mfe_values) > 1 else 0,

        # Length statistics
        'avg_mrna_length': statistics.mean(mrna_lengths) if mrna_lengths else 0,
        'avg_protein_length': statistics.mean(protein_lengths) if protein_lengths else 0,

        # Performance metrics
        'sequences_per_second': len(results) / total_time if total_time > 0 else 0
    }

    return stats

def _format_batch_results(results: List[Dict[str, Any]], statistics_data: Dict[str, Any]) -> str:
    """Format batch processing results with summary statistics."""
    output = []
    output.append("="*80)
    output.append("LinearDesign Batch Processing Results")
    output.append("="*80)

    # Summary statistics
    output.append("\nSummary Statistics:")
    output.append("-" * 40)
    output.append(f"Total sequences processed: {statistics_data.get('total_sequences', 0)}")
    output.append(f"Total runtime: {statistics_data.get('total_runtime', 'N/A')}")
    output.append(f"Average runtime per sequence: {statistics_data.get('avg_runtime_per_sequence', 'N/A')}")
    output.append(f"Processing speed: {statistics_data.get('sequences_per_second', 0):.2f} sequences/second")

    output.append(f"\nCAI Statistics:")
    output.append(f"  Average: {statistics_data.get('avg_cai', 0):.3f}")
    output.append(f"  Range: {statistics_data.get('min_cai', 0):.3f} - {statistics_data.get('max_cai', 0):.3f}")
    output.append(f"  Std Dev: {statistics_data.get('std_cai', 0):.3f}")

    output.append(f"\nMFE Statistics:")
    output.append(f"  Average: {statistics_data.get('avg_mfe', 0):.2f} kcal/mol")
    output.append(f"  Range: {statistics_data.get('min_mfe', 0):.2f} - {statistics_data.get('max_mfe', 0):.2f} kcal/mol")
    output.append(f"  Std Dev: {statistics_data.get('std_mfe', 0):.2f}")

    # Sample results (first few)
    output.append("\nSample Results (first 5 sequences):")
    output.append("-" * 40)
    for i, result in enumerate(results[:5]):
        output.append(f"\n{result['sequence_id']}: {result['input_protein']}")
        output.append(f"  mRNA: {result['mrna_sequence']}")
        output.append(f"  Structure: {result['mrna_structure']}")
        output.append(f"  MFE: {result['folding_free_energy']} kcal/mol; CAI: {result['cai']}")

    if len(results) > 5:
        output.append(f"\n... and {len(results) - 5} more sequences")

    output.append("="*80)
    return '\n'.join(output)

def _save_batch_output(results: List[Dict[str, Any]], statistics_data: Dict[str, Any],
                      output_path: Union[str, Path], config: Dict[str, Any],
                      output_is_dir: bool = False) -> Dict[str, str]:
    """Save batch results in specified format(s).

    ``output_is_dir`` is set by --output-dir. Without it the target is
    classified by Path.suffix, which misreads a dotted directory
    (e.g. /tmp/tmp.ab12 or results/v1.0) as a file (BUG-CI).
    """
    output_path = Path(output_path)
    format_type = config.get('format', 'text')
    output_files = {}

    # Ensure output directory exists
    if output_is_dir:
        # output_path is a directory: write batch_results.<ext> inside it
        output_path.mkdir(parents=True, exist_ok=True)
        base_path = output_path / "batch_results"
        base_dir = output_path
    elif output_path.suffix:
        # output_path is a file
        output_path.parent.mkdir(parents=True, exist_ok=True)
        base_path = output_path.with_suffix('')
        base_dir = output_path.parent
    else:
        # output_path is a directory
        output_path.mkdir(parents=True, exist_ok=True)
        base_path = output_path / "batch_results"
        base_dir = output_path

    if format_type == 'csv' or format_type == 'all':
        # Save as CSV
        csv_file = base_path.with_suffix('.csv')
        _save_csv_output(results, csv_file)
        output_files['csv'] = str(csv_file)

    if format_type == 'json' or format_type == 'all':
        # Save as JSON
        json_file = base_path.with_suffix('.json')
        _save_json_output(results, statistics_data, json_file)
        output_files['json'] = str(json_file)

    if format_type == 'text' or format_type == 'all':
        # Save formatted text
        text_file = base_path.with_suffix('.txt')
        formatted_output = _format_batch_results(results, statistics_data)
        with open(text_file, 'w') as f:
            f.write(formatted_output)
        output_files['text'] = str(text_file)

    return output_files

def _save_csv_output(results: List[Dict[str, Any]], filename: Union[str, Path]) -> None:
    """Save results to CSV file with comprehensive fields."""
    if not results:
        return

    fieldnames = [
        'sequence_id', 'input_protein', 'input_length', 'lambda', 'mrna_sequence', 'mrna_length',
        'mrna_structure', 'folding_free_energy', 'cai', 'base_pairs', 'paired_ratio',
        'unpaired_ratio', 'structure_complexity', 'individual_runtime', 'timestamp'
    ]

    with open(filename, 'w', newline='') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()

        for result in results:
            # Only write the specified fields
            row = {field: result.get(field, '') for field in fieldnames}
            writer.writerow(row)

def _save_json_output(results: List[Dict[str, Any]], statistics_data: Dict[str, Any],
                     filename: Union[str, Path]) -> None:
    """Save results and statistics to JSON file."""
    data = {
        'metadata': {
            'generated_at': datetime.now().isoformat(),
            'total_sequences': len(results),
        },
        'statistics': statistics_data,
        'results': results
    }

    with open(filename, 'w') as f:
        json.dump(data, f, indent=2, default=str)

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
    parser.add_argument('--input', '-i', type=str, required=True,
                        help='Input FASTA file or directory with FASTA files')

    # Processing options
    parser.add_argument('--lambda', type=float, default=None,
                        help='Lambda parameter value (default: 0.0)')
    parser.add_argument('--lambda-range', nargs=3, type=float, metavar=('START', 'STOP', 'STEP'),
                        help='Sweep a lambda range (used with --comprehensive)')
    parser.add_argument('--comprehensive', action='store_true',
                        help='Run every lambda in --lambda-range and save all output formats')
    parser.add_argument('--batch-size', type=int, default=None,
                        help='Number of sequences to process per batch (default: 100)')

    # Output options
    output_group = parser.add_mutually_exclusive_group()
    output_group.add_argument('--output', '-o', type=str,
                        help='Output file or directory to save results: a path '
                             'with an extension (results.csv) is a file, a path '
                             'without one (results) is a directory')
    output_group.add_argument('--output-dir', type=str,
                        help='Directory for results (batch_results.{csv,json,txt})')
    parser.add_argument('--format', type=str, choices=['csv', 'json', 'text', 'all'],
                        default=None, help='Output format (default: text)')

    # Config options
    parser.add_argument('--config', '-c', help='Config file (JSON)')
    parser.add_argument('--repo-path', type=str, default=None,
                        help='Path to LinearDesign repository')
    parser.add_argument('--verbose', '-v', action='store_true', default=None,
                        help='Include detailed timing information')

    args = parser.parse_args()

    # Load config if provided
    config = None
    if args.config:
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
    if args.batch_size is not None:
        kwargs['batch_size'] = args.batch_size
    if args.comprehensive:
        kwargs['format'] = 'all'
    elif args.format is not None:
        kwargs['format'] = args.format
    if args.output_dir:
        # tell the writer that the target is a directory (BUG-CI)
        kwargs['output_is_dir'] = True
    if args.comprehensive:
        kwargs['comprehensive'] = True
    if args.lambda_range:
        kwargs['lambda_range'] = args.lambda_range

    try:
        # Run batch processing
        result = run_batch_processing(
            input_data=args.input,
            output_file=args.output_dir or args.output,
            config=config,
            **kwargs
        )

        print(result['formatted_output'])

        if result['output_files']:
            print(f"\nOutput files saved:")
            for format_name, file_path in result['output_files'].items():
                print(f"  {format_name.upper()}: {file_path}")

        return 0

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

if __name__ == '__main__':
    sys.exit(main())
