#!/bin/bash
# Script to update OpenWeather API key in AWS Secrets Manager

set -e

# Prompt for stack name if not set
if [ -z "$STACK_NAME" ]; then
    echo "Enter your CloudFormation stack name (default: personal-agent):"
    read -r STACK_NAME_INPUT
    STACK_NAME="${STACK_NAME_INPUT:-personal-agent}"
fi

AWS_REGION="${AWS_REGION:-us-east-1}"

echo "================================================"
echo "OpenWeather API Key Setup"
echo "================================================"
echo ""
echo "This script will update the OpenWeather API key in AWS Secrets Manager."
echo "Stack: $STACK_NAME"
echo "Region: $AWS_REGION"
echo ""

# Check if secret exists
SECRET_NAME="${STACK_NAME}/openweather-api-key"

echo "Checking if secret exists..."
if aws secretsmanager describe-secret --secret-id "$SECRET_NAME" --region "$AWS_REGION" >/dev/null 2>&1; then
    echo "✓ Secret found: $SECRET_NAME"
else
    echo "✗ Secret not found. It should be created during deployment."
    echo "  Make sure you've deployed the stack first."
    exit 1
fi

echo ""
echo "Enter your OpenWeather API key:"
echo "(Get one for free at: https://openweathermap.org/api)"
read -r API_KEY

if [ -z "$API_KEY" ]; then
    echo "Error: API key cannot be empty"
    exit 1
fi

echo ""
echo "Updating secret..."

# Create JSON secret string
SECRET_JSON=$(jq -n --arg key "$API_KEY" '{api_key: $key}')

# Update the secret
aws secretsmanager update-secret \
    --secret-id "$SECRET_NAME" \
    --secret-string "$SECRET_JSON" \
    --region "$AWS_REGION"

echo ""
echo "✓ OpenWeather API key updated successfully!"
echo ""
echo "You can verify the secret with:"
echo "  aws secretsmanager get-secret-value --secret-id $SECRET_NAME --region $AWS_REGION"
