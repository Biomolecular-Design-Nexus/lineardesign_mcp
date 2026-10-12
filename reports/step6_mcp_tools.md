# Step 6: MCP Tools Documentation

> **Status**: current API documentation for the implementation on `main`.
> Runtime figures are end-to-end (CPU-only, `./env`) and depend strongly on
> sequence length; see `README.md` for the measured tables.

## Server Information
- **Server Name**: LinearDesign
- **Version**: 1.0.0
- **Created Date**: 2024-12-24
- **Server Path**: `src/server.py`
- **Package Manager**: mamba (preferred over conda)
- **Dependencies**: fastmcp (see `requirements.txt`)

## Architecture

### MCP Server Structure
```
src/
├── server.py              # Main MCP server entry point
├── utils.py               # Shared utilities and validation
├── tools/                 # Tool organization (future expansion)
│   └── __init__.py
└── jobs/
    ├── __init__.py
    └── manager.py         # Job queue management for async tasks
```

### API Design Philosophy

**Two-Tier API Structure:**
1. **Synchronous API** - For short sequences (runtime grows steeply with length; see `README.md` → "Sequence Length Limit")
2. **Submit API** - For long-running tasks or batch processing >30 seconds

**Job Management:**
- Background job execution with unique job IDs
- Polled status monitoring (`get_job_status`) and on-demand log retrieval (`get_job_log`)
- Persistent job state across server restarts
- Comprehensive error handling and recovery

## Job Management Tools

| Tool | Description | Returns |
|------|-------------|---------|
| `get_job_status` | Check job progress and status | Job metadata with timestamps |
| `get_job_result` | Get completed job results | Results data in multiple formats |
| `get_job_log` | View job execution logs | Log lines with filtering |
| `cancel_job` | Cancel running job | Cancellation status |
| `list_jobs` | List all jobs with filtering | Job list with metadata |

### Job Lifecycle
```
1. Submit → job_id returned → Status: pending
   (jobs beyond max_concurrent_jobs stay pending until a slot frees)
2. Execution starts → Status: running
3. Terminal states:
   - completed → results available via get_job_result()
   - failed    → see get_job_log(); status carries `error`
   - cancelled → via cancel_job() (sticky; a cancel while pending
                 prevents the job from starting)
```

## Sync Tools (Fast Operations — Short Sequences)

| Tool | Description | Source Script | Est. Runtime | Max Input |
|------|-------------|---------------|--------------|-----------|
| `optimize_single_sequence` | Single protein mRNA optimization | `single_optimization.py` | ~0.06s/seq (7 aa) | 1 sequence |
| `optimize_lambda_tuning` | Lambda parameter optimization | `lambda_optimization.py` | ~0.033s/seq/λ | <5 λ values |
| `optimize_codon_usage` | Organism-specific optimization | `codon_usage_optimization.py` | ~0.04s/seq/org | <3 organisms |
| `batch_process_small` | Small batch processing | `batch_processing.py` | ~20 seq/s (7 aa) | <100 sequences |

### Tool Details

#### optimize_single_sequence
**Description**: Optimize a single protein sequence to mRNA using LinearDesign algorithm

**Parameters:**
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| input_data | str | Yes | - | Protein sequence string or file path |
| protein | str | No | None | Direct protein sequence (alternative) |
| output_file | str | No | None | Optional path to save results |
| verbose | bool | No | False | Print detailed optimization info |

**Returns:**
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
  },
  "metadata": {
    "input_protein": "MNDTEAI",
    "config": {
      "repo_path": "repo/LinearDesign",
      "script_name": "lineardesign",
      "binary_command": "python2"
    }
  }
}
```

**Example:**
```
Use optimize_single_sequence with input_data="MNDTEAI" and verbose true
```

---

#### optimize_lambda_tuning
**Description**: Optimize sequences with lambda parameter tuning for small datasets

**Parameters:**
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| input_data | str | Yes | - | FASTA file or comma-separated sequences |
| sequences | str | No | None | Direct comma-separated sequences |
| lambda_value | float | No | 0.0 | Single lambda value (0.0 = default) |
| lambda_range | List[float] | No | None | Lambda range [start, stop, step] |
| output_file | str | No | None | Optional output file path |
| verbose | bool | No | False | Detailed output |

**Returns:**
```json
{
  "status": "success",
  "results": [
    {
      "sequence_id": ">seq1",
      "input_protein": "MNDTEAI",
      "lambda": 0.0,
      "mrna_sequence": "AUGAACGAUACGGAGGCGAUC",
      "mrna_structure": "(((...)))",
      "folding_free_energy": -1.1,
      "energy_units": "kcal/mol",
      "cai": 0.695
    }
  ],
  "lambda_values": [0.0]
}
```
`results` is a **flat** list — one record per sequence per lambda, each record
carrying its own `lambda` — matching `optimize_codon_usage` and
`batch_process_small`. Filter or group by `lambda` as needed.

**Example:**
```
Use optimize_lambda_tuning with input_data="MNDTEAI,MLDQVNKLKYPEVSLT" and lambda_value=3.0
```

---

#### optimize_codon_usage
**Description**: Optimize sequences for organism-specific codon usage

**Parameters:**
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| input_data | str | Yes | - | Protein sequence, FASTA file, or list |
| protein | str | No | None | Direct protein sequence |
| organism | str | No | "human" | Target organism |
| codon_table | str | No | None | Custom codon table CSV path |
| compare_organisms | bool | No | False | Compare multiple organisms |
| output_file | str | No | None | Output file path |
| verbose | bool | No | False | Detailed output |

**Supported Organisms:**
- `human` - Homo sapiens
- `yeast` - Saccharomyces cerevisiae
- `ecoli` - Escherichia coli
- `mouse` - Mus musculus

**Returns:**
```json
{
  "status": "success",
  "results": [
    {
      "sequence_id": "sequence",
      "input_protein": "MNDTEAI",
      "lambda": 0.0,
      "mrna_sequence": "AUGAACGAUACGGAGGCGAUC",
      "mrna_structure": "......(((.((....)))))",
      "folding_free_energy": -1.1,
      "energy_units": "kcal/mol",
      "cai": 0.56,
      "organism": "yeast"
    }
  ],
  "organisms": ["yeast"]
}
```

**Example:**
```
Use optimize_codon_usage with input_data="MNDTEAI", organism="yeast", and verbose=true
```

---

#### batch_process_small
**Description**: Process small batches with comprehensive analysis

**Parameters:**
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| input_data | str | Yes | - | FASTA file, directory, or sequence list |
| lambda_value | float | No | 0.0 | Lambda parameter |
| output_format | str | No | "json" | Output format (json/csv/text) |
| batch_size | int | No | 50 | Max sequences (limit: 100) |
| output_file | str | No | None | Output file path |
| verbose | bool | No | False | Progress information |

**Returns:**
```json
{
  "status": "success",
  "results": [
    {
      "sequence_id": "protein1",
      "input_protein": "MNDTEAI",
      "input_length": 7,
      "lambda": 0.0,
      "mrna_sequence": "AUGAACGAUACGGAGGCGAUC",
      "mrna_length": 21,
      "mrna_structure": "......(((.((....)))))",
      "folding_free_energy": -1.1,
      "energy_units": "kcal/mol",
      "cai": 0.695,
      "base_pairs": 5
    }
  ],
  "statistics": {
    "total_sequences": 2,
    "sequences_per_second": 20.0,
    "avg_mfe": -9.05,
    "avg_cai": 0.763
  }
}
```

**Example:**
```
Use batch_process_small with input_data "examples/data/small_proteins.fasta" and output_format "csv"
```

---

## Submit Tools (Long Operations > 30 seconds)

| Tool | Description | Source Script | Est. Runtime | Use Cases |
|------|-------------|---------------|--------------|-----------|
| `submit_lambda_optimization` | Extensive lambda sweeps | `lambda_optimization.py` | Variable | >5 λ values, >10 sequences |
| `submit_codon_optimization` | Multi-organism comparison | `codon_usage_optimization.py` | Variable | human+yeast, >20 sequences |
| `submit_batch_processing` | Large dataset processing | `batch_processing.py` | Variable | >100 sequences |
| `submit_comprehensive_analysis` | Complete analysis pipeline | Multiple | Variable | Research workflows |

### Tool Details

#### submit_lambda_optimization
**Description**: Submit lambda parameter optimization for background processing

**Parameters:**
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| input_data | str | Yes | - | FASTA file or sequences |
| lambda_range | List[float] | Yes | - | Lambda sweep [start, stop, step] |
| sequences | str | No | None | Direct sequences |
| output_dir | str | No | None | Output directory (unique per job) |
| job_name | str | No | auto | Job name for tracking |

**Returns:**
```json
{
  "status": "submitted",
  "job_id": "abc123",
  "job_name": "lambda_opt_6_values",
  "message": "Use get_job_status('abc123') to monitor"
}
```

**Example:**
```
Use submit_lambda_optimization with input_data "sequences.fasta" and lambda_range [0, 5, 0.5]
→ Tests 11 lambda values from 0 to 5 in steps of 0.5
```

---

#### submit_codon_optimization
**Description**: Submit multi-organism codon optimization

**Parameters:**
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| input_data | str | Yes | - | FASTA file or sequences |
| organisms | List[str] | Yes | - | List of organism names |
| protein | str | No | None | Direct protein sequence |
| output_dir | str | No | None | Output directory (unique per job) |
| job_name | str | No | auto | Job name |

**Returns:**
```json
{
  "status": "submitted",
  "job_id": "def456",
  "job_name": "codon_opt_3_organisms"
}
```

**Example:**
```
Use submit_codon_optimization with input_data "proteins.fasta" and organisms ["human", "yeast"]
→ Compares optimization across both organisms

*(Only `human` and `yeast` ship a codon table; `ecoli`/`mouse` need a custom table —
see README "Supported Organisms".)*
```

---

#### submit_batch_processing
**Description**: Submit large dataset processing

**Parameters:**
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| input_data | str | Yes | - | FASTA file or directory |
| lambda_value | float | No | 0.0 | Lambda parameter |
| output_format | str | No | "json" | Format (json/csv/text/all) |
| output_dir | str | No | None | Output directory (unique per job) |
| job_name | str | No | auto | Job name |

**Example:**
```
Use submit_batch_processing with input_data "large_dataset.fasta" and output_format "all"
→ Processes all sequences with comprehensive outputs
```

---

#### submit_comprehensive_analysis
**Description**: Complete analysis pipeline combining multiple strategies

**Parameters:**
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| input_data | str | Yes | - | FASTA file with sequences |
| lambda_range | List[float] | No | [0,5,1] | Lambda values to test |
| output_dir | str | No | None | Output directory (unique per job) |
| job_name | str | No | auto | Job name |

**Workflow:**
1. Lambda parameter sweeps over the batch pipeline
2. Batch processing with statistics, saving every output format

*(Organism/codon comparison is a separate tool: `submit_codon_optimization`.
An `organisms` parameter used to be accepted here but had no effect; it was
removed in BUG-Q.)*

**Example:**
```
Use submit_comprehensive_analysis with input_data "research_sequences.fasta"
→ Runs complete optimization pipeline
```

---

## Utility Tools

| Tool | Description | Returns |
|------|-------------|---------|
| `validate_protein_sequence` | Validate protein sequence format | Validation results |
| `get_supported_organisms` | List available organisms | Organism descriptions |
| `get_example_data` | List example datasets | Available test files |

### Tool Details

#### validate_protein_sequence
**Description**: Validate protein sequence for LinearDesign compatibility

**Parameters:**
| Name | Type | Required | Description |
|------|------|----------|-------------|
| sequence | str | Yes | Protein sequence to validate |

**Returns:**
```json
{
  "status": "success",
  "valid": true,
  "sequence": "MNDTEAI",
  "length": 7,
  "issues": []
}
```

#### get_supported_organisms
**Description**: Get list of supported organisms

**Returns:**
```json
{
  "status": "success",
  "supported_organisms": {
    "human": "Homo sapiens (human)",
    "yeast": "Saccharomyces cerevisiae (baker's yeast)",
    "ecoli": "Escherichia coli",
    "mouse": "Mus musculus (house mouse)"
  },
  "total": 4,
  "available_tables": ["yeast", "human"]
}
```

#### get_example_data
**Description**: Get available example datasets

**Returns:**
```json
{
  "status": "success",
  "example_files": {
    "test_sequences.fasta": {
      "path": "examples/data/test_sequences.fasta",
      "type": "fasta",
      "size_bytes": 1024
    }
  },
  "total_files": 1
}
```

## Workflow Examples

### Quick Single Optimization (Sync)
```
1. Use optimize_single_sequence with input_data="MNDTEAI" and verbose true
   → Returns: {"status": "success", "result": {"mrna_sequence": "AUGAACGAUACGGAGGCGAUC", "folding_free_energy": -1.1, "cai": 0.695}}
```

### Lambda Parameter Comparison (Sync)
```
1. Use optimize_lambda_tuning with input_data="MNDTEAI,MLDQVNKLKYPEVSLT" and lambda_value=3.0
   → Returns: Comparative results for 2 sequences at λ=3.0
```

### Large-Scale Analysis (Submit API)
```
1. Submit: Use submit_comprehensive_analysis with input_data "large_dataset.fasta"
   → Returns: {"job_id": "abc123", "status": "submitted"}

2. Monitor: Use get_job_status with job_id "abc123"
   → Returns: {"status": "running", "job_id": "abc123", "job_name": "comprehensive_analysis", "submitted_at": "...", "started_at": "...", "completed_at": null}

3. Logs: Use get_job_log with job_id "abc123" and tail 20
   → Returns: Recent execution logs

4. Results: Use get_job_result with job_id "abc123" (when completed)
   → Returns: The lambda sweep and batch statistics, in every output format
```

### Batch Processing Workflow
```
1. Validate: Use validate_protein_sequence with sequence "MNDTEAI"
   → Confirms sequence is valid

2. Small batch: Use batch_process_small with input_data "small_set.fasta"
   → For <100 sequences, immediate results

3. Large batch: Use submit_batch_processing with input_data "large_set.fasta"
   → For >100 sequences, background processing

4. Monitor: Use get_job_status to track progress
   → Poll `get_job_status` for updates

5. Results: Use get_job_result when completed
   → Comprehensive statistics and analysis
```

## Error Handling

### Common Error Responses
```json
{
  "status": "error",
  "error": "File not found: sequences.fasta"
}
```

### Error Categories
1. **File Errors**: Missing input files, unreadable formats
2. **Validation Errors**: Invalid protein sequences, malformed parameters
3. **Processing Errors**: LinearDesign binary issues, computation failures
4. **Job Errors**: Job not found, cancellation failures

## Performance Guidelines

### Sync API Recommendations
- **Short sequences (<50 aa)**: sub-second results
- **Full-length proteins (200+ aa)**: tens of seconds per sequence
- **Lambda tuning**: <5 lambda values, <10 sequences
- **Codon optimization**: <3 organisms, <20 sequences
- **Batch processing**: <100 sequences

### Submit API Recommendations
- **Extensive lambda sweeps**: >5 values or >10 sequences
- **Multi-organism analysis**: both bundled organisms (human, yeast) or >20 sequences
- **Large batches**: >100 sequences
- **Research pipelines**: Comprehensive analysis

### Processing Estimates
- **Single optimization**: ~0.06s per sequence (7 aa); ~25s for 238 aa
- **Lambda tuning**: ~0.033s per sequence per lambda value (short peptides)
- **Codon optimization**: ~0.04s per sequence per organism (short peptides)
- **Batch analysis**: ~20 sequences/second (7 aa peptides); ~0.14/s on 238 aa proteins

## Installation & Usage

### Environment Setup
```bash
# Prefer mamba over conda
mamba activate ./env  # or: conda activate ./env

# Install the MCP server dependency:
# - pip install -r requirements.txt   # fastmcp
```

### Server Startup
```bash
# Development mode
fastmcp dev inspector src/server.py

# Production mode
python src/server.py

# With MCP inspector (testing)
fastmcp inspect src/server.py
```

### Claude Desktop Integration
Add to Claude Desktop config:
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

### FastMCP CLI Integration
```bash
# Install for Claude Code
fastmcp install claude-code src/server.py

# List tools
fastmcp inspect src/server.py
```

## Development

### Testing
```bash
# Run test suite
python tests/test_mcp.py

# Test specific functionality
mamba run -p ./env python scripts/single_optimization.py --protein MNDTEAI

# Check server startup
timeout 10 mamba run -p ./env python src/server.py
```

### Extending the Server
1. **Add new scripts** to `scripts/` directory
2. **Import functions** in `src/server.py`
3. **Create MCP tools** with `@mcp.tool()` decorator
4. **Add job submission** for long-running tasks
5. **Update documentation**

## Success Criteria ✅

- [x] MCP server created at `src/server.py`
- [x] Job manager implemented for async operations
- [x] Sync tools created for short sequences
- [x] Submit tools created for long-running operations (>30s)
- [x] Job management tools working (status, result, log, cancel, list)
- [x] Error handling returns structured responses
- [x] Server starts without errors
- [x] All tools have clear descriptions for LLM use
- [x] Comprehensive documentation created

## Tool Summary

**Total Tools**: 16
- **Job Management**: 5 tools
- **Synchronous**: 4 tools
- **Submit/Async**: 4 tools
- **Utilities**: 3 tools

**Performance Characteristics**:
- **Fast operations**: short sequences; ~0.06s at 7 aa, ~25s at 238 aa, ~68s at 300 aa
- **Background jobs**: >30 seconds, job tracking
- **Scalable**: Handles single sequences to large datasets
- **Robust**: Comprehensive error handling and logging

The LinearDesign MCP server successfully provides both fast synchronous tools for immediate optimization and powerful asynchronous capabilities for large-scale analysis, making it suitable for both interactive use and research workflows.