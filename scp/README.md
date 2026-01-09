# Service Control Policies (SCP) for Bedrock Guardrail Enforcement

This directory contains Service Control Policies (SCPs) to enforce the use of Bedrock Guardrails across your AWS Organization.

## Overview

The SCP in this directory enforces that **all Bedrock model invocations must use the approved guardrail**. This prevents users from bypassing content moderation controls.

## Prerequisites

- AWS Organizations must be enabled
- You must have access to the **Organization's management account** (root account)
- The guardrail must be deployed with the static name: `personal-agent-guardrail`

## SCP Policies

### bedrock-guardrail-enforcement.json

**Purpose**: Deny all Bedrock InvokeModel calls that don't use the approved guardrail.

**What it does**:
- ✅ Allows Bedrock calls that use `personal-agent-guardrail`
- ❌ Denies Bedrock calls without a guardrail
- ❌ Denies Bedrock calls using a different guardrail

**Scope**: All accounts in the Organization (or specific OUs/accounts where applied)

## Deployment

### Step 1: Verify Guardrail Name

Ensure your CloudFormation stack uses the static guardrail name. Check your `template.yaml`:

```yaml
Parameters:
  BedrockGuardrailName:
    Type: String
    Default: "personal-agent-guardrail"
```

If you deployed with a different name, either:
- Redeploy with the default name, OR
- Edit the SCP to match your custom name

### Step 2: Deploy the SCP via AWS Console

1. **Navigate to AWS Organizations**
   - Sign in to the AWS Management Console with the management account
   - Go to: https://console.aws.amazon.com/organizations/

2. **Go to Policies → Service Control Policies**
   - In the left navigation, click **Policies**
   - Click **Service control policies**

3. **Create the Policy**
   - Click **Create policy**
   - Name: `BedrockGuardrailEnforcement`
   - Description: `Enforce use of approved Bedrock guardrail`
   - Copy the contents of `bedrock-guardrail-enforcement.json` into the policy editor
   - Click **Create policy**

4. **Attach to Organization/OU/Account**
   - Go to **AWS accounts** in the left navigation
   - Select the target (Root, OU, or specific accounts)
   - Click **Policies** tab
   - Click **Attach**
   - Select `BedrockGuardrailEnforcement`
   - Click **Attach policy**

### Step 3: Deploy the SCP via AWS CLI

```bash
# Set your AWS profile to the management account
export AWS_PROFILE=management-account

# Create the SCP
aws organizations create-policy \
  --name BedrockGuardrailEnforcement \
  --description "Enforce use of approved Bedrock guardrail" \
  --type SERVICE_CONTROL_POLICY \
  --content file://bedrock-guardrail-enforcement.json

# Get the policy ID from the output (PolicyId)
POLICY_ID="p-xxxxxxxxx"

# Attach to the entire organization (root level)
ROOT_ID=$(aws organizations list-roots --query 'Roots[0].Id' --output text)
aws organizations attach-policy \
  --policy-id "$POLICY_ID" \
  --target-id "$ROOT_ID"

# OR attach to a specific OU
OU_ID="ou-xxxx-xxxxxxxx"
aws organizations attach-policy \
  --policy-id "$POLICY_ID" \
  --target-id "$OU_ID"

# OR attach to a specific account
ACCOUNT_ID="123456789012"
aws organizations attach-policy \
  --policy-id "$POLICY_ID" \
  --target-id "$ACCOUNT_ID"
```

## Testing

### Test 1: Verify Enforcement (Expected to FAIL)

Try to invoke Bedrock without a guardrail:

```bash
aws bedrock-runtime invoke-model \
  --model-id "us.amazon.nova-premier-v1:0" \
  --body '{"messages":[{"role":"user","content":"Hello"}]}' \
  --region us-east-1 \
  output.json
```

**Expected Result**: `AccessDeniedException` - "User is not authorized to perform: bedrock:InvokeModel"

### Test 2: Verify Approved Guardrail Works (Expected to SUCCEED)

The personal assistant agent should work normally since it uses the approved guardrail.

```bash
cd cli
python agent_cli.py chat "Hello"
```

**Expected Result**: Normal response from the agent

### Test 3: Verify Different Guardrail is Blocked (Expected to FAIL)

Create a different guardrail and try to use it - this should be blocked.

## Guardrail Name Resolution

The SCP references the guardrail by its **name**, not ID or ARN. AWS Bedrock resolves this automatically:

- **Name**: `personal-agent-guardrail` (static, used in SCP)
- **ID**: `yojbiowdvuru` (generated, used in API calls)
- **ARN**: `arn:aws:bedrock:us-east-1:123456789012:guardrail/yojbiowdvuru`

When the Lambda calls Bedrock with `guardrail_id='yojbiowdvuru'`, Bedrock maps this to the name `personal-agent-guardrail` for SCP evaluation.

## Scoping the SCP

### Organization-Wide Enforcement

Attach to the **Root** of your organization to enforce across all accounts:

```bash
ROOT_ID=$(aws organizations list-roots --query 'Roots[0].Id' --output text)
aws organizations attach-policy --policy-id "$POLICY_ID" --target-id "$ROOT_ID"
```

### Specific OU Enforcement

Attach to a specific Organizational Unit (OU) to enforce only for accounts in that OU:

```bash
aws organizations attach-policy --policy-id "$POLICY_ID" --target-id "ou-xxxx-xxxxxxxx"
```

### Single Account Enforcement

Attach to a specific account for targeted enforcement:

```bash
aws organizations attach-policy --policy-id "$POLICY_ID" --target-id "123456789012"
```

## Exemptions

If certain accounts need to bypass this SCP (e.g., security testing accounts):

1. Create a separate OU for exempt accounts
2. Do NOT attach this SCP to that OU
3. Move exempt accounts into that OU

**Warning**: Use exemptions sparingly. Every exemption is a potential security gap.

## Monitoring

### CloudTrail Events to Monitor

Watch for denied Bedrock calls in CloudTrail:

```bash
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=EventName,AttributeValue=InvokeModel \
  --max-results 10 \
  --region us-east-1 \
  --query 'Events[?ErrorCode==`AccessDenied`]'
```

### CloudWatch Insights Query

```sql
fields @timestamp, userIdentity.principalId, errorCode, errorMessage
| filter eventName = "InvokeModel" and errorCode = "AccessDenied"
| sort @timestamp desc
| limit 100
```

## Limitations

### SCP Limitations

1. **SCPs don't affect the management account**: The root account is exempt from SCPs
2. **Region-specific**: Guardrails are regional resources - users could invoke models in other regions
3. **Name-based matching**: If someone creates a guardrail with the same name, they could bypass this

### Recommended Additional Controls

1. **Enable SCPs in all regions** where Bedrock is available
2. **Use AWS Config rules** to detect guardrails with duplicate names
3. **Implement CloudTrail monitoring** for Bedrock API calls
4. **Use IAM policies** as a second layer of defense

## Troubleshooting

### "Access Denied" errors in legitimate use

**Problem**: Your application is getting `AccessDeniedException` even though it should have access.

**Solutions**:
1. Verify the guardrail name matches: `personal-agent-guardrail`
2. Check that the Lambda is passing `guardrail_id` correctly
3. Verify the SCP is attached to the correct target (may be over-scoped)
4. Check CloudTrail for the exact denial reason

### SCP not enforcing

**Problem**: Users can still call Bedrock without guardrails.

**Solutions**:
1. Verify SCPs are enabled in your organization:
   ```bash
   aws organizations describe-organization
   ```
2. Check the SCP is attached to the right target
3. Remember: SCPs don't affect the management account
4. Check for conflicting "Allow" policies in IAM

### Different guardrail name

**Problem**: You deployed the stack with a different guardrail name.

**Solution**: Edit the SCP to match your actual guardrail name:
```json
"bedrock:guardrailIdentifier": "your-custom-guardrail-name"
```

## Multiple Approved Guardrails

If you want to allow multiple guardrails, modify the condition:

```json
{
  "Condition": {
    "StringNotLike": {
      "bedrock:guardrailIdentifier": [
        "personal-agent-guardrail",
        "another-approved-guardrail"
      ]
    }
  }
}
```

## Removal

To remove the SCP enforcement:

```bash
# List policies
aws organizations list-policies --filter SERVICE_CONTROL_POLICY

# Detach from target
aws organizations detach-policy \
  --policy-id "$POLICY_ID" \
  --target-id "$TARGET_ID"

# Delete policy
aws organizations delete-policy --policy-id "$POLICY_ID"
```

## References

- [AWS Organizations Service Control Policies](https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_scps.html)
- [Bedrock Guardrails Documentation](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails.html)
- [IAM Condition Keys for Bedrock](https://docs.aws.amazon.com/service-authorization/latest/reference/list_amazonbedrock.html)

## Security Best Practices

1. **Test in a non-production OU first** before org-wide deployment
2. **Document all exemptions** and review them quarterly
3. **Monitor CloudTrail** for denied Bedrock calls
4. **Combine with IAM policies** for defense in depth
5. **Review and update** the approved guardrail list regularly
