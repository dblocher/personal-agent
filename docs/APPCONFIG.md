# AWS AppConfig Integration

The Personal Assistant Agent uses AWS AppConfig to externalize the Bedrock foundation model version. This allows you to change the model being used without redeploying code.

## Architecture

### Components

1. **AppConfig Application**: `<stack-name>-config`
2. **AppConfig Environment**: `prod`
3. **Configuration Profile**: `bedrock-model-id`
4. **Lambda Integration**: Agent Lambda reads model ID from AppConfig at startup

### How It Works

```
┌─────────────────────────────────────────┐
│   AWS AppConfig                         │
│                                         │
│   Application: personal-agent-config    │
│   Environment: prod                     │
│   Profile: bedrock-model-id             │
│   Value: "us.amazon.nova-premier-v1:0"  │
└───────────────┬─────────────────────────┘
                │
                │ GetLatestConfiguration API
                │ (cached for 60 seconds)
                │
┌───────────────▼─────────────────────────┐
│   Strands Agent Lambda                  │
│                                         │
│   - Reads model ID on cold start        │
│   - Caches for 60 seconds               │
│   - Falls back to env var if failure    │
└─────────────────────────────────────────┘
```

## Deployment

When you deploy the stack with SAM, you can specify the initial model ID:

```bash
sam deploy \
  --parameter-overrides \
    BedrockModelId=us.amazon.nova-premier-v1:0
```

If not specified, it defaults to `us.amazon.nova-premier-v1:0`.

## Updating the Model Version

### Option 1: Using the Helper Script (Recommended)

```bash
cd scripts
./update-bedrock-model.sh
```

The script will:
1. Fetch current AppConfig IDs from stack outputs
2. Show you the current model ID
3. Prompt for the new model ID
4. Create a new configuration version
5. Deploy it immediately (AppConfig.AllAtOnce strategy)
6. Wait for deployment to complete

**Example Session**:
```
$ ./update-bedrock-model.sh

================================================
Bedrock Model ID Update
================================================

This script will update the Bedrock model ID in AWS AppConfig.
Stack: personal-agent
Region: us-east-1

Fetching AppConfig configuration from stack outputs...
✓ AppConfig Application ID: abc123
✓ AppConfig Environment ID: def456
✓ Configuration Profile ID: ghi789

Fetching current model ID...
Current model ID: us.amazon.nova-premier-v1:0

Enter new Bedrock model ID (or press Enter to keep current):
Examples:
  - us.amazon.nova-premier-v1:0
  - us.anthropic.claude-3-5-sonnet-20241022-v2:0
  - anthropic.claude-sonnet-4-5-20250929-v1:0
us.anthropic.claude-3-5-sonnet-20241022-v2:0

Creating new configuration version...
✓ Created configuration version: 2

Deploying new configuration (immediate rollout)...
✓ Deployment started: #1

Waiting for deployment to complete...
  Status: DEPLOYING
  Status: DEPLOYING
✓ Deployment completed successfully!

✓ Bedrock model ID updated successfully!

New model ID: us.anthropic.claude-3-5-sonnet-20241022-v2:0
```

### Option 2: Manual AWS CLI Commands

```bash
# Set variables
APP_ID="your-app-id"
ENV_ID="your-env-id"
PROFILE_ID="your-profile-id"
NEW_MODEL="us.anthropic.claude-3-5-sonnet-20241022-v2:0"

# Create new configuration version
VERSION=$(aws appconfig create-hosted-configuration-version \
    --application-id "$APP_ID" \
    --configuration-profile-id "$PROFILE_ID" \
    --content "$NEW_MODEL" \
    --content-type "text/plain" \
    --query "VersionNumber" \
    --output text)

# Deploy the new version
aws appconfig start-deployment \
    --application-id "$APP_ID" \
    --environment-id "$ENV_ID" \
    --configuration-profile-id "$PROFILE_ID" \
    --configuration-version "$VERSION" \
    --deployment-strategy-id "AppConfig.AllAtOnce" \
    --description "Update Bedrock model"
```

### Option 3: AWS Console

1. Go to AWS AppConfig console
2. Navigate to your application: `<stack-name>-config`
3. Select environment: `prod`
4. Select configuration profile: `bedrock-model-id`
5. Click "Create hosted configuration version"
6. Enter new model ID as plain text
7. Click "Start deployment"
8. Select deployment strategy: `AppConfig.AllAtOnce`

## Available Bedrock Models

### Amazon Nova Models (via Cross-Region Inference Profiles)
- `us.amazon.nova-premier-v1:0` - Most capable, slower, higher cost
- `us.amazon.nova-pro-v1:0` - Balanced performance
- `us.amazon.nova-lite-v1:0` - Fastest, lowest cost

### Anthropic Claude Models (via Cross-Region Inference Profiles)
- `us.anthropic.claude-3-5-sonnet-20241022-v2:0` - Claude 3.5 Sonnet v2
- `us.anthropic.claude-3-5-haiku-20241022-v1:0` - Claude 3.5 Haiku (fastest)

### Direct Foundation Models (region-specific)
- `anthropic.claude-sonnet-4-5-20250929-v1:0` - Claude Sonnet 4.5 (latest)
- `anthropic.claude-3-5-sonnet-20241022-v2:0` - Claude 3.5 Sonnet v2
- `anthropic.claude-3-5-haiku-20241022-v1:0` - Claude 3.5 Haiku

**Note**: Cross-region inference profiles (prefix `us.`) provide better availability and automatic failover across regions.

## When Changes Take Effect

### Caching Behavior

1. **AppConfig Client Cache**: 60 seconds in `appconfig_helper.py`
2. **Lambda Container Reuse**: Model ID is loaded once per Lambda cold start
3. **Effective Delay**: New model ID takes effect on next Lambda cold start (after AppConfig cache expires)

### Forcing Immediate Update

To force the Lambda to pick up the new model ID immediately:

```bash
# Toggle Lambda memory to invalidate all warm containers
FUNCTION_NAME="<stack-name>-strands-agent"

# Increase memory
aws lambda update-function-configuration \
    --function-name "$FUNCTION_NAME" \
    --memory-size 2048

# Wait for update to complete
sleep 10

# Restore original memory
aws lambda update-function-configuration \
    --function-name "$FUNCTION_NAME" \
    --memory-size 1024
```

This invalidates all warm Lambda containers, forcing cold starts with the new configuration.

## Fallback Behavior

If AppConfig retrieval fails for any reason:

1. **First Fallback**: Environment variable `BEDROCK_MODEL_ID`
2. **Second Fallback**: Hardcoded default `us.amazon.nova-premier-v1:0`

This ensures the agent continues functioning even if AppConfig is unavailable.

## Cost Considerations

### AppConfig Costs

- **Configuration requests**: $0.08 per 10,000 requests
- **With 60-second cache**: ~1 request per Lambda cold start
- **Estimated monthly cost**: < $0.10 (assuming 1000 cold starts/month)

### Model Costs

Different models have different costs. See [AWS Bedrock Pricing](https://aws.amazon.com/bedrock/pricing/) for details.

**Example** (prices as of 2024):
- **Nova Premier**: $3.00 per 1M input tokens, $12.00 per 1M output tokens
- **Nova Pro**: $0.80 per 1M input tokens, $3.20 per 1M output tokens
- **Claude 3.5 Sonnet**: $3.00 per 1M input tokens, $15.00 per 1M output tokens
- **Claude 3.5 Haiku**: $0.80 per 1M input tokens, $4.00 per 1M output tokens

Choose your model based on your latency, quality, and cost requirements.

## Monitoring

### CloudWatch Logs

Check Lambda logs for AppConfig retrieval:

```bash
aws logs filter-log-events \
    --log-group-name /aws/lambda/<stack-name>-strands-agent \
    --filter-pattern "AppConfig" \
    --limit 20
```

Look for log messages like:
```
Retrieved config from AppConfig: personal-agent/prod/bedrock-model-id = us.amazon.nova-premier-v1:0
```

### Verify Current Configuration

```bash
# Get stack outputs
aws cloudformation describe-stacks \
    --stack-name <stack-name> \
    --query "Stacks[0].Outputs[?OutputKey=='AppConfigApplicationId'].OutputValue" \
    --output text

# Start session and get current value
APP_ID="your-app-id"
ENV_ID="your-env-id"
PROFILE_ID="your-profile-id"

TOKEN=$(aws appconfig start-configuration-session \
    --application-identifier "$APP_ID" \
    --environment-identifier "$ENV_ID" \
    --configuration-profile-identifier "$PROFILE_ID" \
    --query "InitialConfigurationToken" \
    --output text)

aws appconfig get-latest-configuration \
    --configuration-token "$TOKEN" \
    /dev/stdout
```

## Troubleshooting

### Issue: Lambda not picking up new model

**Symptoms**: Agent still using old model after AppConfig update

**Solutions**:
1. Check AppConfig deployment status (must be "COMPLETE")
2. Wait for AppConfig cache to expire (60 seconds)
3. Force Lambda cold start via memory toggle
4. Check CloudWatch logs for AppConfig retrieval errors

### Issue: AppConfig permission denied

**Symptoms**: Lambda logs show "AccessDeniedException" for AppConfig

**Solution**: Verify IAM policy in `template.yaml` includes:
```yaml
- Sid: AppConfigGetConfiguration
  Effect: Allow
  Action:
    - appconfig:StartConfigurationSession
    - appconfig:GetLatestConfiguration
  Resource:
    - !Sub arn:aws:appconfig:${AWS::Region}:${AWS::AccountId}:application/${AppConfigApplication}
    - !Sub arn:aws:appconfig:${AWS::Region}:${AWS::AccountId}:application/${AppConfigApplication}/environment/${AppConfigEnvironment}
    - !Sub arn:aws:appconfig:${AWS::Region}:${AWS::AccountId}:application/${AppConfigApplication}/configurationprofile/${BedrockModelConfigProfile}
```

### Issue: Bedrock model not found

**Symptoms**: Lambda logs show "ValidationException: Could not resolve the foundation model"

**Solution**:
1. Verify model ID is correct and available in your region
2. Check Bedrock model access in AWS console
3. For cross-region profiles, use `us.` prefix
4. Request model access if not yet enabled

## Best Practices

1. **Test in development first**: Update AppConfig in a dev stack before production
2. **Monitor after changes**: Watch CloudWatch logs for errors after model updates
3. **Use cross-region profiles**: Better availability with `us.` prefix models
4. **Document model changes**: Keep a log of when and why you changed models
5. **Cost awareness**: Monitor Bedrock costs when switching to more expensive models
6. **Gradual rollout**: For production, consider using AppConfig deployment strategies with rollback
