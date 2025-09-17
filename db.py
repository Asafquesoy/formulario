import os
from dotenv import load_dotenv
import queue
import threading
import pg8000

load_dotenv()

# Pool sencillito con pg8000 (hilos-safe)
class SimplePool:
    def __init__(self, min_size=1, max_size=10):
        self._q = queue.Queue(maxsize=max_size)
        self._lock = threading.Lock()
        self._size = 0
        self._min = min_size
        self._max = max_size

        for _ in range(self._min):
            self._q.put(self._new_conn())
            self._size += 1

    def _new_conn(self):
        return pg8000.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "5432")),
            database=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            timeout=10,
        )

    def getconn(self):
        try:
            return self._q.get_nowait()
        except queue.Empty:
            with self._lock:
                if self._size < self._max:
                    conn = self._new_conn()
                    self._size += 1
                    return conn
            # si está lleno, espera a que se libere uno
            return self._q.get()

    def putconn(self, conn):
        try:
            # prueba liviana: un ping
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
            self._q.put(conn)
        except Exception:
            # si está rota, crea otra
            with self._lock:
                self._size -= 1
            try:
                newc = self._new_conn()
                with self._lock:
                    self._size += 1
                self._q.put(newc)
            except Exception:
                pass

_pool = None

def init_pool():
    global _pool
    if _pool is None:
        _pool = SimplePool(min_size=1, max_size=10)

def get_conn():
    if _pool is None:
        init_pool()
    return _pool.getconn()

def put_conn(conn):
    if _pool:
        _pool.putconn(conn)
