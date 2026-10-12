#!/usr/bin/env python3
"""
LinearDesign MCP Server

Provides Model Context Protocol tools for mRNA optimization using LinearDesign.
Supports both synchronous (fast) and asynchronous (submit) APIs.

Available Tools (16):
- Synchronous: optimize_single_sequence, optimize_lambda_tuning, optimize_codon_usage, batch_process_small
- Asynchronous: submit_lambda_optimization, submit_codon_optimization, submit_batch_processing, submit_comprehensive_analysis
- Job Management: get_job_status, get_job_result, get_job_log, cancel_job, list_jobs
- Utilities: validate_protein_sequence, get_supported_organisms, get_example_data

Author: LinearDesign MCP Team
Version: 1.0.0
"""

from fastmcp import FastMCP
from pathlib import Path
from typing import Optional, List, Union, Dict, Any
import sys
import json
from contextlib import redirect_stdout

# Setup paths
SCRIPT_DIR = Path(__file__).parent.resolve()
MCP_ROOT = SCRIPT_DIR.parent
SCRIPTS_DIR = MCP_ROOT / "scripts"

# Add scripts to Python path
sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(SCRIPTS_DIR))

# Import job manager
from jobs.manager import job_manager

# Import script functions
try:
    from single_optimization import run_single_optimization
    from lambda_optimization import run_lambda_optimization
    from codon_usage_optimization import run_codon_usage_optimization
    from batch_processing import run_batch_processing
except ImportError as e:
    print(f"Warning: Failed to import scripts: {e}", file=sys.stderr)
    print("Make sure scripts are available in the scripts/ directory", file=sys.stderr)

# Create MCP server
mcp = FastMCP("LinearDesign")


def _normalize_sequence_input(value):
    """Accept the documented "path, single sequence or comma-separated list".

    The scripts take either a path/single string or a list of sequences, so a
    comma-separated string is split into a list here (a real path is left
    untouched, commas and all).
    """
    if isinstance(value, str) and "," in value and not Path(value).exists():
        return [item.strip() for item in value.split(",") if item.strip()]
    return value


def _count_batch_sequences(value) -> int:
    """Count the sequences a sync batch would actually process.

    Mirrors scripts/batch_processing._parse_batch_input exactly so the sync
    limit is enforced on the same set the script will read: a list, a FASTA
    file, or a directory of *.fasta/*.fa files. Non-FASTA files (and
    non-FASTA files inside a directory) contribute nothing -- the script's
    parser ignores them and would report "No sequences found" (BUG-CW).
    """
    if isinstance(value, (list, tuple)):
        return len(value)
    path = Path(str(value))
    if path.is_dir():
        fasta_files = sorted(path.glob("*.fasta")) + sorted(path.glob("*.fa"))
        return sum(_count_batch_sequences(fasta) for fasta in fasta_files)
    if path.is_file():
        return sum(
            1 for line in path.read_text().splitlines() if line.strip().startswith(">")
        )
    return 0


def _run_script_quietly(func, **kwargs):
    """Run an in-process script function with its stdout redirected to stderr.

    The scripts print progress for CLI users. When the MCP server imports and
    calls them, that text would otherwise land on the server's stdout, which
    carries the stdio JSON-RPC stream, and the client would fail to parse it.
    (redirect_stdout swaps the global sys.stdout; CPython documents it as
    unsafe in threaded code. Left as-is because it is not reproducible even
    with 24 concurrent calls -- BUG-DE's actual race was the scripts' os.chdir,
    fixed there.)
    """
    with redirect_stdout(sys.stderr):
        return func(**kwargs)

# ==============================================================================
# Job Management Tools (for async operations)
# ==============================================================================

@mcp.tool()
def get_job_status(job_id: str) -> dict:
    """
    Get the status of a submitted job.

    Args:
        job_id: The job ID returned from a submit_* function

    Returns:
        Dictionary with job status, timestamps, and any errors
    """
    return job_manager.get_job_status(job_id)


@mcp.tool()
def get_job_result(job_id: str) -> dict:
    """
    Get the results of a completed job.

    Args:
        job_id: The job ID of a completed job

    Returns:
        Dictionary with the job results or error if not completed
    """
    return job_manager.get_job_result(job_id)


@mcp.tool()
def get_job_log(job_id: str, tail: int = 50) -> dict:
    """
    Get log output from a running or completed job.

    Args:
        job_id: The job ID to get logs for
        tail: Number of lines from end (default: 50, use 0 for all)

    Returns:
        Dictionary with log lines and total line count
    """
    return job_manager.get_job_log(job_id, tail)


@mcp.tool()
def cancel_job(job_id: str) -> dict:
    """
    Cancel a running job.

    Args:
        job_id: The job ID to cancel

    Returns:
        Success or error message
    """
    return job_manager.cancel_job(job_id)


@mcp.tool()
def list_jobs(status: Optional[str] = None) -> dict:
    """
    List all submitted jobs.

    Args:
        status: Filter by status (pending, running, completed, failed, cancelled)

    Returns:
        List of jobs with their status
    """
    return job_manager.list_jobs(status)


# ==============================================================================
# Synchronous Tools (for fast operations < 10 seconds)
# ==============================================================================

@mcp.tool()
def optimize_single_sequence(
    input_data: str,
    protein: Optional[str] = None,
    output_file: Optional[str] = None,
    verbose: bool = False
) -> dict:
    """
    Optimize a single protein sequence to mRNA using LinearDesign.

    Fast operation for short sequences (~0.06s for a 7 aa peptide); the
    runtime grows steeply with sequence length.

    Args:
        input_data: Protein sequence string or path to file containing sequence
        protein: Direct protein sequence string (alternative to input_data)
        output_file: Optional path to save results
        verbose: Print detailed optimization information

    Returns:
        Dictionary with optimization results including mRNA sequence, MFE, and CAI

    Example:
        optimize_single_sequence(input_data="MNDTEAI", verbose=True)
        → Returns: {"status": "success", "result": {"mrna_sequence":
          "AUGAACGAUACGGAGGCGAUC", "folding_free_energy": -1.1, "cai": 0.695}, ...}
    """
    try:
        # Use provided protein sequence or input_data
        sequence_input = protein if protein else input_data

        result = _run_script_quietly(run_single_optimization,
            input_data=sequence_input,
            output_file=output_file,
            verbose=verbose
        )

        return {"status": "success", **result}

    except FileNotFoundError as e:
        return {"status": "error", "error": f"File not found: {e}"}
    except ValueError as e:
        return {"status": "error", "error": f"Invalid input: {e}"}
    except Exception as e:
        return {"status": "error", "error": f"Optimization failed: {e}"}


@mcp.tool()
def optimize_lambda_tuning(
    input_data: str,
    sequences: Optional[str] = None,
    lambda_value: float = 0.0,
    lambda_range: Optional[List[float]] = None,
    output_file: Optional[str] = None,
    verbose: bool = False
) -> dict:
    """
    Optimize sequences with lambda parameter tuning for small datasets.

    Fast operation for single lambda values (~0.033s per sequence per lambda
    on short peptides).
    For large lambda ranges or many sequences, use submit_lambda_optimization.

    Args:
        input_data: FASTA file path or comma-separated sequences
        sequences: Direct comma-separated protein sequences
        lambda_value: Single lambda value (0.0 = default algorithm)
        lambda_range: List of lambda values to test [start, stop, step]
        output_file: Optional path to save results
        verbose: Print detailed optimization information

    Returns:
        Dictionary with optimization results for each lambda value

    Example:
        optimize_lambda_tuning(input_data="MNDTEAI,MLDQVNKLKYPEVSLT", lambda_value=3.0)
        → Returns comparative results showing MFE vs CAI trade-offs
    """
    try:
        if lambda_range is not None and len(lambda_range) != 3:
            return {
                "status": "error",
                "error": "lambda_range must be [start, stop, step] (exactly 3 values)",
            }
        # Use provided sequences or input_data
        sequence_input = sequences.split(",") if sequences else _normalize_sequence_input(input_data)

        result = _run_script_quietly(run_lambda_optimization,
            input_data=sequence_input,
            lambda_value=lambda_value,
            lambda_range=lambda_range,
            output_file=output_file,
            verbose=verbose
        )

        return {"status": "success", **result}

    except FileNotFoundError as e:
        return {"status": "error", "error": f"File not found: {e}"}
    except ValueError as e:
        return {"status": "error", "error": f"Invalid input: {e}"}
    except Exception as e:
        return {"status": "error", "error": f"Lambda optimization failed: {e}"}


@mcp.tool()
def optimize_codon_usage(
    input_data: str,
    protein: Optional[str] = None,
    organism: str = "human",
    codon_table: Optional[str] = None,
    compare_organisms: bool = False,
    output_file: Optional[str] = None,
    verbose: bool = False
) -> dict:
    """
    Optimize sequences for organism-specific codon usage.

    Fast operation for single organisms (~0.04s per sequence per organism on
    short peptides).
    For multi-organism comparisons, use submit_codon_optimization for better performance.

    Args:
        input_data: Protein sequence string, FASTA file path, or sequence list
        protein: Direct protein sequence string (alternative to input_data)
        organism: Target organism with a bundled table ("human" or "yeast");
                  other hosts need a custom codon_table
        codon_table: Optional path to custom codon usage table CSV
        compare_organisms: Compare optimization across multiple organisms
        output_file: Optional path to save results
        verbose: Print detailed optimization information

    Returns:
        Dictionary with organism-specific optimization results

    Example:
        optimize_codon_usage(input_data="MNDTEAI", organism="yeast", verbose=True)
        → Returns yeast-optimized mRNA with organism-specific CAI
    """
    try:
        # Use provided protein sequence or input_data
        sequence_input = protein if protein else _normalize_sequence_input(input_data)

        result = _run_script_quietly(run_codon_usage_optimization,
            input_data=sequence_input,
            organism=organism,
            codon_table=codon_table,
            compare_organisms=compare_organisms,
            output_file=output_file,
            verbose=verbose
        )

        return {"status": "success", **result}

    except FileNotFoundError as e:
        return {"status": "error", "error": f"File not found: {e}"}
    except ValueError as e:
        return {"status": "error", "error": f"Invalid input: {e}"}
    except Exception as e:
        return {"status": "error", "error": f"Codon optimization failed: {e}"}


@mcp.tool()
def batch_process_small(
    input_data: str,
    lambda_value: float = 0.0,
    output_format: str = "json",
    batch_size: int = 50,
    output_file: Optional[str] = None,
    verbose: bool = False
) -> dict:
    """
    Process small batches of sequences with comprehensive analysis.

    Fast operation suitable for small datasets (~21 sequences/second).
    For large datasets (>100 sequences), use submit_batch_processing.

    Args:
        input_data: FASTA file path, directory, or list of sequences
        lambda_value: Lambda parameter for optimization
        output_format: Output format ("json", "csv", "text")
        batch_size: Sequences per internal chunk (safety limit: 100). The sync
            tool also rejects inputs with more than 100 sequences — use
            submit_batch_processing for larger sets.
        output_file: Optional path to save results
        verbose: Print detailed progress information

    Returns:
        Dictionary with detailed results and summary statistics

    Example:
        batch_process_small("examples/data/small_proteins.fasta", output_format="csv")
        → Returns comprehensive analysis with statistics
    """
    try:
        # Limit batch size for sync operation
        if batch_size > 100:
            return {
                "status": "error",
                "error": "Batch size too large for sync operation. Use submit_batch_processing for >100 sequences."
            }

        # Enforce the documented input limit (previously only batch_size was
        # checked, so a 150-sequence call ran synchronously).
        sequence_count = _count_batch_sequences(_normalize_sequence_input(input_data))
        if sequence_count > 100:
            return {
                "status": "error",
                "error": (f"{sequence_count} sequences is too many for the sync tool "
                          "(limit: 100). Use submit_batch_processing for larger sets.")
            }

        result = _run_script_quietly(run_batch_processing,
            input_data=_normalize_sequence_input(input_data),
            lambda_value=lambda_value,
            format=output_format,
            batch_size=batch_size,
            output_file=output_file,
            verbose=verbose
        )

        return {"status": "success", **result}

    except FileNotFoundError as e:
        return {"status": "error", "error": f"File not found: {e}"}
    except ValueError as e:
        return {"status": "error", "error": f"Invalid input: {e}"}
    except Exception as e:
        return {"status": "error", "error": f"Batch processing failed: {e}"}


# ==============================================================================
# Submit Tools (for long-running operations or large datasets)
# ==============================================================================

@mcp.tool()
def submit_lambda_optimization(
    input_data: str,
    lambda_range: List[float],
    sequences: Optional[str] = None,
    output_dir: Optional[str] = None,
    job_name: Optional[str] = None
) -> dict:
    """
    Submit lambda parameter optimization for background processing.

    Suitable for extensive lambda ranges or many sequences. Use this when:
    - Testing >5 lambda values
    - Processing >10 sequences
    - Doing comprehensive parameter sweeps

    Args:
        input_data: FASTA file path or comma-separated sequences
        lambda_range: Sweep parameters [start, stop, step]
        sequences: Direct comma-separated protein sequences (alternative to input_data)
        output_dir: Directory to save outputs (a unique directory per job; a directory already claimed by a live job is refused)
        job_name: Optional name for the job (for easier tracking)

    Returns:
        Dictionary with job_id for tracking. Use:
        - get_job_status(job_id) to check progress
        - get_job_result(job_id) to get results when completed
        - get_job_log(job_id) to see execution logs

    Example:
        submit_lambda_optimization("sequences.fasta", lambda_range=[0, 5, 0.5])
        → Returns: {"job_id": "abc123", "status": "submitted"}
    """
    script_path = str(SCRIPTS_DIR / "lambda_optimization.py")

    # lambda_range is [start, stop, step]: the CLI is argparse nargs=3 and the
    # script unpacks exactly three values, so an arbitrary list is not
    # supported. Reject it clearly instead of submitting a job that dies with
    # "unrecognized arguments" (BUG-CV).
    if not isinstance(lambda_range, (list, tuple)) or len(lambda_range) != 3:
        return {
            "status": "error",
            "error": "lambda_range must be [start, stop, step] (exactly 3 values)",
        }
    start, stop, step = lambda_range
    lambda_str = f"{start},{stop},{step}"

    args = {
        "input" if not sequences else "sequences": sequences or input_data,
        "lambda_range": lambda_str,
        "output_dir": output_dir,
        "verbose": True
    }

    return job_manager.submit_job(
        script_path=script_path,
        args=args,
        job_name=job_name or f"lambda_opt_{len(lambda_range)}_values"
    )


@mcp.tool()
def submit_codon_optimization(
    input_data: str,
    organisms: List[str],
    protein: Optional[str] = None,
    output_dir: Optional[str] = None,
    job_name: Optional[str] = None
) -> dict:
    """
    Submit codon usage optimization for multiple organisms.

    Suitable for multi-organism comparisons or large sequence sets. Use this when:
    - Comparing the bundled organisms (human, yeast) over many sequences
    - Processing >20 sequences
    - Doing comprehensive organism analysis

    Args:
        input_data: FASTA file path, protein sequence, or sequence list
        organisms: Organisms with a bundled codon table (["human", "yeast"])
        protein: Direct protein sequence string (alternative to input_data)
        output_dir: Directory to save outputs (a unique directory per job; a directory already claimed by a live job is refused)
        job_name: Optional name for the job

    Returns:
        Dictionary with job_id for tracking the optimization job

    Example:
        submit_codon_optimization("proteins.fasta", organisms=["human", "yeast"])
        → Compares optimization across both bundled organisms
    """
    script_path = str(SCRIPTS_DIR / "codon_usage_optimization.py")

    # A bare string would be joined character by character ("human" ->
    # "h,u,m,a,n"), so require the documented list of names (BUG-DI).
    if not isinstance(organisms, (list, tuple)) or not organisms:
        return {
            "status": "error",
            "error": "organisms must be a non-empty list of organism names",
        }

    args = {
        "input" if not protein else "protein": protein or input_data,
        "organisms": ",".join(organisms),
        "output_dir": output_dir,
        "verbose": True
    }

    return job_manager.submit_job(
        script_path=script_path,
        args=args,
        job_name=job_name or f"codon_opt_{len(organisms)}_organisms"
    )


@mcp.tool()
def submit_batch_processing(
    input_data: str,
    lambda_value: float = 0.0,
    output_format: str = "json",
    output_dir: Optional[str] = None,
    job_name: Optional[str] = None
) -> dict:
    """
    Submit batch processing for large sequence datasets.

    Suitable for high-throughput analysis. Use this when:
    - Processing >100 sequences
    - Generating comprehensive reports
    - Doing statistical analysis on large datasets

    Args:
        input_data: FASTA file path or directory containing sequence files
        lambda_value: Lambda parameter for optimization
        output_format: Output format ("json", "csv", "text", or "all")
        output_dir: Directory to save outputs (a unique directory per job; a directory already claimed by a live job is refused)
        job_name: Optional name for the job

    Returns:
        Dictionary with job_id for tracking the batch job

    Example:
        submit_batch_processing("large_dataset.fasta", output_format="all")
        → Processes all sequences with comprehensive output formats
    """
    script_path = str(SCRIPTS_DIR / "batch_processing.py")

    args = {
        "input": input_data,
        "lambda": lambda_value,
        "format": output_format,
        "output_dir": output_dir,
        "verbose": True
    }

    return job_manager.submit_job(
        script_path=script_path,
        args=args,
        job_name=job_name or f"batch_processing"
    )


@mcp.tool()
def submit_comprehensive_analysis(
    input_data: str,
    lambda_range: List[float] = [0, 5, 1],
    output_dir: Optional[str] = None,
    job_name: Optional[str] = None
) -> dict:
    """
    Submit a comprehensive batch analysis: a lambda sweep over the batch
    pipeline, saving every output format with summary statistics.

    This meta-tool runs:
    1. Lambda parameter sweeps over the batch pipeline
    2. Batch processing with statistics, saving csv + json + text

    Organism/codon comparison is NOT part of this job -- use
    submit_codon_optimization for that.

    Args:
        input_data: FASTA file path containing sequences to analyze
        lambda_range: Lambda values to sweep [start, stop, step]
        output_dir: Directory to save all outputs (a unique directory per job; a directory already claimed by a live job is refused)
        job_name: Optional name for the comprehensive job

    Returns:
        Dictionary with job_id for tracking the comprehensive analysis
    """
    script_path = str(SCRIPTS_DIR / "batch_processing.py")

    # Same [start, stop, step] contract as submit_lambda_optimization: the CLI
    # is argparse nargs=3, so a longer list would die with "unrecognized
    # arguments" (BUG-DI).
    if not isinstance(lambda_range, (list, tuple)) or len(lambda_range) != 3:
        return {
            "status": "error",
            "error": "lambda_range must be [start, stop, step] (exactly 3 values)",
        }

    # Build comprehensive args (batch pipeline: lambda sweep + all formats).
    lambda_str = ",".join(map(str, lambda_range))

    args = {
        "input": input_data,
        "lambda_range": lambda_str,
        "format": "all",
        "comprehensive": True,
        "output_dir": output_dir,
        "verbose": True
    }

    return job_manager.submit_job(
        script_path=script_path,
        args=args,
        job_name=job_name or "comprehensive_analysis"
    )


# ==============================================================================
# Utility Tools
# ==============================================================================

@mcp.tool()
def validate_protein_sequence(sequence: str) -> dict:
    """
    Validate a protein sequence for LinearDesign compatibility.

    Args:
        sequence: Protein sequence string to validate

    Returns:
        Dictionary with validation results and any issues found
    """
    try:
        # Import the validation helper from the shared library package.
        # The package-qualified import is required: a bare `from utils import`
        # would resolve to src/utils.py, which shadows scripts/lib/utils.py.
        from lib.utils import validate_protein_sequence as validate_seq

        # scripts/lib/utils.validate_protein_sequence returns a bool.
        is_valid = validate_seq(sequence)
        issues = [] if is_valid else [
            "Sequence contains characters outside the valid amino-acid alphabet "
            "(ACDEFGHIKLMNPQRSTVWY*)"
        ]

        return {
            "status": "success",
            "valid": is_valid,
            "sequence": sequence,
            "length": len(sequence),
            "issues": issues
        }

    except Exception as e:
        return {"status": "error", "error": f"Validation failed: {e}"}


@mcp.tool()
def get_supported_organisms() -> dict:
    """
    Get list of supported organisms for codon usage optimization.

    Returns:
        Dictionary with available organisms and their descriptions
    """
    try:
        # Check for available codon tables
        codon_tables_dir = MCP_ROOT / "examples" / "data"
        available_tables = []

        if codon_tables_dir.exists():
            for table_file in codon_tables_dir.glob("codon_usage_freq_table_*.csv"):
                organism = table_file.stem.replace("codon_usage_freq_table_", "")
                available_tables.append(organism)

        # Standard organisms
        organisms = {
            "human": "Homo sapiens (human)",
            "yeast": "Saccharomyces cerevisiae (baker's yeast)",
            "ecoli": "Escherichia coli",
            "mouse": "Mus musculus (house mouse)"
        }

        # Add any additional organisms from codon tables
        for table in available_tables:
            if table not in organisms:
                organisms[table] = f"Custom organism: {table}"

        return {
            "status": "success",
            "supported_organisms": organisms,
            "total": len(organisms),
            "available_tables": available_tables
        }

    except Exception as e:
        return {"status": "error", "error": f"Failed to get organisms: {e}"}


@mcp.tool()
def get_example_data() -> dict:
    """
    Get information about available example datasets for testing.

    Returns:
        Dictionary with example files and their descriptions
    """
    try:
        examples_dir = MCP_ROOT / "examples" / "data"
        examples = {}

        if examples_dir.exists():
            for example_file in examples_dir.iterdir():
                if example_file.suffix in ['.fasta', '.txt', '.csv']:
                    examples[str(example_file.name)] = {
                        "path": str(example_file),
                        "size_bytes": example_file.stat().st_size,
                        "type": example_file.suffix[1:],
                        "description": f"Example {example_file.suffix[1:].upper()} file"
                    }

        return {
            "status": "success",
            "example_files": examples,
            "examples_directory": str(examples_dir),
            "total_files": len(examples)
        }

    except Exception as e:
        return {"status": "error", "error": f"Failed to get examples: {e}"}


# ==============================================================================
# Entry Point
# ==============================================================================

if __name__ == "__main__":
    print("🧬 Starting LinearDesign MCP Server...", file=sys.stderr)
    print(f"📁 Scripts directory: {SCRIPTS_DIR}", file=sys.stderr)
    # Count the tools that were registered (FastMCP 4.x exposes list_tools()).
    tool_count = "unknown"
    try:
        import asyncio
        tool_count = len(asyncio.run(mcp.list_tools()))
    except Exception as exc:  # noqa: BLE001 - keep the banner non-fatal
        print(f" Warning: could not count tools: {exc}", file=sys.stderr)

    print(f"📋 Available tools: {tool_count}", file=sys.stderr)
    mcp.run()