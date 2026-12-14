# config.py
import json
import logging
import os
import sys
import pymysql
from dbutils.pooled_db import PooledDB

CONFIG_POR_DEFECTO = {
    "database": {
        "host": "192.168.100.11",
        "port": 3306,
        "user": "inclub",
        "password": "inclub123",
        "dbname": "inclub_offline",
        "maxconnections": 30,
        "mincached": 5,
        "maxcached": 10,
        "connect_timeout": 5,
    },
    "impresoras": {
        "impresora_tickets": "DEFAULT",
        "impresora_reportes": "PDF_Printer",
        "impresion_silenciosa": False,
    },
    "general": {
        "nombre_sucursal": "Boletería Principal",
        "modo_debug": False,
    },
}


def obtener_carpeta_app() -> str:
    """Carpeta externa junto al .exe (o raíz del proyecto en desarrollo)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def obtener_carpeta_recursos() -> str:
    """Carpeta de recursos empaquetados (_internal en --onedir o raíz en .py)."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))


def _configurar_logger(carpeta_app: str, debug: bool = False) -> logging.Logger:
    carpeta_logs = os.path.join(carpeta_app, "logs")
    os.makedirs(carpeta_logs, exist_ok=True)
    ruta_log = os.path.join(carpeta_logs, "ticketsjets.log")

    logger = logging.getLogger("TicketsJets")
    logger.setLevel(logging.DEBUG if debug else logging.INFO)

    if not logger.handlers:
        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        file_handler = logging.FileHandler(ruta_log, encoding="utf-8")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

        if sys.stderr is not None:
            stream_handler = logging.StreamHandler(sys.stderr)
            stream_handler.setFormatter(formatter)
            logger.addHandler(stream_handler)

    return logger


def cargar_configuracion():
    carpeta_app = obtener_carpeta_app()
    os.makedirs(os.path.join(carpeta_app, "logs"), exist_ok=True)

    ruta_json = os.path.join(carpeta_app, "config.json")
    ruta_sin_ext = os.path.join(carpeta_app, "config")
    ruta_cfg = ruta_sin_ext if os.path.exists(ruta_sin_ext) else ruta_json

    if not os.path.exists(ruta_cfg):
        with open(ruta_cfg, "w", encoding="utf-8") as f:
            json.dump(CONFIG_POR_DEFECTO, f, indent=4, ensure_ascii=False)
        cfg_data = json.loads(json.dumps(CONFIG_POR_DEFECTO))
    else:
        try:
            with open(ruta_cfg, "r", encoding="utf-8-sig") as f:
                data = json.load(f)
            cfg_data = {
                "database": {
                    **CONFIG_POR_DEFECTO["database"],
                    **data.get("database", {}),
                },
                "impresoras": {
                    **CONFIG_POR_DEFECTO["impresoras"],
                    **data.get("impresoras", {}),
                },
                "general": {
                    **CONFIG_POR_DEFECTO["general"],
                    **data.get("general", {}),
                },
            }
        except Exception as exc:
            cfg_data = json.loads(json.dumps(CONFIG_POR_DEFECTO))
            logger = _configurar_logger(carpeta_app, debug=True)
            logger.error(f"Error leyendo {ruta_cfg}, usando defaults: {exc}")
            return cfg_data, logger

    logger = _configurar_logger(
        carpeta_app, debug=bool(cfg_data["general"].get("modo_debug", False))
    )
    return cfg_data, logger


CFG, logger = cargar_configuracion()
DB_CFG = CFG["database"]

pool = None
try:
    pool = PooledDB(
        creator=pymysql,
        maxconnections=int(DB_CFG.get("maxconnections", 30)),
        mincached=int(DB_CFG.get("mincached", 5)),
        maxcached=int(DB_CFG.get("maxcached", 10)),
        blocking=True,
        host=DB_CFG.get("host", "192.168.100.11"),
        port=int(DB_CFG.get("port", 3306)),
        user=DB_CFG.get("user", "inclub"),
        password=DB_CFG.get("password", "inclub123"),
        database=DB_CFG.get("dbname", "inclub_offline"),
        autocommit=False,
        charset="utf8mb4",
        connect_timeout=int(DB_CFG.get("connect_timeout", 5)),
    )
    logger.info(
        f"Pool MySQL inicializado -> {DB_CFG.get('host')}:{DB_CFG.get('port')}/"
        f"{DB_CFG.get('dbname')}"
    )
except Exception as exc:
    logger.error(f"No se pudo inicializar el pool MySQL al arrancar: {exc}")


def conectar():
    if pool is None:
        raise ConnectionError(
            "No hay conexión disponible con MySQL. Revise 'host', 'port', "
            "'user', 'password' y 'dbname' en config.json."
        )
    return pool.connection()