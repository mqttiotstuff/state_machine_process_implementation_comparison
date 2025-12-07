# Add this at the very beginning of main.py (after imports)
import tracemalloc

# Enable tracemalloc at startup
tracemalloc.start()

# Add this function to dump memory stats
def dump_memory_stats():
    """Dump current memory statistics."""
    snapshot = tracemalloc.take_snapshot()
    top_stats = snapshot.statistics('lineno')
    
    print("\n" + "=" * 80)
    print("📊 TOP 10 MEMORY ALLOCATIONS")
    print("=" * 80)
    for index, stat in enumerate(top_stats[:10], 1):
        print(f"{index}. {stat}")
    
    # Group by filename
    print("\n" + "=" * 80)
    print("📁 MEMORY BY FILE")
    print("=" * 80)
    top_files = snapshot.statistics('filename')
    for stat in top_files[:20]:
        print(f"{stat}")
    
    return snapshot

# Call this periodically or on signal
# import signal
# signal.signal(signal.SIGUSR1, lambda s, f: dump_memory_stats())
