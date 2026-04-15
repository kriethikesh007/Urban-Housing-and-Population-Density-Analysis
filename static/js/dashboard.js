function waitForPlotly(callback, attempts = 0) {
  if (window.Plotly) {
    callback();
  } else if (attempts < 50) {
    setTimeout(() => waitForPlotly(callback, attempts + 1), 100);
  }
}

function updatePlotlyChartsTheme() {
  if (!window.Plotly) return;
  
  const isDark = document.body.classList.contains('dark-mode');
  const textColor = isDark ? '#e2e8f0' : '#0f172a';
  
  document.querySelectorAll('.js-plotly-plot').forEach(plotDiv => {
    const relayout = {
      'font.color': textColor,
      'title.font.color': textColor,
      'xaxis.tickfont.color': textColor,
      'yaxis.tickfont.color': textColor,
      'legend.font.color': textColor,
      'paper_bgcolor': 'rgba(0,0,0,0)',
      'plot_bgcolor': 'rgba(0,0,0,0)',
    };
    window.Plotly.relayout(plotDiv, relayout).catch(() => {});
  });
}

// Listen for theme changes dispatched by the navbar toggle in base.html
window.addEventListener('themeChanged', () => {
  waitForPlotly(updatePlotlyChartsTheme);
});

function computeStressScore() {
  const dataEl = document.getElementById('dashboard-data');
  if (!dataEl) return;
  const avgDensity = parseFloat(dataEl.dataset.avgDensity) || 0;
  const avgHousing = parseFloat(dataEl.dataset.avgHousing) || 0;
  const highRisk = parseInt(dataEl.dataset.highRisk) || 0;

  const densityFactor = Math.min(1, Math.log10(avgDensity + 1) / 3);
  const housingFactor = Math.max(0, Math.min(1, 1 - avgHousing));
  let score = Math.round((densityFactor * 0.7 + housingFactor * 0.3) * 100);
  score = Math.max(5, Math.min(98, score));

  const scoreEl = document.getElementById('stress-confidence-value');
  const barEl = document.getElementById('stress-confidence-bar');
  if (scoreEl) scoreEl.textContent = score + '%';
  if (barEl) {
    barEl.style.width = score + '%';
    if (score >= 70) barEl.style.background = 'linear-gradient(90deg,#dc2626,#f97316)';
    else if (score >= 40) barEl.style.background = 'linear-gradient(90deg,#f59e0b,#f59e0b)';
    else barEl.style.background = 'linear-gradient(90deg,#16a34a,#10b981)';
  }
  return { score, avgDensity, avgHousing, highRisk };
}

function populateRecommendations(ctx) {
  const list = document.getElementById('recommendation-list');
  if (!list) return;
  const recs = [];
  if (ctx.highRisk > 8 || ctx.score >= 70) recs.push({ title: 'Increase housing supply', body: 'Prioritize fast-track housing projects and temporary shelters in high-risk districts.' });
  if (ctx.score >= 60) recs.push({ title: 'Urgent infrastructure upgrades', body: 'Scale up water, sanitation, and transport capacity in stressed areas.' });
  if (ctx.avgDensity > 1200) recs.push({ title: 'Monitor congestion', body: 'Deploy congestion monitoring and public service demand assessments.' });
  if (ctx.avgHousing < 0.5) recs.push({ title: 'Improve housing access', body: 'Support affordable housing initiatives and rental market interventions.' });
  if (recs.length === 0) recs.push({ title: 'Maintain stable regions', body: 'Continue long-term planning and invest in sustainable growth.' });

  list.innerHTML = '';
  recs.forEach((r, i) => {
    const el = document.createElement('div');
    el.className = 'recommendation-item';
    el.style.animationDelay = (i * 90) + 'ms';
    el.innerHTML = `<div style="font-size:20px;">💡</div><div><strong>${r.title}</strong><div style="margin-top:6px;color:var(--text-muted);font-size:0.95rem;">${r.body}</div></div>`;
    list.appendChild(el);
  });
}

function renderPieChart() {
  waitForPlotly(() => {
    const dataEl = document.getElementById('pie-chart-data');
    const container = document.getElementById('pie-chart-container');
    if (!dataEl || !container || !window.Plotly) return;
    
    try {
      const figData = JSON.parse(dataEl.textContent);
      // Ensure transparent backgrounds
      if (figData.layout) {
        figData.layout.paper_bgcolor = 'rgba(0,0,0,0)';
        figData.layout.plot_bgcolor = 'rgba(0,0,0,0)';
      }
      window.Plotly.newPlot(container, figData.data, figData.layout, { responsive: true, displayModeBar: false });
    } catch (e) {
      console.error('Error rendering pie chart:', e);
    }
  });
}

document.addEventListener('DOMContentLoaded', function () {
  const ctx = computeStressScore();
  populateRecommendations(ctx || {});
  renderPieChart();
  // Apply correct theme colors to charts on initial load
  waitForPlotly(updatePlotlyChartsTheme);
});
