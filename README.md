# Multi-Modal Data Lakehouse with Amazon Bedrock Data Automation and Apache Iceberg

A reference architecture for building a unified multi-modal data lakehouse on AWS that processes documents, images, audio, and video through a single analytical interface.

> ⚠️ **Disclaimer**: This is **reference architecture code** intended to accompany the [InfoQ article](https://www.infoq.com/articles/multimodal-lakehouse-bedrock-iceberg). The code demonstrates architectural patterns and AWS service integration but is **not production-ready**. You will need to customize resource names, ARNs, IAM policies, and test thoroughly in your environment before any production use.

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                           MULTI-MODAL DATA LAKEHOUSE                            │
├─────────────────────────────────────────────────────────────────────────────────┤
│  INGESTION        S3 Raw Zone (Iceberg Tables)                                  │
│                              │                                                  │
│  PROCESSING       Amazon Bedrock Data Automation (BDA)                          │
│                   [Documents] [Images] [Audio] [Video]                          │
│                              │                                                  │
│  STORAGE          Apache Iceberg Tables (Curated Zone)                          │
│                              │                                                  │
│  CONSUMPTION      Athena | Redshift | SageMaker | Bedrock                       │
└─────────────────────────────────────────────────────────────────────────────────┘
```

## Features

- **Unified Processing**: Single API for documents, images, audio, and video via Bedrock Data Automation
- **ACID Transactions**: Apache Iceberg provides reliable table management
- **Cross-Modal Analytics**: SQL queries across all content types
- **Semantic Search**: Vector embeddings for similarity search
- **Enterprise Ready**: Governance, lineage, and access controls built-in

## Project Structure

```
├── cdk/                    # AWS CDK infrastructure
│   ├── lib/
│   │   ├── lakehouse-stack.ts
│   │   ├── bda-stack.ts
│   │   └── iceberg-stack.ts
│   └── bin/app.ts
├── lambda/                 # Lambda functions
│   ├── process_asset/
│   ├── store_results/
│   └── generate_embeddings/
├── sql/                    # Iceberg table definitions
│   └── schema.sql
├── pipeline/               # Orchestration code
│   └── orchestrator.py
└── examples/               # Usage examples
    └── cross_modal_queries.sql
```

## Prerequisites

- AWS Account with Bedrock access
- AWS CDK v2
- Python 3.11+
- Node.js 18+

## Deployment

```bash
# Install dependencies
cd cdk && npm install

# Deploy infrastructure
cdk deploy --all

# Create Iceberg tables
aws athena start-query-execution \
    --query-string file://sql/schema.sql \
    --result-configuration OutputLocation=s3://your-bucket/athena-results/
```

## Usage

```python
from pipeline.orchestrator import MultiModalPipelineOrchestrator

orchestrator = MultiModalPipelineOrchestrator()

# Process a document
result = orchestrator.process_asset(
    source_uri='s3://bucket/claims/claim-001.pdf',
    business_context={
        'domain': 'insurance',
        'process': 'claims',
        'entity_id': 'CLAIM-2024-001'
    }
)
```

## Cost Estimate (Monthly)

| Component | 1M Assets | 10M Assets |
|-----------|-----------|------------|
| S3 Storage | $23 | $230 |
| Bedrock BDA | $500 | $4,500 |
| Athena Queries | $50 | $400 |
| Lambda | $15 | $120 |
| **Total** | **~$600** | **~$5,250** |

## License

MIT

## Author

Gopalakrishnan Marimuthu
