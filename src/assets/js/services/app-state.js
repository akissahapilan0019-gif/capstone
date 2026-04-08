const STORAGE_KEY = 'diet-ai-state-v2';

export const BACKEND_CONTRACT = {
  mode: 'local-prototype',
  suggestedBackend: 'Flask or Django REST',
  endpoints: {
    profile: '/api/profile',
    recommendations: '/api/recommendations',
    mealLogs: '/api/meal-logs',
    feedback: '/api/feedback',
    foodCatalog: '/api/foods',
  },
};

export function getDefaultState() {
  return {
    account: {
      fullName: 'Jaylynne Libodlibod',
      username: 'jaylynne',
      email: 'jaylynne@example.com',
    },
    profile: {
      birthday: '2002-07-16',
      sex: 'Female',
      activityLevel: 'Moderate',
      weight: 62,
      height: 160,
      goal: 'Weight Loss',
      cuisine: 'Filipino',
      dietaryPreference: 'Balanced',
      allergies: ['Peanut'],
      restrictions: ['Low Sodium'],
      availableFoods: ['oats', 'banana', 'egg', 'rice', 'monggo', 'malunggay', 'fish', 'camote'],
      dailyBudget: 220,
    },
    meals: [
      {
        date: '2026-03-28',
        mealName: 'Chicken Tinola Bowl',
        mealType: 'Lunch',
        symptoms: ['Bloating'],
        notes: 'Felt heavy after lunch.',
      },
      {
        date: '2026-03-29',
        mealName: 'Peanut Butter Apple Toast',
        mealType: 'Snack',
        symptoms: ['Headache'],
        notes: 'Possible peanut sensitivity.',
      },
    ],
    feedback: [
      {
        date: '2026-03-29',
        rating: 4,
        note: 'Breakfast suggestions are easy to prepare.',
      },
      {
        date: '2026-03-30',
        rating: 5,
        note: 'Household measurements make the plan practical.',
      },
    ],
  };
}

export function splitList(value) {
  return String(value)
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean);
}

export function loadState() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? { ...getDefaultState(), ...JSON.parse(raw) } : getDefaultState();
  } catch (error) {
    return getDefaultState();
  }
}

export function saveState(state) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
}

export function updateProfile(state, formData) {
  state.account.fullName = formData.fullName;
  state.account.username = formData.username;
  state.account.email = formData.email;
  state.profile = {
    birthday: formData.birthday,
    sex: formData.sex,
    activityLevel: formData.activityLevel,
    weight: Number(formData.weight),
    height: Number(formData.height),
    goal: formData.goal,
    cuisine: formData.cuisine,
    dietaryPreference: formData.dietaryPreference,
    allergies: splitList(formData.allergies),
    restrictions: splitList(formData.restrictions),
    availableFoods: splitList(formData.availableFoods),
    dailyBudget: Number(formData.dailyBudget),
  };
  saveState(state);
}

export function updateRecommendationFilters(state, formData) {
  state.profile.goal = formData.goal;
  state.profile.cuisine = formData.cuisine;
  state.profile.dietaryPreference = formData.dietaryPreference;
  state.profile.dailyBudget = Number(formData.dailyBudget);
  state.profile.availableFoods = splitList(formData.availableFoods);
  state.profile.allergies = splitList(formData.allergies);
  saveState(state);
}

export function addMealLog(state, formData) {
  state.meals.push({
    date: String(formData.date),
    mealType: String(formData.mealType),
    mealName: String(formData.mealName),
    symptoms: splitList(formData.symptoms),
    notes: String(formData.notes),
  });
  saveState(state);
}

export function addFeedback(state, formData) {
  state.feedback.push({
    date: new Date().toISOString().slice(0, 10),
    rating: Number(formData.rating),
    note: String(formData.note),
  });
  saveState(state);
}
