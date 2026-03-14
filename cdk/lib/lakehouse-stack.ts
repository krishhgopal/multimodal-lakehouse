import * as cdk from 'aws-cdk-lib';
import * as s3 from 'aws-cdk-lib/aws-s3';
import * as glue from 'aws-cdk-lib/aws-glue';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as sfn from 'aws-cdk-lib/aws-stepfunctions';
import * as tasks from 'aws-cdk-lib/aws-stepfunctions-tasks';
import { Construct } from 'constructs';

export class LakehouseStack extends cdk.Stack {
  public readonly lakehouseBucket: s3.Bucket;
  public readonly glueDatabase: glue.CfnDatabase;

  constructor(scope: Construct, id: string, props?: cdk.StackProps) {
    super(scope, id, props);

    // S3 Bucket for lakehouse storage
    this.lakehouseBucket = new s3.Bucket(this, 'LakehouseBucket', {
      bucketName: `multimodal-lakehouse-${this.account}-${this.region}`,
      versioned: true,
      encryption: s3.BucketEncryption.S3_MANAGED,
      blockPublicAccess: s3.BlockPublicAccess.BLOCK_ALL,
      lifecycleRules: [
        {
          id: 'archive-old-versions',
          noncurrentVersionExpiration: cdk.Duration.days(90),
        },
      ],
    });

    // Glue Database for Iceberg tables
    this.glueDatabase = new glue.CfnDatabase(this, 'LakehouseDatabase', {
      catalogId: this.account,
      databaseInput: {
        name: 'lakehouse',
        description: 'Multi-modal data lakehouse with Iceberg tables',
        locationUri: `s3://${this.lakehouseBucket.bucketName}/`,
      },
    });

    // IAM Role for Athena/Glue
    const lakehouseRole = new iam.Role(this, 'LakehouseRole', {
      assumedBy: new iam.CompositePrincipal(
        new iam.ServicePrincipal('glue.amazonaws.com'),
        new iam.ServicePrincipal('athena.amazonaws.com'),
        new iam.ServicePrincipal('lambda.amazonaws.com')
      ),
      managedPolicies: [
        iam.ManagedPolicy.fromAwsManagedPolicyName('service-role/AWSGlueServiceRole'),
        iam.ManagedPolicy.fromAwsManagedPolicyName('AmazonAthenaFullAccess'),
      ],
    });

    this.lakehouseBucket.grantReadWrite(lakehouseRole);

    // Process Asset Lambda
    const processAssetFn = new lambda.Function(this, 'ProcessAssetFunction', {
      runtime: lambda.Runtime.PYTHON_3_11,
      handler: 'index.handler',
      code: lambda.Code.fromAsset('../lambda/process_asset'),
      timeout: cdk.Duration.minutes(15),
      memorySize: 1024,
      environment: {
        LAKEHOUSE_BUCKET: this.lakehouseBucket.bucketName,
        GLUE_DATABASE: 'lakehouse',
      },
    });

    processAssetFn.addToRolePolicy(new iam.PolicyStatement({
      actions: ['bedrock:InvokeModel', 'bedrock:InvokeDataAutomationAsync'],
      resources: ['*'],
    }));

    // Store Results Lambda
    const storeResultsFn = new lambda.Function(this, 'StoreResultsFunction', {
      runtime: lambda.Runtime.PYTHON_3_11,
      handler: 'index.handler',
      code: lambda.Code.fromAsset('../lambda/store_results'),
      timeout: cdk.Duration.minutes(5),
      environment: {
        LAKEHOUSE_BUCKET: this.lakehouseBucket.bucketName,
      },
    });

    // Generate Embeddings Lambda
    const generateEmbeddingsFn = new lambda.Function(this, 'GenerateEmbeddingsFunction', {
      runtime: lambda.Runtime.PYTHON_3_11,
      handler: 'index.handler',
      code: lambda.Code.fromAsset('../lambda/generate_embeddings'),
      timeout: cdk.Duration.minutes(5),
      environment: {
        EMBEDDING_MODEL: 'amazon.titan-embed-text-v2:0',
      },
    });

    generateEmbeddingsFn.addToRolePolicy(new iam.PolicyStatement({
      actions: ['bedrock:InvokeModel'],
      resources: ['*'],
    }));

    // Step Functions State Machine
    const processAssetTask = new tasks.LambdaInvoke(this, 'ProcessAsset', {
      lambdaFunction: processAssetFn,
      outputPath: '$.Payload',
    });

    const storeResultsTask = new tasks.LambdaInvoke(this, 'StoreResults', {
      lambdaFunction: storeResultsFn,
      outputPath: '$.Payload',
    });

    const generateEmbeddingsTask = new tasks.LambdaInvoke(this, 'GenerateEmbeddings', {
      lambdaFunction: generateEmbeddingsFn,
      outputPath: '$.Payload',
    });

    const definition = processAssetTask
      .next(storeResultsTask)
      .next(generateEmbeddingsTask);

    new sfn.StateMachine(this, 'MultiModalPipeline', {
      stateMachineName: 'multimodal-lakehouse-pipeline',
      definitionBody: sfn.DefinitionBody.fromChainable(definition),
      timeout: cdk.Duration.hours(1),
    });

    // Outputs
    new cdk.CfnOutput(this, 'BucketName', { value: this.lakehouseBucket.bucketName });
    new cdk.CfnOutput(this, 'DatabaseName', { value: 'lakehouse' });
  }
}
