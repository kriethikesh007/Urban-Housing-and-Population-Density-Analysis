# Urban Housing and Population Density Analysis System

A production-ready Django dashboard for urban planning analytics using a real uploaded CSV dataset.

## Features

- Dynamic CSV loading with Pandas
- Automatic column detection for:
  - division/state
  - district/region
  - population
  - households/housing
  - area
- Safe dataset cleaning:
  - duplicate removal
  - missing value handling
  - type safety checks
- Derived metrics:
  - Population Density = population / area
  - Housing Ratio = households / population
  - Housing Stress Index = density * (1 - housing_ratio)
- Dynamic intelligence:
  - Risk classification
  - Migration inference
  - District-level human-readable insight generation
- Interactive Plotly dashboard
- Filter by division/state
- Top 5 high-risk regions
- Density-housing correlation

## Project Structure

```text
urban_housing_density_analysis/
├── manage.py
├── requirements.txt
├── README.md
├── data/
│   └── population_housing_dataset.csv
├── analytics/
│   ├── apps.py
│   ├── urls.py
│   ├── views.py
│   ├── utils.py
│   ├── templates/
│   │   └── analytics/
│   │       └── dashboard.html
│   └── templatetags/
│       └── dict_extras.py
└── urban_housing_density_analysis/
    ├── settings.py
    ├── urls.py
    ├── wsgi.py
    └── asgi.py
```

## How to Run

### 1) Create and activate virtual environment

**Windows (PowerShell):**
```powershell
python -m venv venv
venv\Scripts\Activate.ps1
```

If PowerShell blocks activation:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
venv\Scripts\Activate.ps1
```

### 2) Install dependencies
```powershell
pip install -r requirements.txt
```

### 3) Run migrations
```powershell
python manage.py migrate
```

### 4) Start the server
```powershell
python manage.py runserver
```

### 5) Open in browser
```text
http://127.0.0.1:8000/
```

## Logic Notes

- If an area column is not found in the dataset, the system generates realistic district-scale area estimates automatically.
- Risk rules are data-driven:
  - **High**: high density + low housing ratio
  - **Medium**: moderate density or slightly stressed housing
  - **Low**: balanced
- Migration is inferred from density:
  - high density → in-migration
  - low density → out-migration

## Hackathon Pitch Angle

This system helps governments quickly identify:
- overcrowded districts
- housing stress hotspots
- regions likely experiencing inward migration
- areas where infrastructure planning should be prioritized
