# Step 5: Scripts Extraction Report

> **历史快照 / historical snapshot**：本文件记录当时的执行结果，度量与字段可能已过时；
> 当前行为与接口以 `README.md` 和 `reports/step6_mcp_tools.md` 为准。

## Extraction Information
- **Extraction Date**: 2024-12-24
- **Total Scripts**: 4
- **Fully Independent**: 0 (all require LinearDesign binary)
- **Repo Dependent**: 4 (all require binary + codon tables)
- **Inlined Functions**: 12
- **Config Files Created**: 5
- **Shared Library Modules**: 2

## Scripts Overview

| Script | Description | Independent | Config |
|--------|-------------|-------------|--------|
| `single_optimization.py` | Single protein mRNA optimization | ❌ No (binary) | `configs/single_optimization_config.json` |
| `lambda_optimization.py` | Multi-sequence lambda tuning | ❌ No (binary) | `configs/lambda_optimization_config.json` |
| `codon_usage_optimization.py` | Organism-specific optimization | ❌ No (binary + tables) | `configs/codon_usage_optimization_config.json` |
| `batch_processing.py` | High-throughput batch processing | ❌ No (binary) | `configs/batch_processing_config.json` |

---

## Script Details

### single_optimization.py
- **Path**: `scripts/single_optimization.py`
- **Source**: `examples/use_case_1_single_optimization.py`
- **Description**: Single protein sequence mRNA optimization using LinearDesign
- **Main Function**: `run_single_optimization(input_data, output_file=None, config=None, **kwargs)`
- **Config File**: `configs/single_optimization_config.json`
- **Tested**: ✅ Yes
- **Independent of Repo**: ❌ No

**Dependencies:**
| Type | Packages/Functions |
|------|-------------------|
| Essential | argparse, subprocess, sys, os, pathlib, typing |
| Inlined | `parse_lineardesign_output`, `format_results` |
| Repo Required | `repo/LinearDesign/` binary (subprocess call) |

**Repo Dependencies Reason**: Requires LinearDesign binary for mRNA optimization

**Inputs:**
| Name | Type | Format | Description |
|------|------|--------|-------------|
| input_data | str/Path | protein sequence or file | Input protein sequence |
| protein | str | protein | Direct protein sequence (CLI) |
| output_file | str/Path | text | Output file path (optional) |

**Outputs:**
| Name | Type | Format | Description |
|------|------|--------|-------------|
| result | dict | - | Optimization results with mRNA, structure, CAI, MFE |
| formatted_output | str | text | Human-readable results |
| output_file | str | text | Saved results file path |

**CLI Usage:**
```bash
python scripts/single_optimization.py --protein MNDTEAI --output results.txt
python scripts/single_optimization.py --input examples/data/single_protein.txt --verbose
```

**Example:**
```bash
python scripts/single_optimization.py --protein MNDTEAI --verbose
# Output: mRNA: AUGAACGAUACGGAGGCGAUC, MFE: -1.1 kcal/mol, CAI: 0.695
```

---

### lambda_optimization.py
- **Path**: `scripts/lambda_optimization.py`
- **Source**: `examples/use_case_2_lambda_optimization.py`
- **Description**: Multiple sequence optimization with lambda parameter tuning
- **Main Function**: `run_lambda_optimization(input_data, output_file=None, config=None, **kwargs)`
- **Config File**: `configs/lambda_optimization_config.json`
- **Tested**: ✅ Yes
- **Independent of Repo**: ❌ No

**Dependencies:**
| Type | Packages/Functions |
|------|-------------------|
| Essential | argparse, subprocess, sys, os, csv, pathlib, typing |
| Inlined | `parse_multiple_output`, `read_fasta_file`, `save_results_csv`, `format_comparative_results` |
| Repo Required | `repo/LinearDesign/` binary (subprocess call) |

**Repo Dependencies Reason**: Requires LinearDesign binary with lambda parameter support

**Inputs:**
| Name | Type | Format | Description |
|------|------|--------|-------------|
| input_data | str/Path/List | FASTA file or sequence list | Multiple protein sequences |
| sequences | str | comma-separated | Direct sequences (CLI) |
| lambda_value | float | number | Single lambda value |
| lambda_range | list | [start, stop, step] | Lambda range for comparison |

**Outputs:**
| Name | Type | Format | Description |
|------|------|--------|-------------|
| results | list | - | Optimization results for all lambda values |
| lambda_values | list | - | Lambda values used |
| formatted_output | str | text | Comparative analysis |
| output_file | str | CSV | Results table |

**CLI Usage:**
```bash
python scripts/lambda_optimization.py --sequences MNDTEAI,MLDQVNKLKYPEVSLT --lambda 3.0
python scripts/lambda_optimization.py --input examples/data/test_sequences.fasta --lambda-range 0 5 1 --output results.csv
```

**Example:**
```bash
python scripts/lambda_optimization.py --sequences MNDTEAI,MLDQVNKLKYPEVSLT --lambda 3.0
# Output: Comparative results showing MFE vs CAI trade-offs
```

---

### codon_usage_optimization.py
- **Path**: `scripts/codon_usage_optimization.py`
- **Source**: `examples/use_case_3_codon_usage_optimization.py`
- **Description**: Organism-specific codon usage optimization
- **Main Function**: `run_codon_usage_optimization(input_data, output_file=None, config=None, **kwargs)`
- **Config File**: `configs/codon_usage_optimization_config.json`
- **Tested**: ✅ Yes
- **Independent of Repo**: ❌ No

**Dependencies:**
| Type | Packages/Functions |
|------|-------------------|
| Essential | argparse, subprocess, sys, os, csv, pathlib, typing |
| Inlined | `parse_codon_usage_output`, `read_fasta_file_with_ids`, `format_comparison_results` |
| Repo Required | `repo/LinearDesign/` binary + `examples/data/codon_usage_freq_table_*.csv` |

**Repo Dependencies Reason**: Requires LinearDesign binary with codon usage table support + organism-specific codon tables

**Inputs:**
| Name | Type | Format | Description |
|------|------|--------|-------------|
| input_data | str/Path/List | FASTA file or sequence | Protein sequences |
| protein | str | protein | Direct protein sequence (CLI) |
| organism | str | organism name | Organism type (human, yeast) |
| codon_table | str/Path | CSV file | Custom codon usage table |
| compare_organisms | bool | flag | Compare multiple organisms |

**Outputs:**
| Name | Type | Format | Description |
|------|------|--------|-------------|
| results | list | - | Optimization results per organism |
| organisms | list | - | Organisms used |
| formatted_output | str | text | Organism comparison |
| output_file | str | text | Saved results |

**CLI Usage:**
```bash
python scripts/codon_usage_optimization.py --protein MNDTEAI --organism yeast
python scripts/codon_usage_optimization.py --input examples/data/small_proteins.fasta --compare-organisms
```

**Example:**
```bash
python scripts/codon_usage_optimization.py --protein MNDTEAI --organism yeast
# Output: Yeast-optimized mRNA with organism-specific CAI
```

---

### batch_processing.py
- **Path**: `scripts/batch_processing.py`
- **Source**: `examples/use_case_4_batch_processing.py`
- **Description**: High-throughput batch processing with detailed analysis
- **Main Function**: `run_batch_processing(input_data, output_file=None, config=None, **kwargs)`
- **Config File**: `configs/batch_processing_config.json`
- **Tested**: ✅ Yes
- **Independent of Repo**: ❌ No

**Dependencies:**
| Type | Packages/Functions |
|------|-------------------|
| Essential | argparse, subprocess, sys, os, csv, json, time, pathlib, datetime, typing, statistics |
| Inlined | `parse_batch_output`, `calculate_batch_statistics`, `save_csv_output`, `save_json_output` |
| Repo Required | `repo/LinearDesign/` binary (subprocess call) |

**Repo Dependencies Reason**: Requires LinearDesign binary for batch optimization

**Inputs:**
| Name | Type | Format | Description |
|------|------|--------|-------------|
| input_data | str/Path/List | FASTA file/directory | Batch of protein sequences |
| lambda_value | float | number | Lambda parameter |
| format | str | csv/json/text | Output format |
| batch_size | int | number | Sequences per batch |

**Outputs:**
| Name | Type | Format | Description |
|------|------|--------|-------------|
| results | list | - | Detailed results with enhanced metrics |
| statistics | dict | - | Summary statistics |
| formatted_output | str | text | Summary report |
| output_files | dict | various | Output files by format |

**CLI Usage:**
```bash
python scripts/batch_processing.py --input examples/data/test_sequences.fasta --format csv --output results.csv
python scripts/batch_processing.py --input examples/data/test_sequences.fasta --lambda 2.5 --format json
```

**Example:**
```bash
python scripts/batch_processing.py --input examples/data/test_sequences.fasta --format csv --output results/batch.csv
# Output: Comprehensive statistics + CSV with detailed metrics
```

---

## Shared Library

**Path**: `scripts/lib/`

| Module | Functions | Description |
|--------|-----------|-------------|
| `io.py` | 6 | File I/O utilities (FASTA, JSON loading/saving) |
| `utils.py` | 7 | Validation, metrics, timing utilities |

**Total Functions**: 13

### io.py Functions
- `load_json()` - Load JSON configuration files
- `save_json()` - Save data as JSON
- `read_fasta_file()` - Read FASTA sequences (no IDs)
- `read_fasta_with_ids()` - Read FASTA with sequence IDs
- `write_fasta_file()` - Write sequences to FASTA
- `ensure_output_dir()` - Create output directories

### utils.py Functions
- `validate_protein_sequence()` - Validate amino acid sequences
- `format_runtime()` - Format execution time
- `calculate_structure_metrics()` - Analyze RNA structure
- `merge_configs()` - Merge configuration dictionaries
- `safe_float()`, `safe_int()` - Safe type conversions
- `Timer` class - Context manager for timing

---

## Configuration Files

**Path**: `configs/`

| Config File | Script | Purpose |
|-------------|--------|---------|
| `single_optimization_config.json` | single_optimization.py | Single sequence parameters |
| `lambda_optimization_config.json` | lambda_optimization.py | Lambda tuning parameters |
| `codon_usage_optimization_config.json` | codon_usage_optimization.py | Organism/codon table settings |
| `batch_processing_config.json` | batch_processing.py | Batch processing parameters |
| `default_config.json` | All scripts | Common defaults |

### Configuration Structure
All config files follow consistent structure:
- **Metadata**: `_description`, `_source`
- **LinearDesign**: Binary paths and commands
- **Parameters**: Algorithm-specific settings
- **Validation**: Sequence validation rules
- **Output**: Format and export options
- **Performance**: Batch sizes, timeouts

---

## Dependency Analysis

### Standard Library Dependencies
All scripts use only Python standard library:
- ✅ `argparse` - Command line parsing
- ✅ `subprocess` - Binary execution
- ✅ `sys`, `os` - System utilities
- ✅ `pathlib` - Path handling
- ✅ `typing` - Type hints
- ✅ `csv`, `json` - Data formats
- ✅ `time`, `datetime` - Timing (batch processing)
- ✅ `statistics` - Statistics (batch processing)

### Repo Dependencies (Cannot be eliminated)
All scripts depend on:
- ❌ `repo/LinearDesign/` - Core optimization binary
- ❌ `examples/data/codon_usage_freq_table_*.csv` - Organism codon tables (codon optimization only)

**Why these cannot be eliminated:**
1. **LinearDesign Binary**: Core algorithm implemented in C++ for performance
2. **Codon Tables**: Organism-specific data files required for codon optimization

### Inlined Functions (12 total)
Functions successfully inlined from original use cases:
1. `parse_lineardesign_output()` - Parse binary output
2. `format_results()` - Format single results
3. `parse_multiple_output()` - Parse multi-sequence output
4. `read_fasta_file()` - FASTA file parsing
5. `save_results_csv()` - CSV export
6. `format_comparative_results()` - Comparative analysis formatting
7. `format_single_lambda_results()` - Single lambda formatting
8. `parse_codon_usage_output()` - Codon usage output parsing
9. `format_comparison_results()` - Organism comparison formatting
10. `parse_batch_output()` - Batch output parsing with metrics
11. `calculate_batch_statistics()` - Statistical analysis
12. `save_csv_output()`, `save_json_output()` - Multi-format export

---

## Testing Results

### Test Commands (All Successful ✅)
```bash
# Single optimization
mamba run -p ./env python scripts/single_optimization.py --protein MNDTEAI --verbose
# Result: mRNA: AUGAACGAUACGGAGGCGAUC, MFE: -1.1 kcal/mol, CAI: 0.695

# Lambda optimization
mamba run -p ./env python scripts/lambda_optimization.py --sequences MNDTEAI,MLDQVNKLKYPEVSLT --lambda 3.0
# Result: Comparative results for 2 sequences at λ=3.0

# Codon usage optimization
mamba run -p ./env python scripts/codon_usage_optimization.py --protein MNDTEAI --organism yeast
# Result: Yeast-optimized mRNA with CAI: 0.56

# Batch processing
mamba run -p ./env python scripts/batch_processing.py --input examples/data/test_sequences.fasta --format csv --output results/test_batch.csv
# Result: Processed 2 sequences, 21.65 sequences/second, comprehensive CSV output
```

### Test with Configuration Files ✅
```bash
mamba run -p ./env python scripts/single_optimization.py --input examples/data/single_protein.txt --config configs/single_optimization_config.json --output results/test_config_output.txt
# Result: Successfully used config file, saved to output file
```

### Performance Metrics (from testing)
- **Single Optimization**: ~0.003s per sequence
- **Lambda Optimization**: ~0.045s per sequence per lambda value
- **Codon Usage**: ~0.05s per sequence per organism
- **Batch Processing**: ~21.65 sequences/second (includes analysis overhead)

---

## MCP Integration Readiness

### Function Signatures for MCP Wrapping
All scripts export clean main functions with consistent signatures:

```python
# Single optimization
def run_single_optimization(
    input_data: Union[str, Path],
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]

# Lambda optimization
def run_lambda_optimization(
    input_data: Union[str, Path, List[str]],
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]

# Codon usage optimization
def run_codon_usage_optimization(
    input_data: Union[str, Path, List[str]],
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]

# Batch processing
def run_batch_processing(
    input_data: Union[str, Path, List[str]],
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]
```

### Consistent Return Format
All functions return standardized dictionaries:
```python
{
    "result": Dict[str, Any],           # Main result (single)
    "results": List[Dict[str, Any]],    # Multiple results (batch/lambda/codon)
    "formatted_output": str,            # Human-readable output
    "output_file": str,                 # Saved file path
    "output_files": Dict[str, str],     # Multiple files (batch)
    "metadata": {
        "config": Dict[str, Any],       # Configuration used
        "total_time": float,            # Execution time
        # ... other metadata
    }
}
```

### MCP Tool Examples
```python
# Ready for MCP wrapping in Step 6
@mcp.tool()
def optimize_single_protein(protein_sequence: str, verbose: bool = False) -> dict:
    return run_single_optimization(protein_sequence, verbose=verbose)

@mcp.tool()
def optimize_lambda_tuning(sequences: list, lambda_value: float = 0.0) -> dict:
    return run_lambda_optimization(sequences, lambda_value=lambda_value)

@mcp.tool()
def optimize_codon_usage(sequences: list, organism: str = "human") -> dict:
    return run_codon_usage_optimization(sequences, organism=organism)

@mcp.tool()
def batch_process_sequences(sequences: list, format: str = "csv") -> dict:
    return run_batch_processing(sequences, format=format)
```

---

## Summary

✅ **Successfully extracted 4 clean scripts** from verified use cases
✅ **All scripts tested and working** with example data
✅ **12 functions inlined** to reduce repo dependencies
✅ **5 configuration files created** with comprehensive settings
✅ **Shared library created** with 13 utility functions
✅ **Consistent API design** ready for MCP wrapping
✅ **Comprehensive documentation** including usage examples

❌ **Cannot eliminate repo dependency** on LinearDesign binary (core algorithm)
❌ **Cannot eliminate codon table files** (organism-specific data)

**Next Step**: Ready for Step 6 - MCP tool wrapping with clean, testable functions.