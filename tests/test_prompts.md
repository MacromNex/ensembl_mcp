# Ensembl MCP Server Test Prompts

## Tool Discovery Tests

### Prompt 1: List All Tools
"What MCP tools are available from the Ensembl-MCP-Server? Give me a brief description of each."

### Prompt 2: Tool Details
"Explain how to use the lookup_gene tool from Ensembl-MCP-Server, including all parameters."

## Sync Tool Tests

### Prompt 3: Basic Gene Lookup
"Use lookup_gene tool with gene_id='BRCA1' and expand=True"

### Prompt 4: Gene Search
"Use lookup_gene tool to search for genes with search_term='insulin' and species='homo_sapiens'"

### Prompt 5: Sequence Retrieval
"Use retrieve_sequence with region='chr17:43044295-43125364' and format_type='fasta'"

### Prompt 6: Variant Annotation
"Use annotate_variant with variant_id='rs2234693' and consequences=True"

### Prompt 7: Error Handling Test
"Try using lookup_gene with an invalid gene_id='FAKEGENE123'"

### Prompt 8: Batch Analysis (Small)
"Use analyze_batch with gene_list='BRCA1,BRCA2,TP53' and comprehensive=True"

## Submit API Tests

### Prompt 9: Submit Long Task
"Submit a batch analysis job using submit_batch_analysis with gene_list='BRCA1,BRCA2,TP53,EGFR,MYC' and comprehensive=True"

### Prompt 10: Check Job Status
"What's the status of job <job_id>?" (Replace <job_id> with actual job ID from previous submit)

### Prompt 11: Get Job Results
"Get the results of job <job_id>" (Replace <job_id> with completed job ID)

### Prompt 12: View Job Logs
"Show me the last 20 lines of logs for job <job_id>"

### Prompt 13: List All Jobs
"List all submitted jobs with their current status"

### Prompt 14: Cancel Job (if needed)
"Cancel the running job <job_id>"

## Batch Processing Tests

### Prompt 15: File-Based Batch
"Submit batch analysis for the genes in file 'examples/data/example_genes.txt'"

### Prompt 16: Variant Batch Analysis
"Analyze the variants in examples/data/example_variants.txt with consequences enabled"

## End-to-End Scenarios

### Prompt 17: Full Gene Investigation
"I want to study the BRCA1 gene. Please:
1. Look up basic gene information with expand=True
2. Retrieve its genomic sequence in FASTA format
3. Find known variants in this gene region
4. Summarize all findings"

### Prompt 18: Comparative Gene Analysis
"Compare the genes BRCA1, BRCA2, and TP53:
1. Get basic information for all three
2. Analyze them as a batch with comprehensive analysis
3. Summarize the key differences"

### Prompt 19: Variant Impact Study
"Study the clinical impact of variant rs2234693:
1. Get detailed annotation with consequences
2. Look up the gene it affects
3. Retrieve the surrounding genomic sequence
4. Provide a summary of its potential impact"

### Prompt 20: Error Recovery Test
"Submit a batch analysis job for a large gene list. If it fails, show me the error log and suggest what might be wrong."

## Performance and Edge Case Tests

### Prompt 21: Multiple Species
"Look up the gene 'insulin' in species='mus_musculus' and compare with homo_sapiens"

### Prompt 22: Large Region
"Retrieve sequence for a large genomic region: chr1:1-1000000"

### Prompt 23: Multiple Variants
"Annotate multiple variants: rs2234693,rs4773857,rs1801133 with consequences"

### Prompt 24: Job Management
"Show me all completed jobs from the last hour and get results for the most recent one"

### Prompt 25: Comprehensive Workflow
"Design a complete genomics workflow:
1. Submit analysis for genes in examples/data/example_genes.txt
2. While that's running, do quick lookups for FOXP2 and HOX2A
3. Check the batch job status every 30 seconds
4. When complete, analyze the results and create a summary report"

---

## Expected Behavior Notes

### Sync Tools (Prompts 3-8)
- Should execute within 30 seconds
- Return structured JSON results
- Handle errors gracefully with helpful messages
- Show progress indicators for longer operations

### Submit API (Prompts 9-14)
- Return job_id immediately upon submission
- Provide tracking capabilities
- Show detailed logs on request
- Handle job lifecycle properly

### Batch Processing (Prompts 15-16)
- Process multiple inputs efficiently
- Provide progress updates
- Handle file I/O correctly
- Return comprehensive results

### Real-world Scenarios (Prompts 17-25)
- Demonstrate practical usage patterns
- Show tool integration capabilities
- Test error handling in complex workflows
- Validate end-to-end functionality