# LinearDesign MCP Examples

This directory contains example scripts and data for using the LinearDesign MCP tool.

## Use Case Scripts

### UC-001: Single Protein Sequence Optimization
**Script**: `use_case_1_single_optimization.py`
**Description**: Basic mRNA design optimization for single protein sequences
**Priority**: High

**Example Usage:**
```bash
python examples/use_case_1_single_optimization.py --protein MNDTEAI
python examples/use_case_1_single_optimization.py --input examples/data/single_protein.txt --verbose
```

### UC-002: Lambda Optimization for Multiple Sequences
**Script**: `use_case_2_lambda_optimization.py`
**Description**: Multi-sequence optimization with lambda tuning to balance stability vs. codon optimization
**Priority**: High

**Example Usage:**
```bash
python examples/use_case_2_lambda_optimization.py --input examples/data/test_sequences.fasta --lambda 3
python examples/use_case_2_lambda_optimization.py --sequences MNDTEAI,MLDQVNKLKYPEVSLT --lambda-range 0 5 1
```

### UC-003: Custom Codon Usage Optimization
**Script**: `use_case_3_codon_usage_optimization.py`
**Description**: Organism-specific optimization using custom codon usage tables
**Priority**: High

**Example Usage:**
```bash
python examples/use_case_3_codon_usage_optimization.py --protein MNDTEAI --organism yeast
python examples/use_case_3_codon_usage_optimization.py --input examples/data/test_sequences.fasta --compare-organisms
```

### UC-004: Batch Processing with Detailed Analysis
**Script**: `use_case_4_batch_processing.py`
**Description**: Production-level batch processing with comprehensive analysis and multiple output formats
**Priority**: Medium

**Example Usage:**
```bash
python examples/use_case_4_batch_processing.py --input examples/data/test_sequences.fasta --output results.csv
python examples/use_case_4_batch_processing.py --input examples/data/test_sequences.fasta --format json --batch-size 10
```

## Example Data

### Core Data Files
- `test_sequences.fasta`: Test protein sequences from LinearDesign repository
- `single_protein.txt`: Single protein sequence for basic testing
- `multiple_proteins.fasta`: Multiple protein sequences including a full-length SARS-CoV-2 spike fragment (1273 aa -- exceeds the algorithm's practical limit; see README "Sequence Length Limit")

### Codon Usage Tables
- `codon_usage_freq_table_human.csv`: Human codon usage frequencies
- `codon_usage_freq_table_yeast.csv`: Yeast codon usage frequencies
- `coding_wheel.txt`: Genetic code mapping

## Key Features by Use Case

| Use Case | Single Seq | Multi Seq | Lambda Tuning | Custom Codon | Batch Processing | Output Formats |
|----------|-----------|-----------|---------------|--------------|------------------|----------------|
| UC-001   | ✅         | ❌         | ❌             | ❌            | ❌                | Text           |
| UC-002   | ✅         | ✅         | ✅             | ❌            | ✅                | Text, CSV      |
| UC-003   | ✅         | ✅         | ✅             | ✅            | ✅                | Text           |
| UC-004   | ❌         | ✅         | ✅             | ❌            | ✅                | CSV, JSON, FASTA |

## Parameters Explained

### Lambda (λ)
- **Range**: 0.0 to 10.0+
- **Purpose**: Balances MFE (stability) vs CAI (codon optimization)
- **Low λ (0-1)**: close to structure-only (more negative MFE, lower CAI)
- **High λ (3-5)**: codon usage dominates (higher CAI, less stable MFE)
- **Measured** (40 aa protein): λ=0 → MFE −69.3 kcal/mol, CAI 0.696;
  λ=5 → MFE −52.3 kcal/mol, CAI 0.980

### Codon Adaptation Index (CAI)
- **Range**: 0.0 to 1.0
- **Higher values**: Better codon optimization for host organism
- **Organism-specific**: Based on codon usage frequency tables

### Minimum Free Energy (MFE)
- **Units**: kcal/mol
- **Lower values**: More stable RNA secondary structure
- **Range depends on length**: a 7 aa peptide gives ~-1 and a 238 aa protein
  ~-430 kcal/mol (measured), so there is no single "typical range" -- compare
  MFE only between sequences of similar length.

## Quick Start

1. **Basic optimization**:
   ```bash
   python examples/use_case_1_single_optimization.py --protein MNDTEAI
   ```

2. **Compare stability vs codon optimization**:
   ```bash
   python examples/use_case_2_lambda_optimization.py --sequences MNDTEAI --lambda-range 0 3 0.5
   ```

3. **Organism-specific optimization**:
   ```bash
   python examples/use_case_3_codon_usage_optimization.py --protein MNDTEAI --organism yeast
   ```

4. **Batch processing**:
   ```bash
   python examples/use_case_4_batch_processing.py --input examples/data/test_sequences.fasta --output results.csv
   ```