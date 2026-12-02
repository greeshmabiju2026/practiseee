from html import escape
from pathlib import Path
from string import Template

import pandas as pd
import plotly.express as px
import streamlit as st


APP_DIR = Path(__file__).resolve().parent
DATA_FILE = APP_DIR / "data" / "G1_cleaned.csv"
STYLE_FILE = APP_DIR / "static" / "style.css"
HERO_TEMPLATE = APP_DIR / "templates" / "hero.html"
NOTE_TEMPLATE = APP_DIR / "html" / "data_note.html"

REQUIRED_COLUMNS = {
    "Response_ID",
    "Age",
    "Gender",
    "Country_Region",
    "Online_Shopping_Frequency",
    "Preferred_Platform",
    "Top_Spending_Category",
    "Online_Shopping_Satisfaction_Score",
    "Best_Shopping_Mode",
}

MODE_LABELS = {
    "Online": "Online",
    "Offline": "In-store",
    "Equal / both": "Both equally",
    "Not answered": "Not answered",
}

CHART_COLORS = ["#54d6ad", "#72a7ff", "#ffbe6b", "#c99cff", "#ff8297", "#74d7df"]


@st.cache_data
def load_data() -> pd.DataFrame:
    if not DATA_FILE.is_file():
        raise FileNotFoundError(f"Dataset not found: {DATA_FILE}")

    data = pd.read_csv(DATA_FILE)
    missing_columns = REQUIRED_COLUMNS - set(data.columns)
    if missing_columns:
        raise ValueError(
            "The dataset is missing required columns: "
            + ", ".join(sorted(missing_columns))
        )

    for column in data.select_dtypes(include="object").columns:
        data[column] = data[column].fillna("").astype(str).str.strip()

    for column in (
        "Age",
        "Online_Shopping_Satisfaction_Score",
        "Review_Influence_Score",
        "Social_Ads_Influence_Score",
        "Price_Comparison_Frequency",
        "Discount_Importance_Score",
        "Likely_To_Buy_After_Ad_Score",
        "Trust_In_Online_Reviews_Score",
    ):
        if column in data:
            data[column] = pd.to_numeric(data[column], errors="coerce")

    for column in (
        "Gender",
        "Country_Region",
        "Online_Shopping_Frequency",
        "Preferred_Platform",
        "Top_Spending_Category",
        "Best_Shopping_Mode",
    ):
        data[column] = data[column].replace("", "Not answered")

    return data


def render_template(path: Path, **values: str) -> str:
    if not path.is_file():
        raise FileNotFoundError(f"Required template not found: {path}")
    return Template(path.read_text(encoding="utf-8")).safe_substitute(values)


def apply_filters(data: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    st.sidebar.header("Explore responses")

    countries = sorted(data["Country_Region"].dropna().unique().tolist())
    selected_countries = st.sidebar.multiselect(
        "Country / region", countries, default=countries
    )

    genders = sorted(data["Gender"].dropna().unique().tolist())
    selected_genders = st.sidebar.multiselect("Gender", genders, default=genders)

    modes = sorted(data["Best_Shopping_Mode"].dropna().unique().tolist())
    selected_modes = st.sidebar.multiselect(
        "Preferred shopping mode", modes, default=modes
    )

    age_values = data["Age"].dropna()
    if age_values.empty:
        raise ValueError("No valid ages are available for the age filter.")
    age_min, age_max = int(age_values.min()), int(age_values.max())
    if age_min == age_max:
        selected_age = (age_min, age_max)
        st.sidebar.caption(f"Age: {age_min}")
    else:
        selected_age = st.sidebar.slider(
            "Age range", min_value=age_min, max_value=age_max, value=(age_min, age_max)
        )

    eligible = data[
        data["Country_Region"].isin(selected_countries)
        & data["Gender"].isin(selected_genders)
        & data["Best_Shopping_Mode"].isin(selected_modes)
    ]
    age_missing_count = int(eligible["Age"].isna().sum())
    filtered = eligible[
        eligible["Age"].between(selected_age[0], selected_age[1], inclusive="both")
    ]
    st.sidebar.caption(f"{len(filtered):,} of {len(data):,} responses shown")
    return filtered, age_missing_count


def make_bar_chart(data: pd.DataFrame, column: str, title: str):
    counts = (
        data[column]
        .value_counts()
        .rename_axis("Response")
        .reset_index(name="Responses")
        .sort_values("Responses", ascending=True)
    )
    return px.bar(
        counts,
        x="Responses",
        y="Response",
        orientation="h",
        title=title,
        color="Response",
        color_discrete_sequence=CHART_COLORS,
    )


st.set_page_config(
    page_title="Shopper Signals",
    page_icon="🛍️",
    layout="wide",
    initial_sidebar_state="expanded",
)

if not STYLE_FILE.is_file():
    raise FileNotFoundError(f"Stylesheet not found: {STYLE_FILE}")
st.markdown(f"<style>{STYLE_FILE.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

data = load_data()
st.markdown(render_template(HERO_TEMPLATE), unsafe_allow_html=True)
filtered, age_missing_count = apply_filters(data)

if filtered.empty:
    st.warning("No responses match these filters. Choose at least one option in each filter.")
    st.stop()

valid_satisfaction = filtered["Online_Shopping_Satisfaction_Score"].dropna()
online_modes = filtered["Best_Shopping_Mode"].eq("Online").sum()
answered_modes = filtered["Best_Shopping_Mode"].ne("Not answered").sum()
online_share = online_modes / answered_modes * 100 if answered_modes else 0
average_age = filtered["Age"].mean()
average_satisfaction = valid_satisfaction.mean()

metric_columns = st.columns(4)
metric_columns[0].metric("Responses", f"{len(filtered):,}")
metric_columns[1].metric(
    "Online-first shoppers", f"{online_share:.1f}%", help="Share of answered shopping-mode responses"
)
metric_columns[2].metric("Average age", f"{average_age:.0f}" if pd.notna(average_age) else "—")
metric_columns[3].metric(
    "Avg. online satisfaction",
    f"{average_satisfaction:.1f} / 10" if pd.notna(average_satisfaction) else "—",
)

overview_tab, preferences_tab, records_tab = st.tabs(
    ["Overview", "Shopping preferences", "Response data"]
)

with overview_tab:
    left, right = st.columns(2)
    with left:
        mode_counts = (
            filtered["Best_Shopping_Mode"]
            .replace(MODE_LABELS)
            .value_counts()
            .rename_axis("Shopping mode")
            .reset_index(name="Responses")
        )
        mode_chart = px.pie(
            mode_counts,
            names="Shopping mode",
            values="Responses",
            hole=0.62,
            title="Preferred shopping mode",
            color_discrete_sequence=CHART_COLORS,
        )
        mode_chart.update_traces(textposition="inside", textinfo="percent+label")
        st.plotly_chart(mode_chart, width="stretch")
    with right:
        st.plotly_chart(
            make_bar_chart(filtered, "Top_Spending_Category", "Top spending category"),
            width="stretch",
        )

    satisfaction = filtered.dropna(subset=["Online_Shopping_Satisfaction_Score"])
    if not satisfaction.empty:
        satisfaction_by_mode = (
            satisfaction.groupby("Best_Shopping_Mode", as_index=False)[
                "Online_Shopping_Satisfaction_Score"
            ]
            .mean()
            .rename(
                columns={
                    "Best_Shopping_Mode": "Shopping mode",
                    "Online_Shopping_Satisfaction_Score": "Average satisfaction",
                }
            )
        )
        satisfaction_by_mode["Shopping mode"] = satisfaction_by_mode[
            "Shopping mode"
        ].replace(MODE_LABELS)
        chart = px.bar(
            satisfaction_by_mode,
            x="Shopping mode",
            y="Average satisfaction",
            title="Online satisfaction by preferred shopping mode",
            color="Shopping mode",
            color_discrete_sequence=CHART_COLORS,
            range_y=[0, 10],
        )
        st.plotly_chart(chart, width="stretch")

with preferences_tab:
    left, right = st.columns(2)
    with left:
        st.plotly_chart(
            make_bar_chart(filtered, "Preferred_Platform", "Preferred shopping platform"),
            width="stretch",
        )
    with right:
        st.plotly_chart(
            make_bar_chart(
                filtered, "Online_Shopping_Frequency", "Online shopping frequency"
            ),
            width="stretch",
        )

    if "Preferred_Payment_Method" in filtered.columns:
        st.plotly_chart(
            make_bar_chart(
                filtered, "Preferred_Payment_Method", "Preferred payment method"
            ),
            width="stretch",
        )

    influence_columns = [
        column
        for column in (
            "Review_Influence_Score",
            "Social_Ads_Influence_Score",
            "Price_Comparison_Frequency",
            "Discount_Importance_Score",
            "Likely_To_Buy_After_Ad_Score",
            "Trust_In_Online_Reviews_Score",
        )
        if column in filtered.columns
    ]
    if influence_columns:
        means = filtered[influence_columns].mean().sort_values()
        means.index = [
            label.replace("_", " ").replace("Score", "").strip()
            for label in means.index
        ]
        influence_data = means.rename("Average score").rename_axis("Signal").reset_index()
        st.subheader("What influences a purchase?")
        st.caption("Average response score on the survey's 1–10 scales.")
        influence_chart = px.bar(
            influence_data,
            x="Average score",
            y="Signal",
            orientation="h",
            color="Average score",
            color_continuous_scale=["#29415b", "#54d6ad"],
            range_x=[0, 10],
        )
        st.plotly_chart(influence_chart, width="stretch")

with records_tab:
    st.caption("Filter the dataset above, then download the matching records as a CSV.")
    st.dataframe(filtered, width="stretch", hide_index=True)
    st.download_button(
        "Download filtered responses",
        data=filtered.to_csv(index=False).encode("utf-8"),
        file_name="shopper_signals_filtered.csv",
        mime="text/csv",
    )

missing_count = int(filtered.isna().sum().sum())
st.markdown(
    render_template(
        NOTE_TEMPLATE,
        response_count=f"{len(filtered):,}",
        missing_count=f"{missing_count:,}",
        age_missing=f"{age_missing_count:,}",
    ),
    unsafe_allow_html=True,
)
