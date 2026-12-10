
import streamlit as st
import pandas as pd
import numpy as np
import joblib
import plotly.express as px
from huggingface_hub import hf_hub_download

# ---------------- PAGE CONFIG ----------------

st.set_page_config(
    page_title="EstateIQ | Tourism Experience Analytics",
    page_icon="🌍",
    layout="wide"
)

# ---------------- CUSTOM CSS ----------------

st.markdown("""
<style>
.stApp {
    background-color: #0b1120;
    color: #ffffff;
}
section[data-testid="stSidebar"] {
    background-color: #111c32;
}
h1, h2, h3 {
    color: #35d0ba !important;
}
div[data-testid="stMetric"] {
    background-color: #17243b;
    padding: 18px;
    border-radius: 12px;
    border: 1px solid #263957;
}
div[data-testid="stMetricLabel"] {
    color: #a9bad0;
}
div[data-testid="stMetricValue"] {
    color: #35d0ba;
}
.stButton button {
    background-color: #16a995;
    color: white;
    border-radius: 8px;
    border: none;
}
</style>
""", unsafe_allow_html=True)


# ---------------- LOAD MODEL FROM HUGGING FACE ----------------

@st.cache_resource
def load_artifacts():
    model_path = hf_hub_download(
        repo_id="yashasvi02/tourism-experience-model",
        filename="tourism_models.pkl"
    )
    return joblib.load(model_path)


try:
    artifacts = load_artifacts()

    reg_model = artifacts["reg_model"]
    clf_model = artifacts["clf_model"]
    le = artifacts["label_encoder"]

    reg_features = artifacts["reg_features"]
    clf_features = artifacts["clf_features"]

    attraction_stats = artifacts["attraction_stats"]
    user_data = artifacts["user_data"]
    item_data = artifacts["item_data"]
    type_data = artifacts["type_data"]

except Exception as e:
    st.error("Unable to load the machine learning model.")
    st.exception(e)
    st.stop()


# ---------------- HELPER FUNCTIONS ----------------

def get_column(df, possible_names):
    for name in possible_names:
        if name in df.columns:
            return name
    return None


def make_feature_row(features, user_row, attraction_row,
                     visit_year, visit_month):

    values = {}

    for feature in features:
        if feature in user_row.index:
            values[feature] = user_row[feature]
        elif feature in attraction_row.index:
            values[feature] = attraction_row[feature]
        elif feature == "VisitYear":
            values[feature] = visit_year
        elif feature == "VisitMonth":
            values[feature] = visit_month
        else:
            values[feature] = 0

    return pd.DataFrame([values], columns=features)


# ---------------- SIDEBAR ----------------

st.sidebar.title("🌍 Tourism Analytics")
st.sidebar.caption("Machine Learning & Recommendation System")

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Explore Data",
        "Rating Prediction",
        "Visit Mode Prediction",
        "Recommendations"
    ]
)

st.sidebar.markdown("---")
st.sidebar.info("Tourism Experience Analytics Project")


# ---------------- DASHBOARD ----------------

if page == "Dashboard":

    st.title("🌍 Tourism Experience Analytics")
    st.write("Explore tourism trends, attraction ratings and visitor insights.")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total Users",
        f"{len(user_data):,}"
    )

    col2.metric(
        "Total Attractions",
        f"{len(item_data):,}"
    )

    col3.metric(
        "Attraction Types",
        f"{len(type_data):,}"
    )

    st.markdown("---")

    st.subheader("Top 10 Popular Attractions")

    if "Total_Visits" in attraction_stats.columns:
        top_attractions = attraction_stats.nlargest(
            10, "Total_Visits"
        )

        name_col = get_column(
            top_attractions,
            ["Attraction", "AttractionName"]
        )

        if name_col:
            fig = px.bar(
                top_attractions,
                x=name_col,
                y="Total_Visits",
                color="Total_Visits",
                title="Most Visited Attractions"
            )
            st.plotly_chart(fig, use_container_width=True)

    st.subheader("Average Attraction Ratings")

    if "Average_Rating" in attraction_stats.columns:
        fig = px.histogram(
            attraction_stats,
            x="Average_Rating",
            nbins=10,
            title="Distribution of Average Ratings"
        )
        st.plotly_chart(fig, use_container_width=True)

    st.success("Explore the different sections using the sidebar.")


# ---------------- EXPLORE DATA ----------------

elif page == "Explore Data":

    st.title("📊 Explore Tourism Data")

    dataset_name = st.selectbox(
        "Select Dataset",
        [
            "Attraction Statistics",
            "Users",
            "Attractions",
            "Attraction Types"
        ]
    )

    data_options = {
        "Attraction Statistics": attraction_stats,
        "Users": user_data,
        "Attractions": item_data,
        "Attraction Types": type_data
    }

    selected_data = data_options[dataset_name]

    st.subheader(dataset_name)

    st.write("Dataset Shape:", selected_data.shape)

    st.dataframe(
        selected_data,
        use_container_width=True
    )

    st.subheader("Dataset Information")

    col1, col2 = st.columns(2)

    col1.metric("Total Rows", selected_data.shape[0])
    col2.metric("Total Columns", selected_data.shape[1])

    st.subheader("Missing Values")

    missing = selected_data.isnull().sum()

    st.dataframe(
        missing.reset_index().rename(
            columns={"index": "Column", 0: "Missing Values"}
        ),
        use_container_width=True
    )


# ---------------- RATING PREDICTION ----------------

elif page == "Rating Prediction":

    st.title("⭐ Attraction Rating Prediction")

    st.write(
        "Predict the expected rating of a tourist attraction "
        "using the trained Machine Learning model."
    )

    user_id_col = get_column(user_data, ["UserId"])
    attraction_id_col = get_column(item_data, ["AttractionId"])
    attraction_name_col = get_column(
        item_data, ["Attraction", "AttractionName"]
    )

    if user_id_col and attraction_id_col:

        selected_user = st.selectbox(
            "Select User",
            user_data[user_id_col].dropna().unique()
        )

        user_row = user_data[
            user_data[user_id_col] == selected_user
        ].iloc[0]

        if attraction_name_col:
            selected_name = st.selectbox(
                "Select Attraction",
                item_data[attraction_name_col].dropna().unique()
            )

            attraction_row = item_data[
                item_data[attraction_name_col] == selected_name
            ].iloc[0]
        else:
            selected_id = st.selectbox(
                "Select Attraction ID",
                item_data[attraction_id_col].dropna().unique()
            )

            attraction_row = item_data[
                item_data[attraction_id_col] == selected_id
            ].iloc[0]

        col1, col2 = st.columns(2)

        year = col1.number_input(
            "Visit Year", min_value=2000, max_value=2035,
            value=2026
        )

        month = col2.selectbox(
            "Visit Month", list(range(1, 13))
        )

        if st.button("Predict Attraction Rating"):

            input_data = make_feature_row(
                reg_features,
                user_row,
                attraction_row,
                year,
                month
            )

            prediction = reg_model.predict(input_data)[0]

            st.success(
                f"Predicted Attraction Rating: {prediction:.2f} / 5"
            )

            st.progress(
                float(np.clip(prediction / 5, 0, 1))
            )

    else:
        st.error("Required UserId or AttractionId column not found.")


# ---------------- VISIT MODE PREDICTION ----------------

elif page == "Visit Mode Prediction":

    st.title("👨‍👩‍👧 Visit Mode Prediction")

    st.write(
        "Predict the visitor's travel mode using the "
        "trained classification model."
    )

    user_id_col = get_column(user_data, ["UserId"])
    attraction_id_col = get_column(item_data, ["AttractionId"])
    attraction_name_col = get_column(
        item_data, ["Attraction", "AttractionName"]
    )

    if user_id_col and attraction_id_col:

        selected_user = st.selectbox(
            "Select User",
            user_data[user_id_col].dropna().unique(),
            key="mode_user"
        )

        user_row = user_data[
            user_data[user_id_col] == selected_user
        ].iloc[0]

        if attraction_name_col:
            selected_name = st.selectbox(
                "Select Attraction",
                item_data[attraction_name_col].dropna().unique(),
                key="mode_attraction"
            )

            attraction_row = item_data[
                item_data[attraction_name_col] == selected_name
            ].iloc[0]
        else:
            selected_id = st.selectbox(
                "Select Attraction ID",
                item_data[attraction_id_col].dropna().unique(),
                key="mode_attraction_id"
            )

            attraction_row = item_data[
                item_data[attraction_id_col] == selected_id
            ].iloc[0]

        col1, col2 = st.columns(2)

        year = col1.number_input(
            "Visit Year", min_value=2000, max_value=2035,
            value=2026,
            key="mode_year"
        )

        month = col2.selectbox(
            "Visit Month",
            list(range(1, 13)),
            key="mode_month"
        )

        if st.button("Predict Visit Mode"):

            input_data = make_feature_row(
                clf_features,
                user_row,
                attraction_row,
                year,
                month
            )

            prediction = clf_model.predict(input_data)

            predicted_mode = le.inverse_transform(
                prediction.astype(int)
            )[0]

            st.success(
                f"Predicted Visit Mode: {predicted_mode}"
            )

    else:
        st.error("Required UserId or AttractionId column not found.")


# ---------------- RECOMMENDATIONS ----------------

elif page == "Recommendations":

    st.title("🎯 Personalized Attraction Recommendations")

    st.write(
        "Find popular attractions based on ratings and visitor activity."
    )

    rating_col = get_column(
        attraction_stats,
        ["Average_Rating"]
    )

    visits_col = get_column(
        attraction_stats,
        ["Total_Visits"]
    )

    name_col = get_column(
        attraction_stats,
        ["Attraction", "AttractionName"]
    )

    if rating_col and visits_col:

        min_rating = st.slider(
            "Minimum Average Rating",
            min_value=0.0,
            max_value=5.0,
            value=3.0,
            step=0.5
        )

        recommendations = attraction_stats[
            attraction_stats[rating_col] >= min_rating
        ].sort_values(
            by=visits_col,
            ascending=False
        )

        st.subheader("Recommended Attractions")

        if recommendations.empty:
            st.warning("No attractions found for this rating.")
        else:
            for _, row in recommendations.head(15).iterrows():

                with st.container(border=True):

                    if name_col:
                        st.subheader(str(row[name_col]))
                    else:
                        st.subheader(
                            f"Attraction ID: {row.get('AttractionId', 'N/A')}"
                        )

                    col1, col2 = st.columns(2)

                    col1.metric(
                        "Average Rating",
                        f"{row[rating_col]:.2f} / 5"
                    )

                    col2.metric(
                        "Total Visits",
                        f"{int(row[visits_col]):,}"
                    )

    else:
        st.error(
            "Rating or visit information is missing "
            "from attraction statistics."
        )


# ---------------- FOOTER ----------------

st.markdown("---")

st.markdown(
    "<center>Tourism Experience Analytics | "
    "Machine Learning Project</center>",
    unsafe_allow_html=True
)
