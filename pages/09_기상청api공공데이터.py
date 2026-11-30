
import streamlit as st
import requests
import pandas as pd
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

# ==========================================
# 1. 기본 설정
# ==========================================
st.set_page_config(
    page_title="서울 날씨",
    page_icon="🌸",
    layout="wide"
)

SEOUL = ZoneInfo("Asia/Seoul")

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

# ==========================================
# 2. 디자인
# ==========================================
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

.weather-card h1 {
    color: #D63384;
}
</style>
""", unsafe_allow_html=True)

# ==========================================
# 3. 제목
# ==========================================
st.title("🌸 서울 날씨")
st.caption("기상청 단기예보 API를 활용한 서울 지역 날씨")

# ==========================================
# 4. 날씨 코드 변환
# ==========================================
def sky_text(code):

    if code is None:
        return "정보 없음"

    return {
        "1": "☀️ 맑음",
        "3": "🌤️ 구름 많음",
        "4": "☁️ 흐림"
    }.get(str(code), "🌥️ 정보 없음")


def pty_text(code):

    if code is None:
        return ""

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

    if value is None or value == "":
        return "정보 없음"

    return str(value)


# ==========================================
# 5. API 호출
# ==========================================
@st.cache_data(ttl=1800)
def get_weather(nx, ny):

    api_key = st.secrets["kma_api"]

    url = (
        "https://apis.data.go.kr/1360000/"
        "VilageFcstInfoService_2.0/getVilageFcst"
    )

    current = datetime.now(SEOUL)

    release_hours = [2, 5, 8, 11, 14, 17, 20, 23]

    candidates = []

    # 최근 발표시간 계산
    for day_offset in range(2):

        date = current.date() - timedelta(days=day_offset)

        for hour in release_hours:

            dt = datetime.combine(
                date,
                datetime.min.time()
            ).replace(
                hour=hour,
                tzinfo=SEOUL
            )

            if dt + timedelta(minutes=10) <= current:
                candidates.append(dt)

    candidates.sort(reverse=True)

    last_error = "응답 없음"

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

            header = (
                result.get("response", {})
                .get("header", {})
            )

            code = header.get("resultCode")
            message = header.get("resultMsg")

            if code == "00":

                items = (
                    result.get("response", {})
                    .get("body", {})
                    .get("items", {})
                    .get("item", [])
                )

                if items:
                    return items

            last_error = (
                f"HTTP 상태: {response.status_code}\n"
                f"API 코드: {code}\n"
                f"메시지: {message}\n"
                f"발표시간: {base_dt.strftime('%Y%m%d %H00')}"
            )

        except Exception as e:

            last_error = str(e)

    st.error("API 요청 실패")
    st.code(last_error)

    return None


# ==========================================
# 6. 데이터 정리
# ==========================================
def make_dataframe(items):

    if not items:
        return pd.DataFrame()

    df = pd.DataFrame(items)

    # 시간대 정보가 없는 datetime으로 통일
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

    day_df = df[
        df["fcstDate"] == date.strftime("%Y%m%d")
    ]

    temps = day_df[
        day_df["category"] == "TMP"
    ]["fcstValue"]

    if temps.empty:
        return None, None

    temps = pd.to_numeric(
        temps, errors="coerce"
    ).dropna()

    if temps.empty:
        return None, None

    return temps.max(), temps.min()


# ==========================================
# 7. 지역 선택
# ==========================================
district = st.selectbox(
    "📍 서울 지역 선택",
    list(DISTRICTS.keys())
)

nx, ny = DISTRICTS[district]

if st.button("🌸 날씨 확인하기", use_container_width=True):

    with st.spinner("날씨 정보를 불러오는 중입니다..."):

        items = get_weather(nx, ny)

    if not items:
        st.stop()

    df = make_dataframe(items)

    # ==========================================
    # 8. 오늘 날씨
    # ==========================================
    today = datetime.now(SEOUL).date()
    today_str = today.strftime("%Y%m%d")

    st.markdown(f"## 📍 {district} 오늘의 날씨")

    today_df = df[
        df["fcstDate"] == today_str
    ]

    # 현재 서울 시간에서 시간대 정보만 제거
    current_hour = datetime.now(SEOUL).replace(
        tzinfo=None,
        minute=0,
        second=0,
        microsecond=0
    )

    tmp_df = today_df[
        today_df["category"] == "TMP"
    ].copy()

    # datetime은 모두 시간대 정보가 없는 상태
    tmp_df["datetime"] = pd.to_datetime(
        tmp_df["fcstDate"] + tmp_df["fcstTime"],
        format="%Y%m%d%H%M"
    )

    # 현재 시간 이후의 예보 검색
    future_tmp = tmp_df[
        tmp_df["datetime"] >= current_hour
    ]

    if future_tmp.empty:
        future_tmp = tmp_df

    current_temp = (
        future_tmp.iloc[0]["fcstValue"]
        if not future_tmp.empty else "-"
    )

    target_time = (
        future_tmp.iloc[0]["datetime"]
        if not future_tmp.empty else None
    )

    if target_time is not None:

        sky = get_value(
            df, target_time, "SKY"
        )

        pty = get_value(
            df, target_time, "PTY"
        )

        pop = get_value(
            df, target_time, "POP"
        )

    else:

        sky = None
        pty = None
        pop = None

    max_temp, min_temp = get_day_values(
        df, today
    )

    # ==========================================
    # 9. 메인 날씨
    # ==========================================
    st.markdown(
        f"""
        <div class="weather-card">
            <h2>{district}</h2>
            <h1 style="font-size:65px;">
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

    # ==========================================
    # 10. 3일 예보
    # ==========================================
    st.markdown("---")
    st.header("🌷 3일 날씨 예보")

    periods = {
        "아침": ["0600", "0700", "0800", "0900"],
        "정오": ["1200", "1300", "1400", "1500"],
        "저녁": ["1800", "1900", "2000", "2100"]
    }

    preferred_times = {
        "아침": "0800",
        "정오": "1300",
        "저녁": "1900"
    }

    for day_offset in range(3):

        forecast_date = today + timedelta(
            days=day_offset
        )

        date_str = forecast_date.strftime("%Y%m%d")

        st.markdown(
            f"### 📅 {forecast_date.strftime('%m월 %d일')}"
        )

        day_df = df[
            df["fcstDate"] == date_str
        ]

        cols = st.columns(3)

        for col, (period, times) in zip(
            cols, periods.items()
        ):

            with col:

                st.markdown(f"#### 🌸 {period}")

                selected_times = day_df[
                    day_df["fcstTime"].isin(times)
                ]

                if selected_times.empty:

                    st.info("예보 데이터가 없습니다.")
                    continue

                preferred_time = preferred_times[period]

                # 해당 시간대의 TMP 행을 먼저 찾기
                temp_rows = selected_times[
                    selected_times["category"] == "TMP"
                ]

                row_time = temp_rows[
                    temp_rows["fcstTime"] == preferred_time
                ]

                if row_time.empty:

                    row_time = temp_rows

                if row_time.empty:

                    st.info("예보 데이터가 없습니다.")
                    continue

                selected_time_str = row_time.iloc[0]["fcstTime"]

                selected_datetime = pd.to_datetime(
                    date_str + selected_time_str,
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
                        <h1>
                            {temp if temp is not None else '-'}℃
                        </h1>
                        <p>{sky_text(sky_code)}</p>
                        <p>{pty_text(pty_code)}</p>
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

    # ==========================================
    # 11. 출처
    # ==========================================
    st.markdown("---")

    st.caption(
        "출처: 기상청 단기예보 | "
        "예보는 발표 시점과 지역에 따라 달라질 수 있습니다."
    )
