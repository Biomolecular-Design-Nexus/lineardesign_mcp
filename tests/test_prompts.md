# LinearDesign MCP Integration Test Prompts

This file contains test prompts for validating the LinearDesign MCP server with Claude Code and Gemini CLI.

## Tool Discovery Tests

### Prompt 1: List All Tools
```
What LinearDesign tools are available? Give me a brief description of each.
```

### Prompt 2: Tool Details
```
Explain how to use the optimize_single_sequence tool, including all parameters.
```

### Prompt 3: Get Example Data
```
What example datasets are available for testing? Use the get_example_data tool.
```

### Prompt 4: Get Supported Organisms
```
What organisms are supported for codon optimization? Use the get_supported_organisms tool.
```

## Sync Tool Tests

### Prompt 5: Basic Single Sequence Optimization
```
Use optimize_single_sequence with input_data="MNDTEAI" and verbose=true
```

### Prompt 6: Single Sequence from File
```
Optimize the protein sequence in examples/data/single_protein.txt using optimize_single_sequence
```

### Prompt 7: Lambda Tuning
```
Use optimize_lambda_tuning with input_data="MNDTEAI,MLDQVNKLKYPEVSLT" and lambda_value=3.0
```

### Prompt 8: Lambda Range Testing
```
Run optimize_lambda_tuning on examples/data/small_proteins.fasta with lambda_range=[0, 2, 0.5]
```

### Prompt 9: Codon Usage Optimization
```
Use optimize_codon_usage with input_data="MNDTEAI" for organism="yeast" with verbose=true
```

### Prompt 10: Codon Optimization from File
```
Optimize examples/data/single_protein.txt for human codon usage with compare_organisms=true
```

### Prompt 11: Small Batch Processing
```
Process examples/data/small_proteins.fasta using batch_process_small with output_format="json"
```

### Prompt 12: Validation Test
```
Validate the protein sequence "MNDTEAI" using validate_protein_sequence
```

### Prompt 13: Error Handling - Invalid File
```
Try running optimize_single_sequence with input_data="/nonexistent/file.txt"
```

### Prompt 14: Error Handling - Invalid Sequence
```
Try validating an invalid protein sequence "XYZABC123" using validate_protein_sequence
```

## Submit API Tests

### Prompt 15: Submit Lambda Optimization
```
Submit a lambda optimization job for examples/data/small_proteins.fasta with lambda_range=[0, 5, 1] using submit_lambda_optimization
```

### Prompt 16: Check Job Status
```
Check the status of job <job_id> (replace with actual job ID from previous step)
```

### Prompt 17: Submit Codon Optimization
```
Submit a codon optimization job for examples/data/small_proteins.fasta comparing organisms=["human", "yeast"] using submit_codon_optimization
```

### Prompt 18: Submit Batch Processing
```
Submit a batch processing job for examples/data/test_sequences.fasta with output_format="all" using submit_batch_processing
```

### Prompt 19: Submit Comprehensive Analysis
```
Submit a comprehensive analysis for examples/data/small_proteins.fasta with lambda_range=[0, 3, 1] using submit_comprehensive_analysis
```

### Prompt 20: List All Jobs
```
List all submitted jobs using list_jobs
```

### Prompt 21: List Jobs by Status
```
List only completed jobs using list_jobs with status="completed"
```

### Prompt 22: Get Job Results
```
Get the results of completed job <job_id> using get_job_result
```

### Prompt 23: View Job Logs
```
Show the last 20 lines of logs for job <job_id> using get_job_log with tail=20
```

### Prompt 24: Cancel Job (if applicable)
```
Cancel the running job <job_id> using cancel_job
```

## Batch Processing Tests

### Prompt 25: Batch Submit Multiple Files
```
Process these files in batch: examples/data/single_protein.txt, examples/data/small_proteins.fasta using appropriate submit tools
```

### Prompt 26: Check Batch Status
```
Check the status of all running batch jobs
```

### Prompt 27: Get Batch Results
```
Get all results from completed batch jobs
```

## Real-World Scenarios

### Scenario 1: End-to-End Single Protein Analysis
```
I have a protein sequence "MLDQVNKLKYPEVSLT".
First, validate it for compatibility, then optimize it for human codon usage,
and finally analyze it with lambda tuning to find the best MFE vs CAI trade-off.
```

### Scenario 2: Comparative Organism Analysis
```
Take the sequences from examples/data/small_proteins.fasta and compare how they optimize
for human vs yeast codon usage. Show me which organism gives the best CAI for each sequence.
(Other hosts need a custom codon table via `--codon-table`.)
```

### Scenario 3: Parameter Optimization Workflow
```
For the sequence "MNDTEAI", find the optimal lambda parameter by testing values from 0 to 5 in steps of 0.5.
Show me how MFE and CAI change with different lambda values.
```

### Scenario 4: Large Dataset Processing
```
Process all sequences in examples/data/test_sequences.fasta with comprehensive analysis including:
1. Optimization for multiple organisms
2. Lambda parameter sweeping
3. Batch statistics and summary
Use the submit API since this might take a while.
```

### Scenario 5: Iterative Optimization
```
Start with the sequence "MNDTEAI":
1. First optimize with default parameters
2. Then optimize for yeast with lambda=2.0
3. Compare the results and explain the differences
4. Recommend the best approach for mRNA vaccine development
```

### Scenario 6: Error Recovery and Debugging
```
Submit a comprehensive analysis for examples/data/small_proteins.fasta.
If any job fails, show me the error log and suggest what might be wrong.
Then resubmit with corrected parameters.
```

### Scenario 7: Long-Running with Progress Tracking
```
Submit a batch processing job for examples/data/test_sequences.fasta with comprehensive output.
Check the progress every 30 seconds until it completes, then show me:
1. The final results
2. Processing statistics
3. Which sequences had the best optimization metrics
```

## Performance Tests

### Prompt 28: Sync Tool Speed Test
```
Measure how long it takes to optimize 5 sequences using optimize_single_sequence vs batch_process_small
```

### Prompt 29: Large Batch Threshold Test
```
Try to process a batch of 150 sequences with batch_process_small (should fail and suggest submit API)
```

### Prompt 30: Job Queue Management
```
Submit 3 different jobs simultaneously and monitor how they're queued and processed
```

## Edge Cases and Stress Tests

### Prompt 31: Empty Input Test
```
Test what happens with empty input: optimize_single_sequence with input_data=""
```

### Prompt 32: Very Long Sequence Test
```
Test with a very long protein sequence (500+ amino acids)
```

### Prompt 33: Special Characters Test
```
Test validation with protein sequence containing special characters: "M-N*D#T@E!A^I"
```

### Prompt 34: Memory Test
```
Submit multiple large jobs to test memory management and job queue handling
```

### Prompt 35: Concurrent Access Test
```
Test multiple simultaneous tool calls to ensure thread safety
```

## Integration Tests

### Prompt 36: Tool Chaining Test
```
Chain multiple tools: get_example_data → validate_protein_sequence → optimize_single_sequence → get_job_result
```

### Prompt 37: File I/O Test
```
Test all file input/output formats and ensure paths resolve correctly
```

### Prompt 38: Environment Test
```
Verify that all required scripts and dependencies are accessible from the MCP server
```

## Expected Behaviors

### Sync Tools Should:
- Execute within seconds for short sequences (<~240 aa); a 300 aa input takes ~68s (see README "Sequence Length Limit")
- Return structured JSON results
- Handle file paths correctly (both absolute and relative)
- Provide clear error messages for invalid inputs
- Validate input parameters before processing

### Submit API Should:
- Return job_id immediately upon submission
- Allow status tracking via get_job_status
- Provide comprehensive logs via get_job_log
- Support job cancellation
- Handle concurrent job execution
- Persist job data across server restarts

### Error Handling Should:
- Return structured error responses
- Provide helpful error messages
- Suggest corrections for common mistakes
- Never crash the server
- Log errors for debugging

### File Operations Should:
- Support both absolute and relative paths
- Handle missing files gracefully
- Create output directories as needed
- Support FASTA and plain-text input (CSV is an *output* format, not an input one)
- Write outputs with normal process permissions (no attempt to copy source modes)

## Test Execution Notes

1. **Run tests in order** - Some tests depend on previous results
2. **Replace `<job_id>`** with actual job IDs from previous submissions
3. **Wait for jobs to complete** before checking results
4. **Save interesting results** for documentation
5. **Note any issues** for the bug fixing phase
6. **Time long operations** to verify async/sync boundaries
7. **Test with different file sizes** to validate performance assumptions
8. **Verify cleanup** - check that temporary files are properly managed

## Success Criteria

- [ ] All sync tools execute successfully
- [ ] Submit API workflow completes end-to-end
- [ ] Job management functions work correctly
- [ ] Error handling returns helpful messages
- [ ] File operations handle all supported formats
- [ ] Performance meets expectations (short peptides in seconds; runtime grows with length -- see README "Sequence Length Limit")
- [ ] No server crashes or hangs
- [ ] Resource usage stays within reasonable bounds
- [ ] Concurrent operations work correctly
- [ ] Documentation matches actual behavior