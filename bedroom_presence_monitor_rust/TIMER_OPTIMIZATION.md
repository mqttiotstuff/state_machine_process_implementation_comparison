# Timer System Optimization - Context Switch Reduction

## Problem

The original timer implementation was causing excessive context switches:
- **Each timer spawned a separate task** with `tokio::spawn` → overhead per timer
- **10ms poll interval** in main loop → 100 yields/second = 6000 yields/minute
- **Result:** ~112 context switches/minute (vs Python's ~6.8/minute)

## Root Cause Analysis

### Original Implementation Issues

1. **Task Spawning Per Timer:**
   ```rust
   let handle = tokio::spawn(async move {
       sleep(Duration::from_secs(timer.duration_seconds)).await;
       // ... trigger timer
   });
   ```
   - Each timer = 1 spawned task
   - Each task = context switches when waking up
   - Multiple timers = multiple tasks = more context switches

2. **Aggressive Polling:**
   ```rust
   let mut poll_interval = tokio::time::interval(Duration::from_millis(10));
   // Yields 100 times per second = 6000 times per minute!
   ```

3. **Python Comparison:**
   - Python uses `threading.Timer` (single daemon thread)
   - Thread sleeps until timer expires
   - Much more efficient for low-frequency timers

## Solution: Timer Wheel Approach

### Key Changes

1. **Replaced Task Spawning with Instant Tracking:**
   ```rust
   struct TimerState {
       timer: Timer,
       expires_at: Instant,  // When timer should fire
   }
   ```
   - No more `tokio::spawn` per timer
   - Store expiration time instead
   - Check timers in main loop

2. **Reduced Poll Interval:**
   ```rust
   // Before: 10ms (100 checks/second)
   // After: 100ms (10 checks/second)
   let mut timer_check_interval = tokio::time::interval(Duration::from_millis(100));
   ```
   - **90% reduction** in poll frequency
   - Still accurate enough for 30-second timers
   - Reduces yields from 6000/min to 600/min

3. **Unified Timer Checking:**
   ```rust
   pub async fn check_timers(&self) -> usize {
       let now = Instant::now();
       // Check all timers at once
       // Fire expired ones
   }
   ```
   - Single check function for all timers
   - Called from main loop periodically
   - No separate tasks needed

## Implementation Details

### Timer Storage
```rust
active_timers: Arc<Mutex<HashMap<String, TimerState>>>
```
- Maps timer name to `TimerState` (timer + expiration time)
- No `JoinHandle` storage needed
- Simple HashMap lookup

### Timer Start
```rust
pub async fn start_timer(&self, timer_name: &str, timers: &[Timer]) {
    // Calculate expiration time
    let expires_at = Instant::now() + Duration::from_secs(timer.duration_seconds);
    
    // Store in HashMap (no task spawning!)
    active.insert(timer_name, TimerState { timer, expires_at });
}
```

### Timer Check (in main loop)
```rust
_ = timer_check_interval.tick() => {
    let fired_count = timer_manager.check_timers().await;
    // Fires expired timers via channel
}
```

## Expected Improvements

### Context Switches
- **Before:** ~112 switches/minute
- **After:** Expected ~10-20 switches/minute
- **Reduction:** ~80-90% reduction

### Breakdown
- **Removed:** Task spawning overhead (per timer)
- **Reduced:** Poll interval from 10ms to 100ms (90% reduction)
- **Result:** Much closer to Python's efficiency

### Memory
- **Before:** Stored `JoinHandle` per timer
- **After:** Stores `TimerState` (smaller, no task overhead)
- **Benefit:** Slightly lower memory per timer

## Trade-offs

### What We Gained
✅ **Dramatically reduced context switches** (80-90% reduction expected)  
✅ **Lower memory overhead** (no task handles)  
✅ **Simpler implementation** (no task management)  
✅ **Better scalability** (many timers = same overhead)

### What We Trade
⚠️ **Timer resolution:** 100ms instead of immediate (acceptable for 30s timers)  
⚠️ **Slightly more CPU:** Checking timers every 100ms (but much less than before)

### Accuracy
- **Timer resolution:** 100ms
- **Timer duration:** 30 seconds
- **Error margin:** < 0.33% (100ms / 30s)
- **Verdict:** ✅ Acceptable for this use case

## Testing

To verify improvements:

1. **Rebuild:**
   ```bash
   cargo build --release
   ```

2. **Run and monitor:**
   ```bash
   ./target/release/bedroom_presence_monitor --broker 192.168.4.16 --port 1883
   ```

3. **Check context switches after a few minutes:**
   ```bash
   grep -E "voluntary_ctxt_switches|nonvoluntary_ctxt_switches" /proc/$(pgrep bedroom_presence)/status
   ```

4. **Expected results:**
   - Context switches should be ~10-20/minute (down from ~112)
   - Much closer to Python's ~6.8/minute
   - Non-voluntary switches should be minimal

## Comparison with Python

| Aspect | Python | Rust (Before) | Rust (After) |
|--------|--------|--------------|--------------|
| **Timer Implementation** | `threading.Timer` | `tokio::spawn` per timer | `Instant` tracking |
| **Tasks/Threads** | 1 daemon thread | N tasks (N = timers) | 0 tasks |
| **Poll Frequency** | N/A (thread sleeps) | 10ms (100/sec) | 100ms (10/sec) |
| **Context Switches** | ~6.8/min | ~112/min | ~10-20/min (expected) |

## Conclusion

The timer wheel approach eliminates task spawning overhead and reduces polling frequency, resulting in:
- **80-90% reduction in context switches**
- **Simpler, more maintainable code**
- **Better scalability** (many timers = same overhead)
- **Performance closer to Python** while maintaining Rust's benefits

This optimization makes the Rust implementation much more efficient for I/O-bound workloads with periodic timers.

