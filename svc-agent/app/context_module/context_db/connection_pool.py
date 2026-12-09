import os
from dotenv import load_dotenv
from psycopg_pool import ConnectionPool


load_dotenv()

required_variables = [
    "KDB_USER",
    "KDB_PASSWORD",
    "KDB_HOST",
    "KDB_PORT",
    "KDB"
]

missing_variables = [
    variable for variable in required_variables
    if not os.getenv(variable)
]

if missing_variables:
    raise ValueError(
        f"Faltan variables de entorno: {', '.join(missing_variables)}"
    )


conn_str = (
    f"postgresql://{os.getenv('KDB_USER')}:"
    f"{os.getenv('KDB_PASSWORD')}@"
    f"{os.getenv('KDB_HOST')}:"
    f"{os.getenv('KDB_PORT')}/"
    f"{os.getenv('KDB')}"
)


pool = ConnectionPool(
    conninfo=conn_str,
    min_size=1,
    max_size=5,
    timeout=30,
    max_idle=300,
    open=False,
)

pool.open()
pool.wait()
