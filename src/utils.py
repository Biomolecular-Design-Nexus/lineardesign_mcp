#!/usr/bin/env python3
"""
Utility functions for LinearDesign MCP Server.

Provides shared functions for error handling, validation, and data processing.
"""

import os
import shutil
import sys
from pathlib import Path
from typing import Optional, Dict, Any, List, Union


def resolve_lineardesign_chain(mcp_root: Optional[Path] = None) -> Dict[str, Any]:
    """Resolve the real LinearDesign execution chain.

    The optimisation scripts shell out to ``python2 <wrapper>``; the wrapper
    runs ``repo/LinearDesign/bin/LinearDesign_2D``. There is no file called
    ``repo/LinearDesign/LinearDesign`` (the path older code probed for).
    """
    root = Path(mcp_root) if mcp_root else Path(__file__).parent.parent
    repo = root / "repo" / "LinearDesign"
    return {
        "python2": shutil.which("python2") or shutil.which("python2.7"),
        "wrapper": repo / "lineardesign",
        "binary": repo / "bin" / "LinearDesign_2D",
    }


def setup_environment() -> bool:
    """
    Setup environment for LinearDesign MCP server.

    Returns:
        True if setup successful, False otherwise
    """
    try:
        # Get the MCP root directory
        mcp_root = Path(__file__).parent.parent

        # Add scripts to Python path
        scripts_dir = mcp_root / "scripts"
        if scripts_dir.exists():
            sys.path.insert(0, str(scripts_dir))
            sys.path.insert(0, str(scripts_dir / "lib"))

        # Check for the real LinearDesign execution chain
        chain = resolve_lineardesign_chain(mcp_root)
        missing = [name for name in ("python2", "wrapper", "binary") if not chain.get(name)
                   or not Path(chain[name]).exists()]
        if missing:
            print(f"Warning: LinearDesign chain incomplete (missing: {', '.join(missing)}); "
                  f"looked for {chain['wrapper']} and {chain['binary']}")
            return False

        return True

    except Exception as e:
        print(f"Environment setup failed: {e}")
        return False


def validate_input_file(file_path: str, required_extensions: List[str] = None) -> Dict[str, Any]:
    """
    Validate input file exists and has correct format.

    Args:
        file_path: Path to file to validate
        required_extensions: List of allowed file extensions

    Returns:
        Dictionary with validation results
    """
    try:
        path = Path(file_path)

        if not path.exists():
            return {
                "valid": False,
                "error": f"File not found: {file_path}"
            }

        if not path.is_file():
            return {
                "valid": False,
                "error": f"Path is not a file: {file_path}"
            }

        if required_extensions:
            if path.suffix.lower() not in [ext.lower() for ext in required_extensions]:
                return {
                    "valid": False,
                    "error": f"Invalid file extension. Expected: {required_extensions}, got: {path.suffix}"
                }

        # Check if file is readable
        try:
            with open(path, 'r') as f:
                f.read(100)  # Read first 100 chars to test
        except Exception as e:
            return {
                "valid": False,
                "error": f"File not readable: {e}"
            }

        return {
            "valid": True,
            "path": str(path),
            "size_bytes": path.stat().st_size,
            "extension": path.suffix
        }

    except Exception as e:
        return {
            "valid": False,
            "error": f"Validation error: {e}"
        }


def standardize_output_path(output_path: Optional[str], default_name: str = "output") -> str:
    """
    Create standardized output path.

    Args:
        output_path: User-provided output path (optional)
        default_name: Default filename if none provided

    Returns:
        Standardized output path
    """
    if output_path:
        return str(Path(output_path).resolve())

    # Create default output in results directory
    results_dir = Path(__file__).parent.parent / "results"
    results_dir.mkdir(exist_ok=True)

    return str(results_dir / f"{default_name}.json")


def safe_json_loads(json_str: str) -> Dict[str, Any]:
    """
    Safely load JSON string with error handling.

    Args:
        json_str: JSON string to parse

    Returns:
        Parsed dictionary or error dict
    """
    try:
        import json
        return json.loads(json_str)
    except Exception as e:
        return {"error": f"JSON parse error: {e}"}


# NOTE: this module has several helpers with no callers anywhere in the
# repository (verified with
# `for f in validate_input_file standardize_output_path safe_json_loads
#   format_error_response format_success_response load_config
#   estimate_processing_time count_sequences_in_file; do
#   git grep -n "$f" -- src scripts examples; done`):
#   validate_input_file, standardize_output_path, safe_json_loads,
#   format_error_response, format_success_response, load_config,
#   estimate_processing_time, count_sequences_in_file
# (get_config_path is only called by the unused load_config.)
#
# Two consequences worth knowing:
#   * format_error_response would add an `error_type` key, but the live MCP
#     tools return {"status", "error"} -- see README/step6.
#   * estimate_processing_time embeds a hard-coded 30 s sync/submit threshold
#     that no longer matches the measured runtimes (a 300 aa input needs
#     ~68 s) -- see README "Sequence Length Limit".
# Kept rather than deleted, per the LD-007 (src/tools) precedent.
def format_error_response(error: Union[str, Exception], context: str = "") -> Dict[str, Any]:
    """
    Format error response for MCP tools.

    Args:
        error: Error message or exception
        context: Additional context for the error

    Returns:
        Standardized error response
    """
    error_msg = str(error)

    if context:
        error_msg = f"{context}: {error_msg}"

    return {
        "status": "error",
        "error": error_msg,
        "error_type": type(error).__name__ if isinstance(error, Exception) else "string"
    }


def format_success_response(data: Dict[str, Any], message: str = "") -> Dict[str, Any]:
    """
    Format success response for MCP tools.

    Args:
        data: Response data
        message: Optional success message

    Returns:
        Standardized success response
    """
    response = {
        "status": "success",
        **data
    }

    if message:
        response["message"] = message

    return response


def get_config_path(config_name: str) -> Optional[Path]:
    """
    Get path to configuration file.

    Args:
        config_name: Name of configuration file (without extension)

    Returns:
        Path to config file or None if not found
    """
    mcp_root = Path(__file__).parent.parent
    configs_dir = mcp_root / "configs"

    config_file = configs_dir / f"{config_name}.json"

    return config_file if config_file.exists() else None


def load_config(config_name: str) -> Optional[Dict[str, Any]]:
    """
    Load configuration from file.

    Args:
        config_name: Name of configuration file

    Returns:
        Configuration dictionary or None if not found
    """
    config_path = get_config_path(config_name)

    if not config_path:
        return None

    try:
        import json
        with open(config_path) as f:
            return json.load(f)
    except Exception:
        return None


def estimate_processing_time(
    num_sequences: int,
    sequences_per_lambda: int = 1,
    num_organisms: int = 1,
    per_sequence_time: float = 0.05
) -> Dict[str, Any]:
    """
    Estimate processing time for optimization tasks.

    Args:
        num_sequences: Number of sequences to process
        sequences_per_lambda: Number of lambda values to test
        num_organisms: Number of organisms for codon optimization
        per_sequence_time: Base time per sequence in seconds

    Returns:
        Dictionary with time estimates
    """
    total_operations = num_sequences * sequences_per_lambda * num_organisms
    estimated_seconds = total_operations * per_sequence_time

    return {
        "total_operations": total_operations,
        "estimated_seconds": estimated_seconds,
        "estimated_minutes": estimated_seconds / 60,
        "recommended_api": "sync" if estimated_seconds < 30 else "submit",
        "breakdown": {
            "sequences": num_sequences,
            "lambda_values": sequences_per_lambda,
            "organisms": num_organisms,
            "time_per_operation": per_sequence_time
        }
    }


def count_sequences_in_file(file_path: str) -> int:
    """
    Count number of sequences in a FASTA file.

    Args:
        file_path: Path to FASTA file

    Returns:
        Number of sequences
    """
    try:
        count = 0
        with open(file_path, 'r') as f:
            for line in f:
                if line.startswith('>'):
                    count += 1
        return count
    except Exception:
        return 0


def check_lineardesign_binary() -> Dict[str, Any]:
    """
    Check whether the LinearDesign execution chain is available and functional.

    Returns:
        Dictionary with availability, the resolved python2/wrapper/binary
        paths, and whether python2 can import the wrapper's gflags dependency.
    """
    chain = resolve_lineardesign_chain()
    wrapper, binary = chain["wrapper"], chain["binary"]
    resolved = {
        "available": True,
        "functional": False,
        "python2": chain["python2"],
        "wrapper": str(wrapper),
        "binary": str(binary),
        "path": str(binary),
    }

    if not chain["python2"]:
        return {**resolved, "available": False, "error": "python2 interpreter not found on PATH"}
    if not wrapper.exists():
        return {**resolved, "available": False, "error": f"Wrapper not found at {wrapper}"}
    if not binary.exists():
        return {**resolved, "available": False, "error": f"Binary not found at {binary}"}
    if not os.access(binary, os.X_OK):
        return {**resolved, "available": False, "error": "Binary exists but is not executable"}

    import subprocess
    try:
        probe = subprocess.run(
            [chain["python2"], "-c", "import gflags"],
            capture_output=True, text=True, timeout=10,
        )
    except Exception as exc:  # noqa: BLE001 - surface any probe failure
        return {**resolved, "error": f"python2 probe failed: {exc}"}

    if probe.returncode != 0:
        return {**resolved, "error": f"python2 cannot import gflags: {probe.stderr.strip()[:200]}"}

    return {**resolved, "functional": True, "version_info": "python2 wrapper + LinearDesign_2D"}


def get_server_info() -> Dict[str, Any]:
    """
    Get information about the MCP server and its capabilities.

    Returns:
        Dictionary with server information
    """
    mcp_root = Path(__file__).parent.parent

    return {
        "server_name": "LinearDesign",
        "version": "1.0.0",
        "mcp_root": str(mcp_root),
        "scripts_dir": str(mcp_root / "scripts"),
        "configs_dir": str(mcp_root / "configs"),
        "examples_dir": str(mcp_root / "examples" / "data"),
        "binary_status": check_lineardesign_binary(),
        "capabilities": {
            "single_optimization": True,
            "lambda_tuning": True,
            "codon_optimization": True,
            "batch_processing": True,
            "async_jobs": True,
            "multi_organism": True
        }
    }