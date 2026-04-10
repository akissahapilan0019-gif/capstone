from __future__ import annotations

import os
from datetime import date
from pathlib import Path

from flask import Flask, flash, jsonify, redirect, render_template, request, send_from_directory, session, url_for

from nutriguide.data import FOOD_DATABASE
from nutriguide.db import init_db
from nutriguide.manuscript import MANUSCRIPT
from nutriguide.recommendations import calculate_metrics, get_recommendations, get_symptom_patterns
from nutriguide.state import (
    BACKEND_CONTRACT,
    add_feedback,
    add_meal_log,
    authenticate_account,
    get_state,
    register_account,
    save_state,
    update_profile,
    update_recommendation_filters,
)


BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "src" / "assets"
VENDOR_DIR = BASE_DIR / "node_modules"

app = Flask(__name__, static_folder="static")
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "nutriguide-dev-secret")
init_db()


def template_context(page_name: str) -> dict:
    state = get_state(session)
    state["aiHistory"] = session.get("ai_history", [])
    recommendation = get_recommendations(state)
    return {
        "page_name": page_name,
        "state": state,
        "metrics": calculate_metrics(state["profile"]),
        "recommendation": recommendation,
        "patterns": get_symptom_patterns(state),
        "backend_contract": BACKEND_CONTRACT,
        "food_database": FOOD_DATABASE,
        "manuscript": MANUSCRIPT,
        "today": date.today().isoformat(),
    }


def build_assistant_reply(question: str, state: dict, recommendation: dict, patterns: list[dict]) -> str:
    lowered = question.lower()
    goal = state["profile"].get("goal") or "your current"
    cuisine = state["profile"].get("cuisine") or "preferred"
    budget = state["profile"].get("dailyBudget") or 0

    if "cheap" in lowered or "budget" in lowered or "cheaper" in lowered:
        lunch = recommendation["selections"].get("Lunch")
        if lunch:
            return (
                f"A budget-friendly lunch option is {lunch['name']}. "
                f"It costs about PHP {lunch['price']}, fits your {goal.lower()} goal, "
                f"and matches your {cuisine.lower()} preference."
            )

    if "snack" in lowered:
        snack = recommendation["selections"].get("Snack")
        if snack:
            return (
                f"A practical snack is {snack['name']} at about {snack['calories']} kcal. "
                f"It stays close to your calorie target and works with your current food filters."
            )

    if "bloat" in lowered or "bloated" in lowered or "symptom" in lowered:
        if patterns:
            top_pattern = patterns[0]
            dinner = recommendation["selections"].get("Dinner")
            if dinner:
                return (
                    f"Your strongest recent signal is {top_pattern['symptom'].lower()}. "
                    f"A safer next meal could be {dinner['name']}, while avoiding repeated trigger ingredients "
                    f"from recent logs and keeping portions moderate."
                )

    if "explain" in lowered or "why" in lowered or "plan" in lowered:
        return " ".join(recommendation["reasoning"][:3])

    breakfast = recommendation["selections"].get("Breakfast")
    if breakfast:
        return (
            f"Based on your profile, a good next step is to follow meals like {breakfast['name']} and keep your "
            f"daily intake near {recommendation['metrics']['calorieTarget']} kcal. Your current budget is PHP {budget}."
        )

    return "Complete your profile intake first so I can give more accurate meal and symptom guidance."


@app.route("/")
def dashboard():
    return render_template("dashboard.html", **template_context("dashboard"))


@app.route("/profile", methods=["GET", "POST"])
def profile():
    state = get_state(session)
    if request.method == "POST":
        update_profile(state, request.form)
        try:
            save_state(session, state)
        except ValueError as exc:
            flash(str(exc), "secondary")
            return redirect(url_for("profile"))
        flash("Profile saved. Recommendation engine refreshed.", "success")
        return redirect(url_for("profile"))
    return render_template("profile.html", **template_context("profile"))


@app.route("/recommendations", methods=["GET", "POST"])
def recommendations():
    state = get_state(session)
    if request.method == "POST":
        update_recommendation_filters(state, request.form)
        try:
            save_state(session, state)
        except ValueError as exc:
            flash(str(exc), "secondary")
            return redirect(url_for("recommendations"))
        flash("Recommendation filters updated.", "success")
        return redirect(url_for("recommendations"))
    return render_template("recommendations.html", **template_context("recommendations"))


@app.route("/assistant", methods=["GET", "POST"])
def assistant():
    if request.method == "POST":
        question = str(request.form.get("question", "")).strip()
        if question:
            state = get_state(session)
            state["aiHistory"] = session.get("ai_history", [])
            recommendation = get_recommendations(state)
            patterns = get_symptom_patterns(state)
            history = list(session.get("ai_history", []))
            history.append({"role": "user", "content": question})
            history.append(
                {
                    "role": "assistant",
                    "content": build_assistant_reply(question, state, recommendation, patterns),
                }
            )
            session["ai_history"] = history
        return redirect(url_for("assistant"))
    return render_template("assistant.html", **template_context("assistant"))


@app.post("/assistant/clear")
def clear_assistant():
    session["ai_history"] = []
    return redirect(url_for("assistant"))


@app.post("/reports/meal-log")
def meal_log():
    state = get_state(session)
    add_meal_log(state, request.form)
    try:
        save_state(session, state)
    except ValueError as exc:
        flash(str(exc), "secondary")
        return redirect(url_for("reports"))
    flash("Meal log saved.", "success")
    return redirect(url_for("reports"))


@app.post("/reports/feedback")
def feedback():
    state = get_state(session)
    add_feedback(state, request.form)
    try:
        save_state(session, state)
    except ValueError as exc:
        flash(str(exc), "secondary")
        return redirect(url_for("reports"))
    flash("Feedback stored.", "success")
    return redirect(url_for("reports"))


@app.route("/reports")
def reports():
    return render_template("reports.html", **template_context("reports"))


@app.route("/docs")
def docs():
    return render_template("docs.html", **template_context("docs"))


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        try:
            register_account(session, request.form)
        except ValueError as exc:
            flash(str(exc), "secondary")
            return redirect(url_for("signup"))
        flash(
            "Account created successfully.",
            "success",
        )
        session.clear()
        return redirect(url_for("signin"))
    return render_template("signup.html", **template_context("signup"))


@app.route("/signin", methods=["GET", "POST"])
def signin():
    if request.method == "POST":
        state = authenticate_account(
            session,
            str(request.form.get("username", "")),
            str(request.form.get("email", "")),
            str(request.form.get("password", "")),
        )
        if state is None:
            flash("Invalid username, email, or password.", "secondary")
            return redirect(url_for("signin"))
        flash(f"Welcome back, {state['account']['fullName']}.", "success")
        return redirect(url_for("dashboard"))
    return render_template("signin.html", note=None, **template_context("signin"))


@app.route("/logout")
def logout():
    session.clear()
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
    try:
        save_state(session, state)
    except ValueError as exc:
        return jsonify({"status": "error", "message": str(exc)}), 400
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
    try:
        save_state(session, state)
    except ValueError as exc:
        return jsonify({"status": "error", "message": str(exc)}), 400
    return jsonify({"status": "ok", "meals": state["meals"]})


@app.get("/api/feedback")
def api_feedback_get():
    return jsonify(get_state(session)["feedback"])


@app.post("/api/feedback")
def api_feedback_post():
    state = get_state(session)
    payload = request.get_json(silent=True) or request.form
    add_feedback(state, payload)
    try:
        save_state(session, state)
    except ValueError as exc:
        return jsonify({"status": "error", "message": str(exc)}), 400
    return jsonify({"status": "ok", "feedback": state["feedback"]})


@app.get("/api/foods")
def api_foods():
    return jsonify(FOOD_DATABASE)


@app.route("/assets/<path:path>")
def asset(path: str):
    return send_from_directory(ASSETS_DIR, path)


@app.route("/vendor/<path:path>")
def vendor_asset(path: str):
    return send_from_directory(VENDOR_DIR, path)


if __name__ == "__main__":
    app.run(debug=True)
