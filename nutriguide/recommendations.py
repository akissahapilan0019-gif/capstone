from __future__ import annotations

from datetime import date, datetime

from nutriguide.data import FOOD_DATABASE


GOAL_RULES = {
    "Weight Loss": {"calorieDelta": -320, "proteinBoost": 6, "carbPenalty": 8},
    "Maintenance": {"calorieDelta": 0, "proteinBoost": 3, "carbPenalty": 0},
    "Muscle Gain": {"calorieDelta": 260, "proteinBoost": 12, "carbPenalty": -3},
    "Manage Blood Sugar": {"calorieDelta": -120, "proteinBoost": 8, "carbPenalty": 10},
}

ACTIVITY_FACTORS = {
    "Sedentary": 1.2,
    "Light": 1.375,
    "Moderate": 1.55,
    "Active": 1.725,
}

SENSITIVE_INGREDIENT_MAP = {
    "Bloating": ["bread", "milk", "cheese", "beans", "monggo"],
    "Headache": ["peanut", "cheese", "mayonnaise"],
    "Acid Reflux": ["vinegar", "arnibal", "cheese"],
    "Low Energy": ["arnibal"],
    "Stomach Discomfort": ["milk", "peanut", "mayonnaise"],
}


def calculate_age(birthday: str) -> int:
    if not birthday:
        return 0
    birth = datetime.strptime(birthday, "%Y-%m-%d").date()
    today = date.today()
    age = today.year - birth.year
    if (today.month, today.day) < (birth.month, birth.day):
        age -= 1
    return age


def calculate_metrics(profile: dict) -> dict:
    weight = float(profile.get("weight") or 0)
    height = float(profile.get("height") or 0)
    age = calculate_age(str(profile.get("birthday") or ""))
    bmi = weight / ((height / 100) ** 2) if height else 0
    sex_offset = 5 if profile.get("sex") == "Male" else -161
    bmr = (10 * weight) + (6.25 * height) - (5 * age) + sex_offset
    tdee = bmr * ACTIVITY_FACTORS.get(profile.get("activityLevel"), 1.2)
    goal_rule = GOAL_RULES.get(profile.get("goal"), GOAL_RULES["Maintenance"])
    calorie_target = max(1200, round(tdee + goal_rule["calorieDelta"]))

    bmi_label = "Underweight"
    if 18.5 <= bmi < 25:
        bmi_label = "Normal"
    elif 25 <= bmi < 30:
        bmi_label = "Overweight"
    elif bmi >= 30:
        bmi_label = "Obese"

    return {
        "age": age,
        "bmi": f"{bmi:.1f}" if bmi else "0.0",
        "bmiLabel": bmi_label,
        "bmr": round(bmr or 0),
        "tdee": round(tdee or 0),
        "calorieTarget": calorie_target,
    }


def get_symptom_patterns(state: dict) -> list[dict]:
    counts: dict[str, dict] = {}

    for entry in state["meals"]:
        for symptom in entry["symptoms"]:
            bucket = counts.setdefault(
                symptom,
                {"symptom": symptom, "count": 0, "meals": set(), "ingredients": set()},
            )
            bucket["count"] += 1
            bucket["meals"].add(entry["mealName"])
            meal = next((candidate for candidate in FOOD_DATABASE if candidate["name"] == entry["mealName"]), None)
            if meal:
                for ingredient in meal["ingredients"]:
                    bucket["ingredients"].add(ingredient)

    patterns = []
    for item in counts.values():
        patterns.append(
            {
                "symptom": item["symptom"],
                "count": item["count"],
                "meals": sorted(item["meals"]),
                "ingredients": sorted(item["ingredients"]),
                "insight": (
                    f"Recurring after {item['count']} logs; check overlapping ingredients and portion sizes."
                    if item["count"] > 1
                    else "Monitor for repeat occurrence before escalating."
                ),
            }
        )
    return sorted(patterns, key=lambda pattern: pattern["count"], reverse=True)


def get_suspicious_ingredients(patterns: list[dict]) -> list[str]:
    ingredients: set[str] = set()
    for pattern in patterns:
        ingredients.update(pattern["ingredients"])
        ingredients.update(SENSITIVE_INGREDIENT_MAP.get(pattern["symptom"], []))
    return sorted(ingredients)


def score_meal(meal: dict, state: dict, metrics: dict, suspicious_ingredients: list[str]) -> int:
    profile = state["profile"]
    goal_rule = GOAL_RULES.get(profile.get("goal"), GOAL_RULES["Maintenance"])
    score = 0.0

    score += meal["protein"] + goal_rule["proteinBoost"]
    score -= max(0, meal["carbs"] - 35) + goal_rule["carbPenalty"]
    score -= abs(meal["calories"] - round(metrics["calorieTarget"] / 4)) / 10
    score += 10 if "budget" in meal["tags"] else 0
    score += 8 if "high-fiber" in meal["tags"] else 0
    score += 5 if "low-sodium" in meal["tags"] else 0
    score += 12 if profile.get("cuisine") in meal["cuisines"] else 0

    if profile.get("dietaryPreference") == "Vegetarian":
        score += 16 if "vegetarian" in meal["tags"] else -24
    if profile.get("dietaryPreference") == "High Protein":
        score += 12 if meal["protein"] >= 20 else -4

    score -= 14 if meal["price"] > round(float(profile.get("dailyBudget") or 0) / 3) else 4

    allergy_hit = any(
        allergy.lower() in ingredient.lower()
        for ingredient in meal["ingredients"]
        for allergy in profile.get("allergies", [])
    )
    if allergy_hit:
        score -= 80

    available_match_count = sum(
        1
        for ingredient in meal["ingredients"]
        if any(food.lower() == ingredient.lower() for food in profile.get("availableFoods", []))
    )
    score += available_match_count * 7

    if "Low Sodium" in profile.get("restrictions", []):
        score -= 12 if meal["sodium"] > 350 else 6

    if "Low Sugar" in profile.get("restrictions", []):
        score -= 18 if "arnibal" in meal["ingredients"] else 0

    suspicious_match_count = sum(1 for ingredient in meal["ingredients"] if ingredient in suspicious_ingredients)
    score -= suspicious_match_count * 10

    return round(score)


def get_recommendations(state: dict) -> dict:
    metrics = calculate_metrics(state["profile"])
    patterns = get_symptom_patterns(state)
    suspicious_ingredients = get_suspicious_ingredients(patterns)

    ranked = []
    for meal in FOOD_DATABASE:
        item = meal.copy()
        item["score"] = score_meal(item, state, metrics, suspicious_ingredients)
        if item["score"] > -30:
            ranked.append(item)
    ranked.sort(key=lambda meal: meal["score"], reverse=True)

    selections = {
        "Breakfast": next((meal for meal in ranked if meal["mealType"] == "Breakfast"), None),
        "Lunch": next((meal for meal in ranked if meal["mealType"] == "Lunch"), None),
        "Dinner": next((meal for meal in ranked if meal["mealType"] == "Dinner"), None),
        "Snack": next((meal for meal in ranked if meal["mealType"] == "Snack"), None),
    }

    reasoning = [
        f"Rule-based health metrics set the calorie target at {metrics['calorieTarget']} kcal/day from BMI, BMR, and TDEE.",
        f"Hybrid ranking prioritizes {state['profile']['goal'].lower()}, {state['profile']['cuisine'].lower()} meals, and {state['profile']['dietaryPreference'].lower()} preferences.",
        f"Context-aware matching checks {len(state['profile']['availableFoods'])} available ingredients and a daily budget of PHP {state['profile']['dailyBudget']}.",
    ]
    if state["profile"]["allergies"]:
        reasoning.append(f"Allergy screening excludes ingredients related to {', '.join(state['profile']['allergies'])}.")
    if patterns:
        reasoning.append(f"Symptom feedback currently flags {patterns[0]['symptom'].lower()} as the strongest recurring pattern.")

    feedback_average = (
        f"{sum(item['rating'] for item in state['feedback']) / len(state['feedback']):.1f}"
        if state["feedback"]
        else "0.0"
    )

    return {
        "metrics": metrics,
        "patterns": patterns,
        "ranked": ranked,
        "selections": selections,
        "reasoning": reasoning,
        "feedbackAverage": feedback_average,
        "suspiciousIngredients": suspicious_ingredients,
    }
