#!/bin/bash
# Build script for distroless Docker image

set -e

IMAGE_NAME="${IMAGE_NAME:-bedroom_presence_monitor}"
IMAGE_TAG="${IMAGE_TAG:-latest}"
DOCKERFILE="${DOCKERFILE:-Dockerfile.distroless}"

echo "=== Building Distroless Docker Image ==="
echo "Image: $IMAGE_NAME:$IMAGE_TAG"
echo "Dockerfile: $DOCKERFILE"
echo ""

# Build the image
docker build \
    -f "$DOCKERFILE" \
    -t "$IMAGE_NAME:$IMAGE_TAG" \
    .

echo ""
echo "✓ Image built successfully: $IMAGE_NAME:$IMAGE_TAG"
echo ""
echo "Image size:"
docker images "$IMAGE_NAME:$IMAGE_TAG" --format "table {{.Repository}}\t{{.Tag}}\t{{.Size}}"

echo ""
echo "To run:"
echo "  docker run --rm $IMAGE_NAME:$IMAGE_TAG --broker <host> --port <port>"

