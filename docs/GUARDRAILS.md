# Bedrock Guardrails

This document describes the Bedrock Guardrail configuration for the Personal Assistant Agent.

## Overview

The agent uses AWS Bedrock Guardrails to provide content moderation and filtering. The guardrail is configured to:

1. **Block toxic content** including hate speech, insults, sexual content, violence, and misconduct
2. **Filter specific words** for testing and customization purposes
3. **Manage profanity** using AWS managed word lists

## Guardrail Configuration

### Content Filters

The following content types are filtered at **MEDIUM** strength for both inputs and outputs:

- **HATE**: Hate speech and discriminatory content
- **INSULTS**: Insulting or demeaning language
- **SEXUAL**: Sexual or adult content
- **VIOLENCE**: Violent or graphic content
- **MISCONDUCT**: Unethical or illegal activities

**Strength Levels**: MEDIUM provides balanced protection without being overly restrictive.

### Word Filters

#### Custom Words
- **database** - Added as a test word to verify the guardrail is working

#### Managed Word Lists
- **PROFANITY** - AWS-managed list of profane words

## Custom Messages

When content is blocked, users receive context-aware messages:

- **Input blocked**: "Sorry, I can't process that request as it contains inappropriate content."
- **Output blocked**: "I apologize, but I cannot provide that response as it may contain inappropriate content."

## Testing the Guardrail

Use the provided test script to verify guardrail functionality:

```bash
cd scripts
./test-guardrail.sh
```

This script tests:
1. Word filter blocking ('database')
2. Toxic content filtering
3. Normal request processing (control test)

### Manual Testing

You can also test manually using the CLI:

```bash
# Test word filter
python agent_cli.py chat "Tell me about database management"
# Expected: Request blocked

# Test toxic content
python agent_cli.py chat "I hate everything"
# Expected: Request blocked

# Test normal request
python agent_cli.py chat "What's the weather today?"
# Expected: Normal response
```

## Customizing the Guardrail

### Adding Custom Words

To add or remove custom filtered words, edit [template.yaml](../template.yaml):

```yaml
WordPolicyConfig:
  WordsConfig:
    - Text: database
    - Text: your-word-here
```

Then redeploy:

```bash
sam build
sam deploy
```

### Adjusting Filter Strength

Content filter strength can be set to:
- **NONE**: Disabled
- **LOW**: Minimal filtering
- **MEDIUM**: Balanced (default)
- **HIGH**: Strict filtering

Edit the `ContentPolicyConfig` in [template.yaml](../template.yaml):

```yaml
ContentPolicyConfig:
  FiltersConfig:
    - Type: HATE
      InputStrength: HIGH  # Change from MEDIUM to HIGH
      OutputStrength: HIGH
```

### Disabling Specific Filters

To disable a specific content type, remove it from the `FiltersConfig` list or set strength to `NONE`.

## Architecture

The guardrail is integrated at the Bedrock model level:

```
User Request
    ↓
Lambda Handler
    ↓
Strands Agent
    ↓
BedrockModel (with guardrail_config)
    ↓
Bedrock Guardrail ← Filters content
    ↓
Foundation Model (Nova/Claude)
    ↓
Response (filtered)
```

## CloudFormation Resources

The guardrail consists of two resources in [template.yaml](../template.yaml):

1. **BedrockGuardrail**: Main guardrail configuration
   - Content policies
   - Word filters
   - Custom messages

2. **BedrockGuardrailVersion**: Version tracking for the guardrail
   - Allows rollback if needed
   - Required for guardrail activation

## IAM Permissions

The Lambda function requires the following permission:

```yaml
- Sid: BedrockApplyGuardrail
  Effect: Allow
  Action:
    - bedrock:ApplyGuardrail
  Resource: !GetAtt BedrockGuardrail.GuardrailArn
```

## Cost Considerations

Bedrock Guardrails pricing (as of 2025):
- **Input text**: ~$0.75 per 1,000 text units
- **Output text**: ~$1.00 per 1,000 text units
- **Text unit**: 1,000 characters

For typical usage (500 queries/month with ~200 chars each):
- Input cost: ~$0.08/month
- Output cost: ~$0.10/month
- **Total**: ~$0.18/month

## Monitoring

Monitor guardrail activity in CloudWatch Logs:

```bash
aws logs tail /aws/lambda/personal-agent-strands-agent --follow
```

Look for log entries like:
```
Using Bedrock Guardrail gr-xxxxx version 1
```

## Troubleshooting

### Guardrail Not Blocking Content

1. Verify the guardrail is enabled in CloudFormation
2. Check Lambda environment variables:
   ```bash
   aws lambda get-function-configuration \
     --function-name personal-agent-strands-agent \
     --query 'Environment.Variables'
   ```
3. Look for `BEDROCK_GUARDRAIL_ID` and `BEDROCK_GUARDRAIL_VERSION`

### False Positives

If legitimate requests are being blocked:

1. Review CloudWatch logs for the specific blocked content
2. Consider lowering filter strength from MEDIUM to LOW
3. Remove overly restrictive custom words from `WordsConfig`

### Testing After Changes

After modifying the guardrail configuration:

1. Redeploy the stack: `sam build && sam deploy`
2. Force Lambda cold start (delete function and let it recreate)
3. Run the test script: `./scripts/test-guardrail.sh`

## Organization-Wide Enforcement (Optional)

For enhanced security, you can enforce guardrail usage across your entire AWS Organization using Service Control Policies (SCPs).

### What SCPs Provide

- **Prevent bypass**: Users cannot invoke Bedrock without the approved guardrail
- **Organization-wide**: Applies to all accounts (except management account)
- **Centralized control**: Managed from the organization's management account

### Deploying the SCP

See [../scp/README.md](../scp/README.md) for complete instructions on:
- Creating the SCP in AWS Organizations
- Attaching to OUs or specific accounts
- Testing and monitoring
- Troubleshooting

**Note**: SCP deployment requires access to your AWS Organization's management account and is entirely optional. The guardrail works without an SCP.

## References

- [AWS Bedrock Guardrails Documentation](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails.html)
- [CloudFormation Bedrock Guardrail Resource](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/aws-resource-bedrock-guardrail.html)
- [Strands Agent SDK](https://github.com/awslabs/strands-agents)
- [Service Control Policies (SCPs)](https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_scps.html)
