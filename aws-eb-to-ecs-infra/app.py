import aws_cdk as cdk
from stacks.ecs_eventbridge_stack import EcsEventBridgeStack

app = cdk.App()

EcsEventBridgeStack(
    app,
    "EcsEventBridgeStack",
    # Replace with your AWS Account ID and desired region
    env=cdk.Environment(account="012345678901", region="us-west-2"),
    description="ECS Service with EventBridge integration",
)

app.synth()
