from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.store.postgres import PostgresStore
from langgraph.store.base import TTLConfig
from psycopg_pool import ConnectionPool


def create_memory(pool: ConnectionPool):
    # short-term memory
    checkpointer = PostgresSaver(conn=pool)

    # long-term memory
    ttl_config: TTLConfig = {
        "default_ttl": 1440,  # minutes, 24 hours
        "sweep_interval_minutes": 30,
        "refresh_on_read": False,
    }
    store = PostgresStore(conn=pool, ttl=ttl_config)

    return checkpointer, store
