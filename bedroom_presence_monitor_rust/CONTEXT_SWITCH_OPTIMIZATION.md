# Context Switch Optimization

## Problem

The Rust version had significantly more context switches than the Python version:
- **Python:** 276 total (235 voluntary, 41 non-voluntary)
- **Rust:** 485 total (108 voluntary, 377 non-voluntary)

The high number of non-voluntary context switches (377 vs 41) indicated that the Tokio runtime was using too many threads and doing excessive polling.

## Root Cause

1. **Default Tokio Runtime:** Using `#[tokio::main]` creates a multi-threaded runtime with worker threads equal to CPU cores (typically 4-8 threads)
2. **Excessive Threading:** For an I/O-bound application, this many threads cause unnecessary context switches
3. **Busy Polling:** The event loop was potentially busy-waiting without yielding

## Optimizations Applied

### 1. Custom Tokio Runtime Configuration

**Before:**
```rust
#[tokio::main]  // Uses default: ~CPU cores worker threads
```

**After:**
```rust
let rt = tokio::runtime::Builder::new_multi_thread()
    .worker_threads(2)  // Minimal threads for I/O-bound workload
    .max_blocking_threads(1)  // Limit blocking threads
    .thread_name("bedroom-presence")
    .thread_stack_size(3 * 1024 * 1024)  // 3MB stack (smaller than default)
    .enable_all()
    .build()?;
```

**Benefits:**
- Reduces worker threads from ~4-8 to 2
- Limits blocking threads to 1
- Smaller stack size reduces memory per thread
- Still allows spawned tasks (timers) to run

### 2. Periodic Yield in Event Loop

**Added:**
```rust
let mut poll_interval = tokio::time::interval(tokio::time::Duration::from_millis(10));
poll_interval.set_missed_tick_behavior(tokio::time::MissedTickBehavior::Skip);

// In select! loop:
_ = poll_interval.tick() => {
    tokio::task::yield_now().await;  // Yield to prevent busy-waiting
}
```

**Benefits:**
- Prevents busy-waiting in the event loop
- Allows runtime to efficiently schedule other tasks
- Reduces unnecessary CPU polling

## Expected Results

After these optimizations, we expect:
- **Reduced context switches:** Fewer non-voluntary switches due to fewer threads
- **Lower CPU usage:** Less overhead from thread management
- **Similar or better performance:** I/O-bound workload doesn't need many threads
- **Maintained functionality:** All features still work (timers, async I/O, etc.)

## Testing

To verify the improvements:

1. **Rebuild the release binary:**
   ```bash
   cargo build --release
   ```

2. **Run the optimized version:**
   ```bash
   ./target/release/bedroom_presence_monitor --broker 192.168.4.16 --port 1883
   ```

3. **Monitor context switches:**
   ```bash
   # After running for a few minutes
   grep -E "voluntary_ctxt_switches|nonvoluntary_ctxt_switches" /proc/$(pgrep bedroom_presence)/status
   ```

4. **Compare with Python:**
   - Context switches should be closer to Python's numbers
   - Non-voluntary switches should be significantly reduced

## Trade-offs

**What we kept:**
- ✅ Multi-threaded runtime (needed for spawned timer tasks)
- ✅ Full async capabilities
- ✅ All functionality intact

**What we optimized:**
- ✅ Reduced thread count (2 instead of ~CPU cores)
- ✅ Limited blocking threads (1 instead of 512 default)
- ✅ Added periodic yields to prevent busy-waiting

**Potential concerns:**
- ⚠️ With only 2 worker threads, if we have many concurrent operations, there might be slight contention
- ✅ For this I/O-bound workload, 2 threads should be more than sufficient
- ✅ Timer tasks are lightweight and won't saturate the threads

## Conclusion

These optimizations should significantly reduce context switches (especially non-voluntary ones) while maintaining all functionality. The application is now better tuned for its I/O-bound workload profile.

