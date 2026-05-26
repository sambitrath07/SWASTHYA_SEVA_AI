import hashlib
import html as html_lib
import math
import os
import re
import time

import folium
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from geopy.exc import GeocoderServiceError, GeocoderTimedOut, GeocoderUnavailable
from geopy.geocoders import Nominatim
from streamlit_folium import st_folium
from streamlit_option_menu import option_menu

# ---------------------------------------------------
# PAGE CONFIGURATION
# ---------------------------------------------------

st.set_page_config(
    page_title="Swasthya Seva AI",
    page_icon="🩺",
    layout="wide",
)

# ---------------------------------------------------
# DISEASE DATASET (CSV)
# ---------------------------------------------------

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_DISEASE_CSV_PATH = os.path.join(_BASE_DIR, "datasets", "disease_data.csv")
disease_df = pd.read_csv(_DISEASE_CSV_PATH)

EXTRA_SYMPTOM_OPTIONS = [
    "Fever", "Vomiting", "Dizziness", "Anxiety", "Sneezing",
    "Chest Burning", "Sore Throat", "Itching", "Fatigue",
    "Chest Pain", "Breathing Difficulty", "Severe Weakness",
    "Unconsciousness", "High Fever", "Body Pain", "Cough", "Cold",
]

_BREATHING_SYMPTOMS = {"Breathing Difficulty", "Shortness of Breath", "Wheezing"}

_FIRST_AID_GUIDE = {
    "Burn": "Cool the burn under running water for 10–20 minutes. Cover with a clean dressing. Do not apply ice directly.",
    "Bleeding": "Apply firm pressure with a clean cloth. Elevate the injured area if possible. Seek emergency care if bleeding does not stop.",
    "Fracture": "Immobilize the area. Do not move the person unnecessarily. Apply a splint and seek immediate medical help.",
    "Snake Bite": "Keep the person calm and still. Do not cut the wound or suck venom. Reach the nearest hospital immediately.",
    "Heart Attack": "Call emergency services (112/108). Help the person sit upright. Give aspirin only if not allergic and advised.",
}

_DEMO_DOCTORS = [
    {"name": "Dr. S. Mohanty", "specialty": "General Physician", "rating": 4.8, "years_exp": "10+ Years Exp.", "available": "Today"},
    {"name": "Dr. Patnaik", "specialty": "Cardiologist", "rating": 4.8, "years_exp": "15+ Years Exp.", "available": "Tomorrow"},
    {"name": "Dr. Das", "specialty": "Pulmonologist", "rating": 4.5, "years_exp": "12+ Years Exp.", "available": "Today"},
    {"name": "Dr. Sahoo", "specialty": "Pediatrician", "rating": 4.7, "years_exp": "11+ Years Exp.", "available": "Mon–Sat"},
    {"name": "Dr. Mishra", "specialty": "ENT Specialist", "rating": 4.6, "years_exp": "9+ Years Exp.", "available": "Today"},
    {"name": "Dr. Kar", "specialty": "Neurologist", "rating": 4.7, "years_exp": "14+ Years Exp.", "available": "Wed–Sat"},
    {"name": "Dr. Panda", "specialty": "Gastroenterologist", "rating": 4.5, "years_exp": "10+ Years Exp.", "available": "Tomorrow"},
]

_DISEASE_TYPE_LABELS = {
    "infectious": "Viral / Bacterial Infection",
    "respiratory": "Respiratory Infection",
    "cardiac": "Cardiovascular Condition",
    "gastro": "Gastric / Digestive Disorder",
    "neuro": "Neurological Condition",
    "endocrine": "Metabolic Disorder",
    "dermatology": "Dermatological Condition",
    "general": "General Medical Condition",
}

_PRIORITY_DISEASES = [
    "Dengue", "Typhoid", "Migraine", "Common Cold", "COVID-19",
    "Malaria", "Asthma", "Diabetes", "Acidity", "Hypertension",
]

_SYMPTOM_BOARD_PRIORITY = [
    "Fever", "Cough", "Runny Nose", "Sore Throat", "Headache", "Fatigue",
    "Body Pain", "Vomiting", "Nausea", "Anxiety", "Chest Burning", "Bloating",
    "Sneezing", "Itching", "Weakness", "Dizziness", "Cold", "Acidity",
]

_DISEASE_ICONS = {
    "Dengue": "🦟", "Typhoid": "🌡️", "Migraine": "🧠", "Common Cold": "🤧",
    "COVID-19": "🦠", "Malaria": "🦟", "Asthma": "🫁", "Diabetes": "🩸",
    "Acidity": "🔥", "Hypertension": "❤️‍🩹", "Viral Fever": "🤒", "Heart Problem": "❤️",
    "Food Poisoning": "🤢", "Flu": "🤧", "Gastric Problem": "🫃", "Anxiety Disorder": "😰",
    "Allergy": "🤧", "GERD": "🔥", "Sinusitis": "👃", "Pneumonia": "🫁",
    "Bronchitis": "🫁", "Malaria": "🦟", "Chickenpox": "🔴", "Depression": "🧠",
}

_SYMPTOM_ICONS = {
    "Fever": "🌡️", "Cough": "😷", "Runny Nose": "👃", "Sore Throat": "🗣️",
    "Headache": "🤕", "Fatigue": "😴", "Body Pain": "💢", "Vomiting": "🤮",
    "Nausea": "🤢", "Anxiety": "😰", "Chest Burning": "🔥", "Bloating": "🫃",
    "Sneezing": "🤧", "Itching": "🦟", "Weakness": "🦵", "Dizziness": "😵",
    "Cold": "❄️", "Acidity": "🔥", "Chest Pain": "❤️", "Shortness of Breath": "🫁",
    "Diarrhea": "🚽", "Rashes": "🔴", "Chills": "🥶", "Stress": "😓",
}

_DISEASE_REMEDIES = {
    "Dengue": ["ORS solution", "Stay hydrated", "Monitor platelet count"],
    "Common Cold": ["Ginger tea", "Steam inhalation", "Warm fluids"],
    "Viral Fever": ["Rest", "Paracetamol as advised", "Hydration"],
    "Typhoid": ["Boiled water only", "Light diet", "Complete antibiotic course if prescribed"],
    "Migraine": ["Dark quiet room", "Avoid screens", "Adequate sleep"],
    "Heart Problem": ["Call emergency services", "Sit upright", "Avoid exertion"],
    "Asthma": ["Use inhaler if prescribed", "Stay calm", "Avoid triggers"],
    "Acidity": ["Small frequent meals", "Avoid spicy food", "Stay upright after eating"],
    "Hypertension": ["Reduce salt", "Monitor BP", "Stress management"],
    "Diabetes": ["Check blood sugar", "Balanced meals", "Regular walking"],
    "Malaria": ["Complete antimalarial course", "Rest", "Hydration"],
    "GERD": ["Avoid late meals", "Elevate head while sleeping", "Limit caffeine"],
    "Pneumonia": ["Rest", "Hydration", "Seek urgent medical care"],
    "Bronchitis": ["Steam inhalation", "Warm fluids", "Avoid smoke"],
    "Anxiety Disorder": ["Deep breathing", "Reduce caffeine", "Counseling support"],
}

_GRID_COLS = 3
_INITIAL_GRID_VISIBLE = 9


def _parse_csv_symptoms(symptoms_cell):
    return [s.strip() for s in str(symptoms_cell).split(",") if s.strip()]


def get_all_symptoms_from_dataset():
    all_symptoms = set()
    for _, row in disease_df.iterrows():
        all_symptoms.update(_parse_csv_symptoms(row["Symptoms"]))
    return sorted(all_symptoms)


EXTRA_EMERGENCY_SYMPTOMS = [
    "Breathing Difficulty",
    "Severe Weakness",
    "Unconsciousness",
    "High Fever",
]
SYMPTOM_OPTIONS = sorted(
    set(get_all_symptoms_from_dataset())
    | set(EXTRA_EMERGENCY_SYMPTOMS)
    | set(EXTRA_SYMPTOM_OPTIONS)
)


def get_disease_grid_list():
    csv_diseases = disease_df["Disease"].unique().tolist()
    seen, ordered = set(), []
    for name in _PRIORITY_DISEASES:
        if name not in seen:
            ordered.append(name)
            seen.add(name)
    for name in sorted(csv_diseases):
        if name not in seen:
            ordered.append(name)
            seen.add(name)
    return ordered


def get_symptom_board_list():
    seen, ordered = set(), []
    for name in _SYMPTOM_BOARD_PRIORITY:
        if name not in seen:
            ordered.append(name)
            seen.add(name)
    for name in SYMPTOM_OPTIONS:
        if name not in seen:
            ordered.append(name)
            seen.add(name)
    return ordered


def resolve_disease_row(name):
    if name == "COVID-19":
        row = find_disease_by_name("Viral Infection") or find_disease_by_name("Flu")
        if row is not None:
            return row, "Viral Infection (COVID-19 pattern)"
        return None, None
    row = find_disease_by_name(name)
    return row, name if row is not None else None


def parse_symptom_input(text):
    if not text or not str(text).strip():
        return []
    tokens = [t.strip() for t in str(text).replace(";", ",").split(",") if t.strip()]
    resolved = []
    for token in tokens:
        match = next((s for s in SYMPTOM_OPTIONS if s.lower() == token.lower()), None)
        if not match:
            match = next((s for s in SYMPTOM_OPTIONS if token.lower() in s.lower()), None)
        resolved.append(match or token)
    return resolved


def dedupe_matches(matches):
    seen, unique = set(), []
    for m in matches:
        key = m["disease"]
        if key not in seen:
            seen.add(key)
            unique.append(m)
    return unique


def infer_health_category(disease_name, symptoms):
    text = f"{disease_name} {' '.join(symptoms or [])}".lower()
    rules = [
        (["cough", "cold", "sneez", "throat", "wheez", "runny", "flu", "bronch", "pneumon", "asthma", "sinus"], "respiratory"),
        (["chest pain", "heart", "hypertension", "cardiac"], "cardiac"),
        (["stomach", "acidity", "bloat", "vomit", "nausea", "gastric", "gerd", "diarr", "ibs", "food poison"], "gastro"),
        (["headache", "migraine", "dizz", "anxiety", "depress", "insomnia", "panic", "stress"], "neuro"),
        (["fever", "dengue", "malaria", "typhoid", "chills", "viral"], "infectious"),
        (["diabetes", "thyroid"], "endocrine"),
        (["itch", "rash", "skin", "eczema", "allergy"], "dermatology"),
    ]
    for keywords, category in rules:
        if any(k in text for k in keywords):
            return category
    return "general"


def get_dynamic_healthcare_bundle(disease_name, symptoms, match):
    category = infer_health_category(disease_name, symptoms)
    advice = match["advice"] if match else "Consult a healthcare provider for personalized guidance."

    bundles = {
        "respiratory": {
            "remedies": ["Steam inhalation 2–3× daily", "Ginger-honey warm tea", "Warm saline gargle", "Stay hydrated"],
            "first_aid": "Sit upright if coughing or breathless. Avoid smoke. Seek ER care if lips turn blue or breathing worsens.",
            "hospital_specialty": "Pulmonology / Respiratory Emergency",
            "doctor_specialties": ["Pulmonologist", "ENT Specialist", "General Physician"],
        },
        "cardiac": {
            "remedies": ["Rest immediately", "Loosen tight clothing", "Avoid heavy meals before sleep"],
            "first_aid": "Call 112/108 for severe chest pain. Do not drive yourself. Chew aspirin only if not allergic and advised.",
            "hospital_specialty": "Cardiology / Emergency Cardiac Care",
            "doctor_specialties": ["Cardiologist", "Emergency Physician"],
        },
        "gastro": {
            "remedies": ["ORS or warm water", "BRAT diet (banana, rice, apple, toast)", "Small frequent meals", "Avoid spicy/oily food"],
            "first_aid": "Stop solid food if vomiting. Sip fluids slowly. Seek care for blood in vomit/stool or severe pain.",
            "hospital_specialty": "Gastroenterology",
            "doctor_specialties": ["Gastroenterologist", "General Physician"],
        },
        "neuro": {
            "remedies": ["Dark quiet room", "Hydration", "Regular sleep schedule", "Limit screen time"],
            "first_aid": "For sudden severe headache or confusion, seek emergency care immediately.",
            "hospital_specialty": "Neurology / Mental Health",
            "doctor_specialties": ["Neurologist", "Psychiatrist", "General Physician"],
        },
        "infectious": {
            "remedies": ["ORS solution", "Stay hydrated", "Monitor temperature", "Adequate rest"],
            "first_aid": "Isolate to prevent spread. Seek urgent care for persistent high fever or bleeding.",
            "hospital_specialty": "Infectious Disease / Fever Clinic",
            "doctor_specialties": ["General Physician", "Internal Medicine Specialist"],
        },
        "endocrine": {
            "remedies": ["Balanced low-sugar meals", "Regular walking", "Monitor glucose/BP logs"],
            "first_aid": "For very high/low sugar symptoms (confusion, fainting), seek emergency care.",
            "hospital_specialty": "Endocrinology",
            "doctor_specialties": ["Endocrinologist", "General Physician"],
        },
        "dermatology": {
            "remedies": ["Gentle moisturizer", "Avoid harsh soaps", "Cool compress for itching"],
            "first_aid": "Avoid scratching. Seek care for spreading rash or facial swelling.",
            "hospital_specialty": "Dermatology",
            "doctor_specialties": ["Dermatologist", "Allergist"],
        },
        "general": {
            "remedies": ["Stay hydrated", "Adequate rest", "Balanced nutrition", "Monitor symptoms"],
            "first_aid": "Watch for worsening symptoms. Contact emergency services if condition deteriorates rapidly.",
            "hospital_specialty": "General Medicine / Multi-specialty Hospital",
            "doctor_specialties": ["General Physician", "Internal Medicine Specialist"],
        },
    }

    bundle = bundles[category]
    remedies = list(_DISEASE_REMEDIES.get(disease_name, bundle["remedies"]))
    doctors = [d for d in _DEMO_DOCTORS if any(sp in d["specialty"] for sp in bundle["doctor_specialties"])]
    if not doctors:
        doctors = _DEMO_DOCTORS[:3]

    precautions_map = {
        "respiratory": [
            "Avoid smoke, dust, and strong odors",
            "Avoid cold exposure and crowded places",
            "Monitor cough and breathing every few hours",
            "Do not ignore worsening wheezing or chest tightness",
        ],
        "cardiac": [
            "Avoid oily and high-sodium foods",
            "Avoid strenuous activity and heavy lifting",
            "Limit caffeine and alcohol until evaluated",
            "Do not ignore radiating pain or sweating",
        ],
        "gastro": [
            "Avoid spicy, oily, and street food",
            "Avoid alcohol and carbonated drinks",
            "Eat small light meals only",
            "Do not take NSAIDs on an empty stomach",
        ],
        "neuro": [
            "Avoid bright screens and loud noise",
            "Avoid skipping meals and dehydration",
            "Maintain regular sleep timing",
            "Do not drive if dizzy or confused",
        ],
        "infectious": [
            "Avoid contact with others to reduce spread",
            "Avoid untreated water and raw food",
            "Monitor temperature every 4–6 hours",
            "Do not ignore bleeding or persistent high fever",
        ],
        "endocrine": [
            "Avoid excess sugar and refined carbs",
            "Avoid missing prescribed medication doses",
            "Monitor glucose or BP as applicable",
            "Do not ignore fainting or confusion",
        ],
        "dermatology": [
            "Avoid known allergens and harsh chemicals",
            "Avoid scratching affected skin",
            "Wear loose cotton clothing",
            "Do not use unverified topical steroids",
        ],
        "general": [
            "Avoid self-medication without professional advice",
            "Avoid dehydration and poor sleep",
            "Monitor symptom changes daily",
            "Do not delay care if symptoms escalate",
        ],
    }

    consult_map = {
        "respiratory": [
            "If fever lasts more than 3 days",
            "If breathing becomes difficult or noisy",
            "If severe chest pain or bluish lips occur",
            "If cough produces blood or thick green phlegm",
        ],
        "cardiac": [
            "If chest pain lasts more than 15 minutes",
            "If pain spreads to arm, jaw, or back",
            "If sweating, nausea, or breathlessness occurs",
            "If you have known heart disease and symptoms worsen",
        ],
        "gastro": [
            "If vomiting persists beyond 24 hours",
            "If blood appears in vomit or stool",
            "If severe abdominal pain develops",
            "If signs of dehydration appear",
        ],
        "neuro": [
            "If sudden severe headache occurs",
            "If confusion, slurred speech, or weakness appears",
            "If headache follows head injury",
            "If vision changes suddenly",
        ],
        "infectious": [
            "If fever exceeds 103°F (39.4°C)",
            "If rash, bleeding, or severe weakness develops",
            "If unable to drink fluids for 12+ hours",
            "If symptoms worsen after initial improvement",
        ],
        "endocrine": [
            "If repeated dizziness or fainting occurs",
            "If extreme thirst and urination persist",
            "If glucose readings are very high or low",
            "If unexplained rapid weight change occurs",
        ],
        "dermatology": [
            "If rash spreads rapidly over the body",
            "If facial swelling or breathing difficulty occurs",
            "If fever accompanies widespread rash",
            "If infection signs (pus, heat) develop",
        ],
        "general": [
            "If fever lasts more than 3 days",
            "If symptoms worsen despite home care",
            "If severe pain or breathlessness occurs",
            "If new alarming symptoms appear",
        ],
    }

    first_aid_points_map = {
        "respiratory": [
            "Sit upright and loosen tight clothing",
            "Practice slow deep breathing",
            "Use prescribed inhaler only as directed",
            "Seek ER care if breathing worsens rapidly",
        ],
        "cardiac": [
            "Stop activity and rest immediately",
            "Sit in a comfortable supported position",
            "Call emergency services if pain is severe",
            "Do not drive yourself to hospital",
        ],
        "gastro": [
            "Sip ORS or water slowly in small amounts",
            "Rest the digestive system with light diet",
            "Apply warm compress for cramping if mild",
            "Avoid forcing food when nauseous",
        ],
        "neuro": [
            "Rest in a dark, quiet room",
            "Hydrate with water in small sips",
            "Avoid screens and loud environments",
            "Seek urgent care for sudden severe symptoms",
        ],
        "infectious": [
            "Rest and isolate from others",
            "Drink fluids frequently (ORS/water)",
            "Sponge for high fever if advised",
            "Track temperature every 4–6 hours",
        ],
        "endocrine": [
            "Check blood sugar/BP if you have a monitor",
            "Eat or drink as per your care plan",
            "Avoid skipping prescribed medicines",
            "Seek emergency care for fainting or confusion",
        ],
        "dermatology": [
            "Apply cool compress to itchy areas",
            "Avoid scratching; keep nails short",
            "Use gentle fragrance-free moisturizer",
            "Remove suspected trigger contact",
        ],
        "general": [
            "Rest properly and avoid heavy activity",
            "Stay hydrated with water or ORS",
            "Apply cold compress for fever or pain if suitable",
            "Monitor symptoms and seek help if worsening",
        ],
    }

    category_labels = {
        "respiratory": "Respiratory / ENT",
        "cardiac": "Cardiovascular",
        "gastro": "Gastroenterology",
        "neuro": "Neurology / Mental Health",
        "infectious": "Infectious Disease",
        "endocrine": "Endocrine / Metabolic",
        "dermatology": "Dermatology / Allergy",
        "general": "General Medicine",
    }

    return {
        "advice": advice,
        "remedies": remedies,
        "remedies_more": remedies + bundle["remedies"],
        "first_aid": bundle["first_aid"],
        "first_aid_points": first_aid_points_map[category],
        "precautions": precautions_map[category],
        "precautions_more": precautions_map[category],
        "consult_warnings": consult_map[category],
        "consult_more": consult_map[category],
        "hospital_specialty": bundle["hospital_specialty"],
        "doctors": doctors,
        "category": category,
        "category_label": category_labels[category],
    }


def match_risk_score(match):
    base = disease_risk_to_score(match["risk"])
    return min(100, int(base * 0.55 + match["match_percentage"] * 0.45))


def match_risk_label(risk_level):
    risk = str(risk_level).strip().lower()
    if risk == "critical":
        return "Critical Risk"
    if risk == "high":
        return "High Risk"
    if risk in ("moderate", "medium"):
        return "Moderate Risk"
    return "Low Risk"


def get_disease_card_content(match, symptoms):
    bundle = get_dynamic_healthcare_bundle(match["disease"], symptoms, match)
    score = match_risk_score(match)
    cat = bundle["category"]
    return {
        "icon": _DISEASE_ICONS.get(match["disease"], "🩺"),
        "name": match["disease"],
        "category": _DISEASE_TYPE_LABELS.get(cat, bundle["category_label"]),
        "risk_score": score,
        "risk_label": match_risk_label(match["risk"]),
        "risk_color": _risk_to_color(match["risk"]),
        "confidence": match["match_percentage"],
        "remedies": bundle["remedies"][:3],
        "remedies_more": bundle["remedies"],
        "first_aid": bundle["first_aid_points"][:3],
        "first_aid_more": bundle["first_aid_points"],
        "precautions": bundle["precautions"][:3],
        "precautions_more": bundle["precautions"],
        "consult": bundle["consult_warnings"][:3],
        "consult_more": bundle["consult_warnings"],
        "advice": bundle["advice"],
        "hospital_specialty": bundle["hospital_specialty"],
    }


def enrich_doctors_with_distance(doctors, limit=5):
    enriched = []
    for i, doc in enumerate(doctors):
        h = int(hashlib.md5(doc["name"].encode()).hexdigest()[:5], 16)
        enriched.append({
            **doc,
            "distance_km": round(0.8 + (h % 20) / 10, 1),
            "rank": i + 1,
            "years_exp": doc.get("years_exp", f"{8 + (h % 8)}+ Years Exp."),
        })
    return enriched[:limit]


def _stars_html(rating):
    full = int(float(rating))
    parts = []
    for i in range(5):
        cls = "ref-star-on" if i < full else "ref-star-off"
        parts.append(f'<span class="{cls}">★</span>')
    return "".join(parts)


def _static_map_thumb_url(lat, lon):
    return (
        "https://staticmap.openstreetmap.de/staticmap.php?"
        f"center={lat},{lon}&zoom=14&size=72x72&maptype=mapnik"
        f"&markers={lat},{lon},red-pushpin"
    )


def _avatar_url(name, seed="hosp"):
    label = "".join(c for c in name if c.isalnum())[:2].upper() or "HP"
    return (
        f"https://ui-avatars.com/api/?name={label}&background=1a2744"
        f"&color=22d3ee&size=72&bold=true"
    )


def _doctor_photo_url(name):
    parts = name.replace("Dr.", "").strip().split()
    initials = "".join(p[0] for p in parts[:2] if p) or "DR"
    return (
        f"https://ui-avatars.com/api/?name={initials}&background=2e1065"
        f"&color=c4b5fd&size=72&bold=true"
    )


def _bullets_html(items, dot_color):
    lis = "".join(
        f'<li><span class="ref-dot" style="background:{dot_color}"></span>'
        f'{html_lib.escape(item)}</li>'
        for item in items[:3]
    )
    return f'<ul class="ref-bullets">{lis}</ul>'


def _risk_tone(risk_cls):
    tones = {
        "critical": ("#ef4444", "Critical Risk"),
        "high": ("#f97316", "High Risk"),
        "moderate": ("#eab308", "Moderate Risk"),
        "low": ("#22c55e", "Low Risk"),
    }
    return tones.get(risk_cls, ("#eab308", "Moderate Risk"))


def get_primary_care_context(analysis):
    matches = dedupe_matches(analysis.get("matches") or [])
    primary = matches[0] if matches else None
    symptoms = analysis.get("symptoms") or []
    if primary:
        bundle = get_dynamic_healthcare_bundle(primary["disease"], symptoms, primary)
        return primary, bundle, symptoms
    bundle = get_dynamic_healthcare_bundle(
        analysis.get("disease_query") or "General", symptoms, None
    )
    return None, bundle, symptoms


def get_card_remedy(match):
    return _DISEASE_REMEDIES.get(match["disease"], ["Stay hydrated", "Rest", "Monitor symptoms"])[0]


def get_card_ai_blurb(match):
    matched = ", ".join(match["matched_symptoms"][:4]) or "clinical pattern"
    return (
        f"AI correlates {matched} with {match['disease']}. "
        f"Confidence {match['match_percentage']:.0f}% — {match['risk']} risk tier."
    )


def find_diseases_by_symptoms(selected_symptoms):
    if not selected_symptoms:
        return []

    selected_set = set(selected_symptoms)
    results = []

    for _, row in disease_df.iterrows():
        disease_symptoms = _parse_csv_symptoms(row["Symptoms"])
        total_disease_symptoms = len(disease_symptoms)
        if total_disease_symptoms == 0:
            continue

        matched = [s for s in disease_symptoms if s in selected_set]
        match_count = len(matched)
        if match_count == 0:
            continue

        match_percentage = (match_count / total_disease_symptoms) * 100
        results.append({
            "disease": row["Disease"],
            "risk": row["Risk"],
            "advice": row["Advice"],
            "matched_symptoms": matched,
            "match_count": match_count,
            "total_symptoms": total_disease_symptoms,
            "match_percentage": match_percentage,
        })

    results.sort(key=lambda x: x["match_percentage"], reverse=True)
    return results


def find_disease_by_name(query):
    if not query or not str(query).strip():
        return None
    q = str(query).strip().lower()
    for _, row in disease_df.iterrows():
        if q in str(row["Disease"]).lower():
            return row
    return None


def row_to_match(row, confidence=88.0):
    return {
        "disease": row["Disease"],
        "risk": row["Risk"],
        "advice": row["Advice"],
        "matched_symptoms": _parse_csv_symptoms(row["Symptoms"]),
        "match_count": len(_parse_csv_symptoms(row["Symptoms"])),
        "total_symptoms": len(_parse_csv_symptoms(row["Symptoms"])) or 1,
        "match_percentage": confidence,
    }


def assess_emergency_risk(selected_symptoms):
    if not selected_symptoms:
        return {
            "level": "LOW",
            "score": 0,
            "urgency": "Routine Monitoring",
            "action": "Select symptoms to begin emergency risk monitoring.",
            "detected": [],
            "critical_combo": False,
        }

    selected = set(selected_symptoms)
    detected = []
    score = 0

    if "Chest Pain" in selected:
        detected.append("Chest Pain")
        score += 35
    if selected & _BREATHING_SYMPTOMS:
        detected.append("Breathing Difficulty")
        score += 35
    if "Severe Weakness" in selected:
        detected.append("Severe Weakness")
        score += 28
    elif {"Weakness", "Fatigue", "Dizziness"} <= selected:
        detected.append("Severe Weakness")
        score += 22
    if "Unconsciousness" in selected:
        detected.append("Unconsciousness")
        score += 45
    if "High Fever" in selected or {"Fever", "Chills"} <= selected:
        detected.append("High Fever")
        score += 22
    elif "Fever" in selected:
        score += 10

    critical_combo = False
    if "Chest Pain" in selected and (selected & _BREATHING_SYMPTOMS):
        critical_combo = True
        score += 25
    if "Unconsciousness" in selected and (
        "Chest Pain" in selected or (selected & _BREATHING_SYMPTOMS)
    ):
        critical_combo = True
        score += 20
    if "Chest Pain" in selected and (
        "Severe Weakness" in detected or "Unconsciousness" in selected
    ):
        critical_combo = True
        score += 15
    if (selected & _BREATHING_SYMPTOMS) and "Unconsciousness" in selected:
        critical_combo = True
        score = max(score, 90)

    score = min(score, 100)

    if critical_combo or score >= 85:
        level, urgency = "CRITICAL", "🚨 Immediate Emergency"
        action = (
            "Call emergency services (112 / 108 / 911) immediately. "
            "Proceed to the nearest emergency hospital without delay."
        )
    elif score >= 60:
        level, urgency = "HIGH", "⚠️ Urgent Care Required"
        action = (
            "Visit the nearest hospital emergency department within 1 hour. "
            "Monitor vitals closely and avoid strenuous activity."
        )
    elif score >= 30:
        level, urgency = "MODERATE", "🟡 Medical Attention Soon"
        action = (
            "Schedule a doctor consultation today. Rest, hydrate, "
            "and watch for worsening symptoms."
        )
    else:
        level, urgency = "LOW", "🟢 Routine Monitoring"
        action = (
            "Continue home monitoring. Seek care if symptoms worsen "
            "or new severe symptoms appear."
        )

    return {
        "level": level,
        "score": score,
        "urgency": urgency,
        "action": action,
        "detected": detected,
        "critical_combo": critical_combo,
    }


def disease_risk_to_score(risk_level):
    risk = str(risk_level).strip().lower()
    if risk == "critical":
        return 92
    if risk == "high":
        return 72
    if risk in ("moderate", "medium"):
        return 48
    if risk == "low":
        return 22
    return 40


def compute_unified_risk(matches, emergency_assessment):
    score = emergency_assessment["score"]
    top_confidence = 0.0

    if matches:
        top = matches[0]
        top_confidence = top["match_percentage"]
        score = max(score, disease_risk_to_score(top["risk"]), int(top_confidence * 0.75))

    score = min(100, int(score))

    if score >= 85:
        level, label, emoji = "CRITICAL", "Critical Risk", "🔴"
    elif score >= 60:
        level, label, emoji = "HIGH", "High Risk", "🟠"
    elif score >= 30:
        level, label, emoji = "MODERATE", "Moderate Risk", "🟡"
    else:
        level, label, emoji = "LOW", "Low Risk", "🟢"

    explanations = {
        "CRITICAL": "Immediate medical attention is strongly advised based on symptom severity and disease correlation.",
        "HIGH": "Your symptom profile suggests significant health concern. Urgent clinical evaluation is recommended.",
        "MODERATE": "Some symptoms warrant medical follow-up. Monitor closely and consult a healthcare provider.",
        "LOW": "Current indicators suggest routine monitoring. Seek care if symptoms persist or worsen.",
    }

    return {
        "level": level,
        "label": label,
        "emoji": emoji,
        "score": score,
        "explanation": explanations[level],
        "top_confidence": top_confidence,
        "emergency": emergency_assessment,
    }


def generate_ai_explanation(matches, unified_risk, symptoms, disease_query):
    parts = []
    if symptoms:
        parts.append(
            f"Clinical correlation was performed on **{len(symptoms)}** reported symptom(s): "
            f"{', '.join(symptoms[:6])}{'...' if len(symptoms) > 6 else ''}."
        )
    if disease_query:
        parts.append(f"Manual disease lookup was initiated for **{disease_query.strip()}**.")

    if matches:
        top = matches[0]
        parts.append(
            f"The AI engine identifies **{top['disease']}** as the primary differential diagnosis "
            f"with **{top['match_percentage']:.0f}%** pattern confidence. "
            f"Associated risk tier: **{top['risk']}**."
        )
        if len(matches) > 1:
            alts = ", ".join(m["disease"] for m in matches[1:3])
            parts.append(f"Alternative considerations include: {alts}.")
    else:
        parts.append(
            "No strong disease pattern match was found in the medical dataset. "
            "Consider expanding symptom selection or consulting a physician."
        )

    parts.append(
        f"**Emergency triage status:** {unified_risk['emergency']['urgency']}. "
        f"{unified_risk['explanation']}"
    )
    return " ".join(parts)


@st.cache_resource
def get_nominatim_geolocator():
    return Nominatim(user_agent="swasthya_seva_ai_healthcare_v1")


def _extract_hospital_name(location, fallback_index):
    if getattr(location, "raw", None):
        raw = location.raw
        name = raw.get("name") or raw.get("display_name", "").split(",")[0]
        if name:
            return str(name).strip()
    if location.address:
        return location.address.split(",")[0].strip()
    return f"Healthcare Facility {fallback_index}"


def _haversine_km(lat1, lon1, lat2, lon2):
    r = 6371
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlon / 2) ** 2
    return r * 2 * math.asin(math.sqrt(a))


def _hospital_rating(name):
    h = int(hashlib.md5(name.encode()).hexdigest()[:6], 16)
    return round(3.8 + (h % 12) / 10, 1)


@st.cache_data(ttl=1800, show_spinner=False)
def search_nearby_hospitals(location_name, limit=8):
    geolocator = get_nominatim_geolocator()
    query = location_name.strip()
    try:
        city_location = geolocator.geocode(query, timeout=12)
        if not city_location:
            return None, [], "invalid_city", None

        city_label = city_location.address
        city_coords = {
            "latitude": city_location.latitude,
            "longitude": city_location.longitude,
            "label": city_label,
        }
        hospitals = []
        search_queries = [
            f"hospital, {query}",
            f"clinic, {query}",
            f"medical centre, {query}",
        ]
        seen_addresses = set()

        for search_query in search_queries:
            if len(hospitals) >= limit:
                break
            results = geolocator.geocode(search_query, exactly_one=False, limit=limit, timeout=12)
            if not results:
                continue
            if not isinstance(results, list):
                results = [results]
            for loc in results:
                address = (loc.address or "").strip()
                if not address or address in seen_addresses:
                    continue
                if loc.latitude is None or loc.longitude is None:
                    continue
                seen_addresses.add(address)
                dist = _haversine_km(
                    city_coords["latitude"], city_coords["longitude"],
                    loc.latitude, loc.longitude,
                )
                hospitals.append({
                    "name": _extract_hospital_name(loc, len(hospitals) + 1),
                    "address": address,
                    "latitude": loc.latitude,
                    "longitude": loc.longitude,
                    "distance_km": round(dist, 1),
                    "rating": _hospital_rating(_extract_hospital_name(loc, len(hospitals) + 1)),
                })
                if len(hospitals) >= limit:
                    break

        if not hospitals:
            return city_label, [], "no_hospitals", city_coords
        hospitals.sort(key=lambda h: h["distance_km"])
        return city_label, hospitals, "ok", city_coords

    except (GeocoderTimedOut, GeocoderServiceError, GeocoderUnavailable):
        return None, [], "network_error", None
    except Exception:
        return None, [], "network_error", None


def create_emergency_healthcare_map(city_coords, hospitals):
    center_lat = city_coords["latitude"]
    center_lon = city_coords["longitude"]
    hospital_map = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=13,
        tiles="CartoDB positron",
        attr="CartoDB",
    )
    folium.Marker(
        location=[center_lat, center_lon],
        popup=folium.Popup(
            f"<b>Your Location</b><br>{city_coords.get('label', 'Searched area')}",
            max_width=320,
        ),
        tooltip="Your location",
        icon=folium.Icon(color="blue", icon="info-sign"),
    ).add_to(hospital_map)

    for hospital in hospitals:
        popup_html = (
            f"<b>{hospital['name']}</b><br>"
            f"⭐ {hospital.get('rating', '—')} · {hospital.get('distance_km', '—')} km<br>"
            f"<span style='font-size:12px;'>{hospital['address']}</span>"
        )
        folium.Marker(
            location=[hospital["latitude"], hospital["longitude"]],
            popup=folium.Popup(popup_html, max_width=360),
            tooltip=hospital["name"],
            icon=folium.Icon(color="red", icon="plus-sign"),
        ).add_to(hospital_map)

    map_points = [[center_lat, center_lon]]
    map_points.extend([[h["latitude"], h["longitude"]] for h in hospitals])
    hospital_map.fit_bounds(map_points, padding=(40, 40))
    return hospital_map


# ---------------------------------------------------
# UI HELPERS
# ---------------------------------------------------

_CHART_BG = "rgba(10, 15, 26, 0)"


def _risk_to_color(risk_level):
    risk = str(risk_level).strip().lower()
    if risk == "critical":
        return "#ef4444"
    if risk == "high":
        return "#f97316"
    if risk in ("moderate", "medium"):
        return "#eab308"
    if risk == "low":
        return "#22c55e"
    return "#eab308"


def _apply_dark_chart_layout(fig, title):
    fig.update_layout(
        title=dict(text=title, font=dict(color="#e2e8f0", size=16), x=0.5, xanchor="center"),
        paper_bgcolor=_CHART_BG,
        plot_bgcolor=_CHART_BG,
        font=dict(color="#e2e8f0", family="Inter, Segoe UI, sans-serif"),
        margin=dict(l=20, r=20, t=60, b=20),
        legend=dict(font=dict(color="#e2e8f0"), bgcolor="rgba(0,0,0,0)"),
        autosize=True,
    )
    return fig


def render_section_header(title, subtitle=""):
    sub = f"<p class='section-subtitle'>{subtitle}</p>" if subtitle else ""
    st.markdown(
        f"<div class='section-header'><div class='section-header-line'></div>"
        f"<h3 class='section-title'>{title}</h3>{sub}</div>",
        unsafe_allow_html=True,
    )


def render_welcome_banner():
    st.markdown(
        """
        <div class="welcome-banner">
            <div class="welcome-accent-line"></div>
            <div class="welcome-icon-pulse">🩺</div>
            <h1 class="welcome-title">SWASTHYA SEVA AI</h1>
            <p class="welcome-tagline">Compact AI analysis • risk scoring • personalized care resources</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_disclaimer():
    st.markdown(
        """
        <div class="disclaimer-section">
            <div class="disclaimer-icon">⚕️</div>
            <div>
                <p class="disclaimer-title">Healthcare Disclaimer</p>
                <p class="disclaimer-text">
                    This platform provides healthcare awareness and assistance only
                    and is not a substitute for professional medical consultation.
                </p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_app_footer():
    st.markdown(
        """
        <footer class="app-footer">
            <p class="footer-label">Developed By</p>
            <p class="footer-name">Sambit Rath</p>
            <p class="footer-detail">IMSc ETC · BJB Autonomous College</p>
        </footer>
        """,
        unsafe_allow_html=True,
    )


def render_unified_risk_indicator(unified_risk):
    level = unified_risk["level"].lower()
    st.markdown(
        f"""
        <div class="risk-indicator risk-{level}">
            <div class="risk-indicator-top">
                <span class="risk-emoji">{unified_risk['emoji']}</span>
                <span class="risk-label">{unified_risk['label']}</span>
            </div>
            <div class="risk-score">{unified_risk['score']}%</div>
            <p class="risk-explanation">{unified_risk['explanation']}</p>
            <p class="risk-confidence">
                Top disease confidence: <strong>{unified_risk['top_confidence']:.0f}%</strong>
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_simplified_charts(matches):
    if not matches:
        return
    diseases = [m["disease"] for m in matches[:5]]
    percentages = [m["match_percentage"] for m in matches[:5]]
    colors = [_risk_to_color(m["risk"]) for m in matches[:5]]

    c1, c2 = st.columns(2)
    with c1:
        pie = go.Figure(data=[go.Pie(
            labels=diseases, values=percentages, hole=0.5,
            marker=dict(colors=colors, line=dict(color="#0E1117", width=2)),
            textinfo="label+percent", textfont=dict(size=11, color="white"),
        )])
        _apply_dark_chart_layout(pie, "Disease Distribution")
        st.plotly_chart(pie, use_container_width=True)

    with c2:
        bar_sorted = sorted(matches[:5], key=lambda x: x["match_percentage"])
        bar_fig = go.Figure(data=[go.Bar(
            x=[m["match_percentage"] for m in bar_sorted],
            y=[m["disease"] for m in bar_sorted],
            orientation="h",
            marker=dict(color=[_risk_to_color(m["risk"]) for m in bar_sorted]),
            text=[f"{m['match_percentage']:.0f}%" for m in bar_sorted],
            textposition="outside",
        )])
        bar_fig.update_layout(
            xaxis=dict(title="Confidence %", range=[0, 105], gridcolor="#374151"),
            yaxis=dict(gridcolor="#374151"),
        )
        _apply_dark_chart_layout(bar_fig, "Disease Confidence")
        st.plotly_chart(bar_fig, use_container_width=True)


def get_chatbot_response(message):
    m = message.lower().strip()
    rules = [
        (["chest pain", "heart"], (
            "**Clinical guidance:** Chest pain may indicate cardiac or respiratory conditions. "
            "If pain is severe, radiating, or accompanied by breathlessness — call **112/108** immediately. "
            "Avoid physical exertion until evaluated by a doctor."
        )),
        (["fever", "temperature"], (
            "**Clinical guidance:** For fever, rest well, stay hydrated, and monitor temperature every 4–6 hours. "
            "Paracetamol may help if not contraindicated. Seek care if fever exceeds 103°F (39.4°C) "
            "or persists beyond 3 days."
        )),
        (["anxiety", "stress", "panic"], (
            "**Clinical guidance:** Practice slow diaphragmatic breathing (4-7-8 technique). "
            "Reduce caffeine, maintain sleep hygiene, and consider counseling if symptoms persist. "
            "Professional mental health support is recommended for recurring anxiety."
        )),
        (["food", "diet", "eat"], (
            "**Clinical guidance:** A balanced diet with vegetables, whole grains, lean protein, "
            "and adequate water supports recovery. Avoid processed and spicy foods when unwell. "
            "Specific dietary needs should be discussed with a nutritionist or physician."
        )),
        (["dengue"], (
            "**Clinical guidance:** Dengue requires medical monitoring. Increase fluid intake (ORS/water), "
            "avoid aspirin/ibuprofen unless prescribed, and watch for warning signs: "
            "severe abdominal pain, persistent vomiting, or bleeding."
        )),
        (["cough", "cold"], (
            "**Clinical guidance:** Warm fluids, steam inhalation, and adequate rest help viral respiratory symptoms. "
            "Consult a doctor if cough persists beyond 2 weeks or is accompanied by high fever or blood."
        )),
    ]
    for keywords, response in rules:
        if any(k in m for k in keywords):
            return response
    return (
        "**Clinical guidance:** Thank you for your health query. Based on general medical awareness, "
        "I recommend documenting your symptoms, avoiding self-medication without advice, "
        "and consulting a qualified healthcare provider for personalized diagnosis and treatment. "
        "For emergencies, contact **112 / 108** immediately."
    )


def inject_theme():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

        .stApp {
            background: linear-gradient(165deg, #030712 0%, #0a0f1e 35%, #0f172a 70%, #0c1222 100%);
            font-family: 'Inter', 'Segoe UI', sans-serif;
            color: #e2e8f0;
        }
        .block-container {
            max-width: 1480px;
            padding-top: 0.6rem;
            padding-bottom: 1.2rem;
        }
        header[data-testid="stHeader"] { background: transparent; }
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0a0f1e 0%, #0f172a 100%) !important;
            border-right: 1px solid rgba(34, 211, 238, 0.15);
        }
        section[data-testid="stSidebar"] .stMarkdown, section[data-testid="stSidebar"] label {
            color: #cbd5e1 !important;
        }

        .welcome-banner {
            text-align: center;
            padding: 14px 18px 12px;
            margin-bottom: 10px;
            border-radius: 14px;
            background: rgba(15, 23, 42, 0.55);
            backdrop-filter: blur(12px);
            border: 1px solid rgba(34, 211, 238, 0.25);
            box-shadow: 0 0 24px rgba(34, 211, 238, 0.08), inset 0 1px 0 rgba(255,255,255,0.04);
        }
        .welcome-accent-line {
            width: 120px;
            height: 3px;
            margin: 0 auto 10px;
            border-radius: 3px;
            background: linear-gradient(90deg, transparent, #22d3ee, #a78bfa, #22d3ee, transparent);
            box-shadow: 0 0 12px rgba(34, 211, 238, 0.6);
        }
        .welcome-title {
            margin: 0;
            font-size: 1.55rem;
            font-weight: 800;
            letter-spacing: 0.04em;
            background: linear-gradient(90deg, #e2e8f0, #22d3ee, #c4b5fd);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }
        .welcome-tagline {
            color: #94a3b8;
            margin-top: 4px;
            font-size: 0.82rem;
        }
        .welcome-icon-pulse { font-size: 1.4rem; margin-bottom: 4px; }

        .section-header { margin: 10px 0 8px; }
        .section-header-line {
            width: 52px;
            height: 3px;
            margin-bottom: 6px;
            background: linear-gradient(90deg, #22d3ee, #a78bfa);
            border-radius: 2px;
            box-shadow: 0 0 8px rgba(34, 211, 238, 0.4);
        }
        .section-title { margin: 0; font-size: 1.15rem; font-weight: 700; color: #f1f5f9; }
        .section-subtitle { margin: 4px 0 0; color: #94a3b8; font-size: 0.8rem; }

        .sidebar-brand {
            text-align: center;
            padding: 14px;
            border-radius: 12px;
            background: rgba(15, 23, 42, 0.7);
            border: 1px solid rgba(34, 211, 238, 0.2);
            margin-bottom: 10px;
        }
        .sidebar-brand h2 {
            margin: 0;
            font-size: 1rem;
            color: #f1f5f9;
            font-weight: 700;
        }
        .sidebar-brand p { margin: 6px 0 0; font-size: 0.75rem; color: #94a3b8; }

        .search-panel { margin-bottom: 8px; }
        .search-panel div[data-testid="column"] {
            background: rgba(15, 23, 42, 0.65);
            backdrop-filter: blur(10px);
            border: 1px solid rgba(34, 211, 238, 0.2);
            border-radius: 14px;
            padding: 8px 10px 10px;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.2);
        }
        .search-card-header {
            font-size: 0.9rem;
            font-weight: 700;
            color: #e2e8f0;
            margin-bottom: 8px;
            padding: 10px 12px 0;
        }
        .cyber-input-wrap {
            padding: 0 12px 8px;
            border-radius: 14px;
            background: rgba(15, 23, 42, 0.65);
            border: 1px solid rgba(34, 211, 238, 0.2);
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.25);
            margin-bottom: 4px;
        }
        .grid-board-caption {
            font-size: 0.72rem;
            color: #64748b;
            padding: 0 12px 6px;
        }

        div[data-testid="column"] div[data-testid="stCheckbox"] {
            background: rgba(10, 15, 30, 0.75);
            border: 1px solid rgba(34, 211, 238, 0.22);
            border-radius: 10px;
            padding: 4px 8px;
            margin-bottom: 6px;
            transition: border-color 0.2s, box-shadow 0.2s;
        }
        div[data-testid="column"] div[data-testid="stCheckbox"]:hover {
            border-color: rgba(167, 139, 250, 0.5);
            box-shadow: 0 0 12px rgba(34, 211, 238, 0.15);
        }
        div[data-testid="stCheckbox"] label,
        div[data-testid="stCheckbox"] label span {
            color: #e2e8f0 !important;
            font-size: 0.78rem !important;
            white-space: normal !important;
            word-break: break-word;
            line-height: 1.25;
        }
        .stTextInput input {
            background: rgba(15, 23, 42, 0.9) !important;
            border: 1px solid rgba(34, 211, 238, 0.25) !important;
            color: #f1f5f9 !important;
            border-radius: 10px !important;
        }
        .stTextInput input:focus {
            border-color: #22d3ee !important;
            box-shadow: 0 0 0 1px rgba(34, 211, 238, 0.35) !important;
        }

        .analyze-btn-wrap { margin: 10px 0 14px; }
        div.analyze-btn-wrap ~ div div.stButton > button,
        div[data-testid="stButton"] > button[kind="primary"] {
            background: linear-gradient(135deg, #2563eb 0%, #7c3aed 50%, #06b6d4 100%) !important;
            color: #fff !important;
            font-weight: 700 !important;
            padding: 0.65rem 1.25rem !important;
            border-radius: 12px !important;
            border: 1px solid rgba(34, 211, 238, 0.35) !important;
            box-shadow: 0 0 20px rgba(37, 99, 235, 0.35), 0 4px 16px rgba(124, 58, 237, 0.25) !important;
            transition: transform 0.2s, box-shadow 0.2s !important;
        }
        div[data-testid="stButton"] > button[kind="primary"]:hover {
            transform: translateY(-1px);
            box-shadow: 0 0 28px rgba(34, 211, 238, 0.45), 0 6px 20px rgba(124, 58, 237, 0.35) !important;
        }

        .ref-dash-header {
            margin: 12px 0 10px;
            padding: 8px 12px;
            border-radius: 10px;
            background: rgba(15, 23, 42, 0.5);
            border-left: 3px solid #22d3ee;
        }
        .ref-dash-title {
            font-size: 1rem;
            font-weight: 700;
            color: #f1f5f9;
        }

        .disease-result-row {
            display: grid;
            grid-template-columns: minmax(140px, 1fr) minmax(130px, 0.9fr) repeat(4, minmax(120px, 1fr));
            gap: 8px;
            margin-bottom: 12px;
            align-items: stretch;
        }
        @media (max-width: 1100px) {
            .disease-result-row {
                grid-template-columns: repeat(2, 1fr);
            }
        }
        @media (max-width: 640px) {
            .disease-result-row { grid-template-columns: 1fr; }
        }

        .glass-mini {
            background: rgba(15, 23, 42, 0.72);
            backdrop-filter: blur(10px);
            border: 1px solid rgba(34, 211, 238, 0.18);
            border-radius: 12px;
            padding: 10px;
            box-shadow: 0 4px 16px rgba(0, 0, 0, 0.2);
            min-height: 100%;
        }
        .glass-mini:hover {
            border-color: rgba(167, 139, 250, 0.35);
        }
        .glass-mini-title {
            font-size: 0.72rem;
            font-weight: 700;
            color: #94a3b8;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            margin-bottom: 6px;
        }
        .disease-info-card { text-align: center; }
        .disease-icon-lg { font-size: 2.2rem; line-height: 1; margin-bottom: 4px; }
        .disease-name {
            font-size: 0.95rem;
            font-weight: 800;
            color: #f1f5f9;
            margin-bottom: 2px;
            word-break: break-word;
        }
        .disease-type {
            font-size: 0.72rem;
            color: #94a3b8;
            margin-bottom: 6px;
        }
        .category-badge {
            display: inline-block;
            padding: 3px 8px;
            border-radius: 20px;
            font-size: 0.68rem;
            font-weight: 600;
            background: rgba(34, 211, 238, 0.12);
            color: #22d3ee;
            border: 1px solid rgba(34, 211, 238, 0.3);
        }
        .risk-analysis-card { text-align: center; }
        .risk-meter {
            width: 72px;
            height: 72px;
            border-radius: 50%;
            margin: 0 auto 6px;
            display: flex;
            align-items: center;
            justify-content: center;
            background: conic-gradient(var(--risk-color) calc(var(--risk-pct) * 3.6deg), rgba(51, 65, 85, 0.5) 0);
            box-shadow: 0 0 16px rgba(34, 211, 238, 0.15);
        }
        .risk-meter-inner {
            width: 56px;
            height: 56px;
            border-radius: 50%;
            background: #0f172a;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
        }
        .risk-value { font-size: 1rem; font-weight: 800; color: #f1f5f9; }
        .risk-label-text {
            font-size: 0.62rem;
            color: #94a3b8;
            font-weight: 600;
            margin-top: 1px;
        }
        .conf-label {
            font-size: 0.72rem;
            color: #94a3b8;
            margin-bottom: 4px;
        }
        .conf-label strong { color: #22d3ee; }
        .confidence-bar {
            height: 5px;
            background: rgba(51, 65, 85, 0.6);
            border-radius: 3px;
            overflow: hidden;
        }
        .confidence-fill {
            height: 100%;
            border-radius: 3px;
            background: linear-gradient(90deg, #2563eb, #a78bfa, #22d3ee);
        }
        .content-card-title {
            font-size: 0.78rem;
            font-weight: 700;
            color: #e2e8f0;
            margin-bottom: 6px;
        }
        .bullet-list {
            margin: 0;
            padding-left: 16px;
            font-size: 0.72rem;
            color: #cbd5e1;
            line-height: 1.45;
        }
        .bullet-list li { margin-bottom: 3px; }

        .ref-facility-panel {
            padding: 10px 12px;
            border-radius: 12px;
            background: rgba(15, 23, 42, 0.65);
            border: 1px solid rgba(34, 211, 238, 0.15);
            margin-bottom: 8px;
        }
        .ref-fp-header { display: flex; align-items: flex-start; gap: 10px; }
        .ref-fp-icon {
            font-size: 1.2rem;
            width: 36px;
            height: 36px;
            display: flex;
            align-items: center;
            justify-content: center;
            border-radius: 10px;
            background: rgba(124, 58, 237, 0.2);
            border: 1px solid rgba(167, 139, 250, 0.3);
        }
        .ref-fp-title { font-size: 0.88rem; font-weight: 700; color: #f1f5f9; }
        .ref-fp-sub { font-size: 0.72rem; color: #94a3b8; margin-top: 2px; }
        .ref-fp-empty { font-size: 0.8rem; color: #64748b; padding: 8px 0; }

        .ref-hosp-row, .ref-doc-row {
            display: flex;
            align-items: center;
            gap: 10px;
            padding: 8px 10px;
            margin-bottom: 6px;
            border-radius: 10px;
            background: rgba(10, 15, 30, 0.6);
            border: 1px solid rgba(34, 211, 238, 0.12);
        }
        .ref-thumb {
            width: 40px;
            height: 40px;
            border-radius: 8px;
            object-fit: cover;
            flex-shrink: 0;
        }
        .ref-thumb.round { border-radius: 50%; }
        .ref-hosp-info, .ref-doc-info { flex: 1; min-width: 0; }
        .ref-hosp-name, .ref-doc-name {
            font-size: 0.82rem;
            font-weight: 700;
            color: #f1f5f9;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        .ref-hosp-spec, .ref-doc-spec {
            font-size: 0.7rem;
            color: #94a3b8;
        }
        .ref-hosp-rating, .ref-doc-rating { font-size: 0.7rem; color: #fbbf24; }
        .ref-star-on { color: #fbbf24; }
        .ref-star-off { color: #475569; }
        .ref-hosp-dist, .ref-doc-dist {
            text-align: right;
            font-size: 0.72rem;
            color: #22d3ee;
            flex-shrink: 0;
        }
        .ref-hosp-city { font-size: 0.65rem; color: #64748b; }
        .ref-map-thumb {
            width: 48px;
            height: 48px;
            border-radius: 8px;
            border: 1px solid rgba(34, 211, 238, 0.2);
            flex-shrink: 0;
        }

        .map-section-header {
            font-size: 0.9rem;
            font-weight: 700;
            color: #e2e8f0;
            margin: 10px 0 6px;
            padding-left: 4px;
        }
        .map-section-header span { color: #22d3ee; }
        iframe[title="streamlit_folium.st_folium"] {
            border-radius: 12px !important;
            border: 1px solid rgba(34, 211, 238, 0.25) !important;
        }
        [data-testid="stFolium"] {
            background: #1e293b !important;
            border-radius: 12px;
            overflow: hidden;
        }

        .section-separator {
            height: 1px;
            margin: 12px 0;
            background: linear-gradient(90deg, transparent, rgba(34,211,238,0.35), transparent);
        }
        .disclaimer-section {
            display: flex;
            gap: 12px;
            padding: 12px 14px;
            border-radius: 12px;
            background: rgba(15, 23, 42, 0.6);
            border: 1px solid rgba(234, 179, 8, 0.25);
            margin-top: 8px;
        }
        .disclaimer-title { font-weight: 700; color: #fbbf24; margin: 0 0 4px; font-size: 0.85rem; }
        .disclaimer-text { color: #94a3b8; margin: 0; font-size: 0.78rem; line-height: 1.4; }
        .app-footer {
            text-align: center;
            padding: 14px;
            margin-top: 8px;
            border-radius: 12px;
            background: rgba(15, 23, 42, 0.5);
            border: 1px solid rgba(34, 211, 238, 0.12);
        }
        .footer-label { font-size: 0.7rem; color: #64748b; margin: 0; }
        .footer-name { font-size: 0.95rem; font-weight: 700; color: #22d3ee; margin: 4px 0 0; }
        .footer-detail { font-size: 0.72rem; color: #94a3b8; margin: 2px 0 0; }

        .profile-card {
            padding: 20px;
            border-radius: 14px;
            text-align: center;
            background: rgba(15, 23, 42, 0.7);
            border: 1px solid rgba(34, 211, 238, 0.2);
        }
        .chatbot-container {
            padding: 12px;
            border-radius: 14px;
            background: rgba(15, 23, 42, 0.55);
            border: 1px solid rgba(34, 211, 238, 0.15);
        }
        .chat-user-bubble {
            background: rgba(37, 99, 235, 0.25);
            border: 1px solid rgba(59, 130, 246, 0.35);
            padding: 8px 12px;
            border-radius: 10px;
            margin-bottom: 6px;
            font-size: 0.85rem;
            color: #e2e8f0;
        }
        .chat-ai-bubble {
            background: rgba(15, 23, 42, 0.8);
            border: 1px solid rgba(34, 211, 238, 0.2);
            padding: 8px 12px;
            border-radius: 10px;
            margin-bottom: 10px;
            font-size: 0.85rem;
            color: #cbd5e1;
        }

        .stAlert, .stInfo, .stWarning, .stError, .stSuccess {
            border-radius: 10px;
        }
        .stCaption, p, label, .stMarkdown { color: inherit; }
        h1, h2, h3, h4 { color: #f1f5f9 !important; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def init_session_state():
    defaults = {
        "user": None,
        "analysis": None,
        "chat_history": [],
        "location": "",
        "hospital_results": None,
        "scroll_to_facilities": False,
        "facility_specialty": "",
        "show_all_diseases": False,
        "show_all_symptoms": False,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def run_analysis(disease_query, grid_diseases, selected_symptoms):
    matches = []
    if selected_symptoms:
        matches = find_diseases_by_symptoms(selected_symptoms)

    disease_names = list(grid_diseases or [])
    if disease_query and disease_query.strip():
        for part in [p.strip() for p in disease_query.replace(";", ",").split(",") if p.strip()]:
            if part not in disease_names:
                disease_names.append(part)

    for dname in disease_names:
        row, resolved = resolve_disease_row(dname)
        if row is None:
            continue
        manual = row_to_match(row, confidence=92.0)
        manual["disease"] = resolved or manual["disease"]
        matches = [manual] + [m for m in matches if m["disease"] != manual["disease"]]

    matches = dedupe_matches(matches)
    matches.sort(key=lambda x: x["match_percentage"], reverse=True)

    emergency = assess_emergency_risk(selected_symptoms or [])
    unified = compute_unified_risk(matches, emergency)
    explanation = generate_ai_explanation(
        matches, unified, selected_symptoms, disease_query
    )
    return {
        "matches": matches,
        "emergency": emergency,
        "unified": unified,
        "explanation": explanation,
        "symptoms": selected_symptoms or [],
        "disease_query": disease_query or "",
        "grid_diseases": grid_diseases or [],
    }


def render_or_divider():
    st.markdown(
        '<div class="or-divider"><span>OR</span></div>',
        unsafe_allow_html=True,
    )


def _render_selectable_grid(items, icon_map, key_prefix, show_all_key):
    """3-column checkbox grid with optional expand."""
    show_all = st.session_state.get(show_all_key, False)
    visible = items if show_all else items[:_INITIAL_GRID_VISIBLE]
    grid_selected = []
    for row_start in range(0, len(visible), _GRID_COLS):
        row_items = visible[row_start: row_start + _GRID_COLS]
        columns = st.columns(_GRID_COLS)
        for col, item in zip(columns, row_items):
            with col:
                icon = icon_map.get(item, "⚕️")
                if st.checkbox(f"{icon} {item}", key=f"{key_prefix}_{item}"):
                    grid_selected.append(item)
        for col in columns[len(row_items):]:
            with col:
                st.empty()
    if len(items) > _INITIAL_GRID_VISIBLE:
        if show_all_key == "show_all_diseases":
            label = "View Less Diseases" if show_all else "View More Diseases"
        else:
            label = "View Less Symptoms" if show_all else "View More Symptoms"
        if st.button(label, key=f"btn_{show_all_key}", use_container_width=True):
            st.session_state[show_all_key] = not show_all
            st.rerun()
    return grid_selected


def render_disease_search_section():
    st.markdown(
        '<div class="search-card-header">📋 Option 1: Search Disease</div>',
        unsafe_allow_html=True,
    )
    disease_query = st.text_input(
        "Disease search",
        placeholder="Dengue, Typhoid, Migraine",
        label_visibility="collapsed",
        key="disease_manual_input",
    )
    st.markdown(
        '<p class="grid-board-caption">Select diseases from the board below</p>',
        unsafe_allow_html=True,
    )
    diseases = get_disease_grid_list()
    grid_selected = _render_selectable_grid(
        diseases, _DISEASE_ICONS, "dis_grid", "show_all_diseases"
    )
    return disease_query, grid_selected


def render_symptom_search_section():
    st.markdown(
        '<div class="search-card-header">🗂️ Option 2: Select Symptoms</div>',
        unsafe_allow_html=True,
    )
    symptom_query = st.text_input(
        "Symptom search",
        placeholder="Fever, Headache, Nausea",
        label_visibility="collapsed",
        key="symptom_manual_input",
    )
    st.markdown(
        '<p class="grid-board-caption">Select symptoms from the board below</p>',
        unsafe_allow_html=True,
    )
    symptoms = get_symptom_board_list()
    grid_selected = _render_selectable_grid(
        symptoms, _SYMPTOM_ICONS, "sym_grid", "show_all_symptoms"
    )
    manual_parsed = parse_symptom_input(symptom_query)
    all_symptoms = list(dict.fromkeys(grid_selected + manual_parsed))
    return symptom_query, all_symptoms


def render_analyze_button():
    st.markdown('<div class="analyze-btn-wrap"></div>', unsafe_allow_html=True)
    return st.button("🔎 Analyze Symptoms", type="primary", use_container_width=True)


_PD_BADGE_LABELS = {
    "infectious": "Viral / Bacterial",
    "respiratory": "Viral / Bacterial",
    "cardiac": "Cardiovascular",
    "gastro": "Digestive",
    "neuro": "Neurological",
    "endocrine": "Metabolic",
    "dermatology": "Dermatology",
    "general": "General Medical",
}


def inject_probable_diseases_styles():
    """Scoped styles for Probable Diseases results panel only."""
    st.markdown(
        """
        <style>
        .pd-results-wrap { margin: 8px 0 10px; }
        .pd-results-header { margin-bottom: 14px; }
        .pd-results-title {
            display: flex; align-items: center; gap: 10px;
            font-size: 1.35rem; font-weight: 800; color: #f8fafc; margin: 0 0 4px;
        }
        .pd-results-title .pd-title-icon { font-size: 1.4rem; }
        .pd-results-subtitle {
            margin: 0; padding-left: 2px;
            font-size: 0.82rem; color: #94a3b8;
        }
        .pd-section-head {
            display: flex; align-items: center; gap: 10px;
            margin: 0 0 10px;
        }
        .pd-section-title {
            font-size: 1rem; font-weight: 700; color: #f1f5f9;
            display: flex; align-items: center; gap: 8px;
        }
        .pd-top-badge {
            font-size: 0.68rem; font-weight: 700;
            padding: 4px 10px; border-radius: 20px;
            background: rgba(37, 99, 235, 0.35);
            color: #93c5fd;
            border: 1px solid rgba(59, 130, 246, 0.45);
            box-shadow: 0 0 10px rgba(59, 130, 246, 0.2);
        }
        .pd-result-shell {
            background: rgba(8, 14, 28, 0.72);
            backdrop-filter: blur(14px);
            border: 1px solid rgba(34, 211, 238, 0.22);
            border-radius: 18px;
            padding: 10px;
            margin-bottom: 12px;
            box-shadow: 0 0 24px rgba(34, 211, 238, 0.06), inset 0 1px 0 rgba(255,255,255,0.04);
        }
        .pd-result-grid {
            display: grid;
            grid-template-columns: repeat(6, minmax(0, 1fr));
            gap: 8px;
            align-items: stretch;
        }
        @media (max-width: 1200px) {
            .pd-result-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
        }
        @media (max-width: 720px) {
            .pd-result-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
        }
        @media (max-width: 480px) {
            .pd-result-grid { grid-template-columns: 1fr; }
        }
        .pd-mini-card {
            background: rgba(15, 23, 42, 0.55);
            border: 1px solid rgba(148, 163, 184, 0.12);
            border-radius: 18px;
            padding: 10px 10px 8px;
            min-height: 168px;
            display: flex;
            flex-direction: column;
        }
        .pd-mini-card.pd-info {
            text-align: center;
            justify-content: center;
            border-color: rgba(34, 211, 238, 0.18);
        }
        .pd-disease-icon { font-size: 2.4rem; line-height: 1; margin-bottom: 6px; }
        .pd-disease-name {
            font-size: 1.05rem; font-weight: 800; color: #f8fafc;
            margin-bottom: 2px; word-break: break-word;
        }
        .pd-disease-cat {
            font-size: 0.72rem; color: #94a3b8; margin-bottom: 8px; line-height: 1.3;
        }
        .pd-type-badge {
            display: inline-block;
            padding: 4px 10px;
            border-radius: 20px;
            font-size: 0.65rem;
            font-weight: 600;
            color: #cbd5e1;
            background: rgba(30, 41, 59, 0.9);
            border: 1px solid rgba(148, 163, 184, 0.25);
            box-shadow: 0 0 8px rgba(34, 211, 238, 0.08);
        }
        .pd-card-head {
            display: flex; align-items: center; gap: 6px;
            font-size: 0.76rem; font-weight: 700;
            margin-bottom: 8px; white-space: nowrap;
        }
        .pd-card-head.risk { color: #c4b5fd; }
        .pd-card-head.remedies { color: #4ade80; }
        .pd-card-head.firstaid { color: #22d3ee; }
        .pd-card-head.precautions { color: #fbbf24; }
        .pd-card-head.consult { color: #a78bfa; }
        .pd-risk-body { text-align: center; flex: 1; display: flex; flex-direction: column; align-items: center; }
        .pd-risk-ring {
            width: 78px; height: 78px; border-radius: 50%;
            display: flex; align-items: center; justify-content: center;
            background: conic-gradient(var(--pd-risk-color) calc(var(--pd-risk-pct) * 3.6deg), rgba(51,65,85,0.45) 0);
            box-shadow: 0 0 14px rgba(234, 179, 8, 0.2);
            margin-bottom: 4px;
        }
        .pd-risk-inner {
            width: 60px; height: 60px; border-radius: 50%;
            background: #0b1220;
            display: flex; align-items: center; justify-content: center;
            flex-direction: column; line-height: 1.1;
        }
        .pd-risk-num {
            font-size: 1.05rem; font-weight: 800; color: #f8fafc;
        }
        .pd-risk-denom {
            font-size: 0.62rem; color: #94a3b8; font-weight: 600;
        }
        .pd-risk-status {
            font-size: 0.7rem; font-weight: 700;
            color: var(--pd-risk-color);
            margin-bottom: 4px;
        }
        .pd-conf-text {
            font-size: 0.68rem; color: #94a3b8; margin-bottom: 5px;
        }
        .pd-conf-bar {
            width: 100%; height: 4px;
            background: rgba(51, 65, 85, 0.65);
            border-radius: 4px; overflow: hidden;
            margin-top: auto;
        }
        .pd-conf-fill {
            height: 100%; border-radius: 4px;
            background: var(--pd-risk-color);
            box-shadow: 0 0 8px var(--pd-risk-color);
        }
        .pd-bullets {
            list-style: none; margin: 0; padding: 0;
            flex: 1;
        }
        .pd-bullets li {
            display: flex; align-items: flex-start; gap: 6px;
            font-size: 0.68rem; color: #cbd5e1;
            line-height: 1.35; margin-bottom: 5px;
            word-break: break-word;
        }
        .pd-dot {
            width: 5px; height: 5px; border-radius: 50%;
            margin-top: 5px; flex-shrink: 0;
            box-shadow: 0 0 6px currentColor;
        }
        .pd-disclaimer {
            display: flex; align-items: flex-start; gap: 10px;
            margin-top: 6px; padding: 10px 14px;
            border-radius: 14px;
            background: rgba(15, 23, 42, 0.65);
            border: 1px solid rgba(34, 211, 238, 0.15);
        }
        .pd-disclaimer-icon {
            color: #38bdf8; font-size: 1rem; line-height: 1.2;
        }
        .pd-disclaimer-text {
            margin: 0; font-size: 0.76rem; color: #94a3b8; line-height: 1.45;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _pd_bullets(items, dot_color):
    lis = "".join(
        f'<li><span class="pd-dot" style="background:{dot_color};color:{dot_color}"></span>'
        f"{html_lib.escape(item)}</li>"
        for item in items
    )
    return f'<ul class="pd-bullets">{lis}</ul>'


def _pd_category_subtitle(category_text):
    text = str(category_text or "General Medical Condition")
    if "/" in text:
        return text.split("/")[0].strip()
    return text


def render_horizontal_disease_card(match, symptoms, rank):
    content = get_disease_card_content(match, symptoms)
    risk_cls = str(match["risk"]).strip().lower()
    if risk_cls == "medium":
        risk_cls = "moderate"

    risk_colors = {
        "low": "#22c55e",
        "moderate": "#eab308",
        "high": "#f97316",
        "critical": "#ef4444",
    }
    risk_color = risk_colors.get(risk_cls, "#eab308")

    cat_key = infer_health_category(match["disease"], symptoms)
    badge = _PD_BADGE_LABELS.get(cat_key, "General Medical")

    risk_label = html_lib.escape(content["risk_label"])
    dname = html_lib.escape(content["name"])
    dcat_sub = html_lib.escape(_pd_category_subtitle(content["category"]))
    badge_esc = html_lib.escape(badge)
    score = content["risk_score"]
    conf = int(content["confidence"])
    icon = content["icon"]

    remedies_html = _pd_bullets(content["remedies_more"], "#4ade80")
    first_aid_html = _pd_bullets(content["first_aid_more"], "#22d3ee")
    precautions_html = _pd_bullets(content["precautions_more"], "#fbbf24")
    consult_html = _pd_bullets(content["consult_more"], "#a78bfa")

    st.markdown(
        f"""
        <div class="pd-result-shell">
            <div class="pd-result-grid">
                <div class="pd-mini-card pd-info">
                    <div class="pd-disease-icon">{icon}</div>
                    <div class="pd-disease-name">{dname}</div>
                    <div class="pd-disease-cat">{dcat_sub}</div>
                    <span class="pd-type-badge">{badge_esc}</span>
                </div>
                <div class="pd-mini-card">
                    <div class="pd-card-head risk">📊 Risk Analysis</div>
                    <div class="pd-risk-body">
                        <div class="pd-risk-ring" style="--pd-risk-color:{risk_color};--pd-risk-pct:{score};">
                            <div class="pd-risk-inner">
                                <div class="pd-risk-num">{score}<span class="pd-risk-denom">/100</span></div>
                            </div>
                        </div>
                        <div class="pd-risk-status">{risk_label}</div>
                        <div class="pd-conf-text">Confidence: {conf}%</div>
                        <div class="pd-conf-bar">
                            <div class="pd-conf-fill" style="width:{min(conf, 100)}%;"></div>
                        </div>
                    </div>
                </div>
                <div class="pd-mini-card">
                    <div class="pd-card-head remedies">🌿 Home Remedies</div>
                    {remedies_html}
                </div>
                <div class="pd-mini-card">
                    <div class="pd-card-head firstaid">💊 First Aid &amp; Care</div>
                    {first_aid_html}
                </div>
                <div class="pd-mini-card">
                    <div class="pd-card-head precautions">⚠️ Precautions</div>
                    {precautions_html}
                </div>
                <div class="pd-mini-card">
                    <div class="pd-card-head consult">👨‍⚕️ When To Consult</div>
                    {consult_html}
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_results_disclaimer():
    st.markdown(
        """
        <div class="pd-disclaimer">
            <span class="pd-disclaimer-icon">ℹ️</span>
            <p class="pd-disclaimer-text">
                This analysis is AI generated and not a substitute for professional medical advice.
                Please consult a doctor for persistent or severe symptoms.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_top5_disease_dashboard(matches, symptoms):
    matches = dedupe_matches(matches)[:5]
    if not matches:
        st.warning("No matching diseases found. Adjust symptoms or disease selection.")
        return

    inject_probable_diseases_styles()
    n = len(matches)

    st.markdown(
        """
        <div class="pd-results-wrap">
            <div class="pd-results-header">
                <h2 class="pd-results-title">
                    <span class="pd-title-icon">🩺</span> AI Disease Investigation Results
                </h2>
                <p class="pd-results-subtitle">
                    AI analysis based on symptoms and medical knowledge.
                </p>
            </div>
            <div class="pd-section-head">
                <div class="pd-section-title">🔍 Probable Diseases</div>
        """
        + f'<span class="pd-top-badge">Top {n} Result{"s" if n != 1 else ""}</span>'
        + """
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    for rank, match in enumerate(matches, start=1):
        render_horizontal_disease_card(match, symptoms, rank)

    render_results_disclaimer()


def _hospital_departments(specialty):
    if "Cardio" in specialty:
        return "Cardiology, ICU, Emergency"
    if "Pulmon" in specialty or "Respiratory" in specialty:
        return "Pulmonology, General Medicine, ICU"
    if "Gastro" in specialty:
        return "Gastroenterology, General Medicine, Surgery"
    if "Neuro" in specialty or "Mental" in specialty:
        return "Neurology, Psychiatry, General Medicine"
    if "Infectious" in specialty or "Fever" in specialty:
        return "General Medicine, ICU, Pathology"
    if "Dermat" in specialty:
        return "Dermatology, Allergy, General Medicine"
    return "General Medicine, ICU, Pathology"


def render_bottom_facility_panels(analysis):
    primary, bundle, symptoms = get_primary_care_context(analysis)
    specialty = bundle["hospital_specialty"]
    doctors = enrich_doctors_with_distance(bundle["doctors"], limit=5)
    city_display = st.session_state.location or "your area"
    if st.session_state.hospital_results and st.session_state.hospital_results.get("city_label"):
        city_display = st.session_state.hospital_results["city_label"].split(",")[0]

    st.markdown('<div id="facility-panels"></div>', unsafe_allow_html=True)

    loc_col, btn_col = st.columns([4, 1])
    with loc_col:
        location_input = st.text_input(
            "Location",
            value=st.session_state.location,
            placeholder="e.g. Bhubaneswar, Delhi, Mumbai",
            label_visibility="collapsed",
            key="facility_location",
        )
    with btn_col:
        search_clicked = st.button("Search", type="primary", use_container_width=True, key="facility_search")

    if search_clicked:
        if not location_input.strip():
            st.warning("Enter your city or area to find hospitals.")
        else:
            st.session_state.location = location_input.strip()
            with st.spinner("Searching nearby hospitals..."):
                city_label, hospitals, status, city_coords = search_nearby_hospitals(
                    location_input.strip(), limit=5
                )
            for h in hospitals:
                h["specialty"] = specialty
                h["departments"] = _hospital_departments(specialty)
            st.session_state.hospital_results = {
                "city_label": city_label,
                "hospitals": hospitals,
                "status": status,
                "city_coords": city_coords,
                "specialty": specialty,
            }
            city_display = city_label.split(",")[0] if city_label else location_input.strip()

    hr = st.session_state.hospital_results

    if hr and hr.get("status") == "ok" and hr.get("city_coords") and hr.get("hospitals"):
        st.markdown(
            '<p class="map-section-header">📍 <span>Interactive Map</span> — Nearby hospitals</p>',
            unsafe_allow_html=True,
        )
        hospital_map = create_emergency_healthcare_map(hr["city_coords"], hr["hospitals"])
        st_folium(
            hospital_map,
            width=None,
            height=380,
            use_container_width=True,
            returned_objects=[],
        )

    hosp_col, doc_col = st.columns(2, gap="small")

    with hosp_col:
        st.markdown(
            f"""
            <div class="ref-facility-panel">
                <div class="ref-fp-header">
                    <span class="ref-fp-icon purple">🏥</span>
                    <div>
                        <div class="ref-fp-title">Recommended Hospitals (Near You)</div>
                        <div class="ref-fp-sub">Top hospitals near {html_lib.escape(city_display)} for the suggested conditions.</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if not hr:
            st.markdown('<p class="ref-fp-empty">Enter location and click Search to load hospitals.</p>', unsafe_allow_html=True)
        elif hr.get("status") == "invalid_city":
            st.warning("Location not found.")
        elif hr.get("status") == "network_error":
            st.warning("Network error.")
        elif hr.get("status") == "no_hospitals":
            st.info("No hospitals found for this location.")
        elif hr.get("status") == "ok":
            rows_html = []
            for h in hr["hospitals"][:5]:
                thumb = _avatar_url(h["name"])
                map_url = _static_map_thumb_url(h["latitude"], h["longitude"])
                dept = html_lib.escape(h.get("departments", _hospital_departments(specialty)))
                spec_line = html_lib.escape(h.get("specialty", specialty).split("/")[0].strip())
                rows_html.append(
                    f"""
                    <div class="ref-hosp-row">
                        <img class="ref-thumb" src="{thumb}" alt=""/>
                        <div class="ref-hosp-info">
                            <div class="ref-hosp-name">{html_lib.escape(h['name'])}</div>
                            <div class="ref-hosp-spec">{spec_line} · {dept}</div>
                            <div class="ref-hosp-rating">{h['rating']} {_stars_html(h['rating'])}</div>
                        </div>
                        <div class="ref-hosp-dist">
                            <div>{h['distance_km']} km away</div>
                            <div class="ref-hosp-city">{html_lib.escape(city_display)}</div>
                        </div>
                        <img class="ref-map-thumb" src="{map_url}" alt="map"/>
                    </div>
                    """
                )
            st.markdown("".join(rows_html), unsafe_allow_html=True)
            if hr.get("city_coords") and hr.get("hospitals"):
                center = hr["hospitals"][0]
                all_maps = (
                    f"https://www.google.com/maps/search/?api=1&query="
                    f"hospitals+near+{city_display}"
                )
                st.link_button("📍 View on Map (All Hospitals)", all_maps, use_container_width=True)

    with doc_col:
        st.markdown(
            f"""
            <div class="ref-facility-panel">
                <div class="ref-fp-header">
                    <span class="ref-fp-icon purple">👨‍⚕</span>
                    <div>
                        <div class="ref-fp-title">Recommended Doctors (Near You)</div>
                        <div class="ref-fp-sub">Top specialists near {html_lib.escape(city_display)} for the suggested conditions.</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        for doc in doctors:
            photo = _doctor_photo_url(doc["name"])
            st.markdown(
                f"""
                <div class="ref-doc-row inline">
                    <img class="ref-thumb round" src="{photo}" alt=""/>
                    <div class="ref-doc-info">
                        <div class="ref-doc-name">{html_lib.escape(doc['name'])}</div>
                        <div class="ref-doc-spec">{html_lib.escape(doc['specialty'])} · {html_lib.escape(doc['years_exp'])}</div>
                        <div class="ref-doc-rating">{doc['rating']} {_stars_html(doc['rating'])}</div>
                    </div>
                    <div class="ref-doc-dist">
                        <div>{doc['distance_km']} km away</div>
                        <div class="ref-hosp-city">{html_lib.escape(city_display)}</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        maps_doc = f"https://www.google.com/maps/search/?api=1&query=doctors+near+{city_display}"
        st.link_button("📍 View on Map (All Doctors)", maps_doc, use_container_width=True)


# ---------------------------------------------------
# PAGE: ACCOUNT CENTER
# ---------------------------------------------------

def render_account_center():
    render_section_header("👤 Account Center", "Manage your healthcare profile")

    tab_login, tab_profile, tab_settings, tab_history, tab_reports = st.tabs([
        "Login / Signup", "Profile", "Settings", "Medical History", "Saved Reports",
    ])

    with tab_login:
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Login")
            login_email = st.text_input("Email", key="login_email", placeholder="user@email.com")
            login_pass = st.text_input("Password", type="password", key="login_pass")
            if st.button("Sign In", use_container_width=True):
                st.session_state.user = {
                    "name": "Sambit Rath",
                    "email": login_email or "sambit@example.com",
                    "role": "Patient",
                }
                st.success("Logged in successfully (demo mode).")
                st.rerun()
        with c2:
            st.subheader("Sign Up")
            su_name = st.text_input("Full Name", key="su_name")
            su_email = st.text_input("Email", key="su_email")
            su_pass = st.text_input("Password", type="password", key="su_pass")
            if st.button("Create Account", use_container_width=True):
                st.session_state.user = {
                    "name": su_name or "Healthcare User",
                    "email": su_email or "user@example.com",
                    "role": "Patient",
                }
                st.success("Account created (demo mode).")
                st.rerun()

    user = st.session_state.user
    with tab_profile:
        if user:
            st.markdown(
                f"""
                <div class="profile-card">
                    <div style="font-size:3rem;">👤</div>
                    <h3 style="margin:8px 0;color:#e2e8f0;">{user['name']}</h3>
                    <p style="color:#94a3b8;margin:0;">{user['email']}</p>
                    <p style="color:#22d3ee;margin-top:8px;">{user['role']}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button("Log Out"):
                st.session_state.user = None
                st.rerun()
        else:
            st.info("Please log in from the **Login / Signup** tab.")

    with tab_settings:
        st.toggle("Email health alerts", value=True)
        st.toggle("Emergency notifications", value=True)
        st.selectbox("Preferred language", ["English", "Hindi", "Odia"])
        st.selectbox("Region", ["Odisha", "India — National", "International"])

    with tab_history:
        st.info("📋 **Medical History** — Placeholder for past consultations, diagnoses, and prescriptions.")
        st.dataframe(
            pd.DataFrame({
                "Date": ["2026-01-12", "2025-11-03"],
                "Visit": ["General Checkup", "Fever Consultation"],
                "Notes": ["Normal vitals", "Viral fever — rest advised"],
            }),
            use_container_width=True,
            hide_index=True,
        )

    with tab_reports:
        st.info("📁 **Saved Reports** — Placeholder for lab reports and AI analysis exports.")
        st.caption("Reports from Disease Investigation analyses will appear here after export is enabled.")


# ---------------------------------------------------
# PAGE: DISEASE INVESTIGATION
# ---------------------------------------------------

def render_disease_investigation():
    render_section_header(
        "🩺 Disease Investigation",
        "Select a disease or symptoms, then run AI analysis",
    )

    st.markdown('<div class="search-panel">', unsafe_allow_html=True)
    col1, col2 = st.columns(2, gap="small")
    with col1:
        disease_query, grid_diseases = render_disease_search_section()
    with col2:
        _, selected_symptoms = render_symptom_search_section()
    analyze_clicked = render_analyze_button()

    if analyze_clicked:
        has_input = (
            bool(disease_query and disease_query.strip())
            or bool(grid_diseases)
            or bool(selected_symptoms)
        )
        if not has_input:
            st.warning("Select a disease, enter a search term, or choose at least one symptom.")
        else:
            with st.spinner("Running AI disease investigation analysis..."):
                time.sleep(0.5)
                st.session_state.analysis = run_analysis(
                    disease_query, grid_diseases, selected_symptoms
                )
                st.session_state.hospital_results = None

    analysis = st.session_state.analysis
    if not analysis:
        st.info("Complete **Option 1** and/or **Option 2**, then click **🔎 Analyze Symptoms**.")
        return

    if analysis["emergency"]["level"] == "CRITICAL" or analysis["emergency"]["critical_combo"]:
        st.error(f"🚨 **CRITICAL ALERT** — {analysis['emergency']['action']}")
    else:
        st.caption(analysis["explanation"])

    render_top5_disease_dashboard(analysis["matches"], analysis["symptoms"])

    st.markdown('<div class="section-separator"></div>', unsafe_allow_html=True)
    render_bottom_facility_panels(analysis)


# ---------------------------------------------------
# PAGE: AI HEALTH CHAT (UI)
# ---------------------------------------------------

def inject_health_chat_styles():
    """Scoped styles for AI Health Chat section only."""
    st.markdown(
        """
        <style>
        .hc-glass-panel {
            background: rgba(8, 14, 28, 0.78);
            backdrop-filter: blur(14px);
            border: 1px solid rgba(34, 211, 238, 0.22);
            border-radius: 18px;
            padding: 14px;
            margin: 8px 0 12px;
            box-shadow: 0 0 28px rgba(34, 211, 238, 0.07), inset 0 1px 0 rgba(255,255,255,0.04);
        }
        .hc-input-hint {
            font-size: 0.72rem;
            color: #64748b;
            margin: 0 0 8px 2px;
        }
        div[data-testid="stForm"] {
            margin-bottom: 0;
            padding: 12px 14px 10px;
            background: rgba(8, 14, 28, 0.78);
            backdrop-filter: blur(14px);
            border: 1px solid rgba(34, 211, 238, 0.22);
            border-bottom: none;
            border-radius: 18px 18px 0 0;
            box-shadow: 0 0 20px rgba(34, 211, 238, 0.05);
        }
        .hc-history-panel {
            margin-top: 0 !important;
            padding-top: 0 !important;
            border-top: none !important;
            border-radius: 0 0 18px 18px !important;
        }
        div[data-testid="stForm"] .stTextInput input {
            background: rgba(15, 23, 42, 0.92) !important;
            border: 1px solid rgba(34, 211, 238, 0.3) !important;
            border-radius: 12px !important;
            color: #f1f5f9 !important;
            min-height: 42px;
        }
        div[data-testid="stForm"] div.stButton > button {
            min-height: 42px;
            border-radius: 12px !important;
            font-weight: 700 !important;
        }
        .hc-history-scroll {
            max-height: 420px;
            overflow-y: auto;
            padding: 10px 8px;
            border-radius: 14px;
            background: rgba(3, 7, 18, 0.55);
            border: 1px solid rgba(34, 211, 238, 0.12);
            scrollbar-width: thin;
            scrollbar-color: rgba(34, 211, 238, 0.35) transparent;
        }
        .hc-history-scroll::-webkit-scrollbar { width: 6px; }
        .hc-history-scroll::-webkit-scrollbar-thumb {
            background: rgba(34, 211, 238, 0.35);
            border-radius: 6px;
        }
        .hc-empty-state {
            text-align: center;
            padding: 36px 16px;
            color: #64748b;
            font-size: 0.82rem;
            line-height: 1.5;
        }
        .hc-empty-state .hc-empty-icon { font-size: 2rem; margin-bottom: 8px; opacity: 0.7; }
        .hc-msg-row {
            display: flex;
            margin-bottom: 14px;
            clear: both;
        }
        .hc-msg-row.user { justify-content: flex-end; }
        .hc-msg-row.ai { justify-content: flex-start; }
        .hc-user-bubble {
            max-width: 78%;
            padding: 10px 14px;
            border-radius: 16px 16px 4px 16px;
            background: linear-gradient(135deg, rgba(37, 99, 235, 0.45), rgba(6, 182, 212, 0.35));
            border: 1px solid rgba(34, 211, 238, 0.45);
            box-shadow: 0 0 16px rgba(34, 211, 238, 0.2);
            color: #f8fafc;
            font-size: 0.84rem;
            line-height: 1.45;
            word-break: break-word;
        }
        .hc-user-label {
            font-size: 0.65rem;
            font-weight: 700;
            color: #7dd3fc;
            margin-bottom: 4px;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }
        .hc-ai-card {
            max-width: 92%;
            display: flex;
            gap: 10px;
            align-items: flex-start;
        }
        .hc-ai-avatar {
            width: 36px;
            height: 36px;
            border-radius: 12px;
            flex-shrink: 0;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.1rem;
            background: rgba(124, 58, 237, 0.25);
            border: 1px solid rgba(167, 139, 250, 0.35);
            box-shadow: 0 0 12px rgba(167, 139, 250, 0.2);
        }
        .hc-ai-body {
            flex: 1;
            min-width: 0;
            padding: 10px 12px;
            border-radius: 16px 16px 16px 4px;
            background: rgba(15, 23, 42, 0.85);
            border: 1px solid rgba(148, 163, 184, 0.15);
            box-shadow: 0 4px 16px rgba(0, 0, 0, 0.25);
        }
        .hc-ai-name {
            font-size: 0.68rem;
            font-weight: 700;
            color: #a78bfa;
            margin-bottom: 8px;
            letter-spacing: 0.04em;
        }
        .hc-ai-section {
            margin-bottom: 10px;
        }
        .hc-ai-section:last-child { margin-bottom: 0; }
        .hc-sec-title {
            font-size: 0.74rem;
            font-weight: 700;
            margin-bottom: 4px;
            display: flex;
            align-items: center;
            gap: 6px;
        }
        .hc-sec-title.concern { color: #22d3ee; }
        .hc-sec-title.advice { color: #4ade80; }
        .hc-sec-title.emergency { color: #f87171; }
        .hc-sec-title.consult { color: #c4b5fd; }
        .hc-sec-body {
            font-size: 0.78rem;
            color: #cbd5e1;
            line-height: 1.5;
            margin: 0;
            padding-left: 2px;
        }
        .hc-sec-body ul {
            margin: 4px 0 0;
            padding-left: 16px;
        }
        .hc-sec-body li { margin-bottom: 4px; }
        .hc-sec-body.emergency {
            color: #fecaca;
            background: rgba(239, 68, 68, 0.1);
            border-left: 3px solid #ef4444;
            padding: 6px 8px;
            border-radius: 0 8px 8px 0;
        }
        .hc-examples {
            font-size: 0.72rem;
            color: #64748b;
            margin: 8px 2px 0;
        }
        .hc-clear-wrap { margin-top: 8px; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _strip_chat_markdown(text):
    cleaned = re.sub(r"\*\*([^*]+)\*\*", r"\1", str(text or ""))
    cleaned = cleaned.replace("**Clinical guidance:**", "").replace("Clinical guidance:", "")
    return cleaned.strip()


def format_chat_response_html(raw_response):
    """UI-only formatter: structures backend text into readable medical sections."""
    text = _strip_chat_markdown(raw_response)
    if not text:
        return '<p class="hc-sec-body">No guidance available. Please try rephrasing your question.</p>'

    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    if not sentences:
        sentences = [text]

    emergency_kw = ("112", "108", "911", "emergency", "immediately", "without delay", "urgent")
    consult_kw = ("consult", "doctor", "physician", "seek care", "healthcare provider", "hospital", "evaluated")

    concern, advice, emergency, consult = [], [], [], []

    for sentence in sentences:
        lower = sentence.lower()
        if any(k in lower for k in emergency_kw):
            emergency.append(sentence)
        elif any(k in lower for k in consult_kw):
            consult.append(sentence)
        elif not concern:
            concern.append(sentence)
        else:
            advice.append(sentence)

    if not advice and concern and len(concern) > 1:
        advice = concern[1:]
        concern = concern[:1]
    if not concern and advice:
        concern = [advice.pop(0)] if advice else ["General health guidance based on your query."]
    if not concern:
        concern = [text]
    if not advice:
        advice = [s for s in sentences if s not in concern + emergency + consult] or concern[:]

    def _section(title, css_class, icon, items, body_class=""):
        if not items:
            return ""
        body_cls = f"hc-sec-body {body_class}".strip()
        if len(items) == 1:
            body_html = f'<p class="{body_cls}">{html_lib.escape(items[0])}</p>'
        else:
            lis = "".join(f"<li>{html_lib.escape(item)}</li>" for item in items)
            body_html = f'<div class="{body_cls}"><ul>{lis}</ul></div>'
        return (
            f'<div class="hc-ai-section">'
            f'<div class="hc-sec-title {css_class}">{icon} {title}</div>'
            f"{body_html}</div>"
        )

    parts = [
        _section("Possible Concern", "concern", "🩺", concern[:2]),
        _section("Basic Advice", "advice", "💊", advice[:4]),
        _section("Emergency Warning", "emergency", "⚠️", emergency, "emergency"),
        _section("When To Consult Doctor", "consult", "👨‍⚕️", consult[:3]),
    ]
    return "".join(p for p in parts if p)


def _render_chat_history_html(history):
    if not history:
        return (
            '<div class="hc-empty-state">'
            '<div class="hc-empty-icon">💬</div>'
            "<p><strong>Start a conversation</strong></p>"
            "<p>Ask about symptoms, diet, fever, anxiety, or emergency guidance.</p>"
            "</div>"
        )

    blocks = []
    for entry in history:
        user_text = html_lib.escape(entry.get("user", ""))
        ai_html = format_chat_response_html(entry.get("ai", ""))
        blocks.append(
            f'<div class="hc-msg-row user">'
            f'<div class="hc-user-bubble">'
            f'<div class="hc-user-label">You</div>{user_text}</div></div>'
            f'<div class="hc-msg-row ai">'
            f'<div class="hc-ai-card">'
            f'<div class="hc-ai-avatar">🤖</div>'
            f'<div class="hc-ai-body">'
            f'<div class="hc-ai-name">Swasthya AI Assistant</div>'
            f"{ai_html}</div></div></div>"
        )
    return "".join(blocks)


def render_ai_health_chat():
    render_section_header(
        "🤖 AI Health Chat",
        "Ask health questions in natural language",
    )

    inject_health_chat_styles()

    st.markdown(
        '<p class="hc-input-hint">Type your health question below and press Send</p>',
        unsafe_allow_html=True,
    )

    with st.form("hc_chat_form", clear_on_submit=True):
        input_col, send_col = st.columns([5, 1], gap="small")
        with input_col:
            user_message = st.text_input(
                "Health question",
                placeholder="e.g. I have chest pain, fever, or anxiety...",
                label_visibility="collapsed",
                key="hc_chat_input",
            )
        with send_col:
            submitted = st.form_submit_button("Send", type="primary", use_container_width=True)

    if submitted and user_message and user_message.strip():
        with st.spinner("Generating AI health response..."):
            time.sleep(0.4)
            response = get_chatbot_response(user_message)
        st.session_state.chat_history.append({
            "user": user_message.strip(),
            "ai": response,
        })
        st.rerun()

    history_html = _render_chat_history_html(st.session_state.chat_history)
    st.markdown(
        f'<div class="hc-glass-panel hc-history-panel">'
        f'<div class="hc-history-scroll">{history_html}</div></div>',
        unsafe_allow_html=True,
    )

    if not st.session_state.chat_history:
        st.markdown(
            '<p class="hc-examples">Examples: <em>I have chest pain</em> · '
            "<em>What helps fever?</em> · <em>What foods reduce anxiety?</em></p>",
            unsafe_allow_html=True,
        )

    if st.session_state.chat_history and st.button("Clear Chat", key="hc_clear_chat"):
        st.session_state.chat_history = []
        st.rerun()


# ---------------------------------------------------
# APP ENTRY
# ---------------------------------------------------

inject_theme()
init_session_state()

with st.sidebar:
    st.markdown(
        """
        <div class="sidebar-brand">
            <h2>🩺 SWASTHYA SEVA AI</h2>
            <p>Viva-Ready Healthcare Assistant</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    selected = option_menu(
        menu_title="Navigation",
        options=["Account Center", "Disease Investigation", "AI Health Chat"],
        icons=["person-circle", "search-heart", "chat-dots"],
        menu_icon="heart-pulse",
        default_index=1,
        styles={
            "container": {"padding": "0", "background-color": "transparent"},
            "nav-link": {
                "font-size": "13px",
                "color": "#94a3b8",
                "background-color": "rgba(15,23,42,0.5)",
                "border-radius": "8px",
                "margin": "2px 0",
            },
            "nav-link-selected": {
                "background-color": "rgba(34,211,238,0.18)",
                "color": "#22d3ee",
                "border": "1px solid rgba(34,211,238,0.35)",
            },
            "icon": {"color": "#22d3ee"},
            "icon-selected": {"color": "#a78bfa"},
        },
    )

render_welcome_banner()

if selected == "Account Center":
    render_account_center()
elif selected == "Disease Investigation":
    render_disease_investigation()
elif selected == "AI Health Chat":
    render_ai_health_chat()

st.markdown("<hr style='border-color:rgba(56,189,248,0.15);margin:32px 0;'>", unsafe_allow_html=True)
render_disclaimer()
render_app_footer()
