import plotly.express as px
import streamlit as st

import queries
from filters import build_where_clause

st.set_page_config(
    page_title="Skill Demand Tracker | Job Market Intelligence",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .reportview-container .main .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }
    .custom-header {
        background-color: #0f172a;
        padding: 1.5rem 2rem;
        border-radius: 8px;
        margin-bottom: 2rem;
        color: #ffffff;
    }
    .custom-header h1 {
        margin: 0;
        font-size: 1.8rem;
        font-weight: 600;
        letter-spacing: -0.025em;
    }
    .custom-header p {
        margin: 0.5rem 0 0 0;
        font-size: 0.95rem;
        color: #94a3b8;
    }
    .custom-footer {
        text-align: center;
        padding: 2rem 0 1rem 0;
        font-size: 0.85rem;
        color: #64748b;
        border-top: 1px solid #e2e8f0;
        margin-top: 3rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

PRIMARY_COLOR = "#1e3a8a"
SECONDARY_COLOR = "#3b82f6"
COLOR_SCALE_BLUES = ["#e2e8f0", "#93c5fd", "#3b82f6", "#1e40af", "#1e3a8a"]
CHART_LAYOUT_THEME = {
    "plot_bgcolor": "rgba(0,0,0,0)",
    "paper_bgcolor": "rgba(0,0,0,0)",
    "font": {"family": "Inter, sans-serif", "color": "#334155"},
    "margin": {"t": 40, "b": 40, "l": 40, "r": 40},
}

# ---------------------------------------------------------------------------
# Sidebar Filters
# ---------------------------------------------------------------------------
st.sidebar.markdown("### Filters")

role_options = queries.get_job_role_options()
location_options = queries.get_location_options()
skill_options = queries.get_skill_options()
experience_options = queries.get_experience_level_options()

roles = st.sidebar.multiselect("Job Role", role_options, default=role_options)
locations = st.sidebar.multiselect("Location", location_options)
skill_filter = st.sidebar.multiselect("Skill", skill_options)
exp_levels = st.sidebar.multiselect("Experience Level", experience_options, default=experience_options)

conditions_sql, params = build_where_clause(
    roles=roles,
    locations=locations,
    experience_levels=exp_levels,
    skills=skill_filter,
)

# ---------------------------------------------------------------------------
# Dynamic Currency Conversion Engine
# ---------------------------------------------------------------------------
# Converts database unified baseline metrics to correct market contexts on-the-fly
conversion_label = "Annual Global Benchmark (USD)"
currency_symbol = "$"
conversion_factor = 1.0
is_monthly_view = False

if len(locations) == 1:
    loc = locations[0]
    if "Sri Lanka" in loc:
        conversion_label = "Local Monthly Base (LKR)"
        currency_symbol = "LKR "
        conversion_factor = 1.0 / (0.0033 * 12)  # Invert USD annual to local monthly
        is_monthly_view = True
    elif "India" in loc:
        conversion_label = "Local Monthly Base (INR)"
        currency_symbol = "INR "
        conversion_factor = 1.0 / (0.012 * 12)
        is_monthly_view = True
    elif "London" in loc:
        conversion_label = "Annual Base (GBP)"
        currency_symbol = "£"
        conversion_factor = 1.0 / 1.28
    elif "Berlin" in loc or "Dublin" in loc:
        conversion_label = "Annual Base (EUR)"
        currency_symbol = "€"
        conversion_factor = 1.0 / 1.09
else:
    if len(locations) == 0:
        conversion_label = "Normalized Annual Base (USD Aggregated)"
    else:
        conversion_label = "Cross-Market Comparison Scale (Normalized USD)"

# ---------------------------------------------------------------------------
# Enterprise Header
# ---------------------------------------------------------------------------
st.markdown(
    """
    <div class="custom-header">
        <h1>Job Market Intelligence Platform</h1>
        <p>Real-time skill demand analytics and market pipeline optimization</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Metrics Section (KPIs)
# ---------------------------------------------------------------------------
kpis = queries.get_kpis(conditions_sql, params)

k1, k2, k3, k4 = st.columns(4)
k1.metric("Job Postings", f"{int(kpis['job_postings']):,}")
k2.metric("Companies Active", f"{int(kpis['companies']):,}")

if kpis["avg_salary"] is not None:
    calculated_salary = kpis["avg_salary"] * conversion_factor
    suffix = " /mo" if is_monthly_view else " /yr"
    salary_display = f"{currency_symbol}{calculated_salary:,.0f}{suffix}"
else:
    salary_display = "N/A"

k3.metric(f"Average Salary ({conversion_label.split(' ')[0]})", salary_display)
k4.metric("Tracked Unique Skills", f"{int(kpis['unique_skills']):,}")

st.markdown("<br>", unsafe_allow_html=True)

tab_skills, tab_salaries, tab_trends, tab_data = st.tabs([
    "Skill & Role Demand", 
    "Compensation Insights", 
    "Geographic & Temporal Trends", 
    "Data Explorer"
])

# --- Tab 1: Skill & Role Demand ---
with tab_skills:
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("### Top In-Demand Skills")
        skill_counts = queries.get_top_skills(conditions_sql, params, limit=10)
        fig = px.bar(
            skill_counts, x="demand", y="skill", orientation="h",
            color="demand", color_continuous_scale=COLOR_SCALE_BLUES,
            labels={"demand": "Job Postings", "skill": ""}
        )
        fig.update_layout(CHART_LAYOUT_THEME)
        fig.update_layout(yaxis={"categoryorder": "total ascending"}, coloraxis_showscale=False)
        st.plotly_chart(fig, use_container_width=True)
        
    with col2:
        st.markdown("### Job Role Distribution")
        role_counts = queries.get_role_distribution(conditions_sql, params)
        fig2 = px.pie(
            role_counts, names="job_role", values="count", hole=0.4,
            color_discrete_sequence=COLOR_SCALE_BLUES
        )
        fig2.update_layout(CHART_LAYOUT_THEME)
        st.plotly_chart(fig2, use_container_width=True)

# --- Tab 2: Compensation Insights ---
with tab_salaries:
    st.markdown(f"### Salary Structure Profile ({conversion_label})")
    salary_df = queries.get_salary_trends(conditions_sql, params)
    
    if not salary_df.empty:
        # Dynamically scale chart vectors matching metric variables
        salary_df["avg_salary"] = salary_df["avg_salary"] * conversion_factor
        
    fig3 = px.bar(
        salary_df, x="job_role", y="avg_salary", color="experience_level",
        barmode="group", color_discrete_sequence=COLOR_SCALE_BLUES,
        labels={"avg_salary": f"Salary Scale ({currency_symbol.strip()})", "job_role": "Job Role"},
    )
    fig3.update_layout(CHART_LAYOUT_THEME)
    st.plotly_chart(fig3, use_container_width=True)

# --- Tab 3: Geographic & Temporal Trends ---
with tab_trends:
    col3, col4 = st.columns(2)
    with col3:
        st.markdown("### Top Locations by Demand")
        loc_counts = queries.get_location_demand(conditions_sql, params, limit=10)
        fig4 = px.bar(
            loc_counts, x="count", y="location", orientation="h",
            labels={"count": "Job Postings", "location": ""}
        )
        fig4.update_traces(marker_color=PRIMARY_COLOR)
        fig4.update_layout(CHART_LAYOUT_THEME)
        fig4.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig4, use_container_width=True)
        
    with col4:
        st.markdown("### Hiring Volume Dynamics Over Time")
        trend = queries.get_hiring_trend(conditions_sql, params)
        fig5 = px.line(
            trend, x="month", y="postings", markers=True,
            labels={"month": "Timeline", "postings": "Volume"}
        )
        fig5.update_traces(line_color=SECONDARY_COLOR, marker_color=PRIMARY_COLOR)
        fig5.update_layout(CHART_LAYOUT_THEME)
        st.plotly_chart(fig5, use_container_width=True)

# --- Tab 4: Data Explorer ---
with tab_data:
    st.markdown("### Filtered Dataset Analytics")
    total_rows = queries.get_raw_data_count(conditions_sql, params)
    st.caption(f"Displaying a maximum of 500 rows out of {total_rows:,} total matching records.")
    
    # Notice that we read the raw original text string column directly here so it retains native localized values
    raw_df = queries.get_raw_data(conditions_sql, params, limit=500, offset=0)
    
    # We display salary_raw to keep the exact original data formatting intact
    if not raw_df.empty:
        raw_df = raw_df.rename(columns={"salary_raw": "Salary Range"})
    
    st.dataframe(raw_df, use_container_width=True)

st.markdown(
    """
    <div class="custom-footer">
        Corporate Intelligence Portal &bull; Analytics Engine Powered by SQL, PySpark, and Streamlit
    </div>
    """,
    unsafe_allow_html=True,
)