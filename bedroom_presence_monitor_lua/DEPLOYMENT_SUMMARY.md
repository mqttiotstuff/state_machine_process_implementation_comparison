# Deployment Summary: bedroom_presence_monitor

## Quick Reference

### Binary Information

- **Size**: 555.38 KB (568,712 bytes)
- **Type**: ELF 64-bit LSB executable, x86-64
- **Linking**: Static (Lua + C extensions), Dynamic (system libs only)
- **Dependencies**: libm.so.6, libc.so.6 (standard system libraries)
- **Status**: ✅ Fully standalone (no external .so files needed)

### Docker Image

- **Base**: `gcr.io/distroless/base-debian12:nonroot`
- **Total Size**: ~20.5 MB
  - Distroless base: ~20.0 MB
  - Binary: ~0.55 MB
- **Security**: ⭐⭐⭐⭐⭐ (no shell, minimal attack surface)

## Files Created

### Docker Files
- `Dockerfile.distroless` - Multi-stage build with distroless base
- `docker-build.sh` - Build script
- `.dockerignore` - Docker ignore rules

### Documentation
- `BINARY_SIZE_REPORT.md` - Comprehensive binary size analysis
- `DOCKER_DEPLOYMENT.md` - Docker deployment guide
- `generate_size_report.sh` - Size analysis script

## Quick Commands

### Build Docker Image
```bash
./docker-build.sh
```

### Generate Size Report
```bash
./generate_size_report.sh
```

### Run Container
```bash
docker run --rm bedroom_presence_monitor:latest \
    --broker <host> --port 1883 \
    --username <user> --password <pass>
```

## Size Comparison

| Deployment Method | Size | Files | Portability |
|-------------------|------|-------|-------------|
| **Standalone Binary** | 555 KB | 1 | ⭐⭐⭐⭐⭐ |
| **Docker (Distroless)** | 20.5 MB | 1 image | ⭐⭐⭐⭐⭐ |
| **Docker (Alpine)** | 5.5 MB | 1 image | ⭐⭐⭐⭐ |
| **Docker (Ubuntu)** | 77.5 MB | 1 image | ⭐⭐⭐ |

## Recommendations

✅ **For Production**: Use distroless Docker image  
✅ **For Embedded**: Use standalone binary  
✅ **For Development**: Use standalone binary or Alpine Docker  

See detailed documentation:
- [BINARY_SIZE_REPORT.md](BINARY_SIZE_REPORT.md) - Size analysis
- [DOCKER_DEPLOYMENT.md](DOCKER_DEPLOYMENT.md) - Docker guide
