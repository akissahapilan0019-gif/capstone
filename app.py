from __future__ import annotations

import os
from datetime import date
from pathlib import Path

from flask import Flask, flash, jsonify, redirect, render_template, request, send_from_directory, session, url_for

from nutriguide.data import FOOD_DATABASE
from nutriguide.manuscript import MANUSCRIPT
from nutriguide.recommendations import calculate_metrics, get_recommendations, get_symptom_patterns
from nutriguide.state import (
    BACKEND_CONTRACT,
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


def template_context(page_name: str) -> dict:
    state = get_state(session)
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


@app.post("/reports/meal-log")
def meal_log():
    state = get_state(session)
    add_meal_log(state, request.form)
    save_state(session, state)
    flash("Meal log saved.", "success")
    return redirect(url_for("reports"))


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


@app.route("/docs")
def docs():
    return render_template("docs.html", **template_context("docs"))


@app.route("/signup", methods=["GET", "POST"])
def signup():
    state = get_state(session)
    if request.method == "POST":
        update_signup(state, request.form)
        save_state(session, state)
        flash(
            "Account profile saved locally. Continue to participant intake to complete health data.",
            "success",
        )
        return redirect(url_for("signup"))
    return render_template("signup.html", **template_context("signup"))


@app.route("/signin", methods=["GET", "POST"])
def signin():
    state = get_state(session)
    note = None
    if request.method == "POST":
        note = f"Welcome back, {state['account']['fullName']}. Open the dashboard to continue reviewing recommendations."
    return render_template("signin.html", note=note, **template_context("signin"))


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
    return jsonify(FOOD_DATABASE)


@app.route("/assets/<path:path>")
def asset(path: str):
    return send_from_directory(ASSETS_DIR, path)


@app.route("/vendor/<path:path>")
def vendor_asset(path: str):
    return send_from_directory(VENDOR_DIR, path)


if __name__ == "__main__":
    app.run(debug=True)
