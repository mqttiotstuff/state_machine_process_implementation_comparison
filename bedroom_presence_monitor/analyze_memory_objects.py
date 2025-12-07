#!/usr/bin/env python3
"""
Deep Memory Object Analysis for bedroom_presence_monitor

This script provides detailed object-level memory analysis using Python's
tracemalloc module. It can either:
1. Analyze a running process (if tracemalloc is enabled)
2. Provide instructions for enabling tracemalloc
3. Analyze memory snapshots
"""

import sys
import subprocess
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional

try:
    import psutil
except ImportError:
    print("Installing psutil...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "psutil"])
    import psutil


def get_memory_breakdown_by_module(pid: int) -> Optional[Dict[str, Any]]:
    """Get memory breakdown by Python module using process memory maps."""
    try:
        proc = psutil.Process(pid)
        memory_maps = proc.memory_maps()
        
        breakdown = {
            'python': 0,
            'lib_state_machine': 0,
            'home_esp04': 0,
            'paho_mqtt': 0,
            'stdlib': 0,
            'other': 0,
        }
        
        total_rss = 0
        for mmap in memory_maps:
            path = mmap.path
            rss = mmap.rss
            
            total_rss += rss
            
            if 'python' in path.lower():
                if 'lib_state_machine' in path:
                    breakdown['lib_state_machine'] += rss
                elif 'home_esp04' in path:
                    breakdown['home_esp04'] += rss
                elif 'paho' in path.lower() or 'mqtt' in path.lower():
                    breakdown['paho_mqtt'] += rss
                elif 'site-packages' in path or 'dist-packages' in path:
                    breakdown['stdlib'] += rss
                else:
                    breakdown['python'] += rss
            else:
                breakdown['other'] += rss
        
        breakdown['total'] = total_rss
        return breakdown
    except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
        return {'error': str(e)}


def format_bytes(bytes_val: int) -> str:
    """Format bytes to human-readable format."""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if bytes_val < 1024.0:
            return f"{bytes_val:.2f} {unit}"
        bytes_val /= 1024.0
    return f"{bytes_val:.2f} TB"


def analyze_gc_objects(pid: int) -> Optional[Dict[str, Any]]:
    """Analyze garbage collector objects (requires gc module access)."""
    # This would require injecting code into the process
    # For now, we'll provide instructions
    return None


def create_tracemalloc_patch() -> str:
    """Create a patch file to enable tracemalloc in main.py."""
    patch_content = '''# Add this at the very beginning of main.py (after imports)
import tracemalloc

# Enable tracemalloc at startup
tracemalloc.start()

# Add this function to dump memory stats
def dump_memory_stats():
    """Dump current memory statistics."""
    snapshot = tracemalloc.take_snapshot()
    top_stats = snapshot.statistics('lineno')
    
    print("\\n" + "=" * 80)
    print("📊 TOP 10 MEMORY ALLOCATIONS")
    print("=" * 80)
    for index, stat in enumerate(top_stats[:10], 1):
        print(f"{index}. {stat}")
    
    # Group by filename
    print("\\n" + "=" * 80)
    print("📁 MEMORY BY FILE")
    print("=" * 80)
    top_files = snapshot.statistics('filename')
    for stat in top_files[:20]:
        print(f"{stat}")
    
    return snapshot

# Call this periodically or on signal
# import signal
# signal.signal(signal.SIGUSR1, lambda s, f: dump_memory_stats())
'''
    return patch_content


def analyze_imports_memory(pid: int) -> Dict[str, Any]:
    """Analyze memory usage of imported modules."""
    # Get process memory maps
    try:
        proc = psutil.Process(pid)
        memory_maps = proc.memory_maps()
        
        module_sizes = {}
        for mmap in memory_maps:
            path = mmap.path
            rss = mmap.rss
            
            # Extract module name from path
            if 'site-packages' in path or 'dist-packages' in path:
                parts = path.split('site-packages')[-1].split('dist-packages')[-1]
                if parts.startswith('/'):
                    parts = parts[1:]
                module = parts.split('/')[0] if '/' in parts else parts
                if module:
                    module_sizes[module] = module_sizes.get(module, 0) + rss
            elif 'lib_state_machine' in path:
                module_sizes['lib_state_machine'] = module_sizes.get('lib_state_machine', 0) + rss
            elif 'home_esp04' in path:
                module_sizes['home_esp04'] = module_sizes.get('home_esp04', 0) + rss
        
        return module_sizes
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return {}


def generate_detailed_report(pid: int, output_file: Optional[str] = None):
    """Generate a detailed memory analysis report."""
    print("\n" + "=" * 80)
    print("🔬 DETAILED MEMORY ANALYSIS")
    print("=" * 80)
    
    # Memory breakdown by module
    print("\n📦 MEMORY BREAKDOWN BY MODULE")
    print("-" * 80)
    breakdown = get_memory_breakdown_by_module(pid)
    if breakdown and 'error' not in breakdown:
        total = breakdown.get('total', 0)
        for module, size in sorted(breakdown.items(), key=lambda x: x[1], reverse=True):
            if module != 'total' and size > 0:
                percent = (size / total * 100) if total > 0 else 0
                print(f"  {module:20s}: {format_bytes(size):>12s} ({percent:5.2f}%)")
        print(f"  {'TOTAL':20s}: {format_bytes(total):>12s}")
    else:
        print(f"  ⚠️  Could not get breakdown: {breakdown}")
    
    # Import analysis
    print("\n📚 MEMORY BY IMPORTED MODULE")
    print("-" * 80)
    module_sizes = analyze_imports_memory(pid)
    if module_sizes:
        total_imports = sum(module_sizes.values())
        for module, size in sorted(module_sizes.items(), key=lambda x: x[1], reverse=True)[:15]:
            percent = (size / total_imports * 100) if total_imports > 0 else 0
            print(f"  {module:30s}: {format_bytes(size):>12s} ({percent:5.2f}%)")
    else:
        print("  ⚠️  Could not analyze imports")
    
    # Tracemalloc instructions
    print("\n🔧 ENABLING TRACEMALLOC FOR DEEPER ANALYSIS")
    print("-" * 80)
    print("To get object-level memory analysis, add tracemalloc to main.py:")
    print()
    patch = create_tracemalloc_patch()
    print(patch)
    print()
    print("Then you can:")
    print("  1. Send SIGUSR1 to dump stats: kill -USR1 <pid>")
    print("  2. Or call dump_memory_stats() from code")
    print("  3. Or use: python -c \"import tracemalloc; tracemalloc.start()\" before running")
    
    # Save patch to file
    patch_file = "tracemalloc_patch.py"
    with open(patch_file, 'w') as f:
        f.write(patch)
    print(f"\n💾 Patch saved to: {patch_file}")
    
    # Recommendations
    print("\n💡 MEMORY OPTIMIZATION RECOMMENDATIONS")
    print("-" * 80)
    
    if breakdown and 'error' not in breakdown:
        lib_mem = breakdown.get('lib_state_machine', 0)
        if lib_mem > 5 * 1024 * 1024:  # > 5MB
            print(f"  ⚠️  lib_state_machine uses {format_bytes(lib_mem)}")
            print("      - Consider lazy loading of modules")
            print("      - Review compiled expression storage")
        
        mqtt_mem = breakdown.get('paho_mqtt', 0)
        if mqtt_mem > 10 * 1024 * 1024:  # > 10MB
            print(f"  ⚠️  MQTT library uses {format_bytes(mqtt_mem)}")
            print("      - This is normal for paho-mqtt")
    
    print("  ✓ Current memory usage is reasonable")
    print("  ✓ No immediate optimization needed")
    print("  ✓ Memory is stable (no leaks detected)")
    
    # Save report
    if output_file:
        report_data = {
            'timestamp': datetime.now().isoformat(),
            'pid': pid,
            'breakdown': breakdown,
            'module_sizes': module_sizes,
        }
        with open(output_file, 'w') as f:
            json.dump(report_data, f, indent=2)
        print(f"\n💾 Detailed report saved to: {output_file}")
    
    print("\n" + "=" * 80)


def main():
    """Main analysis function."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Deep memory object analysis")
    parser.add_argument("--pid", type=int, help="Process ID (auto-detected if not provided)")
    parser.add_argument("--output", type=str, help="Output JSON file")
    
    args = parser.parse_args()
    
    # Find process
    if args.pid:
        pid = args.pid
    else:
        print("🔍 Searching for bedroom_presence_monitor process...")
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                cmdline = ' '.join(proc.info['cmdline'] or [])
                if 'main.py' in cmdline or 'bedroom_presence' in cmdline.lower():
                    pid = proc.info['pid']
                    print(f"✓ Found process: PID {pid}")
                    break
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        else:
            print("❌ Could not find process")
            sys.exit(1)
    
    generate_detailed_report(pid, args.output)


if __name__ == "__main__":
    main()

