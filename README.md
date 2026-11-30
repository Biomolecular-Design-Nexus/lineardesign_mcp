# LinearDesign MCP

**Protein-to-mRNA sequence optimization with LinearDesign via Docker**

An MCP (Model Context Protocol) server for LinearDesign, which designs mRNA coding sequences for a protein by jointly optimizing folding stability (MFE) and codon usage (CAI):
- Optimize a single protein sequence into an mRNA sequence with its structure, MFE, and CAI
- Tune the lambda parameter to trade off MFE against CAI
- Optimize for organism-specific codon usage (bundled tables: human, yeast)
- Batch-process FASTA files, synchronously or as background jobs
- Validate protein sequences before optimization

## Quick Start with Docker

### Approach 1: Pull Pre-built Image from GitHub
```bash
docker pull ghcr.io/macromnex/lineardesign_mcp:latest
claude mcp add lineardesign -- docker run -i --rm --user `id -u`:`id -g` -v `pwd`:`pwd` -v /abs/path/LinearDesign:/app/repo/LinearDesign:ro ghcr.io/macromnex/lineardesign_mcp:latest
```

### Approach 2: Build Docker Image Locally
```bash
git clone https://github.com/MacromNex/lineardesign_mcp.git
cd lineardesign_mcp
docker build --build-arg LINEARDESIGN=1 -t lineardesign_mcp:latest .
claude mcp add lineardesign -- docker run -i --rm --user `id -u`:`id -g` -v `pwd`:`pwd` lineardesign_mcp:latest
```

**Note:** Run from your project directory; `` `pwd` `` is mounted so the server can read your inputs and write outputs.
Use absolute paths under that directory for input and output files.

**LinearDesign license:** LinearDesign is free for academic, non-profit and research use, but redistribution is
not permitted without written permission from its authors. The pre-built image therefore does **not** contain
LinearDesign:
- **Pre-built image (Approach 1):** clone and compile LinearDesign yourself
  (`git clone https://github.com/LinearDesignSoftware/LinearDesign && make -C LinearDesign`, Linux x86-64 with g++),
  then mount it with `-v /abs/path/LinearDesign:/app/repo/LinearDesign:ro` (shown above). Without the mount, the
  optimization tools return "LinearDesign directory not found".
- **Local build (Approach 2):** `--build-arg LINEARDESIGN=1` clones and compiles LinearDesign (pinned commit) inside
  your own image. Do not push that image to a public registry.

**Requirements:**
- Docker
- Claude Code installed
- Approach 1: a compiled LinearDesign checkout on the host (Linux x86-64, g++, make)
- Approach 2: Git (to clone the repository); LinearDesign is compiled during the build

**About the Docker Flags:**
- `-i` — Interactive mode for Claude Code
- `--rm` — Automatically remove container after exit
- `` --user `id -u`:`id -g` `` — Runs the container as your current user, so output files are owned by you (not root)
- `-v` — Mounts your project directory so the container can access your data
- `-v /abs/path/LinearDesign:/app/repo/LinearDesign:ro` — (Approach 1) Mounts your own compiled LinearDesign read-only where the server expects it
- `--build-arg LINEARDESIGN=1` — (Approach 2) Clones and compiles LinearDesign into your locally built image

---

## Verify Installation

After adding the MCP server, you can verify it's working:

```bash
# List registered MCP servers
claude mcp list

# You should see 'lineardesign' in the output
```

In Claude Code, you can now use all 16 LinearDesign tools:
- `optimize_single_sequence` — Optimize a single protein sequence to mRNA using LinearDesign
- `optimize_lambda_tuning` — Optimize sequences with lambda parameter tuning for small datasets
- `optimize_codon_usage` — Optimize sequences for organism-specific codon usage
- `batch_process_small` — Process small batches of sequences with comprehensive analysis
- `submit_lambda_optimization` — Submit lambda parameter optimization for background processing
- `submit_codon_optimization` — Submit codon usage optimization for multiple organisms
- `submit_batch_processing` — Submit batch processing for large sequence datasets
- `submit_comprehensive_analysis` — Submit analysis combining lambda tuning and codon optimization
- `validate_protein_sequence` — Validate a protein sequence for LinearDesign compatibility
- `get_supported_organisms` — Get the list of supported organisms for codon usage optimization
- `get_example_data` — Get information about available example datasets
- `get_job_status` — Get the status of a submitted job
- `get_job_result` — Get the results of a completed job
- `get_job_log` — Get log output from a running or completed job
- `cancel_job` — Cancel a running job
- `list_jobs` — List all submitted jobs

---

## Next Steps

- **Detailed documentation**: See [detail.md](detail.md) for comprehensive guides on:
  - Local conda environment setup (alternative to Docker)
  - Full tool reference (sync, submit, job management, utility tools)
  - Workflow examples, supported organisms, and demo data
  - Performance guidelines and error handling
  - Algorithm details, citation, and development notes

---

## Usage Examples

Once registered, you can use the LinearDesign tools directly in Claude Code. Here are some common workflows:

### Example 1: Single Sequence Optimization

```
Can you use optimize_single_sequence to design an mRNA for the protein MNDTEAIKVLQRSTG and report the mRNA sequence, its secondary structure, folding free energy, and CAI?
```

### Example 2: Codon Usage Comparison

```
I have protein sequences in /path/to/proteins.fasta. Can you use optimize_codon_usage to optimize them for yeast, then again for human, and compare the CAI and MFE of the two designs?
```

### Example 3: Background Batch Processing

```
I have a FASTA file with many proteins at /path/to/proteins.fasta. Can you submit it with submit_batch_processing, writing results to /path/to/results/, track it with get_job_status, and summarize the average CAI and MFE from get_job_result?
```

---

## Troubleshooting

**Docker not found?**
```bash
docker --version  # Install Docker if missing
```

**Claude Code not found?**
```bash
# Install Claude Code
npm install -g @anthropic-ai/claude-code
```

**"LinearDesign directory not found"?**
- The pre-built image ships without LinearDesign. Mount your compiled checkout with `-v /abs/path/LinearDesign:/app/repo/LinearDesign:ro` (Approach 1), or build locally with `--build-arg LINEARDESIGN=1` (Approach 2)

**`submit_lambda_optimization` or `submit_codon_optimization` job fails immediately?**
- Known bug: these tools pass arguments the underlying scripts do not accept, so the job exits with an argparse error. Use the sync tools `optimize_lambda_tuning` and `optimize_codon_usage` instead

**"Unsupported organism" for `ecoli` or `mouse`?**
- `get_supported_organisms` lists four organisms, but only the human and yeast codon tables are bundled, so `optimize_codon_usage` accepts only `human` and `yeast`

---

## License

This MCP follows the license of [LinearDesign](https://github.com/LinearDesignSoftware/LinearDesign): free for academic, non-profit, and research use; commercial use requires a license from the lead corresponding author; redistribution of the code, with or without modification, is not permitted without explicit written permission.
