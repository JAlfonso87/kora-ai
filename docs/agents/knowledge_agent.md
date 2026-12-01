# Knowledge Agent

## 1. Overview

The Knowledge Agent is a specialized component of the Kora AI multi-agent architecture responsible for handling nutritional knowledge queries through Retrieval-Augmented Generation (RAG).

Its purpose is to retrieve relevant documentary information, evaluate its sufficiency, and generate grounded responses based on the available knowledge base.

## 2. Responsibilities

The Knowledge Agent is responsible for:

- Receiving and interpreting knowledge queries.
- Retrieving documentary information through the RAG Tool.
- Evaluating the sufficiency of retrieved evidence.
- Generating responses based on documentary information.
- Returning structured results and source metadata.
- Handling missing or insufficient information.
- Reporting execution errors.

The agent does not modify nutritional context, execute business rules, perform Bayesian reasoning, process images, or directly access the vector database.

## 3. Module Structure

```text
svc-agent/
├── app/
│   └── ai_module/
│       └── agents/
│           └── knowledge/
│               ├── __init__.py
│               ├── knowledge_agent.py
│               ├── models.py
│               ├── preloader.py
│               └── prompt.py
└── tests/
    └── test_knowledge_agent.py
```

| File | Responsibility |
|---|---|
| `knowledge_agent.py` | Agent execution and control flow. |
| `models.py` | Structured response and evidence validation models. |
| `preloader.py` | LLM configuration and processing chains. |
| `prompt.py` | Specialized prompts and documentary restrictions. |
| `test_knowledge_agent.py` | Functional and integration tests. |

## 4. Component Architecture

The Knowledge Agent reuses the existing RAG infrastructure.

```text
Knowledge Agent
    ↓
Tool Handler
    ↓
RAG Tool
    ↓
Embedding Generator
    ↓
Search Document
    ↓
pgvector
```

The agent delegates embedding generation and vector searches to the RAG Tool instead of implementing retrieval logic directly.

## 5. Execution Flow

```text
Knowledge Query
    ↓
Query Normalization and Validation
    ↓
Mandatory RAG Tool Invocation
    ↓
Documentary Retrieval
    ↓
Retrieved Results Available?
    ├── No → no_information
    └── Yes
          ↓
      Evidence Validation
          ↓
      Evidence Sufficient?
          ├── No → no_information
          └── Yes
                ↓
            Answer Generation
                ↓
            Response Validation
                ↓
            Structured Result
```

Execution failures are represented through the `error` status.

## 6. Input Contract

The Knowledge Agent receives a knowledge query represented as a string.

```python
agent.generate_response(
    query="What is dietary fiber?"
)
```

Queries are normalized using `strip()` before processing.

Empty and whitespace-only queries are rejected before LLM invocation.

## 7. Output Contract

The agent returns a `KnowledgeAgentResult` Pydantic model.

| Field | Type | Description |
|---|---|---|
| `status` | `str` | Execution status. |
| `query` | `str` | Normalized original query. |
| `answer` | `str or None` | Generated response, when available. |
| `sources` | `list[dict]` | Retrieved documentary source metadata. |

### 7.1. Response Status

| Status | Description |
|---|---|
| `success` | Evidence was considered sufficient and a response was generated. |
| `no_information` | No relevant information was retrieved or the evidence was insufficient. |
| `error` | The query or execution process could not be completed correctly. |

### 7.2. Successful Response

Illustrative response:

```json
{
  "status": "success",
  "query": "¿Qué alimentos incluye una alimentación saludable?",
  "answer": "Una alimentación saludable incluye frutas, verduras, cereales integrales, legumbres y fuentes de proteína.",
  "sources": [
    {
      "document_id": 1,
      "document_name": "Alimentación Saludable",
      "source": "Alimentación Saludable.txt",
      "chunk_number": 1
    }
  ]
}
```

### 7.3. Missing Information Response

```json
{
  "status": "no_information",
  "query": "¿Cuál es la estructura molecular de la vitamina B12?",
  "answer": null,
  "sources": []
}
```

## 8. RAG Integration

The Knowledge Agent uses the existing `rag_query` tool through the application tool handler.

The RAG Tool performs the following operations:

1. Validates the retrieval query.
2. Generates its vector representation.
3. Searches the vector database.
4. Filters results according to the similarity threshold.
5. Returns document fragments and source metadata.

The existing retrieval configuration uses:

| Parameter | Default Value |
|---|---:|
| Result limit | 5 |
| Minimum similarity | 0.60 |

RAG invocation is mandatory for every valid query received by the Knowledge Agent.

```python
self.provider.bind_tools(
    tools_rag,
    tool_choice="rag_query",
)
```

If the LLM does not request the RAG Tool, the agent returns an `error` result instead of generating an unsupported response.

## 9. LLM Processing Chains

The `KnowledgeModelPreloader` configures three independent processing chains.

### 9.1. Query Interpretation Chain

Responsible for interpreting the original query and requesting the RAG Tool.

This chain only exposes `rag_query`.

### 9.2. Evidence Validation Chain

Responsible for evaluating whether retrieved fragments contain sufficient documentary information to answer the original query.

The evaluation uses the `KnowledgeEvidenceValidation` model.

| Field | Type | Description |
|---|---|---|
| `is_sufficient` | `bool` | Indicates whether the evidence is sufficient. |
| `reason` | `str` | Explains the evidence assessment. |

The existence of retrieved fragments does not automatically indicate that the available evidence is sufficient.

### 9.3. Answer Generation Chain

Responsible for generating a response using the validated documentary evidence.

This chain does not expose additional application tools.

The generated response must be non-empty and must not contain unsupported information.

If the generation chain returns `INSUFFICIENT_EVIDENCE`, the agent returns `no_information`.

## 10. Missing Information Handling

The Knowledge Agent implements multiple controls to reduce unsupported responses:

- Mandatory RAG execution.
- Detection of empty retrieval results.
- Documentary evidence sufficiency assessment.
- Restrictions against supplementing documentary evidence with internal LLM knowledge.
- Independent answer generation.
- Validation of the generated response.
- Explicit execution error handling.

These controls prevent unsupported responses in the evaluated scenarios but do not guarantee the complete elimination of hallucinations.

## 11. LLM Configuration

The Knowledge Agent uses the Groq provider through `ChatGroq`.

The provider reads its credentials and model identifier from the environment configuration.

| Parameter | Configured Value |
|---|---|
| API key | `LLM_API_KEY` |
| Model | `LLM_MODEL` |
| Temperature | `0.0` |
| Maximum output tokens | `512` |

The output token limit was introduced after identifying a Groq rate limit error during functional testing.

The configured limit reduces the maximum requested output per invocation but does not eliminate cumulative provider rate limits.

## 12. Logging and Error Handling

The Knowledge Agent uses Python's standard `logging` module to record:

- Missing RAG Tool invocations.
- Exceptions occurring during agent execution.

Execution exceptions are handled through structured `error` responses.

Diagnostic logging supports the identification of retrieval failures, provider errors, and response processing problems.

## 13. Testing Environment

Functional validation was performed using:

- The `svc-agent` Python virtual environment.
- Groq as the LLM provider.
- PostgreSQL with pgvector.
- The existing ingestion microservice.
- Python's standard `unittest` and `unittest.mock` modules.

The existing `Alimentación Saludable.txt` document was processed through the ingestion pipeline.

The following records were verified in the vector database:

| Resource | Records |
|---|---:|
| Documents | 1 |
| Chunks | 2 |
| Embeddings | 2 |

## 14. Functional Testing

Six functional scenarios were implemented in `tests/test_knowledge_agent.py`.

| ID | Scenario | Expected Status | Result |
|---|---|---|---|
| P01 | Available documentary information | `success` | Passed |
| P02 | No retrieved information | `no_information` | Passed |
| P03 | Insufficient documentary evidence | `no_information` | Passed |
| P04 | Unrelated knowledge query | `no_information` | Passed |
| P05 | Empty or whitespace-only query | `error` | Passed |
| P06 | RAG Tool omission | `error` | Passed |

### 14.1. Test Results

```text
Total tests: 6
Passed: 6
Failed: 0
Success rate: 100%
```

The results correspond to the final successful execution of the implemented test suite.

### 14.2. Identified Issues and Adjustments

During testing, two execution problems were identified:

- Inconsistent RAG Tool invocation.
- Groq output token rate limits resulting in HTTP 429 errors.

The following adjustments were implemented:

- Mandatory RAG Tool selection.
- Reinforced tool usage instructions.
- Diagnostic logging.
- Temperature configuration.
- Maximum output token configuration.

After these adjustments, all six tests passed in a single execution.

### 14.3. Running the Tests

Ensure that pgvector is running and that the required test document has been ingested.

Configure the LLM and vector database environment variables before executing the tests.

From the `svc-agent` directory, activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

Execute the test suite:

```powershell
python -m tests.test_knowledge_agent -v
```

The integration tests require an active vector database, the expected documentary dataset, and access to the configured LLM provider.

The RAG omission scenario uses a mocked LLM response to verify that unsupported responses are rejected.

## 15. Known Limitations

- Knowledge coverage depends on the documents indexed in the vector database.
- Retrieval quality depends on embeddings and similarity configuration.
- Documentary evidence assessment depends on the LLM.
- Generated responses are not independently verified at the individual claim level.
- Provider rate limits may affect consecutive executions.
- The output token limit may restrict longer responses.
- The current tool registration mechanism loads unrelated components during initialization.
- Existing dependency compatibility warnings remain unresolved.
- Integration with the multi-agent graph remains pending.

## 16. Conclusion

The Knowledge Agent provides a specialized mechanism for nutritional knowledge retrieval, documentary evidence validation, and controlled response generation.

The implementation reuses the existing RAG infrastructure, returns structured results, and explicitly handles missing or insufficient information.

The agent was functionally validated through six test scenarios, all of which passed during the final execution.

Its independent implementation is prepared for subsequent integration into the Kora AI multi-agent graph.