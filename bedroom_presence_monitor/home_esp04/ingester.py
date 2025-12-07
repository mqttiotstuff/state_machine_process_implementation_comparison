import json
from typing import Dict, Any, Optional
from datetime import datetime

from . import dataclasses as dc_module
from .dataclasses import *


class HomeEsp04PayloadIngester:
    """Standalone payload ingester for home/esp04 (no database required)"""
    
    def __init__(self, db, main_topic: str):
        """Initialize ingester. db parameter is ignored for standalone version."""
        self.main_topic = main_topic
        # Embedded schema information
        self._schema_map = {
            "home/esp04/sensors/body": {
                "topic": "home/esp04/sensors/body",
                "is_json": True,
                "is_structured": False,
                "field_type": "integer",
                "topic_type": "event",
                "fields": []
            },
            "home/esp04/sensors/health": {
                "topic": "home/esp04/sensors/health",
                "is_json": True,
                "is_structured": False,
                "field_type": "integer",
                "topic_type": "state",
                "fields": []
            }
        }
    
    def _convert_value(self, value: Any, field_type: str, field_name: str) -> Any:
        """Convert and validate a value to the expected type."""
        if value is None:
            return None
        
        field_type_lower = field_type.lower()
        
        try:
            if field_type_lower == 'integer':
                if not isinstance(value, int):
                    value = int(value)
                return value
            elif field_type_lower == 'number':
                if not isinstance(value, (int, float)):
                    value = float(value)
                return value
            elif field_type_lower == 'boolean':
                if isinstance(value, bool):
                    return value
                if isinstance(value, str):
                    return value.lower() in ('true', '1', 'yes', 'on')
                return bool(value)
            elif field_type_lower == 'string':
                return str(value)
            else:
                return value
        except (ValueError, TypeError) as e:
            raise TypeError(f"Failed to convert field {field_name} to {field_type}: {e}")
    
    def ingest(self, topic: str, payload: str, timestamp: Optional[str] = None) -> Dict[str, Any]:
        """Ingest a payload and return event or state instance."""
        if topic not in self._schema_map:
            return {
                "error": f"Topic not found: {topic}",
                "success": False
            }
        
        schema_info = self._schema_map[topic]
        topic_type = schema_info["topic_type"]
        
        # Parse payload - sensors send integers (0 or 1) as JSON
        try:
            parsed_data = json.loads(payload)
            # If it's just a number, wrap it in a dict
            if not isinstance(parsed_data, dict):
                parsed_data = {'value': parsed_data}
        except json.JSONDecodeError:
            # Try to parse as integer directly
            try:
                parsed_data = {'value': int(payload)}
            except ValueError:
                parsed_data = {'value': payload}
        
        # Create instance based on type
        if topic_type == 'event':
            return self._create_event(topic, parsed_data, schema_info, timestamp)
        elif topic_type == 'state':
            return self._create_state_update(topic, parsed_data, schema_info, timestamp)
        else:
            return {
                "error": f"Unknown topic type: {topic_type}",
                "success": False
            }
    
    def _create_event(self, topic: str, data: Dict[str, Any], schema_info: dict, timestamp: Optional[str]) -> Dict[str, Any]:
        """Create a typed event dataclass instance with validation."""
        # Find the event class for this topic
        topic_parts = topic.split('/')
        class_name_base = '_'.join(topic_parts[2:]).title().replace('-', '_').replace('/', '_').replace('_', '')
        if not class_name_base:
            class_name_base = topic.replace('/', '_').title().replace('-', '_').replace('_', '')
        event_class_name = class_name_base + 'Event'
        
        # Try to get the event class from dataclasses module
        event_class = getattr(dc_module, event_class_name, None)
        
        # For body sensor, create event with body value
        if "body" in topic:
            # The event class expects a 'data' field, but we'll add a 'body' attribute for easier access
            if event_class:
                try:
                    # Create instance with data dict containing the value
                    instance = event_class(
                        data={'value': data.get('value', 0)},
                        topic=topic,
                        timestamp=timestamp or datetime.now().isoformat()
                    )
                    # Add a 'body' attribute for easier access in state machine conditions
                    instance.body = int(data.get('value', 0))
                    return {'type': 'event', 'instance': instance, 'success': True}
                except Exception as e:
                    # Fallback to dict
                    pass
            
            # Fallback: create dict instance
            instance = {
                'topic': topic,
                'timestamp': timestamp or datetime.now().isoformat(),
                'data': {'value': data.get('value', 0)},
                'body': int(data.get('value', 0))
            }
            return {'type': 'event', 'instance': instance, 'success': True}
        
        # For other events, use standard processing
        if not event_class:
            instance = {'topic': topic, 'timestamp': timestamp or datetime.now().isoformat()}
            if schema_info.get("is_json"):
                instance['data'] = data
            else:
                instance['payload'] = self._convert_value(data.get('value', str(data)), 'string', 'payload')
            return {'type': 'event', 'instance': instance, 'success': True}
        
        # Create typed instance
        kwargs = {'topic': topic, 'timestamp': timestamp or datetime.now().isoformat()}
        if schema_info.get("is_json"):
            kwargs['data'] = data
        else:
            kwargs['payload'] = self._convert_value(data.get('value', str(data)), 'string', 'payload')
        
        try:
            instance = event_class(**kwargs)
            return {'type': 'event', 'instance': instance, 'success': True}
        except TypeError as e:
            return {
                "error": f"Type validation failed for event {topic}: {e}",
                "success": False
            }
    
    def _create_state_update(self, topic: str, data: Dict[str, Any], schema_info: dict, timestamp: Optional[str]) -> Dict[str, Any]:
        """Create a state update with type validation."""
        field_name = topic.split('/')[-1].replace('-', '_').replace('.', '_')
        
        # For health sensor, extract the value
        value = data.get('value', 0)
        validated_data = {'value': self._convert_value(value, schema_info.get("field_type", "integer"), 'value')}
        
        # Add a 'health' attribute for easier access
        validated_data['health'] = int(value)
        
        return {
            "type": "state",
            "instance": {
                "field_name": field_name,
                "data": validated_data,
                "topic": topic,
                "health": int(value)  # Add for easier access in conditions
            },
            "success": True
        }
