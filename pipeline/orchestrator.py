"""
Multi-Modal Pipeline Orchestrator
Coordinates end-to-end processing from ingestion through extraction to storage.
"""
import boto3
import json
import uuid
from datetime import datetime
from typing import Optional


class MultiModalPipelineOrchestrator:
    """Orchestrates multi-modal content processing through the lakehouse pipeline."""
    
    def __init__(self, config: Optional[dict] = None):
        self.s3 = boto3.client('s3')
        self.bda = boto3.client('bedrock-data-automation')
        self.athena = boto3.client('athena')
        self.sfn = boto3.client('stepfunctions')
        
        config = config or {}
        self.bda_project_arn = config.get('bda_project_arn')
        self.lakehouse_bucket = config.get('lakehouse_bucket')
        self.state_machine_arn = config.get('state_machine_arn')
        self.athena_output = f's3://{self.lakehouse_bucket}/athena-results/'
    
    def process_asset(self, source_uri: str, business_context: dict) -> dict:
        """
        Process a single asset through the complete pipeline.
        
        Args:
            source_uri: S3 URI of the asset to process
            business_context: Dict with domain, process, entity_id, entity_type
            
        Returns:
            Processing result with asset_id and status
        """
        # Start Step Functions execution
        execution_input = {
            'source_uri': source_uri,
            'business_context': business_context,
            'timestamp': datetime.now().isoformat()
        }
        
        response = self.sfn.start_execution(
            stateMachineArn=self.state_machine_arn,
            name=f'process-{uuid.uuid4().hex[:8]}',
            input=json.dumps(execution_input)
        )
        
        return {
            'execution_arn': response['executionArn'],
            'status': 'STARTED',
            'start_time': response['startDate'].isoformat()
        }
    
    def process_batch(self, assets: list[dict]) -> list[dict]:
        """
        Process multiple assets in parallel.
        
        Args:
            assets: List of dicts with source_uri and business_context
            
        Returns:
            List of processing results
        """
        results = []
        for asset in assets:
            result = self.process_asset(
                source_uri=asset['source_uri'],
                business_context=asset.get('business_context', {})
            )
            results.append(result)
        return results
    
    def get_execution_status(self, execution_arn: str) -> dict:
        """Get status of a pipeline execution."""
        response = self.sfn.describe_execution(executionArn=execution_arn)
        
        result = {
            'status': response['status'],
            'start_time': response['startDate'].isoformat(),
        }
        
        if 'stopDate' in response:
            result['end_time'] = response['stopDate'].isoformat()
        
        if response['status'] == 'SUCCEEDED':
            result['output'] = json.loads(response.get('output', '{}'))
        elif response['status'] == 'FAILED':
            result['error'] = response.get('error')
            result['cause'] = response.get('cause')
        
        return result
    
    def query_assets(self, filters: dict) -> list[dict]:
        """
        Query assets from the lakehouse.
        
        Args:
            filters: Dict with optional keys: domain, process, asset_type, date_from, date_to
            
        Returns:
            List of matching assets
        """
        conditions = ["1=1"]
        
        if 'domain' in filters:
            conditions.append(f"business_domain = '{filters['domain']}'")
        if 'process' in filters:
            conditions.append(f"business_process = '{filters['process']}'")
        if 'asset_type' in filters:
            conditions.append(f"asset_type = '{filters['asset_type']}'")
        if 'date_from' in filters:
            conditions.append(f"ingestion_date >= DATE('{filters['date_from']}')")
        if 'date_to' in filters:
            conditions.append(f"ingestion_date <= DATE('{filters['date_to']}')")
        
        query = f"""
            SELECT asset_id, source_uri, asset_type, business_domain, 
                   processing_status, ingestion_timestamp
            FROM lakehouse.asset_registry
            WHERE {' AND '.join(conditions)}
            ORDER BY ingestion_timestamp DESC
            LIMIT 100
        """
        
        return self._execute_athena_query(query)
    
    def _execute_athena_query(self, query: str) -> list[dict]:
        """Execute Athena query and return results."""
        response = self.athena.start_query_execution(
            QueryString=query,
            QueryExecutionContext={'Database': 'lakehouse'},
            ResultConfiguration={'OutputLocation': self.athena_output}
        )
        
        query_id = response['QueryExecutionId']
        
        # Wait for completion
        waiter = self.athena.get_waiter('query_succeeded')
        waiter.wait(QueryExecutionId=query_id)
        
        # Get results
        results = self.athena.get_query_results(QueryExecutionId=query_id)
        
        # Parse results
        columns = [col['Name'] for col in results['ResultSet']['ResultSetMetadata']['ColumnInfo']]
        rows = []
        
        for row in results['ResultSet']['Rows'][1:]:  # Skip header
            row_data = {}
            for i, cell in enumerate(row['Data']):
                row_data[columns[i]] = cell.get('VarCharValue')
            rows.append(row_data)
        
        return rows


# Example usage
if __name__ == '__main__':
    orchestrator = MultiModalPipelineOrchestrator({
        'lakehouse_bucket': 'multimodal-lakehouse-123456789-us-east-1',
        'state_machine_arn': 'arn:aws:states:us-east-1:123456789:stateMachine:multimodal-lakehouse-pipeline',
        'bda_project_arn': 'arn:aws:bedrock:us-east-1:123456789:project/insurance-claims'
    })
    
    # Process a single document
    result = orchestrator.process_asset(
        source_uri='s3://my-bucket/claims/claim-001.pdf',
        business_context={
            'domain': 'insurance',
            'process': 'claims',
            'entity_id': 'CLAIM-2024-001',
            'entity_type': 'insurance_claim'
        }
    )
    print(f"Started processing: {result['execution_arn']}")
