from django.shortcuts import render
from django.contrib.auth.decorators import login_required
import plotly.express as px
import plotly.io as pio

from .utils import get_dashboard_data


@login_required
def dashboard(request):

    selected_state = request.GET.get('state', 'All')
    bundle = get_dashboard_data(selected_state)
    df = bundle['data']
    metadata = bundle['metadata']
    summary = bundle['summary']
    risk_counts = bundle['risk_counts']
    top_density = bundle['top_density']
    top_risk = bundle['top_risk']

    district_col = metadata['district_col']
    state_col = metadata['state_col']

    bar_fig = px.bar(
        top_density,
        x=district_col,
        y='population_density',
        color='risk_level',
        title='Top High-Density Regions',
        labels={district_col: 'District', 'population_density': 'Population Density'},
        category_orders={'risk_level': ['High', 'Medium', 'Low']},
        color_discrete_map={'High': '#dc2626', 'Medium': '#f59e0b', 'Low': '#16a34a'},
    )
    bar_fig.update_layout(
        template='plotly_white',
        height=420,
        margin=dict(l=20, r=20, t=60, b=20),
        plot_bgcolor='rgba(0,0,0,0)',
        paper_bgcolor='rgba(0,0,0,0)',
        font=dict(color='#0f172a', size=12),
        title_font=dict(color='#0f172a', size=14),
    )

    scatter_fig = px.scatter(
        df,
        x='population_density',
        y='housing_ratio',
        color='risk_level',
        size='housing_stress_index',
        hover_name=district_col,
        hover_data={state_col: True, 'population_density': ':.2f', 'housing_ratio': ':.3f', 'housing_stress_index': ':.2f'},
        title='Density vs Housing Ratio',
        category_orders={'risk_level': ['High', 'Medium', 'Low']},
        color_discrete_map={'High': '#dc2626', 'Medium': '#f59e0b', 'Low': '#16a34a'},
    )
    scatter_fig.update_layout(
        template='plotly_white',
        height=420,
        margin=dict(l=20, r=20, t=60, b=20),
        plot_bgcolor='rgba(0,0,0,0)',
        paper_bgcolor='rgba(0,0,0,0)',
        font=dict(color='#0f172a', size=12),
        title_font=dict(color='#0f172a', size=14),
    )

    pie_fig = px.pie(
        names=risk_counts.index.tolist(),
        values=risk_counts.values.tolist(),
        title='Risk Distribution',
        color=risk_counts.index.tolist(),
        color_discrete_map={'High': '#dc2626', 'Medium': '#f59e0b', 'Low': '#16a34a'},
    )
    pie_fig.update_layout(
        height=480,
        margin=dict(l=20, r=20, t=60, b=20),
        font=dict(color='#0f172a', size=12),
        title_font=dict(color='#0f172a', size=14),
    )
    pie_fig.update_traces(textposition='auto', textinfo='percent+label')

    table_cols = [state_col, district_col, 'population_density', 'housing_ratio', 'housing_stress_index', 'risk_level', 'migration_trend', 'insight']
    top_risk_cols = [state_col, district_col, 'population_density', 'housing_ratio', 'housing_stress_index', 'risk_level', 'migration_trend']

    context = {
        'selected_state': selected_state,
        'states': bundle['states'],
        'summary': summary,
        'metadata': metadata,
        'table_rows': df[table_cols].to_dict('records'),
        'top_risk_rows': top_risk[top_risk_cols].to_dict('records'),
        'bar_chart': pio.to_html(bar_fig, full_html=False, include_plotlyjs='cdn'),
        'scatter_chart': pio.to_html(scatter_fig, full_html=False, include_plotlyjs=False),
        'pie_chart_json': pie_fig.to_json(),
        'state_col': state_col,
        'district_col': district_col,
    }
    return render(request, 'analytics/dashboard.html', context)
