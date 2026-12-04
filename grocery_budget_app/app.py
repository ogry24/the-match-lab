from __future__ import annotations

from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
import hashlib


APP_DIR = Path(__file__).resolve().parent
DATA_PATH = APP_DIR / "data" / "store_price_history_recent.csv"

SUPERMARKETS = {
    "Номин Супермаркет",
    "Оргил Супермаркет",
    "E Март",
    "М-Март",
    "Сансар Супермаркет",
    "Миний сүлжээ",
}

PALETTE = {
    "ink": "#17372f",
    "green": "#1f7258",
    "mint": "#dcefe5",
    "lime": "#b6d978",
    "cream": "#f5f5ef",
    "muted": "#718079",
    "orange": "#f0a45b",
    "red": "#c65b4b",
}


st.set_page_config(
    page_title="Sags | Ulaanbaatar grocery planner",
    page_icon="🧺",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_data(show_spinner=False)
def load_prices(path: str) -> pd.DataFrame:
    """Load and normalize the source observations for consistent comparisons."""
    df = pd.read_csv(path, encoding="utf-8-sig")
    required = {
        "outlet", "outlet_slug", "product", "official_product_label",
        "observation_date", "price_mnt", "unit", "source_page", "product_page",
    }
    missing = required.difference(df.columns)
    if missing:
        raise ValueError(f"Dataset is missing required fields: {', '.join(sorted(missing))}")

    df["price_mnt"] = pd.to_numeric(df["price_mnt"], errors="coerce")
    df["date"] = pd.to_datetime(df["observation_date"], format="%Y.%m.%d", errors="coerce")
    df = df.dropna(subset=["price_mnt", "date", "outlet", "product"]).copy()
    df = df[df["price_mnt"] > 0].copy()

    # The source renderer dropped the opening guillemet from three brand labels.
    # Restore it for display and preserve branded flour/rice variants as distinct items.
    labels = df["official_product_label"].fillna("").astype(str).str.strip()
    labels = labels.str.replace("Улаанбаатар»", "«Улаанбаатар»", regex=False)
    labels = labels.str.replace("Алтан тариа»", "«Алтан тариа»", regex=False)
    labels = labels.str.replace("Эко»", "«Эко»", regex=False)
    df["item_key"] = labels.where(labels.ne(""), df["product"].astype(str))
    df["item_name"] = df["item_key"]
    df["location_type"] = df["outlet"].map(
        lambda value: "Supermarket" if value in SUPERMARKETS else "Market / trade center"
    )
    df["category"] = df["item_name"].map(product_category)

    # Keep one observation per store, exact source product and date.
    df = df.drop_duplicates(
        subset=["outlet_slug", "item_key", "date"], keep="last"
    )
    return df.sort_values(["date", "outlet", "item_name"]).reset_index(drop=True)


def product_category(label: str) -> str:
    text = str(label).lower()
    if any(term in text for term in ("мах",)):
        return "Meat"
    if any(term in text for term in ("сүү", "тараг", "цөцгий", "цөцгийн тос")):
        return "Dairy"
    if any(term in text for term in ("гурил", "талх", "будаа")):
        return "Grains & bread"
    if any(term in text for term in ("төмс", "лууван", "байцаа", "манжин", "сонгино", "алим")):
        return "Produce"
    return "Pantry & other"


def money(value: float | int) -> str:
    if pd.isna(value):
        return "—"
    return f"₮{value:,.0f}"


def date_label(value: pd.Timestamp) -> str:
    return pd.Timestamp(value).strftime("%b %d, %Y")


def item_unit_map(df: pd.DataFrame) -> dict[str, str]:
    return df.drop_duplicates("item_key").set_index("item_key")["unit"].to_dict()


def locations_for_scope(df: pd.DataFrame, include_markets: bool) -> list[str]:
    pool = df["outlet"].unique().tolist()
    if not include_markets:
        pool = [name for name in pool if name in SUPERMARKETS]
    return sorted(pool)


def apply_styles() -> None:
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
        :root { --ink:#17372f; --green:#1f7258; --muted:#718079; --cream:#f5f5ef; }
        html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
        [data-testid="stAppViewContainer"] { background: #f5f5ef; }
        [data-testid="stHeader"] { background: rgba(245,245,239,0.88); }
        [data-testid="stSidebar"] { background: #fbfcf8; border-right: 1px solid #e3e9e2; }
        [data-testid="stSidebar"] > div:first-child { padding-top: 1.25rem; }
        .block-container { max-width: 1440px; padding-top: 2rem; padding-bottom: 3rem; }
        h1, h2, h3 { color: #17372f; font-family: 'Manrope', sans-serif; letter-spacing: -0.035em; }
        h1 { font-size: clamp(2rem, 4vw, 3rem); font-weight: 800; }
        h2 { font-weight: 750; }
        p, li, label { color: #33483f; }
        [data-testid="stMetric"] { background: white; padding: 1rem 1.15rem; border: 1px solid #e3e9e2; border-radius: 16px; box-shadow: 0 4px 18px rgba(23,55,47,.035); }
        [data-testid="stMetricLabel"] { color: #718079; }
        [data-testid="stMetricValue"] { color: #17372f; font-family: 'Manrope', sans-serif; }
        [data-testid="stDataFrame"] { border: 1px solid #e3e9e2; border-radius: 14px; overflow: hidden; }
        [data-testid="stPlotlyChart"] { background: #fff; border: 1px solid #e5eae3; border-radius: 18px; padding: .4rem; }
        div.stButton > button, div.stDownloadButton > button { border-radius: 999px; border: 1px solid #1f7258; color: #1f7258; font-weight: 700; }
        div.stButton > button[kind="primary"] { background: #1f7258; color: white; }
        .hero { background: linear-gradient(110deg,#17372f 0%,#245c49 58%,#3e8265 100%); border-radius: 24px; padding: 1.6rem 1.8rem; color: #fff; margin-bottom: 1rem; box-shadow: 0 14px 32px rgba(23,55,47,.12); }
        .hero h1 { color: #fff; margin: .15rem 0 .25rem 0; }
        .hero p { color: #e3f0e7; margin: .25rem 0 0 0; font-size: 1rem; }
        .eyebrow { color: #c4e1ca; text-transform: uppercase; letter-spacing: .14em; font-size: .72rem; font-weight: 700; }
        .sidebar-brand { color: #17372f; font: 800 1.25rem 'Manrope',sans-serif; letter-spacing: -.04em; }
        .sidebar-mark { background: #dcefe5; color:#1f7258; width: 2.45rem; height: 2.45rem; display:inline-flex; align-items:center; justify-content:center; border-radius:12px; font-size:1.2rem; margin-right:.6rem; vertical-align:middle; }
        .status-pill { display:inline-block; background:rgba(255,255,255,.15); color:#f5fff7; border:1px solid rgba(255,255,255,.25); border-radius:999px; padding:.34rem .72rem; font-size:.78rem; font-weight:600; }
        .note-card { background:#fff; border:1px solid #e3e9e2; border-radius:16px; padding:1rem 1.1rem; }
        .future-card { background:#edf5eb; border:1px solid #d5e8d3; border-radius:18px; padding:1rem 1.2rem; }
        .small-muted { color:#718079; font-size:.85rem; }
        .section-kicker { color:#1f7258; font-size:.76rem; text-transform:uppercase; font-weight:800; letter-spacing:.13em; }
        hr { border-color:#e0e7de; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def hero(title: str, subtitle: str, badge: str) -> None:
    st.markdown(
        f"""
        <div class="hero">
          <div class="eyebrow">Ulaanbaatar · everyday grocery budgeting</div>
          <h1>{title}</h1>
          <p>{subtitle}</p>
          <div style="margin-top:1rem"><span class="status-pill">{badge}</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def latest_observation_note(latest_date: pd.Timestamp) -> None:
    st.info(
        f"Prices are recorded observations, not live shelf prices. Latest store observation: "
        f"**{date_label(latest_date)}**. Check the store before shopping; availability is not included."
    )


def make_plan_table(items: list[str], units: dict[str, str]) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Product": items,
            "Quantity": [1] * len(items),
            "Listed unit": [units.get(item, "") for item in items],
        }
    )


def planner_page(df: pd.DataFrame, latest_date: pd.Timestamp) -> None:
    hero(
        "Make your budget go further.",
        "Build a grocery list, see what fits, and compare its observed cost across local shopping locations.",
        "32 tracked products · 13 locations · 2026 observations",
    )
    latest_observation_note(latest_date)

    top_left, top_right = st.columns([1.1, 1])
    with top_left:
        budget = st.number_input(
            "How much do you want to spend? (MNT)",
            min_value=0,
            value=50000,
            step=5000,
            help="Enter the money you have for this shopping trip.",
        )
    with top_right:
        include_markets = st.toggle(
            "Include markets and trade centers",
            value=False,
            help="Off: compare supermarkets. On: include all 13 observed locations.",
        )

    store_names = locations_for_scope(df, include_markets)
    current = df[df["date"] == latest_date]
    current = current[current["outlet"].isin(store_names)]
    available_items = sorted(current["item_key"].unique().tolist())
    item_categories = {
        key: current.loc[current["item_key"].eq(key), "category"].iloc[0]
        for key in available_items
    }

    category_options = ["All categories"] + sorted(set(item_categories.values()))
    chosen_category = st.selectbox("Filter products", category_options, index=0)
    product_options = [
        item for item in available_items
        if chosen_category == "All categories" or item_categories[item] == chosen_category
    ]
    sensible_defaults = [
        "Атар талх, ш",
        "Сүү ХК, 1 л",
        "Өндөг, Монгол, ш",
    ]
    default_items = [item for item in sensible_defaults if item in product_options]

    selected_items = st.multiselect(
        "What do you need? Choose the exact products to compare.",
        product_options,
        default=default_items,
        help="Brand-specific flour and other products remain separate so unlike items are not compared as if identical.",
    )

    if not selected_items:
        st.warning("Choose at least one product to compare store totals.")
        return

    units = item_unit_map(current)
    plan = make_plan_table(selected_items, units)
    st.caption("Set the quantity for each item. Quantity means the listed unit—for example, 1 kg, 1 piece, or one 200 g pack.")
    edited_plan = st.data_editor(
        plan,
        hide_index=True,
        use_container_width=True,
        num_rows="fixed",
        key="basket_" + hashlib.sha1("|".join(selected_items).encode("utf-8")).hexdigest()[:12],
        column_config={
            "Product": st.column_config.TextColumn("Product", disabled=True, width="large"),
            "Quantity": st.column_config.NumberColumn("Quantity", min_value=1, max_value=100, step=1, required=True),
            "Listed unit": st.column_config.TextColumn("Price unit", disabled=True),
        },
    )
    quantities = {
        row["Product"]: int(row["Quantity"])
        for _, row in edited_plan.iterrows()
        if pd.notna(row["Quantity"]) and int(row["Quantity"]) > 0
    }
    selected_items = list(quantities)
    if not selected_items:
        st.warning("Set a quantity of at least one for a product.")
        return

    basket_csv = edited_plan.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        "Download my basket as CSV",
        data=basket_csv,
        file_name="my_ub_grocery_basket.csv",
        mime="text/csv",
    )

    basket_prices = current[current["item_key"].isin(selected_items)].copy()
    matrix = basket_prices.pivot_table(
        index="outlet", columns="item_key", values="price_mnt", aggfunc="first"
    ).reindex(index=store_names, columns=selected_items)
    coverage = matrix.notna().sum(axis=1)
    complete = coverage.eq(len(selected_items))
    quantity_series = pd.Series(quantities, dtype=float).reindex(selected_items)
    weighted = matrix.mul(quantity_series, axis="columns")
    partial_totals = weighted.sum(axis=1, min_count=1)
    totals = partial_totals.where(complete)
    ranking = pd.DataFrame(
        {
            "Location": matrix.index,
            "Items priced": coverage.values,
            "Basket total": totals.values,
            "Complete": complete.values,
        }
    )
    ranking["Missing items"] = len(selected_items) - ranking["Items priced"]
    full = ranking[ranking["Complete"]].sort_values("Basket total")

    st.markdown("### Store comparison")
    if full.empty:
        st.warning(
            "No location has an observation for every selected product on this date. "
            "Choose fewer products or include markets and trade centers; partial totals are shown separately below."
        )
        cheapest_store = None
        cheapest_total = None
    else:
        best = full.iloc[0]
        cheapest_store = str(best["Location"])
        cheapest_total = float(best["Basket total"])
        within = cheapest_total <= budget
        col1, col2, col3 = st.columns(3)
        col1.metric("Lowest complete basket", money(cheapest_total), cheapest_store)
        col2.metric("Your budget", money(budget))
        remaining = budget - cheapest_total
        col3.metric("Left after this basket", money(remaining), "Fits" if within else "Over budget")
        if within:
            st.success(f"Your selected basket fits at **{cheapest_store}**, with **{money(remaining)}** left.")
        else:
            st.warning(f"The lowest complete basket is **{money(-remaining)}** over your budget. Try reducing quantities or removing an item.")

        chart = px.bar(
            full,
            x="Basket total",
            y="Location",
            orientation="h",
            text="Basket total",
            color="Basket total",
            color_continuous_scale=["#a9d28b", "#3d8764", "#17372f"],
            labels={"Basket total": "Complete basket cost (MNT)", "Location": ""},
            title="Cost of your exact basket by location",
        )
        chart.update_traces(texttemplate="₮%{x:,.0f}", textposition="outside", cliponaxis=False)
        chart.update_layout(
            height=max(310, 44 * len(full) + 120),
            showlegend=False,
            coloraxis_showscale=False,
            plot_bgcolor="white",
            paper_bgcolor="white",
            margin=dict(l=12, r=54, t=66, b=38),
            font=dict(family="DM Sans, sans-serif", color=PALETTE["ink"]),
            xaxis=dict(gridcolor="#edf1eb", tickprefix="₮", separatethousands=True),
            yaxis=dict(autorange="reversed"),
        )
        st.plotly_chart(chart, use_container_width=True, config={"displayModeBar": False})

        savings = float(full["Basket total"].max() - full["Basket total"].min())
        st.caption(
            f"For this exact basket, the difference between the lowest and highest complete observed totals is {money(savings)}. "
            "This is a price comparison, not a promise that every item is in stock."
        )

        remaining = budget - cheapest_total
        if remaining > 0:
            already = set(selected_items)
            add_ons = current[
                current["outlet"].eq(cheapest_store)
                & ~current["item_key"].isin(already)
                & current["price_mnt"].le(remaining)
            ].sort_values("price_mnt").drop_duplicates("item_key").head(8)
            if not add_ons.empty:
                st.markdown(f"#### Single-unit extras that fit your remaining {money(remaining)}")
                add_ons_view = add_ons[["item_name", "price_mnt", "unit"]].rename(
                    columns={"item_name": "Product", "price_mnt": "Observed price (MNT)", "unit": "Unit"}
                )
                st.dataframe(
                    add_ons_view,
                    hide_index=True,
                    use_container_width=True,
                    column_config={"Observed price (MNT)": st.column_config.NumberColumn(format="₮%d")},
                )

    # Give the budget a direct interpretation even before the customer builds a full basket.
    st.markdown("### Products with one listed unit under your budget")
    within_budget = current[current["price_mnt"].le(budget)].sort_values("price_mnt")
    if within_budget.empty:
        st.caption("No single observed product unit is below this budget in the selected location group.")
    else:
        affordable_view = within_budget[["item_name", "outlet", "price_mnt", "unit"]].rename(
            columns={
                "item_name": "Product",
                "outlet": "Location",
                "price_mnt": "Observed price (MNT)",
                "unit": "Unit",
            }
        ).head(20)
        st.dataframe(
            affordable_view,
            hide_index=True,
            use_container_width=True,
            column_config={"Observed price (MNT)": st.column_config.NumberColumn(format="₮%d")},
        )
        st.caption("Showing up to 20 lowest single-unit matches. This is not a meal plan or nutrition recommendation.")

    incomplete = ranking[~ranking["Complete"]].sort_values("Items priced", ascending=False)
    if not incomplete.empty:
        with st.expander("Locations missing one or more prices"):
            missing_rows = []
            for _, row in incomplete.iterrows():
                store_matrix_row = matrix.loc[row["Location"]]
                missing = [item for item in selected_items if pd.isna(store_matrix_row.get(item))]
                missing_rows.append(
                    {
                        "Location": row["Location"],
                        "Items priced": f"{int(row['Items priced'])}/{len(selected_items)}",
                        "Unavailable in source": ", ".join(missing),
                        "Partial subtotal (not comparable)": money(float(partial_totals.loc[row["Location"]])) if pd.notna(partial_totals.loc[row["Location"]]) else "—",
                    }
                )
            st.dataframe(pd.DataFrame(missing_rows), hide_index=True, use_container_width=True)

    st.markdown(
        """
        <div class="future-card">
          <div class="section-kicker">Future possibility · not connected in this prototype</div>
          <strong>Order delivery through Toki or Ubeats</strong><br>
          A future version could pass a confirmed basket to a delivery partner if an approved integration is available. 
          This project does not place orders, check live stock, or connect to either service.
        </div>
        """,
        unsafe_allow_html=True,
    )


def price_explorer_page(df: pd.DataFrame, latest_date: pd.Timestamp) -> None:
    hero(
        "See how prices move.",
        "Explore the same observed product across locations and weeks. Compare like-for-like labels and units.",
        "Weekly history · 2026 only",
    )
    latest_observation_note(latest_date)

    items = sorted(df["item_key"].unique().tolist())
    default_item = next((i for i in items if i == "Өндөг, Монгол, ш"), items[0])
    left, right = st.columns([1.2, 1])
    with left:
        selected_item = st.selectbox("Product", items, index=items.index(default_item))
    with right:
        include_markets = st.toggle("Include markets and trade centers", value=True, key="explorer_markets")
    outlet_names = locations_for_scope(df, include_markets)
    item_history = df[df["item_key"].eq(selected_item) & df["outlet"].isin(outlet_names)].copy()
    unit = item_history["unit"].mode().iat[0] if not item_history.empty else "unit"

    date_prices = item_history[item_history["date"].eq(latest_date)]
    paired = item_history.pivot_table(index="outlet", columns="date", values="price_mnt", aggfunc="first")
    dates = sorted(item_history["date"].unique())
    mean_change = None
    paired_count = 0
    if len(dates) >= 2:
        first, last = dates[0], dates[-1]
        if first in paired.columns and last in paired.columns:
            values = paired[[first, last]].dropna()
            paired_count = len(values)
            if paired_count:
                first_mean = values[first].mean()
                last_mean = values[last].mean()
                if first_mean:
                    mean_change = (last_mean - first_mean) / first_mean * 100

    c1, c2, c3 = st.columns(3)
    if not date_prices.empty:
        cheapest = date_prices.loc[date_prices["price_mnt"].idxmin()]
        c1.metric("Lowest observed price", money(cheapest["price_mnt"]), f"{cheapest['outlet']} · {cheapest['unit']}")
        c2.metric("Locations with a price", f"{date_prices['outlet'].nunique()} / {len(outlet_names)}")
        c3.metric("Mean change across matched locations", f"{mean_change:+.1f}%" if mean_change is not None else "—", f"{paired_count} locations · first to last observation")

    trend = px.line(
        item_history.sort_values("date"),
        x="date",
        y="price_mnt",
        color="outlet",
        markers=True,
        hover_data={"date": "|%b %d, %Y", "unit": True, "price_mnt": ":,.0f"},
        labels={"date": "Observation date", "price_mnt": f"Price (MNT / {unit})", "outlet": "Location"},
        title=f"{selected_item} · weekly observed price",
        color_discrete_sequence=px.colors.qualitative.Safe,
    )
    trend.update_layout(
        height=510,
        plot_bgcolor="white",
        paper_bgcolor="white",
        margin=dict(l=16, r=20, t=72, b=38),
        font=dict(family="DM Sans, sans-serif", color=PALETTE["ink"]),
        legend_title_text="Location",
        xaxis=dict(gridcolor="#edf1eb", tickformat="%b %d"),
        yaxis=dict(gridcolor="#edf1eb", tickprefix="₮", separatethousands=True),
    )
    st.plotly_chart(trend, use_container_width=True)

    st.markdown("### Latest observed prices")
    latest_view = date_prices.sort_values("price_mnt")[["outlet", "price_mnt", "unit"]].rename(
        columns={"outlet": "Location", "price_mnt": "Observed price (MNT)", "unit": "Unit"}
    )
    st.dataframe(
        latest_view,
        hide_index=True,
        use_container_width=True,
        column_config={"Observed price (MNT)": st.column_config.NumberColumn(format="₮%d")},
    )
    st.caption("No missing weeks are filled or interpolated. The latest store observation in this dataset is October 26, 2026.")


def insights_page(df: pd.DataFrame, latest_date: pd.Timestamp) -> None:
    hero(
        "What stands out in the data?",
        "Compare observed price spreads and recent changes without treating missing prices as zero.",
        "Interactive price analysis · observed records only",
    )
    latest_observation_note(latest_date)

    scope_col, category_col = st.columns(2)
    with scope_col:
        include_markets = st.toggle("Include markets and trade centers", value=True, key="insights_markets")
    with category_col:
        categories = ["All categories"] + sorted(df["category"].unique().tolist())
        category = st.selectbox("Product category", categories)

    current = df[df["date"].eq(latest_date)].copy()
    outlets = locations_for_scope(df, include_markets)
    current = current[current["outlet"].isin(outlets)]
    if category != "All categories":
        current = current[current["category"].eq(category)]

    spreads = current.groupby(["item_key", "unit"], as_index=False).agg(
        low=("price_mnt", "min"),
        high=("price_mnt", "max"),
        locations=("outlet", "nunique"),
    )
    spreads["spread"] = spreads["high"] - spreads["low"]
    spreads["low_label"] = spreads["low"].map(money)
    spreads["high_label"] = spreads["high"].map(money)
    top_spreads = spreads.sort_values("spread", ascending=True).tail(12)

    if not top_spreads.empty:
        c1, c2, c3 = st.columns(3)
        c1.metric("Products in this view", f"{len(spreads)}")
        c2.metric("Locations compared", f"{current['outlet'].nunique()}")
        best = spreads.sort_values("spread", ascending=False).iloc[0]
        c3.metric("Largest observed price spread", money(best["spread"]), str(best["item_key"])[:36])

        spread_chart = px.bar(
            top_spreads,
            x="spread",
            y="item_key",
            orientation="h",
            color="spread",
            color_continuous_scale=["#b6d978", "#3d8764", "#17372f"],
            hover_data={"low_label": True, "high_label": True, "locations": True, "spread": ":,.0f"},
            labels={"spread": "Difference between highest and lowest observation (MNT)", "item_key": "Product"},
            title="Where observed prices vary most across locations",
        )
        spread_chart.update_layout(
            height=max(400, 38 * len(top_spreads) + 130),
            showlegend=False,
            coloraxis_showscale=False,
            plot_bgcolor="white",
            paper_bgcolor="white",
            margin=dict(l=12, r=20, t=70, b=45),
            font=dict(family="DM Sans, sans-serif", color=PALETTE["ink"]),
            xaxis=dict(gridcolor="#edf1eb", tickprefix="₮", separatethousands=True),
            yaxis=dict(gridcolor="#fff"),
        )
        st.plotly_chart(spread_chart, use_container_width=True)

        st.markdown("### Product price map by location")
        heatmap_items = st.multiselect(
            "Products to show in the heatmap",
            sorted(current["item_key"].unique().tolist()),
            default=sorted(current["item_key"].unique().tolist())[: min(8, current["item_key"].nunique())],
            key="insights_heatmap_items",
        )
        if heatmap_items:
            price_grid = current[current["item_key"].isin(heatmap_items)].pivot_table(
                index="item_key", columns="outlet", values="price_mnt", aggfunc="first"
            )
            price_grid = price_grid.reindex(columns=sorted(price_grid.columns))
            heatmap = px.imshow(
                price_grid,
                aspect="auto",
                text_auto=".0f",
                color_continuous_scale=["#e7f0e6", "#a9d28b", "#1f7258"],
                labels={"x": "Location", "y": "Product", "color": "MNT"},
                title="Observed prices on the latest source date (MNT)",
            )
            heatmap.update_layout(
                height=max(380, 42 * len(heatmap_items) + 120),
                plot_bgcolor="white",
                paper_bgcolor="white",
                margin=dict(l=10, r=10, t=64, b=120),
                font=dict(family="DM Sans, sans-serif", color=PALETTE["ink"]),
                coloraxis_colorbar=dict(title="MNT", tickprefix="₮"),
            )
            heatmap.update_xaxes(tickangle=-35, side="bottom")
            st.plotly_chart(heatmap, use_container_width=True)

    all_dates = sorted(df["date"].unique())
    if len(all_dates) >= 2:
        first, last = all_dates[0], all_dates[-1]
        history = df[df["outlet"].isin(outlets)].pivot_table(
            index=["item_key", "outlet", "unit"], columns="date", values="price_mnt", aggfunc="first"
        )
        if first in history.columns and last in history.columns:
            matched = history[[first, last]].dropna().copy()
            matched["change_pct"] = (matched[last] - matched[first]).div(matched[first]) * 100
            changes = matched.reset_index().groupby(["item_key", "unit"], as_index=False).agg(
                mean_change_pct=("change_pct", "mean"),
                matched_locations=("outlet", "nunique"),
            )
            if category != "All categories":
                keys = set(df.loc[df["category"].eq(category), "item_key"])
                changes = changes[changes["item_key"].isin(keys)]
            changes = changes.dropna(subset=["mean_change_pct"]).sort_values("mean_change_pct")
            if not changes.empty:
                st.markdown("### Average change from first to latest observation")
                st.caption("Calculated only for the same product/location pairs present at both endpoints; missing observations are excluded.")
                show = pd.concat([changes.head(6), changes.tail(6)]).drop_duplicates("item_key").sort_values("mean_change_pct")
                change_chart = px.bar(
                    show,
                    x="mean_change_pct",
                    y="item_key",
                    orientation="h",
                    color="mean_change_pct",
                    color_continuous_scale=["#50896f", "#e7f0e6", "#c65b4b"],
                    hover_data={"matched_locations": True, "mean_change_pct": ":+.1f"},
                    labels={"mean_change_pct": "Mean change (%)", "item_key": "Product"},
                )
                change_chart.update_layout(
                    height=max(350, 38 * len(show) + 110),
                    showlegend=False,
                    coloraxis_showscale=False,
                    plot_bgcolor="white",
                    paper_bgcolor="white",
                    margin=dict(l=12, r=20, t=28, b=40),
                    font=dict(family="DM Sans, sans-serif", color=PALETTE["ink"]),
                    xaxis=dict(gridcolor="#edf1eb", ticksuffix="%", zeroline=True, zerolinecolor="#9aa79e"),
                )
                st.plotly_chart(change_chart, use_container_width=True)


def data_page(df: pd.DataFrame, latest_date: pd.Timestamp) -> None:
    hero(
        "Know what the numbers mean.",
        "Every comparison shows the observation date and keeps source prices separate from live retail claims.",
        "Transparent data · no invented prices",
    )

    metrics = st.columns(4)
    metrics[0].metric("Price observations", f"{len(df):,}")
    metrics[1].metric("Tracked products", f"{df['item_key'].nunique()}")
    metrics[2].metric("Named locations", f"{df['outlet'].nunique()}")
    metrics[3].metric("Observation dates", f"{df['date'].nunique()}")

    st.markdown("### Dataset and source")
    st.markdown(
        "The app uses **4,224 2026 price observations** transcribed from public product-history pages on "
        "[Хэд вэ?](https://hedve.mn/category/groceries), which attributes the store records to weekly observations "
        "by Ulaanbaatar’s Statistics Department (НСГ). The observed product/location histories span "
        f"**{date_label(df['date'].min())} to {date_label(latest_date)}**. The source reports named prices for a "
        "limited list of common groceries—not every SKU stocked by these chains."
    )
    st.markdown(
        "Locations include [Nomin](https://hedve.mn/outlet/nomin), [Orgil](https://hedve.mn/outlet/orgil), "
        "E Mart, M-Mart, Sansar, Minii, and seven markets or trade centers."
    )

    st.markdown("### What the app processes")
    st.markdown(
        "- Converts prices and observation dates into numeric/date fields and removes incomplete or non-positive records.\n"
        "- Restores three missing opening quote marks in source product labels and keeps branded variants distinct.\n"
        "- Removes duplicate store–product–date rows.\n"
        "- Compares a basket only where a location has a price for every selected product; missing prices are never treated as zero.\n"
        "- Calculates price spreads and changes using matched product/location observations, without filling missing weeks."
    )

    st.warning(
        f"The newest store observation in this file is {date_label(latest_date)}. These are not current shelf prices, "
        "live stock counts, or chain-wide guarantees. A missing row means the source did not record a price for that product/location/date."
    )

    st.markdown("### Future ordering idea")
    st.markdown(
        "A later version could hand a confirmed basket to Toki or Ubeats if the service offers an approved partner integration. "
        "This student prototype does not connect to either service, place orders, process payments, calculate delivery fees, or confirm inventory."
    )

    with st.expander("Preview the cleaned records"):
        show = df.sort_values("date", ascending=False).head(100)[
            ["date", "outlet", "item_name", "price_mnt", "unit", "source_page"]
        ].copy()
        show["date"] = show["date"].dt.strftime("%Y-%m-%d")
        show = show.rename(
            columns={"date": "Observation date", "outlet": "Location", "item_name": "Product", "price_mnt": "Price (MNT)", "unit": "Unit", "source_page": "Source"}
        )
        st.dataframe(show, hide_index=True, use_container_width=True)


def main() -> None:
    apply_styles()
    try:
        df = load_prices(str(DATA_PATH))
    except Exception as exc:
        st.error(f"Could not load the price dataset: {exc}")
        st.stop()

    latest_date = df["date"].max()
    with st.sidebar:
        st.markdown('<div><span class="sidebar-mark">🧺</span><span class="sidebar-brand">SAGS / UB</span></div>', unsafe_allow_html=True)
        st.caption("Grocery budget planner")
        st.divider()
        page = st.radio(
            "Explore",
            ["Basket planner", "Price explorer", "Insights", "Data & future"],
            label_visibility="collapsed",
        )
        st.divider()
        st.markdown("**About this prototype**")
        st.caption("Helps Ulaanbaatar shoppers compare a planned basket using dated public price observations.")
        st.caption(f"Data through {date_label(latest_date)} · not live")
        st.markdown("[Dataset source ↗](https://hedve.mn/category/groceries)")

    if page == "Basket planner":
        planner_page(df, latest_date)
    elif page == "Price explorer":
        price_explorer_page(df, latest_date)
    elif page == "Insights":
        insights_page(df, latest_date)
    else:
        data_page(df, latest_date)

    st.markdown("---")
    st.caption("SAGS / UB · Student data project · MNT prices · Data source and date are shown in the app.")


if __name__ == "__main__":
    main()
