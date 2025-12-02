# Makefile for EventBridge ECS Worker

# Variables
AWS_ACCOUNT_ID ?= $(shell aws sts get-caller-identity --query Account --output text)
AWS_REGION ?= us-west-2

ECR_REPO_NAME ?= your-ecr-repo-name
IMAGE_TAG ?= latest
PROJECT_NAME ?= your-ecr-repo-name

ECR_URL = $(AWS_ACCOUNT_ID).dkr.ecr.$(AWS_REGION).amazonaws.com
IMAGE_URI = $(ECR_URL)/$(ECR_REPO_NAME):$(IMAGE_TAG)

.PHONY: help
help: ## Show this help message
	@echo 'Usage: make [target]'
	@echo ''
	@echo 'Available targets:'
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-20s %s\n", $$1, $$2}'

.PHONY: install
install: ## Install Python dependencies locally
	python3 -m venv venv
	./venv/bin/pip install --upgrade pip
	./venv/bin/pip install -r requirements.txt

.PHONY: test-local
test-local: ## Run the worker locally with test data (using RUN_ID/PARTITION_ID env vars)
	@echo "Running worker locally with test event..."
	RUN_ID="test-123" PARTITION_ID="div-456" python3 app.py

.PHONY: test-local-event-data
test-local-event-data: ## Run the worker locally with full EVENT_DATA
	@echo "Running worker locally with full event data..."
	EVENT_DATA='{"detail":{"runId":"test-123","partitionId":"div-456"},"source":"your.custom.event.source","time":"2025-12-01T12:00:00Z"}' \
		python3 app.py

.PHONY: docker-build
docker-build: ## Build Docker image
	@echo "Building Docker image..."
	docker build -t $(ECR_REPO_NAME):$(IMAGE_TAG) .
	@echo "Image built: $(ECR_REPO_NAME):$(IMAGE_TAG)"

.PHONY: docker-run
docker-run: ## Run Docker container locally with test data (using RUN_ID/PARTITION_ID)
	@echo "Running Docker container locally..."
	docker run --rm \
		-e RUN_ID="test-123" \
		-e PARTITION_ID="div-456" \
		$(ECR_REPO_NAME):$(IMAGE_TAG)

.PHONY: docker-run-event-data
docker-run-event-data: ## Run Docker container locally with full EVENT_DATA
	@echo "Running Docker container with EVENT_DATA..."
	docker run --rm \
		-e EVENT_DATA='{"detail":{"runId":"test-123","partitionId":"div-456"},"source":"your.custom.event.source","time":"2025-12-01T12:00:00Z"}' \
		$(ECR_REPO_NAME):$(IMAGE_TAG)

.PHONY: ecr-login
ecr-login: ## Login to ECR
	@echo "Logging in to ECR..."
	aws ecr get-login-password --region $(AWS_REGION) | \
		docker login --username AWS --password-stdin $(ECR_URL)

.PHONY: ecr-create
ecr-create: ## Create ECR repository
	@echo "Creating ECR repository..."
	aws ecr create-repository \
		--repository-name $(ECR_REPO_NAME) \
		--region $(AWS_REGION) \
		--image-scanning-configuration scanOnPush=true \
		|| echo "Repository may already exist"

.PHONY: docker-push
docker-push: ecr-login ## Push Docker image to ECR
	@echo "Tagging image for ECR..."
	docker tag $(ECR_REPO_NAME):$(IMAGE_TAG) $(IMAGE_URI)
	@echo "Pushing image to ECR..."
	docker push $(IMAGE_URI)
	@echo "Image pushed: $(IMAGE_URI)"

.PHONY: deploy-image
deploy-image: docker-build docker-push ## Build and push Docker image
	@echo "Image deployed to ECR: $(IMAGE_URI)"

.PHONY: send-test-event
send-test-event: ## Send a test event to EventBridge
	@echo "Sending test event to EventBridge..."
	aws events put-events --entries '[{"Source":"your.custom.event.source","DetailType":"Test Event","Detail":"{\"runId\":\"test-$(shell date +%s)\",\"partitionId\":\"div-test\",\"message\":\"Test event from make\"}"}]'
	@echo "Test event sent!"
