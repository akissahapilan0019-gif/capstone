from __future__ import annotations

import os
from datetime import date
from pathlib import Path

from flask import Flask, flash, jsonify, redirect, render_template, request, send_from_directory, session, url_for

from nutriguide.assistant import ask_openrouter, build_assistant_messages, generate_local_assistant_reply
from nutriguide.data import FOOD_DATABASE
from nutriguide.db import DatabaseConfigError, authenticate_user, create_user, get_user_by_id, init_database, seed_default_user
from nutriguide.manuscript import MANUSCRIPT
from nutriguide.recommendations import calculate_metrics, get_recommendations, get_symptom_patterns
from nutriguide.state import (
    BACKEND_CONTRACT,
    add_custom_food,
    add_feedback,
    add_meal_log,
    get_state,
    save_state,
    update_profile,
    update_recommendation_filters,
    update_signup,
)


BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "src" / "assets"
VENDOR_DIR = BASE_DIR / "node_modules"

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "nutriguide-dev-secret")

AUTH_SESSION_KEY = "nutriguide_authenticated"
AUTH_USER_ID_KEY = "nutriguide_user_id"


def get_food_catalog(state: dict) -> list[dict]:
    return [*FOOD_DATABASE, *state.get("customFoods", [])]


def find_food_by_name(state: dict, meal_name: str) -> dict | None:
    return next((item for item in get_food_catalog(state) if item["name"] == meal_name), None)


def enrich_meal_entry(state: dict, entry: dict) -> dict:
    meal = find_food_by_name(state, entry.get("mealName", ""))
    portion = float(entry.get("portion", 1) or 1)
    base = {
        "household": "",
        "calories": 0,
        "protein": 0,
        "carbs": 0,
        "fat": 0,
        "source": "manual",
    }
    if meal:
        base.update(
            {
                "household": meal.get("household", ""),
                "calories": round(float(meal.get("calories", 0) or 0) * portion),
                "protein": round(float(meal.get("protein", 0) or 0) * portion, 1),
                "carbs": round(float(meal.get("carbs", 0) or 0) * portion, 1),
                "fat": round(float(meal.get("fat", 0) or 0) * portion, 1),
                "source": meal.get("source", "catalog"),
            }
        )
    return {**base, **entry, "portion": portion}


def get_effective_meal_selection(state: dict, recommendation: dict, meal_type: str) -> dict | None:
    override_name = state.get("planOverrides", {}).get(meal_type)
    if override_name:
        overridden = next(
            (meal for meal in recommendation["ranked"] if meal["mealType"] == meal_type and meal["name"] == override_name),
            None,
        )
        if overridden:
            return overridden
    return recommendation["selections"].get(meal_type)


def build_dashboard_snapshot(state: dict, metrics: dict, recommendation: dict) -> dict:
    today = date.today().isoformat()
    todays_logs = [enrich_meal_entry(state, entry) for entry in state["meals"] if entry.get("date") == today]
    calorie_consumed = sum(int(entry.get("calories", 0) or 0) for entry in todays_logs)
    target = int(metrics["calorieTarget"] or 0)
    progress = round((calorie_consumed / target) * 100) if target else 0
    activity_label = state["profile"].get("activityLevel", "Moderate")
    activity_summary = {
        "Sedentary": "Low activity baseline. Daily target stays conservative unless intake quality improves.",
        "Light": "Light movement pattern. Meal timing and snack quality matter more than volume.",
        "Moderate": "Moderate activity supports a balanced spread across main meals and one snack.",
        "Active": "Higher activity allows stronger fueling around lunch and dinner for recovery.",
    }.get(activity_label, "Activity summary unavailable.")
    meal_slots = ["Breakfast", "Lunch", "Dinner", "Snack"]
    meal_completion = [
        {
            "mealType": meal_type,
            "logged": next((entry for entry in reversed(todays_logs) if entry.get("mealType") == meal_type), None),
            "planned": get_effective_meal_selection(state, recommendation, meal_type),
        }
        for meal_type in meal_slots
    ]
    return {
        "today": today,
        "todaysLogs": todays_logs,
        "calorieConsumed": calorie_consumed,
        "calorieRemaining": max(target - calorie_consumed, 0),
        "progressPercent": min(progress, 100),
        "activitySummary": activity_summary,
        "mealCompletion": meal_completion,
    }


def build_diet_plan(state: dict, recommendation: dict) -> dict:
    meal_slots = ["Breakfast", "Lunch", "Dinner", "Snack"]
    plan_cards = []
    for meal_type in meal_slots:
        ranked_options = [meal for meal in recommendation["ranked"] if meal["mealType"] == meal_type][:4]
        selected = get_effective_meal_selection(state, recommendation, meal_type)
        alternatives = [meal for meal in ranked_options if selected and meal["name"] != selected["name"]]
        if selected:
            plan_cards.append(
                {
                    "mealType": meal_type,
                    "selected": selected,
                    "alternatives": alternatives,
                    "recipe": f"Prepare {selected['name']} using {selected['household']}. Focus on portion control and the listed ingredients: {', '.join(selected['ingredients'])}.",
                }
            )
    totals = {
        "calories": sum(item["selected"]["calories"] for item in plan_cards),
        "protein": sum(item["selected"]["protein"] for item in plan_cards),
        "carbs": sum(item["selected"]["carbs"] for item in plan_cards),
        "fat": sum(item["selected"]["fat"] for item in plan_cards),
    }
    return {"cards": plan_cards, "totals": totals}


def build_log_food_context(state: dict) -> dict:
    food_catalog = get_food_catalog(state)
    food_history = [enrich_meal_entry(state, entry) for entry in reversed(state["meals"][-8:])]
    return {
        "foodCatalog": food_catalog,
        "foodHistory": food_history,
    }


def template_context(page_name: str) -> dict:
    state = get_state(session)
    sync_account_from_database(state)
    recommendation = get_recommendations(state)
    metrics = calculate_metrics(state["profile"])
    page_meta = {
        "dashboard": {"label": "Dashboard", "subtitle": "Overview of your nutrition status and daily progress."},
        "profile": {"label": "Profile Intake", "subtitle": "Health details, preferences, and calorie targets."},
        "recommendations": {"label": "Diet Plan", "subtitle": "Daily meals, swaps, and recommendation controls."},
        "reports": {"label": "Log Food", "subtitle": "Track meals, portions, symptoms, and feedback."},
        "assistant": {"label": "AI Assistant", "subtitle": "Ask questions, report meal issues, or request food guidance."},
        "docs": {"label": "Architecture", "subtitle": "System map, endpoints, and design references."},
        "signin": {"label": "Login", "subtitle": "Access your NutriGuide workspace."},
        "signup": {"label": "Register", "subtitle": "Create your NutriGuide account."},
    }.get(page_name, {"label": "NutriGuide AI", "subtitle": "Nutrition system workspace."})
    return {
        "page_name": page_name,
        "page_meta": page_meta,
        "state": state,
        "metrics": metrics,
        "recommendation": recommendation,
        "patterns": get_symptom_patterns(state),
        "backend_contract": BACKEND_CONTRACT,
        "food_database": FOOD_DATABASE,
        "food_catalog": get_food_catalog(state),
        "manuscript": MANUSCRIPT,
        "today": date.today().isoformat(),
        "dashboard_snapshot": build_dashboard_snapshot(state, metrics, recommendation),
        "diet_plan": build_diet_plan(state, recommendation),
        "log_food": build_log_food_context(state),
        "is_authenticated": bool(session.get(AUTH_SESSION_KEY)),
    }


def is_authenticated() -> bool:
    return bool(session.get(AUTH_SESSION_KEY))


def sync_account_from_database(state: dict) -> None:
    user_id = session.get(AUTH_USER_ID_KEY)
    if not user_id:
        return
    try:
        user = get_user_by_id(int(user_id))
    except (DatabaseConfigError, ValueError):
        return
    if not user:
        return
    state["account"]["fullName"] = user["full_name"]
    state["account"]["username"] = user["username"]
    state["account"]["email"] = user["email"]
    save_state(session, state)


def bootstrap_auth_storage() -> None:
    try:
        init_database()
        if os.environ.get("SEED_DEFAULT_USER", "1") == "1":
            seed_default_user()
    except DatabaseConfigError:
        pass


bootstrap_auth_storage()


@app.before_request
def require_login():
    public_endpoints = {
        "signin",
        "signup",
        "asset",
        "vendor_asset",
        "static",
    }
    if request.endpoint in public_endpoints:
        return None
    if request.endpoint is None:
        return None
    if is_authenticated():
        return None
    return redirect(url_for("signin"))


@app.route("/")
def dashboard():
    return render_template("dashboard.html", **template_context("dashboard"))


@app.route("/profile", methods=["GET", "POST"])
def profile():
    state = get_state(session)
    if request.method == "POST":
        update_profile(state, request.form)
        save_state(session, state)
        flash("Profile saved. Recommendation engine refreshed.", "success")
        return redirect(url_for("profile"))
    return render_template("profile.html", **template_context("profile"))


@app.route("/recommendations", methods=["GET", "POST"])
def recommendations():
    state = get_state(session)
    if request.method == "POST":
        update_recommendation_filters(state, request.form)
        save_state(session, state)
        flash("Recommendation filters updated.", "success")
        return redirect(url_for("recommendations"))
    return render_template("recommendations.html", **template_context("recommendations"))


@app.route("/diet-plan", methods=["GET", "POST"])
def diet_plan():
    return recommendations()


@app.post("/diet-plan/swap/<meal_type>")
def swap_meal(meal_type: str):
    state = get_state(session)
    recommendation = get_recommendations(state)
    alternatives = [meal for meal in recommendation["ranked"] if meal["mealType"] == meal_type]
    if len(alternatives) > 1:
        current = get_effective_meal_selection(state, recommendation, meal_type)
        current_index = next((index for index, meal in enumerate(alternatives) if current and meal["name"] == current["name"]), -1)
        replacement = alternatives[(current_index + 1) % len(alternatives)]
        if replacement:
            state.setdefault("planOverrides", {})[meal_type] = replacement["name"]
            save_state(session, state)
            flash(f"{meal_type} swapped. Recommendation engine refreshed around {replacement['name']}.", "success")
    return redirect(url_for("diet_plan"))


@app.post("/diet-plan/log-selected")
def log_selected_meal():
    state = get_state(session)
    meal_name = str(request.form.get("mealName", ""))
    selected = find_food_by_name(state, meal_name)
    payload = request.form.to_dict()
    if selected:
        payload.update(
            {
                "household": selected.get("household", ""),
                "calories": selected.get("calories", 0),
                "protein": selected.get("protein", 0),
                "carbs": selected.get("carbs", 0),
                "fat": selected.get("fat", 0),
                "source": selected.get("source", "recommendation"),
            }
        )
    add_meal_log(state, payload)
    save_state(session, state)
    flash(f"{meal_name} logged to your food history.", "success")
    return redirect(url_for("log_food"))


@app.post("/reports/meal-log")
def meal_log():
    state = get_state(session)
    payload = request.form.to_dict()
    selected = find_food_by_name(state, payload.get("mealName", ""))
    if selected:
        payload.update(
            {
                "household": selected.get("household", ""),
                "calories": selected.get("calories", 0),
                "protein": selected.get("protein", 0),
                "carbs": selected.get("carbs", 0),
                "fat": selected.get("fat", 0),
                "source": selected.get("source", "catalog"),
            }
        )
    add_meal_log(state, payload)
    save_state(session, state)
    flash("Meal log saved.", "success")
    return redirect(url_for("log_food"))


@app.post("/reports/feedback")
def feedback():
    state = get_state(session)
    add_feedback(state, request.form)
    save_state(session, state)
    flash("Feedback stored.", "success")
    return redirect(url_for("reports"))


@app.route("/reports")
def reports():
    return render_template("reports.html", **template_context("reports"))


@app.route("/log-food", methods=["GET", "POST"])
def log_food():
    state = get_state(session)
    if request.method == "POST":
        if request.form.get("formType") == "custom-food":
            add_custom_food(state, request.form)
            save_state(session, state)
            flash("Custom food added to the log catalog.", "success")
        else:
            payload = request.form.to_dict()
            selected = find_food_by_name(state, payload.get("mealName", ""))
            if selected:
                payload.update(
                    {
                        "household": selected.get("household", ""),
                        "calories": selected.get("calories", 0),
                        "protein": selected.get("protein", 0),
                        "carbs": selected.get("carbs", 0),
                        "fat": selected.get("fat", 0),
                        "source": selected.get("source", "catalog"),
                    }
                )
            add_meal_log(state, payload)
            if payload.get("rating"):
                add_feedback(state, payload)
            save_state(session, state)
            flash("Food log saved and linked to your feedback history.", "success")
        return redirect(url_for("log_food"))
    return render_template("reports.html", **template_context("reports"))


@app.route("/docs")
def docs():
    return render_template("docs.html", **template_context("docs"))


@app.route("/assistant", methods=["GET", "POST"])
def assistant():
    state = get_state(session)
    sync_account_from_database(state)
    recommendation = get_recommendations(state)
    if request.method == "POST":
        question = str(request.form.get("question", "")).strip()
        if question:
            messages = build_assistant_messages(state, recommendation, question, state.get("aiHistory", []))
            result = ask_openrouter(messages, str(session.get(AUTH_USER_ID_KEY, "nutriguide-user")))
            state.setdefault("aiHistory", []).append({"role": "user", "content": question})
            if result["ok"]:
                state["aiHistory"].append({"role": "assistant", "content": result["answer"]})
                flash("AI response generated.", "success")
            else:
                fallback_answer = generate_local_assistant_reply(state, recommendation, question)
                state["aiHistory"].append(
                    {
                        "role": "assistant",
                        "content": fallback_answer,
                    }
                )
                flash("Live AI is unavailable, so the built-in nutrition assistant answered instead.", "secondary")
            state["aiHistory"] = state["aiHistory"][-12:]
            save_state(session, state)
        return redirect(url_for("assistant"))
    return render_template("assistant.html", **template_context("assistant"))


@app.post("/assistant/clear")
def clear_assistant():
    state = get_state(session)
    state["aiHistory"] = []
    save_state(session, state)
    flash("AI conversation cleared.", "success")
    return redirect(url_for("assistant"))


@app.route("/signup", methods=["GET", "POST"])
@app.route("/register", methods=["GET", "POST"])
def signup():
    if is_authenticated():
        return redirect(url_for("dashboard"))
    state = get_state(session)
    if request.method == "POST":
        full_name = str(request.form.get("fullName", "")).strip()
        username = str(request.form.get("username", "")).strip()
        email = str(request.form.get("email", "")).strip().lower()
        password = str(request.form.get("password", ""))
        try:
            created, message = create_user(full_name, username, email, password)
        except DatabaseConfigError as exc:
            flash(str(exc), "secondary")
            return render_template("signup.html", **template_context("signup"))
        if created:
            update_signup(
                state,
                {"fullName": full_name, "username": username, "email": email},
            )
            save_state(session, state)
            flash("Account created. Please log in to continue to the dashboard.", "success")
            return redirect(url_for("signin"))
        flash(message, "secondary")
    return render_template("signup.html", **template_context("signup"))


@app.route("/signin", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def signin():
    if is_authenticated():
        return redirect(url_for("dashboard"))
    state = get_state(session)
    note = None
    if request.method == "POST":
        username = str(request.form.get("username", "")).strip()
        email = str(request.form.get("email", "")).strip().lower()
        password = str(request.form.get("password", ""))
        try:
            user = authenticate_user(username, email, password)
        except DatabaseConfigError as exc:
            flash(str(exc), "secondary")
            return render_template("signin.html", note=note, **template_context("signin"))
        if user:
            session[AUTH_SESSION_KEY] = True
            session[AUTH_USER_ID_KEY] = user["id"]
            state["account"]["fullName"] = user["full_name"]
            state["account"]["username"] = user["username"]
            state["account"]["email"] = user["email"]
            save_state(session, state)
            note = f"Welcome back, {state['account']['fullName']}."
            flash("Login successful.", "success")
            return redirect(url_for("dashboard"))
        flash("Login details do not match the saved account.", "secondary")
    return render_template("signin.html", note=note, **template_context("signin"))


@app.post("/logout")
def logout():
    session.pop(AUTH_SESSION_KEY, None)
    session.pop(AUTH_USER_ID_KEY, None)
    flash("You have been logged out.", "success")
    return redirect(url_for("signin"))


@app.get("/api/profile")
def api_profile_get():
    state = get_state(session)
    return jsonify(state["profile"])


@app.post("/api/profile")
def api_profile_post():
    state = get_state(session)
    payload = request.get_json(silent=True) or request.form
    update_profile(state, payload)
    save_state(session, state)
    return jsonify({"status": "ok", "profile": state["profile"]})


@app.get("/api/recommendations")
def api_recommendations():
    return jsonify(get_recommendations(get_state(session)))


@app.get("/api/meal-logs")
def api_meal_logs_get():
    return jsonify(get_state(session)["meals"])


@app.post("/api/meal-logs")
def api_meal_logs_post():
    state = get_state(session)
    payload = request.get_json(silent=True) or request.form
    add_meal_log(state, payload)
    save_state(session, state)
    return jsonify({"status": "ok", "meals": state["meals"]})


@app.get("/api/feedback")
def api_feedback_get():
    return jsonify(get_state(session)["feedback"])


@app.post("/api/feedback")
def api_feedback_post():
    state = get_state(session)
    payload = request.get_json(silent=True) or request.form
    add_feedback(state, payload)
    save_state(session, state)
    return jsonify({"status": "ok", "feedback": state["feedback"]})


@app.get("/api/foods")
def api_foods():
    return jsonify(get_food_catalog(get_state(session)))


@app.post("/api/assistant")
def api_assistant():
    state = get_state(session)
    sync_account_from_database(state)
    payload = request.get_json(silent=True) or request.form
    question = str(payload.get("question", "")).strip()
    if not question:
        return jsonify({"status": "error", "message": "Question is required."}), 400
    recommendation = get_recommendations(state)
    messages = build_assistant_messages(state, recommendation, question, state.get("aiHistory", []))
    result = ask_openrouter(messages, str(session.get(AUTH_USER_ID_KEY, "nutriguide-user")))
    if result["ok"]:
        state.setdefault("aiHistory", []).extend(
            [
                {"role": "user", "content": question},
                {"role": "assistant", "content": result["answer"]},
            ]
        )
        state["aiHistory"] = state["aiHistory"][-12:]
        save_state(session, state)
        return jsonify({"status": "ok", "answer": result["answer"], "model": result.get("model")})
    fallback_answer = generate_local_assistant_reply(state, recommendation, question)
    state.setdefault("aiHistory", []).extend(
        [
            {"role": "user", "content": question},
            {"role": "assistant", "content": fallback_answer},
        ]
    )
    state["aiHistory"] = state["aiHistory"][-12:]
    save_state(session, state)
    return jsonify({"status": "ok", "answer": fallback_answer, "model": "local-fallback", "fallback": True})


@app.route("/assets/<path:path>")
def asset(path: str):
    return send_from_directory(ASSETS_DIR, path)


@app.route("/vendor/<path:path>")
def vendor_asset(path: str):
    return send_from_directory(VENDOR_DIR, path)


if __name__ == "__main__":
    app.run(debug=True)
