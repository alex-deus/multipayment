from uuid import uuid4

__all__ = ["get_uuid4"]


def get_uuid4() -> str:
    return str(uuid4()).replace("-", "")
