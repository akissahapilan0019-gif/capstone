from __future__ import annotations


MANUSCRIPT = {
    "title": "AI-Based Personalized Health and Diet Recommender",
    "subtitle": "Capstone manuscript integration for the Python prototype",
    "institution": "Southern Leyte State University - Bontoc Campus",
    "author": "Jaylynne Gayle B. Libodlibod",
    "date": "February 2026",
    "abstract": (
        "This capstone proposes an AI-based personalized health and diet recommendation system "
        "that supports preventive healthcare through adaptive, accessible, and user-centered wellness guidance. "
        "The design combines rule-based nutritional computation, supervised machine learning, and natural language "
        "processing so recommendations can reflect biometric data, dietary preferences, lifestyle patterns, allergies, "
        "budget limits, food availability, and post-meal symptom feedback."
    ),
    "keywords": [
        "artificial intelligence",
        "personalized nutrition",
        "hybrid recommender system",
        "preventive healthcare",
        "adaptive recommendation",
        "digital health",
        "wellness technology",
    ],
    "project_context": [
        "Lifestyle-related diseases such as obesity, diabetes, hypertension, and cardiovascular disease continue to rise in the Philippines.",
        "Many existing diet tools still rely on generalized advice and do not adapt to body condition, preferences, food access, and lifestyle.",
        "The proposed system targets low-bandwidth and low-resource settings so users in rural communities can still receive practical guidance.",
    ],
    "objectives": [
        "Design a system architecture and data model that integrates biometric data, dietary preferences, and lifestyle factors.",
        "Develop a hybrid recommendation engine using rule-based computation, K-Nearest Neighbors, Decision Tree, Random Forest, and NLP.",
        "Implement the solution as a functional web-based and mobile-ready application with backend processing and database support.",
        "Assess recommendation accuracy, usability, user engagement, and healthy behavior support.",
        "Compare KNN, Decision Tree, and Random Forest for accuracy, consistency, and suitability.",
    ],
    "scope": [
        "Collect user profile, biometric, dietary, and lifestyle data for recommendation generation.",
        "Generate personalized diet outputs with calorie values and household measurements.",
        "Log post-meal symptoms such as bloating, headache, acid reflux, low energy, and stomach discomfort.",
        "Analyze meal history and symptom patterns to refine future recommendations.",
    ],
    "limitations": [
        "The system relies on self-reported user data, which may affect recommendation accuracy.",
        "The current study is limited to wellness and preventive guidance, not medical diagnosis or treatment.",
        "Evaluation is limited to simulated datasets and pilot user testing rather than clinical trials or large-scale deployment.",
        "Identified food-symptom patterns are suggestive only and should not be treated as clinical findings.",
    ],
    "technical_layers": [
        {
            "name": "Rule-Based Nutritional Computation",
            "summary": "Computes BMI, BMR, TDEE, and calorie adjustments aligned with the user's health goal.",
        },
        {
            "name": "Content-Based Filtering",
            "summary": "Matches meal attributes such as calories, macros, tags, household measures, and preferences.",
        },
        {
            "name": "Supervised Machine Learning",
            "summary": "Evaluates KNN, Decision Tree, and Random Forest to improve personalization and model selection.",
        },
        {
            "name": "Adaptive Feedback Mechanism",
            "summary": "Uses meal logs, selection behavior, ratings, and symptom feedback as reward-like signals.",
        },
        {
            "name": "Natural Language Processing",
            "summary": "Transforms free-text preferences, restrictions, allergies, and available foods into structured filters.",
        },
        {
            "name": "Budget-Aware Recommendation Layer",
            "summary": "Keeps meal suggestions aligned with daily or weekly affordability constraints.",
        },
    ],
    "algorithm_roles": [
        {
            "algorithm": "K-Nearest Neighbors",
            "role": "Similarity-based personalization using age, BMI, activity level, goal, and dietary preference.",
            "strength": "Simple and interpretable for small to medium academic datasets.",
        },
        {
            "algorithm": "Decision Tree",
            "role": "Explainable decision rules for allergies, restrictions, goals, and meal suitability.",
            "strength": "Transparent branching improves user trust and interpretability.",
        },
        {
            "algorithm": "Random Forest",
            "role": "Ensemble ranking for more stable and reliable recommendation outcomes.",
            "strength": "Improves robustness and reduces overfitting compared with a single tree.",
        },
    ],
    "stack": [
        {"technology": "Python", "purpose": "Primary language for backend logic, AI models, data processing, and APIs."},
        {"technology": "Flask or Django", "purpose": "Backend framework for routing, services, and REST APIs."},
        {"technology": "JavaScript and React", "purpose": "Interactive frontend and responsive user experience."},
        {"technology": "PWA", "purpose": "Mobile-ready delivery with installability and reduced connectivity dependence."},
        {"technology": "MySQL or PostgreSQL", "purpose": "Structured persistence for users, foods, recommendations, and feedback."},
        {"technology": "AWS or Google Cloud", "purpose": "Cloud deployment, scaling, and secure hosting."},
    ],
    "process_flow": [
        "Register user account and capture basic personal information.",
        "Collect physical characteristics including birthday, sex, activity level, weight, and height.",
        "Validate and preprocess submitted inputs.",
        "Compute BMI, BMR, and TDEE using rule-based formulas.",
        "Generate an initial recommendation from the AI engine and food database.",
        "Refine recommendations using goals, preferences, restrictions, allergies, budget, and available foods.",
        "Allow post-meal symptom logging and feedback capture.",
        "Use stored interactions to support continuous improvement and adaptive personalization.",
    ],
    "timeline": [
        {"phase": "Planning", "duration": "2 weeks", "milestone": "Requirement sign-off"},
        {"phase": "Design", "duration": "2 weeks", "milestone": "UI and architecture approval"},
        {"phase": "Development", "duration": "4 weeks", "milestone": "Prototype completion"},
        {"phase": "Testing", "duration": "2 weeks", "milestone": "System validation"},
        {"phase": "Deployment and Evaluation", "duration": "2 weeks", "milestone": "Final delivery and pilot evaluation"},
    ],
    "risks": [
        {"risk": "Data privacy breaches", "mitigation": "Use encryption, secure APIs, and careful handling of health-related records."},
        {"risk": "Low user engagement", "mitigation": "Support adaptive feedback, practical outputs, and lightweight interaction design."},
        {"risk": "Algorithm bias", "mitigation": "Evaluate, compare, and tune models regularly before selecting the best one."},
    ],
    "research_gap": (
        "Many existing systems still miss affordability, food availability, local dietary context, and low-resource accessibility. "
        "The proposed system addresses these gaps through context-aware and explainable personalization designed for practical use."
    ),
    "references": [
        "Amadeh et al. (2025) - Intelligent diet recommendation system powered by AI for personalized nutritional solutions.",
        "Aydin et al. (2025) - Integrated AI framework for personalized nutrition using ML and NLP.",
        "Wang et al. (2025) - Systematic review of AI applications to personalized dietary recommendations.",
        "Papastratis et al. (2024) - AI nutrition recommendation using deep generative model and ChatGPT.",
        "Kalpakoglou et al. (2025) - AI-based family nutrition recommendation system.",
        "Balamurugan and Adeyeye (2026) - AI in nutrigenomics and personalized nutrition pathways.",
        "Maita et al. (2024) - Digital health solutions for bridging healthcare access gaps in rural populations.",
    ],
}
