#!/usr/bin/env python3
"""
Memory Profiling Script for bedroom_presence_monitor

This script profiles the running bedroom_presence_monitor process to analyze
memory consumption and identify potential memory leaks or high memory usage.
"""

import sys
import os
import time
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

try:
    import tracemalloc
except ImportError:
    tracemalloc = None


def get_process_info(pid: int) -> Optional[Dict[str, Any]]:
    """Get detailed process information."""
    try:
        proc = psutil.Process(pid)
        
        # Memory info
        mem_info = proc.memory_info()
        mem_full = proc.memory_full_info()
        
        # CPU info
        cpu_percent = proc.cpu_percent(interval=1.0)
        cpu_times = proc.cpu_times()
        
        # Threads
        num_threads = proc.num_threads()
        
        # Open files
        try:
            open_files = len(proc.open_files())
        except (psutil.AccessDenied, psutil.NoSuchProcess):
            open_files = None
        
        # Connections
        try:
            connections = len(proc.connections())
        except (psutil.AccessDenied, psutil.NoSuchProcess):
            connections = None
        
        return {
            'pid': pid,
            'name': proc.name(),
            'cmdline': ' '.join(proc.cmdline()),
            'status': proc.status(),
            'memory': {
                'rss': mem_info.rss,  # Resident Set Size (physical memory)
                'vms': mem_info.vms,   # Virtual Memory Size
                'shared': mem_info.shared,
                'text': mem_info.text,
                'data': mem_info.data,
                'lib': mem_info.lib,
                'uss': getattr(mem_full, 'uss', None),  # Unique Set Size
                'pss': getattr(mem_full, 'pss', None),    # Proportional Set Size
            },
            'cpu': {
                'percent': cpu_percent,
                'user': cpu_times.user,
                'system': cpu_times.system,
                'children_user': cpu_times.children_user,
                'children_system': cpu_times.children_system,
            },
            'threads': num_threads,
            'open_files': open_files,
            'connections': connections,
            'create_time': datetime.fromtimestamp(proc.create_time()).isoformat(),
        }
    except psutil.NoSuchProcess:
        return None
    except psutil.AccessDenied:
        return {'error': 'Access denied - may need sudo'}


def format_bytes(bytes_val: int) -> str:
    """Format bytes to human-readable format."""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if bytes_val < 1024.0:
            return f"{bytes_val:.2f} {unit}"
        bytes_val /= 1024.0
    return f"{bytes_val:.2f} PB"


def analyze_memory_trend(pid: int, duration: int = 30, interval: int = 2) -> List[Dict[str, Any]]:
    """Monitor memory usage over time."""
    print(f"\n📊 Monitoring memory usage for {duration} seconds (interval: {interval}s)...")
    print("=" * 80)
    
    samples = []
    start_time = time.time()
    
    while time.time() - start_time < duration:
        info = get_process_info(pid)
        if info and 'error' not in info:
            sample = {
                'timestamp': datetime.now().isoformat(),
                'elapsed': time.time() - start_time,
                'memory_rss': info['memory']['rss'],
                'memory_vms': info['memory']['vms'],
                'memory_uss': info['memory'].get('uss'),
                'cpu_percent': info['cpu']['percent'],
            }
            samples.append(sample)
            
            print(f"[{sample['elapsed']:.1f}s] RSS: {format_bytes(sample['memory_rss'])}, "
                  f"VMS: {format_bytes(sample['memory_vms'])}, "
                  f"CPU: {sample['cpu_percent']:.1f}%")
        else:
            print(f"⚠️  Could not get process info: {info}")
            break
        
        time.sleep(interval)
    
    return samples


def get_top_memory_objects(pid: int) -> Optional[Dict[str, Any]]:
    """Get top memory-consuming objects using tracemalloc (if available in process)."""
    # Note: This requires the process to have tracemalloc enabled
    # We'll try to inject it or provide instructions
    print("\n🔍 Attempting to analyze memory objects...")
    print("Note: For detailed object analysis, the process needs tracemalloc enabled.")
    return None


def get_system_memory_info() -> Dict[str, Any]:
    """Get system-wide memory information."""
    mem = psutil.virtual_memory()
    swap = psutil.swap_memory()
    
    return {
        'total': mem.total,
        'available': mem.available,
        'used': mem.used,
        'free': mem.free,
        'percent': mem.percent,
        'swap': {
            'total': swap.total,
            'used': swap.used,
            'free': swap.free,
            'percent': swap.percent,
        }
    }


def generate_report(pid: int, samples: List[Dict[str, Any]], output_file: Optional[str] = None):
    """Generate a comprehensive memory profiling report."""
    print("\n" + "=" * 80)
    print("📋 MEMORY PROFILING REPORT")
    print("=" * 80)
    
    # Current process info
    current_info = get_process_info(pid)
    if not current_info or 'error' in current_info:
        print(f"❌ Could not get process info: {current_info}")
        return
    
    print(f"\n🖥️  PROCESS INFORMATION")
    print(f"  PID: {current_info['pid']}")
    print(f"  Name: {current_info['name']}")
    print(f"  Status: {current_info['status']}")
    print(f"  Command: {current_info['cmdline']}")
    print(f"  Created: {current_info['create_time']}")
    print(f"  Threads: {current_info['threads']}")
    if current_info.get('open_files') is not None:
        print(f"  Open Files: {current_info['open_files']}")
    if current_info.get('connections') is not None:
        print(f"  Connections: {current_info['connections']}")
    
    print(f"\n💾 MEMORY USAGE")
    mem = current_info['memory']
    print(f"  RSS (Resident Set Size): {format_bytes(mem['rss'])}")
    print(f"  VMS (Virtual Memory Size): {format_bytes(mem['vms'])}")
    if mem.get('uss'):
        print(f"  USS (Unique Set Size): {format_bytes(mem['uss'])}")
    if mem.get('pss'):
        print(f"  PSS (Proportional Set Size): {format_bytes(mem['pss'])}")
    print(f"  Shared Memory: {format_bytes(mem['shared'])}")
    print(f"  Text Segment: {format_bytes(mem['text'])}")
    print(f"  Data Segment: {format_bytes(mem['data'])}")
    print(f"  Library: {format_bytes(mem['lib'])}")
    
    print(f"\n⚙️  CPU USAGE")
    cpu = current_info['cpu']
    print(f"  CPU Percent: {cpu['percent']:.2f}%")
    print(f"  User Time: {cpu['user']:.2f}s")
    print(f"  System Time: {cpu['system']:.2f}s")
    
    # Memory trend analysis
    if samples:
        print(f"\n📈 MEMORY TREND ANALYSIS ({len(samples)} samples)")
        rss_values = [s['memory_rss'] for s in samples]
        vms_values = [s['memory_vms'] for s in samples]
        
        print(f"  RSS - Min: {format_bytes(min(rss_values))}, "
              f"Max: {format_bytes(max(rss_values))}, "
              f"Avg: {format_bytes(sum(rss_values) / len(rss_values))}")
        print(f"  VMS - Min: {format_bytes(min(vms_values))}, "
              f"Max: {format_bytes(max(vms_values))}, "
              f"Avg: {format_bytes(sum(vms_values) / len(vms_values))}")
        
        # Calculate growth
        if len(rss_values) > 1:
            growth = rss_values[-1] - rss_values[0]
            growth_percent = (growth / rss_values[0]) * 100 if rss_values[0] > 0 else 0
            print(f"  RSS Growth: {format_bytes(growth)} ({growth_percent:+.2f}%)")
            
            if abs(growth_percent) > 5:
                if growth_percent > 0:
                    print(f"  ⚠️  WARNING: Memory is growing ({growth_percent:.2f}%) - possible leak!")
                else:
                    print(f"  ✓ Memory is decreasing ({growth_percent:.2f}%)")
            else:
                print(f"  ✓ Memory is stable")
    
    # System memory
    sys_mem = get_system_memory_info()
    print(f"\n🖥️  SYSTEM MEMORY")
    print(f"  Total: {format_bytes(sys_mem['total'])}")
    print(f"  Available: {format_bytes(sys_mem['available'])}")
    print(f"  Used: {format_bytes(sys_mem['used'])} ({sys_mem['percent']:.1f}%)")
    print(f"  Free: {format_bytes(sys_mem['free'])}")
    print(f"  Swap Total: {format_bytes(sys_mem['swap']['total'])}")
    print(f"  Swap Used: {format_bytes(sys_mem['swap']['used'])} ({sys_mem['swap']['percent']:.1f}%)")
    
    # Memory recommendations
    print(f"\n💡 RECOMMENDATIONS")
    if mem['rss'] > 100 * 1024 * 1024:  # > 100MB
        print(f"  ⚠️  Process uses {format_bytes(mem['rss'])} - consider optimizing")
    else:
        print(f"  ✓ Memory usage is reasonable ({format_bytes(mem['rss'])})")
    
    if samples and len(samples) > 1:
        rss_growth = samples[-1]['memory_rss'] - samples[0]['memory_rss']
        if rss_growth > 10 * 1024 * 1024:  # > 10MB growth
            print(f"  ⚠️  Memory grew by {format_bytes(rss_growth)} during monitoring")
            print(f"      - Check for memory leaks in event handlers")
            print(f"      - Review message history accumulation")
            print(f"      - Check timer management for object retention")
    
    # Save report to file
    if output_file:
        report_data = {
            'timestamp': datetime.now().isoformat(),
            'process_info': current_info,
            'samples': samples,
            'system_memory': sys_mem,
        }
        with open(output_file, 'w') as f:
            json.dump(report_data, f, indent=2)
        print(f"\n💾 Report saved to: {output_file}")
    
    print("\n" + "=" * 80)


def main():
    """Main profiling function."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Profile memory usage of bedroom_presence_monitor")
    parser.add_argument("--pid", type=int, help="Process ID (auto-detected if not provided)")
    parser.add_argument("--duration", type=int, default=30, help="Monitoring duration in seconds (default: 30)")
    parser.add_argument("--interval", type=int, default=2, help="Sampling interval in seconds (default: 2)")
    parser.add_argument("--output", type=str, help="Output JSON file for report")
    
    args = parser.parse_args()
    
    # Find process if not provided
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
                    print(f"  Command: {cmdline}")
                    break
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        else:
            print("❌ Could not find bedroom_presence_monitor process")
            print("   Make sure it's running or provide --pid")
            sys.exit(1)
    
    # Get initial process info
    print("\n📊 Initial Process Information")
    print("=" * 80)
    initial_info = get_process_info(pid)
    if not initial_info or 'error' in initial_info:
        print(f"❌ Could not access process: {initial_info}")
        sys.exit(1)
    
    print(f"PID: {initial_info['pid']}")
    print(f"Memory RSS: {format_bytes(initial_info['memory']['rss'])}")
    print(f"Memory VMS: {format_bytes(initial_info['memory']['vms'])}")
    print(f"CPU: {initial_info['cpu']['percent']:.2f}%")
    
    # Monitor memory over time
    samples = analyze_memory_trend(pid, args.duration, args.interval)
    
    # Generate report
    output_file = args.output or f"memory_profile_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    generate_report(pid, samples, output_file)


if __name__ == "__main__":
    main()

