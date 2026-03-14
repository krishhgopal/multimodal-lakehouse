"""
Process multi-modal assets through Amazon Bedrock Data Automation.
"""
import boto3
import json
import os
import uuid
from datetime import datetime

s3 = boto3.client('s3')
bda = boto3.client('bedrock-data-automation')

LAKEHOUSE_BUCKET = os.environ.get('LAKEHOUSE_BUCKET')
BDA_PROJECT_ARN = os.environ.get('BDA_PROJECT_ARN')


def handler(event, context):
    """Process a single asset through BDA."""
    source_uri = event['source_uri']
    business_context = event.get('business_context', {})
    
    asset_id = str(uuid.uuid4())
    asset_type = detect_asset_type(source_uri)
    
    # Register asset
    asset_metadata = {
        'asset_id': asset_id,
        'source_uri': source_uri,
        'asset_type': asset_type,
        'business_domain': business_context.get('domain', 'unknown'),
        'business_process': business_context.get('process', 'unknown'),
        'related_entity_id': business_context.get('entity_id'),
        'ingestion_timestamp': datetime.now().isoformat(),
        'processing_status': 'PROCESSING'
    }
    
    # Invoke BDA for unstructured content
    if asset_type in ['document', 'image', 'audio', 'video']:
        response = bda.invoke_data_automation_async(
            projectArn=BDA_PROJECT_ARN,
            inputConfiguration={'s3Uri': source_uri},
            outputConfiguration={
                's3Uri': f's3://{LAKEHOUSE_BUCKET}/bda-output/{asset_id}/'
            }
        )
        asset_metadata['bda_invocation_arn'] = response['invocationArn']
    
    return {
        'asset_id': asset_id,
        'asset_type': asset_type,
        'metadata': asset_metadata,
        'status': 'PROCESSING'
    }


def detect_asset_type(uri: str) -> str:
    """Detect asset type from file extension."""
    uri_lower = uri.lower()
    
    if any(ext in uri_lower for ext in ['.pdf', '.docx', '.doc', '.txt']):
        return 'document'
    elif any(ext in uri_lower for ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp']):
        return 'image'
    elif any(ext in uri_lower for ext in ['.mp3', '.wav', '.flac', '.m4a']):
        return 'audio'
    elif any(ext in uri_lower for ext in ['.mp4', '.mov', '.avi', '.webm']):
        return 'video'
    else:
        return 'structured'
