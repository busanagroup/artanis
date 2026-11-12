---
inclusion: fileMatch
fileMatchPattern: '**/*.py'
---

# Backend Code Conventions

## Code Style

- Black 100-char lines, isort, mypy strict
- Copyright headers required on source files
- Use absolute imports; first-party packages are `artanis` and `ecf`

## ORM Entities

Extend `artanis.sqlentity.sqlorm.Entity`, place in `ecf/tbl/`:

```python

from artanis.sqlentity import fields
from artanis.sqlentity.indexes import Index, UniqueIndex
from artanis.sqlentity.sqlorm import Entity

class MyEntity(Entity):    
    myfield = fields.CharField(max_length=24, label='Company')
```

## API Services

Extend `ecf.core.apisvc.APIService`, place in `ecf/api/`:

```python
from ecf.core.apisvc import APIService
from starlette.requests import Request

class MyService(APIService):
    description = "My endpoint"

    @published(path='/my-function', methods=['GET'])
    async def my_function(self, req: Request) -> str:
        ...
```

## MVC Services

Extend `ecf.core.mvcsvc.MVCService`, place in `ecf/mvc/`.

## Background Tasks

Use `task_broker`:

```python
from artanis.taskiq.broker import task_broker

@task_broker.task
async def my_task(param: str) -> None:
    ...
```

## Config Access

```python
from artanis.config import Configuration

config = Configuration.get_default_instance(create_instance=False)
value = config.get_property_value(config.SOME_PROPERTY, default)
```

## Utilities

- **Password hashing**: `ecf.core.ecfutils.get_hash_key()`
- **Exceptions**: `ecf.core.ecfexceptions.ECFServiceError`
- **Auth**: User entity at `ecf/tbl/efusrs.py`, check via `efusrs.check_user_auth()`