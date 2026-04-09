from __future__ import annotations

from copy import deepcopy
from datetime import date


STORAGE_KEY = "diet_ai_state_v2"

BACKEND_CONTRACT = {
    "mode": "python-flask",
    "suggestedBackend": "Flask",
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
            "fullName": "Jaylynne Libodlibod",
            "username": "jaylynne",
            "email": "jaylynne@example.com",
        },
        "profile": {
            "birthday": "2002-07-16",
            "sex": "Female",
            "activityLevel": "Moderate",
            "weight": 62,
            "height": 160,
            "goal": "Weight Loss",
            "cuisine": "Filipino",
            "dietaryPreference": "Balanced",
            "allergies": ["Peanut"],
            "restrictions": ["Low Sodium"],
            "availableFoods": ["oats", "banana", "egg", "rice", "monggo", "malunggay", "fish", "camote"],
            "dailyBudget": 220,
        },
        "meals": [
            {
                "date": "2026-03-28",
                "mealName": "Chicken Tinola Bowl",
                "mealType": "Lunch",
                "symptoms": ["Bloating"],
                "notes": "Felt heavy after lunch.",
            },
            {
                "date": "2026-03-29",
                "mealName": "Peanut Butter Apple Toast",
                "mealType": "Snack",
                "symptoms": ["Headache"],
                "notes": "Possible peanut sensitivity.",
            },
        ],
        "feedback": [
            {
                "date": "2026-03-29",
                "rating": 4,
                "note": "Breakfast suggestions are easy to prepare.",
            },
            {
                "date": "2026-03-30",
                "rating": 5,
                "note": "Household measurements make the plan practical.",
            },
        ],
    }


def split_list(value: str | list | tuple | None) -> list[str]:
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return [str(item).strip() for item in value if str(item).strip()]
    return [item.strip() for item in str(value).split(",") if item.strip()]


def get_state(session_obj) -> dict:
    saved = session_obj.get(STORAGE_KEY)
    state = deepcopy(get_default_state())
    if not saved:
        return state
    state.update(saved)
    state["account"] = {**get_default_state()["account"], **saved.get("account", {})}
    state["profile"] = {**get_default_state()["profile"], **saved.get("profile", {})}
    state["meals"] = saved.get("meals", state["meals"])
    state["feedback"] = saved.get("feedback", state["feedback"])
    return state


def save_state(session_obj, state: dict) -> None:
    session_obj[STORAGE_KEY] = state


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


def update_signup(state: dict, form_data) -> None:
    state["account"]["fullName"] = str(form_data.get("fullName", state["account"]["fullName"]))
    state["account"]["username"] = str(form_data.get("username", state["account"]["username"]))
    state["account"]["email"] = str(form_data.get("email", state["account"]["email"]))
