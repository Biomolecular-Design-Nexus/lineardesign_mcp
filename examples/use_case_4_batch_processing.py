#!/usr/bin/env python3
"""
LinearDesign Use Case 4: Batch Processing with Detailed Analysis

This script provides production-level batch processing of protein sequences
with comprehensive analysis, detailed output, and various export formats.

Key features:
- High-throughput batch processing
- Detailed analysis with runtime statistics
- Multiple output formats (CSV, JSON, FASTA)
- Progress tracking and error handling
- Quality metrics and summary statistics

Usage:
    python examples/use_case_4_batch_processing.py --input <large_protein_set.fasta> --output-dir results/
    python examples/use_case_4_batch_processing.py --input <proteins.fasta> --lambda 2.5 --format json
    python examples/use_case_4_batch_processing.py --directory <protein_files/> --batch-size 50
"""

import argparse
import subprocess
import sys
import os
import csv
import json
import time
from pathlib import Path
from datetime import datetime
import glob

def run_lineardesign_batch(sequences, lambda_val=0.0, verbose=True, repo_path="repo/LinearDesign"):
    """
    Run LinearDesign for a batch of sequences.

    Args:
        sequences (list): List of (seq_id, protein_sequence) tuples
        lambda_val (float): Lambda parameter value
        verbose (bool): Whether to include verbose output
        repo_path (str): Path to LinearDesign repository

    Returns:
        list: List of results with detailed metrics
    """
    # Change to LinearDesign directory
    original_dir = os.getcwd()
    lineardesign_dir = os.path.join(original_dir, repo_path)

    if not os.path.exists(lineardesign_dir):
        raise FileNotFoundError(f"LinearDesign directory not found: {lineardesign_dir}")

    os.chdir(lineardesign_dir)

    try:
        # Create input text
        input_text = ""
        for seq_id, seq in sequences:
            input_text += f">{seq_id}\n{seq}\n"

        # Construct command
        cmd = ["python2", "lineardesign", "--lambda", str(lambda_val)]
        if verbose:
            cmd.append("--verbose")

        # Track timing
        start_time = time.time()

        # Run LinearDesign
        process = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        stdout, stderr = process.communicate(input=input_text)

        total_time = time.time() - start_time

        if process.returncode != 0:
            raise RuntimeError(f"LinearDesign failed: {stderr}")

        # Parse output with detailed metrics
        results = parse_batch_output(stdout, sequences, lambda_val, total_time, verbose)

        return results

    finally:
        # Return to original directory
        os.chdir(original_dir)

def parse_batch_output(output, input_sequences, lambda_val, total_time, verbose):
    """
    Parse LinearDesign output with detailed metrics.

    Args:
        output (str): Raw output from LinearDesign
        input_sequences (list): Original input sequences
        lambda_val (float): Lambda value used
        total_time (float): Total execution time
        verbose (bool): Whether verbose output was used

    Returns:
        list: List of detailed results
    """
    results = []
    lines = output.strip().split('\n')
    current_result = {}
    seq_index = 0
    input_dict = {seq_id: seq for seq_id, seq in input_sequences}

    for line in lines:
        if line.startswith('>'):
            # Starting new sequence result
            if current_result:
                results.append(current_result)

            seq_id = line[1:].strip()
            protein_seq = input_dict.get(seq_id, '')

            current_result = {
                'sequence_id': seq_id,
                'input_protein': protein_seq,
                'input_length': len(protein_seq),
                'lambda': lambda_val,
                'timestamp': datetime.now().isoformat(),
                'total_batch_time': total_time
            }
            seq_index += 1

        elif line.startswith('Input protein:') and verbose:
            # Verbose mode - extract input protein
            current_result['input_protein'] = line.split(':')[1].strip()

        elif line.startswith('Using lambda') and verbose:
            # Verbose mode - extract parameters
            current_result['verbose_info'] = line.strip()

        elif line.startswith('mRNA sequence:'):
            mrna_seq = line.split(':')[1].strip()
            current_result['mrna_sequence'] = mrna_seq
            current_result['mrna_length'] = len(mrna_seq)

        elif line.startswith('mRNA structure:'):
            structure = line.split(':')[1].strip()
            current_result['mrna_structure'] = structure
            # Calculate structure metrics
            current_result.update(analyze_structure(structure))

        elif 'folding free energy:' in line and 'mRNA CAI:' in line:
            # Parse energy and CAI
            parts = line.split(';')
            energy_part = parts[0].split(':')[1].strip()
            cai_part = parts[1].split(':')[1].strip()

            current_result['folding_free_energy'] = float(energy_part.split()[0])
            current_result['energy_units'] = 'kcal/mol'
            current_result['cai'] = float(cai_part)

        elif line.startswith('Runtime:') and verbose:
            runtime_str = line.split(':')[1].strip()
            current_result['individual_runtime'] = runtime_str

    # Only keep records that actually carry an optimisation result; a
    # sequence the binary could not process (very long input) would otherwise
    # be counted as "processed" with CAI/MFE of 0.
    if current_result and 'mrna_sequence' in current_result and 'cai' in current_result:
        results.append(current_result)

    return results

def analyze_structure(structure):
    """
    Analyze RNA secondary structure and extract metrics.

    Args:
        structure (str): Dot-bracket notation structure

    Returns:
        dict: Structure analysis metrics
    """
    total_length = len(structure)
    paired_count = structure.count('(') + structure.count(')')
    unpaired_count = structure.count('.')

    # Count different structure elements
    stem_pairs = structure.count('(')  # Number of base pairs
    unpaired_ratio = unpaired_count / total_length if total_length > 0 else 0
    paired_ratio = paired_count / total_length if total_length > 0 else 0

    # Estimate structure complexity (number of structure changes)
    structure_changes = 0
    prev_char = ''
    for char in structure:
        if char != prev_char:
            structure_changes += 1
        prev_char = char

    return {
        'structure_length': total_length,
        'base_pairs': stem_pairs,
        'unpaired_bases': unpaired_count,
        'paired_ratio': paired_ratio,
        'unpaired_ratio': unpaired_ratio,
        'structure_complexity': structure_changes
    }

def read_sequences_from_files(file_paths):
    """
    Read protein sequences from multiple files.

    Args:
        file_paths (list): List of file paths

    Returns:
        list: List of (seq_id, sequence) tuples
    """
    sequences = []

    for file_path in file_paths:
        file_sequences = read_single_file(file_path)
        sequences.extend(file_sequences)

    return sequences

def read_single_file(file_path):
    """Read sequences from a single file."""
    sequences = []
    file_name = Path(file_path).stem

    with open(file_path, 'r') as f:
        content = f.read().strip()

    if content.startswith('>'):
        # FASTA format
        current_seq = ""
        current_id = ""
        for line in content.split('\n'):
            if line.startswith('>'):
                if current_seq:
                    sequences.append((current_id, current_seq))
                current_id = line[1:].strip()
                current_seq = ""
            else:
                current_seq += line.strip()
        if current_seq:
            sequences.append((current_id, current_seq))
    else:
        # Plain text - one sequence per line
        for i, line in enumerate(content.split('\n'), 1):
            line = line.strip()
            if line:
                seq_id = f"{file_name}_seq{i}"
                sequences.append((seq_id, line))

    return sequences

def process_in_batches(sequences, batch_size, lambda_val, repo_path):
    """Process sequences in batches to avoid memory issues."""
    all_results = []
    total_batches = (len(sequences) + batch_size - 1) // batch_size

    for i in range(0, len(sequences), batch_size):
        batch = sequences[i:i + batch_size]
        batch_num = (i // batch_size) + 1

        print(f"Processing batch {batch_num}/{total_batches} ({len(batch)} sequences)...")

        try:
            batch_results = run_lineardesign_batch(batch, lambda_val, verbose=True, repo_path=repo_path)
            all_results.extend(batch_results)
        except Exception as e:
            print(f"Error processing batch {batch_num}: {e}", file=sys.stderr)

    return all_results

def save_results(results, output_path, format_type='csv'):
    """Save results in specified format."""
    if format_type == 'csv':
        save_csv(results, output_path)
    elif format_type == 'json':
        save_json(results, output_path)
    elif format_type == 'fasta':
        save_fasta(results, output_path)
    else:
        raise ValueError(f"Unknown format: {format_type}")

def save_csv(results, output_path):
    """Save results to CSV file."""
    if not results:
        return

    fieldnames = [
        'sequence_id', 'input_protein', 'input_length', 'lambda',
        'mrna_sequence', 'mrna_length', 'mrna_structure',
        'folding_free_energy', 'cai', 'base_pairs', 'paired_ratio',
        'unpaired_ratio', 'structure_complexity', 'individual_runtime',
        'timestamp'
    ]

    with open(output_path, 'w', newline='') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()

        for result in results:
            row = {field: result.get(field, '') for field in fieldnames}
            writer.writerow(row)

def save_json(results, output_path):
    """Save results to JSON file."""
    with open(output_path, 'w') as f:
        json.dump(results, f, indent=2)

def save_fasta(results, output_path):
    """Save mRNA sequences to FASTA file."""
    with open(output_path, 'w') as f:
        for result in results:
            seq_id = result['sequence_id']
            mrna_seq = result.get('mrna_sequence', '')
            cai = result.get('cai', 0)
            mfe = result.get('folding_free_energy', 0)

            f.write(f">{seq_id} CAI={cai:.3f} MFE={mfe:.2f}\n")
            f.write(f"{mrna_seq}\n")

def generate_summary_report(results):
    """Generate summary statistics report."""
    if not results:
        return "No results to summarize."

    total_seqs = len(results)
    avg_cai = sum(r.get('cai', 0) for r in results) / total_seqs
    avg_mfe = sum(r.get('folding_free_energy', 0) for r in results) / total_seqs
    avg_paired_ratio = sum(r.get('paired_ratio', 0) for r in results) / total_seqs

    cai_values = [r.get('cai', 0) for r in results]
    mfe_values = [r.get('folding_free_energy', 0) for r in results]

    max_cai = max(cai_values)
    min_cai = min(cai_values)
    max_mfe = max(mfe_values)
    min_mfe = min(mfe_values)

    report = f"""
BatchProcessing Summary Report
==============================
Total sequences processed: {total_seqs}
Processing timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

CAI Statistics:
  Average: {avg_cai:.3f}
  Range: {min_cai:.3f} - {max_cai:.3f}

MFE Statistics:
  Average: {avg_mfe:.2f} kcal/mol
  Range: {min_mfe:.2f} - {max_mfe:.2f} kcal/mol

Structure Statistics:
  Average paired ratio: {avg_paired_ratio:.3f}

Performance:
  Total runtime: {results[0].get('total_batch_time', 0):.2f} seconds
  Average per sequence: {results[0].get('total_batch_time', 0) / total_seqs:.3f} seconds
==============================
"""

    return report

def main():
    parser = argparse.ArgumentParser(
        description="Batch processing of protein sequences with detailed analysis using LinearDesign",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    %(prog)s --input <proteins.fasta> --output results.csv
    %(prog)s --directory <protein_files/> --batch-size 50 --format json
    %(prog)s --input large_set.fasta --lambda 2.5 --output-dir results/
        """
    )

    # Input options
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument('--input', '-i', type=str,
                            help='Single input file with protein sequences')
    input_group.add_argument('--directory', '-d', type=str,
                            help='Directory containing multiple input files')

    # Output options
    parser.add_argument('--output', '-o', type=str,
                        help='Output file path')
    parser.add_argument('--output-dir', type=str,
                        help='Output directory (will create multiple files)')
    parser.add_argument('--format', '-f', choices=['csv', 'json', 'fasta'],
                        default='csv', help='Output format')

    # Processing options
    parser.add_argument('--lambda', '-l', type=float, default=0.0,
                        help='Lambda value for optimization')
    parser.add_argument('--batch-size', '-bs', type=int, default=100,
                        help='Number of sequences per batch')
    parser.add_argument('--repo-path', type=str, default='repo/LinearDesign',
                        help='Path to LinearDesign repository')

    args = parser.parse_args()

    # Get input files
    if args.input:
        input_files = [args.input]
    else:
        # Find all relevant files in directory
        input_files = []
        for ext in ['*.fasta', '*.fa', '*.txt']:
            input_files.extend(glob.glob(os.path.join(args.directory, ext)))

        if not input_files:
            print("No input files found in directory", file=sys.stderr)
            return 1

    print(f"Found {len(input_files)} input files")

    try:
        # Read all sequences
        sequences = read_sequences_from_files(input_files)
        print(f"Loaded {len(sequences)} sequences")

        if not sequences:
            print("No sequences found in input files", file=sys.stderr)
            return 1

        # Process in batches
        lambda_arg = getattr(args, 'lambda')
        results = process_in_batches(sequences, args.batch_size, lambda_arg, args.repo_path)

        if not results:
            print("No results generated", file=sys.stderr)
            return 1

        # A partial run is a failure: report it explicitly and exit non-zero.
        if len(results) < len(sequences):
            missing = len(sequences) - len(results)
            print(
                f"Error: {missing} of {len(sequences)} sequences produced no result "
                "(very long sequences may hang or yield nothing); see README "
                "'Sequence Length Limit'",
                file=sys.stderr,
            )
            exit_code = 1
        else:
            exit_code = 0

        # Generate summary
        summary_report = generate_summary_report(results)
        print(summary_report)

        # Save results
        if args.output_dir:
            # Multiple output files
            os.makedirs(args.output_dir, exist_ok=True)
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

            # Save in requested format
            output_file = os.path.join(args.output_dir, f"results_{timestamp}.{args.format}")
            save_results(results, output_file, args.format)
            print(f"Results saved to: {output_file}")

            # Save summary report
            summary_file = os.path.join(args.output_dir, f"summary_{timestamp}.txt")
            with open(summary_file, 'w') as f:
                f.write(summary_report)
            print(f"Summary saved to: {summary_file}")

        elif args.output:
            # Single output file
            save_results(results, args.output, args.format)
            print(f"Results saved to: {args.output}")

        else:
            print("No output location specified")

        return exit_code

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())