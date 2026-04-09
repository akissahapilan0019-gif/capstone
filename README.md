# NutriGuide AI Python Prototype

Python/Flask conversion of the original NutriGuide AI front-end template. The project now runs as a multi-page Flask app with:

- participant registration and health intake
- BMI, BMR, and TDEE computation in Python
- hybrid recommendation scoring with localized meal data
- budget-aware and ingredient-aware meal refinement
- symptom-to-food pattern journaling
- JSON API endpoints for future backend integration

## Run the project

From the project directory:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Then open:

```text
http://127.0.0.1:5000
```

## Main routes

- `/` - dashboard
- `/profile` - participant intake
- `/recommendations` - recommendation workspace
- `/reports` - symptom journal
- `/docs` - architecture and backend map
- `/signup` - account registration
- `/signin` - sign-in screen

## Python structure

- `app.py` - Flask entry point and routes
- `nutriguide/data.py` - localized meal dataset
- `nutriguide/state.py` - session-backed state management
- `nutriguide/recommendations.py` - metrics, scoring, and pattern analysis
- `templates/` - server-rendered Flask pages
- `static/` - custom CSS and JavaScript

## API endpoints

- `GET|POST /api/profile`
- `GET /api/recommendations`
- `GET|POST /api/meal-logs`
- `GET|POST /api/feedback`
- `GET /api/foods`
