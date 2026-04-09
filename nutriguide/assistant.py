from __future__ import annotations

import json
import os
from urllib import error, request


OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_MODEL = os.environ.get("OPENROUTER_MODEL", "openrouter/free")


def build_assistant_messages(state: dict, recommendation: dict, question: str, history: list[dict] | None = None) -> list[dict]:
    history = history or []
    profile = state["profile"]
    selected_meals = [
        f"{meal_type}: {meal['name']} ({meal['calories']} kcal)"
        for meal_type, meal in recommendation["selections"].items()
        if meal
    ]
    patterns = recommendation.get("patterns", [])
    symptom_summary = (
        ", ".join(f"{item['symptom']} x{item['count']}" for item in patterns[:3])
        if patterns
        else "No recurring symptom patterns logged yet."
    )
    system_prompt = (
        "You are NutriGuide AI, a practical nutrition assistant inside a dietary tracking system. "
        "Answer clearly and briefly. Help with meal recommendations, food swaps, calorie-aware guidance, "
        "and symptom-related meal questions. Do not diagnose medical conditions. If a problem sounds severe, "
        "tell the user to consult a licensed clinician. Use the user's context below.\n\n"
        f"Goal: {profile['goal']}\n"
        f"Cuisine: {profile['cuisine']}\n"
        f"Dietary preference: {profile['dietaryPreference']}\n"
        f"Allergies: {', '.join(profile['allergies']) or 'None'}\n"
        f"Restrictions: {', '.join(profile['restrictions']) or 'None'}\n"
        f"Available foods: {', '.join(profile['availableFoods'])}\n"
        f"Daily budget: PHP {profile['dailyBudget']}\n"
        f"Recommended meals: {'; '.join(selected_meals) or 'No meals selected.'}\n"
        f"Symptom patterns: {symptom_summary}\n"
    )
    messages = [{"role": "system", "content": system_prompt}]
    messages.extend(history[-8:])
    messages.append({"role": "user", "content": question})
    return messages


def ask_openrouter(messages: list[dict], user_id: str = "nutriguide-user") -> dict:
    api_key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        return {
            "ok": False,
            "answer": "",
            "error": "Missing OPENROUTER_API_KEY. Add your OpenRouter API key to enable AI chat.",
        }

    payload = {
        "model": DEFAULT_MODEL,
        "messages": messages,
        "temperature": 0.5,
        "max_tokens": 500,
        "user": user_id,
    }
    body = json.dumps(payload).encode("utf-8")
    req = request.Request(
        OPENROUTER_URL,
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": os.environ.get("APP_BASE_URL", "http://127.0.0.1:5000"),
            "X-Title": "NutriGuide AI",
        },
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=45) as response:
            data = json.loads(response.read().decode("utf-8"))
    except error.HTTPError as exc:
        details = exc.read().decode("utf-8", errors="ignore")
        return {"ok": False, "answer": "", "error": f"OpenRouter error {exc.code}: {details or exc.reason}"}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "answer": "", "error": f"AI request failed: {exc}"}

    answer = (
        data.get("choices", [{}])[0]
        .get("message", {})
        .get("content", "")
        .strip()
    )
    if not answer:
        return {"ok": False, "answer": "", "error": "The AI service returned an empty response."}
    return {
        "ok": True,
        "answer": answer,
        "model": data.get("model", DEFAULT_MODEL),
        "usage": data.get("usage", {}),
    }


def generate_local_assistant_reply(state: dict, recommendation: dict, question: str) -> str:
    question_lower = question.lower()
    profile = state["profile"]
    selections = recommendation.get("selections", {})
    ranked = recommendation.get("ranked", [])
    allergies = [item.lower() for item in profile.get("allergies", [])]
    suspicious = [item.lower() for item in recommendation.get("suspiciousIngredients", [])]

    def meal_line(meal: dict | None) -> str:
        if not meal:
            return "No matching meal is available right now."
        return (
            f"{meal['name']} is a good fit. It has about {meal['calories']} kcal, "
            f"{meal['protein']}g protein, and uses {meal['household']}."
        )

    def safe_ranked(meal_type: str | None = None) -> list[dict]:
        items = ranked
        if meal_type:
            items = [meal for meal in items if meal["mealType"].lower() == meal_type.lower()]
        return [
            meal
            for meal in items
            if not any(allergy in ingredient.lower() for allergy in allergies for ingredient in meal["ingredients"])
        ]

    if any(word in question_lower for word in ["snack", "merienda"]):
        snack = next((meal for meal in safe_ranked("Snack") if meal["calories"] <= 260), selections.get("Snack"))
        reply = [
            meal_line(snack),
            f"This matches your {profile['goal'].lower()} goal and avoids your listed allergies when possible.",
        ]
        if snack:
            reply.append(f"Why it helps: ingredients are {', '.join(snack['ingredients'])}.")
        return " ".join(reply)

    if any(word in question_lower for word in ["cheap", "budget", "cheaper", "affordable"]):
        budget_meal = next((meal for meal in safe_ranked() if meal.get("price", 999) <= max(40, profile["dailyBudget"] / 3)), None)
        if budget_meal:
            return (
                f"A budget-friendly option is {budget_meal['name']}. It costs about PHP {budget_meal.get('price', 'N/A')}, "
                f"fits your plan at {budget_meal['calories']} kcal, and uses {budget_meal['household']}."
            )

    if any(word in question_lower for word in ["bloat", "bloated", "headache", "reflux", "problem", "hurt", "discomfort", "symptom"]):
        safer_meal = next(
            (
                meal for meal in safe_ranked()
                if not any(ingredient.lower() in suspicious for ingredient in meal["ingredients"])
            ),
            selections.get("Dinner") or selections.get("Lunch"),
        )
        response = [
            "Based on your symptom history, try choosing a simpler meal with fewer flagged ingredients.",
            meal_line(safer_meal),
        ]
        if suspicious:
            response.append(f"Ingredients currently worth limiting: {', '.join(suspicious[:6])}.")
        response.append("If symptoms are severe or keep repeating, check with a licensed clinician.")
        return " ".join(response)

    if any(word in question_lower for word in ["recommend", "meal", "eat", "lunch", "dinner", "breakfast"]):
        target_type = None
        for option in ["breakfast", "lunch", "dinner", "snack"]:
            if option in question_lower:
                target_type = option.capitalize()
                break
        meal = selections.get(target_type) if target_type else next((item for item in selections.values() if item), None)
        response = [meal_line(meal)]
        if meal:
            response.append(
                f"It suits your {profile['dietaryPreference'].lower()} preference, {profile['cuisine']} cuisine focus, "
                f"and daily budget of PHP {profile['dailyBudget']}."
            )
        return " ".join(response)

    return (
        f"For your current goal of {profile['goal']}, focus on meals that stay near your calorie target and avoid "
        f"your listed allergies: {', '.join(profile['allergies']) or 'none'}. "
        f"Your current recommended meals are: "
        + "; ".join(
            f"{meal_type}: {meal['name']}" for meal_type, meal in selections.items() if meal
        )
        + ". Ask me about a specific meal, symptom, snack, or budget concern and I can be more precise."
    )
