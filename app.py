
import streamlit as st
import pandas as pd
import requests
import calendar
from datetime import date
from streamlit_searchbox import st_searchbox


# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="Krishi Kalyan AI",
    page_icon="🌾",
    layout="centered"
)


# =====================================================
# CROP API
# =====================================================

CROP_API_URL = (
    "https://crop-recommendation-api-k21c.onrender.com/predict"
)


def predict_crop_api(n, p, k, temperature, humidity, ph, rainfall):

    payload = {
        "N": float(n),
        "P": float(p),
        "K": float(k),
        "temperature": float(temperature),
        "humidity": float(humidity),
        "ph": float(ph),
        "rainfall": float(rainfall)
    }

    response = requests.post(
        CROP_API_URL,
        json=payload,
        timeout=120
    )

    response.raise_for_status()

    result = response.json()

    if not result.get("recommended_crop"):
        raise ValueError("No crop recommendation received.")

    if not result.get("top_3_predictions"):
        raise ValueError("No crop predictions received.")

    return result


# =====================================================
# LOCATION SEARCH
# =====================================================

def search_location(searchterm):

    if not searchterm or len(searchterm) < 2:
        return []

    url = "https://geocoding-api.open-meteo.com/v1/search"

    params = {
        "name": searchterm,
        "count": 5,
        "language": "en",
        "countryCode": "IN",
        "format": "json"
    }

    try:

        response = requests.get(
            url,
            params=params,
            timeout=10
        )

        response.raise_for_status()

        locations = response.json().get("results", [])

        return [
            (
                f"{place['name']}, "
                f"{place.get('admin1', '')}, India",
                place
            )
            for place in locations
        ]

    except requests.exceptions.RequestException:
        return []


# =====================================================
# WEATHER DATA
# =====================================================

@st.cache_data(ttl=86400, show_spinner=False)
def get_weather_data(latitude, longitude):

    weather_values = []

    current_month = date.today().month
    current_year = date.today().year

    for year in range(current_year - 4, current_year):

        start_date = f"{year}-{current_month:02d}-01"

        last_day = calendar.monthrange(
            year,
            current_month
        )[1]

        end_date = f"{year}-{current_month:02d}-{last_day}"

        url = "https://archive-api.open-meteo.com/v1/archive"

        params = {
            "latitude": latitude,
            "longitude": longitude,
            "start_date": start_date,
            "end_date": end_date,
            "daily": [
                "temperature_2m_mean",
                "relative_humidity_2m_mean",
                "precipitation_sum"
            ],
            "timezone": "Asia/Kolkata"
        }

        try:

            response = requests.get(
                url,
                params=params,
                timeout=30
            )

            response.raise_for_status()

            daily = response.json()["daily"]

            weather_values.append({

                "temperature": pd.Series(
                    daily["temperature_2m_mean"],
                    dtype="float64"
                ).mean(),

                "humidity": pd.Series(
                    daily["relative_humidity_2m_mean"],
                    dtype="float64"
                ).mean(),

                "rainfall": pd.Series(
                    daily["precipitation_sum"],
                    dtype="float64"
                ).sum(min_count=1)

            })

        except (
            requests.exceptions.RequestException,
            KeyError,
            TypeError,
            ValueError
        ):

            return None

    if len(weather_values) != 4:
        return None

    if any(
        pd.isna(value)
        for year_data in weather_values
        for value in year_data.values()
    ):
        return None

    return {

        "temperature": round(
            sum(x["temperature"] for x in weather_values) / 4,
            2
        ),

        "humidity": round(
            sum(x["humidity"] for x in weather_values) / 4,
            2
        ),

        "rainfall": round(
            sum(x["rainfall"] for x in weather_values) / 4,
            2
        )

    }


# =====================================================
# CROP LOCAL NAMES
# =====================================================

crop_names = {

    "rice": "Paddy (Dhaan)",
    "paddy": "Paddy (Dhaan)",

    "wheat": "Wheat (Gehu)",
    "mungbean": "Mungbean (Moong Dal)",
    "millet": "Millet (Bajra)",
    "maize": "Maize (Makka)",

    "lentil": "Lentil (Masoor Dal)",
    "cotton": "Cotton (Kapas)",
    "groundnut": "Groundnut (Moongfali)",
    "sugarcane": "Sugarcane (Ganna)",

    "blackgram": "Blackgram (Urad Dal)",
    "pigeonpeas": "Pigeonpeas (Arhar Dal)",
    "chickpea": "Chickpea (Chana)",

    "grapes": "Grapes (Angoor)",
    "papaya": "Papaya",
    "muskmelon": "Muskmelon",
    "mothbeans": "Mothbeans",
    "pomegranate": "Pomegranate",
    "watermelon": "Watermelon",
    "banana": "Banana",
    "mango": "Mango",
    "orange": "Orange",
    "apple": "Apple",
    "coconut": "Coconut",
    "jute": "Jute",
    "coffee": "Coffee"
}


def get_crop_name(crop):

    crop = crop.strip().lower()

    return crop_names.get(
        crop,
        crop.replace("_", " ").title()
    )


# =====================================================
# CUSTOM CSS
# =====================================================

st.markdown("""
<style>

[data-testid="stAppViewContainer"] {

    background:
    linear-gradient(
        rgba(255,255,255,0.76),
        rgba(255,255,255,0.76)
    ),
    url("https://img.magnific.com/free-photo/nature-product-backdrop-farm-sunlight_53876-147920.jpg");

    background-size: cover;
    background-position: center;
    background-attachment: fixed;

}

[data-testid="stHeader"] {
    background: transparent;
}

.main .block-container {
    max-width: 850px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

h1, h2, h3 {
    color: #2d6a4f;
}

div[data-testid="stMetric"] {
    background: rgba(255,255,255,0.75);
    padding: 12px;
    border-radius: 12px;
}

</style>
""", unsafe_allow_html=True)


# =====================================================
# HEADER
# =====================================================

st.markdown(
    """
    <h1 style="
        text-align:center;
        color:#2d6a4f;
    ">
        🌾 Krishi Kalyan AI
    </h1>

    <p style="
        text-align:center;
        font-size:16px;
        color:#1b4332;
    ">
        AI-Based Smart Crop Recommendation System
    </p>
    """,
    unsafe_allow_html=True
)

st.divider()


# =====================================================
# LOCATION INPUT
# =====================================================

st.subheader("📍 Select Your Location")

selected_place = st_searchbox(
    search_function=search_location,
    placeholder="Search city or district...",
    label="",
    key="location_search",
    debounce=300
)


# =====================================================
# WEATHER INITIALIZATION
# =====================================================

if "temperature_input" not in st.session_state:
    st.session_state["temperature_input"] = 25.0

if "humidity_input" not in st.session_state:
    st.session_state["humidity_input"] = 50.0

if "rainfall_input" not in st.session_state:
    st.session_state["rainfall_input"] = 100.0


if selected_place:

    latitude = selected_place["latitude"]
    longitude = selected_place["longitude"]

    location_key = (latitude, longitude)

    st.success(
        f"Location selected: {selected_place['name']}, "
        f"{selected_place.get('admin1', '')}"
    )

    if st.session_state.get("weather_location") != location_key:

        with st.spinner("Fetching weather data..."):

            weather = get_weather_data(
                latitude,
                longitude
            )

        if weather:

            st.session_state["temperature_input"] = (
                weather["temperature"]
            )

            st.session_state["humidity_input"] = (
                weather["humidity"]
            )

            st.session_state["rainfall_input"] = (
                weather["rainfall"]
            )

            st.session_state["weather_location"] = location_key

            st.success(
                "Weather data updated successfully!"
            )

        else:

            st.warning(
                "Weather data unavailable. "
                "You can enter the values manually."
            )


# =====================================================
# WEATHER INPUTS
# =====================================================

st.subheader("🌦️ Climate Conditions")

col1, col2 = st.columns(2)

with col1:

    temperature = st.number_input(
        "🌡️ Temperature (°C)",
        min_value=0.0,
        max_value=50.0,
        key="temperature_input"
    )

with col2:

    humidity = st.number_input(
        "💧 Humidity (%)",
        min_value=0.0,
        max_value=100.0,
        key="humidity_input"
    )

rainfall = st.number_input(
    "🌧️ Rainfall (mm)",
    min_value=0.0,
    max_value=2000.0,
    key="rainfall_input"
)


# =====================================================
# SOIL INPUTS
# =====================================================

st.subheader("🌱 Soil Nutrient Details")

col1, col2 = st.columns(2)

with col1:

    nitrogen = st.number_input(
        "🌿 Nitrogen (N)",
        min_value=0,
        max_value=200,
        value=50
    )

    phosphorous = st.number_input(
        "🌸 Phosphorus (P)",
        min_value=0,
        max_value=200,
        value=50
    )

with col2:

    potassium = st.number_input(
        "⚡ Potassium (K)",
        min_value=0,
        max_value=200,
        value=50
    )

    ph = st.number_input(
        "⚗️ Soil pH",
        min_value=0.0,
        max_value=14.0,
        value=6.5,
        step=0.1
    )


st.divider()


# =====================================================
# PREDICTION
# =====================================================

if st.button(
    "🚀 Find Best Crop",
    use_container_width=True,
    type="primary"
):

    try:

        with st.spinner("Finding suitable crops..."):

            crop_response = predict_crop_api(
                nitrogen,
                phosphorous,
                potassium,
                temperature,
                humidity,
                ph,
                rainfall
            )

            crop_results = crop_response["top_3_predictions"]

            # First and second ranked crops
            best_crop = crop_results[0]
            second_crop = crop_results[1]

            best_name = get_crop_name(best_crop["crop"])
            second_name = get_crop_name(second_crop["crop"])

        st.markdown(
            "<h2 style='text-align:center;'>🌱 Crop Recommendations</h2>",
            unsafe_allow_html=True
        )

        # ================= BEST CROP =================

        st.success("🏆 BEST RECOMMENDED CROP")

        st.markdown(
            f"""
            <div style="
                background:#d9f3df;
                padding:25px;
                border-radius:16px;
                text-align:center;
                color:#14532d;
                border:2px solid #86c99a;
            ">
                <h1 style="color:#14532d;font-size:34px;">
                    {best_name}
                </h1>
                <h3 style="color:#166534;">
                    Recommended Crop
                </h3>
            </div>
            """,
            unsafe_allow_html=True
        )

        # ================= SECOND CROP =================

        st.subheader("🌱 Alternative Crop")

        with st.container(border=True):

            st.markdown(f"🥈 **{second_name}**")

        # ================= DISCLAIMER =================

        st.info(
            "Krishi Kalyan AI provides crop recommendations "
            "based on machine learning predictions. Actual "
            "crop suitability may vary depending on local "
            "soil, weather, water availability and farming "
            "conditions. Consult local agricultural experts "
            "before making cultivation decisions."
        )


    except requests.exceptions.RequestException:

        st.error("Unable to connect to the crop prediction API.")

    except Exception as e:

        st.error("Prediction could not be completed.")
        st.exception(e)


# =====================================================
# FOOTER
# =====================================================

st.markdown(
    """
    <p style="
        text-align:center;
        color:#52796f;
        font-size:13px;
        margin-top:30px;
    ">
        🌾 Krishi Kalyan AI | Smart Farming with Artificial Intelligence
    </p>
    """,
    unsafe_allow_html=True
)
