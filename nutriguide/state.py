from __future__ import annotations

import json
import sqlite3
from copy import deepcopy
from datetime import date

from nutriguide.db import get_connection, init_db


USER_ID_KEY = "diet_ai_user_id"

BACKEND_CONTRACT = {
    "mode": "python-flask-sqlite",
    "suggestedBackend": "Flask + SQLite",
    "endpoints": {
        "profile": "/api/profile",
        "recommendations": "/api/recommendations",
        "mealLogs": "/api/meal-logs",
        "feedback": "/api/feedback",
        "foodCatalog": "/api/foods",
    },
}


def get_default_state() -> dict:
    return {
        "account": {
            "fullName": "",
            "username": "",
            "email": "",
        },
        "profile": {
            "birthday": "",
            "sex": "",
            "activityLevel": "",
            "weight": 0,
            "height": 0,
            "goal": "",
            "cuisine": "",
            "dietaryPreference": "",
            "allergies": [],
            "restrictions": [],
            "availableFoods": [],
            "dailyBudget": 0,
        },
        "meals": [],
        "feedback": [],
    }


def split_list(value: str | list | tuple | None) -> list[str]:
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return [str(item).strip() for item in value if str(item).strip()]
    return [item.strip() for item in str(value).split(",") if item.strip()]


def _encode_list(items: list[str]) -> str:
    return json.dumps(items)


def _decode_list(value: str | None) -> list[str]:
    if not value:
        return []
    try:
        data = json.loads(value)
    except json.JSONDecodeError:
        return split_list(value)
    return [str(item).strip() for item in data if str(item).strip()]


def _row_exists(connection, user_id: int) -> bool:
    return (
        connection.execute("SELECT 1 FROM users WHERE id = ?", (user_id,)).fetchone()
        is not None
    )


def _insert_state(connection, state: dict, password: str) -> int:
    account = state["account"]
    profile = state["profile"]
    cursor = connection.execute(
        """
        INSERT INTO users (full_name, username, email, password)
        VALUES (?, ?, ?, ?)
        """,
        (account["fullName"], account["username"], account["email"], password),
    )
    user_id = int(cursor.lastrowid)
    connection.execute(
        """
        INSERT INTO profiles (
            user_id, birthday, sex, activity_level, weight, height, goal, cuisine,
            dietary_preference, allergies, restrictions, available_foods, daily_budget
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            profile["birthday"],
            profile["sex"],
            profile["activityLevel"],
            float(profile["weight"]),
            float(profile["height"]),
            profile["goal"],
            profile["cuisine"],
            profile["dietaryPreference"],
            _encode_list(profile["allergies"]),
            _encode_list(profile["restrictions"]),
            _encode_list(profile["availableFoods"]),
            float(profile["dailyBudget"]),
        ),
    )
    for meal in state["meals"]:
        connection.execute(
            """
            INSERT INTO meal_logs (user_id, date, meal_name, meal_type, symptoms, notes)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                meal["date"],
                meal["mealName"],
                meal["mealType"],
                _encode_list(meal["symptoms"]),
                meal["notes"],
            ),
        )
    for item in state["feedback"]:
        connection.execute(
            """
            INSERT INTO feedback (user_id, date, rating, note)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, item["date"], int(item["rating"]), item["note"]),
        )
    return user_id


def _ensure_default_user(connection) -> int:
    existing = connection.execute(
        "SELECT id FROM users ORDER BY id ASC LIMIT 1"
    ).fetchone()
    if existing:
        return int(existing["id"])
    return _insert_state(connection, deepcopy(get_default_state()), "demo123")


def _load_state(connection, user_id: int) -> dict:
    state = deepcopy(get_default_state())
    user = connection.execute(
        "SELECT id, full_name, username, email FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    profile = connection.execute(
        """
        SELECT birthday, sex, activity_level, weight, height, goal, cuisine,
               dietary_preference, allergies, restrictions, available_foods, daily_budget
        FROM profiles
        WHERE user_id = ?
        """,
        (user_id,),
    ).fetchone()
    meals = connection.execute(
        """
        SELECT date, meal_name, meal_type, symptoms, notes
        FROM meal_logs
        WHERE user_id = ?
        ORDER BY date ASC, id ASC
        """,
        (user_id,),
    ).fetchall()
    feedback = connection.execute(
        """
        SELECT date, rating, note
        FROM feedback
        WHERE user_id = ?
        ORDER BY date ASC, id ASC
        """,
        (user_id,),
    ).fetchall()

    if user:
        state["account"] = {
            "fullName": user["full_name"],
            "username": user["username"],
            "email": user["email"],
        }
    if profile:
        state["profile"] = {
            "birthday": profile["birthday"],
            "sex": profile["sex"],
            "activityLevel": profile["activity_level"],
            "weight": float(profile["weight"]),
            "height": float(profile["height"]),
            "goal": profile["goal"],
            "cuisine": profile["cuisine"],
            "dietaryPreference": profile["dietary_preference"],
            "allergies": _decode_list(profile["allergies"]),
            "restrictions": _decode_list(profile["restrictions"]),
            "availableFoods": _decode_list(profile["available_foods"]),
            "dailyBudget": float(profile["daily_budget"]),
        }

    state["meals"] = [
        {
            "date": row["date"],
            "mealName": row["meal_name"],
            "mealType": row["meal_type"],
            "symptoms": _decode_list(row["symptoms"]),
            "notes": row["notes"],
        }
        for row in meals
    ]
    state["feedback"] = [
        {
            "date": row["date"],
            "rating": int(row["rating"]),
            "note": row["note"],
        }
        for row in feedback
    ]
    return state


def _persist_state(connection, user_id: int, state: dict) -> None:
    account = state["account"]
    profile = state["profile"]
    connection.execute(
        """
        UPDATE users
        SET full_name = ?, username = ?, email = ?
        WHERE id = ?
        """,
        (account["fullName"], account["username"], account["email"], user_id),
    )
    connection.execute(
        """
        INSERT INTO profiles (
            user_id, birthday, sex, activity_level, weight, height, goal, cuisine,
            dietary_preference, allergies, restrictions, available_foods, daily_budget
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(user_id) DO UPDATE SET
            birthday = excluded.birthday,
            sex = excluded.sex,
            activity_level = excluded.activity_level,
            weight = excluded.weight,
            height = excluded.height,
            goal = excluded.goal,
            cuisine = excluded.cuisine,
            dietary_preference = excluded.dietary_preference,
            allergies = excluded.allergies,
            restrictions = excluded.restrictions,
            available_foods = excluded.available_foods,
            daily_budget = excluded.daily_budget
        """,
        (
            user_id,
            profile["birthday"],
            profile["sex"],
            profile["activityLevel"],
            float(profile["weight"]),
            float(profile["height"]),
            profile["goal"],
            profile["cuisine"],
            profile["dietaryPreference"],
            _encode_list(profile["allergies"]),
            _encode_list(profile["restrictions"]),
            _encode_list(profile["availableFoods"]),
            float(profile["dailyBudget"]),
        ),
    )
    connection.execute("DELETE FROM meal_logs WHERE user_id = ?", (user_id,))
    for meal in state["meals"]:
        connection.execute(
            """
            INSERT INTO meal_logs (user_id, date, meal_name, meal_type, symptoms, notes)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                meal["date"],
                meal["mealName"],
                meal["mealType"],
                _encode_list(meal["symptoms"]),
                meal["notes"],
            ),
        )
    connection.execute("DELETE FROM feedback WHERE user_id = ?", (user_id,))
    for item in state["feedback"]:
        connection.execute(
            """
            INSERT INTO feedback (user_id, date, rating, note)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, item["date"], int(item["rating"]), item["note"]),
        )


def get_state(session_obj) -> dict:
    init_db()
    with get_connection() as connection:
        user_id = session_obj.get(USER_ID_KEY)
        if user_id and _row_exists(connection, int(user_id)):
            return _load_state(connection, int(user_id))
        seeded_user_id = _ensure_default_user(connection)
        session_obj[USER_ID_KEY] = seeded_user_id
        return _load_state(connection, seeded_user_id)


def save_state(session_obj, state: dict) -> None:
    init_db()
    with get_connection() as connection:
        user_id = session_obj.get(USER_ID_KEY)
        if not user_id or not _row_exists(connection, int(user_id)):
            user_id = _ensure_default_user(connection)
            session_obj[USER_ID_KEY] = user_id
        try:
            _persist_state(connection, int(user_id), state)
        except sqlite3.IntegrityError as exc:
            raise ValueError("Username or email already exists.") from exc


def update_profile(state: dict, form_data) -> None:
    state["account"]["fullName"] = str(form_data.get("fullName", state["account"]["fullName"]))
    state["account"]["username"] = str(form_data.get("username", state["account"]["username"]))
    state["account"]["email"] = str(form_data.get("email", state["account"]["email"]))
    state["profile"] = {
        "birthday": str(form_data.get("birthday", state["profile"]["birthday"])),
        "sex": str(form_data.get("sex", state["profile"]["sex"])),
        "activityLevel": str(form_data.get("activityLevel", state["profile"]["activityLevel"])),
        "weight": float(form_data.get("weight", state["profile"]["weight"])),
        "height": float(form_data.get("height", state["profile"]["height"])),
        "goal": str(form_data.get("goal", state["profile"]["goal"])),
        "cuisine": str(form_data.get("cuisine", state["profile"]["cuisine"])),
        "dietaryPreference": str(form_data.get("dietaryPreference", state["profile"]["dietaryPreference"])),
        "allergies": split_list(form_data.get("allergies", state["profile"]["allergies"])),
        "restrictions": split_list(form_data.get("restrictions", state["profile"]["restrictions"])),
        "availableFoods": split_list(form_data.get("availableFoods", state["profile"]["availableFoods"])),
        "dailyBudget": float(form_data.get("dailyBudget", state["profile"]["dailyBudget"])),
    }


def update_recommendation_filters(state: dict, form_data) -> None:
    state["profile"]["goal"] = str(form_data.get("goal", state["profile"]["goal"]))
    state["profile"]["cuisine"] = str(form_data.get("cuisine", state["profile"]["cuisine"]))
    state["profile"]["dietaryPreference"] = str(
        form_data.get("dietaryPreference", state["profile"]["dietaryPreference"])
    )
    state["profile"]["dailyBudget"] = float(form_data.get("dailyBudget", state["profile"]["dailyBudget"]))
    state["profile"]["availableFoods"] = split_list(form_data.get("availableFoods", state["profile"]["availableFoods"]))
    state["profile"]["allergies"] = split_list(form_data.get("allergies", state["profile"]["allergies"]))


def add_meal_log(state: dict, form_data) -> None:
    state["meals"].append(
        {
            "date": str(form_data.get("date")),
            "mealType": str(form_data.get("mealType")),
            "mealName": str(form_data.get("mealName")),
            "symptoms": split_list(form_data.get("symptoms")),
            "notes": str(form_data.get("notes", "")),
        }
    )


def add_feedback(state: dict, form_data) -> None:
    state["feedback"].append(
        {
            "date": date.today().isoformat(),
            "rating": int(form_data.get("rating", 0)),
            "note": str(form_data.get("note", "")),
        }
    )


def register_account(session_obj, form_data) -> dict:
    init_db()
    base_state = deepcopy(get_default_state())
    base_state["account"] = {
        "fullName": str(form_data.get("fullName", "")).strip(),
        "username": str(form_data.get("username", "")).strip(),
        "email": str(form_data.get("email", "")).strip(),
    }
    password = str(form_data.get("password", "")).strip()
    if not password:
        raise ValueError("Password is required.")
    with get_connection() as connection:
        try:
            user_id = _insert_state(connection, base_state, password)
        except sqlite3.IntegrityError as exc:
            raise ValueError("Username or email already exists.") from exc
        session_obj[USER_ID_KEY] = user_id
        return _load_state(connection, user_id)


def authenticate_account(session_obj, username: str, email: str, password: str) -> dict | None:
    init_db()
    with get_connection() as connection:
        user = connection.execute(
            """
            SELECT id
            FROM users
            WHERE username = ? AND email = ? AND password = ?
            """,
            (username.strip(), email.strip(), password),
        ).fetchone()
        if not user:
            return None
        user_id = int(user["id"])
        session_obj[USER_ID_KEY] = user_id
        return _load_state(connection, user_id)
