
from cassandra.cluster import Cluster
from collections import namedtuple
from dotenv import load_dotenv
from threading import Lock
import os

load_dotenv()

CASSANDRA_HOST = os.getenv("CASSANDRA_HOST", "127.0.0.1")
CASSANDRA_PORT = int(os.getenv("CASSANDRA_PORT", "9042"))
KEYSPACE = os.getenv("CASSANDRA_KEYSPACE", "retail")

OrderItem = namedtuple(
    "OrderItem",
    ["product", "category", "quantity", "unit_price"]
)

cluster = None
session = None
connection_lock = Lock()


def connect_db():
    global cluster, session

    if session is not None and not session.is_shutdown:
        return session

    with connection_lock:
        if session is not None and not session.is_shutdown:
            return session

        cluster = Cluster(
            [CASSANDRA_HOST],
            port=CASSANDRA_PORT
        )

        cluster.register_user_type(
            KEYSPACE,
            "order_item",
            OrderItem
        )

        try:
            session = cluster.connect(KEYSPACE)
            return session

        except Exception:
            cluster.shutdown()
            cluster = None
            session = None
            raise


def close_db():
    pass


def shutdown_db():
    global cluster, session

    with connection_lock:
        if session is not None:
            session.shutdown()
            session = None

        if cluster is not None:
            cluster.shutdown()
            cluster = None

