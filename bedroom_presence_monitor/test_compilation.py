"""
Test Expression Compilation Performance

This script demonstrates the performance improvement from compiling expressions.
"""

import time
from expression_compiler import SimpleExpressionCompiler, compile_expression


def test_compilation_performance():
    """Compare performance of eval() vs compiled expressions."""
    
    # Test expression
    expression = "is_sensor_event('body', 1)"
    context_vars = ['event', 'topic', 'instance', 'state']
    
    # Helper functions (full signature)
    def is_sensor_event_full(instance, sensor, val, topic):
        if isinstance(instance, dict):
            return instance.get(sensor) == val or instance.get('data', {}).get('value') == val
        return getattr(instance, sensor, None) == val
    
    def get_sensor_value_full(instance, sensor, topic):
        if isinstance(instance, dict):
            return instance.get(sensor) or instance.get('data', {}).get('value')
        return getattr(instance, sensor, None)
    
    def matches_topic_full(instance, pattern, topic):
        if isinstance(instance, dict):
            instance_topic = instance.get('topic', '')
        else:
            instance_topic = getattr(instance, 'topic', '')
        return pattern in topic or pattern in str(instance_topic)
    
    def is_timer_full(instance, *triggers):
        if isinstance(instance, dict):
            trigger = instance.get('trigger')
        else:
            trigger = getattr(instance, 'trigger', None)
        return trigger in triggers if trigger else False
    
    helper_functions = {
        'is_sensor_event': is_sensor_event_full,
        'get_sensor_value': get_sensor_value_full,
        'matches_topic': matches_topic_full,
        'is_timer': is_timer_full,
    }
    
    # Wrapped helpers for eval (matching expression calling convention)
    def is_sensor_event_eval(sensor, val):
        return is_sensor_event_full(test_context['instance'], sensor, val, test_context['topic'])
    def get_sensor_value_eval(sensor):
        return get_sensor_value_full(test_context['instance'], sensor, test_context['topic'])
    def matches_topic_eval(pattern):
        return matches_topic_full(test_context['instance'], pattern, test_context['topic'])
    def is_timer_eval(*triggers):
        return is_timer_full(test_context['instance'], *triggers)
    
    # Create test context
    test_context = {
        'event': {'body': 1, 'topic': 'home/esp04/sensors/body'},
        'topic': 'home/esp04/sensors/body',
        'instance': {'body': 1, 'topic': 'home/esp04/sensors/body'},
        'state': 'EMPTY'
    }
    
    # Test 1: eval() approach (current)
    print("Test 1: eval() approach (current)")
    eval_context = {
        'event': test_context['event'],
        'instance': test_context['instance'],
        'topic': test_context['topic'],
        'state': test_context['state'],
        'is_sensor_event': is_sensor_event_eval,
        'get_sensor_value': get_sensor_value_eval,
        'matches_topic': matches_topic_eval,
        'is_timer': is_timer_eval,
    }
    
    iterations = 10000
    start = time.perf_counter()
    for _ in range(iterations):
        result = eval(expression, {"__builtins__": {}}, eval_context)
    eval_time = time.perf_counter() - start
    print(f"  Time for {iterations} evaluations: {eval_time*1000:.2f}ms")
    print(f"  Average per evaluation: {eval_time/iterations*1000:.4f}ms")
    print()
    
    # Test 2: Compiled approach
    print("Test 2: Compiled approach (proposed)")
    compiler = SimpleExpressionCompiler(helper_functions)
    compiled_fn = compiler.compile(expression, context_vars)
    
    start = time.perf_counter()
    for _ in range(iterations):
        result = compiled_fn(test_context)
    compiled_time = time.perf_counter() - start
    print(f"  Time for {iterations} evaluations: {compiled_time*1000:.2f}ms")
    print(f"  Average per evaluation: {compiled_time/iterations*1000:.4f}ms")
    print()
    
    # Performance comparison
    speedup = eval_time / compiled_time
    print(f"Performance Improvement:")
    print(f"  Speedup: {speedup:.1f}x faster")
    print(f"  Time saved: {(eval_time - compiled_time)*1000:.2f}ms for {iterations} evaluations")
    print()
    
    # Verify correctness
    eval_result = eval(expression, {"__builtins__": {}}, eval_context)
    compiled_result = compiled_fn(test_context)
    assert eval_result == compiled_result, "Results don't match!"
    print(f"✓ Correctness verified: both methods return {eval_result}")
    print()
    
    return speedup


def test_compilation_correctness():
    """Test that compiled expressions produce the same results as eval()."""
    
    test_cases = [
        ("is_sensor_event('body', 1)", {'instance': {'body': 1}, 'topic': 'test/body'}),
        ("is_sensor_event('body', 0)", {'instance': {'body': 0}, 'topic': 'test/body'}),
        ("is_timer('timeout', 'delay')", {'instance': {'trigger': 'timeout'}, 'topic': 'test'}),
        ("not matches_topic('health')", {'instance': {}, 'topic': 'home/esp04/sensors/body'}),
        ("is_sensor_event('health', 1) and is_sensor_event('body', 1)", 
         {'instance': {'health': 1, 'body': 1}, 'topic': 'test'}),
    ]
    
    def is_sensor_event(instance, sensor, val, topic):
        if isinstance(instance, dict):
            return instance.get(sensor) == val or instance.get('data', {}).get('value') == val
        return getattr(instance, sensor, None) == val
    
    def get_sensor_value(instance, sensor, topic):
        if isinstance(instance, dict):
            return instance.get(sensor) or instance.get('data', {}).get('value')
        return getattr(instance, sensor, None)
    
    def matches_topic(instance, pattern, topic):
        if isinstance(instance, dict):
            instance_topic = instance.get('topic', '')
        else:
            instance_topic = getattr(instance, 'topic', '')
        return pattern in topic or pattern in str(instance_topic)
    
    def is_timer(instance, *triggers):
        if isinstance(instance, dict):
            trigger = instance.get('trigger')
        else:
            trigger = getattr(instance, 'trigger', None)
        return trigger in triggers if trigger else False
    
    helper_functions = {
        'is_sensor_event': is_sensor_event,
        'get_sensor_value': get_sensor_value,
        'matches_topic': matches_topic,
        'is_timer': is_timer,
    }
    
    compiler = SimpleExpressionCompiler(helper_functions)
    context_vars = ['event', 'topic', 'instance', 'state']
    
    print("Testing compilation correctness:")
    print()
    
    all_passed = True
    for expression, test_data in test_cases:
        # Create full context
        context = {
            'event': test_data.get('instance', {}),
            'topic': test_data.get('topic', 'test/topic'),
            'instance': test_data.get('instance', {}),
            'state': test_data.get('state', 'TEST')
        }
        
        # Eval result - need to wrap helpers for eval too
        def is_sensor_event_eval(sensor, val):
            return is_sensor_event(context['instance'], sensor, val, context['topic'])
        def get_sensor_value_eval(sensor):
            return get_sensor_value(context['instance'], sensor, context['topic'])
        def matches_topic_eval(pattern):
            return matches_topic(context['instance'], pattern, context['topic'])
        def is_timer_eval(*triggers):
            return is_timer(context['instance'], *triggers)
        
        eval_helpers = {
            'is_sensor_event': is_sensor_event_eval,
            'get_sensor_value': get_sensor_value_eval,
            'matches_topic': matches_topic_eval,
            'is_timer': is_timer_eval,
        }
        eval_context = {**context, **eval_helpers}
        eval_result = eval(expression, {"__builtins__": {}}, eval_context)
        
        # Compiled result
        compiled_fn = compiler.compile(expression, context_vars)
        compiled_result = compiled_fn(context)
        
        if eval_result == compiled_result:
            print(f"  ✓ '{expression[:50]}...' -> {compiled_result}")
        else:
            print(f"  ✗ '{expression[:50]}...' -> eval: {eval_result}, compiled: {compiled_result}")
            all_passed = False
    
    print()
    if all_passed:
        print("✓ All correctness tests passed!")
    else:
        print("✗ Some tests failed!")
    
    return all_passed


if __name__ == "__main__":
    print("=" * 60)
    print("Expression Compilation Performance Test")
    print("=" * 60)
    print()
    
    # Test correctness first
    if test_compilation_correctness():
        print()
        print("=" * 60)
        print()
        
        # Then test performance
        speedup = test_compilation_performance()
        
        print("=" * 60)
        print("Summary:")
        print(f"  Compiled expressions are {speedup:.1f}x faster than eval()")
        print("  ✓ Ready for production use!")
        print("=" * 60)
    else:
        print("✗ Correctness tests failed - fix before using in production!")

