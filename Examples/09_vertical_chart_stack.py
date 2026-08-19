"""Show a vertical stack of independent DashForge chart cards."""

from dashforge import Dashboard
from Examples._bootstrap import launch
import plotly.express as px


def build_dashboard() -> Dashboard:
    gapminder = px.data.gapminder().query("year == 2007")
    trend_data = px.data.gapminder()

    overview = px.scatter(
        gapminder, x="gdpPercap", y="lifeExp", color="continent", size="pop",
        hover_name="country", log_x=True, size_max=45,
    )
    trend = px.line(trend_data, x="year", y="lifeExp", color="continent")
    population = px.area(trend_data, x="year", y="pop", color="continent")
    breakdown = px.bar(gapminder, x="continent", y="pop", color="continent")

    dashboard = Dashboard()
    dashboard.set_theme("light")
    dashboard.set_title("Vertical Chart Stack")
    dashboard.add_chart([overview, [trend, population], breakdown])
    dashboard.set_chart_per_row([3])
    dashboard.set_custom_size([[
        [120, 110],
        [[90, 75], [90, 120]],
        [90, 110],
    ]])
    dashboard.set_chart_titles([
        "2007 overview", "Life expectancy trend", "Population trend", "Population by continent",
    ])
    dashboard.set_chart_subtitles([
        "Bubble size represents population", "Average life expectancy over time",
        "The second card in the vertical stack", None,
    ])
    dashboard.set_max_buttons([True, True, False, True])
    dashboard.set_footer_text("Nested lists create vertical stacks of independent cards")
    return dashboard


if __name__ == "__main__":
    launch(build_dashboard(), 8059)
