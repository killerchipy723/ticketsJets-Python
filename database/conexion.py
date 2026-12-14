# database/conexion.py
import pymysql
from dbutils.pooled_db import PooledDB
from config import DB_CFG, conectar as conectar_config, logger, pool as config_pool

pool = config_pool


def conectar():
    """Devuelve una conexión desde el pool configurado en config.py."""
    global pool
    if pool is not None:
        return conectar_config()

    # Respaldo por si el pool principal no se inicializó al importar config.py
    pool = PooledDB(
        creator=pymysql,
        maxconnections=int(DB_CFG.get("maxconnections", 30)),
        mincached=int(DB_CFG.get("mincached", 5)),
        maxcached=int(DB_CFG.get("maxcached", 10)),
        blocking=True,
        host=DB_CFG.get("host", "192.168.1.34"),
        port=int(DB_CFG.get("port", 3306)),
        user=DB_CFG.get("user", "inclub"),
        password=DB_CFG.get("password", "inclub123"),
        database=DB_CFG.get("dbname", "inclub_offline"),
        autocommit=False,
        charset="utf8mb4",
        connect_timeout=int(DB_CFG.get("connect_timeout", 5)),
    )
    logger.info(
        f"Pool MySQL (conexion.py) -> {DB_CFG.get('host')}:{DB_CFG.get('port')}/{DB_CFG.get('dbname')}"
    )
    return pool.connection()