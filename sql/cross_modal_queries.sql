-- Cross-Modal Analytics Examples
-- These queries demonstrate the power of unified multi-modal analytics

-- Example 1: Insurance Claim Investigation
-- Find all assets related to a claim and analyze consistency
WITH claim_assets AS (
    SELECT 
        ar.asset_id,
        ar.asset_type,
        ar.source_uri
    FROM lakehouse.asset_registry ar
    WHERE ar.related_entity_id = 'CLAIM-2024-78432'
),
document_data AS (
    SELECT 
        ca.asset_id,
        JSON_EXTRACT_SCALAR(de.key_value_pairs, '$.claim_amount') AS doc_claim_amount,
        de.extracted_text
    FROM claim_assets ca
    JOIN lakehouse.document_extractions de ON ca.asset_id = de.asset_id
    WHERE ca.asset_type = 'document'
),
audio_data AS (
    SELECT 
        ca.asset_id,
        at.full_transcript,
        at.overall_sentiment,
        at.sentiment_score
    FROM claim_assets ca
    JOIN lakehouse.audio_transcriptions at ON ca.asset_id = at.asset_id
    WHERE ca.asset_type = 'audio'
)
SELECT 
    'Claim Analysis' AS report_type,
    (SELECT COUNT(*) FROM claim_assets) AS total_assets,
    (SELECT doc_claim_amount FROM document_data LIMIT 1) AS claimed_amount,
    (SELECT overall_sentiment FROM audio_data LIMIT 1) AS customer_sentiment,
    (SELECT sentiment_score FROM audio_data LIMIT 1) AS sentiment_score;


-- Example 2: Fraud Pattern Detection
-- Detect potential fraud by analyzing patterns across modalities
WITH claim_features AS (
    SELECT 
        ar.related_entity_id AS claim_id,
        MAX(CASE WHEN ar.asset_type = 'document' 
            THEN de.extraction_confidence END) AS doc_quality,
        COUNT(CASE WHEN ar.asset_type = 'image' THEN 1 END) AS image_count,
        AVG(CASE WHEN ar.asset_type = 'image' 
            THEN ia.blur_score END) AS avg_image_blur,
        AVG(CASE WHEN ar.asset_type = 'audio' 
            THEN at.sentiment_score END) AS avg_sentiment
    FROM lakehouse.asset_registry ar
    LEFT JOIN lakehouse.document_extractions de ON ar.asset_id = de.asset_id
    LEFT JOIN lakehouse.image_analysis ia ON ar.asset_id = ia.asset_id
    LEFT JOIN lakehouse.audio_transcriptions at ON ar.asset_id = at.asset_id
    WHERE ar.business_process = 'insurance_claim'
    GROUP BY ar.related_entity_id
)
SELECT 
    claim_id,
    image_count,
    avg_image_blur,
    avg_sentiment,
    (
        CASE WHEN avg_image_blur > 0.7 THEN 20 ELSE 0 END +
        CASE WHEN image_count < 2 THEN 15 ELSE 0 END +
        CASE WHEN avg_sentiment < -0.3 THEN 10 ELSE 0 END +
        CASE WHEN doc_quality < 0.8 THEN 15 ELSE 0 END
    ) AS fraud_risk_score
FROM claim_features
ORDER BY fraud_risk_score DESC
LIMIT 100;


-- Example 3: Content Summary by Business Domain
SELECT 
    business_domain,
    asset_type,
    COUNT(*) AS asset_count,
    AVG(CASE WHEN asset_type = 'document' THEN de.extraction_confidence END) AS avg_doc_confidence,
    AVG(CASE WHEN asset_type = 'audio' THEN at.sentiment_score END) AS avg_sentiment
FROM lakehouse.asset_registry ar
LEFT JOIN lakehouse.document_extractions de ON ar.asset_id = de.asset_id
LEFT JOIN lakehouse.audio_transcriptions at ON ar.asset_id = at.asset_id
WHERE ar.ingestion_date >= DATE_ADD('day', -30, CURRENT_DATE)
GROUP BY business_domain, asset_type
ORDER BY business_domain, asset_count DESC;
