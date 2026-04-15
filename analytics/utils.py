from __future__ import annotations
from functools import lru_cache
from pathlib import Path
import re

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_PATH = BASE_DIR / 'data' / 'population_housing_dataset.csv'


def normalize_name(name: str) -> str:
    return re.sub(r'[^a-z0-9]+', '_', str(name).strip().lower()).strip('_')


def find_best_column(columns, include_terms, exclude_terms=None):
    exclude_terms = exclude_terms or []
    candidates = []
    for col in columns:
        norm = normalize_name(col)
        if all(term in norm for term in include_terms) and not any(term in norm for term in exclude_terms):
            score = sum(norm.count(term) for term in include_terms)
            bonus = 3 if 'total' in norm else 0
            penalty = 2 if any(x in norm for x in ['male', 'female', 'urban', 'rural', 'slum', 'excluding']) else 0
            candidates.append((score + bonus - penalty, col))
    if not candidates:
        return None
    candidates.sort(reverse=True)
    return candidates[0][1]


def find_label_column(df: pd.DataFrame, keywords):
    candidates = []
    for col in df.columns:
        norm = normalize_name(col)
        if all(term in norm for term in keywords) and not any(x in norm for x in ['code', 'geocode', 'id']):
            dtype_bonus = 5 if str(df[col].dtype) == 'object' else 0
            exact_bonus = 5 if norm in {'division', 'district', 'state', 'region'} else 0
            candidates.append((dtype_bonus + exact_bonus, col))
    if not candidates:
        return None
    candidates.sort(reverse=True)
    return candidates[0][1]


def find_exact_or_best(columns, exact_names, include_terms, exclude_terms=None):
    normalized = {normalize_name(c): c for c in columns}
    for name in exact_names:
        if name in normalized:
            return normalized[name]
    return find_best_column(columns, include_terms, exclude_terms)


def detect_columns(df: pd.DataFrame) -> dict:
    columns = list(df.columns)
    detected = {
        'state': find_label_column(df, ['division']) or find_label_column(df, ['state']) or columns[0],
        'district': find_label_column(df, ['district']) or find_label_column(df, ['region']) or columns[1],
        'population': find_exact_or_best(columns, ['population_total'], ['population', 'total'], exclude_terms=['male', 'female', 'urban', 'rural', 'slum']),
        'households': find_exact_or_best(columns, ['household_total'], ['household', 'total'], exclude_terms=['urban', 'rural', 'slum', 'excluding']) or find_best_column(columns, ['household']) or find_best_column(columns, ['hh']),
        'area': find_best_column(columns, ['area']),
    }
    missing = [k for k, v in detected.items() if v is None and k in ('population', 'households', 'district')]
    if missing:
        raise ValueError(f"Could not automatically detect required columns: {', '.join(missing)}")
    return detected


def coerce_numeric(series: pd.Series, fill_value=None) -> pd.Series:
    cleaned = pd.to_numeric(series, errors='coerce')
    if fill_value is None:
        fill_value = cleaned.median() if cleaned.notna().any() else 0
    return cleaned.fillna(fill_value)


def generate_realistic_area(population: pd.Series, households: pd.Series) -> pd.Series:
    avg_household_size = (population / households.replace(0, np.nan)).replace([np.inf, -np.inf], np.nan)
    avg_household_size = avg_household_size.fillna(avg_household_size.median()).clip(3.2, 6.5)
    base_area = (population / 4200.0).pow(0.92) * 18
    household_adjustment = (avg_household_size / avg_household_size.median()).fillna(1.0)
    generated_area = (base_area * household_adjustment).clip(lower=35, upper=4500)
    return generated_area.round(2)


def classify_risk(density: float, housing_ratio: float, density_q1: float, density_q2: float, density_q3: float) -> str:
    if density >= density_q3 and housing_ratio < 0.22:
        return 'High'
    if density >= density_q2 or housing_ratio < 0.28:
        return 'Medium'
    return 'Low'


def infer_migration(density: float, density_q1: float, density_q3: float) -> str:
    if density >= density_q3:
        return 'In-migration'
    if density <= density_q1:
        return 'Out-migration'
    return 'Stable movement'


def generate_insight(risk: str, density: float, housing_ratio: float, stress_index: float, avg_density: float) -> str:
    if risk == 'High':
        if housing_ratio < 0.18:
            return 'This region is overcrowded and facing housing shortages, suggesting urgent pressure on urban infrastructure and residential supply.'
        return 'High density and strained housing availability indicate strong inward movement and the need for faster housing expansion.'
    if risk == 'Medium':
        if density > avg_density:
            return 'Moderate growth with manageable infrastructure, but housing and service capacity should be monitored closely.'
        return 'This district shows controlled urban growth with moderate settlement pressure and room for proactive planning.'
    return 'Stable region with balanced housing conditions and relatively lower settlement pressure, making it suitable for steady long-term planning.'


@lru_cache(maxsize=4)
def load_processed_dataset() -> tuple[pd.DataFrame, dict]:
    df = pd.read_csv(DATASET_PATH)
    df.columns = [str(col).strip() for col in df.columns]
    df = df.drop_duplicates().copy()

    detected = detect_columns(df)

    state_col = detected['state']
    district_col = detected['district']
    population_col = detected['population']
    households_col = detected['households']
    area_col = detected['area']

    df[state_col] = df[state_col].fillna('Unknown').astype(str).str.strip()
    df[district_col] = df[district_col].fillna('Unknown').astype(str).str.strip()

    df[population_col] = coerce_numeric(df[population_col])
    df[households_col] = coerce_numeric(df[households_col])

    if area_col and area_col in df.columns:
        df[area_col] = coerce_numeric(df[area_col], fill_value=np.nan).replace(0, np.nan)
        df['Area_Final'] = df[area_col].fillna(generate_realistic_area(df[population_col], df[households_col]))
        area_source = f"dataset column '{area_col}' with generated fallback"
    else:
        df['Area_Final'] = generate_realistic_area(df[population_col], df[households_col])
        area_source = 'generated area values (dataset area column not found)'

    df['Population_Final'] = df[population_col].clip(lower=1)
    df['Households_Final'] = df[households_col].clip(lower=1)

    df['population_density'] = (df['Population_Final'] / df['Area_Final']).replace([np.inf, -np.inf], np.nan).fillna(0).round(2)
    df['housing_ratio'] = (df['Households_Final'] / df['Population_Final']).replace([np.inf, -np.inf], np.nan).fillna(0).clip(0, 1).round(4)
    df['housing_stress_index'] = (df['population_density'] * (1 - df['housing_ratio'])).round(2)

    density_q1 = df['population_density'].quantile(0.25)
    density_q2 = df['population_density'].quantile(0.50)
    density_q3 = df['population_density'].quantile(0.75)
    avg_density = df['population_density'].mean()

    df['risk_level'] = df.apply(
        lambda row: classify_risk(row['population_density'], row['housing_ratio'], density_q1, density_q2, density_q3), axis=1
    )
    df['migration_trend'] = df['population_density'].apply(lambda x: infer_migration(x, density_q1, density_q3))
    df['insight'] = df.apply(
        lambda row: generate_insight(row['risk_level'], row['population_density'], row['housing_ratio'], row['housing_stress_index'], avg_density),
        axis=1,
    )

    df['risk_rank'] = df['risk_level'].map({'High': 3, 'Medium': 2, 'Low': 1})
    df = df.sort_values(['risk_rank', 'housing_stress_index', 'population_density'], ascending=[False, False, False])

    metadata = {
        'state_col': state_col,
        'district_col': district_col,
        'population_col': population_col,
        'households_col': households_col,
        'area_source': area_source,
        'rows': int(len(df)),
        'correlation_density_housing': round(float(df['population_density'].corr(df['housing_ratio'])), 4) if len(df) > 1 else 0.0,
    }
    return df, metadata


def get_dashboard_data(selected_state: str | None = None) -> dict:
    df, metadata = load_processed_dataset()
    filtered = df.copy()

    if selected_state and selected_state != 'All':
        filtered = filtered[filtered[metadata['state_col']] == selected_state].copy()

    if filtered.empty:
        filtered = df.copy()

    risk_counts = filtered['risk_level'].value_counts().reindex(['High', 'Medium', 'Low'], fill_value=0)
    top_density = filtered.nlargest(10, 'population_density')
    top_risk = filtered.sort_values(['risk_rank', 'housing_stress_index', 'population_density'], ascending=[False, False, False]).head(5)

    summary = {
        'total_regions': int(len(filtered)),
        'avg_density': round(float(filtered['population_density'].mean()), 2),
        'avg_housing_ratio': round(float(filtered['housing_ratio'].mean()), 3),
        'high_risk_count': int((filtered['risk_level'] == 'High').sum()),
        'correlation_density_housing': round(float(filtered['population_density'].corr(filtered['housing_ratio'])), 4) if len(filtered) > 1 else 0.0,
    }

    return {
        'data': filtered,
        'metadata': metadata,
        'summary': summary,
        'risk_counts': risk_counts,
        'top_density': top_density,
        'top_risk': top_risk,
        'states': ['All'] + sorted(df[metadata['state_col']].dropna().astype(str).unique().tolist()),
    }
