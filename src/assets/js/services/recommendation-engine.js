import { FOOD_DATABASE } from '../data/food-database.js';

const GOAL_RULES = {
  'Weight Loss': { calorieDelta: -320, proteinBoost: 6, carbPenalty: 8 },
  Maintenance: { calorieDelta: 0, proteinBoost: 3, carbPenalty: 0 },
  'Muscle Gain': { calorieDelta: 260, proteinBoost: 12, carbPenalty: -3 },
  'Manage Blood Sugar': { calorieDelta: -120, proteinBoost: 8, carbPenalty: 10 },
};

const ACTIVITY_FACTORS = {
  Sedentary: 1.2,
  Light: 1.375,
  Moderate: 1.55,
  Active: 1.725,
};

const SENSITIVE_INGREDIENT_MAP = {
  Bloating: ['bread', 'milk', 'cheese', 'beans', 'monggo'],
  Headache: ['peanut', 'cheese', 'mayonnaise'],
  'Acid Reflux': ['vinegar', 'arnibal', 'cheese'],
  'Low Energy': ['arnibal'],
  'Stomach Discomfort': ['milk', 'peanut', 'mayonnaise'],
};

export function calculateAge(birthday) {
  if (!birthday) return 0;
  const birth = new Date(birthday);
  const today = new Date();
  let age = today.getFullYear() - birth.getFullYear();
  const monthDiff = today.getMonth() - birth.getMonth();
  if (monthDiff < 0 || (monthDiff === 0 && today.getDate() < birth.getDate())) {
    age -= 1;
  }
  return age;
}

export function calculateMetrics(profile) {
  const weight = Number(profile.weight) || 0;
  const height = Number(profile.height) || 0;
  const age = calculateAge(profile.birthday);
  const bmi = height ? weight / ((height / 100) ** 2) : 0;
  const sexOffset = profile.sex === 'Male' ? 5 : -161;
  const bmr = (10 * weight) + (6.25 * height) - (5 * age) + sexOffset;
  const tdee = bmr * (ACTIVITY_FACTORS[profile.activityLevel] || 1.2);
  const goalRule = GOAL_RULES[profile.goal] || GOAL_RULES.Maintenance;
  const calorieTarget = Math.max(1200, Math.round(tdee + goalRule.calorieDelta));

  let bmiLabel = 'Underweight';
  if (bmi >= 18.5 && bmi < 25) bmiLabel = 'Normal';
  if (bmi >= 25 && bmi < 30) bmiLabel = 'Overweight';
  if (bmi >= 30) bmiLabel = 'Obese';

  return {
    age,
    bmi: Number.isFinite(bmi) ? bmi.toFixed(1) : '0.0',
    bmiLabel,
    bmr: Math.round(bmr || 0),
    tdee: Math.round(tdee || 0),
    calorieTarget,
  };
}

export function getSymptomPatterns(state) {
  const counts = {};

  state.meals.forEach((entry) => {
    entry.symptoms.forEach((symptom) => {
      counts[symptom] = counts[symptom] || {
        symptom,
        count: 0,
        meals: new Set(),
        ingredients: new Set(),
      };
      counts[symptom].count += 1;
      counts[symptom].meals.add(entry.mealName);

      const meal = FOOD_DATABASE.find((candidate) => candidate.name === entry.mealName);
      if (meal) {
        meal.ingredients.forEach((ingredient) => counts[symptom].ingredients.add(ingredient));
      }
    });
  });

  return Object.values(counts)
    .map((item) => ({
      symptom: item.symptom,
      count: item.count,
      meals: Array.from(item.meals),
      ingredients: Array.from(item.ingredients),
      insight:
        item.count > 1
          ? `Recurring after ${item.count} logs; check overlapping ingredients and portion sizes.`
          : 'Monitor for repeat occurrence before escalating.',
    }))
    .sort((a, b) => b.count - a.count);
}

function getSuspiciousIngredients(patterns) {
  const ingredients = new Set();

  patterns.forEach((pattern) => {
    pattern.ingredients.forEach((ingredient) => ingredients.add(ingredient));
    (SENSITIVE_INGREDIENT_MAP[pattern.symptom] || []).forEach((ingredient) => ingredients.add(ingredient));
  });

  return Array.from(ingredients);
}

function scoreMeal(meal, state, metrics, suspiciousIngredients) {
  const { profile } = state;
  const goalRule = GOAL_RULES[profile.goal] || GOAL_RULES.Maintenance;
  let score = 0;

  score += meal.protein + goalRule.proteinBoost;
  score -= Math.max(0, meal.carbs - 35) + goalRule.carbPenalty;
  score -= Math.abs(meal.calories - Math.round(metrics.calorieTarget / 4)) / 10;
  score += meal.tags.includes('budget') ? 10 : 0;
  score += meal.tags.includes('high-fiber') ? 8 : 0;
  score += meal.tags.includes('low-sodium') ? 5 : 0;
  score += meal.cuisines.includes(profile.cuisine) ? 12 : 0;

  if (profile.dietaryPreference === 'Vegetarian') {
    score += meal.tags.includes('vegetarian') ? 16 : -24;
  }
  if (profile.dietaryPreference === 'High Protein') {
    score += meal.protein >= 20 ? 12 : -4;
  }

  score -= meal.price > Math.round(profile.dailyBudget / 3) ? 14 : 4;

  const allergyHit = meal.ingredients.some((ingredient) =>
    profile.allergies.some((allergy) => ingredient.toLowerCase().includes(allergy.toLowerCase()))
  );
  if (allergyHit) score -= 80;

  const availableMatchCount = meal.ingredients.filter((ingredient) =>
    profile.availableFoods.some((food) => food.toLowerCase() === ingredient.toLowerCase())
  ).length;
  score += availableMatchCount * 7;

  if (profile.restrictions.includes('Low Sodium')) {
    score -= meal.sodium > 350 ? 12 : 6;
  }

  if (profile.restrictions.includes('Low Sugar')) {
    score -= meal.ingredients.includes('arnibal') ? 18 : 0;
  }

  const suspiciousMatchCount = meal.ingredients.filter((ingredient) => suspiciousIngredients.includes(ingredient)).length;
  score -= suspiciousMatchCount * 10;

  return Math.round(score);
}

export function getRecommendations(state) {
  const metrics = calculateMetrics(state.profile);
  const patterns = getSymptomPatterns(state);
  const suspiciousIngredients = getSuspiciousIngredients(patterns);

  const ranked = FOOD_DATABASE.map((meal) => ({
    ...meal,
    score: scoreMeal(meal, state, metrics, suspiciousIngredients),
  }))
    .filter((meal) => meal.score > -30)
    .sort((a, b) => b.score - a.score);

  const selections = {
    Breakfast: ranked.find((meal) => meal.mealType === 'Breakfast'),
    Lunch: ranked.find((meal) => meal.mealType === 'Lunch'),
    Dinner: ranked.find((meal) => meal.mealType === 'Dinner'),
    Snack: ranked.find((meal) => meal.mealType === 'Snack'),
  };

  const reasoning = [
    `Rule-based health metrics set the calorie target at ${metrics.calorieTarget} kcal/day from BMI, BMR, and TDEE.`,
    `Hybrid ranking prioritizes ${state.profile.goal.toLowerCase()}, ${state.profile.cuisine.toLowerCase()} meals, and ${state.profile.dietaryPreference.toLowerCase()} preferences.`,
    `Context-aware matching checks ${state.profile.availableFoods.length} available ingredients and a daily budget of PHP ${state.profile.dailyBudget}.`,
  ];

  if (state.profile.allergies.length) {
    reasoning.push(`Allergy screening excludes ingredients related to ${state.profile.allergies.join(', ')}.`);
  }
  if (patterns.length) {
    reasoning.push(`Symptom feedback currently flags ${patterns[0].symptom.toLowerCase()} as the strongest recurring pattern.`);
  }

  const feedbackAverage = state.feedback.length
    ? (state.feedback.reduce((sum, item) => sum + item.rating, 0) / state.feedback.length).toFixed(1)
    : '0.0';

  return { metrics, patterns, ranked, selections, reasoning, feedbackAverage, suspiciousIngredients };
}
