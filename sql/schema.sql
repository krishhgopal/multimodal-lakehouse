-- Multi-Modal Lakehouse Iceberg Schema
-- Run via Athena after CDK deployment

-- Central asset registry (hub table)
CREATE TABLE IF NOT EXISTS lakehouse.asset_registry (
    asset_id STRING,
    source_uri STRING,
    asset_type STRING,
    content_hash STRING,
    file_size_bytes BIGINT,
    mime_type STRING,
    business_domain STRING,
    business_process STRING,
    related_entity_id STRING,
    related_entity_type STRING,
    ingestion_timestamp TIMESTAMP,
    processing_status STRING,
    bda_invocation_arn STRING,
    processing_duration_ms INT,
    classification_level STRING,
    retention_policy STRING,
    pii_detected BOOLEAN,
    ingestion_date DATE,
    asset_type_partition STRING
)
LOCATION 's3://YOUR_BUCKET/curated/asset_registry/'
TBLPROPERTIES (
    'table_type' = 'ICEBERG',
    'format' = 'parquet'
);

-- Document extractions
CREATE TABLE IF NOT EXISTS lakehouse.document_extractions (
    extraction_id STRING,
    asset_id STRING,
    extracted_text STRING,
    text_language STRING,
    text_confidence DOUBLE,
    key_value_pairs STRING,
    extracted_tables STRING,
    entities STRING,
    page_count INT,
    sections STRING,
    extraction_confidence DOUBLE,
    ocr_quality_score DOUBLE,
    extraction_timestamp TIMESTAMP,
    extraction_date DATE
)
LOCATION 's3://YOUR_BUCKET/curated/document_extractions/'
TBLPROPERTIES (
    'table_type' = 'ICEBERG',
    'format' = 'parquet'
);

-- Image analysis results
CREATE TABLE IF NOT EXISTS lakehouse.image_analysis (
    analysis_id STRING,
    asset_id STRING,
    width_pixels INT,
    height_pixels INT,
    color_space STRING,
    image_summary STRING,
    detected_objects STRING,
    detected_text STRING,
    scene_classification STRING,
    dominant_colors STRING,
    blur_score DOUBLE,
    brightness_score DOUBLE,
    analysis_timestamp TIMESTAMP,
    analysis_date DATE
)
LOCATION 's3://YOUR_BUCKET/curated/image_analysis/'
TBLPROPERTIES (
    'table_type' = 'ICEBERG',
    'format' = 'parquet'
);

-- Audio transcriptions
CREATE TABLE IF NOT EXISTS lakehouse.audio_transcriptions (
    transcription_id STRING,
    asset_id STRING,
    duration_seconds DOUBLE,
    sample_rate INT,
    channels INT,
    full_transcript STRING,
    transcript_segments STRING,
    detected_language STRING,
    speaker_count INT,
    overall_sentiment STRING,
    sentiment_score DOUBLE,
    keywords STRING,
    topics STRING,
    transcription_timestamp TIMESTAMP,
    transcription_date DATE
)
LOCATION 's3://YOUR_BUCKET/curated/audio_transcriptions/'
TBLPROPERTIES (
    'table_type' = 'ICEBERG',
    'format' = 'parquet'
);

-- Unified search index
CREATE TABLE IF NOT EXISTS lakehouse.unified_search_index (
    asset_id STRING,
    asset_type STRING,
    searchable_text STRING,
    all_entities STRING,
    text_embedding ARRAY<FLOAT>,
    last_indexed TIMESTAMP,
    index_date DATE
)
LOCATION 's3://YOUR_BUCKET/curated/search_index/'
TBLPROPERTIES (
    'table_type' = 'ICEBERG',
    'format' = 'parquet'
);
