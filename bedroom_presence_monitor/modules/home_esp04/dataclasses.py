from dataclasses import dataclass, field
from typing import Optional, Dict, Any, get_type_hints, get_origin, get_args
from datetime import datetime
import typing


@dataclass
class HomeEsp04State:
    """State representation for home/esp04
    
    this is a device that hold a desk led strip. It permit to lighten the desk and also capture some sensors data body
    """
    health: Optional[Dict[str, Any]] = None  # State from topic: home/esp04/sensors/health
    last_updated: Optional[datetime] = None  # Last update timestamp
    _topic_map: Dict[str, str] = field(default_factory=dict)  # Maps field names to topics

    def __post_init__(self):
        """Validate types of all fields at runtime."""
        type_hints = get_type_hints(self.__class__)
        for field_name, expected_type in type_hints.items():
            if field_name.startswith('_'):
                continue
            value = getattr(self, field_name)
            if value is not None:
                self._validate_type(field_name, value, expected_type)

    def _validate_type(self, field_name: str, value: Any, expected_type: Any) -> None:
        """Validate that a value matches the expected type."""
        origin = get_origin(expected_type)
        args = get_args(expected_type)

        # Handle Optional types
        if origin is typing.Union:
            # Check if None is in the union (making it Optional)
            non_none_types = [t for t in args if t is not type(None)]
            if non_none_types:
                expected_type = non_none_types[0]
                origin = get_origin(expected_type)
                if origin:
                    args = get_args(expected_type)

        # Handle primitive types
        if expected_type == str and not isinstance(value, str):
            raise TypeError(f"Field {field_name} must be str, got {type(value).__name__}: {value}")
        elif expected_type == int and not isinstance(value, int):
            raise TypeError(f"Field {field_name} must be int, got {type(value).__name__}: {value}")
        elif expected_type == float and not isinstance(value, (int, float)):
            raise TypeError(f"Field {field_name} must be float, got {type(value).__name__}: {value}")
        elif expected_type == bool and not isinstance(value, bool):
            raise TypeError(f"Field {field_name} must be bool, got {type(value).__name__}: {value}")
        elif expected_type == dict or (origin is dict or (hasattr(typing, 'Dict') and origin is typing.Dict)):
            if not isinstance(value, dict):
                raise TypeError(f"Field {field_name} must be dict, got {type(value).__name__}: {value}")
        elif expected_type == list or (origin is list or (hasattr(typing, 'List') and origin is typing.List)):
            if not isinstance(value, list):
                raise TypeError(f"Field {field_name} must be list, got {type(value).__name__}: {value}")
        elif hasattr(expected_type, '__origin__'):
            # Handle generic types
            pass  # Skip complex generic validation for now
        elif not isinstance(value, expected_type):
            raise TypeError(f"Field {field_name} must be {expected_type.__name__}, got {type(value).__name__}: {value}")


from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List, get_type_hints, get_origin, get_args
from datetime import datetime
import typing


@dataclass
class SensorsBodyEvent:
    """Event from topic: home/esp04/sensors/body"""
    data: Dict[str, Any]  # Event data
    topic: str = "home/esp04/sensors/body"  # Original topic path
    timestamp: Optional[str] = None  # Event timestamp

    def __post_init__(self):
        """Validate types of all fields at runtime."""
        type_hints = get_type_hints(self.__class__)
        for field_name, expected_type in type_hints.items():
            if field_name.startswith('_'):
                continue
            value = getattr(self, field_name)
            if value is not None:
                self._validate_type(field_name, value, expected_type)

    def _validate_type(self, field_name: str, value: Any, expected_type: Any) -> None:
        """Validate that a value matches the expected type."""
        origin = get_origin(expected_type)
        args = get_args(expected_type)

        # Handle Optional types
        if origin is typing.Union:
            # Check if None is in the union (making it Optional)
            non_none_types = [t for t in args if t is not type(None)]
            if non_none_types:
                expected_type = non_none_types[0]
                origin = get_origin(expected_type)
                if origin:
                    args = get_args(expected_type)

        # Handle primitive types
        if expected_type == str and not isinstance(value, str):
            raise TypeError(f"Field {field_name} must be str, got {type(value).__name__}: {value}")
        elif expected_type == int and not isinstance(value, int):
            raise TypeError(f"Field {field_name} must be int, got {type(value).__name__}: {value}")
        elif expected_type == float and not isinstance(value, (int, float)):
            raise TypeError(f"Field {field_name} must be float, got {type(value).__name__}: {value}")
        elif expected_type == bool and not isinstance(value, bool):
            raise TypeError(f"Field {field_name} must be bool, got {type(value).__name__}: {value}")
        elif expected_type == dict or (origin is dict or (hasattr(typing, 'Dict') and origin is typing.Dict)):
            if not isinstance(value, dict):
                raise TypeError(f"Field {field_name} must be dict, got {type(value).__name__}: {value}")
        elif expected_type == list or (origin is list or (hasattr(typing, 'List') and origin is typing.List)):
            if not isinstance(value, list):
                raise TypeError(f"Field {field_name} must be list, got {type(value).__name__}: {value}")
        elif hasattr(expected_type, '__origin__'):
            # Handle generic types
            pass  # Skip complex generic validation for now
        elif not isinstance(value, expected_type):
            raise TypeError(f"Field {field_name} must be {expected_type.__name__}, got {type(value).__name__}: {value}")


