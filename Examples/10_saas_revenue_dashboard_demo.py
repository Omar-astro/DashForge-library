"""DashForge demo: a SaaS revenue dashboard with a TextBox and vertical chart stack.

Run from the repository root with:

    python 11_saas_revenue_dashboard_demo.py

The example intentionally generates its data at runtime.  That makes the
dashboard useful as a template for replacing the synthetic data with a real
SaaS revenue extract later on.
"""

import numpy as np
import pandas as pd
import plotly.express as px

# These names come from DashForge's current local source: Dashboard owns the
# page, TextBox is the non-chart component, and Image_export is a Dashboard
# method (not a Plotly export configuration option).
from dashforge import Dashboard, TextBox


def generate_saas_revenue() -> tuple[pd.DataFrame, pd.Timestamp, pd.Timestamp]:
    """Return 365 daily revenue observations and the dates of two business events."""
    rng = np.random.default_rng(20260819)
    dates = pd.date_range(end=pd.Timestamp.today().normalize(), periods=365, freq="D")
    day_number = np.arange(len(dates))

    # The baseline climbs gradually as subscriptions accumulate.  Weekend
    # revenue is lower because this example represents a B2B SaaS company,
    # where upgrades and usage-linked charges tend to happen on workdays.
    baseline = 7_400 + day_number * 13.5
    weekday_factor = np.where(dates.dayofweek < 5, 1.0, 0.68)
    normal_noise = rng.normal(0, 420, size=len(dates))

    # Two plausible events keep the series from looking like a generic trend:
    # a product launch briefly boosts acquisition, then a pricing migration
    # causes short-term friction before raising recurring revenue.
    launch_day = 150
    launch_bump = 1_600 * np.exp(-0.5 * ((day_number - launch_day) / 7) ** 2)
    pricing_day = 270
    migration_dip = np.where(
        (day_number >= pricing_day) & (day_number < pricing_day + 8), -1_050, 0
    )
    post_migration_lift = np.where(day_number >= pricing_day + 8, 600, 0)

    total_revenue = np.maximum(
        baseline * weekday_factor
        + normal_noise
        + launch_bump
        + migration_dip
        + post_migration_lift,
        1_000,
    )

    # The tiers are deliberately uneven: Enterprise is the dominant revenue
    # source, Pro supplies a substantial middle, and Free represents small
    # overage/conversion revenue.  Small random shifts avoid fixed shares.
    tier_shares = np.column_stack(
        [
            0.035 + rng.normal(0, 0.004, len(dates)),
            0.365 + rng.normal(0, 0.018, len(dates)),
            0.600 + rng.normal(0, 0.018, len(dates)),
        ]
    )
    tier_shares = np.clip(tier_shares, 0.01, None)
    tier_shares /= tier_shares.sum(axis=1, keepdims=True)

    revenue_by_tier = total_revenue[:, None] * tier_shares
    rounded_total = total_revenue.round(2)
    free_revenue = revenue_by_tier[:, 0].round(2)
    pro_revenue = revenue_by_tier[:, 1].round(2)

    # Assign the unavoidable cents-rounding remainder to Enterprise so every
    # row still reconciles exactly to the displayed total revenue.
    enterprise_revenue = rounded_total - free_revenue - pro_revenue
    daily = pd.DataFrame(
        {
            "Date": dates,
            "Revenue": rounded_total,
            "Free": free_revenue,
            "Pro": pro_revenue,
            "Enterprise": enterprise_revenue,
        }
    )
    return daily, dates[launch_day], dates[pricing_day]


def build_dashboard() -> Dashboard:
    """Create the complete, ready-to-run DashForge dashboard."""
    daily, launch_date, pricing_date = generate_saas_revenue()

    # Supporting visuals are aggregations of the same daily data, so their
    # numbers and the headline statement can never drift out of sync.
    monthly_revenue = daily.set_index("Date")["Revenue"].resample("MS").sum()
    month_labels = monthly_revenue.index.strftime("%b %y")
    month_over_month = monthly_revenue.pct_change().mul(100).dropna()
    total_by_tier = (
        daily[["Free", "Pro", "Enterprise"]]
        .sum()
        .rename_axis("Plan tier")
        .reset_index(name="Revenue")
    )
    growth_percent = (monthly_revenue.iloc[-1] / monthly_revenue.iloc[0] - 1) * 100

    # The wide left chart preserves all 365 points, making the recurring
    # weekend dips and the event effects far easier to see than monthly data.
    daily_chart = px.line(daily, x="Date", y="Revenue", color_discrete_sequence=["#67E8F9"])
    daily_chart.update_traces(
        fill="tozeroy", fillcolor="rgba(103, 232, 249, 0.24)", line={"width": 2.5}
    )
    daily_chart.add_vline(x=launch_date, line_dash="dot", line_color="#34D399")
    daily_chart.add_annotation(
        x=launch_date,
        y=float(daily["Revenue"].max()),
        text="Product launch",
        showarrow=False,
    )
    daily_chart.add_vline(x=pricing_date, line_dash="dot", line_color="#FBBF24")
    daily_chart.add_annotation(
        x=pricing_date,
        y=float(daily["Revenue"].max() * 0.88),
        text="Pricing migration",
        showarrow=False,
    )
    daily_chart.update_layout(hovermode="x unified", yaxis_title="Daily revenue ($)")

    # A donut uses the narrow upper-right card efficiently while emphasizing
    # the intentionally unequal contribution from each subscription tier.
    tier_chart = px.pie(
        total_by_tier,
        names="Plan tier",
        values="Revenue",
        hole=0.58,
        color="Plan tier",
        color_discrete_map={"Free": "#94A3B8", "Pro": "#38BDF8", "Enterprise": "#A78BFA"},
    )
    tier_chart.update_traces(textposition="inside", textinfo="percent+label")

    # The lower-right bars summarize monthly change instead of competing with
    # the daily chart's detailed time scale.
    growth_chart = px.bar(
        x=month_labels[1:],
        y=month_over_month.values,
        labels={"x": "Month", "y": "MoM growth (%)"},
        color=month_over_month.values,
        color_continuous_scale="Tealgrn",
        text_auto=".1f",
    )
    growth_chart.update_layout(coloraxis_showscale=False, yaxis_ticksuffix="%")

    # A 30-day rolling average is the fourth chart.  It sits beneath the
    # detailed main layout because smoothing the weekday/weekend cadence makes
    # the longer-term effect of the launch and pricing migration easier to read.
    rolling_revenue = daily.assign(
        **{"30-day rolling revenue": daily["Revenue"].rolling(30, min_periods=1).mean()}
    )
    rolling_chart = px.line(
        rolling_revenue,
        x="Date",
        y="30-day rolling revenue",
        color_discrete_sequence=["#34D399"],
        labels={"30-day rolling revenue": "30-day average revenue ($)"},
    )
    rolling_chart.update_traces(line={"width": 3})
    rolling_chart.update_layout(hovermode="x unified")

    # TextBox is added as its own first row, which makes it a true dashboard
    # header rather than a chart title.  Its typography, color, and rounded
    # container use the component's current customization options.
    header_insight = TextBox(
        (
            f"Monthly revenue grew {growth_percent:.1f}% from {month_labels[0]} "
            f"to {month_labels[-1]}; weekday demand and the two operating events "
            "remain visible in the daily trend below."
        ),
        title=f"Q{((daily['Date'].iloc[-1].month - 1) // 3) + 1} Revenue Overview",
        subtitle="365 daily observations across Free, Pro, and Enterprise plans",
        color="#E2E8F0",
        font="Inter, Arial, sans-serif",
        font_size=16,
        title_font_size=25,
        subtitle_font_size=13,
        title_body_gap=12,
        text_align="left",
        padding=None,
        vertical_padding=22,
        horizontal_padding=28,
        background_color="#0B2239",
        box_outline=True,
        outline_thickness=1,
        outline_color="#38BDF8",
        border_radius=14,
        box_shadow="0 12px 28px rgba(0, 0, 0, 0.18)",
    )

    dashboard = Dashboard()
    dashboard.set_theme("dark")
    dashboard.set_font_family("Inter, Arial, sans-serif")
    dashboard.set_colors(
        line="#38BDF8",
        outterChart="#071A2B",
        innerChart="#0E2236",
        HeaderBG="#071A2B",
        KPIBackgroundArea="#0B2239",
        ChartAreaBackground="#0B2239",
        ChartBorder="#244765",
        ChartText="#E2E8F0",
    )
    dashboard.set_title("SaaS Revenue Intelligence")

    # DashForge's Image_export() creates the page-level export button, so a
    # stakeholder can screenshot the entire dashboard rather than one figure.
    dashboard.Image_export()

    # KPI cards turn the most useful generated-data facts into at-a-glance
    # context before the viewer reads the charts.  Each value is calculated
    # from ``daily`` rather than being a presentation-only placeholder.
    latest_30_day_revenue = daily["Revenue"].tail(30).sum()
    prior_30_day_revenue = daily["Revenue"].iloc[-60:-30].sum()
    recent_growth = (latest_30_day_revenue / prior_30_day_revenue - 1) * 100
    enterprise_share = (
        total_by_tier.loc[total_by_tier["Plan tier"] == "Enterprise", "Revenue"].iloc[0]
        / total_by_tier["Revenue"].sum()
    )
    dashboard.add_kpi(
        {
            "Trailing 12-month revenue": f"${daily['Revenue'].sum():,.0f}",
            "Latest 30-day revenue": f"${latest_30_day_revenue:,.0f}",
            "30-day growth": f"{recent_growth:+.1f}%",
            "Enterprise revenue share": f"{enterprise_share:.1%}",
        }
    )

    # A nested list is DashForge's vertical-stack syntax.  In the second row,
    # the daily chart is the left column and the two small charts share the
    # right column.  The 65:35 width ratio and 136:68:68 height ratios make
    # the cards align visually while giving the daily trend most of the space.
    dashboard.add_chart([header_insight, daily_chart, [tier_chart, growth_chart], rolling_chart])
    dashboard.set_chart_per_row([1, 2, 1])
    dashboard.set_custom_size(
        [
            [[100, 100]],
            [[65, 152], [[35, 68], [35, 68]]],
            [[100, 92]],
        ]
    )
    dashboard.set_chart_titles(
        [
            None,
            "Daily revenue performance",
            "Revenue by plan tier",
            "Month-over-month growth",
            "30-day revenue trend",
        ]
    )
    dashboard.set_chart_subtitles(
        [
            None,
            "Daily granularity reveals weekly seasonality and two business events",
            "Enterprise is intentionally the largest revenue contributor",
            "A compact monthly view of the daily revenue series",
            "Smoothing the daily pattern reveals the underlying revenue trajectory",
        ]
    )
    # The header is static, so hiding its maximize icon leaves more visual
    # focus for the charts while retaining chart maximization where it helps.
    dashboard.set_max_buttons([False, True, True, True, True])
    dashboard.set_footer_text("SaaS revenue demo / generated data")
    dashboard.add_timestamp()
    return dashboard


if __name__ == "__main__":
    dashboard = build_dashboard()
    dashboard.set_port(8062)
    dashboard.set_debug(True)
    dashboard.build_dashboard()
    dashboard.run()
