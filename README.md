# LinearDesign MCP Server

🧬 **Model Context Protocol server for mRNA optimization using LinearDesign algorithm**

Provides both synchronous (fast) and asynchronous (background) APIs for protein-to-mRNA optimization with codon usage and RNA structure constraints.

## Table of Contents
- [Features](#features)
- [Quick Start](#quick-start)
- [Usage](#usage)
- [Available Tools](#available-tools)
- [Workflow Examples](#workflow-examples)
- [Supported Organisms](#supported-organisms)
- [Demo Data](#demo-data)
- [Performance Guidelines](#performance-guidelines)
- [Error Handling](#error-handling)
- [Development](#development)
- [Troubleshooting](#troubleshooting)
- [Algorithm Details](#algorithm-details)
- [Citation](#citation)
- [License](#license)
- [Support](#support)

## Features

✨ **Dual API Design**
- **Sync Tools**: Fast operations for short sequences (<~240 aa); runtime grows steeply with length (a 300 aa input takes ~68s)
- **Submit Tools**: Background jobs for large datasets (poll get_job_status; `progress` is 0.0 while running, 100.0 when done)

🔬 **Optimization Capabilities**
- Single sequence optimization (~0.06s for a 7 aa peptide; scales steeply with length)
- Lambda parameter tuning for MFE vs CAI balance
- Multi-organism codon optimization (human, yeast; ecoli/mouse via custom tables)
- High-throughput batch processing (~20 sequences/second on short peptides)

📊 **Job Management**
- Job status tracking with job IDs (poll get_job_status)
- Persistent job state and on-demand log retrieval (poll `get_job_log`)
- Comprehensive error handling and recovery

## Quick Start

### Prerequisites
- **Mamba/Conda**: Package management (mamba preferred)
- **Python 3.10**: Runs the MCP server and the `scripts/*.py` entry points
- **Python 2.7** with `gflags` and `six`: runs the upstream `lineardesign` wrapper
- **LinearDesign binary**: the compiled C++ core at
  `repo/LinearDesign/bin/LinearDesign_2D`
- **Build toolchain** (`make`, `g++`): only needed to compile the binary from the
  upstream source

### Quick Setup

The easiest way to set up the environment is using the provided setup script:

```bash
cd lineardesign_mcp
bash quick_setup.sh
```

This creates the Python environment and installs the MCP dependencies
(`requirements.txt`) plus `pytest`. The upstream LinearDesign binary and its
python2 toolchain still have to be provided separately (see below).

### Manual Installation (Alternative)

If you prefer manual installation:

```bash
# Create environment
mamba create -p ./env python=3.10 -y
mamba activate ./env

# Install the MCP server dependency
pip install -r requirements.txt   # fastmcp

# The upstream algorithm is not on PyPI. Provide and build it:
#   python2 + gflags + six  ->  repo/LinearDesign/lineardesign (wrapper)
#   make (g++/make)         ->  repo/LinearDesign/bin/LinearDesign_2D
```

### Start MCP Server

```bash
# Development mode with the MCP Inspector (hot reload)
fastmcp dev inspector src/server.py

# Production mode
python src/server.py

# Inspect the server and list its tools
fastmcp inspect src/server.py
```

## Usage

### With Claude Desktop

Add to your Claude Desktop configuration:
Claude Desktop launches the server from an arbitrary working directory, so the
paths **must be absolute** (`./env` / `src/server.py` will not resolve):

```json
{
  "mcpServers": {
    "LinearDesign": {
      "command": "/ABSOLUTE/PATH/TO/lineardesign_mcp/env/bin/python",
      "args": ["/ABSOLUTE/PATH/TO/lineardesign_mcp/src/server.py"]
    }
  }
}
```

Equivalent with mamba:

```json
{
  "mcpServers": {
    "LinearDesign": {
      "command": "mamba",
      "args": ["run", "-p", "/ABSOLUTE/PATH/TO/lineardesign_mcp/env", "python",
               "/ABSOLUTE/PATH/TO/lineardesign_mcp/src/server.py"]
    }
  }
}
```

### With Claude Code

**Installation**
```bash
# Navigate to the MCP directory
cd /path/to/lineardesign_mcp

# Register with Claude Code (replace with your actual paths)
claude mcp add LinearDesign -- /path/to/env/bin/python /path/to/lineardesign_mcp/src/server.py

# Example with specific paths:
claude mcp add LinearDesign -- /home/user/miniforge3/envs/nucleic-mcp/bin/python /home/user/lineardesign_mcp/src/server.py

# Verify installation
claude mcp list
# Should show: LinearDesign: ... - ✓ Connected

# Remove if needed
claude mcp remove LinearDesign
```

**Testing**
```bash
# Start Claude Code
claude

# Test basic functionality with these prompts:
```

**Example Test Prompts:**
```
# List available tools
"What LinearDesign tools do you have access to?"

# Quick optimization
"Use optimize_single_sequence with input_data='MNDTEAI' and verbose=true"

# Get example data
"Show me what example datasets are available using get_example_data"

# Small batch processing
"Process @examples/data/small_proteins.fasta using batch_process_small with output_format='json'"

# Submit a background job
"Submit a lambda optimization job for @examples/data/small_proteins.fasta with lambda_range=[0, 3, 1]"

# Check job status (replace job_id with actual ID)
"Check the status of job abc12345"
```

**Using @ References in Claude Code:**

Claude Code allows you to reference files and directories using `@` syntax:

| Reference | Description |
|-----------|-------------|
| `@examples/data/single_protein.txt` | Reference a specific input file |
| `@examples/data/small_proteins.fasta` | Reference a FASTA file |
| `@configs/single_optimization_config.json` | Reference a config file |
| `@results/` | Output directory (gitignored; created on first run) |

## Available Tools

### 🚀 Quick Operations (Sync API)
Perfect for interactive use and immediate results:

| Tool | Description | Runtime | Best For |
|------|-------------|---------|----------|
| `optimize_single_sequence` | Single protein optimization | ~0.06s | Interactive optimization |
| `optimize_lambda_tuning` | Lambda parameter tuning | ~0.033s/seq/λ | Parameter exploration |
| `optimize_codon_usage` | Organism-specific optimization | ~0.04s/seq/org | Species comparison |
| `batch_process_small` | Small batch processing | ~0.05s/seq | <100 sequences |

### ⏱️ Background Jobs (Submit API)
For large datasets and comprehensive analysis:

| Tool | Description | Use Cases |
|------|-------------|-----------|
| `submit_lambda_optimization` | Extensive lambda sweeps | >5 λ values, >10 sequences |
| `submit_codon_optimization` | Multi-organism comparison | both bundled organisms (human, yeast), >20 sequences |
| `submit_batch_processing` | Large dataset processing | >100 sequences |
| `submit_comprehensive_analysis` | Complete analysis pipeline | Research workflows |

### 🔧 Job Management
Track and manage background operations:

| Tool | Description |
|------|-------------|
| `get_job_status` | Check a job's status, progress and timestamps |
| `get_job_result` | Retrieve completed job results |
| `get_job_log` | View execution logs |
| `cancel_job` | Cancel running jobs |
| `list_jobs` | List all jobs with filtering |

### 🛠️ Utilities
Helper tools for validation and discovery:

| Tool | Description |
|------|-------------|
| `validate_protein_sequence` | Validate protein sequence format |
| `get_supported_organisms` | List available organisms for codon optimization |
| `get_example_data` | Show example datasets for testing |

## Workflow Examples

### 1. Quick Single Optimization
```
Use optimize_single_sequence with input_data="MNDTEAI" and verbose true
```
**Returns**: Immediate mRNA optimization results
```json
{
  "status": "success",
  "result": {
    "mrna_sequence": "AUGAACGAUACGGAGGCGAUC",
    "mrna_structure": "......(((.((....)))))",
    "folding_free_energy": -1.1,
    "energy_units": "kcal/mol",
    "cai": 0.695,
    "input_protein": "MNDTEAI"
  }
}
```

### 2. Parameter Exploration
```
Use optimize_lambda_tuning with input_data="MNDTEAI,MLDQVNKLKYPEVSLT" and lambda_value=3.0
```
**Returns**: Comparative analysis showing MFE vs CAI trade-offs

### 3. Multi-Organism Comparison
```
Use optimize_codon_usage with input_data="MNDTEAI", organism="yeast", and compare_organisms=true
```
**Returns**: Optimization results across multiple organisms

### 4. Large-Scale Analysis (Background)
```bash
# 1. Submit analysis
Use submit_comprehensive_analysis with input_data "@examples/data/test_sequences.fasta"
→ Returns: {"job_id": "abc123", "status": "submitted"}

# 2. Monitor progress
Use get_job_status with job_id "abc123"
→ Returns: {"status": "running", "job_id": "abc123", "job_name": "comprehensive_analysis", "progress": 0.0, "submitted_at": "...", "started_at": "...", "completed_at": null}

# 3. Check logs
Use get_job_log with job_id "abc123" and tail 20
→ Returns: Recent execution logs

# 4. Get results (when completed)
Use get_job_result with job_id "abc123"
→ Returns: The lambda sweep and batch statistics, in every output format
```

### 5. Batch Processing Workflow
```bash
# Small batch (immediate)
Use batch_process_small with input_data "@examples/data/small_proteins.fasta" and output_format "csv"

# Large batch (background)
Use submit_batch_processing with input_data "@examples/data/test_sequences.fasta" and output_format "all"
```

## Supported Organisms

| Code | Organism | Bundled table | Description |
|------|----------|---------------|-------------|
| `human` | Homo sapiens | ✅ | Human codon optimization |
| `yeast` | Saccharomyces cerevisiae | ✅ | Baker's yeast |
| `ecoli` | Escherichia coli | ⚠️ custom table needed | E. coli bacteria |
| `mouse` | Mus musculus | ⚠️ custom table needed | House mouse |

Only `human` and `yeast` ship with a codon-usage table
(`examples/data/codon_usage_freq_table_*.csv`). `ecoli`/`mouse` are recognised
codes but need `--codon-table <your.csv>`. `get_supported_organisms()` reports
both the declared codes and the `available_tables`.

## Demo Data

The `examples/data/` directory contains sample datasets for testing:

| File | Description | Size | Use With |
|------|-------------|------|----------|
| `single_protein.txt` | Single test protein (MNDTEAI) | 7 chars | Single optimization |
| `small_proteins.fasta` | Small FASTA with 2 proteins | 2 sequences | Batch processing |
| `test_sequences.fasta` | Test sequences (MPNTLACP, MLDQVNKLKYPEVSLT) | 2 sequences | Lambda optimization |
| `multiple_proteins.fasta` | Proteins incl. a full-length SARS-CoV-2 spike fragment | 3 sequences | Parsing/format checks — the 1273 aa spike exceeds the limit below |
| `codon_usage_freq_table_human.csv` | Human codon usage frequencies | - | Codon optimization |
| `codon_usage_freq_table_yeast.csv` | Yeast codon usage frequencies | - | Codon optimization |
| `coding_wheel.txt` | Genetic code mapping (copy of the file the binary loads) | - | Reference only — the binary reads `repo/LinearDesign/coding_wheel.txt` |

### Example Usage
```bash
# View demo data
ls -la @examples/data/

# Use specific demo files in Claude Code
"Use optimize_single_sequence with @examples/data/single_protein.txt"
"Process @examples/data/small_proteins.fasta using batch_process_small"
"Optimize @examples/data/test_sequences.fasta for organism yeast"
```

## Performance Guidelines

### Sequence Length Limit

The bundled LinearDesign binary has a practical length limit. Measured on this
checkout: a **238 aa** sequence takes ~25 s, a **300 aa** sequence takes ~68 s,
a **~600 aa** input had not returned after 200 s, and the **1273 aa**
SARS-CoV-2 spike in `multiple_proteins.fasta` prints only its `Input protein`
line and emits no mRNA. When no mRNA comes
back, the scripts now fail with an explicit "produced no mRNA sequence" error
and a non-zero exit code rather than a `KeyError`. Split long proteins into
domains and keep batch inputs within a few hundred residues.

### When to Use Sync API
- **Short sequences (<50 aa)**: sub-second results
- **Small parameter sweeps**: <5 lambda values
- **Few organisms**: at most the two bundled ones (human, yeast)
- **Small batches**: <100 sequences
- **Interactive exploration**: Real-time feedback for short sequences only

### When to Use Submit API
- **Full-length proteins (200+ aa)**: tens of seconds per sequence (see above)
- **Extensive parameter sweeps**: >5 lambda values
- **Multi-organism analysis**: comparing the bundled organisms
- **Large datasets**: >100 sequences
- **Research pipelines**: Comprehensive analysis
- **Long-running tasks**: Expected >30 seconds

### Performance Estimates

Runtime is dominated by sequence length. Measured end-to-end on this checkout
(CPU-only, `./env`; each call includes the Python 2 wrapper startup, so short
inputs are startup-dominated). Re-measure with
`./env/bin/python tests/perf_smoke.py`.

```
# short peptides (7 aa)
Single optimization:    ~0.06s per sequence
Lambda tuning:         ~0.033s per sequence per lambda
Codon optimization:    ~0.04s per sequence per organism
Batch processing:      ~20 sequences/second

# full-length proteins
Single optimization:    ~25s for a 238 aa sequence
Batch processing:       ~0.14 sequences/second (5 real proteins, up to 238 aa)
```

## Error Handling

The server provides structured error responses:

```json
{
  "status": "error",
  "error": "File not found: sequences.fasta"
}
```

### Common Issues
1. **Missing files**: Check input file paths
2. **Invalid sequences**: Use `validate_protein_sequence` first
3. **Binary not found**: Ensure LinearDesign is installed
4. **Large datasets**: Use submit API for >100 sequences

## Development

### Project Structure
```
src/
├── server.py              # Main MCP server
├── utils.py               # Shared utilities
├── jobs/
│   ├── manager.py         # Job management system
│   └── __init__.py
└── tools/                 # Tool organization
    └── __init__.py

scripts/                   # Clean optimization scripts
├── single_optimization.py
├── lambda_optimization.py
├── codon_usage_optimization.py
├── batch_processing.py
└── lib/                   # Shared libraries
    ├── io.py
    └── utils.py

configs/                   # Configuration files
├── single_optimization_config.json
├── lambda_optimization_config.json
├── codon_usage_optimization_config.json
└── batch_processing_config.json

examples/data/             # Example datasets

tests/                     # pytest suite + MCP handshake / runner scripts
reports/                   # step6 API documentation + historical snapshots

quick_setup.sh             # Environment bootstrap (see Quick Setup)
requirements.txt           # Runtime dependency manifest (fastmcp)
LICENSE                    # Licence notice (upstream LinearDesign terms)
```

### Testing
```bash
# Run comprehensive integration tests
python tests/direct_tool_tests.py

# Run individual tool tests
python tests/run_integration_tests.py

# Test individual scripts
python scripts/single_optimization.py --input MNDTEAI --verbose

# Test server startup (will timeout - this is normal)
timeout 10 python src/server.py
```

## Troubleshooting

### Common Issues

#### Server Won't Start
```bash
# Check Python environment
which python
python --version

# Test basic imports
python -c "from src.server import mcp"

# Check dependencies
pip list | grep -E "fastmcp"
```

#### Tools Not Found
```bash
# List available tools directly
python -c "
import sys, asyncio
sys.path.insert(0, '.')
from src.server import mcp
async def show_tools():
    tools = await mcp.list_tools()
    print(f'Found {len(tools)} tools:')
    for name in tools:
        print(f'  - {name}')
asyncio.run(show_tools())
"
```

#### Jobs Stuck in Pending
```bash
# Check job directory
ls -la jobs/

# View recent job logs
tail -n 50 jobs/*/job.log

# Check job status directly
python -c "
from src.jobs.manager import job_manager
print(job_manager.list_jobs())
"
```

#### Claude Code Connection Issues
```bash
# Remove and re-add server (use absolute paths; see the note below)
claude mcp remove LinearDesign
claude mcp add LinearDesign -- /ABSOLUTE/PATH/TO/lineardesign_mcp/env/bin/python \
    /ABSOLUTE/PATH/TO/lineardesign_mcp/src/server.py

# Check server health
claude mcp list

# Test in isolation
fastmcp dev inspector src/server.py
```

Do **not** use `$(which python) $(pwd)/src/server.py` here: `$(which python)` is
empty unless `./env` is activated, and `claude mcp add` then fails with
`Command is required` (verified: rc=1). The absolute-path form above is the one
that was verified end-to-end (`claude mcp add` → `claude mcp list` shows
`✔ Connected` → `claude mcp remove`).

#### Permission Errors
```bash
# Check file permissions
ls -la src/server.py
chmod +x src/server.py

# Check directory permissions
ls -la jobs/
mkdir -p jobs && chmod 755 jobs
```

`src/server.py` uses a `#!/usr/bin/env python3` shebang, so running it directly
(`./src/server.py`) requires `python3` on `PATH` to be the one from `./env`
(activate the environment first). `python src/server.py` with the environment's
interpreter works regardless.

### Performance Issues

#### Jobs Taking Too Long
- Use sync API for small datasets (< 100 sequences)
- Check system resources during batch processing
- Monitor logs for bottlenecks

#### Memory Issues
- Reduce batch sizes in batch_process_small
- Use submit API for large datasets
- Clear old job data periodically

### Integration Issues

#### MCP Server Not Connecting
1. Verify Python path: `which python`
2. Check server imports: `python -c "from src.server import mcp"`
3. Test server startup: `fastmcp dev inspector src/server.py`
4. Check Claude Code logs for detailed errors

#### Tool Calls Failing
1. Test tools directly: `python tests/direct_tool_tests.py`
2. Check for path resolution issues
3. Verify example data exists: `ls examples/data/`
4. Test with absolute paths instead of relative ones

### Adding New Tools
1. **Create script** in `scripts/` directory
2. **Import function** in `src/server.py`
3. **Add MCP tool** with `@mcp.tool()` decorator
4. **Add submit version** for long-running tasks
5. **Update documentation**

## Algorithm Details

**LinearDesign** optimizes mRNA sequences by:

1. **Codon Selection**: Choosing optimal codons based on:
   - Organism-specific codon usage frequencies
   - tRNA abundance and charging levels
   - Translation efficiency metrics

2. **Structure Constraints**: Considering RNA secondary structure:
   - Minimum Free Energy (MFE) calculations
   - Hairpin and loop formations
   - Accessibility for ribosome binding

3. **Parameter Balancing**: Using lambda parameter (λ):
   - λ = 0: structure only (most negative MFE, lowest CAI)
   - λ > 0: trade structure away for codon usage
   - Higher λ: codon usage dominates (highest CAI, least stable MFE)

   Measured on a 40 aa protein: λ=0 → MFE −69.3 kcal/mol, CAI 0.696;
   λ=5 → MFE −52.3 kcal/mol, CAI 0.980.

### Key Metrics

- **CAI (Codon Adaptation Index)**: Translation efficiency score (0-1)
- **MFE (Minimum Free Energy)**: RNA structure stability (kcal/mol)
- **Structure**: Dot-bracket notation showing base pairs

## Citation

If you use LinearDesign MCP in your research, please cite the LinearDesign
algorithm (reference recorded in the upstream repository):

> Zhang H., Zhang L., Lin A., Xu C., Li Z., Liu K., Liu B., Ma X., Zhao F.,
> Jiang H., Chen C., Shen H., Li H., Mathews D. H., Zhang Y., Huang L.
> *Algorithm for Optimized mRNA Design Improves Stability and Immunogenicity.*
> **Nature** 621, 396-403 (2023).
> [10.1038/s41586-023-06127-z](https://doi.org/10.1038/s41586-023-06127-z)

Please also credit this MCP wrapper and its repository when you use it.

## License

See [`LICENSE`](LICENSE) for the full terms. In short: this repository provides
the MCP wrapper; the LinearDesign algorithm and its C++/Python sources are
**not** redistributed here and remain under the upstream licence:

- free for academic, non-profit and research use;
- commercial use requires contacting the lead corresponding author;
- redistribution of the code, with or without modification, requires
  explicit written permission from the lead corresponding author.

The upstream licence text ships with the LinearDesign source
(`repo/LinearDesign/license.txt` in a full checkout).

## Support

- **Documentation**: See `reports/step6_mcp_tools.md` for detailed API documentation
- **Issues**: Report bugs and feature requests via GitHub issues
- **Examples**: Check `examples/data/` for sample datasets

---

🧬 **Ready to optimize your mRNA sequences!** Start with `optimize_single_sequence` for quick tests, then scale up to `submit_comprehensive_analysis` for research workflows.