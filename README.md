# Google Cloud Memory Bank — Persistent Memory for AI Agents

A hands-on proof of concept demonstrating how an AI application can generate, store, consolidate and retrieve long-term memories using Google Cloud Memory Bank, independently of the application's compute layer.

**Lab environment:** Python, Google Cloud Agent Platform SDK, London (`europe-west2`), local macOS terminal. Windows PowerShell commands are also provided.

## Contents

- [What is Memory Bank?](#what-is-memory-bank)
- [Architecture](#architecture)
- [Getting started](#getting-started)
- [Create a Memory Bank](#1-create-a-memory-bank)
- [Generate memories](#2-generate-memories)
- [Retrieve memories](#3-retrieve-memories)
- [Observed results](#observed-results)
- [Which AI models are used?](#which-ai-models-are-used)
- [Memory consolidation](#memory-consolidation)
- [Enterprise architecture](#enterprise-architecture)
- [Security, cost and cleanup](#security-cost-and-cleanup)

## What is Memory Bank?

Memory Bank is a managed long-term memory service for AI applications. It extracts meaningful information from interactions, stores it as reusable natural-language facts and retrieves relevant memories in later sessions.

Unlike a conventional database, the application does not have to implement every step of fact extraction, embedding, classification and consolidation itself.

| Component | Purpose |
| --- | --- |
| Session store | Short-term conversation context |
| Memory Bank | Persistent user preferences, experiences and facts |
| Vector database | General-purpose semantic retrieval |
| RAG | Ground responses in external information and documents |
| LLM | Reasoning and natural-language response generation |

Memory Bank complements these technologies; it does not replace operational databases or authoritative knowledge sources.

## Architecture

```mermaid
flowchart TD
    U[Local Python application] --> ADC[Application Default Credentials]
    ADC --> API[Google Cloud Agent Platform API]
    subgraph GCP[Google Cloud managed services]
      API --> G[Memory generation model]
      API --> E[Embedding model]
      G --> E
      G --> M[(Memory Bank)]
      E --> M
    end
    M --> R[Ranked memory records]
```

No deployed agent, GKE cluster, Redis instance or external vector database is required for this lab.

### Memory generation and retrieval

```mermaid
sequenceDiagram
    participant W as Python writer
    participant B as Memory Bank
    participant L as Generation model
    participant E as Embedding model
    participant R as Python reader
    W->>B: Generate memories from text and scope
    B->>L: Extract and consolidate facts
    L-->>B: Natural-language memories
    B->>E: Embed memories
    E-->>B: Vectors
    B-->>W: Generation completed
    Note over W,R: Writer exits; memories persist in GCP
    R->>B: Retrieve by scope and query
    B->>E: Embed query
    E-->>B: Query vector
    B->>B: Rank matching memories
    B-->>R: Top-k facts and distances
```

These diagrams describe the logical service flow, not Google's private implementation topology.

## Getting started

### Prerequisites

- A Google Cloud project with billing enabled.
- Google Cloud CLI and Python 3.
- Permission to enable the Agent Platform API and use Memory Bank.
- A supported region; this lab uses London.

### Authenticate

Replace `YOUR_PROJECT_ID` with your own development project.

```bash
gcloud auth login
gcloud config set project YOUR_PROJECT_ID
gcloud services enable aiplatform.googleapis.com
gcloud auth application-default login
gcloud auth application-default set-quota-project YOUR_PROJECT_ID
```

| IAM role | Purpose |
| --- | --- |
| `roles/aiplatform.user` | Provision and configure Memory Bank |
| `roles/aiplatform.memoryUser` | Read, write and generate memories |
| `roles/serviceusage.serviceUsageAdmin` | Enable APIs when required |

Use only the permissions required for the relevant identity.

### macOS / Linux

```bash
mkdir memory-bank-demo
cd memory-bank-demo
python3 -m venv .venv
source .venv/bin/activate
python -m pip install "google-cloud-agentplatform>=2.0.1"
export GOOGLE_CLOUD_PROJECT="YOUR_PROJECT_ID"
export GOOGLE_CLOUD_LOCATION="europe-west2"
```

### Windows PowerShell

```powershell
mkdir memory-bank-demo
cd memory-bank-demo
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install "google-cloud-agentplatform>=2.0.1"
$env:GOOGLE_CLOUD_PROJECT="YOUR_PROJECT_ID"
$env:GOOGLE_CLOUD_LOCATION="europe-west2"
```

### Suggested repository structure

```text
memory-bank-demo/
├── README.md
├── create_bank.py
├── generate_memory.py
├── retrieve_memory.py
├── inspect_bank.py
└── .gitignore
```

Save the following snippets into their named Python files. Add `.venv/`, `__pycache__/`, `.env` and local credential files to `.gitignore`.

## 1. Create a Memory Bank

**create_bank.py**

```python
import os
import agentplatform

client = agentplatform.Client(
    project=os.environ["GOOGLE_CLOUD_PROJECT"],
    location=os.environ["GOOGLE_CLOUD_LOCATION"],
)

bank = client.memory_banks.create()
print(bank.name)
```

```bash
python create_bank.py
```

Copy the returned resource name. Set it in your shell:

```bash
export MEMORY_BANK_NAME="RETURNED_RESOURCE_NAME"
```

PowerShell:

```powershell
$env:MEMORY_BANK_NAME="RETURNED_RESOURCE_NAME"
```

Create the instance once and reuse its resource name. Resource names may include the underlying `reasoningEngines` identifier.

## 2. Generate memories

**generate_memory.py**

```python
import os
import agentplatform

client = agentplatform.Client(
    project=os.environ["GOOGLE_CLOUD_PROJECT"],
    location=os.environ["GOOGLE_CLOUD_LOCATION"],
)

conversation = """
My name is Emi.
I am a software architect.
My preferred cloud provider is GCP.
I deploy applications using Kubernetes.
I prefer Python for AI development.
"""

events = [
    {
        "content": {
            "role": "user",
            "parts": [{"text": conversation}],
        }
    }
]

client.memory_banks.memories.generate(
    name=os.environ["MEMORY_BANK_NAME"],
    direct_contents_source={"events": events},
    scope={"user_id": "emi"},
    config={"wait_for_completion": True},
)

print("Memory generation completed.")
```

```bash
python generate_memory.py
```

The generation service extracts related facts and creates or consolidates memories within the specified scope.

## 3. Retrieve memories

**retrieve_memory.py**

```python
import os
import agentplatform

client = agentplatform.Client(
    project=os.environ["GOOGLE_CLOUD_PROJECT"],
    location=os.environ["GOOGLE_CLOUD_LOCATION"],
)

query = input("Ask Memory Bank: ")

results = client.memory_banks.memories.retrieve(
    name=os.environ["MEMORY_BANK_NAME"],
    scope={"user_id": "emi"},
    similarity_search_params={
        "search_query": query,
        "top_k": 3,
    },
)

for result in results:
    print(f"Memory: {result.memory.fact}")
    print(f"Distance: {result.distance:.4f}")
    print("-" * 40)
```

```bash
python retrieve_memory.py
```

Run the reader as a separate process after the writer exits. No conversation history is passed into this process.

## Observed results

The live experiment on 3 December 2026 produced four records from five statements, all scoped to `user_id: emi`. The name and profession were combined into one memory.

```mermaid
flowchart TD
    A[Five input statements] --> B[Automatic fact extraction]
    B --> C[Name and profession]
    B --> D[Kubernetes preference]
    B --> E[Python preference]
    B --> F[GCP preference]
    C --> M[(Four memory records)]
    D --> M
    E --> M
    F --> M
```

The following ranking was observed when asking **What is my name?**

| Rank | Returned fact | Semantic distance |
| --- | --- | ---: |
| 1 | My name is Emi and I am a software architect. | 0.8875 |
| 2 | I deploy applications using Kubernetes. | 0.9814 |
| 3 | My preferred cloud provider is GCP. | 1.0147 |

The correct memory was ranked first. The fourth record, concerning Python, was not returned because the query requested only three matches.

Distances are not confidence scores or percentages. A smaller distance indicates a closer match in the embedding space; even the nearest match may not answer the question.

### Memory object fields

| Field | Meaning |
| --- | --- |
| `memory.fact` | Stored natural-language fact |
| `distance` | Distance from the query embedding |
| `memory.name` | Unique resource identifier |
| `memory.scope` | Logical grouping used for retrieval |
| `memory.memory_type` | Type of memory |
| `memory.topics` | Assigned memory categories |
| `memory.create_time` | Creation timestamp |
| `memory.update_time` | Last modification timestamp |

The returned name/profession memory was classified as `USER_PERSONAL_INFO`; the Kubernetes and GCP memories were classified as `USER_PREFERENCES`.

### Read all scoped memories

To retrieve records without similarity ranking, replace the retrieval call with:

```python
results = client.memory_banks.memories.retrieve(
    name=os.environ["MEMORY_BANK_NAME"],
    scope={"user_id": "emi"},
)

for result in results:
    print(result.memory.fact)
```

## Which AI models are used?

Memory Bank separates generative AI from semantic retrieval.

| Operation | Model |
| --- | --- |
| Extract and consolidate memories | Gemini 3.5 Flash by default for newly created instances since 29 June 2026; older instances may use Gemini 2.5 Flash |
| Embed memory text and search queries | The configured embedding model |
| Rank stored memories | Semantic vector similarity |
| Generate answers | None in this demo; the application must call a response model separately |

The retrieval script does not invoke a conversational LLM. It returns stored facts. The exact generation and embedding models for this lab were not independently inspected.

### Inspect the configuration

**inspect_bank.py**

```python
import os
import agentplatform

client = agentplatform.Client(
    project=os.environ["GOOGLE_CLOUD_PROJECT"],
    location=os.environ["GOOGLE_CLOUD_LOCATION"],
)

bank = client.memory_banks.get(
    name=os.environ["MEMORY_BANK_NAME"],
)
print(bank.model_dump_json(indent=2))
```

```bash
python inspect_bank.py
```

Inspect `generation_config.model` and `similarity_search_config.embedding_model` if exposed. Alternatively inspect the instance's generation and retrieval settings in Google Cloud Console. Do not assume a particular embedding model merely from the returned distance.

## Memory consolidation

To test changes over time, replace the conversation in the generation script with:

```python
conversation = """
My preferred cloud provider has changed from GCP to AWS.
I now prefer Go instead of Python for AI development.
"""
```

Run the writer again, using the same bank and scope. Ask the reader what cloud provider you prefer. Inspect records, revisions and modification timestamps in the console.

Check whether the earlier preferences were updated, replaced or retained with historical context. Consolidation is model-driven; a specific result or record count is not guaranteed.

### Additional tests

| Test | Expected outcome |
| --- | --- |
| Restart the application | Memories persist |
| Paraphrase a query | Relevant memories can still be retrieved |
| Change top-k to 1 | At most one closest match |
| Use a different test scope | Original scope's records are not returned |
| Submit revised facts | Inspect how memories are consolidated |

The first generation and ranked retrieval were observed in the live lab. Additional tests are proposed, not reported as completed.

## Enterprise architecture

A practical next step is to introduce FastAPI, Gemini or a locally hosted model such as Ollama, with horizontally scalable compute on GKE.

```mermaid
flowchart TD
    U[User] --> UI[Web interface]
    UI --> GW[API gateway and identity]
    GW --> S[FastAPI service]
    subgraph GKE[Stateless agent workloads]
      S --> P1[Agent replica 1]
      S --> P2[Agent replica 2]
      S --> P3[Agent replica 3]
    end
    P1 <--> M[(Managed Memory Bank)]
    P2 <--> M
    P3 <--> M
    P1 <--> L[Response LLM]
    P2 <--> L
    P3 <--> L
```

The backend authenticates users, derives tenant and user scope, uses Workload Identity for cloud access and retrieves relevant memories before invoking the response model.

```mermaid
flowchart TD
    Q[User question] --> A[Agent orchestrator]
    A --> M[(Memory Bank)]
    A --> R[Optional RAG retrieval]
    M --> C[Question and retrieved context]
    R --> C
    C --> L[Gemini or another response model]
    L --> O[Personalised answer]
    O --> G[Policy-controlled memory generation]
    G --> M
```

The reasoning model can change without requiring the application to discard its existing Memory Bank records. Memory-generation and embedding configuration remain managed separately.

### Video platform example

A support assistant for a video management platform could remember an authorised customer's device model, past connectivity issues and troubleshooting preferences. On the next support session, the agent could retrieve those facts and combine them with current documentation and telemetry.

## Security, cost and cleanup

- Never commit credentials, tokens, private project identifiers or real customer memories.
- Derive user and tenant scopes from verified server-side identity. A scope is not an IAM boundary by itself.
- Apply least privilege to service identities and restrict access to production data.
- Treat memories as untrusted context, not executable instructions or verified truth.
- Define retention, deletion, consent, audit and correction policies.
- Verify residency of both storage and model processing; a London resource location alone is not a complete sovereignty guarantee.
- Review generation, retrieval and storage charges before wider use.
- Remove dedicated demo resources in the console when finished; check the impact on stored memories before deleting a bank or runtime.

## References

- [Memory Bank overview](https://docs.cloud.google.com/gemini-enterprise-agent-platform/scale/memory-bank)
- [Setup and model configuration](https://docs.cloud.google.com/gemini-enterprise-agent-platform/scale/memory-bank/setup)
- [API quickstart](https://docs.cloud.google.com/gemini-enterprise-agent-platform/scale/memory-bank/api-quickstart)
- [Generate memories](https://docs.cloud.google.com/gemini-enterprise-agent-platform/scale/memory-bank/generate-memories)
- [Retrieve memories](https://docs.cloud.google.com/gemini-enterprise-agent-platform/scale/memory-bank/fetch-memories)

Documentation and SDK examples reviewed December 2026.

---

**Key takeaway:** RAG provides access to external knowledge; Memory Bank provides continuity across interactions. Separating memory from compute and reasoning enables persistent, context-aware AI applications.
