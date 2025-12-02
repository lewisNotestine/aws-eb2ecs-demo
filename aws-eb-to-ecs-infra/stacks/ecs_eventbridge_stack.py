from aws_cdk import (
    Stack,
    aws_ec2 as ec2,
    aws_ecs as ecs,
    aws_events as events,
    aws_events_targets as targets,
    aws_iam as iam,
    aws_logs as logs,
    Duration,
    RemovalPolicy,
)
from constructs import Construct


class EcsEventBridgeStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Create VPC first
        vpc = self.create_vpc()

        # Import existing ECS cluster
        cluster = ecs.Cluster.from_cluster_attributes(
            self,
            "ExistingCluster",
            cluster_name="your-cluster-name",
            cluster_arn="arn:aws:ecs:us-west-2:012345678901:cluster/your-cluster-arn",
            vpc=vpc,
            security_groups=[],
        )

        # Create ECS Task Definition
        task_definition = self.create_task_definition()

        # Create ECS Fargate Service
        service = self.create_ecs_service(cluster, task_definition)

        # Create EventBridge Event Bus
        event_bus = self.create_event_bus()

        # Create EventBridge Rule with ECS Task as target
        self.create_eventbridge_rule(event_bus, cluster, task_definition)

    def create_vpc(self) -> ec2.Vpc:
        """Create a new VPC with public and private subnets"""
        vpc = ec2.Vpc(
            self,
            "EcsVpc",
            max_azs=2,
            nat_gateways=1,
            subnet_configuration=[
                ec2.SubnetConfiguration(
                    name="Public",
                    subnet_type=ec2.SubnetType.PUBLIC,
                    cidr_mask=24,
                ),
                ec2.SubnetConfiguration(
                    name="Private",
                    subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS,
                    cidr_mask=24,
                ),
            ],
        )
        return vpc

    def create_task_definition(self) -> ecs.FargateTaskDefinition:
        """Create ECS Fargate Task Definition"""
        # Create task execution role
        task_execution_role = iam.Role(
            self,
            "TaskExecutionRole",
            assumed_by=iam.ServicePrincipal("ecs-tasks.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "service-role/AmazonECSTaskExecutionRolePolicy"
                )
            ],
        )

        # Create task role (for the application itself)
        task_role = iam.Role(
            self,
            "TaskRole",
            assumed_by=iam.ServicePrincipal("ecs-tasks.amazonaws.com"),
        )

        # Add S3 read permissions to task role (since you mentioned S3 inputs)
        task_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "s3:GetObject",
                    "s3:ListBucket",
                ],
                resources=["*"],  # You can restrict this to specific buckets
            )
        )

        # Create task definition
        task_definition = ecs.FargateTaskDefinition(
            self,
            "TaskDefinition",
            memory_limit_mib=512,
            cpu=256,
            execution_role=task_execution_role,
            task_role=task_role,
        )

        # Create CloudWatch log group
        log_group = logs.LogGroup(
            self,
            "TaskLogGroup",
            retention=logs.RetentionDays.ONE_WEEK,
            removal_policy=RemovalPolicy.DESTROY,
        )

        # Add container to task definition
        # NOTE: Replace 'YOUR_ECR_IMAGE_URI' with your actual ECR image URI when ready
        container = task_definition.add_container(
            "AppContainer",
            image=ecs.ContainerImage.from_registry(
                "012345678901.dkr.ecr.us-west-2.amazonaws.com/your-ecr-image-name:latest"
            ),
            logging=ecs.LogDrivers.aws_logs(
                stream_prefix="ecs",
                log_group=log_group,
            ),
            environment={
                "ENV": "production",
                "LOG_LEVEL": "info",
                "DUMMY_VAR_1": "value1",
                "DUMMY_VAR_2": "value2",
            },
        )

        return task_definition

    def create_ecs_service(
        self, cluster: ecs.ICluster, task_definition: ecs.FargateTaskDefinition
    ) -> ecs.FargateService:
        """Create ECS Fargate Service"""
        service = ecs.FargateService(
            self,
            "FargateService",
            cluster=cluster,
            task_definition=task_definition,
            desired_count=1,
            assign_public_ip=False,  # Running in private subnet
            vpc_subnets=ec2.SubnetSelection(
                subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS
            ),
        )

        return service

    def create_event_bus(self) -> events.EventBus:
        """Create custom EventBridge Event Bus"""
        event_bus = events.EventBus(
            self,
            "CustomEventBus",
            event_bus_name="your-event-bus-name",
        )

        return event_bus

    def create_eventbridge_rule(
        self,
        event_bus: events.EventBus,
        cluster: ecs.ICluster,
        task_definition: ecs.FargateTaskDefinition,
    ) -> events.Rule:
        """Create EventBridge Rule that triggers ECS Task"""
        # Create IAM role for EventBridge to run ECS tasks
        events_role = iam.Role(
            self,
            "EventsRole",
            assumed_by=iam.ServicePrincipal("events.amazonaws.com"),
        )

        events_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=["ecs:RunTask"],
                resources=[task_definition.task_definition_arn],
            )
        )

        events_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=["iam:PassRole"],
                resources=[
                    task_definition.task_role.role_arn,
                    task_definition.execution_role.role_arn,
                ],
            )
        )

        # Create the EventBridge rule with custom event pattern
        rule = events.Rule(
            self,
            "EcsTaskTriggerRule",
            event_bus=event_bus,
            rule_name="trigger-ecs-task-rule",
            description="Triggers ECS task when custom event is received",
            event_pattern=events.EventPattern(
                source=["your.custom.event.source"],
                detail={
                    "partitionId": events.Match.exists(),
                    "runId": events.Match.exists(),
                },
            ),
        )

        # Add ECS task as target
        rule.add_target(
            targets.EcsTask(
                cluster=cluster,
                task_definition=task_definition,
                role=events_role,
                subnet_selection=ec2.SubnetSelection(
                    subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS
                ),
                # Pass event details to container as environment variables
                container_overrides=[
                    targets.ContainerOverride(
                        container_name="AppContainer",
                        environment=[
                            targets.TaskEnvironmentVariable(
                                name="PARTITION_ID",
                                value=events.EventField.from_path(
                                    "$.detail.partitionId"
                                ),
                            ),
                            targets.TaskEnvironmentVariable(
                                name="RUN_ID",
                                value=events.EventField.from_path("$.detail.runId"),
                            ),
                        ],
                    )
                ],
            )
        )

        return rule
