import time
import json
import random
import threading
import numpy as np
import psycopg2
from psycopg2.extras import RealDictCursor
import redis

# Database & Cache Connections
pg_conn = psycopg2.connect(
    host="localhost",
    port=5432,
    database="ecommerce_db",
    user="admin",
    password="password123"
)
pg_cursor = pg_conn.cursor(cursor_factory=RealDictCursor)

redis_client = redis.Redis(host="localhost", port=6379, decode_responses=True)

# Metrics Tracker
metrics = {
    "read_latencies": [],
    "write_latencies": [],
    "hits": 0,
    "misses": 0
}

def reset_metrics():
    metrics["read_latencies"] = []
    metrics["write_latencies"] = []
    metrics["hits"] = 0
    metrics["misses"] = 0
    redis_client.flushall()

def serialize_row(row):
    data = dict(row)
    data["price"] = float(data["price"])
    data["updated_at"] = str(data["updated_at"])
    return data

# ---------------------------------------------------------
# 1. No Cache (PostgreSQL Only)
# ---------------------------------------------------------
def get_product_no_cache(product_id: int):
    pg_cursor.execute("SELECT * FROM products WHERE product_id = %s", (product_id,))
    return pg_cursor.fetchone()

def update_price_no_cache(product_id: int, new_price: float):
    pg_cursor.execute("UPDATE products SET price = %s, updated_at = NOW() WHERE product_id = %s", (new_price, product_id))
    pg_conn.commit()

# ---------------------------------------------------------
# 2. Cache-Aside (Lazy Loading, TTL = 300s)
# ---------------------------------------------------------
def get_product_cache_aside(product_id: int):
    cache_key = f"product:{product_id}"
    cached_data = redis_client.get(cache_key)
    if cached_data:
        metrics["hits"] += 1
        return json.loads(cached_data)

    metrics["misses"] += 1
    pg_cursor.execute("SELECT * FROM products WHERE product_id = %s", (product_id,))
    row = pg_cursor.fetchone()
    if row:
        redis_client.setex(cache_key, 300, json.dumps(serialize_row(row)))
    return row

def update_price_cache_aside(product_id: int, new_price: float):
    pg_cursor.execute("UPDATE products SET price = %s, updated_at = NOW() WHERE product_id = %s", (new_price, product_id))
    pg_conn.commit()
    redis_client.delete(f"product:{product_id}")

# ---------------------------------------------------------
# 3. Write-Through (Synchronous Dual Write)
# ---------------------------------------------------------
def get_product_write_through(product_id: int):
    return get_product_cache_aside(product_id)

def update_price_write_through(product_id: int, new_price: float):
    pg_cursor.execute(
        "UPDATE products SET price = %s, updated_at = NOW() WHERE product_id = %s RETURNING *",
        (new_price, product_id)
    )
    updated_row = pg_cursor.fetchone()
    pg_conn.commit()
    if updated_row:
        redis_client.setex(f"product:{product_id}", 300, json.dumps(serialize_row(updated_row)))

# ---------------------------------------------------------
# 4. Write-Behind (Async Queue with 5s Batch Worker)
# ---------------------------------------------------------
stop_worker = False

def write_behind_worker():
    worker_conn = psycopg2.connect(
        host="localhost", port=5432, database="ecommerce_db", user="admin", password="password123"
    )
    worker_cur = worker_conn.cursor()
    while not stop_worker:
        time.sleep(5)
        batch = []
        while True:
            item = redis_client.lpop("write_behind_queue")
            if not item:
                break
            batch.append(json.loads(item))
        
        if batch:
            for entry in batch:
                worker_cur.execute(
                    "UPDATE products SET price = %s, updated_at = NOW() WHERE product_id = %s",
                    (entry["price"], entry["product_id"])
                )
            worker_conn.commit()
    worker_cur.close()
    worker_conn.close()

def get_product_write_behind(product_id: int):
    return get_product_cache_aside(product_id)
