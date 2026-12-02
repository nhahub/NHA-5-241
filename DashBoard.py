from pathlib import Path

import pandas as pd
import plotly.express as px
from dash import Dash, dcc, html, Input, Output, callback
import dash_ag_grid as dag


BASE_DIR = Path(__file__).resolve().parent
candidate_files = [
    BASE_DIR / "clean_data.csv",
    Path(r"C:\Users\HP\Downloads\grade project\clean_data.csv"),
    BASE_DIR / "HR_Attrition_PowerBI.csv",
]
data_path = next((p for p in candidate_files if p.exists()), candidate_files[0])
df = pd.read_csv(data_path)

if "Attrition" in df.columns:
    df["Attrition"] = df["Attrition"].astype(str).str.strip().replace(
        {
            "1": "Yes",
            "0": "No",
            "true": "Yes",
            "false": "No",
            "True": "Yes",
            "False": "No",
        }
    )
if "OverTime" in df.columns:
    df["OverTime"] = df["OverTime"].astype(str).str.strip().replace(
        {
            "1": "Yes",
            "0": "No",
            "true": "Yes",
            "false": "No",
            "True": "Yes",
            "False": "No",
        }
    )

df["_row_id"] = range(len(df))

numeric_columns = [
    "Age",
    "MonthlyIncome",
    "DistanceFromHome",
    "TotalWorkingYears",
    "YearsAtCompany",
    "YearsInCurrentRole",
    "YearsSinceLastPromotion",
    "YearsWithCurrManager",
    "JobSatisfaction",
    "EnvironmentSatisfaction",
    "WorkLifeBalance",
]
column_labels = {
    "Age": "Age",
    "MonthlyIncome": "Monthly Income",
    "DistanceFromHome": "Distance From Home",
    "TotalWorkingYears": "Total Working Years",
    "YearsAtCompany": "Years at Company",
    "YearsInCurrentRole": "Years in Current Role",
    "YearsSinceLastPromotion": "Years Since Last Promotion",
    "YearsWithCurrManager": "Years with Current Manager",
    "JobSatisfaction": "Job Satisfaction (1–4)",
    "EnvironmentSatisfaction": "Environment Satisfaction (1–4)",
    "WorkLifeBalance": "Work-Life Balance (1–4)",
}
available_numeric_columns = [c for c in numeric_columns if c in df.columns]

# Support raw categorical columns or One-Hot encoded columns for Department / JobRole
raw_category_col = (
    "Department"
    if "Department" in df.columns
    else ("JobRole" if "JobRole" in df.columns else None)
)
onehot_role_cols = [c for c in df.columns if c.startswith("JobRole_")]
onehot_dept_cols = [c for c in df.columns if c.startswith("Department_")]
onehot_bar_cols = onehot_role_cols if onehot_role_cols else onehot_dept_cols
bar_title_text = (
    "Attrition Rate by Department"
    if (
        raw_category_col == "Department"
        or (not raw_category_col and onehot_dept_cols and not onehot_role_cols)
    )
    else "Attrition Rate by Job Role"
)

comparison_category = (
    "OverTime"
    if "OverTime" in df.columns
    else ("JobSatisfaction" if "JobSatisfaction" in df.columns else None)
)

filter_specs = [
    ("Department", "Department"),
    ("OverTime", "OverTime"),
    ("Attrition", "Attrition"),
]
filter_specs = [(c, label) for c, label in filter_specs if c in df.columns]

table_fields = [
    ("Attrition", "Attrition"),
    ("Department", "Department"),
    ("JobRole", "Job Role"),
    ("Age", "Age"),
    ("MonthlyIncome", "Monthly Income"),
    ("OverTime", "OverTime"),
    ("JobSatisfaction", "Job Satisfaction"),
    ("YearsAtCompany", "Years at Company"),
]
available_table_fields = [(c, label) for c, label in table_fields if c in df.columns]

col_defs = [
    {
        "field": c,
        "headerName": label,
        "sortable": True,
        "filter": True,
        "resizable": True,
        **(
            {"type": "numericColumn"}
            if c in {"Age", "MonthlyIncome", "JobSatisfaction", "YearsAtCompany"}
            else {}
        ),
    }
    for c, label in available_table_fields
]

app = Dash(__name__)

CARD_STYLE = {
    "background": "white",
    "borderRadius": "12px",
    "padding": "18px",
    "boxShadow": "0 2px 10px #00000012",
    "flex": "1",
    "minWidth": "180px",
    "textAlign": "center",
}
FILTER_STYLE = {"flex": "1", "minWidth": "180px"}


def category_filter(column, label):
    values = sorted(df[column].dropna().unique().tolist(), key=str)
    return html.Div(
        [
            html.Label(label),
            dcc.Dropdown(
                id=f"filter_{column}",
                options=[{"label": str(v), "value": v} for v in values],
                multi=True,
                placeholder="All",
                clearable=True,
            ),
        ],
        style=FILTER_STYLE,
    )


def build_attrition_bar(filtered_df):
    if "Attrition" not in filtered_df.columns or len(filtered_df) == 0:
        return px.bar(template="plotly_white")

    is_left = filtered_df["Attrition"].eq("Yes")

    if raw_category_col:
        bar_data = (
            filtered_df.assign(_left=is_left)
            .groupby(raw_category_col, dropna=False)
            .agg(total=("_row_id", "size"), departed=("_left", "sum"))
            .reset_index()
        )
        bar_data["attrition_rate"] = (
            bar_data["departed"] / bar_data["total"].replace(0, pd.NA) * 100
        ).fillna(0)
        bar_data["rate_label"] = bar_data["attrition_rate"].map(lambda v: f"{v:.1f}%")
        fig = px.bar(
            bar_data,
            x=raw_category_col,
            y="attrition_rate",
            text="rate_label",
            labels={
                raw_category_col: "Department" if raw_category_col == "Department" else "Job Role",
                "attrition_rate": "Attrition Rate (%)",
            },
            color_discrete_sequence=["#D17C42"],
        )
        fig.update_layout(template="plotly_white", yaxis_title="Attrition Rate (%)", xaxis_title="")
        return fig

    if onehot_bar_cols:
        rows = []
        for col in onehot_bar_cols:
            mask = filtered_df[col] == 1
            count = int(mask.sum())
            if count > 0:
                rate = float(is_left[mask].mean() * 100)
                clean_name = col.replace("JobRole_", "").replace("Department_", "").replace("_", " ")
                rows.append(
                    {
                        "Category": clean_name,
                        "attrition_rate": rate,
                        "rate_label": f"{rate:.1f}%",
                    }
                )
        if rows:
            bar_data = pd.DataFrame(rows).sort_values("attrition_rate", ascending=False)
            fig = px.bar(
                bar_data,
                x="Category",
                y="attrition_rate",
                text="rate_label",
                labels={"Category": "Category", "attrition_rate": "Attrition Rate (%)"},
                color_discrete_sequence=["#D17C42"],
            )
            fig.update_layout(template="plotly_white", yaxis_title="Attrition Rate (%)", xaxis_title="")
            return fig

    return px.bar(template="plotly_white")


app.layout = html.Div(
    [
        html.H1("Employee Attrition Analytics Dashboard", style={"textAlign": "center"}),
        html.Div(
            [
                html.Div([html.Div("Total Employees"), html.H2(id="kpi_employees")], style=CARD_STYLE),
                html.Div([html.Div("Attrition Rate"), html.H2(id="kpi_attrition")], style=CARD_STYLE),
                html.Div([html.Div("Average Monthly Income"), html.H2(id="kpi_income")], style=CARD_STYLE),
                html.Div([html.Div("OverTime Rate"), html.H2(id="kpi_overtime")], style=CARD_STYLE),
            ],
            style={"display": "flex", "gap": "14px", "flexWrap": "wrap", "margin": "20px 0"},
        ),
        html.Div(
            [
                html.H3("Categorical Filters", style={"margin": 0}),
                html.Button(
                    "Reset Filters & Selection",
                    id="reset_btn",
                    n_clicks=0,
                    style={
                        "padding": "8px 14px",
                        "borderRadius": "8px",
                        "border": "1px solid #cbd5e1",
                        "background": "white",
                        "cursor": "pointer",
                        "fontFamily": "Arial",
                    },
                ),
            ],
            style={
                "display": "flex",
                "justifyContent": "space-between",
                "alignItems": "center",
                "marginBottom": "10px",
            },
        ),
        html.Div(
            [category_filter(c, label) for c, label in filter_specs],
            style={"display": "flex", "gap": "14px", "flexWrap": "wrap", "marginBottom": "20px"},
        ),
        html.P("Select Scatter Plot Axes:"),
        html.Div(
            [
                html.Div(
                    [
                        html.Label("X-Axis"),
                        dcc.Dropdown(
                            id="selected_column_x",
                            options=[{"label": column_labels[c], "value": c} for c in available_numeric_columns],
                            value=(
                                "YearsAtCompany"
                                if "YearsAtCompany" in available_numeric_columns
                                else (available_numeric_columns[0] if available_numeric_columns else None)
                            ),
                            clearable=False,
                        ),
                    ],
                    style=FILTER_STYLE,
                ),
                html.Div(
                    [
                        html.Label("Y-Axis"),
                        dcc.Dropdown(
                            id="selected_column_y",
                            options=[{"label": column_labels[c], "value": c} for c in available_numeric_columns],
                            value=(
                                "MonthlyIncome"
                                if "MonthlyIncome" in available_numeric_columns
                                else (available_numeric_columns[-1] if available_numeric_columns else None)
                            ),
                            clearable=False,
                        ),
                    ],
                    style=FILTER_STYLE,
                ),
            ],
            style={"display": "flex", "gap": "14px", "flexWrap": "wrap", "marginBottom": "10px"},
        ),
        dcc.Graph(
            id="scatter_plot",
            config={"displaylogo": False, "modeBarButtonsToAdd": ["select2d", "lasso2d"]},
        ),
        html.Div(
            [
                html.Div(
                    [
                        html.H3(bar_title_text),
                        dcc.Graph(id="attrition_bar"),
                    ],
                    style={"flex": "1", "minWidth": "320px"},
                ),
                html.Div(
                    [
                        html.H3(
                            "Attrition Rate by OverTime"
                            if comparison_category == "OverTime"
                            else "Attrition Rate by Job Satisfaction"
                        ),
                        dcc.Graph(id="comparison_chart"),
                    ],
                    style={"flex": "1", "minWidth": "320px"},
                ),
            ],
            style={"display": "flex", "gap": "18px", "flexWrap": "wrap"},
        ),
        html.H2(id="table_title", children="Employee Records"),
        dag.AgGrid(
            id="data_table",
            columnDefs=col_defs,
            rowData=[],
            defaultColDef={"sortable": True, "filter": True, "resizable": True},
            dashGridOptions={"pagination": True, "paginationPageSize": 15},
            style={"height": "450px", "width": "100%"},
        ),
    ],
    style={
        "direction": "ltr",
        "fontFamily": "Arial",
        "maxWidth": "1400px",
        "margin": "auto",
        "padding": "20px",
        "background": "#f5f7fa",
    },
)

filter_inputs = [Input(f"filter_{c}", "value") for c, _ in filter_specs]


@callback(
    [Output(f"filter_{c}", "value") for c, _ in filter_specs] + [Output("scatter_plot", "selectedData")],
    Input("reset_btn", "n_clicks"),
    prevent_initial_call=True,
)
def reset_filters_and_selection(n_clicks):
    return [None for _ in filter_specs] + [None]


@callback(
    Output("kpi_employees", "children"),
    Output("kpi_attrition", "children"),
    Output("kpi_income", "children"),
    Output("kpi_overtime", "children"),
    Output("scatter_plot", "figure"),
    Output("attrition_bar", "figure"),
    Output("comparison_chart", "figure"),
    Output("data_table", "rowData"),
    Output("table_title", "children"),
    Input("selected_column_x", "value"),
    Input("selected_column_y", "value"),
    Input("scatter_plot", "selectedData"),
    *filter_inputs,
)
def update_dashboard(selected_x, selected_y, selected_data, *filter_values):
    filtered = df.copy()
    for (column, _), values in zip(filter_specs, filter_values):
        if values:
            filtered = filtered[filtered[column].isin(values)]

    total = len(filtered)
    attrition_rate = (
        (filtered["Attrition"].eq("Yes").mean() * 100)
        if total and "Attrition" in filtered.columns
        else 0
    )
    income_avg = (
        filtered["MonthlyIncome"].mean()
        if total and "MonthlyIncome" in filtered.columns
        else 0
    )
    overtime_rate = (
        (filtered["OverTime"].eq("Yes").mean() * 100)
        if total and "OverTime" in filtered.columns
        else 0
    )

    if selected_x and selected_y:
        hover = [c for c in ["Department", "JobRole", "Age", "OverTime"] if c in filtered.columns]
        scatter = px.scatter(
            filtered,
            x=selected_x,
            y=selected_y,
            color="Attrition" if "Attrition" in filtered.columns else None,
            color_discrete_map={"No": "#247C9B", "Yes": "#D17C42"},
            custom_data=["_row_id"],
            hover_data=hover,
            labels={
                selected_x: column_labels.get(selected_x, selected_x),
                selected_y: column_labels.get(selected_y, selected_y),
                "Attrition": "Attrition",
            },
        )
        scatter.update_layout(
            template="plotly_white",
            dragmode="select",
            legend_title_text="Attrition",
        )
    else:
        scatter = px.scatter(template="plotly_white")

    bar = build_attrition_bar(filtered)

    if comparison_category and "Attrition" in filtered.columns and total:
        comp = (
            filtered.assign(_left=filtered["Attrition"].eq("Yes"))
            .groupby(comparison_category, dropna=False)
            .agg(total=("_row_id", "size"), departed=("_left", "sum"))
            .reset_index()
        )
        comp["attrition_rate"] = (
            comp["departed"] / comp["total"].replace(0, pd.NA) * 100
        ).fillna(0)
        comp["rate_label"] = comp["attrition_rate"].map(lambda v: f"{v:.1f}%")
        category_label = (
            "OverTime" if comparison_category == "OverTime" else "Job Satisfaction"
        )
        compare = px.bar(
            comp,
            x=comparison_category,
            y="attrition_rate",
            text="rate_label",
            labels={comparison_category: category_label, "attrition_rate": "Attrition Rate (%)"},
            color_discrete_sequence=["#247C9B"],
        )
        compare.update_layout(template="plotly_white", yaxis_title="Attrition Rate (%)")
    else:
        compare = px.bar(template="plotly_white")

    table_df = filtered
    title_text = f"Employee Records ({len(table_df):,})"

    if selected_data and selected_data.get("points"):
        selected_ids = {
            point["customdata"][0]
            for point in selected_data["points"]
            if isinstance(point.get("customdata"), (list, tuple)) and len(point["customdata"]) > 0
        }
        if selected_ids:
            table_df = filtered[filtered["_row_id"].isin(selected_ids)]
            title_text = f"Selected Employee Records ({len(table_df):,})"

    fields = [c for c, _ in available_table_fields]
    return (
        f"{total:,}",
        f"{attrition_rate:.1f}%",
        f"{income_avg:,.0f}",
        f"{overtime_rate:.1f}%",
        scatter,
        bar,
        compare,
        table_df[fields].to_dict("records"),
        title_text,
    )


if __name__ == "__main__":
    app.run(debug=False)