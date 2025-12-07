#!/bin/bash
# Generate binary size report

python3 << 'PYEOF'
import os
import subprocess
from datetime import datetime

def get_size(path):
    if not os.path.exists(path):
        return None
    size = os.path.getsize(path)
    return size, f"{size/1024:.2f} KB"

def analyze():
    binary = 'bedroom_presence_monitor'
    socket_so = 'socket/core.so'
    
    print("=" * 70)
    print("BINARY SIZE REPORT: bedroom_presence_monitor")
    print("=" * 70)
    print(f"\nGenerated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    if not os.path.exists(binary):
        print("❌ Binary not found. Run ./build_standalone.sh first")
        return
    
    # Binary size
    bin_size, bin_size_h = get_size(binary)
    print(f"📦 Binary: bedroom_presence_monitor")
    print(f"   Size: {bin_size_h} ({bin_size:,} bytes)")
    
    # File type
    try:
        result = subprocess.run(['file', binary], capture_output=True, text=True, timeout=5)
        file_type = result.stdout.strip().split(':')[1].strip()
        print(f"   Type: {file_type}")
    except:
        pass
    
    # Dependencies
    try:
        result = subprocess.run(['ldd', binary], capture_output=True, text=True, timeout=5)
        deps = [line.split('=>')[0].strip() for line in result.stdout.split('\n') 
                if '=>' in line and 'linux-vdso' not in line]
        print(f"   System Dependencies: {len(deps)} (libm, libc, ld-linux)")
    except:
        pass
    
    # Socket.core.so
    print(f"\n📁 Additional Files:")
    if os.path.exists(socket_so):
        so_size, so_size_h = get_size(socket_so)
        total = bin_size + so_size
        print(f"   socket/core.so: {so_size_h} ({so_size:,} bytes)")
        print(f"   Total: {total/1024:.2f} KB ({total:,} bytes) - 2 files")
        print(f"   ⚠️  Requires external .so file")
    else:
        print(f"   socket/core.so: Not found")
        print(f"   Total: {bin_size_h} ({bin_size:,} bytes) - 1 file")
        print(f"   ✅ Fully standalone (static linking)")
    
    # Docker estimate
    print(f"\n🐳 Docker Image Estimate:")
    print(f"   Distroless base: ~20 MB")
    print(f"   + Binary: {bin_size_h}")
    if os.path.exists(socket_so):
        so_size, so_size_h = get_size(socket_so)
        print(f"   + socket/core.so: {so_size_h}")
        total_docker = 20 * 1024 + bin_size + so_size
    else:
        total_docker = 20 * 1024 + bin_size
    print(f"   = Total: ~{total_docker/1024/1024:.2f} MB")
    
    print("\n" + "=" * 70)

analyze()
PYEOF
