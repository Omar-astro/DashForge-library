"""DashForge: build interactive Dash dashboards from Plotly figures.

The :class:`Dashboard` class collects Plotly figures and presentation settings,
then builds a ready-to-run Dash application. A minimal dashboard looks like::

    from dashforge.dashforge import Dashboard
    import plotly.express as px

    dashboard = Dashboard()
    dashboard.add_chart(px.bar(x=["North", "South"], y=[18, 24]))
    dashboard.build_dashboard()
    dashboard.run()
"""

from copy import deepcopy
from matplotlib import text
from plotly.graph_objects import Figure
from dash import Dash, Input, Output, State, dash_table, dcc, html
import os
from flask import send_from_directory
from typing import Literal
from param import Color
from datetime import date
import pandas as pd

class Dashboard():
    """Configure and run a dashboard made from Plotly figures.

    A dashboard starts with sensible dark-theme defaults. Add one or more
    figures with :meth:`add_chart`, optionally configure its layout and
    presentation, then call :meth:`build_dashboard` followed by :meth:`run`.

    Example:
        >>> import plotly.express as px
        >>> dashboard = Dashboard()
        >>> dashboard.set_title("Sales overview")
        >>> dashboard.add_chart(px.bar(x=["Jan", "Feb"], y=[12, 18]))
        >>> dashboard.build_dashboard()
    """

    def __init__(self):
        """Create a dashboard with default settings and no charts."""
        self.port = 5000
        self.Title = None
        self.Logo = None
        self.footer_text = None
        self.dataset = None
        self.FontFamily = "Arial, sans-serif"
        self.data_name = "Data Table"
        self.preset_choosen = "preset1"
        self.debug = True
        self.insights = False
        self.timestamp = False
        self.header_option = False
        self.chart_row_tag = False
        self.Iexport_button = False
        self.kpi = {}
        self.charts = []
        self.chart_titles = []
        self.chart_subtitles = []
        self.chart_per_row = []
        self.custom_sizes = []
        self.max_buttons = []
        self._allowed_presets = {"preset1"}
        self.line_colors = "#ff8c00"
        self.chartBG = "#1a1a1a"
        self.outterchart_bg = "#1a1a1a"
        self.innerChart_bg = "#1a1a1a"
        self.chat_text_color = "#ffffff"
        self.headerBG_color = "#2d2d2d"
        self.kPIBG_color = "#2d2d2d"
        self.kPICard_color = "#1a1a1a"
        self.kPItext_color = "#ffffff"
        self.chartArea_BG_color = "#2d2d2d"
        self.maxbtn_color = "#1a1a1a"
        self.ChartBorder_color = "#3a3a3a"

    def set_colors(self, line: Color | None = None,
                     behindchart: Color | None = None,
                     outterChart: Color | None = None,
                     innerChart: Color | None = None,
                     ChartText: Color | None = None,
                     HeaderBG: Color | None = None,
                     KPIBackgroundArea: Color | None = None,
                     KPICard: Color | None = None,
                     KPIText: Color | None = None,
                     ChartAreaBackground: Color | None = None,
                     MaximizeButton: Color | None = None,
                     ChartBorder: Color | None = None
                     ):
        """Update one or more dashboard colors, leaving omitted values unchanged.

        Args:
            line: Accent color used for borders and headings.
            behindchart: Page-level dashboard background color.
            outterChart: Plotly figure background color.
            innerChart: Plotting-area background color.
            ChartText: Plotly chart text color.
            HeaderBG: Header and footer background color.
            KPIBackgroundArea: KPI sidebar background color.
            KPICard: Individual KPI card background color.
            KPIText: KPI value text color.
            ChartAreaBackground: Background behind chart cards.
            MaximizeButton: Maximize button text color.
            ChartBorder: Chart card border color.

        Example:
            >>> dashboard = Dashboard()
            >>> dashboard.set_colors(line="#0EA5E9", HeaderBG="#0F172A")
        """
        colour_updates = {
            "line_colors": line,
            "chartBG": behindchart,
            "outterchart_bg": outterChart,
            "innerChart_bg": innerChart,
            "chat_text_color": ChartText,
            "headerBG_color": HeaderBG,
            "kPIBG_color": KPIBackgroundArea,
            "kPICard_color": KPICard,
            "kPItext_color": KPIText,
            "chartArea_BG_color": ChartAreaBackground,
            "maxbtn_color": MaximizeButton,
            "ChartBorder_color": ChartBorder,
        }
        for attribute, colour in colour_updates.items():
            if colour is not None:
                setattr(self, attribute, colour)
        
    def set_chart_titles(self, titles: list):
        """Set chart-card titles in rendered-card order.

        Nested chart lists are flattened from left to right, then top to
        bottom. Use ``None`` for a card that should not render a title.

        Example:
            >>> dashboard.add_chart([overview, [trend, forecast]])
            >>> dashboard.set_chart_titles(["Overview", "Trend", "Forecast"])
        """
        self.chart_titles = titles

    def set_port(self, port: int):
        """Set the local port used by :meth:`run`."""
        self.port = port

    def set_dataset_name(self, data_name: str):
        """Set the heading shown on the optional dataset page."""
        self.data_name = data_name

    def set_debug(self, debug: bool):
        """Enable or disable Dash debug mode for :meth:`run`."""
        self.debug = debug

    def set_chart_subtitles(self, subtitles: list):
        """Set optional chart-card subtitles in rendered-card order.

        Nested chart lists are flattened from left to right, then top to
        bottom. Use ``None`` for a card that should not render a subtitle.
        """
        self.chart_subtitles = subtitles

    def set_font_family(self, font_family: str):
        """Set the CSS font family used throughout the dashboard.

        Example:
            >>> dashboard.set_font_family("Trebuchet MS, sans-serif")
        """
        self.FontFamily = font_family

    def set_footer_text(self, footer_text: str):
        """Set the text displayed in the dashboard footer."""
        self.footer_text = footer_text

    def add_dataset(self, dataset: pd.DataFrame):
        """Add a sortable and filterable pandas dataset page.

        Adding a dataset keeps the header visible because it provides the
        navigation control between the dashboard and dataset pages.

        Raises:
            ValueError: If ``dataset`` is not a pandas DataFrame.
        """
        self.hide_Header(False)
        if not isinstance(dataset, pd.DataFrame):
            raise ValueError("Dataset must be a pandas DataFrame")
        self.dataset = dataset

    def set_theme(self, theme: Literal["dark", "light"]):
        """Apply DashForge's built-in ``"dark"`` or ``"light"`` theme.

        A theme updates the dashboard color settings. Call :meth:`set_colors`
        afterwards to override individual colors.

        Raises:
            ValueError: If ``theme`` is not ``"dark"`` or ``"light"``.
        """
        if theme not in ["dark", "light"]:
            raise ValueError("Theme must be 'dark' or 'light'")
        if theme == "dark":
            self.set_colors(line="#ff8c00",
                              behindchart="#1a1a1a",
                              outterChart="#1a1a1a",
                              innerChart="#1a1a1a",
                              HeaderBG="#2d2d2d",
                              KPIBackgroundArea="#2d2d2d",
                              KPICard="#1a1a1a",
                              KPIText="#ffffff",
                              ChartAreaBackground="#2d2d2d",
                              MaximizeButton="#1a1a1a",
                              ChartBorder="#3a3a3a",
                              ChartText="#ffffff")
        else:
            self.set_colors(
                line="#ff8c00",
                behindchart="#ffffff",
                outterChart="#ffffff",
                innerChart="#ffffff",
                ChartText="#000000",
                HeaderBG="#f5f5f5",
                KPIBackgroundArea="#f5f5f5",
                KPICard="#ffffff",
                KPIText="#000000",
                ChartAreaBackground="#ffffff",
                MaximizeButton="#ffffff",
                ChartBorder="#cccccc",
            )

    def set_title(self, title:str):
        """Set the dashboard title shown in the browser and header."""
        self.Title = title

    def Image_export(self, button: bool = True):
        """Show or hide the dashboard-level **Export Image** button.

        When enabled, clicking the header button downloads a PNG capture of
        the complete dashboard shell, rather than exporting one Plotly chart.
        The header remains visible because it contains the control.

        Example:
            >>> dashboard = Dashboard()
            >>> dashboard.Image_export()
            >>> dashboard.add_chart(revenue_chart)
            >>> dashboard.build_dashboard()

        Args:
            button: ``True`` shows the button; ``False`` removes it.

        Raises:
            ValueError: If ``button`` is not a boolean.
        """
        self.hide_Header(False)
        if not isinstance(button, bool):
            raise ValueError("Button must be a boolean value")
        self.Iexport_button = button
    
    def hide_Header(self, hide: bool = True):
        """Show or hide the dashboard header.

        The header cannot be hidden while a dataset page is configured because
        it contains the button used to switch between the two pages.

        Raises:
            ValueError: If a dataset has already been added.
        """
        if self.dataset is not None:
            raise ValueError("Cannot hide header when a dataset is added. Remove the dataset first.")
        if self.Iexport_button and hide:
            raise ValueError("Cannot hide header when image export button is added. Remove the button first.")
        self.header_option = hide

    def add_chart(self, chart):
        """Add Plotly figures, including vertically stacked card groups.

        Args:
            chart: A ``plotly.graph_objects.Figure`` or a list containing
                figures and optional nested lists of figures. A nested list is
                one grid column whose figures render as independent vertical
                cards.

        Raises:
            ValueError: If the input is not a figure or a list of figures.

        Example:
            >>> dashboard.add_chart([overview, [trend, forecast], breakdown])
        """

        if isinstance(chart, Figure) or isinstance(chart, TextBox):
            self.charts.append(chart)
        elif all(isinstance(c, Figure) or isinstance(c, TextBox) or isinstance(c, list) and all(isinstance(item, Figure) or isinstance(item, TextBox) for item in c) for c in chart):
            self.charts.extend(chart)
        else:
            raise ValueError("Chart must be a plotly.graph_objects.Figure or a list of Figures")

    def set_chart_per_row(self, chart_amount: list):
        """Set the number of charts in each dashboard row.

        Each row may contain one, two, or three grid columns. A nested chart
        list added with :meth:`add_chart` counts as one column, even though it
        renders multiple vertical cards. The total must equal the number of
        top-level chart entries already added.

        Raises:
            ValueError: If the counts do not match the chart total or a count
                is outside the inclusive range from 1 to 3.
         Example: ``[overview, [trend, forecast], breakdown]`` has three
         columns, so ``set_chart_per_row([3])`` places all three columns in
         one row while trend and forecast remain vertically stacked.
         
            Example usage:
            add_chart([fig1, fig2, fig3, fig4, fig5, fig6])
            set_chart_per_row([2, 3, 1]) # This will set the first row to have 2 charts, the second row to have 3 charts, and the third row to have 1 chart.
        """

        self.chart_row_tag = True
        no_charts = len(self.charts)
        # if not all(isinstance(c, Figure) for c in self.charts):
        #     no_charts = sum(len(c) if isinstance(c, list) else 1 for c in self.charts)
        if sum(chart_amount) != no_charts:
            raise ValueError(f"Sum of chart_amount {sum(chart_amount)} does not match the number of charts added {no_charts}.")
        if not all(1 <= n <= 3 for n in chart_amount):
            raise ValueError("Each value in chart_amount must be between 1 and 3 (inclusive).") 
        self.chart_per_row = chart_amount

    def set_max_buttons(self, max_buttons: list):
        """Choose which chart cards display a maximize button.

        Supply one boolean per rendered chart card. Nested chart lists are
        flattened from left to right, then top to bottom. If this method is
        not called, every chart displays its maximize button.

        Raises:
            ValueError: If the list length differs from the chart count or any
                value is not a boolean.
        """
        chart_count = sum(len(chart) if isinstance(chart, list) else 1 for chart in self.charts)
        if len(max_buttons) != chart_count:
            raise ValueError(f"Length of max_buttons {len(max_buttons)} does not match the number of charts {chart_count}.")
        elif not all(isinstance(b, bool) for b in max_buttons):
            raise ValueError("All values in max_buttons must be boolean (True or False).")
        self.max_buttons = max_buttons

    def add_timestamp(self, timestamp: bool = True):
        """Show or hide a date stamp in the dashboard footer.

        Args:
            timestamp: ``True`` records and displays today's date; ``False``
                removes the timestamp.
        """
        if timestamp:
            self.timestamp = True
            self.Time = date.today().strftime("%Y-%m-%d")
        else:
            self.timestamp = False
    
    def set_custom_size(self, sizes_list: list):
        """Set card widths and heights for each dashboard row.

        Each row is either ``None`` for default sizing or a list of
        ``[width, height]`` pairs. The list must contain an entry for every
        dashboard row and each configured row must contain an entry for every
        grid column in that row. For a vertically stacked column, provide a
        nested list with one pair (or ``None``) per stacked card.

        Example:
            >>> dashboard.set_chart_per_row([2, 1])
            >>> dashboard.set_custom_size([[[65, 120], [35, 120]],
                                         [[100, 90]]])
            >>> dashboard.add_chart([overview, [trend, forecast]])
            >>> dashboard.set_custom_size([[[100, 110],
            ...                             [[100, 80], [100, 125]]]])

        Raises:
            ValueError: If the row structure or a size pair is invalid.
        """
        if not self.chart_row_tag:
            no_rows = len(self.charts) // 3 + (len(self.charts) % 3 > 0)
        else:
            no_rows = len(self.chart_per_row)

        if len(sizes_list) != no_rows:
            raise ValueError(f"Length of sizes_list {len(sizes_list)} does not match the number of rows {no_rows}.")
        normalized_sizes = []
        for i in range(len(sizes_list)):
            values = sizes_list[i]
            if values is not None:
                if not isinstance(values, list):
                    raise ValueError("Each row's size specification must be a list or None.")

                if not self.chart_row_tag:
                    expected_charts_in_row = 3 if i < no_rows - 1 else len(self.charts) % 3 or 3
                else:
                    expected_charts_in_row = self.chart_per_row[i]

                if (
                    expected_charts_in_row == 1
                    and len(values) == 2
                    and all(isinstance(value, (int, float)) for value in values)
                ):
                    values = [values]

                if len(values) != expected_charts_in_row:
                    raise ValueError(f"Row {i + 1} expects {expected_charts_in_row} size specifications, but got {len(values)}.")
                
                # for size in values:
                #     if not (isinstance(size, list) and len(size) == 2 and all(isinstance(dim, (int, float)) for dim in size)):
                #         raise ValueError("Each chart's size must be a list of two numbers [width, height].")
            normalized_sizes.append(values)
        self.custom_sizes = normalized_sizes
            
    def set_logo(self, logo_path:str):
        """Set the logo source displayed at the left of the dashboard header.

        A plain relative path is served from the current working directory.
        Absolute web URLs and data URLs can also be used.
        """
        self.Logo = logo_path

    def add_kpi(self, kpi_name, kpi_value = None):
        """Add one KPI card or update several KPI cards at once.

        Args:
            kpi_name: A label, numeric label, or dictionary mapping labels to
                displayed values.
            kpi_value: Displayed value when ``kpi_name`` is a single label.

        Raises:
            ValueError: If ``kpi_name`` is not a supported label or dictionary.

        Example:
            >>> dashboard.add_kpi("Monthly revenue", "$42,000")
            >>> dashboard.add_kpi({"Customers": 128, "Conversion": "4.6%"})
        """
        self.insights = True
        
        if isinstance(kpi_name, str) or isinstance(kpi_name, int) or isinstance(kpi_name, float):
            self.kpi[kpi_name] = kpi_value
        elif isinstance(kpi_name, dict):
            self.kpi.update(kpi_name)
        else:
            raise ValueError("KPI name must be a string or a dictionary")

    def preset(self, preset_name):
        """Choose a supported dashboard layout preset.

        Currently, ``"preset1"`` is the available preset.

        Raises:
            ValueError: If the preset name is not supported.
        """
        if preset_name not in self._allowed_presets:
            raise ValueError(f"Preset not found. Allowed presets: {', '.join(sorted(self._allowed_presets))}")
        self.preset_choosen = preset_name

    def build_dashboard(self):
        """Build and return the configured Dash application.

        Call this after configuring the dashboard and before :meth:`run` when
        you need direct access to the underlying Dash app.

        Returns:
            dash.Dash: The generated Dash application.
        """
        if self.preset_choosen == "preset1":
            return self.__layout1()
        else:
            raise ValueError("Preset not found")
        
    def __layout1(self):
        """Create the internal layout used by the ``preset1`` dashboard."""
        # html2canvas renders the dashboard DOM into a canvas in the browser.
        # It is used by the optional image-export button below.
        self.app = Dash(
            __name__,
            external_scripts=[
                "https://cdn.jsdelivr.net/npm/html2canvas@1.4.1/dist/html2canvas.min.js"
            ],
        )
        self.app.title = self.Title or "Dashboard"
        @self.app.server.route('/files/<path:filename>')
        def _serve_project_file(filename):
            return send_from_directory(os.getcwd(), filename)
        dashboard_color = self.chartBG
        accent_color = self.line_colors

        def chunk_charts(charts, chunk_size=3):
            return [charts[index:index + chunk_size] for index in range(0, len(charts), chunk_size)]

        def _quote_font_family(ff: str) -> str:
            parts = [p.strip() for p in ff.split(',') if p is not None]
            out = []
            for p in parts:
                if (p.startswith("'") and p.endswith("'")) or (p.startswith('"') and p.endswith('"')):
                    out.append(p)
                elif ' ' in p:
                    out.append(f"'{p}'")
                else:
                    out.append(p)
            return ", ".join(out)

        safe_font_family = _quote_font_family(self.FontFamily)

        self.app.index_string = f"""
        <!DOCTYPE html>
        <html>
            <head>
                {{%metas%}}
                <title>{{%title%}}</title>
                {{%favicon%}}
                {{%css%}}
                <style>
                    * {{
                        margin: 0;
                        padding: 0;
                        box-sizing: border-box;
                    }}

                    body {{
                        min-height: 100vh;
                        background-color: {dashboard_color};
                        font-family: {safe_font_family};
                    }}

                    .dashboard-shell {{
                        min-height: 100vh;
                        background-color: {dashboard_color};
                        color: #e0e0e0;
                    }}

                    .dashboard-header {{
                        background-color: {self.headerBG_color};
                        border-bottom: 3px solid {accent_color};
                        padding: 14px 30px;
                        display: flex;
                        align-items: center;
                        gap: 12px;
                    }}

                    .dashboard-logo {{
                        height: 40px;
                        width: auto;
                        display: block;
                    }}

                    .dashboard-header h1 {{
                        color: {accent_color};
                        font-size: 32px;
                        line-height: 1.2;
                    }}

                    .page-toggle-btn {{
                        margin-left: auto;
                        background-color: {accent_color};
                        color: {self.maxbtn_color};
                        border: none;
                        border-radius: 5px;
                        padding: 9px 14px;
                        cursor: pointer;
                        font-weight: bold;
                    }}

                    .page-toggle-btn:hover {{
                        filter: brightness(1.12);
                    }}

                    .page-toggle-btn + .page-toggle-btn {{ margin-left: 12px; }}

                    .dataset-page-main {{
                        flex: 1;
                        padding: 20px;
                        overflow: auto;
                    }}

                    .dataset-card {{
                        width: 100%;
                        background-color: {self.chartArea_BG_color};
                        border-left: 5px solid {accent_color};
                        border-radius: 8px;
                        padding: 20px;
                    }}

                    .dataset-heading {{
                        display: flex;
                        align-items: baseline;
                        justify-content: space-between;
                        gap: 12px;
                        margin-bottom: 18px;
                        flex-wrap: wrap;
                    }}

                    .dataset-title {{
                        color: {accent_color};
                        font-size: 24px;
                        margin: 0;
                    }}

                    .dataset-summary {{
                        color: {self.chat_text_color};
                        font-size: 14px;
                        opacity: 0.85;
                    }}

                    .dashboard-footer {{
                        background-color: {self.headerBG_color};
                        border-top: 3px solid {accent_color};
                        padding: 14px 30px;
                    }}

                    .dashboard-footer-content {{
                        width: 100%;
                        display: flex;
                        align-items: center;
                        justify-content: center;
                        gap: 16px;
                        flex-wrap: wrap;
                    }}

                    .dashboard-footer-content:has(.dashboard-footer-text) {{
                        justify-content: space-between;
                    }}

                    .dashboard-footer-text {{
                        color: {accent_color};
                        font-size: 28px;
                        line-height: 1.2;
                        margin: 0;
                    }}

                    .Timestamp-with-footer {{
                        color: {self.chat_text_color};
                        font-size: 14px;
                        line-height: 1.2;
                        text-align: center;
                        padding-right: 30px;
                    }}

                    .Timestamp-only {{
                        color: {self.chat_text_color};
                        font-size: 14px;
                        line-height: 1.2;
                        text-align: center;
                    }}

                    .chart-subtitle {{
                        color: {self.chat_text_color};
                        font-size: 12px;
                        margin: 0;
                        opacity: 0.9;
                    }}

                    .dashboard-main {{
                        display: flex;
                        min-height: calc(100vh - 68px);
                    }}

                    .insights-sidebar {{
                        width: 350px;
                        background-color: {self.kPIBG_color};
                        border-right: 3px solid {accent_color};
                        padding: 20px;
                        overflow-y: auto;
                    }}

                    .insight-card {{
                        background-color: {self.kPICard_color};
                        border: 2px solid {accent_color};
                        border-radius: 8px;
                        padding: 20px;
                        margin-bottom: 20px;
                    }}

                    .insight-label {{
                        color: {accent_color};
                        font-size: 14px;
                        font-weight: bold;
                        margin-bottom: 10px;
                        text-align: center;
                    }}

                    .insight-value {{
                        color: {self.kPItext_color};
                        font-size: 30px;
                        font-weight: bold;
                        text-align: center;
                        overflow-wrap: anywhere;
                    }}

                    .charts-main {{
                        flex: 1;
                        padding: 20px;
                        overflow-y: auto;
                    }}

                    .dashboard-content {{
                        background-color: {self.chartArea_BG_color};
                        border-left: 5px solid {accent_color};
                        border-radius: 8px;
                        padding: 15px;
                        width: 100%;
                    }}

                    .chart-grid {{
                        display: flex;
                        flex-direction: column;
                        gap: 20px;
                        width: 100%;
                    }}

                    .chart-row {{
                        display: grid;
                        gap: 20px;
                        width: 100%;
                    }}

                    .chart-wrapper {{
                        min-width: 0;
                        width: 100%;
                    }}

                    .chart-stack {{
                        display: flex;
                        flex-direction: column;
                        gap: 20px;
                    }}

                    .chart-stack:has(.chart-wrapper.maximized) {{
                        display: contents;
                    }}

                    .chart-wrapper.hidden {{
                        display: none;
                    }}

                    .chart-wrapper.maximized {{
                        grid-column: 1 / -1;
                        width: 100%;
                    }}

                    .chart-title-row {{
                        display: flex;
                        justify-content: space-between;
                        align-items: center;
                        gap: 10px;
                        margin-bottom: 10px;
                        width: 100%;
                        box-sizing: border-box;
                    }}

                    .chart-title {{
                        color: {accent_color};
                        font-size: 18px;
                        margin: 0;
                    }}

                    .maximize-btn {{
                        background-color: {accent_color};
                        color: {self.maxbtn_color};
                        border: none;
                        border-radius: 5px;
                        padding: 8px 12px;
                        cursor: pointer;
                        font-weight: bold;
                    }}

                    .maximize-btn:hover {{
                        filter: brightness(1.12);
                    }}

                    .maximize-btn.hidden {{
                        display: none;
                    }}
                    


                    .chart-card {{
                        background-color: {self.ChartBorder_color};
                        border: 2px solid {accent_color};
                        border-radius: 8px;
                        padding: 15px;
                        width: 100%;
                        box-sizing: border-box;
                        height: calc(clamp(240px, 50.6vh, 400px) * var(--chart-height-scale, 1));
                        overflow: hidden;
                    }}



                    .chart-wrapper.maximized .chart-card {{
                        height: clamp(384px, 80vh, 824px);
                        width: 100%;
                    }}

                    .chart-card .dash-graph,
                    .chart-card .js-plotly-plot {{
                        height: 100% !important;
                    }}

                    .chart-wrapper.maximized .chart-card .dash-graph,
                    .chart-wrapper.maximized .chart-card .js-plotly-plot {{
                        height: 100% !important;
                    }}

                    .empty-state {{
                        min-height: 300px;
                        border: 1px dashed #777;
                        border-radius: 6px;
                        display: flex;
                        align-items: center;
                        justify-content: center;
                        color: #ff00ea;
                        font-weight: bold;
                        text-align: center;
                    }}

                    @media (max-width: 1200px) {{
                        .chart-row {{
                            gap: 16px;
                        }}
                    }}

                    @media (max-width: 850px) {{
                        .dashboard-main {{
                            flex-direction: column;
                        }}

                        .insights-sidebar {{
                            width: 100%;
                            border-right: none;
                            border-bottom: 3px solid {accent_color};
                        }}

                        .chart-row {{
                            grid-template-columns: 1fr;
                        }}
                    }}
                </style>
            </head>
            <body>
                {{%app_entry%}}
                <footer>
                    {{%config%}}
                    {{%scripts%}}
                    {{%renderer%}}
                </footer>
            </body>
        </html>
        """

        def styled_chart(chart):
            figure = deepcopy(chart)
            try:
                figure.update_layout(
                    paper_bgcolor= self.outterchart_bg,
                    plot_bgcolor= self.innerChart_bg,
                    font={"color": self.chat_text_color},
                    dragmode="pan",
                    uirevision="dashforge",
                    margin={"l": 40, "r": 20, "t": 20, "b": 40},
                )
            except AttributeError:
                if isinstance(figure, dict):
                    figure.setdefault("layout", {})
                    figure["layout"].update(
                        {
                            "paper_bgcolor": self.outterchart_bg,
                            "plot_bgcolor": self.innerChart_bg,
                            "font": {"color": self.chat_text_color},
                            "dragmode": "pan",
                            "uirevision": "dashforge",
                            "margin": {"l": 40, "r": 20, "t": 20, "b": 40},
                        }
                    )
            return figure

        def _row_sizes_for(row_index: int):
            if row_index >= len(self.custom_sizes):
                return None
            return self.custom_sizes[row_index]

        def _chart_height_style(size_spec):
            if size_spec is None:
                return {}
            return {"--chart-height-scale": str(size_spec[1] / 100)}

        def _row_grid_style(row_sizes, row_length: int):
            if row_sizes is None:
                return {"gridTemplateColumns": f"repeat({row_length}, minmax(0, 1fr))"}

            def _column_width(size_spec):
                if size_spec is None:
                    return 100
                if all(isinstance(value, (int, float)) for value in size_spec):
                    return size_spec[0]
                for card_size in size_spec:
                    if card_size is not None:
                        return card_size[0]
                return 100

            return {
                "gridTemplateColumns": " ".join(
                    f"minmax(0, {_column_width(size_spec)}fr)"
                    for size_spec in row_sizes
                )
            }

        def _build_chart_card(chart, index, size_spec):
            max_button_enabled = True if not self.max_buttons else self.max_buttons[index - 1]
            button_class_name = "maximize-btn" if max_button_enabled else "maximize-btn hidden"
            title_text = self.chart_titles[index - 1] if index <= len(self.chart_titles) else f"Chart {index}"
            subtitle_text = self.chart_subtitles[index - 1] if index <= len(self.chart_subtitles) else None

            title_children = []
            if title_text is not None:
                title_children.append(html.H3(title_text, className="chart-title"))
            if subtitle_text is not None:
                title_children.append(html.Div(subtitle_text, className="chart-subtitle"))
            if not title_children:
                title_children = [html.Div()]

            if isinstance(chart, TextBox):
                return html.Div(
                    [
                        html.Button(
                            id=f"chart-toggle-{index}",
                            hidden=True,
                        ),
                        chart.render(),
                    ],
                    id=f"chart-wrapper-{index}",
                    className="chart-wrapper",
                )
            
            return html.Div(
                [
                    html.Div(
                        [
                            html.Div(title_children),
                            html.Button(
                                "\u26F6",
                                id=f"chart-toggle-{index}",
                                n_clicks=0,
                                className=button_class_name,
                                title="Maximize chart",
                            ),
                        ],
                        className="chart-title-row",
                    ),
                    html.Div(
                        dcc.Graph(
                            figure=styled_chart(chart),
                            config={
                                "displayModeBar": True,
                                "displaylogo": False,
                                "scrollZoom": True,
                                "responsive": True,
                            },
                        ),
                        className="chart-card",
                        style=_chart_height_style(size_spec),
                    ),
                ],
                id=f"chart-wrapper-{index}",
                className="chart-wrapper",
            )

        chart_rows = []
        if self.charts:
            i = 0
            j = 0
            card_index = 0
            while i < len(self.charts):
                if j < len(self.chart_per_row):
                    row_size = self.chart_per_row[j]
                else:
                    row_size = 3
                j += 1
                row_charts = self.charts[i:i + row_size]
                row_sizes = _row_sizes_for(len(chart_rows))
                row_cards = []

                for offset, chart in enumerate(row_charts):
                    charts_in_stack = chart if isinstance(chart, list) else [chart]
                    size_spec = row_sizes[offset] if row_sizes is not None and offset < len(row_sizes) else None
                    stacked_cards = []
                    for k in range(len(charts_in_stack)):
                        card_index += 1
                        if size_spec is None:
                            card_size = None
                        elif all(isinstance(value, (int, float)) for value in size_spec):
                            card_size = size_spec
                        else:
                            card_size = size_spec[k] if k < len(size_spec) else None

                        stacked_cards.append(
                            _build_chart_card(charts_in_stack[k], card_index, card_size)
                        )

                    if len(stacked_cards) == 1:
                        row_cards.append(stacked_cards[0])
                    else:
                        row_cards.append(html.Div(stacked_cards, className="chart-stack"))

                i += row_size
                chart_rows.append(
                    html.Div(
                        row_cards,
                        className="chart-row",
                        style=_row_grid_style(row_sizes, len(row_charts)),
                    )
                )
        else:
            chart_rows = [
                html.Div(
                    [
                        html.H3("Chart", className="chart-title"),
                        html.Div("No charts added yet.", className="empty-state"),
                    ],
                    className="chart-row",
                    style={"gridTemplateColumns": "minmax(0, 1fr)"},
                )
            ]
        logo_src = None
        if self.Logo:
            logo_src = self.Logo
            if not (
                logo_src.startswith("http://")
                or logo_src.startswith("https://")
                or logo_src.startswith("/")
                or logo_src.startswith("data:")
            ):
                logo_src = f"/files/{logo_src}"

        header_comp = html.Header(
            [
                html.Img(src=logo_src, alt="Logo", className="dashboard-logo") if logo_src is not None else None,
                html.H1(self.Title or "Dashboard"),
                html.Button("Export Image",
                            id="export-toggle",
                            n_clicks=0,
                            className="page-toggle-btn",
                ) if self.Iexport_button else None,
                html.Button(
                    "Page 2",
                    id="page-toggle",
                    n_clicks=0,
                    className="page-toggle-btn",
                ) if self.dataset is not None else None,
            ],
            className="dashboard-header",
        )
        def _retrieve_timestamp():
            if self.footer_text:
                return html.P(f"Generated on {self.Time}", className="Timestamp-with-footer")
            else:
                return html.P(f"Generated on {self.Time}", className="Timestamp-only")

        dataset_page = None
        if self.dataset is not None:
            dataset_page = html.Main(
                html.Div(
                    [
                        html.Div(
                            [
                                html.H2(self.data_name, className="dataset-title"),
                                html.Span(
                                    f"{len(self.dataset):,} rows · {len(self.dataset.columns):,} columns",
                                    className="dataset-summary",
                                ),
                            ],
                            className="dataset-heading",
                        ),
                        dash_table.DataTable(
                            id="data-table",
                            columns=[{"name": str(column), "id": str(column)} for column in self.dataset.columns],
                            data=self.dataset.rename(columns=str).to_dict("records"),
                            page_size=20,
                            sort_action="native",
                            filter_action="native",
                            style_table={"overflowX": "auto"},
                            style_header={
                                "backgroundColor": accent_color,
                                "color": self.maxbtn_color,
                                "fontWeight": "bold",
                                "border": f"1px solid {accent_color}",
                            },
                            style_data={
                                "backgroundColor": self.kPICard_color,
                                "color": self.chat_text_color,
                                "border": f"1px solid {self.ChartBorder_color}",
                            },
                            style_cell={
                                "padding": "12px",
                                "minWidth": "120px",
                                "width": "120px",
                                "maxWidth": "320px",
                                "textAlign": "left",
                                "fontFamily": safe_font_family,
                                "whiteSpace": "normal",
                                "height": "auto",
                            },
                            style_filter={
                                "backgroundColor": self.outterchart_bg,
                                "color": self.chat_text_color,
                            },
                        ),
                    ],
                    className="dataset-card",
                ),
                className="dataset-page-main",
            )

        self.app.layout = html.Div(
            [
                dcc.Store(id="maximized-chart"),
                dcc.Store(id="export-image-status"),
                header_comp if not self.header_option else None,
                html.Div(
                    [
                        html.Aside([
                                    html.Div(
                                        [
                                            html.Div(kpi_name, className="insight-label"),
                                            html.Div(kpi_value, className="insight-value"),
                                        ],
                                        className="insight-card",
                                    )
                                    for kpi_name, kpi_value in self.kpi.items()
                                ]
                                   , className="insights-sidebar") if self.insights else None,
                        html.Main(
                            html.Div(
                                html.Div(chart_rows, id="chart-grid", className="chart-grid"),
                                className="dashboard-content",
                            ),
                            className="charts-main",
                        ),
                    ],
                    className="dashboard-main",
                    id="page-one",
                ),
                html.Div(
                    dataset_page,
                    className="dashboard-main",
                    id="page-two",
                    style={"display": "none"},
                ),
                html.Footer(
                    html.Div([
                        html.Div(self.footer_text, className="dashboard-footer-text") if self.footer_text else None,
                        _retrieve_timestamp() if self.timestamp else None
                    ], className="dashboard-footer-content"),
                    className="dashboard-footer",
                ) if self.footer_text or self.timestamp else None,
            ],
            className="dashboard-shell",
        )

        if not self.header_option and self.dataset is not None:
            @self.app.callback(
                Output("page-one", "style"),
                Output("page-two", "style"),
                Output("page-toggle", "children"),
                Input("page-toggle", "n_clicks"),
            )
            def toggle_page(n_clicks):
                showing_page_two = n_clicks and n_clicks % 2 == 1

                if showing_page_two:
                    return {"display": "none"}, {"display": "flex"}, "Dashboard"

                return {"display": "flex"}, {"display": "none"}, "Page 2"

        if self.Iexport_button:
            self.app.clientside_callback(
                """
                async function(_) {
                    const dashboard = document.querySelector('.dashboard-shell');
                    if (!dashboard) {
                        throw new Error('Dashboard element was not found.');
                    }

                    // Let the button's pressed/focus state finish rendering before capture.
                    await new Promise(requestAnimationFrame);
                    const canvas = await html2canvas(dashboard, {
                        backgroundColor: null,
                        scale: window.devicePixelRatio || 1,
                        useCORS: true,
                    });

                    const link = document.createElement('a');
                    link.download = 'dashforge-dashboard.png';
                    link.href = canvas.toDataURL('image/png');
                    document.body.appendChild(link);
                    link.click();
                    link.remove();

                    // The store is only a callback target; the click count is ignored.
                    return { exportedAt: new Date().toISOString() };
                }
                """,
                Output("export-image-status", "data"),
                Input("export-toggle", "n_clicks"),
                prevent_initial_call=True,
            )

        if self.charts:
            chart_count = sum(len(chart) if isinstance(chart, list) else 1 for chart in self.charts)

            self.app.clientside_callback(
                """
                function() {
                    const currentChart = arguments[arguments.length - 1];
                    const triggered = dash_clientside.callback_context.triggered;

                    if (!triggered.length) {
                        return currentChart;
                    }

                    const buttonId = triggered[0].prop_id.split('.')[0];
                    if (!buttonId.startsWith('chart-toggle-')) {
                        return currentChart;
                    }

                    const selectedChart = buttonId.replace('chart-toggle-', '');
                    window.requestAnimationFrame(() => window.dispatchEvent(new Event('resize')));
                    return currentChart === selectedChart ? null : selectedChart;
                }
                """,
                Output("maximized-chart", "data"),
                [Input(f"chart-toggle-{index}", "n_clicks") for index in range(1, chart_count + 1)],
                State("maximized-chart", "data"),
                prevent_initial_call=True,
            )

            self.app.clientside_callback(
                """
                function(maximizedChart) {
                    const gridClass = maximizedChart ? 'chart-grid maximized' : 'chart-grid';
                    const wrapperClasses = [];
                    const buttonLabels = [];

                    for (let index = 1; index <= %d; index++) {
                        const chartId = String(index);
                        if (!maximizedChart) {
                            wrapperClasses.push('chart-wrapper');
                            buttonLabels.push('⛶');
                        } else if (maximizedChart === chartId) {
                            wrapperClasses.push('chart-wrapper maximized');
                            buttonLabels.push('Back');
                        } else {
                            wrapperClasses.push('chart-wrapper hidden');
                            buttonLabels.push('⛶');
                        }
                    }

                    window.requestAnimationFrame(() => window.dispatchEvent(new Event('resize')));
                    return [gridClass, ...wrapperClasses, ...buttonLabels];
                }
                """ % chart_count,
                Output("chart-grid", "className"),
                [Output(f"chart-wrapper-{index}", "className") for index in range(1, chart_count + 1)],
                [Output(f"chart-toggle-{index}", "children") for index in range(1, chart_count + 1)],
                Input("maximized-chart", "data"),
                prevent_initial_call=True,
            )

        return self.app

    def run(self):
        """Start the configured Dash server.

        Call :meth:`build_dashboard` first. The server uses the port and debug
        values configured with :meth:`set_port` and :meth:`set_debug`.
        """
        self.app.run(debug=self.debug, port=self.port)


class TextBox():
    """A styled written-content card that can be placed alongside charts.

    Add a TextBox with :meth:`Dashboard.add_chart` just like a Plotly figure.
    Its optional title and subtitle are rendered inside the component, making
    it useful for dashboard headers, explanations, and narrative insights.

    Example:
        >>> summary = TextBox(
        ...     "Revenue is up 12% month over month.",
        ...     title="Revenue overview",
        ...     background_color="#0B2239",
        ...     border_radius=12,
        ... )
        >>> dashboard.add_chart([summary, revenue_chart])
    """

    def __init__(self, body: str, 
                 color: Color = "#e0e0e0", 
                 font_size: int = 14,
                 font: str = "Arial",
                 Top_margin: int = 0,
                 Bottom_margin: int = 0,
                 box_outline: bool = False,
                 outline_thickness: int = 1,
                 outline_color: Color = "#e0e0e0",
                 title: str = None,
                 subtitle: str = None,
                 text_align: str = "center",
                 padding: int = 20,
                 vertical_padding: int = None,
                 horizontal_padding: int = None,
                 border_radius: int = 0,
                 background_color: Color = None,
                 font_weight: str = "normal",
                 font_style: str = "normal",
                 letter_spacing: int = 0,
                 box_shadow: str = None,
                 title_body_gap: int = 12,
                 title_font_size: int = None,
                 subtitle_font_size: int = None
                 ):
        """Configure the text and visual treatment of a TextBox.

        ``padding`` sets all sides. Set it to ``None`` when using
        ``vertical_padding`` and/or ``horizontal_padding`` for independent
        control.

        Example:
            >>> TextBox(
            ...     "Renewal risk is concentrated in the mid-market segment.",
            ...     title="Customer insight",
            ...     color="#E2E8F0",
            ...     text_align="left",
            ...     background_color="#0B2239",
            ...     box_outline=True,
            ...     border_radius=14,
            ... )
        """
        self.text = body
        self.font = font
        self.color = color
        self.font_size = font_size
        self.Top_margin = Top_margin
        self.Bottom_margin = Bottom_margin
        self.box_outline = box_outline
        self.outline_thickness = outline_thickness
        self.outline_color = outline_color
        self.title = title
        self.subtitle = subtitle
        self.text_align = text_align
        self.padding = padding
        self.vertical_padding = vertical_padding
        self.horizontal_padding = horizontal_padding
        self.border_radius = border_radius
        self.background_color = background_color
        self.font_weight = font_weight
        self.font_style = font_style
        self.letter_spacing = letter_spacing
        self.box_shadow = box_shadow
        self.title_body_gap = title_body_gap
        self.title_font_size = title_font_size
        self.subtitle_font_size = subtitle_font_size

    def render(self):
        style = {
            "color": self.color,
            "fontSize": f"{self.font_size}px",
            "fontFamily": self.font,
            "marginTop": f"{self.Top_margin}px",
            "marginBottom": f"{self.Bottom_margin}px",
            "textAlign": self.text_align,
            "borderRadius": f"{self.border_radius}px",
            "fontWeight": self.font_weight,
            "fontStyle": self.font_style,
            "letterSpacing": f"{self.letter_spacing}px",
        }

        if self.padding is not None:
            style["padding"] = f"{self.padding}px"
        if self.vertical_padding is not None:
            style["paddingTop"] = f"{self.vertical_padding}px"
            style["paddingBottom"] = f"{self.vertical_padding}px"
        if self.horizontal_padding is not None:
            style["paddingLeft"] = f"{self.horizontal_padding}px"
            style["paddingRight"] = f"{self.horizontal_padding}px"

        if self.box_outline:
            style["border"] = f"{self.outline_thickness}px solid {self.outline_color}"
        if self.background_color is not None:
            style["backgroundColor"] = self.background_color
        if self.box_shadow is not None:
            style["boxShadow"] = self.box_shadow

        heading_children = []
        if self.title is not None:
            title_style = {}
            if self.title_font_size is not None:
                title_style["fontSize"] = f"{self.title_font_size}px"
            heading_children.append(html.H3(self.title, style=title_style))
        if self.subtitle is not None:
            subtitle_style = {}
            if self.subtitle_font_size is not None:
                subtitle_style["fontSize"] = f"{self.subtitle_font_size}px"
            heading_children.append(html.P(self.subtitle, style=subtitle_style))

        children = []
        if heading_children:
            children.append(
                html.Div(
                    heading_children,
                    style={"marginBottom": f"{self.title_body_gap}px"},
                )
            )
        children.append(self.text)

        return html.Div(children, style=style)
