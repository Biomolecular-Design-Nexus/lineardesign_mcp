# MCP Scripts

Clean, self-contained scripts extracted from use cases for MCP tool wrapping.

## Design Principles

1. **Minimal Dependencies**: Only essential packages imported (the standard
   library plus this repository's own `lib/`; no third-party packages)
2. **Self-Contained**: Functions inlined where possible, shared utilities in `lib/`
3. **Configurable**: a documented subset of parameters comes from config
   files (see [Configuration](#configuration)); the rest are CLI defaults
4. **MCP-Ready**: Each script has a main function ready for MCP wrapping

## Scripts

| Script | Description | Repo Dependent | Config |
|--------|-------------|----------------|--------|
| `single_optimization.py` | Single protein mRNA optimization | Yes (binary) | `configs/single_optimization_config.json` |
| `lambda_optimization.py` | Multi-sequence lambda parameter tuning | Yes (binary) | `configs/lambda_optimization_config.json` |
| `codon_usage_optimization.py` | Organism-specific codon optimization | Yes (binary + tables) | `configs/codon_usage_optimization_config.json` |
| `batch_processing.py` | High-throughput batch processing | Yes (binary) | `configs/batch_processing_config.json` |

## Configuration

`configs/*.json` are accepted via `--config`. Precedence is
`DEFAULT_CONFIG < config file < explicit CLI flag`: only the flags you actually pass
are forwarded, so a config value beats a CLI default but loses to an explicit flag.
Each file lists its `_effective_keys` (read by the script) and `_ignored_keys`.

| Script | Config keys that take effect |
|---|---|
| `single_optimization.py` | `binary_command`, `repo_path`, `script_name`, `valid_amino_acids`, `validate_sequences`, `verbose` |
| `lambda_optimization.py` | `binary_command`, `repo_path`, `script_name` |
| `codon_usage_optimization.py` | `binary_command`, `lambda_value`, `repo_path`, `script_name` |
| `batch_processing.py` | `batch_size`, `binary_command`, `lambda_value`, `repo_path`, `script_name`, `verbose` |

`configs/default_config.json` is a reference bundle: only the keys that also
appear in a script's own defaults take effect there.

## Usage

```bash
# Activate environment (prefer mamba over conda)
mamba activate ./env  # or: conda activate ./env

# Single sequence optimization
python scripts/single_optimization.py --protein MNDTEAI --output results/output.txt

# Lambda parameter tuning
python scripts/lambda_optimization.py --sequences MNDTEAI,MLDQVNKLKYPEVSLT --lambda 3.0 --output results/lambda.csv

# Organism-specific optimization
python scripts/codon_usage_optimization.py --protein MNDTEAI --organism yeast --output results/yeast.txt

# Batch processing
python scripts/batch_processing.py --input examples/data/test_sequences.fasta --format csv --output results/batch.csv

# With custom config
python scripts/single_optimization.py --input examples/data/single_protein.txt --output results/single.txt --config configs/single_optimization_config.json
```

`--output` and `--output-dir` are mutually exclusive in all four scripts.

`--output-dir DIR` writes the script's standard filename into DIR (this is what
the MCP `submit_*` tools use):

| Script | File written into `--output-dir` |
|---|---|
| `single_optimization.py` | `single_optimization_results.txt` |
| `lambda_optimization.py` | `lambda_optimization_results.csv` |
| `codon_usage_optimization.py` | `codon_usage_optimization_results.txt` |
| `batch_processing.py` | `batch_results.<ext>` for the chosen `--format` (csv/json/text, or all three with `all`) |

`--output` is always a file path for `single_optimization.py`,
`lambda_optimization.py` and `codon_usage_optimization.py`. Only
`batch_processing.py` also accepts a directory through `--output`: a path with
an extension (`results.csv`) is a file, a path without one (`results`) is a
directory (which is why `--output-dir` is preferable for batch jobs).

## Shared Library

Common functions are in `scripts/lib/`:
- `io.py`: File loading/saving (FASTA, JSON)
- `utils.py`: Validation, metrics, timing utilities

## For MCP Wrapping (Step 6)

Each script exports a main function that can be wrapped:

```python
from scripts.single_optimization import run_single_optimization
from scripts.lambda_optimization import run_lambda_optimization
from scripts.codon_usage_optimization import run_codon_usage_optimization
from scripts.batch_processing import run_batch_processing

# In MCP tool:
@mcp.tool()
def optimize_single_protein(input_data: str, output_file: str = None, **kwargs):
    return run_single_optimization(input_data, output_file, **kwargs)

@mcp.tool()
def optimize_lambda_tuning(input_data: str, lambda_value: float = None, lambda_range: list = None, **kwargs):
    return run_lambda_optimization(input_data, lambda_value=lambda_value, lambda_range=lambda_range, **kwargs)

@mcp.tool()
def optimize_codon_usage(input_data: str, organism: str = "human", compare_organisms: bool = False, **kwargs):
    return run_codon_usage_optimization(input_data, organism=organism, compare_organisms=compare_organisms, **kwargs)

@mcp.tool()
def batch_process_sequences(input_data: str, format: str = "csv", batch_size: int = 100, **kwargs):
    return run_batch_processing(input_data, format=format, batch_size=batch_size, **kwargs)
```

## Function Signatures

### run_single_optimization()
```python
def run_single_optimization(
    input_data: Union[str, Path],
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs  # protein, verbose, repo_path
) -> Dict[str, Any]
```

### run_lambda_optimization()
```python
def run_lambda_optimization(
    input_data: Union[str, Path, List[str]],
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs  # sequences, lambda_value, lambda_range, repo_path, verbose
) -> Dict[str, Any]
```

### run_codon_usage_optimization()
```python
def run_codon_usage_optimization(
    input_data: Union[str, Path, List[str]],
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs  # protein, organism, organisms, codon_table, compare_organisms,
              # lambda_value, repo_path, verbose
) -> Dict[str, Any]
```

### run_batch_processing()
```python
def run_batch_processing(
    input_data: Union[str, Path, List[str]],
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs  # lambda_value, lambda_range, format, batch_size,
              # verbose
) -> Dict[str, Any]
```

## Return Format

Every function returns a dict carrying `status` plus `formatted_output` (the
human-readable report) and the keys that apply to it. The result/output/
metadata keys are **not** uniform — see the table:

| Function | Result keys | Output key(s) | metadata keys |
|---|---|---|---|
| `run_single_optimization` | `result` | `output_file` | `config`, `input_protein` |
| `run_lambda_optimization` | `results`, `lambda_values` | `output_file` | `config`, `input_sequences` |
| `run_codon_usage_optimization` | `results`, `organisms` | `output_file` | `config`, `codon_tables`, `input_sequences` |
| `run_batch_processing` | `results`, `statistics` | `output_files` | `config`, `total_sequences`, `total_time` |

Notes:
- `results` is always a **flat** list of records (one per sequence / lambda /
  organism, each record carrying its own `lambda`/`organism`).
- `metadata.config` is JSON-safe: `valid_amino_acids` is exported as a sorted
  list rather than a Python set.

## Dependencies

All scripts use only the standard library plus this repository's own `lib/`
package (see "Shared Library" below):
- `argparse` - Command line parsing
- `subprocess` - LinearDesign binary execution
- `sys`, `os` - System utilities
- `csv`, `json` - Data formats
- `glob` - Directory scanning (batch processing)
- `pathlib` - Path handling
- `time`, `datetime` - Timing
- `typing` - Type hints
- `statistics` - Statistical calculations (batch processing)

## Repo Dependencies

All scripts depend on the LinearDesign binary:
- **Path**: `repo/LinearDesign/`
- **Binary**: `repo/LinearDesign/bin/LinearDesign_2D`
- **Wrapper**: `repo/LinearDesign/lineardesign` (Python 2.7 script)
- **Codon Tables**: `examples/data/codon_usage_freq_table_*.csv`

The binary is called via subprocess to the Python 2.7 wrapper script.

## Testing

All scripts have been tested with the example data:

```bash
# Test commands (all working)
mamba run -p ./env python scripts/single_optimization.py --protein MNDTEAI --verbose
mamba run -p ./env python scripts/lambda_optimization.py --sequences MNDTEAI,MLDQVNKLKYPEVSLT --lambda 3.0
mamba run -p ./env python scripts/codon_usage_optimization.py --protein MNDTEAI --organism yeast
mamba run -p ./env python scripts/batch_processing.py --input examples/data/test_sequences.fasta --format csv
```

All tests pass and produce expected outputs.