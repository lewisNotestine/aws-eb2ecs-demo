# EventBridge to ECS Worker Service

A Python-based AWS ECS Fargate worker that processes EventBridge events. This service is triggered automatically by EventBridge rules and scales out in response to incoming events.

![example ECS Log output](image.png)

## Architecture

```
EventBridge Event → EventBridge Rule → ECS Fargate Task (This Worker)
```

- **Event Source**: `your.custom.event.source`
- **Event Pattern**: Events containing `runId` and `partitionId` fields
- **Compute**: AWS ECS Fargate (serverless containers)
- **Scaling**: Automatic - one task per event


## Quick Start

### Prerequisites

- AWS Account with:
  - Existing ECS Fargate Cluster
  - Existing EventBridge Event Bus
  - VPC with subnets (public or private with NAT)

- AWS CLI configured

All of these prerequisites are set up by deploying the AWS CDK stack in the [aws-eb-to-ecs-infra](../aws-eb-to-ecs-infra/) folder.

### 1. Build and Push Docker Image

see [Makefile](Makefile) for details.

### 3. Test the Worker

Send a test event to EventBridge:

```bash
aws events put-events --entries '[
  {
    "Source": "your.custom.event.source",
    "DetailType": "Test Event",
    "Detail": "{\"runId\": \"test-run-123\", \"partitionId\": \"div-456\", \"message\": \"Hello from test event\"}"
  }
]'
```


## Event Format

The worker expects events with this structure:

```json
{
  "version": "0",
  "id": "event-id",
  "detail-type": "Your Event Type",
  "source": "your.custom.event.source",
  "account": "123456789012",
  "time": "2025-12-01T12:00:00Z",
  "region": "us-east-1",
  "detail": {
    "runId": "run-123",
    "partitionId": "partition-456",
    "additionalField": "any additional data"
  }
}
```


