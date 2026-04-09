# NutriGuide AI Python Prototype

Python/Flask conversion of the original NutriGuide AI front-end template. The project now runs as a multi-page Flask app with:

- MySQL-backed login and registration before dashboard access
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
set MYSQL_HOST=127.0.0.1
set MYSQL_PORT=3306
set MYSQL_USER=root
set MYSQL_PASSWORD=your_password
set MYSQL_DATABASE=nutriguide_ai
set OPENROUTER_API_KEY=your_openrouter_api_key
set OPENROUTER_MODEL=openrouter/free
set SEED_DEFAULT_USER=1
set SEED_USER_FULL_NAME=NutriGuide Admin
set SEED_USER_USERNAME=admin
set SEED_USER_EMAIL=admin@nutriguide.local
set SEED_USER_PASSWORD=admin1234
python app.py
```

Then open:

```text
http://127.0.0.1:5000
```

## Main routes

- `/` - dashboard, protected by login
- `/login` - standalone login page
- `/register` - standalone registration page
- `/profile` - participant intake
- `/recommendations` - recommendation workspace
- `/reports` - symptom journal
- `/assistant` - AI nutrition assistant
- `/docs` - architecture and backend map
- `/signup` - account registration alias
- `/signin` - sign-in alias

## Python structure

- `app.py` - Flask entry point and routes
- `nutriguide/data.py` - localized meal dataset
- `nutriguide/db.py` - MySQL authentication storage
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
- `POST /api/assistant`

## MySQL auth bootstrap

The app now auto-creates the MySQL database and `users` table on startup when the MySQL connection is valid.

It also seeds a default login by default:

- Username: `admin`
- Email: `admin@nutriguide.local`
- Password: `admin1234`

You can change or disable that with:

- `SEED_DEFAULT_USER=0`
- `SEED_USER_FULL_NAME`
- `SEED_USER_USERNAME`
- `SEED_USER_EMAIL`
- `SEED_USER_PASSWORD`

If you prefer manual setup, use [sql/init_mysql.sql](c:\Users\Dell\Documents\System\Dietary_System\sql\init_mysql.sql).

## AI assistant

The app now includes an AI assistant page that can:

- answer user nutrition questions
- recommend meal swaps or cheaper alternatives
- help when users report meal-related discomfort

It uses OpenRouter's free model routing/docs path and requires:

- `OPENROUTER_API_KEY`
- optional `OPENROUTER_MODEL` override, default: `openrouter/free`
