import streamlit as st
import requests
import pandas as pd
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

# -----------------------------
# 기본 설정
# -----------------------------
st.set_page_config(
    page_title="서울 날씨",
    page_icon="🌸",
    layout="wide"
)

SEOUL = ZoneInfo("Asia/Seoul")
now = datetime.now(SEOUL)

# 서울 25개 구 격자 좌표 (NX, NY)
DISTRICTS = {
    "강남구": (61, 126),
    "강동구": (62, 126),
    "강북구": (60, 127),
    "강서구": (58, 126),
    "관악구": (59, 125),
    "광진구": (62, 127),
    "구로구": (58, 125),
    "금천구": (59, 124),
    "노원구": (61, 129),
    "도봉구": (61, 129),
    "동대문구": (61, 127),
    "동작구": (59, 125),
    "마포구": (59, 127),
    "서대문구": (59, 127),
    "서초구": (61, 125),
    "성동구": (61, 127),
    "성북구": (60, 127),
    "송파구": (62, 126),
    "양천구": (58, 126),
    "영등포구": (58, 126),
    "용산구": (60, 126),
    "은평구": (59, 128),
    "종로구": (60, 127),
    "중구": (60, 127),
    "중랑구": (62, 128)
}

# -----------------------------
# 핑크 디자인
# -----------------------------
st.markdown("""
<style>
.stApp {
    background-color: #FFF5F8;
}
h1, h2, h3 {
    color: #D63384;
}
div[data-testid="stMetric"] {
    background-color: #FFE4EF;
    border: 1px solid #F8BBD0;
    padding: 15px;
    border-radius: 15px;
}
.weather-card {
    background-color: #FFFFFF;
    border: 1px solid #F8BBD0;
    border-radius: 18px;
    padding: 20px;
    margin-bottom: 10px;
    text-align: center;
}
.weather-card h3 {
    color: #D63384;
}
.weather-card p {
    color: #555;
    font-size: 17px;
}
</style>
""", unsafe_allow_html=True)

st.title("🌸 서울 날씨")
st.caption("기상청 단기예보 API를 활용한 서울 지역 날씨")

# -----------------------------
# 날씨 코드 변환
# -----------------------------
def sky_text(code):
    return {
        "1": "☀️ 맑음",
        "3": "🌤️ 구름 많음",
        "4": "☁️ 흐림"
    }.get(str(code), "🌥️ 날씨 정보")

def pty_text(code):
    return {
        "0": "",
        "1": "🌧️ 비",
        "2": "🌨️ 비/눈",
        "3": "❄️ 눈",
        "4": "🌧️ 소나기",
        "5": "🌦️ 빗방울",
        "6": "🌨️ 빗방울/눈날림",
        "7": "❄️ 눈날림"
    }.get(str(code), "")

def rain_text(value):
    if value in [None, "", "-"]:
        return "정보 없음"
    return str(value)

# -----------------------------
# API 호출
# -----------------------------
@st.cache_data(ttl=1800)
def get_weather(nx, ny):

    api_key = st.secrets["kma_api"]

    url = (
        "https://apis.data.go.kr/1360000/"
        "VilageFcstInfoService_2.0/getVilageFcst"
    )

    # 가장 최근 발표 가능 시간부터 순차적으로 시도
    current = datetime.now(SEOUL)
    candidates = []

    base_hour = current.hour - (current.hour % 3)

    candidate_time = current.replace(
        hour=base_hour, minute=0, second=0, microsecond=0
    )

    # 발표 시차 등을 고려해 이전 발표시간도 시도
    for i in range(8):
        dt = candidate_time - timedelta(hours=3 * i)
        candidates.append(dt)

    for base_dt in candidates:

        params = {
            "serviceKey": api_key,
            "pageNo": 1,
            "numOfRows": 1000,
            "dataType": "JSON",
            "base_date": base_dt.strftime("%Y%m%d"),
            "base_time": base_dt.strftime("%H00"),
            "nx": nx,
            "ny": ny
        }

        try:
            response = requests.get(
                url,
                params=params,
                timeout=15
            )

            response.raise_for_status()
            result = response.json()

            header = result.get("response", {}).get("header", {})
            if header.get("resultCode") != "00":
                continue

            items = (
                result.get("response", {})
                .get("body", {})
                .get("items", {})
                .get("item", [])
            )

            if items:
                return items

        except Exception:
            continue

    return None

# -----------------------------
# 데이터 정리
# -----------------------------
def make_dataframe(items):

    if not items:
        return pd.DataFrame()

    df = pd.DataFrame(items)

    df["datetime"] = pd.to_datetime(
        df["fcstDate"] + df["fcstTime"],
        format="%Y%m%d%H%M"
    )

    df = df.sort_values("datetime")

    return df

def get_value(df, date_time, category):

    result = df[
        (df["datetime"] == date_time) &
        (df["category"] == category)
    ]

    if not result.empty:
        return result.iloc[0]["fcstValue"]

    return None

def get_day_values(df, date):

    day_df = df[df["fcstDate"] == date.strftime("%Y%m%d")]

    temps = day_df[day_df["category"] == "TMP"]["fcstValue"]

    if temps.empty:
        return None, None

    temps = pd.to_numeric(temps, errors="coerce").dropna()

    if temps.empty:
        return None, None

    return temps.max(), temps.min()

# -----------------------------
# 지역 선택
# -----------------------------
district = st.selectbox(
    "📍 서울 지역 선택",
    list(DISTRICTS.keys())
)

nx, ny = DISTRICTS[district]

if st.button("🌸 날씨 확인하기", use_container_width=True):

    with st.spinner("날씨 정보를 불러오는 중입니다..."):

        items = get_weather(nx, ny)

    if not items:
        st.error(
            "날씨 정보를 가져오지 못했습니다. "
            "API 키 또는 API 이용 상태를 확인해주세요."
        )
        st.stop()

    df = make_dataframe(items)

    # -----------------------------
    # 오늘 날씨
    # -----------------------------
    today = datetime.now(SEOUL).date()
    today_str = today.strftime("%Y%m%d")

    st.markdown(f"## 📍 {district} 오늘의 날씨")

    today_df = df[df["fcstDate"] == today_str]

    # 현재 시각 이후의 가까운 TMP 예보
    current_hour = datetime.now(SEOUL).replace(
        minute=0, second=0, microsecond=0
    )

    tmp_df = today_df[
        today_df["category"] == "TMP"
    ].copy()

    tmp_df["datetime"] = pd.to_datetime(
        tmp_df["fcstDate"] + tmp_df["fcstTime"],
        format="%Y%m%d%H%M"
    )

    future_tmp = tmp_df[tmp_df["datetime"] >= current_hour]

    if future_tmp.empty:
        future_tmp = tmp_df

    current_temp = (
        future_tmp.iloc[0]["fcstValue"]
        if not future_tmp.empty else "-"
    )

    # 현재 시각에 가까운 예보 시점의 날씨 정보
    target_time = (
        future_tmp.iloc[0]["datetime"]
        if not future_tmp.empty else None
    )

    if target_time is not None:

        target_str = target_time.strftime("%H%M")

        target_df = today_df[
            today_df["fcstTime"] == target_str
        ]

        sky = get_value(
            df, target_time, "SKY"
        )

        pty = get_value(
            df, target_time, "PTY"
        )

        pop = get_value(
            df, target_time, "POP"
        )

        if sky is None:
            sky = "-"

        if pty is None:
            pty = "0"

        if pop is None:
            pop = "-"

    else:
        sky = "-"
        pty = "0"
        pop = "-"

    max_temp, min_temp = get_day_values(df, today)

    # -----------------------------
    # 메인 날씨 화면
    # -----------------------------
    st.markdown(
        f"""
        <div class="weather-card">
            <h2>{district}</h2>
            <h1 style="font-size:65px;color:#D63384;">
                {current_temp}℃
            </h1>
            <h2>{sky_text(sky)}</h2>
            <p>{pty_text(pty)}</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "🌡️ 최고기온",
        f"{max_temp}℃" if max_temp is not None else "-"
    )

    col2.metric(
        "❄️ 최저기온",
        f"{min_temp}℃" if min_temp is not None else "-"
    )

    col3.metric(
        "🌧️ 강수확률",
        f"{pop}%" if pop is not None else "-"
    )

    # -----------------------------
    # 3일 예보
    # -----------------------------
    st.markdown("---")
    st.header("🌷 3일 날씨 예보")

    periods = {
        "아침": ["0600", "0700", "0800", "0900"],
        "정오": ["1200", "1300", "1400", "1500"],
        "저녁": ["1800", "1900", "2000", "2100"]
    }

    for day_offset in range(3):

        forecast_date = today + timedelta(days=day_offset)
        date_str = forecast_date.strftime("%Y%m%d")

        st.markdown(
            f"### 📅 {forecast_date.strftime('%m월 %d일')}"
        )

        day_df = df[df["fcstDate"] == date_str]

        cols = st.columns(3)

        for col, (period, times) in zip(
            cols, periods.items()
        ):

            with col:

                st.markdown(
                    f"#### 🌸 {period}"
                )

                # 해당 시간대 예보 데이터
                selected_times = day_df[
                    day_df["fcstTime"].isin(times)
                ]

                if selected_times.empty:

                    st.info("예보 데이터가 없습니다.")
                    continue

                # 시간대의 중앙에 가까운 시간 선택
                preferred_time = {
                    "아침": "0800",
                    "정오": "1300",
                    "저녁": "1900"
                }[period]

                row_time = selected_times[
                    selected_times["fcstTime"] == preferred_time
                ]

                if row_time.empty:
                    row_time = selected_times[
                        selected_times["category"] == "TMP"
                    ]

                if row_time.empty:
                    st.info("예보 데이터가 없습니다.")
                    continue

                selected_datetime = pd.to_datetime(
                    date_str + row_time.iloc[0]["fcstTime"],
                    format="%Y%m%d%H%M"
                )

                temp = get_value(
                    df, selected_datetime, "TMP"
                )

                sky_code = get_value(
                    df, selected_datetime, "SKY"
                )

                pty_code = get_value(
                    df, selected_datetime, "PTY"
                )

                pop = get_value(
                    df, selected_datetime, "POP"
                )

                rain = get_value(
                    df, selected_datetime, "PCP"
                )

                st.markdown(
                    f"""
                    <div class="weather-card">
                        <h3>{period}</h3>
                        <h1 style="color:#D63384;">
                            {temp if temp is not None else '-'}℃
                        </h1>
                        <p>
                            {sky_text(sky_code)}
                        </p>
                        <p>
                            {pty_text(pty_code)}
                        </p>
                        <p>
                            🌧️ 강수확률:
                            {pop if pop is not None else '-'}%
                        </p>
                        <p>
                            💧 강수량:
                            {rain_text(rain)}
                        </p>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

    st.caption(
        "출처: 기상청 단기예보 | "
        "예보는 발표 시점과 지역에 따라 달라질 수 있습니다."
    )
