# Docker Deployment Guide: bedroom_presence_monitor

## Overview

This guide explains how to build and deploy `bedroom_presence_monitor` using a distroless Docker image for maximum security and minimal size.

## Quick Start

```bash
# Build the Docker image
./docker-build.sh

# Run the container
docker run --rm bedroom_presence_monitor:latest \
    --broker <mqtt-broker> \
    --port 1883 \
    --username <user> \
    --password <pass>
```

## Image Details

### Base Image

**Distroless Base**: `gcr.io/distroless/base-debian12:nonroot`

- **Size**: ~20 MB
- **Security**: No shell, package manager, or unnecessary tools
- **Minimal**: Only essential runtime libraries
- **Non-root**: Runs as non-root user (uid 65532)

### Final Image Size

```
Distroless base:  ~20.0 MB
+ Binary:         ~0.55 MB
= Total:          ~20.5 MB
```

**Comparison with other bases**:

| Base Image | Base Size | Final Size | Security |
|------------|-----------|------------|----------|
| **distroless/base** | 20 MB | **20.5 MB** | ⭐⭐⭐⭐⭐ |
| alpine | 5 MB | 5.5 MB | ⭐⭐⭐ |
| ubuntu:22.04 | 77 MB | 77.5 MB | ⭐⭐ |
| debian:bookworm-slim | 80 MB | 80.5 MB | ⭐⭐ |

## Building the Image

### Method 1: Using Build Script

```bash
./docker-build.sh
```

### Method 2: Direct Docker Build

```bash
docker build -f Dockerfile.distroless -t bedroom_presence_monitor:latest .
```

### Method 3: With Custom Tag

```bash
IMAGE_NAME=my-registry/bedroom_presence_monitor \
IMAGE_TAG=v1.0.0 \
./docker-build.sh
```

## Running the Container

### Basic Usage

```bash
docker run --rm bedroom_presence_monitor:latest \
    --broker 192.168.1.100 \
    --port 1883
```

### With Authentication

```bash
docker run --rm bedroom_presence_monitor:latest \
    --broker 192.168.1.100 \
    --port 1883 \
    --username myuser \
    --password mypass
```

### With Network Access

```bash
docker run --rm \
    --network host \
    bedroom_presence_monitor:latest \
    --broker localhost \
    --port 1883
```

### As Daemon

```bash
docker run -d \
    --name bedroom_monitor \
    --restart unless-stopped \
    bedroom_presence_monitor:latest \
    --broker 192.168.1.100 \
    --port 1883 \
    --username myuser \
    --password mypass
```

## Security Considerations

### Why Distroless?

✅ **No Shell**: Cannot execute arbitrary commands  
✅ **No Package Manager**: Cannot install malicious packages  
✅ **Minimal Attack Surface**: Only essential runtime libraries  
✅ **Non-root User**: Runs with minimal privileges  
✅ **Immutable**: Cannot be modified at runtime  

### Security Best Practices

1. **Use non-root user** (already configured in distroless)
2. **Scan images** for vulnerabilities:
   ```bash
   docker scan bedroom_presence_monitor:latest
   ```
3. **Use secrets** for credentials (don't hardcode passwords)
4. **Limit network access** (use specific networks)
5. **Regular updates** (rebuild with latest base image)

## Multi-Architecture Support

### Building for Different Architectures

```bash
# Build for multiple architectures
docker buildx build \
    --platform linux/amd64,linux/arm64 \
    -f Dockerfile.distroless \
    -t bedroom_presence_monitor:latest \
    .
```

**Note**: The binary must be built for the target architecture. The Dockerfile currently builds for the host architecture.

## Troubleshooting

### Issue: Binary Not Found

**Error**: `exec: "/bedroom_presence_monitor": stat /bedroom_presence_monitor: no such file or directory`

**Solution**: Ensure the binary is built in the builder stage:
```bash
# Check build output
docker build -f Dockerfile.distroless -t test . 2>&1 | grep bedroom_presence_monitor
```

### Issue: Permission Denied

**Error**: `permission denied`

**Solution**: The binary should be executable. Check:
```bash
ls -l bedroom_presence_monitor
chmod +x bedroom_presence_monitor
```

### Issue: Network Connection Failed

**Error**: Cannot connect to MQTT broker

**Solution**: 
- Check network configuration
- Use `--network host` for localhost access
- Verify firewall rules
- Check broker address and port

### Issue: Missing Dependencies

**Error**: `error loading shared library`

**Solution**: The binary should be statically linked. Verify:
```bash
ldd bedroom_presence_monitor
# Should only show libm, libc, ld-linux
```

## Production Deployment

### Kubernetes Example

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: bedroom-presence-monitor
spec:
  replicas: 1
  selector:
    matchLabels:
      app: bedroom-presence-monitor
  template:
    metadata:
      labels:
        app: bedroom-presence-monitor
    spec:
      containers:
      - name: monitor
        image: bedroom_presence_monitor:latest
        args:
          - "--broker"
          - "mqtt-broker.example.com"
          - "--port"
          - "1883"
          - "--username"
          - "$(MQTT_USERNAME)"
          - "--password"
          - "$(MQTT_PASSWORD)"
        env:
        - name: MQTT_USERNAME
          valueFrom:
            secretKeyRef:
              name: mqtt-credentials
              key: username
        - name: MQTT_PASSWORD
          valueFrom:
            secretKeyRef:
              name: mqtt-credentials
              key: password
        resources:
          requests:
            memory: "32Mi"
            cpu: "50m"
          limits:
            memory: "64Mi"
            cpu: "100m"
```

### Docker Compose Example

```yaml
version: '3.8'
services:
  bedroom_monitor:
    image: bedroom_presence_monitor:latest
    command:
      - "--broker"
      - "mosquitto"
      - "--port"
      - "1883"
      - "--username"
      - "${MQTT_USERNAME}"
      - "--password"
      - "${MQTT_PASSWORD}"
    environment:
      - MQTT_USERNAME=${MQTT_USERNAME}
      - MQTT_PASSWORD=${MQTT_PASSWORD}
    restart: unless-stopped
    networks:
      - mqtt-network

networks:
  mqtt-network:
    external: true
```

## Monitoring

### Health Checks

The binary doesn't have a built-in health check endpoint, but you can monitor:

1. **Container status**: `docker ps`
2. **Logs**: `docker logs bedroom_monitor`
3. **MQTT messages**: Check the `analysis/bedroom_presence_monitor` topic

### Resource Usage

Expected resource usage:
- **Memory**: ~5-10 MB RSS
- **CPU**: Minimal (event-driven)
- **Disk**: ~20.5 MB (image size)

## Summary

The distroless Docker image provides:
- ✅ **Small size**: ~20.5 MB total
- ✅ **High security**: No shell, minimal attack surface
- ✅ **Production-ready**: Suitable for Kubernetes, Docker Swarm, etc.
- ✅ **Easy deployment**: Single image, no external dependencies

**Recommended for**: Production deployments, Kubernetes, containerized environments
