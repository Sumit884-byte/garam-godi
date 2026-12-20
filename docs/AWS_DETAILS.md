# AWS details

Everything the deploy creates, what it may do, and how to check it. The source of truth is `infra/template.yaml`. Region: `us-east-1`. Stack: `garam-godi`.

The person has full access to their own AWS account, so you can run every step below for them from the CLI. Even so:

- Touch only the `garam-godi` stack and the resources listed here. Leave everything else in the account alone.
- Show them the `--check` result and get their OK before the first deploy, and before deleting anything.
- Never write access keys into a file, a command you save, the web app or git. The CLI sign-in is enough.

## Resources

| Resource | Name | Notes |
|---|---|---|
| DynamoDB table | `GaramGodi-Households` | Key `pk` (`HH#1`). On-demand billing |
| DynamoDB table | `GaramGodi-CheckIns` | Keys `pk` (`HH#1`), `sk` (ISO time, IST). On-demand |
| DynamoDB table | `GaramGodi-Sessions` | Key `pk`. Holds `SESSION#id` and `COLD#date`. Expiry attribute `ttl` |
| SNS topic | `GaramGodi-ASHA` | Alerts for the ASHA worker |
| Lambda | `ApiFunction` | Python 3.13, 256 MB, 15 s |
| Lambda | `CheckinAgentFunction` | Python 3.13, 1024 MB, 29 s. Strands and Bedrock |
| Lambda | `ColdNightFunction` | Python 3.13, 256 MB, 15 s. `cron(30 12 * * ? *)` = 18:00 IST |
| Lambda | `AshaDigestFunction` | Python 3.13, 256 MB, 15 s. `cron(30 15 * * ? *)` = 21:00 IST |
| API Gateway HTTP API | `garam-godi` | Stage `$default`, auto-deploy, 10 requests a second, burst 20 |
| Amplify app | `garam-godi` | Branch `main`, uploaded by the script, not linked to GitHub |
| S3 bucket | `garam-godi-artifacts-<account>-us-east-1` | Lambda code. Created by the script, outside the stack |
| IAM roles | One per Lambda | Created by the stack |

Lambda and role names get a `garam-godi-` prefix and a random ending. There are no always-on servers: everything is billed by use.

## What each Lambda role may do

Each role also has the standard permission to write its own CloudWatch logs.

| Function | Permissions |
|---|---|
| `ApiFunction` | Read Households and CheckIns (`GetItem`, `Query`, `Scan`). `GetItem` and `PutItem` on Sessions |
| `CheckinAgentFunction` | `bedrock:InvokeModel` and `bedrock:InvokeModelWithResponseStream` on Anthropic Claude models. `GetItem`, `Scan` on Households. `PutItem`, `Query` on CheckIns. `GetItem`, `PutItem` on Sessions. `sns:Publish`, `sns:ListSubscriptionsByTopic` on the topic |
| `ColdNightFunction` | `Scan` on Households. `PutItem` on Sessions |
| `AshaDigestFunction` | `Scan` on Households. `Query` on CheckIns. `sns:Publish`, `sns:ListSubscriptionsByTopic` on the topic |

## Settings

| Variable | Value | Set by |
|---|---|---|
| `AWS_REGION` | `us-east-1` | `.env.example` |
| `HOUSEHOLDS_TABLE`, `CHECKINS_TABLE`, `SESSIONS_TABLE` | The table names above | `.env.example` |
| `BEDROCK_MODEL_ID` | `anthropic.claude-haiku-5-5` | `.env.example` |
| `SNS_TOPIC_ARN`, `VITE_API_BASE_URL` | Filled in after the first deploy | `infra/deploy.py` |
| `AGENT_MODE` | Not set. `fallback` on the Lambda forces the scripted questions | Optional |

The template passes the table, topic and model settings to the Lambdas. The code adds `us.` in front of the model ID, because Claude on `bedrock-runtime` is called through an inference profile.

## Before the deploy: check Bedrock

```
aws sts get-caller-identity
aws bedrock get-foundation-model-availability --model-id anthropic.claude-haiku-5-5 --region us-east-1
aws bedrock list-inference-profiles --region us-east-1 --query "inferenceProfileSummaries[?contains(inferenceProfileId, 'haiku')].inferenceProfileId"
```

The real test is one short call, which costs almost nothing:

```
aws bedrock-runtime converse --model-id us.anthropic.claude-haiku-5-5 --region us-east-1 --messages "role=user,content=[{text=Hello}]" --inference-config maxTokens=500
```

If access is denied, the person opens **Bedrock > Model access** in the console and enables Claude Haiku 5.5. Anthropic models may ask for a short use-case form. They should fill it in themselves, because it describes their own use. The deploy does not have to wait: until access works, the app uses the scripted questions.

## After the deploy: check each part

```
aws cloudformation describe-stacks --stack-name garam-godi --region us-east-1 --query "Stacks[0].Outputs"
aws cloudformation describe-stack-resources --stack-name garam-godi --region us-east-1 --query "StackResources[].[LogicalResourceId,PhysicalResourceId,ResourceStatus]" --output table
aws sns list-subscriptions-by-topic --topic-arn <TopicArn output> --region us-east-1
```

- **API:** `GET <ApiUrl>/dashboard` returns counts for 12 households.
- **Alerts:** the subscription shows an ARN, not `PendingConfirmation`. To test, finish a RED check-in in the web app.
- **Agent logs:** take the physical name of `CheckinAgentFunction` from the second command, then run `aws logs tail /aws/lambda/<name> --since 15m --region us-east-1`. In Git Bash on Windows, put `MSYS_NO_PATHCONV=1` in front.
- **Failed deploy:** `aws cloudformation describe-stack-events --stack-name garam-godi --region us-east-1`. The earliest `CREATE_FAILED` row has the real reason.

Use email for the alerts. SMS to India needs the account to leave the SNS SMS sandbox, plus sender registration, which will not be done in time.

## Remove everything

Ask the person first. Then:

1. `aws cloudformation delete-stack --stack-name garam-godi --region us-east-1`
2. Delete the three `GaramGodi-*` tables and the SNS topic. The stack keeps these on purpose.
3. Empty and delete the `garam-godi-artifacts-*` bucket.
4. Delete the `/aws/lambda/garam-godi-*` log groups.
