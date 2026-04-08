# NutriGuide AI Prototype

Front-end prototype of an AI-based personalized health and diet recommendation system built from the capstone manuscript. The current version is a Vite multi-page web app that demonstrates:

- participant registration and health intake
- BMI, BMR, and TDEE computation
- hybrid recommendation scoring with localized meal data
- budget-aware and ingredient-aware meal refinement
- symptom-to-food pattern journaling
- backend-ready service boundaries for a future Flask or Django API

## Run the project

From the project directory:

```powershell
cmd /c npm install
cmd /c npm run dev
```

If the browser does not open automatically, visit the local Vite URL shown in the terminal, usually:

```text
http://localhost:3000
```

## Main pages

- `src/index.html` - dashboard
- `src/create-product.html` - participant intake
- `src/inventory.html` - recommendation workspace
- `src/reports.html` - symptom journal
- `src/docs.html` - architecture and backend integration map

## Front-end architecture

- `src/assets/js/data/food-database.js` - localized meal dataset
- `src/assets/js/services/app-state.js` - state management and backend contract
- `src/assets/js/services/recommendation-engine.js` - metrics, scoring, and pattern analysis
- `src/assets/js/app.js` - page rendering and UI wiring

## Future Python backend

The prototype is currently JavaScript-only. It is prepared for later integration with:

- Flask
- Django REST Framework

Suggested future endpoints are documented in the architecture page and in `app-state.js`.
