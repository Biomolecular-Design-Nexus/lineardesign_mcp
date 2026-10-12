#!/usr/bin/env python3
"""
LinearDesign Use Case 3: Custom Codon Usage Optimization

This script optimizes protein sequences using organism-specific codon usage tables
to improve translation efficiency in different host organisms.

Key features:
- Support for custom codon usage frequency tables
- Organism-specific optimization (human, yeast; other hosts such as
  E. coli need a custom codon table via --codon-table)
- Comparison between different codon usage tables
- CAI calculation based on host organism preferences

Usage:
    python examples/use_case_3_codon_usage_optimization.py --protein MNDTEAI --organism yeast
    python examples/use_case_3_codon_usage_optimization.py --input <proteins.fasta> --compare-organisms
    python examples/use_case_3_codon_usage_optimization.py --protein MNDTEAI --codon-table <custom_table.csv>
"""

import argparse
import subprocess
import sys
import os
import csv
from pathlib import Path

def run_lineardesign_codon_usage(sequences, codon_table_file, lambda_val=0.0, repo_path="repo/LinearDesign"):
    """
    Run LinearDesign with custom codon usage table.

    Args:
        sequences (list): List of protein sequences
        codon_table_file (str): Path to codon usage frequency table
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
        # Verify codon table file exists
        codon_table_path = os.path.join(original_dir, codon_table_file)
        if not os.path.exists(codon_table_path):
            # Try relative to LinearDesign directory
            codon_table_path = codon_table_file
            if not os.path.exists(codon_table_path):
                raise FileNotFoundError(f"Codon table file not found: {codon_table_file}")

        # Create input text
        if len(sequences) == 1:
            input_text = sequences[0]
        else:
            input_text = ""
            for i, seq in enumerate(sequences):
                input_text += f">seq{i+1}\n{seq}\n"

        # Construct command
        cmd = ["python2", "lineardesign",
               "--lambda", str(lambda_val),
               "--codonusage", codon_table_path]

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
        results = parse_codon_usage_output(stdout, sequences, codon_table_file)
        _ensure_results_complete(results)

        return results

    finally:
        # Return to original directory
        os.chdir(original_dir)

def _ensure_results_complete(records):
    """Fail loudly when LinearDesign returned no usable mRNA/CAI for an input.

    Very long sequences make the binary emit nothing (see README "Sequence
    Length Limit"); without this check the formatter raised KeyError: 'cai'.
    """
    bad = [r for r in records if "mrna_sequence" not in r or "cai" not in r]
    if not records or bad:
        raise RuntimeError(
            "LinearDesign produced no usable result for at least one input; "
            "very long sequences may hang or yield nothing"
        )


def parse_codon_usage_output(output, input_sequences, codon_table_file):
    """
    Parse LinearDesign output for codon usage optimization.

    Args:
        output (str): Raw output from LinearDesign
        input_sequences (list): Original input sequences
        codon_table_file (str): Codon table file used

    Returns:
        list: List of parsed results
    """
    results = []
    lines = output.strip().split('\n')

    if len(input_sequences) == 1:
        # Single sequence
        result = {'input_protein': input_sequences[0],
                  'codon_table': codon_table_file}

        for line in lines:
            if line.startswith('mRNA sequence:'):
                result['mrna_sequence'] = line.split(':')[1].strip()
            elif line.startswith('mRNA structure:'):
                result['mrna_structure'] = line.split(':')[1].strip()
            elif 'folding free energy:' in line and 'mRNA CAI:' in line:
                parts = line.split(';')
                energy_part = parts[0].split(':')[1].strip()
                cai_part = parts[1].split(':')[1].strip()

                result['folding_free_energy'] = float(energy_part.split()[0])
                result['energy_units'] = 'kcal/mol'
                result['cai'] = float(cai_part)

        results.append(result)
    else:
        # Multiple sequences
        current_result = {}
        seq_index = 0

        for line in lines:
            if line.startswith('>seq'):
                if current_result:
                    results.append(current_result)
                current_result = {
                    'sequence_id': line.strip(),
                    'input_protein': input_sequences[seq_index] if seq_index < len(input_sequences) else '',
                    'codon_table': codon_table_file
                }
                seq_index += 1
            elif line.startswith('mRNA sequence:'):
                current_result['mrna_sequence'] = line.split(':')[1].strip()
            elif line.startswith('mRNA structure:'):
                current_result['mrna_structure'] = line.split(':')[1].strip()
            elif 'folding free energy:' in line and 'mRNA CAI:' in line:
                parts = line.split(';')
                energy_part = parts[0].split(':')[1].strip()
                cai_part = parts[1].split(':')[1].strip()

                current_result['folding_free_energy'] = float(energy_part.split()[0])
                current_result['energy_units'] = 'kcal/mol'
                current_result['cai'] = float(cai_part)

        if current_result:
            results.append(current_result)

    return results

def get_organism_codon_table(organism, repo_path="repo/LinearDesign"):
    """
    Get the codon table file path for a specific organism.

    Args:
        organism (str): Organism name (human, yeast)
        repo_path (str): Path to LinearDesign repository

    Returns:
        str: Path to codon table file
    """
    organism = organism.lower()
    organism_tables = {
        'human': 'codon_usage_freq_table_human.csv',
        'yeast': 'codon_usage_freq_table_yeast.csv'
    }

    if organism not in organism_tables:
        available = ', '.join(organism_tables.keys())
        raise ValueError(f"Organism '{organism}' not supported. Available: {available}")

    return os.path.join(repo_path, organism_tables[organism])

def compare_organisms(sequences, organisms, repo_path="repo/LinearDesign"):
    """
    Compare optimization results across different organisms.

    Args:
        sequences (list): List of protein sequences
        organisms (list): List of organism names
        repo_path (str): Path to LinearDesign repository

    Returns:
        dict: Results grouped by organism
    """
    all_results = {}

    for organism in organisms:
        print(f"Running optimization for {organism}...")
        try:
            codon_table = get_organism_codon_table(organism, repo_path)
            results = run_lineardesign_codon_usage(sequences, codon_table, repo_path=repo_path)
            all_results[organism] = results
        except Exception as e:
            print(f"Warning: Failed to process {organism}: {e}", file=sys.stderr)
            all_results[organism] = []

    return all_results

def format_comparison_results(organism_results):
    """Format results for organism comparison."""
    output = []
    output.append("="*80)
    output.append("LinearDesign Codon Usage Optimization - Organism Comparison")
    output.append("="*80)

    # Get all sequences
    all_sequences = set()
    for results in organism_results.values():
        for result in results:
            all_sequences.add(result['input_protein'])

    for protein_seq in all_sequences:
        output.append(f"\nProtein: {protein_seq}")
        output.append("-" * 60)
        output.append(f"{'Organism':<12} {'CAI':<8} {'MFE':<12} {'mRNA Length':<12}")
        output.append("-" * 60)

        for organism, results in organism_results.items():
            # Find result for this protein
            protein_result = None
            for result in results:
                if result['input_protein'] == protein_seq:
                    protein_result = result
                    break

            if protein_result:
                cai = protein_result['cai']
                mfe = protein_result['folding_free_energy']
                mrna_len = len(protein_result['mrna_sequence'])
                output.append(f"{organism:<12} {cai:<8.3f} {mfe:<12.2f} {mrna_len:<12}")

        # Find best organism for this protein
        best_cai_org = None
        best_cai_val = -1
        for organism, results in organism_results.items():
            for result in results:
                if result['input_protein'] == protein_seq and result['cai'] > best_cai_val:
                    best_cai_val = result['cai']
                    best_cai_org = organism

        if best_cai_org:
            output.append(f"\nBest CAI: {best_cai_org} (CAI={best_cai_val:.3f})")

    output.append("="*80)
    return '\n'.join(output)

def read_sequences_from_file(filename):
    """Read protein sequences from file (FASTA or plain text)."""
    sequences = []

    with open(filename, 'r') as f:
        content = f.read().strip()

    if content.startswith('>'):
        # FASTA format
        current_seq = ""
        for line in content.split('\n'):
            if line.startswith('>'):
                if current_seq:
                    sequences.append(current_seq)
                    current_seq = ""
            else:
                current_seq += line.strip()
        if current_seq:
            sequences.append(current_seq)
    else:
        # Plain text - one sequence per line
        for line in content.split('\n'):
            line = line.strip()
            if line:
                sequences.append(line)

    return sequences

def main():
    parser = argparse.ArgumentParser(
        description="Optimize protein sequences with custom codon usage tables using LinearDesign",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    %(prog)s --protein MNDTEAI --organism yeast
    %(prog)s --input <proteins.fasta> --compare-organisms
    %(prog)s --protein MNDTEAI --codon-table custom_ecoli.csv
    %(prog)s --input <proteins.fasta> --organism human --lambda 0.5
        """
    )

    # Input options
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument('--protein', '-p', type=str,
                            help='Single protein sequence')
    input_group.add_argument('--input', '-i', type=str,
                            help='Input file with protein sequences')

    # Codon usage options
    codon_group = parser.add_mutually_exclusive_group()
    codon_group.add_argument('--organism', '-org', type=str,
                            choices=['human', 'yeast'],
                            help='Organism for codon usage optimization')
    codon_group.add_argument('--codon-table', '-ct', type=str,
                            help='Custom codon usage frequency table file')
    codon_group.add_argument('--compare-organisms', action='store_true',
                            help='Compare optimization across available organisms')

    parser.add_argument('--lambda', '-l', type=float, default=0.0,
                        help='Lambda value (default: 0.0)')
    parser.add_argument('--output', '-o', type=str,
                        help='Output file to save results')
    parser.add_argument('--repo-path', type=str, default='repo/LinearDesign',
                        help='Path to LinearDesign repository')

    args = parser.parse_args()

    # Get protein sequences
    if args.protein:
        sequences = [args.protein.strip()]
    else:
        try:
            sequences = read_sequences_from_file(args.input)
        except Exception as e:
            print(f"Error reading input file: {e}", file=sys.stderr)
            return 1

    if not sequences:
        print("Error: No sequences found", file=sys.stderr)
        return 1

    print(f"Processing {len(sequences)} sequences...")

    try:
        if args.compare_organisms:
            # Compare across organisms
            organisms = ['human', 'yeast']
            organism_results = compare_organisms(sequences, organisms, args.repo_path)
            if not any(organism_results.values()):
                print(
                    "Error: no organism produced a result for these sequences; "
                    "very long inputs may yield nothing (see README "
                    "'Sequence Length Limit')",
                    file=sys.stderr,
                )
                return 1
            formatted_output = format_comparison_results(organism_results)

        else:
            # Single organism or custom table
            if args.organism:
                codon_table = get_organism_codon_table(args.organism, args.repo_path)
            elif args.codon_table:
                codon_table = args.codon_table
            else:
                # Default to human
                codon_table = get_organism_codon_table('human', args.repo_path)

            print(f"Using codon table: {codon_table}")
            lambda_arg = getattr(args, 'lambda')
            results = run_lineardesign_codon_usage(sequences, codon_table,
                                                   lambda_arg, args.repo_path)

            # Format output
            formatted_output = format_single_organism_results(results)

        print(formatted_output)

        # Save to file if requested
        if args.output:
            with open(args.output, 'w') as f:
                f.write(formatted_output)
            print(f"\nResults saved to: {args.output}")

        return 0

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

def format_single_organism_results(results):
    """Format results for single organism."""
    output = []
    output.append("="*80)
    output.append("LinearDesign Codon Usage Optimization Results")
    output.append("="*80)
    output.append(f"Codon table: {results[0]['codon_table']}")
    output.append("")

    for result in results:
        if 'sequence_id' in result:
            output.append(f"{result['sequence_id']}: {result['input_protein']}")
        else:
            output.append(f"Protein: {result['input_protein']}")

        output.append(f"mRNA sequence:  {result['mrna_sequence']}")
        output.append(f"mRNA structure: {result['mrna_structure']}")
        output.append(f"MFE: {result['folding_free_energy']} kcal/mol; CAI: {result['cai']}")
        output.append("")

    output.append("="*80)
    return '\n'.join(output)

if __name__ == "__main__":
    sys.exit(main())