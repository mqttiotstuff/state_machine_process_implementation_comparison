import json
from typing import Dict, Any, Optional
from datetime import datetime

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
        "is_json": true,
        "is_structured": false,
        "field_type": "integer",
        "topic_type": "event",
        "fields": [
                {
                        "name": "value",
                        "type": "integer",
                        "nullable": false
                }
        ]
},
        "home/esp04/sensors/health": {
        "topic": "home/esp04/sensors/health",
        "is_json": true,
        "is_structured": false,
        "field_type": "integer",
        "topic_type": "state",
        "fields": [
                {
                        "name": "value",
                        "type": "integer",
                        "nullable": false
                }
        ]
},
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
        
        # Parse payload
        if schema_info["is_json"]:
            try:
                parsed_data = json.loads(payload)
                if not isinstance(parsed_data, dict):
                    parsed_data = {'value': parsed_data}
            except json.JSONDecodeError as e:
                return {
                    "error": f"Invalid JSON payload: {e}",
                    "success": False
                }
        else:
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
        class_name_base = '_'.join(topic_parts[2:]).title().replace('-', '_').replace('/', '_')
        if not class_name_base:
            class_name_base = topic.replace('/', '_').title().replace('-', '_')
        event_class_name = class_name_base + 'Event'
        
        # Try to get the event class
        event_class = globals().get(event_class_name)
        if not event_class:
            # Fallback to dict if class not found
            instance = {'topic': topic, 'timestamp': timestamp}
            if schema_info["fields"] and schema_info["is_structured"]:
                for field in schema_info["fields"]:
                    instance[field["name"]] = self._convert_value(data.get(field["name"]), field["type"], field["name"])
            elif schema_info["is_json"]:
                instance['data'] = data
            else:
                instance['payload'] = self._convert_value(data.get('value', str(data)), 'string', 'payload')
            return {'type': 'event', 'instance': instance, 'success': True}
        
        # Create typed instance
        kwargs = {'topic': topic, 'timestamp': timestamp}
        
        if schema_info["fields"] and schema_info["is_structured"]:
            for field in schema_info["fields"]:
                field_name = field["name"].replace('-', '_').replace('.', '_')
                value = data.get(field["name"])
                if value is not None:
                    kwargs[field_name] = self._convert_value(value, field["type"], field_name)
                elif not field["nullable"]:
                    raise ValueError(f"Required field {field_name} is missing for event {topic}")
        elif schema_info["is_json"]:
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
        
        # Convert and validate data based on schema
        validated_data = data
        if schema_info["fields"] and schema_info["is_structured"]:
            validated_data = {}
            for field in schema_info["fields"]:
                field_name_inner = field["name"].replace('-', '_').replace('.', '_')
                value = data.get(field["name"])
                if value is not None:
                    validated_data[field_name_inner] = self._convert_value(value, field["type"], field_name_inner)
                elif not field["nullable"]:
                    raise ValueError(f"Required field {field_name_inner} is missing for state {topic}")
        elif not schema_info["is_json"]:
            # For non-JSON, ensure value is properly typed
            value = data.get('value', str(data))
            validated_data = {'value': self._convert_value(value, schema_info.get("field_type", "string"), 'value')}
        
        return {
            "type": "state",
            "instance": {
                "field_name": field_name,
                "data": validated_data,
                "topic": topic
            },
            "success": True
        }
