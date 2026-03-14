"""
Store BDA extraction results into Iceberg tables via Athena.
"""
import boto3
import json
import os
from datetime import datetime

athena = boto3.client('athena')
s3 = boto3.client('s3')

LAKEHOUSE_BUCKET = os.environ.get('LAKEHOUSE_BUCKET')
ATHENA_OUTPUT = f's3://{LAKEHOUSE_BUCKET}/athena-results/'


def handler(event, context):
    """Store extraction results in appropriate Iceberg table."""
    asset_id = event['asset_id']
    asset_type = event['asset_type']
    metadata = event['metadata']
    
    # Read BDA output
    bda_output = read_bda_output(asset_id)
    
    # Parse and store based on asset type
    if asset_type == 'document':
        store_document_extraction(asset_id, bda_output)
    elif asset_type == 'image':
        store_image_analysis(asset_id, bda_output)
    elif asset_type == 'audio':
        store_audio_transcription(asset_id, bda_output)
    
    # Update asset registry
    update_asset_status(asset_id, 'PROCESSED')
    
    return {
        'asset_id': asset_id,
        'status': 'STORED',
        'extraction_summary': bda_output.get('summary', {})
    }


def read_bda_output(asset_id: str) -> dict:
    """Read BDA output from S3."""
    try:
        response = s3.get_object(
            Bucket=LAKEHOUSE_BUCKET,
            Key=f'bda-output/{asset_id}/output.json'
        )
        return json.loads(response['Body'].read())
    except Exception:
        return {}


def store_document_extraction(asset_id: str, bda_output: dict):
    """Store document extraction results."""
    record = {
        'extraction_id': f'ext-{asset_id[:8]}',
        'asset_id': asset_id,
        'extracted_text': bda_output.get('text', {}).get('content', ''),
        'text_confidence': bda_output.get('text', {}).get('confidence', 0),
        'key_value_pairs': json.dumps(bda_output.get('keyValuePairs', {})),
        'page_count': bda_output.get('metadata', {}).get('pageCount', 1),
        'extraction_timestamp': datetime.now().isoformat(),
        'extraction_date': datetime.now().strftime('%Y-%m-%d')
    }
    insert_to_iceberg('document_extractions', record)


def store_image_analysis(asset_id: str, bda_output: dict):
    """Store image analysis results."""
    record = {
        'analysis_id': f'img-{asset_id[:8]}',
        'asset_id': asset_id,
        'image_summary': bda_output.get('summary', ''),
        'detected_objects': json.dumps(bda_output.get('objects', [])),
        'detected_text': json.dumps(bda_output.get('textInImage', [])),
        'scene_classification': bda_output.get('sceneType', 'unknown'),
        'analysis_timestamp': datetime.now().isoformat(),
        'analysis_date': datetime.now().strftime('%Y-%m-%d')
    }
    insert_to_iceberg('image_analysis', record)


def store_audio_transcription(asset_id: str, bda_output: dict):
    """Store audio transcription results."""
    record = {
        'transcription_id': f'aud-{asset_id[:8]}',
        'asset_id': asset_id,
        'full_transcript': bda_output.get('transcript', ''),
        'transcript_segments': json.dumps(bda_output.get('segments', [])),
        'speaker_count': bda_output.get('speakerCount', 1),
        'overall_sentiment': bda_output.get('sentiment', {}).get('label', 'NEUTRAL'),
        'sentiment_score': bda_output.get('sentiment', {}).get('score', 0),
        'transcription_timestamp': datetime.now().isoformat(),
        'transcription_date': datetime.now().strftime('%Y-%m-%d')
    }
    insert_to_iceberg('audio_transcriptions', record)


def insert_to_iceberg(table_name: str, record: dict):
    """Insert record into Iceberg table via Athena."""
    columns = ', '.join(record.keys())
    values = ', '.join([format_sql_value(v) for v in record.values()])
    
    query = f"INSERT INTO lakehouse.{table_name} ({columns}) VALUES ({values})"
    
    athena.start_query_execution(
        QueryString=query,
        QueryExecutionContext={'Database': 'lakehouse'},
        ResultConfiguration={'OutputLocation': ATHENA_OUTPUT}
    )


def update_asset_status(asset_id: str, status: str):
    """Update asset status in registry."""
    query = f"""
        UPDATE lakehouse.asset_registry 
        SET processing_status = '{status}'
        WHERE asset_id = '{asset_id}'
    """
    athena.start_query_execution(
        QueryString=query,
        QueryExecutionContext={'Database': 'lakehouse'},
        ResultConfiguration={'OutputLocation': ATHENA_OUTPUT}
    )


def format_sql_value(value) -> str:
    """Format Python value for SQL insertion."""
    if value is None:
        return 'NULL'
    elif isinstance(value, str):
        return f"'{value.replace(chr(39), chr(39)+chr(39))}'"
    elif isinstance(value, (int, float)):
        return str(value)
    else:
        return f"'{str(value)}'"
