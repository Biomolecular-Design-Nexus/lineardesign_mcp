# Step 3: Use Cases Report

> **历史快照 / historical snapshot**：本文件记录当时的执行结果，度量与字段可能已过时；
> 当前行为与接口以 `README.md` 和 `reports/step6_mcp_tools.md` 为准。

## Scan Information
- **Scan Date**: 2024-12-24
- **Filter Applied**: mRNA sequence optimization, codon optimization with structure constraints, mRNA stability prediction, translation efficiency optimization
- **Python Version**: 2.7.18 (LinearDesign) + 3.10.19 (MCP)
- **Environment Strategy**: Dual environment (MCP + legacy compatibility)

## Use Cases

### UC-001: Single Protein Sequence Optimization
- **Description**: Basic mRNA design optimization for individual protein sequences with structure prediction and CAI calculation
- **Script Path**: `examples/use_case_1_single_optimization.py`
- **Complexity**: Simple
- **Priority**: High
- **Environment**: System Python 2.7 via subprocess from Python 3.10 script
- **Source**: README.md examples, lineardesign script analysis

**Inputs:**
| Name | Type | Description | Parameter |
|------|------|-------------|----------|
| protein_sequence | string | Single letter amino acid codes | --protein, -p |
| input_file | file | Text file with protein sequence | --input, -i |

**Outputs:**
| Name | Type | Description |
|------|------|-------------|
| mrna_sequence | string | Optimized mRNA nucleotide sequence |
| mrna_structure | string | Dot-bracket secondary structure |
| folding_free_energy | float | MFE in kcal/mol |
| cai | float | Codon Adaptation Index (0-1) |

**Example Usage:**
```bash
python examples/use_case_1_single_optimization.py --protein MNDTEAI --verbose
python examples/use_case_1_single_optimization.py --input examples/data/single_protein.txt
```

**Example Data**: `examples/data/single_protein.txt`

---

### UC-002: Lambda Optimization for Multiple Sequences
- **Description**: Multi-sequence optimization with lambda parameter tuning to balance mRNA stability (MFE) vs codon optimization (CAI)
- **Script Path**: `examples/use_case_2_lambda_optimization.py`
- **Complexity**: Medium
- **Priority**: High
- **Environment**: System Python 2.7 via subprocess from Python 3.10 script
- **Source**: README.md lambda examples, testseq file analysis

**Inputs:**
| Name | Type | Description | Parameter |
|------|------|-------------|----------|
| sequences | string | Comma-separated protein sequences | --sequences, -s |
| input_file | file | FASTA file with multiple sequences | --input, -i |
| lambda_value | float | Single lambda value (0-10+) | --lambda, -l |
| lambda_range | float[3] | Start, stop, step for lambda sweep | --lambda-range |

**Outputs:**
| Name | Type | Description |
|------|------|-------------|
| comparative_results | table | Results across lambda values |
| best_cai | object | Lambda with highest CAI |
| best_mfe | object | Lambda with lowest MFE |
| results_csv | file | Optional CSV export |

**Example Usage:**
```bash
python examples/use_case_2_lambda_optimization.py --input examples/data/test_sequences.fasta --lambda 3
python examples/use_case_2_lambda_optimization.py --sequences MNDTEAI,MLDQVNKLKYPEVSLT --lambda-range 0 5 1
```

**Example Data**: `examples/data/test_sequences.fasta`

---

### UC-003: Custom Codon Usage Optimization
- **Description**: Organism-specific optimization using custom codon usage frequency tables for improved host-specific translation
- **Script Path**: `examples/use_case_3_codon_usage_optimization.py`
- **Complexity**: Medium
- **Priority**: High
- **Environment**: System Python 2.7 via subprocess from Python 3.10 script
- **Source**: README.md codon usage examples, codon table analysis

**Inputs:**
| Name | Type | Description | Parameter |
|------|------|-------------|----------|
| protein_sequence | string | Single or multiple proteins | --protein, -p |
| input_file | file | FASTA file with sequences | --input, -i |
| organism | string | Predefined organism (human, yeast) | --organism, -org |
| codon_table | file | Custom codon usage CSV file | --codon-table, -ct |
| compare_flag | boolean | Compare across organisms | --compare-organisms |

**Outputs:**
| Name | Type | Description |
|------|------|-------------|
| organism_results | table | Results per organism |
| best_organism | object | Organism with highest CAI |
| codon_optimized_sequences | list | Organism-specific mRNA sequences |

**Example Usage:**
```bash
python examples/use_case_3_codon_usage_optimization.py --protein MNDTEAI --organism yeast
python examples/use_case_3_codon_usage_optimization.py --input examples/data/multiple_proteins.fasta --compare-organisms
```

**Example Data**: `examples/data/codon_usage_freq_table_human.csv`, `examples/data/codon_usage_freq_table_yeast.csv`

---

### UC-004: Batch Processing with Detailed Analysis
- **Description**: Production-level batch processing with comprehensive analysis, progress tracking, and multiple export formats
- **Script Path**: `examples/use_case_4_batch_processing.py`
- **Complexity**: Complex
- **Priority**: Medium
- **Environment**: System Python 2.7 via subprocess from Python 3.10 script
- **Source**: Scaling requirements for production use

**Inputs:**
| Name | Type | Description | Parameter |
|------|------|-------------|----------|
| input_file | file | Large FASTA file | --input, -i |
| input_directory | directory | Multiple sequence files | --directory, -d |
| batch_size | integer | Sequences per batch | --batch-size, -bs |
| output_format | string | csv, json, fasta | --format, -f |

**Outputs:**
| Name | Type | Description |
|------|------|-------------|
| batch_results | table | Comprehensive results with metrics |
| summary_report | text | Statistical summary |
| performance_metrics | object | Runtime and throughput stats |
| export_files | files | Results in requested format |

**Example Usage:**
```bash
python examples/use_case_4_batch_processing.py --input examples/data/multiple_proteins.fasta --output results.csv
python examples/use_case_4_batch_processing.py --input examples/data/multiple_proteins.fasta --format json --batch-size 10
```

**Example Data**: `examples/data/multiple_proteins.fasta`

---

## Summary

| Metric | Count |
|--------|-------|
| Total Use Cases Found | 4 |
| Scripts Created | 4 |
| High Priority | 3 |
| Medium Priority | 1 |
| Low Priority | 0 |
| Demo Data Copied | ✅ |

## Demo Data Index

| Source | Destination | Description |
|--------|-------------|-------------|
| `repo/LinearDesign/testseq` | `examples/data/test_sequences.fasta` | Original test sequences (MPNTLACP, MLDQVNKLKYPEVSLT) |
| `repo/LinearDesign/codon_usage_freq_table_human.csv` | `examples/data/codon_usage_freq_table_human.csv` | Human codon usage frequencies |
| `repo/LinearDesign/codon_usage_freq_table_yeast.csv` | `examples/data/codon_usage_freq_table_yeast.csv` | Yeast codon usage frequencies |
| `repo/LinearDesign/coding_wheel.txt` | `examples/data/coding_wheel.txt` | Genetic code mapping |
| Created | `examples/data/single_protein.txt` | Simple test protein (MNDTEAI) |
| Created | `examples/data/multiple_proteins.fasta` | Multiple proteins including SARS-CoV-2 spike fragment |

## Use Case Mapping to Filter Criteria

All 4 use cases directly support the specified filter criteria:

- **mRNA sequence optimization**: ✅ All use cases (UC-001 through UC-004)
- **Codon optimization with structure constraints**: ✅ All use cases (lambda parameter balances codon vs structure)
- **mRNA stability prediction**: ✅ All use cases (MFE calculation and structure prediction)
- **Translation efficiency optimization**: ✅ All use cases (CAI calculation and codon usage optimization)

## Technical Implementation Details

### Cross-Environment Communication
- **Primary Scripts**: Python 3.10 with modern libraries (argparse, pathlib, csv, json)
- **LinearDesign Execution**: subprocess.Popen to call Python 2.7 LinearDesign wrapper
- **Data Flow**: Python 3.10 → subprocess → Python 2.7 → C++ binary → results parsing

### Error Handling
- **File not found**: Graceful error messages with suggested fixes
- **Invalid sequences**: Amino acid validation with helpful feedback
- **Compilation issues**: Clear instructions for dependency installation
- **Environment problems**: Diagnostic commands for troubleshooting

### Output Formats
- **Text**: Human-readable formatted output for all use cases
- **CSV**: Structured data for analysis (UC-002, UC-003, UC-004)
- **JSON**: Machine-readable format for integration (UC-004)
- **FASTA**: Sequence format for downstream tools (UC-004)