from __future__ import annotations

import os
from contextlib import contextmanager

from werkzeug.security import check_password_hash, generate_password_hash


class DatabaseConfigError(RuntimeError):
    pass


def _mysql_connector():
    try:
        import mysql.connector  # type: ignore
    except ImportError as exc:
        raise DatabaseConfigError(
            "MySQL support requires `mysql-connector-python`. Install dependencies from requirements.txt."
        ) from exc
    return mysql.connector


def _connect(**config):
    mysql_connector = _mysql_connector()
    try:
        return mysql_connector.connect(**config)
    except mysql_connector.Error as exc:  # type: ignore[attr-defined]
        host = config.get("host", "127.0.0.1")
        port = config.get("port", 3306)
        database = config.get("database")
        target = f"{host}:{port}"
        detail = f" MySQL target: {target}."
        if database:
            detail += f" Database: {database}."
        raise DatabaseConfigError(
            "Unable to connect to MySQL. Confirm the server is running and your MYSQL_* environment variables are correct."
            + detail
        ) from exc


def get_db_config() -> dict:
    return {
        "host": os.environ.get("MYSQL_HOST", "127.0.0.1"),
        "port": int(os.environ.get("MYSQL_PORT", "3306")),
        "user": os.environ.get("MYSQL_USER", "root"),
        "password": os.environ.get("MYSQL_PASSWORD", ""),
        "database": os.environ.get("MYSQL_DATABASE", "nutriguide_ai"),
    }


def get_seed_user_config() -> dict:
    return {
        "full_name": os.environ.get("SEED_USER_FULL_NAME", "NutriGuide Admin"),
        "username": os.environ.get("SEED_USER_USERNAME", "admin"),
        "email": os.environ.get("SEED_USER_EMAIL", "admin@nutriguide.local"),
        "password": os.environ.get("SEED_USER_PASSWORD", "admin1234"),
    }


@contextmanager
def get_connection(with_database: bool = True):
    config = get_db_config().copy()
    if not with_database:
        config.pop("database", None)
    connection = _connect(**config)
    try:
        yield connection
    finally:
        connection.close()


def init_database() -> None:
    config = get_db_config()

    server_config = config.copy()
    database_name = server_config.pop("database")
    connection = _connect(**server_config)
    cursor = connection.cursor()
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{database_name}`")
    cursor.close()
    connection.close()

    with get_connection() as connection:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                full_name VARCHAR(255) NOT NULL,
                username VARCHAR(100) NOT NULL UNIQUE,
                email VARCHAR(255) NOT NULL UNIQUE,
                password_hash VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.commit()
        cursor.close()


def seed_default_user() -> tuple[bool, str]:
    init_database()
    seed_user = get_seed_user_config()
    with get_connection() as connection:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT id FROM users WHERE username = %s OR email = %s",
            (seed_user["username"], seed_user["email"]),
        )
        existing = cursor.fetchone()
        if existing:
            cursor.close()
            return False, "Seed user already exists."
        cursor.execute(
            """
            INSERT INTO users (full_name, username, email, password_hash)
            VALUES (%s, %s, %s, %s)
            """,
            (
                seed_user["full_name"],
                seed_user["username"],
                seed_user["email"],
                generate_password_hash(seed_user["password"]),
            ),
        )
        connection.commit()
        cursor.close()
    return True, "Seed user created."


def create_user(full_name: str, username: str, email: str, password: str) -> tuple[bool, str]:
    init_database()
    password_hash = generate_password_hash(password)
    with get_connection() as connection:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT id FROM users WHERE username = %s OR email = %s", (username, email))
        existing = cursor.fetchone()
        if existing:
            cursor.close()
            return False, "Username or email already exists."
        cursor.execute(
            """
            INSERT INTO users (full_name, username, email, password_hash)
            VALUES (%s, %s, %s, %s)
            """,
            (full_name, username, email, password_hash),
        )
        connection.commit()
        cursor.close()
    return True, "Account created successfully."


def authenticate_user(username: str, email: str, password: str) -> dict | None:
    init_database()
    with get_connection() as connection:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT id, full_name, username, email, password_hash
            FROM users
            WHERE username = %s AND email = %s
            """,
            (username, email),
        )
        user = cursor.fetchone()
        cursor.close()
    if not user:
        return None
    if not check_password_hash(user["password_hash"], password):
        return None
    return user


def get_user_by_id(user_id: int) -> dict | None:
    init_database()
    with get_connection() as connection:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, full_name, username, email FROM users WHERE id = %s",
            (user_id,),
        )
        user = cursor.fetchone()
        cursor.close()
    return user
