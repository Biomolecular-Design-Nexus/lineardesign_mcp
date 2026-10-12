#!/usr/bin/env python3
"""
LinearDesign Use Case 2: Multiple Sequence Optimization with Lambda Tuning

This script optimizes multiple protein sequences with different lambda values
to balance mRNA stability (MFE) and codon adaptation index (CAI).

Lambda is a hyperparameter that balances:
- Lower lambda (0): focus on RNA structure stability (more negative MFE, lower CAI)
- Higher lambda: focus on codon optimization (higher CAI, less stable MFE)

Key features:
- Batch processing of multiple sequences
- Lambda parameter tuning for stability vs. codon optimization balance
- Comparative analysis across lambda values
- FASTA input files (or comma-separated sequences)
- Text or CSV output

Usage:
    python examples/use_case_2_lambda_optimization.py --input examples/data/test_sequences.fasta --lambda 3
    python examples/use_case_2_lambda_optimization.py --sequences MNDTEAI,MLDQVNKLKYPEVSLT --lambda-range 0 5 1
"""

import argparse
import subprocess
import sys
import os
import csv
from pathlib import Path

def run_lineardesign_lambda(sequences, lambda_val, repo_path="repo/LinearDesign"):
    """
    Run LinearDesign with specific lambda value for multiple sequences.

    Args:
        sequences (list): List of protein sequences
        lambda_val (float): Lambda parameter value
        repo_path (str): Path to LinearDesign repository

    Returns:
        list: List of results for each sequence
    """
    # Change to LinearDesign directory
    original_dir = os.getcwd()
    lineardesign_dir = os.path.join(original_dir, repo_path)

    if not os.path.exists(lineardesign_dir):
        raise FileNotFoundError(f"LinearDesign directory not found: {lineardesign_dir}")

    os.chdir(lineardesign_dir)

    try:
        # Create temporary input in FASTA format
        input_text = ""
        for i, seq in enumerate(sequences):
            input_text += f">seq{i+1}\n{seq}\n"

        # Construct command
        cmd = ["python2", "lineardesign", "--lambda", str(lambda_val)]

        # Run LinearDesign
        process = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        stdout, stderr = process.communicate(input=input_text)

        if process.returncode != 0:
            raise RuntimeError(f"LinearDesign failed: {stderr}")

        # Parse output
        results = parse_multiple_output(stdout, sequences, lambda_val)

        return results

    finally:
        # Return to original directory
        os.chdir(original_dir)

def parse_multiple_output(output, input_sequences, lambda_val):
    """
    Parse LinearDesign output for multiple sequences.

    Args:
        output (str): Raw output from LinearDesign
        input_sequences (list): Original input sequences
        lambda_val (float): Lambda value used

    Returns:
        list: List of parsed results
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

def read_fasta_file(filename):
    """
    Read protein sequences from FASTA file.

    Args:
        filename (str): Path to FASTA file

    Returns:
        list: List of protein sequences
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

def save_results_csv(all_results, filename):
    """Save results to CSV file."""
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

def format_comparative_results(all_results):
    """Format results for comparative analysis."""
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

def main():
    parser = argparse.ArgumentParser(
        description="Optimize multiple protein sequences with lambda tuning using LinearDesign",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    %(prog)s --sequences MNDTEAI,MLDQVNKLKYPEVSLT --lambda 3
    %(prog)s --input examples/data/test_sequences.fasta --lambda-range 0 5 1
    %(prog)s --input examples/data/test_sequences.fasta --lambda 2.5 --output results.csv
        """
    )

    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument('--sequences', '-s', type=str,
                            help='Comma-separated protein sequences')
    input_group.add_argument('--input', '-i', type=str,
                            help='Input FASTA file with protein sequences')

    lambda_group = parser.add_mutually_exclusive_group(required=True)
    lambda_group.add_argument('--lambda', '-l', type=float,
                             help='Lambda value (balances MFE vs CAI)')
    lambda_group.add_argument('--lambda-range', nargs=3, type=float,
                             metavar=('START', 'STOP', 'STEP'),
                             help='Lambda range: start stop step')

    parser.add_argument('--output', '-o', type=str,
                        help='Output CSV file to save results')
    parser.add_argument('--repo-path', type=str, default='repo/LinearDesign',
                        help='Path to LinearDesign repository')

    args = parser.parse_args()

    # Get protein sequences
    if args.sequences:
        sequences = [seq.strip() for seq in args.sequences.split(',')]
    else:
        try:
            sequences = read_fasta_file(args.input)
        except FileNotFoundError:
            print(f"Error: Input file not found: {args.input}", file=sys.stderr)
            return 1
        except Exception as e:
            print(f"Error reading input file: {e}", file=sys.stderr)
            return 1

    if not sequences:
        print("Error: No sequences found in input", file=sys.stderr)
        return 1

    # Get lambda values
    lambda_arg = getattr(args, 'lambda')
    if lambda_arg is not None:
        lambda_values = [lambda_arg]
    else:
        start, stop, step = args.lambda_range
        lambda_values = []
        current = start
        while current <= stop:
            lambda_values.append(current)
            current += step

    print(f"Processing {len(sequences)} sequences with λ values: {lambda_values}")

    try:
        all_results = []

        for lambda_val in lambda_values:
            print(f"Running with λ={lambda_val}...")
            results = run_lineardesign_lambda(sequences, lambda_val, args.repo_path)
            all_results.append(results)

        # Format and display results
        if len(lambda_values) > 1:
            formatted_output = format_comparative_results(all_results)
        else:
            # Single lambda - show detailed results
            formatted_output = format_single_lambda_results(all_results[0])

        print(formatted_output)

        # Save to CSV if requested
        if args.output:
            save_results_csv(all_results, args.output)
            print(f"\nResults saved to: {args.output}")

        return 0

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

def format_single_lambda_results(results):
    """Format results for single lambda value."""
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

if __name__ == "__main__":
    sys.exit(main())