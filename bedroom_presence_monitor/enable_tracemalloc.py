#!/usr/bin/env python3
"""
Enable tracemalloc in main.py for detailed memory tracking.

This script modifies main.py to add tracemalloc support for object-level
memory analysis.
"""

import sys
from pathlib import Path


def enable_tracemalloc():
    """Add tracemalloc support to main.py."""
    main_py = Path(__file__).parent / "main.py"
    
    if not main_py.exists():
        print(f"❌ {main_py} not found")
        sys.exit(1)
    
    content = main_py.read_text()
    
    # Check if already enabled
    if "tracemalloc" in content and "tracemalloc.start()" in content:
        print("✓ tracemalloc is already enabled in main.py")
        return
    
    # Find the import section
    import_section_end = content.find("from lib_state_machine import")
    
    if import_section_end == -1:
        print("❌ Could not find import section")
        sys.exit(1)
    
    # Find the line after imports
    insert_pos = content.find("\n\n", import_section_end)
    if insert_pos == -1:
        insert_pos = content.find("\nclass", import_section_end)
    
    if insert_pos == -1:
        print("❌ Could not find insertion point")
        sys.exit(1)
    
    # Insert tracemalloc code
    tracemalloc_code = '''
# Memory profiling with tracemalloc
import tracemalloc
tracemalloc.start()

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

# Enable signal handler for on-demand stats
import signal
signal.signal(signal.SIGUSR1, lambda s, f: dump_memory_stats())
print("✓ tracemalloc enabled - send SIGUSR1 to dump memory stats", flush=True)

'''
    
    new_content = content[:insert_pos] + tracemalloc_code + content[insert_pos:]
    
    # Backup original
    backup = main_py.with_suffix('.py.backup')
    main_py.rename(backup)
    print(f"✓ Backed up original to {backup}")
    
    # Write new content
    main_py.write_text(new_content)
    print(f"✓ tracemalloc enabled in {main_py}")
    print("\nTo use:")
    print("  1. Restart the application")
    print("  2. Send SIGUSR1 to dump stats: kill -USR1 <pid>")
    print("  3. Or call dump_memory_stats() from code")


if __name__ == "__main__":
    enable_tracemalloc()

