"""
Generate text embeddings using Amazon Titan for semantic search.
"""
import boto3
import json
import os

bedrock = boto3.client('bedrock-runtime')
athena = boto3.client('athena')

EMBEDDING_MODEL = os.environ.get('EMBEDDING_MODEL', 'amazon.titan-embed-text-v2:0')
LAKEHOUSE_BUCKET = os.environ.get('LAKEHOUSE_BUCKET')
ATHENA_OUTPUT = f's3://{LAKEHOUSE_BUCKET}/athena-results/'


def handler(event, context):
    """Generate embeddings and update search index."""
    asset_id = event['asset_id']
    asset_type = event['asset_type']
    extraction_summary = event.get('extraction_summary', {})
    
    # Extract searchable text based on asset type
    searchable_text = extract_searchable_text(asset_type, extraction_summary)
    
    if not searchable_text:
        return {'asset_id': asset_id, 'status': 'SKIPPED', 'reason': 'No text to embed'}
    
    # Generate embedding
    embedding = generate_embedding(searchable_text)
    
    # Update search index
    update_search_index(asset_id, asset_type, searchable_text, embedding)
    
    return {
        'asset_id': asset_id,
        'status': 'INDEXED',
        'embedding_dimensions': len(embedding)
    }


def extract_searchable_text(asset_type: str, summary: dict) -> str:
    """Extract searchable text from extraction summary."""
    if asset_type == 'document':
        return summary.get('extracted_text', '')[:8000]
    elif asset_type == 'image':
        parts = [summary.get('image_summary', '')]
        if 'detected_text' in summary:
            parts.extend([t.get('text', '') for t in summary.get('detected_text', [])])
        return ' '.join(parts)[:8000]
    elif asset_type == 'audio':
        return summary.get('full_transcript', '')[:8000]
    return ''


def generate_embedding(text: str) -> list:
    """Generate text embedding using Amazon Titan."""
    response = bedrock.invoke_model(
        modelId=EMBEDDING_MODEL,
        contentType='application/json',
        accept='application/json',
        body=json.dumps({
            'inputText': text,
            'dimensions': 1024,
            'normalize': True
        })
    )
    
    result = json.loads(response['body'].read())
    return result['embedding']


def update_search_index(asset_id: str, asset_type: str, text: str, embedding: list):
    """Update unified search index with embedding."""
    from datetime import datetime
    
    embedding_str = ','.join([str(e) for e in embedding])
    
    query = f"""
        INSERT INTO lakehouse.unified_search_index 
        (asset_id, asset_type, searchable_text, text_embedding, last_indexed, index_date)
        VALUES (
            '{asset_id}',
            '{asset_type}',
            '{text.replace(chr(39), chr(39)+chr(39))[:2000]}',
            ARRAY[{embedding_str}],
            '{datetime.now().isoformat()}',
            '{datetime.now().strftime('%Y-%m-%d')}'
        )
    """
    
    athena.start_query_execution(
        QueryString=query,
        QueryExecutionContext={'Database': 'lakehouse'},
        ResultConfiguration={'OutputLocation': ATHENA_OUTPUT}
    )
