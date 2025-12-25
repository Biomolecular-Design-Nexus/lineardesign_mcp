#!/usr/bin/env python3
"""
LinearDesign Use Case 1: Single Protein Sequence mRNA Optimization

This script optimizes a single protein sequence for mRNA design,
providing the optimal mRNA sequence with structure prediction and metrics.

Key features:
- Optimized mRNA sequence generation from protein sequence
- RNA secondary structure prediction
- Codon Adaptation Index (CAI) calculation
- Minimum Free Energy (MFE) folding prediction

Usage:
    python examples/use_case_1_single_optimization.py --protein MNDTEAI
    python examples/use_case_1_single_optimization.py --input examples/data/single_protein.txt
"""

import argparse
import subprocess
import sys
import os
from pathlib import Path

def run_lineardesign(protein_sequence, repo_path="repo/LinearDesign", verbose=False):
    """
    Run LinearDesign for a single protein sequence.

    Args:
        protein_sequence (str): Protein sequence (single letter amino acid codes)
        repo_path (str): Path to LinearDesign repository
        verbose (bool): Whether to include detailed output

    Returns:
        dict: Results containing mRNA sequence, structure, energy, and CAI
    """
    # Change to LinearDesign directory
    original_dir = os.getcwd()
    lineardesign_dir = os.path.join(original_dir, repo_path)

    if not os.path.exists(lineardesign_dir):
        raise FileNotFoundError(f"LinearDesign directory not found: {lineardesign_dir}")

    os.chdir(lineardesign_dir)

    try:
        # Construct command
        cmd = ["python2", "lineardesign"]
        if verbose:
            cmd.append("--verbose")

        # Run LinearDesign
        process = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        stdout, stderr = process.communicate(input=protein_sequence)

        if process.returncode != 0:
            raise RuntimeError(f"LinearDesign failed: {stderr}")

        # Parse output
        results = parse_lineardesign_output(stdout, verbose=verbose)
        results['input_protein'] = protein_sequence

        return results

    finally:
        # Return to original directory
        os.chdir(original_dir)

def parse_lineardesign_output(output, verbose=False):
    """
    Parse LinearDesign output to extract results.

    Args:
        output (str): Raw output from LinearDesign
        verbose (bool): Whether verbose output was used

    Returns:
        dict: Parsed results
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

def format_results(results):
    """Format results for display."""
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

def main():
    parser = argparse.ArgumentParser(
        description="Optimize single protein sequence for mRNA design using LinearDesign",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    %(prog)s --protein MNDTEAI
    %(prog)s --input examples/data/single_protein.txt --verbose
    %(prog)s --protein MLDQVNKLKYPEVSLT --output results.txt
        """
    )

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--protein', '-p', type=str,
                       help='Protein sequence (single letter amino acid codes)')
    group.add_argument('--input', '-i', type=str,
                       help='Input file containing protein sequence')

    parser.add_argument('--output', '-o', type=str,
                        help='Output file to save results')
    parser.add_argument('--verbose', '-v', action='store_true',
                        help='Print detailed output including runtime')
    parser.add_argument('--repo-path', type=str, default='repo/LinearDesign',
                        help='Path to LinearDesign repository (default: repo/LinearDesign)')

    args = parser.parse_args()

    # Get protein sequence
    if args.protein:
        protein_sequence = args.protein.strip()
    else:
        try:
            with open(args.input, 'r') as f:
                protein_sequence = f.read().strip()
        except FileNotFoundError:
            print(f"Error: Input file not found: {args.input}", file=sys.stderr)
            return 1
        except Exception as e:
            print(f"Error reading input file: {e}", file=sys.stderr)
            return 1

    # Validate protein sequence
    valid_aa = set('ACDEFGHIKLMNPQRSTVWY*')
    if not all(aa.upper() in valid_aa for aa in protein_sequence):
        print("Error: Invalid protein sequence. Use single letter amino acid codes.", file=sys.stderr)
        return 1

    try:
        # Run optimization
        print(f"Optimizing protein sequence: {protein_sequence}")
        print("Running LinearDesign...")

        results = run_lineardesign(protein_sequence, args.repo_path, args.verbose)

        # Format and display results
        formatted_output = format_results(results)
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

if __name__ == "__main__":
    sys.exit(main())