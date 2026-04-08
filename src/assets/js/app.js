import { FOOD_DATABASE } from './data/food-database.js';
import {
  BACKEND_CONTRACT,
  addFeedback,
  addMealLog,
  loadState,
  saveState,
  updateProfile,
  updateRecommendationFilters,
} from './services/app-state.js';
import {
  calculateMetrics,
  getRecommendations,
  getSymptomPatterns,
} from './services/recommendation-engine.js';
import ApexCharts from 'apexcharts';

const SAMPLE_CHAT = [
  'Prioritize affordable Filipino meals that fit my daily budget.',
  'Avoid ingredients that may trigger bloating or reflux.',
  'Keep outputs practical with cups, bowls, pieces, and spoon measures.',
];

function renderMetricCards(state) {
  const metrics = calculateMetrics(state.profile);
  const container = document.getElementById('metricCards');
  if (!container) return;

  container.innerHTML = `
    <div class="col-md-6 col-xl-3">
      <div class="card h-100 metric-card border-0 shadow-sm">
        <div class="card-body">
          <span class="eyebrow">Body Mass Index</span>
          <h3 class="display-value">${metrics.bmi}</h3>
          <p class="mb-0 text-secondary">Classification: ${metrics.bmiLabel}</p>
        </div>
      </div>
    </div>
    <div class="col-md-6 col-xl-3">
      <div class="card h-100 metric-card border-0 shadow-sm">
        <div class="card-body">
          <span class="eyebrow">Basal Metabolic Rate</span>
          <h3 class="display-value">${metrics.bmr}</h3>
          <p class="mb-0 text-secondary">Estimated kcal/day at rest</p>
        </div>
      </div>
    </div>
    <div class="col-md-6 col-xl-3">
      <div class="card h-100 metric-card border-0 shadow-sm">
        <div class="card-body">
          <span class="eyebrow">Total Daily Energy</span>
          <h3 class="display-value">${metrics.tdee}</h3>
          <p class="mb-0 text-secondary">Estimated kcal/day with activity</p>
        </div>
      </div>
    </div>
    <div class="col-md-6 col-xl-3">
      <div class="card h-100 metric-card border-0 shadow-sm">
        <div class="card-body">
          <span class="eyebrow">Recommended Intake</span>
          <h3 class="display-value">${metrics.calorieTarget}</h3>
          <p class="mb-0 text-secondary">${state.profile.goal} target</p>
        </div>
      </div>
    </div>
  `;
}

function renderDashboardCharts(recommendation) {
  const chartNode = document.getElementById('dashboardChart');
  const radialNode = document.getElementById('feedbackChart');

  if (chartNode) {
    chartNode.innerHTML = '';
    new ApexCharts(chartNode, {
      chart: { type: 'bar', height: 320, toolbar: { show: false } },
      series: [
        {
          name: 'Calories',
          data: Object.values(recommendation.selections).filter(Boolean).map((meal) => meal.calories),
        },
        {
          name: 'Protein',
          data: Object.values(recommendation.selections).filter(Boolean).map((meal) => meal.protein),
        },
      ],
      colors: ['#1f7a5c', '#f08a24'],
      xaxis: {
        categories: Object.values(recommendation.selections).filter(Boolean).map((meal) => meal.mealType),
      },
      grid: { borderColor: '#d9e5de' },
      legend: { fontFamily: 'Poppins, sans-serif' },
      dataLabels: { enabled: false },
      plotOptions: { bar: { borderRadius: 8, columnWidth: '48%' } },
    }).render();
  }

  if (radialNode) {
    radialNode.innerHTML = '';
    new ApexCharts(radialNode, {
      chart: { type: 'radialBar', height: 240 },
      series: [Number(recommendation.feedbackAverage) * 20, Math.min(100, recommendation.patterns.length * 25 + 20)],
      labels: ['User Feedback', 'Learning Loop'],
      colors: ['#1f7a5c', '#f08a24'],
      plotOptions: {
        radialBar: {
          dataLabels: {
            value: {
              formatter: (value) => `${Math.round(value)}%`,
            },
          },
        },
      },
    }).render();
  }
}

function renderDashboard(state) {
  renderMetricCards(state);
  const recommendation = getRecommendations(state);
  const profileSnapshot = document.getElementById('profileSnapshot');
  const recommendationHighlights = document.getElementById('recommendationHighlights');
  const symptomPatterns = document.getElementById('symptomPatterns');
  const workflowList = document.getElementById('workflowList');
  const readinessNode = document.getElementById('backendReadiness');

  if (profileSnapshot) {
    profileSnapshot.innerHTML = `
      <div class="d-flex justify-content-between flex-wrap gap-3">
        <div>
          <span class="eyebrow">Participant Profile</span>
          <h2 class="h4 mb-1">${state.account.fullName}</h2>
          <p class="mb-0 text-secondary">${recommendation.metrics.age} years old, ${state.profile.sex}, ${state.profile.activityLevel.toLowerCase()} activity pattern</p>
        </div>
        <div class="text-md-end">
          <span class="eyebrow">Context Filters</span>
          <p class="mb-1">${state.profile.cuisine} meals, ${state.profile.dietaryPreference.toLowerCase()} preference</p>
          <p class="mb-0 text-secondary">Budget ceiling: PHP ${state.profile.dailyBudget}/day</p>
        </div>
      </div>
      <div class="row g-3 mt-1">
        ${recommendation.reasoning.map((line) => `<div class="col-md-4"><div class="insight-chip">${line}</div></div>`).join('')}
      </div>
    `;
  }

  if (recommendationHighlights) {
    recommendationHighlights.innerHTML = Object.values(recommendation.selections)
      .filter(Boolean)
      .map((meal) => `
        <div class="col-md-6 col-xl-3">
          <div class="card h-100 border-0 recommendation-card">
            <div class="card-body">
              <span class="badge rounded-pill text-bg-light border mb-3">${meal.mealType}</span>
              <h3 class="h5">${meal.name}</h3>
              <p class="text-secondary mb-3">${meal.household}</p>
              <div class="small d-flex justify-content-between"><span>${meal.calories} kcal</span><span>${meal.protein}g protein</span></div>
              <div class="small d-flex justify-content-between mt-2"><span>PHP ${meal.price}</span><span>Score ${meal.score}</span></div>
            </div>
          </div>
        </div>
      `)
      .join('');
  }

  if (symptomPatterns) {
    symptomPatterns.innerHTML = recommendation.patterns.length
      ? recommendation.patterns.map((pattern) => `
          <tr>
            <td>${pattern.symptom}</td>
            <td>${pattern.count}</td>
            <td>${pattern.meals.join(', ')}</td>
            <td>${pattern.insight}</td>
          </tr>
        `).join('')
      : '<tr><td colspan="4" class="text-secondary">No symptom patterns recorded yet.</td></tr>';
  }

  if (workflowList) {
    workflowList.innerHTML = [
      'Register the user and collect account-level identifiers.',
      'Capture birthday, sex, weight, height, activity level, goal, and constraints.',
      'Validate inputs and compute BMI, BMR, and TDEE.',
      'Rank meal options from the food catalog using hybrid scoring.',
      'Refine recommendations using affordability, ingredient availability, restrictions, and allergies.',
      'Store symptom logs and feedback to improve future recommendations.',
    ].map((item, index) => `<li><span>${index + 1}</span><p>${item}</p></li>`).join('');
  }

  if (readinessNode) {
    readinessNode.innerHTML = `
      <div class="insight-chip">
        <strong>Backend-ready mode:</strong> ${BACKEND_CONTRACT.mode}<br>
        <span class="text-secondary">Suggested API base: ${BACKEND_CONTRACT.suggestedBackend}</span>
      </div>
    `;
  }

  renderDashboardCharts(recommendation);
}

function prefillRecommendationForm(filterForm, state) {
  [
    ['goal', state.profile.goal],
    ['cuisine', state.profile.cuisine],
    ['dietaryPreference', state.profile.dietaryPreference],
    ['dailyBudget', state.profile.dailyBudget],
    ['availableFoods', state.profile.availableFoods.join(', ')],
    ['allergies', state.profile.allergies.join(', ')],
  ].forEach(([name, value]) => {
    const input = filterForm.elements.namedItem(name);
    if (input) input.value = value;
  });
}

function renderRecommendationsPage(state) {
  const recommendation = getRecommendations(state);
  const cards = document.getElementById('recommendationCards');
  const explanation = document.getElementById('recommendationExplanation');
  const foodTable = document.getElementById('foodTableBody');
  const filterSummary = document.getElementById('filterSummary');
  const riskNode = document.getElementById('riskInsights');
  const filterForm = document.getElementById('recommendationFilterForm');

  if (filterForm) prefillRecommendationForm(filterForm, state);

  if (filterSummary) {
    filterSummary.textContent = `${state.profile.goal} | ${state.profile.cuisine} | ${state.profile.dietaryPreference} | ${state.profile.availableFoods.length} local ingredients available`;
  }

  if (cards) {
    cards.innerHTML = recommendation.ranked
      .slice(0, 9)
      .map((meal) => `
        <div class="col-md-6 col-xl-4">
          <div class="card h-100 border-0 recommendation-card">
            <div class="card-body">
              <div class="d-flex justify-content-between align-items-start gap-3 mb-3">
                <div>
                  <span class="eyebrow">${meal.mealType}</span>
                  <h3 class="h5 mb-1">${meal.name}</h3>
                </div>
                <span class="badge text-bg-success-subtle border text-success">Score ${meal.score}</span>
              </div>
              <p class="text-secondary">${meal.household}</p>
              <div class="nutrition-grid mb-3">
                <div><strong>${meal.calories}</strong><span>kcal</span></div>
                <div><strong>${meal.protein}g</strong><span>protein</span></div>
                <div><strong>${meal.carbs}g</strong><span>carbs</span></div>
                <div><strong>PHP ${meal.price}</strong><span>cost</span></div>
              </div>
              <p class="small text-secondary mb-0">Ingredients: ${meal.ingredients.join(', ')}</p>
            </div>
          </div>
        </div>
      `)
      .join('');
  }

  if (explanation) {
    explanation.innerHTML = `
      <ul class="list-unstyled mb-0 d-grid gap-2">
        ${recommendation.reasoning.map((item) => `<li class="insight-chip">${item}</li>`).join('')}
        <li class="insight-chip">Prototype logic is separated into data, state, and recommendation services so the current local behavior can later be replaced with API calls without changing the page layouts.</li>
      </ul>
    `;
  }

  if (riskNode) {
    riskNode.innerHTML = recommendation.suspiciousIngredients.length
      ? `<div class="insight-chip">Pattern-sensitive ingredients currently being de-prioritized: ${recommendation.suspiciousIngredients.join(', ')}.</div>`
      : '<div class="insight-chip">No recurring ingredient risks have been identified yet.</div>';
  }

  if (foodTable) {
    foodTable.innerHTML = FOOD_DATABASE.map((meal) => `
      <tr>
        <td>${meal.name}</td>
        <td>${meal.mealType}</td>
        <td>${meal.household}</td>
        <td>${meal.calories}</td>
        <td>${meal.protein}g</td>
        <td>PHP ${meal.price}</td>
      </tr>
    `).join('');
  }

  if (filterForm && !filterForm.dataset.bound) {
    filterForm.dataset.bound = 'true';
    filterForm.addEventListener('submit', (event) => {
      event.preventDefault();
      updateRecommendationFilters(state, Object.fromEntries(new FormData(filterForm).entries()));
      renderRecommendationsPage(state);
      renderMetricCards(state);
    });
  }
}

function renderProfilePage(state) {
  const form = document.getElementById('profileForm');
  const result = document.getElementById('profileMetrics');
  const accountSnapshot = document.getElementById('accountSnapshot');
  const backendNode = document.getElementById('backendEndpoints');
  if (!form) return;

  [
    ['fullName', state.account.fullName],
    ['username', state.account.username],
    ['email', state.account.email],
    ['birthday', state.profile.birthday],
    ['sex', state.profile.sex],
    ['activityLevel', state.profile.activityLevel],
    ['weight', state.profile.weight],
    ['height', state.profile.height],
    ['goal', state.profile.goal],
    ['cuisine', state.profile.cuisine],
    ['dietaryPreference', state.profile.dietaryPreference],
    ['allergies', state.profile.allergies.join(', ')],
    ['restrictions', state.profile.restrictions.join(', ')],
    ['availableFoods', state.profile.availableFoods.join(', ')],
    ['dailyBudget', state.profile.dailyBudget],
  ].forEach(([name, value]) => {
    const input = form.elements.namedItem(name);
    if (input) input.value = value;
  });

  const refreshMetrics = () => {
    const metrics = calculateMetrics(state.profile);
    if (result) {
      result.innerHTML = `
        <div class="col-sm-6"><div class="metric-pill"><strong>${metrics.bmi}</strong><span>BMI (${metrics.bmiLabel})</span></div></div>
        <div class="col-sm-6"><div class="metric-pill"><strong>${metrics.bmr}</strong><span>BMR kcal/day</span></div></div>
        <div class="col-sm-6"><div class="metric-pill"><strong>${metrics.tdee}</strong><span>TDEE kcal/day</span></div></div>
        <div class="col-sm-6"><div class="metric-pill"><strong>${metrics.calorieTarget}</strong><span>Target kcal/day</span></div></div>
      `;
    }

    if (accountSnapshot) {
      accountSnapshot.innerHTML = `
        <h2 class="h5">${state.account.fullName}</h2>
        <p class="mb-1 text-secondary">@${state.account.username}</p>
        <p class="mb-2 text-secondary">${state.account.email}</p>
        <p class="small mb-0">Current mode: ${BACKEND_CONTRACT.mode}</p>
      `;
    }

    if (backendNode) {
      backendNode.innerHTML = Object.entries(BACKEND_CONTRACT.endpoints)
        .map(([name, path]) => `<li><code>${name}</code>: ${path}</li>`)
        .join('');
    }
  };

  refreshMetrics();

  if (!form.dataset.bound) {
    form.dataset.bound = 'true';
    form.addEventListener('submit', (event) => {
      event.preventDefault();
      updateProfile(state, Object.fromEntries(new FormData(form).entries()));
      refreshMetrics();
      renderRecommendationsPage(state);
      renderDashboard(state);
      const status = document.getElementById('profileStatus');
      if (status) status.textContent = 'Profile saved. Recommendation engine refreshed.';
    });
  }
}

function renderReportsPage(state) {
  const journalTable = document.getElementById('journalTableBody');
  const symptomCards = document.getElementById('symptomCards');
  const feedbackList = document.getElementById('feedbackList');
  const comparisonTable = document.getElementById('comparisonTableBody');
  const apiFields = document.getElementById('apiFields');
  const patterns = getSymptomPatterns(state);

  if (journalTable) {
    journalTable.innerHTML = state.meals
      .slice()
      .reverse()
      .map((entry) => `
        <tr>
          <td>${entry.date}</td>
          <td>${entry.mealType}</td>
          <td>${entry.mealName}</td>
          <td>${entry.symptoms.join(', ') || 'None'}</td>
          <td>${entry.notes || 'No note'}</td>
        </tr>
      `)
      .join('');
  }

  if (symptomCards) {
    symptomCards.innerHTML = patterns.length
      ? patterns.map((pattern) => `
          <div class="col-md-6 col-xl-4">
            <div class="card border-0 h-100 soft-card">
              <div class="card-body">
                <span class="eyebrow">${pattern.symptom}</span>
                <h3 class="h4 mb-2">${pattern.count} logs</h3>
                <p class="text-secondary mb-3">${pattern.insight}</p>
                <p class="small mb-1">Meals: ${pattern.meals.join(', ')}</p>
                <p class="small mb-0">Ingredients: ${pattern.ingredients.join(', ') || 'Not enough catalog matches yet'}</p>
              </div>
            </div>
          </div>
        `).join('')
      : '<div class="col-12"><div class="soft-card p-4">No patterns yet. Start logging symptoms after meals.</div></div>';
  }

  if (feedbackList) {
    feedbackList.innerHTML = state.feedback
      .slice()
      .reverse()
      .map((item) => `
        <li class="list-group-item px-0 d-flex justify-content-between gap-3">
          <div>
            <strong>${item.rating}/5</strong>
            <p class="mb-0 text-secondary">${item.note}</p>
          </div>
          <span class="text-secondary small">${item.date}</span>
        </li>
      `)
      .join('');
  }

  if (comparisonTable) {
    comparisonTable.innerHTML = `
      <tr><td>K-Nearest Neighbors</td><td>Similarity-based user-meal matching</td><td>Good for finding meals used by users with similar goals and biometrics</td></tr>
      <tr><td>Decision Tree</td><td>Explainable filtering rules</td><td>Useful for transparent branching around allergies, restrictions, and budget</td></tr>
      <tr><td>Random Forest</td><td>Ensemble prioritization</td><td>Provides more stable final ranking when multiple constraints compete</td></tr>
    `;
  }

  if (apiFields) {
    apiFields.innerHTML = `
      <li><code>mealName</code>, <code>mealType</code>, <code>date</code></li>
      <li><code>symptoms[]</code>, <code>notes</code></li>
      <li><code>rating</code>, <code>feedbackNote</code></li>
    `;
  }

  const mealForm = document.getElementById('mealLogForm');
  if (mealForm && mealForm.elements.namedItem('date') && !mealForm.elements.namedItem('date').value) {
    mealForm.elements.namedItem('date').value = new Date().toISOString().slice(0, 10);
  }
  if (mealForm && !mealForm.dataset.bound) {
    mealForm.dataset.bound = 'true';
    mealForm.addEventListener('submit', (event) => {
      event.preventDefault();
      addMealLog(state, Object.fromEntries(new FormData(mealForm).entries()));
      mealForm.reset();
      renderReportsPage(state);
      renderDashboard(state);
      renderRecommendationsPage(state);
    });
  }

  const feedbackForm = document.getElementById('feedbackForm');
  if (feedbackForm && !feedbackForm.dataset.bound) {
    feedbackForm.dataset.bound = 'true';
    feedbackForm.addEventListener('submit', (event) => {
      event.preventDefault();
      addFeedback(state, Object.fromEntries(new FormData(feedbackForm).entries()));
      feedbackForm.reset();
      renderReportsPage(state);
      renderDashboard(state);
    });
  }
}

function renderDocsPage(state) {
  const architecture = document.getElementById('architectureCards');
  const dataFlow = document.getElementById('dataFlowList');
  const erd = document.getElementById('erdCards');
  const manuscriptMap = document.getElementById('manuscriptMap');
  const endpointMap = document.getElementById('endpointMap');
  const recommendation = getRecommendations(state);

  if (architecture) {
    architecture.innerHTML = [
      ['Client Interface', 'Multi-page web UI for intake, recommendation review, journaling, and architecture documentation.'],
      ['State Layer', 'Local prototype storage service that can later be replaced by API-backed persistence with the same page flow.'],
      ['Recommendation Service', 'Rule-based metrics plus ML-inspired scoring that prioritizes goals, affordability, availability, and symptom-informed constraints.'],
      ['Future API Layer', 'Planned Flask or Django REST endpoints for profile, food catalog, recommendations, meal logs, and feedback.'],
    ].map(([title, text]) => `
      <div class="col-md-6">
        <div class="card border-0 h-100 soft-card">
          <div class="card-body">
            <span class="eyebrow">${title}</span>
            <p class="mb-0">${text}</p>
          </div>
        </div>
      </div>
    `).join('');
  }

  if (dataFlow) {
    dataFlow.innerHTML = [
      'Register user account and create a profile record.',
      'Submit physical characteristics, goals, and dietary constraints.',
      'Validate fields and compute BMI, BMR, and TDEE.',
      'Request recommendations from the hybrid scoring service.',
      'Retrieve matching meals from the food catalog.',
      'Display household-measure meal outputs and affordability cues.',
      'Refine the plan using available ingredients and allergy filters.',
      'Capture symptom logs after meals.',
      'Store feedback and use it to influence future recommendation scores.',
      'Expose the same flow through backend endpoints in a future Python service.',
    ].map((item) => `<li>${item}</li>`).join('');
  }

  if (erd) {
    erd.innerHTML = [
      ['User', 'Account data, biometrics, activity level, goals, restrictions, and allergies'],
      ['Food', 'Localized meal metadata, nutrients, ingredients, cuisine, and affordability'],
      ['Recommendation', 'Meal ranking results, calorie target, reasoning, and confidence'],
      ['Feedback', 'Meal logs, symptom patterns, recommendation ratings, and notes'],
    ].map(([title, text]) => `
      <div class="col-md-6 col-xl-3">
        <div class="card border-0 h-100 recommendation-card">
          <div class="card-body">
            <h3 class="h5">${title}</h3>
            <p class="mb-0 text-secondary">${text}</p>
          </div>
        </div>
      </div>
    `).join('');
  }

  if (manuscriptMap) {
    manuscriptMap.innerHTML = `
      <tr><td>Hybrid AI recommendation engine</td><td>Modular recommendation service combines rule-based metrics with ranking logic that stands in for KNN, Decision Tree, and Random Forest behavior.</td></tr>
      <tr><td>Context-aware food availability</td><td>${state.profile.availableFoods.join(', ')}</td></tr>
      <tr><td>Household measurement output</td><td>${Object.values(recommendation.selections).filter(Boolean).map((meal) => meal.household).join(' | ')}</td></tr>
      <tr><td>Symptom-to-food journal</td><td>${state.meals.length} stored logs with ingredient-aware pattern summaries.</td></tr>
      <tr><td>Backend-ready architecture</td><td>State service and endpoint contract prepared for future Flask or Django REST integration.</td></tr>
    `;
  }

  if (endpointMap) {
    endpointMap.innerHTML = Object.entries(BACKEND_CONTRACT.endpoints)
      .map(([key, path]) => `<tr><td>${key}</td><td><code>${path}</code></td><td>Planned Python API resource</td></tr>`)
      .join('');
  }
}

function renderAuthPage(state) {
  const signupForm = document.getElementById('signupForm');
  const signinForm = document.getElementById('signinForm');

  if (signupForm && !signupForm.dataset.bound) {
    signupForm.dataset.bound = 'true';
    signupForm.addEventListener('submit', (event) => {
      event.preventDefault();
      const data = Object.fromEntries(new FormData(signupForm).entries());
      state.account.fullName = String(data.fullName);
      state.account.username = String(data.username);
      state.account.email = String(data.email);
      saveState(state);
      const note = document.getElementById('signupNote');
      if (note) note.textContent = 'Account profile saved locally. Continue to participant intake to complete health data.';
    });
  }

  if (signinForm && !signinForm.dataset.bound) {
    signinForm.dataset.bound = 'true';
    signinForm.addEventListener('submit', (event) => {
      event.preventDefault();
      const note = document.getElementById('signinNote');
      if (note) note.textContent = `Welcome back, ${state.account.fullName}. Open the dashboard to continue reviewing recommendations.`;
    });
  }
}

function injectGlobalText(state) {
  const userName = document.getElementById('topbarUserName');
  const avatarMeta = document.getElementById('topbarUserMeta');
  const notificationList = document.getElementById('notificationList');
  const assistantPrompts = document.getElementById('assistantPrompts');

  if (userName) userName.textContent = state.account.fullName;
  if (avatarMeta) avatarMeta.textContent = `Goal: ${state.profile.goal}`;

  if (notificationList) {
    notificationList.innerHTML = `
      <li class="p-3 border-bottom">
        <div class="small">
          <p class="mb-1">Recommendation cycle refreshed</p>
          <div class="text-secondary">Goal and budget filters are active for ${state.profile.goal.toLowerCase()}.</div>
        </div>
      </li>
      <li class="p-3 border-bottom">
        <div class="small">
          <p class="mb-1">Localized food catalog ready</p>
          <div class="text-secondary">${FOOD_DATABASE.length} sample meals are available for ranking.</div>
        </div>
      </li>
      <li class="p-3">
        <div class="small">
          <p class="mb-1">Feedback loop active</p>
          <div class="text-secondary">${state.meals.length} meal logs and ${state.feedback.length} feedback entries stored.</div>
        </div>
      </li>
    `;
  }

  if (assistantPrompts) {
    assistantPrompts.innerHTML = SAMPLE_CHAT.map((item) => `<li>${item}</li>`).join('');
  }
}

function initApp() {
  const state = loadState();
  injectGlobalText(state);
  renderAuthPage(state);

  const page = document.body.dataset.page;
  if (page === 'dashboard') renderDashboard(state);
  if (page === 'profile') renderProfilePage(state);
  if (page === 'recommendations') renderRecommendationsPage(state);
  if (page === 'reports') renderReportsPage(state);
  if (page === 'docs') renderDocsPage(state);
}

document.addEventListener('DOMContentLoaded', initApp);
