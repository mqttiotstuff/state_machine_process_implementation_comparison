#!/usr/bin/env python3
"""
Memory Optimization Implementation Script

This script applies memory optimizations to the bedroom_presence_monitor.
Run this to automatically apply Phase 1 optimizations.
"""

import sys
from pathlib import Path
import re


def apply_message_history_limit():
    """Add message history limit to state_machine_engine.py"""
    file_path = Path(__file__).parent / "lib_state_machine" / "state_machine_engine.py"
    
    if not file_path.exists():
        print(f"❌ {file_path} not found")
        return False
    
    content = file_path.read_text()
    
    # Check if already optimized
    if "MAX_MESSAGE_HISTORY" in content:
        print("✓ Message history limit already applied")
        return True
    
    # Add constant after class definition
    class_def_match = re.search(r'class StateMachineEngine:.*?def __init__', content, re.DOTALL)
    if not class_def_match:
        print("❌ Could not find StateMachineEngine class")
        return False
    
    insert_pos = class_def_match.end() - len("def __init__")
    
    constant = '''
    # Memory optimization: Limit message history size
    MAX_MESSAGE_HISTORY = 100  # Keep only last 100 messages
    
    '''
    
    new_content = content[:insert_pos] + constant + content[insert_pos:]
    
    # Find process_message method and add limit check
    process_msg_match = re.search(
        r'(self\.message_history\.append\([^)]+\))',
        new_content
    )
    
    if process_msg_match:
        append_line = process_msg_match.group(1)
        replacement = f'''{append_line}
            # Limit history size to prevent unbounded growth
            if len(self.message_history) > self.MAX_MESSAGE_HISTORY:
                self.message_history.pop(0)  # Remove oldest message'''
        
        new_content = new_content.replace(append_line, replacement, 1)
    
    # Backup and write
    backup = file_path.with_suffix('.py.backup')
    file_path.rename(backup)
    print(f"✓ Backed up to {backup}")
    
    file_path.write_text(new_content)
    print("✓ Applied message history limit")
    return True


def apply_state_history_limit():
    """Add state history limit to state_machine.py"""
    file_path = Path(__file__).parent / "lib_state_machine" / "state_machine.py"
    
    if not file_path.exists():
        print(f"❌ {file_path} not found")
        return False
    
    content = file_path.read_text()
    
    # Check if already optimized
    if "MAX_STATE_HISTORY" in content:
        print("✓ State history limit already applied")
        return True
    
    # Add constant in StateMachine class
    class_def_match = re.search(
        r'class StateMachine:.*?state_history: List\[Dict\[str, Any\]\] = field\(default_factory=list\)',
        content,
        re.DOTALL
    )
    
    if not class_def_match:
        print("❌ Could not find StateMachine class")
        return False
    
    # Find state_history field and add constant after it
    state_history_match = re.search(
        r'state_history: List\[Dict\[str, Any\]\] = field\(default_factory=list\)',
        content
    )
    
    if not state_history_match:
        print("❌ Could not find state_history field")
        return False
    
    insert_pos = state_history_match.end()
    
    constant = '''
    # Memory optimization: Limit state history size
    MAX_STATE_HISTORY = 50  # Keep only last 50 transitions
    
    '''
    
    new_content = content[:insert_pos] + constant + content[insert_pos:]
    
    # Find all state_history.append calls and add limit
    append_pattern = r'(self\.state_history\.append\([^)]+\))'
    matches = list(re.finditer(append_pattern, new_content))
    
    if matches:
        # Replace last occurrence (in process_event method)
        last_match = matches[-1]
        append_line = last_match.group(1)
        replacement = f'''{append_line}
            # Limit history size to prevent unbounded growth
            if len(self.state_history) > self.MAX_STATE_HISTORY:
                self.state_history.pop(0)  # Remove oldest transition'''
        
        new_content = new_content[:last_match.start()] + replacement + new_content[last_match.end():]
    
    # Backup and write
    backup = file_path.with_suffix('.py.backup')
    file_path.rename(backup)
    print(f"✓ Backed up to {backup}")
    
    file_path.write_text(new_content)
    print("✓ Applied state history limit")
    return True


def apply_dsl_cleanup():
    """Add DSL cleanup to main.py"""
    file_path = Path(__file__).parent / "main.py"
    
    if not file_path.exists():
        print(f"❌ {file_path} not found")
        return False
    
    content = file_path.read_text()
    
    # Check if already optimized
    if "# Memory optimization: Clear DSL objects" in content:
        print("✓ DSL cleanup already applied")
        return True
    
    # Find where state_machine is compiled
    compile_match = re.search(
        r'state_machine = compile_all_expressions\(state_machine, helper_functions\)',
        content
    )
    
    if not compile_match:
        print("❌ Could not find compilation point")
        return False
    
    insert_pos = compile_match.end()
    
    cleanup = '''
    
    # Memory optimization: Clear DSL objects after compilation (no longer needed)
    del sm_dsl
    # Note: state_machine_config kept for metadata if needed
    '''
    
    new_content = content[:insert_pos] + cleanup + content[insert_pos:]
    
    # Backup and write
    backup = file_path.with_suffix('.py.backup')
    file_path.rename(backup)
    print(f"✓ Backed up to {backup}")
    
    file_path.write_text(new_content)
    print("✓ Applied DSL cleanup")
    return True


def main():
    """Apply Phase 1 memory optimizations."""
    print("=" * 80)
    print("Memory Optimization - Phase 1 (Quick Wins)")
    print("=" * 80)
    print()
    
    optimizations = [
        ("Message History Limit", apply_message_history_limit),
        ("State History Limit", apply_state_history_limit),
        ("DSL Cleanup", apply_dsl_cleanup),
    ]
    
    results = []
    for name, func in optimizations:
        print(f"\n📦 Applying: {name}")
        print("-" * 80)
        try:
            success = func()
            results.append((name, success))
        except Exception as e:
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()
            results.append((name, False))
    
    print("\n" + "=" * 80)
    print("Summary")
    print("=" * 80)
    
    for name, success in results:
        status = "✓" if success else "✗"
        print(f"{status} {name}")
    
    all_success = all(success for _, success in results)
    
    if all_success:
        print("\n✅ All optimizations applied successfully!")
        print("\nNext steps:")
        print("1. Test the application: python3 main.py")
        print("2. Profile memory: python3 profile_memory.py --duration 60")
        print("3. Verify functionality works correctly")
    else:
        print("\n⚠️  Some optimizations failed. Check errors above.")
        print("You may need to apply changes manually.")
    
    print("\n" + "=" * 80)


if __name__ == "__main__":
    main()

