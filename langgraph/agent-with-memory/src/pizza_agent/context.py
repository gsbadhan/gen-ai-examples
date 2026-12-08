from pydantic import BaseModel


class Context(BaseModel):
    """Runtime context passed to tools and nodes. user_id namespaces long-term memory."""

    user_id: str
