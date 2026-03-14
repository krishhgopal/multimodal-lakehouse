#!/usr/bin/env node
import 'source-map-support/register';
import * as cdk from 'aws-cdk-lib';
import { LakehouseStack } from '../lib/lakehouse-stack';

const app = new cdk.App();

new LakehouseStack(app, 'MultiModalLakehouseStack', {
  env: {
    account: process.env.CDK_DEFAULT_ACCOUNT,
    region: process.env.CDK_DEFAULT_REGION || 'us-east-1',
  },
  description: 'Multi-Modal Data Lakehouse with Bedrock Data Automation and Iceberg',
});
