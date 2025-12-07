#!/bin/bash
# Script to update Bedrock model ID in AWS AppConfig

set -e

# Prompt for stack name if not set
if [ -z "$STACK_NAME" ]; then
    echo "Enter your CloudFormation stack name (default: personal-agent):"
    read -r STACK_NAME_INPUT
    STACK_NAME="${STACK_NAME_INPUT:-personal-agent}"
fi

AWS_REGION="${AWS_REGION:-us-east-1}"

echo "================================================"
echo "Bedrock Model ID Update"
echo "================================================"
echo ""
echo "This script will update the Bedrock model ID in AWS AppConfig."
echo "Stack: $STACK_NAME"
echo "Region: $AWS_REGION"
echo ""

# Get AppConfig IDs from stack outputs
echo "Fetching AppConfig configuration from stack outputs..."

APP_ID=$(aws cloudformation describe-stacks \
    --stack-name "$STACK_NAME" \
    --region "$AWS_REGION" \
    --query "Stacks[0].Outputs[?OutputKey=='AppConfigApplicationId'].OutputValue" \
    --output text)

ENV_ID=$(aws cloudformation describe-stacks \
    --stack-name "$STACK_NAME" \
    --region "$AWS_REGION" \
    --query "Stacks[0].Outputs[?OutputKey=='AppConfigEnvironmentId'].OutputValue" \
    --output text)

PROFILE_ID=$(aws cloudformation describe-stacks \
    --stack-name "$STACK_NAME" \
    --region "$AWS_REGION" \
    --query "Stacks[0].Outputs[?OutputKey=='BedrockModelConfigProfileId'].OutputValue" \
    --output text)

if [ -z "$APP_ID" ] || [ -z "$ENV_ID" ] || [ -z "$PROFILE_ID" ]; then
    echo "Error: Could not retrieve AppConfig IDs from stack outputs."
    echo "Make sure the stack is deployed and has AppConfig resources."
    exit 1
fi

echo "✓ AppConfig Application ID: $APP_ID"
echo "✓ AppConfig Environment ID: $ENV_ID"
echo "✓ Configuration Profile ID: $PROFILE_ID"
echo ""

# Get current model ID
echo "Fetching current model ID..."

# Get the latest version number
LATEST_VERSION=$(aws appconfig list-hosted-configuration-versions \
    --application-id "$APP_ID" \
    --configuration-profile-id "$PROFILE_ID" \
    --region "$AWS_REGION" \
    --query "Items[0].VersionNumber" \
    --output text 2>/dev/null || echo "1")

# Create temp file for config content
TEMP_FILE=$(mktemp)
aws appconfig get-hosted-configuration-version \
    --application-id "$APP_ID" \
    --configuration-profile-id "$PROFILE_ID" \
    --version-number "$LATEST_VERSION" \
    --region "$AWS_REGION" \
    "$TEMP_FILE" >/dev/null 2>&1

CURRENT_MODEL=$(cat "$TEMP_FILE" 2>/dev/null || echo "us.amazon.nova-premier-v1:0")
rm -f "$TEMP_FILE"

echo "Current model ID: $CURRENT_MODEL"
echo ""

# Prompt for new model ID
echo "Enter new Bedrock model ID (or press Enter to keep current):"
echo "Examples:"
echo "  - us.amazon.nova-premier-v1:0"
echo "  - us.anthropic.claude-3-5-sonnet-20241022-v2:0"
echo "  - anthropic.claude-sonnet-4-5-20250929-v1:0"
read -r NEW_MODEL

if [ -z "$NEW_MODEL" ]; then
    echo "No changes made."
    exit 0
fi

echo ""
echo "Creating new configuration version..."

# Create new hosted configuration version
VERSION_NUMBER=$(aws appconfig create-hosted-configuration-version \
    --application-id "$APP_ID" \
    --configuration-profile-id "$PROFILE_ID" \
    --content "$NEW_MODEL" \
    --content-type "text/plain" \
    --region "$AWS_REGION" \
    --query "VersionNumber" \
    --output text)

echo "✓ Created configuration version: $VERSION_NUMBER"
echo ""

# Deploy the new configuration
echo "Deploying new configuration (immediate rollout)..."

DEPLOYMENT_NUMBER=$(aws appconfig start-deployment \
    --application-id "$APP_ID" \
    --environment-id "$ENV_ID" \
    --configuration-profile-id "$PROFILE_ID" \
    --configuration-version "$VERSION_NUMBER" \
    --deployment-strategy-id "AppConfig.AllAtOnce" \
    --description "Update Bedrock model to $NEW_MODEL" \
    --region "$AWS_REGION" \
    --query "DeploymentNumber" \
    --output text)

echo "✓ Deployment started: #$DEPLOYMENT_NUMBER"
echo ""

# Wait for deployment to complete
echo "Waiting for deployment to complete..."
while true; do
    DEPLOYMENT_STATE=$(aws appconfig get-deployment \
        --application-id "$APP_ID" \
        --environment-id "$ENV_ID" \
        --deployment-number "$DEPLOYMENT_NUMBER" \
        --region "$AWS_REGION" \
        --query "State" \
        --output text)

    if [ "$DEPLOYMENT_STATE" = "COMPLETE" ]; then
        echo "✓ Deployment completed successfully!"
        break
    elif [ "$DEPLOYMENT_STATE" = "ROLLED_BACK" ]; then
        echo "✗ Deployment was rolled back"
        exit 1
    fi

    echo "  Status: $DEPLOYMENT_STATE"
    sleep 2
done

echo ""
echo "✓ Bedrock model ID updated successfully!"
echo ""
echo "New model ID: $NEW_MODEL"
echo ""
echo "Note: Lambda functions will pick up the new model ID on their next cold start."
echo "To force an immediate update, you can toggle the Lambda memory setting:"
echo "  aws lambda update-function-configuration --function-name $STACK_NAME-strands-agent --memory-size 2048 --region $AWS_REGION"
echo "  aws lambda update-function-configuration --function-name $STACK_NAME-strands-agent --memory-size 1024 --region $AWS_REGION"
