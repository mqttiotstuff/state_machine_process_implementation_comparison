# home_esp04 Module

Generated module for main topic: `home/esp04`

## Contents

- **dataclasses.py**: State and event dataclass definitions
- **ingester.py**: Payload ingester for parsing MQTT messages
- **__init__.py**: Module exports

## Usage

```python
from home_esp04 import *
from home_esp04 import HomeEsp04PayloadIngester

# Use the dataclasses
state = HomeEsp04State()

# Use the ingester
ingester = HomeEsp04PayloadIngester(db, 'home/esp04')
result = ingester.ingest('home/esp04/app', '{"value": 42}')
```
