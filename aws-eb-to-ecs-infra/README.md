# AWS ECS with EventBridge CDK Project

This CDK project creates an AWS infrastructure with:
- ECS Fargate Service and Task Definition
- Custom EventBridge Event Bus
- EventBridge Rule that triggers ECS tasks from custom events

## Prerequisites

- Python 3.8 or later
- AWS CLI configured with appropriate credentials
- AWS CDK CLI installed (`npm install -g aws-cdk`)
- Docker (for building container images)

## Setup

1. Create and activate a virtual environment:
```bash
python3 -m venv .venv
source .venv/bin/activate  # On Linux/Mac
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Bootstrap CDK (if you haven't already):
replace your AWS account id
```bash
cdk bootstrap aws://012345678901/us-west-2
```

## Before Deployment

### Update the ECR Image URI

In `stacks/ecs_eventbridge_stack.py`, update the container image URI on line ~123:

```python
image=ecs.ContainerImage.from_registry(
    "012345678901.dkr.ecr.us-west-2.amazonaws.com/your-ecr-image-name:latest"
),
```

Replace `your-ecr-image-name:latest` with your actual ECR repository name and tag.


## Deployment

1. Synthesize the CloudFormation template:
```bash
cdk synth
```

2. Deploy the stack:
```bash
cdk deploy
```

## Testing the EventBridge Integration

Once deployed, you can test the EventBridge rule by sending a test event:

```bash
aws events put-events \
  --entries '[
    {
      "Source": "your.custom.event.source",
      "DetailType": "Pipeline Trigger",
      "Detail": "{\"partitionId\": \"test-partition-123\", \"runId\": \"run-456\"}",
      "EventBusName": "your-event-bus-name"
    }
  ]' \
  --region us-west-2
```

This will trigger your ECS task, and the `partitionId` and `runId` values will be passed as environment variables (`PARTITION_ID` and `RUN_ID`) to your container.

## Architecture

- **VPC**: New VPC with public and private subnets across 2 AZs
- **ECS Cluster**: Uses an existing cluster (`your-ecs-cluster`)
- **ECS Service**: Fargate service running in private subnets
- **Task Definition**: 0.25 vCPU, 512 MB memory
- **Event Bus**: Custom event bus named `your-custom-event-bus`
- **EventBridge Rule**: Listens for events with `partitionId` and `runId` fields

## Customization

### Environment Variables
Modify the environment variables in `create_task_definition()` method.

### Resource Sizing
Adjust CPU and memory in the `FargateTaskDefinition`:
```python
memory_limit_mib=512,  # Change as needed
cpu=256,               # Change as needed
```

### S3 Permissions
The task role includes S3 read permissions. Restrict to specific buckets by modifying the IAM policy in `create_task_definition()`.

### Event Pattern
Modify the event pattern in `create_eventbridge_rule()` to match your specific event structure.

## Cleanup

To destroy all resources:
```bash
cdk destroy
```

## Useful CDK Commands

- `cdk ls` - List all stacks
- `cdk synth` - Synthesize CloudFormation template
- `cdk deploy` - Deploy stack
- `cdk diff` - Compare deployed stack with current state
- `cdk destroy` - Remove all resources
