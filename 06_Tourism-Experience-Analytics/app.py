
import streamlit as st
import pandas as pd
import joblib
import plotly.express as px
from huggingface_hub import hf_hub_download

st.set_page_config(
    page_title="Tourism Analytics | InsightHub",
    page_icon="🌍",
    layout="wide"
)

# Download and load the trained model artifact from Hugging Face
@st.cache_resource(show_spinner="Downloading tourism model... Please wait.")
def load_artifacts():
    model_path = hf_hub_download(
        repo_id="yashasvi02/tourism-experience-model",
        filename="tourism_models.pkl",
        repo_type="model"
    )
    return joblib.load(model_path)

try:
    artifacts = load_artifacts()
except Exception as e:
    st.error("The model file could not be downloaded or loaded from Hugging Face.")
    st.info(
        "Check that the repository is public and that the file is named "
        "`tourism_models.pkl` in the repository's main branch."
    )
    st.exception(e)
    st.stop()

reg_model = artifacts["reg_model"]
clf_model = artifacts["clf_model"]
le = artifacts["label_encoder"]
attraction_stats = artifacts["attraction_stats"]
user_data = artifacts["user_data"]
item_data = artifacts["item_data"]
type_data = artifacts["type_data"]

# Theme styling
st.markdown("""
<style>
.stApp {
    background-color: #0b1220;
    color: #f1f5f9;
}
[data-testid="stSidebar"] {
    background-color: #111c30;
}
[data-testid="stSidebar"] * {
    color: #e2e8f0 !important;
}
h1, h2, h3 {
    color: #f8fafc !important;
}
p, label {
    color: #cbd5e1;
}
[data-testid="stMetric"] {
    background: #17243a;
    border: 1px solid #263b56;
    padding: 18px;
    border-radius: 12px;
}
[data-testid="stMetricValue"] {
    color: #2dd4bf;
}
.stButton button {
    background: #0d9488;
    color: white;
    border: none;
    border-radius: 8px;
    padding: 9px 20px;
}
.stButton button:hover {
    background: #0f766e;
    color: white;
}
</style>
""", unsafe_allow_html=True)

# Sidebar
st.sidebar.markdown("# 🌍 InsightHub")
st.sidebar.caption("TOURISM EXPERIENCE ANALYTICS")
st.sidebar.divider()

page = st.sidebar.radio(
    "NAVIGATION",
    [
        "🏠 Dashboard",
        "📊 Explore Data",
        "⭐ Rating Prediction",
        "🎯 Visit Mode Prediction",
        "💡 Recommendations"
    ]
)

st.sidebar.divider()
st.sidebar.caption("Machine Learning • Data Analytics")

# Prepare data
total_visits = int(attraction_stats["Total_Visits"].sum())
total_attractions = item_data["AttractionId"].nunique()
total_users = user_data["UserId"].nunique()
avg_rating = attraction_stats["Average_Rating"].mean()

# Dashboard
if page == "🏠 Dashboard":

    st.title("Tourism Experience Dashboard")
    st.markdown("### Discover insights. Understand visitors. Predict experiences.")
    st.divider()

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Visits", f"{total_visits:,}")
    c2.metric("Total Attractions", f"{total_attractions:,}")
    c3.metric("Total Users", f"{total_users:,}")
    c4.metric("Average Rating", f"{avg_rating:.2f} / 5")

    st.divider()
    st.subheader("Tourism at a Glance")

    left, right = st.columns(2)

    with left:
        top = attraction_stats.nlargest(10, "Total_Visits")
        fig = px.bar(
            top,
            x="Total_Visits",
            y="Attraction",
            orientation="h",
            title="Top 10 Most Visited Attractions",
            color="Total_Visits",
            color_continuous_scale="Teal"
        )
        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="#0b1220",
            plot_bgcolor="#0b1220",
            yaxis={"categoryorder": "total ascending"}
        )
        st.plotly_chart(fig, use_container_width=True)

    with right:
        fig = px.histogram(
            attraction_stats,
            x="Average_Rating",
            nbins=10,
            title="Attraction Rating Distribution",
            color_discrete_sequence=["#2dd4bf"]
        )
        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="#0b1220",
            plot_bgcolor="#0b1220"
        )
        st.plotly_chart(fig, use_container_width=True)

# Explore Data
elif page == "📊 Explore Data":

    st.title("Explore Tourism Data")
    st.write("Analyse attractions, popularity and visitor ratings.")
    st.divider()

    data = attraction_stats.merge(
        type_data,
        on="AttractionTypeId",
        how="left"
    )

    types = ["All"] + sorted(
        data["AttractionType"].dropna().unique().tolist()
    )

    selected_type = st.selectbox("Filter by Attraction Type", types)

    if selected_type != "All":
        data = data[data["AttractionType"] == selected_type]

    col1, col2 = st.columns(2)

    with col1:
        fig = px.bar(
            data.nlargest(10, "Total_Visits"),
            x="Attraction",
            y="Total_Visits",
            title="Most Popular Attractions",
            color="Total_Visits",
            color_continuous_scale="Teal"
        )
        fig.update_layout(template="plotly_dark")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig = px.scatter(
            data,
            x="Total_Visits",
            y="Average_Rating",
            hover_name="Attraction",
            title="Popularity vs Average Rating",
            color="Average_Rating",
            color_continuous_scale="Teal"
        )
        fig.update_layout(template="plotly_dark")
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Attraction Details")
    st.dataframe(data, use_container_width=True, hide_index=True)

# Rating Prediction
elif page == "⭐ Rating Prediction":

    st.title("Attraction Rating Prediction")
    st.write("Predict the expected rating using the trained ML model.")
    st.divider()

    with st.form("rating_form"):
        c1, c2 = st.columns(2)

        with c1:
            year = st.number_input(
                "Visit Year", 2000, 2035, 2026
            )
            month = st.selectbox("Visit Month", range(1, 13))
            uid = st.selectbox(
                "Select User",
                user_data["UserId"].unique()
            )

        with c2:
            aid = st.selectbox(
                "Select Attraction",
                item_data["AttractionId"].unique()
            )

        submit = st.form_submit_button("Predict Rating")

    if submit:
        selected_item = item_data[
            item_data["AttractionId"] == aid
        ].iloc[0]

        selected_user = user_data[
            user_data["UserId"] == uid
        ].iloc[0]

        features = pd.DataFrame([{
            "VisitYear": year,
            "VisitMonth": month,
            "UserId": uid,
            "AttractionId": aid,
            "AttractionTypeId": selected_item["AttractionTypeId"],
            "ContinentId": selected_user["ContinentId"],
            "RegionId": selected_user["RegionId"],
            "CountryId": selected_user["CountryId"],
            "CityId": selected_user["CityId"]
        }])

        features = features[artifacts["reg_features"]]
        prediction = reg_model.predict(features)[0]

        st.success(f"Predicted Rating: {prediction:.2f} / 5")

# Visit Mode Prediction
elif page == "🎯 Visit Mode Prediction":

    st.title("Visitor Mode Prediction")
    st.write("Predict the likely mode of travel using Machine Learning.")
    st.divider()

    with st.form("mode_form"):
        c1, c2 = st.columns(2)

        with c1:
            year = st.number_input(
                "Visit Year", 2000, 2035, 2026,
                key="visit_year"
            )
            month = st.selectbox(
                "Visit Month", range(1, 13),
                key="visit_month"
            )
            uid = st.selectbox(
                "Select User",
                user_data["UserId"].unique(),
                key="visit_user"
            )

        with c2:
            aid = st.selectbox(
                "Select Attraction",
                item_data["AttractionId"].unique(),
                key="visit_attraction"
            )

        submit = st.form_submit_button("Predict Visit Mode")

    if submit:
        selected_item = item_data[
            item_data["AttractionId"] == aid
        ].iloc[0]

        selected_user = user_data[
            user_data["UserId"] == uid
        ].iloc[0]

        features = pd.DataFrame([{
            "VisitYear": year,
            "VisitMonth": month,
            "UserId": uid,
            "AttractionId": aid,
            "AttractionTypeId": selected_item["AttractionTypeId"],
            "ContinentId": selected_user["ContinentId"],
            "RegionId": selected_user["RegionId"],
            "CountryId": selected_user["CountryId"],
            "CityId": selected_user["CityId"]
        }])

        features = features[artifacts["clf_features"]]
        prediction = clf_model.predict(features)[0]
        result = le.inverse_transform([prediction])[0]

        st.success(f"Predicted Visit Mode: {result}")

# Recommendations
elif page == "💡 Recommendations":

    st.title("Attraction Recommendations")
    st.write("Discover popular and highly rated tourist attractions.")
    st.divider()

    data = attraction_stats.merge(
        type_data,
        on="AttractionTypeId",
        how="left"
    )

    min_rating = st.slider(
        "Minimum Average Rating",
        0.0, 5.0, 3.0, 0.5
    )

    types = ["All"] + sorted(
        data["AttractionType"].dropna().unique().tolist()
    )

    selected_type = st.selectbox(
        "Choose Attraction Category", types
    )

    data = data[data["Average_Rating"] >= min_rating]

    if selected_type != "All":
        data = data[data["AttractionType"] == selected_type]

    data = data.sort_values(
        ["Average_Rating", "Total_Visits"],
        ascending=False
    ).head(12)

    if data.empty:
        st.warning("No attractions found. Try changing the filters.")
    else:
        for start in range(0, len(data), 3):
            cols = st.columns(3)

            for col, (_, row) in zip(
                cols, data.iloc[start:start + 3].iterrows()
            ):
                with col:
                    with st.container(border=True):
                        st.markdown(f"### 📍 {row['Attraction']}")
                        st.caption(str(row["AttractionType"]))
                        st.metric(
                            "Average Rating",
                            f"{row['Average_Rating']:.2f} / 5"
                        )
                        st.caption(
                            f"Total Visits: {int(row['Total_Visits']):,}"
                        )

    st.caption(
        "Recommendations are ranked using average attraction rating "
        "and total visits."
    )
