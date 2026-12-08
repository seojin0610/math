import streamlit as st
import pandas as pd
import urllib.request
import json
from datetime import datetime, timedelta

# 1. 웹 페이지 기본 설정
st.set_page_config(
    page_title="SKYCAST | 실시간 기온 & 단기 날씨 예측",
    page_icon="🌤️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# 2. 실제 상용 웹사이트 스타일 CSS (Pretendard 폰트 + 상단 네비게이션 바 + 카드 UI)
st.markdown("""
    <style>
    @import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard/dist/web/static/pretendard.css');

    html, body, [class*="css"] {
        font-family: 'Pretendard', -apple-system, BlinkMacSystemFont, system-ui, Roboto, sans-serif !important;
        background-color: #F4F6F9;
        color: #111827;
    }

    /* Streamlit 기본 상단 여백 및 메뉴 숨김 처리로 실제 웹사이트처럼 연출 */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}

    .block-container {
        padding-top: 1.2rem !important;
        padding-bottom: 3rem !important;
        max-width: 1200px;
    }

    /* 상단 네비게이션 헤더 바 */
    .navbar {
        background: linear-gradient(135deg, #0F172A 0%, #1E3A8A 100%);
        padding: 18px 28px;
        border-radius: 16px;
        color: white;
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 22px;
        box-shadow: 0 4px 14px rgba(15, 23, 42, 0.12);
    }
    .nav-logo {
        font-size: 1.45rem;
        font-weight: 800;
        letter-spacing: -0.5px;
        display: flex;
        align-items: center;
        gap: 10px;
    }
    .nav-badge {
        background-color: rgba(255, 255, 255, 0.16);
        padding: 5px 12px;
        border-radius: 20px;
        font-size: 0.82rem;
        font-weight: 600;
        color: #E0F2FE;
    }

    /* 요약 메트릭 카드 (구글 날씨 스타일) */
    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #E5E7EB;
        padding: 20px 22px;
        border-radius: 16px;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
        transition: transform 0.15s ease;
    }
    div[data-testid="stMetric"]:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 16px rgba(0, 0, 0, 0.07);
    }
    div[data-testid="stMetricLabel"] {
        font-size: 0.95rem !important;
        font-weight: 600 !important;
        color: #6B7280 !important;
    }
    div[data-testid="stMetricValue"] {
        font-size: 2.1rem !important;
        font-weight: 800 !important;
        color: #111827 !important;
        letter-spacing: -0.5px;
    }

    /* 콘텐츠 섹션 카드 */
    .section-card {
        background-color: #FFFFFF;
        border: 1px solid #E5E7EB;
        border-radius: 16px;
        padding: 22px 24px;
        margin-bottom: 18px;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.03);
    }
    .section-title {
        font-size: 1.15rem;
        font-weight: 700;
        color: #111827;
        margin-bottom: 4px;
    }
    .section-sub {
        font-size: 0.88rem;
        color: #6B7280;
        margin-bottom: 16px;
    }

    /* 탭 디자인 개선 */
    button[data-baseweb="tab"] {
        font-size: 0.98rem !important;
        font-weight: 700 !important;
        padding: 10px 18px !important;
    }
    </style>
""", unsafe_allow_html=True)

# 3. 실제 웹사이트 상단 네비게이션 바
st.markdown("""
<div class="navbar">
    <div class="nav-logo">
        <span>🌤️ SKYCAST</span>
        <span style="font-weight: 400; font-size: 1.05rem; color: #93C5FD;">| 실시간 기온 관측 & 단기 예측 포털</span>
    </div>
    <div class="nav-badge">● LIVE 기상 데이터 연동 중 (KST)</div>
</div>
""", unsafe_allow_html=True)

# 4. 주요 도시 좌표 데이터
CITIES = {
    "경기도 용인시 수지구": (37.3219, 127.0978),
    "서울특별시 중구": (37.5665, 126.9780),
    "인천광역시 연수구": (37.4563, 126.7052),
    "강원도 강릉시": (37.7519, 128.8761),
    "강원도 대관령": (37.6772, 128.7183),
    "대전광역시 유성구": (36.3504, 127.3845),
    "대구광역시 수성구": (35.8714, 128.6014),
    "부산광역시 해운대구": (35.1796, 129.0756),
    "제주특별자치도 제주시": (33.4996, 126.5312),
}

# 5. 기상 데이터 불러오기 함수
@st.cache_data(ttl=1800)
def get_weather(lat, lon, start_str, end_str, is_archive=False):
    base_url = "https://archive-api.open-meteo.com/v1/archive" if is_archive else "https://api.open-meteo.com/v1/forecast"
    url = (
        f"{base_url}?latitude={lat}&longitude={lon}&hourly=temperature_2m"
        f"&start_date={start_str}&end_date={end_str}&timezone=Asia%2FSeoul"
    )
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=10) as response:
        data = json.loads(response.read().decode('utf-8'))

    return pd.DataFrame({
        "시각": pd.to_datetime(data["hourly"]["time"]),
        "실제 기온": data["hourly"]["temperature_2m"]
    })

# 6. 검색 및 필터 컨트롤 패널 (포털 검색 바 느낌)
now_kst = datetime.utcnow() + timedelta(hours=9)
today = now_kst.date()

with st.container():
    c1, c2, c3, c4 = st.columns([1.3, 1.4, 1.1, 1.1])
    with c1:
        city = st.selectbox("📍 지역 선택", list(CITIES.keys()), index=0)
    with c2:
        date_range = st.date_input(
            "📅 조회 기간",
            value=(today - timedelta(days=3), today),
            min_value=today - timedelta(days=365),
            max_value=today
        )
    with c3:
        dx_hours = st.selectbox("⏱️ 변화율 산출 기준", [1, 2, 3, 6], index=1, format_func=lambda x: f"최근 {x}시간 추세")
    with c4:
        pred_h = st.radio("🔮 단기 예측 시점", [1, 2, 3], format_func=lambda x: f"{x}시간 뒤", horizontal=True)

if not (isinstance(date_range, tuple) and len(date_range) == 2):
    st.info("달력에서 시작 날짜와 종료 날짜를 모두 선택해 주세요.")
    st.stop()

start_d, end_d = date_range
if start_d > end_d:
    st.error("시작 날짜가 종료 날짜보다 빠르도록 선택해 주세요.")
    st.stop()

lat, lon = CITIES[city]
is_archive = (today - start_d).days > 7

try:
    with st.spinner("최신 기상 관측 데이터를 동기화하는 중입니다..."):
        df_raw = get_weather(lat, lon, start_d.strftime("%Y-%m-%d"), end_d.strftime("%Y-%m-%d"), is_archive)

    df = df_raw[df_raw["시각"] <= now_kst.replace(minute=0, second=0, microsecond=0)].copy().reset_index(drop=True)
    df["실제 기온"] = pd.to_numeric(df["실제 기온"], errors="coerce").interpolate().bfill().ffill()

    if len(df) < dx_hours + pred_h + 3:
        st.warning("선택한 기간의 데이터가 부족합니다. 기간을 2일 이상으로 설정해 주세요.")
        st.stop()

    # 7. 내부 예측 연산 (순간변화율 어림 및 접선 방정식 기반 예측)
    df["접선의 기울기 f'(a)"] = (df["실제 기온"] - df["실제 기온"].shift(dx_hours)) / float(dx_hours)
    df["예측 기온"] = (df["실제 기온"] + df["접선의 기울기 f'(a)"] * pred_h).shift(pred_h)
    df["예측 오차"] = (df["실제 기온"] - df["예측 기온"]).abs()

    curr_time = df["시각"].iloc[-1]
    curr_temp = df["실제 기온"].iloc[-1]
    curr_slope = df["접선의 기울기 f'(a)"].iloc[-1]
    future_time = curr_time + timedelta(hours=pred_h)
    future_temp = curr_temp + curr_slope * pred_h
    avg_error = df["예측 오차"].mean()

    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

    # 8. 핵심 요약 카드 4개
    m1, m2, m3, m4 = st.columns(4)
    m1.metric(
        f"현재 관측 기온 ({curr_time.strftime('%H:%M')})",
        f"{curr_temp:.1f}°C",
        f"{city.split()[-1]} 기준"
    )
    m2.metric(
        f"{pred_h}시간 뒤 ({future_time.strftime('%H:%M')}) 예상",
        f"{future_temp:.1f}°C",
        f"{curr_slope * pred_h:+.1f}°C 변화 예상"
    )
    m3.metric(
        "시간당 기온 변화율",
        f"{curr_slope:+.2f}°C/h",
        "기온 상승 추세" if curr_slope > 0 else ("기온 하강 추세" if curr_slope < 0 else "기온 보합세")
    )
    m4.metric(
        "모델 평균 오차 범위",
        f"± {avg_error:.2f}°C",
        "실제 관측값 대비 평균 편차"
    )

    st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)

    # 9. 웹사이트 메인 콘텐츠 탭
    tab1, tab2, tab3, tab4 = st.tabs([
        "📈 실시간 기온 & 예측 추이",
        "🌡️ 최고·최저 기온 및 오차 분석",
        "📊 구간 변화율 분석",
        "📋 시간별 관측 데이터"
    ])

    # [탭 1] 메인 그래프
    with tab1:
        st.markdown(f"""
        <div class="section-card">
            <div class="section-title">{city} 시간별 기온 추이 및 {pred_h}시간 후 예측 비교</div>
            <div class="section-sub">파란색 실선(실제 관측 기온)과 주황색 실선(변화율 기반 예측 기온)의 흐름을 비교합니다.</div>
        </div>
        """, unsafe_allow_html=True)

        df_chart = df.set_index("시각")
        st.line_chart(df_chart[["실제 기온", "예측 기온"]], color=["#2563EB", "#F97316"], height=380)

        st.markdown("""
        <div class="section-card" style="margin-top: 16px;">
            <div class="section-title">시간대별 기온 상승·하강 속도 (°C/h)</div>
            <div class="section-sub">0을 기준으로 위쪽(+)은 기온이 오르는 시간대, 아래쪽(-)은 기온이 내려가는 시간대입니다.</div>
        </div>
        """, unsafe_allow_html=True)
        st.bar_chart(df_chart[["접선의 기울기 f'(a)"]], color="#10B981", height=230)

    # [탭 2] 극대·극소(최고·최저 기온) 및 오차 분석
    with tab2:
        max_idx = df["실제 기온"].idxmax()
        min_idx = df["실제 기온"].idxmin()

        col_ext1, col_ext2 = st.columns(2)
        col_ext1.info(f"☀️ **조회 기간 최고 기온:** `{df.loc[max_idx, '실제 기온']:.1f}°C`  ({df.loc[max_idx, '시각'].strftime('%m월 %d일 %H:%M')} 기록)")
        col_ext2.warning(f"🌙 **조회 기간 최저 기온:** `{df.loc[min_idx, '실제 기온']:.1f}°C`  ({df.loc[min_idx, '시각'].strftime('%m월 %d일 %H:%M')} 기록)")

        st.markdown("""
        <div class="section-card" style="margin-top: 12px;">
            <div class="section-title">예측 오차가 가장 크게 발생한 시점 TOP 5</div>
            <div class="section-sub">기온이 최고점이나 최저점을 찍고 방향이 반대로 전환되는 시점 부근에서 오차가 크게 나타납니다.</div>
        </div>
        """, unsafe_allow_html=True)

        top_err = df.nlargest(5, "예측 오차")[["시각", "실제 기온", "접선의 기울기 f'(a)", "예측 기온", "예측 오차"]].copy()
        top_err["시각"] = top_err["시각"].dt.strftime("%Y-%m-%d %H:%M")
        top_err.columns = ["관측 시각", "실제 기온", "시간당 변화율", "예측 기온", "오차 크기"]
        st.dataframe(
            top_err.style.format({
                "실제 기온": "{:.1f} °C",
                "시간당 변화율": "{:+.2f} °C/h",
                "예측 기온": "{:.1f} °C",
                "오차 크기": "{:.2f} °C"
            }),
            use_container_width=True
        )

    # [탭 3] 평균값 정리 기반 구간 변화율 분석
    with tab3:
        t_start = df["실제 기온"].iloc[0]
        t_end = df["실제 기온"].iloc[-1]
        total_h = (df["시각"].iloc[-1] - df["시각"].iloc[0]).total_seconds() / 3600.0
        overall_avg = (t_end - t_start) / total_h

        df["1시간_변화율"] = df["실제 기온"].diff(1)
        c_idx = (df["1시간_변화율"] - overall_avg).abs().idxmin()
        c_time = df.loc[c_idx, "시각"].strftime("%Y-%m-%d %H:%M")
        c_rate = df.loc[c_idx, "1시간_변화율"]

        st.markdown("""
        <div class="section-card">
            <div class="section-title">선택 기간 전체 평균 변화율 vs 순간 변화율 일치 시점</div>
            <div class="section-sub">조회 시작 시점부터 종료 시점까지의 평균적인 기온 변화 속도와 동일한 속도로 기온이 변한 실제 시점을 탐색합니다.</div>
        </div>
        """, unsafe_allow_html=True)

        col_mvt1, col_mvt2, col_mvt3 = st.columns(3)
        col_mvt1.metric("전체 기간 평균 변화율", f"{overall_avg:+.3f}°C/h", f"{t_start:.1f}°C → {t_end:.1f}°C")
        col_mvt2.metric("평균 변화율과 일치한 시각", c_time)
        col_mvt3.metric("해당 시각의 순간 변화율", f"{c_rate:+.2f}°C/h")

    # [탭 4] 전체 데이터 테이블
    with tab4:
        table_df = df[["시각", "실제 기온", "접선의 기울기 f'(a)", "예측 기온", "예측 오차"]].iloc[::-1].copy()
        table_df["시각"] = table_df["시각"].dt.strftime("%Y-%m-%d %H:%M")
        table_df.columns = ["관측 시각", "실제 기온", "시간당 변화율", "예측 기온", "오차 크기"]
        st.dataframe(
            table_df.style.format({
                "실제 기온": "{:.1f} °C",
                "시간당 변화율": "{:+.2f} °C/h",
                "예측 기온": "{:.1f} °C",
                "오차 크기": "{:.2f} °C"
            }, na_rep="-"),
            use_container_width=True
        )

    # 10. 웹사이트 하단 푸터 (출처 표기)
    st.markdown("""
    <div style="text-align: center; color: #9CA3AF; font-size: 0.82rem; margin-top: 36px; padding-top: 16px; border-top: 1px solid #E5E7EB;">
        SKYCAST Weather Analytics · 기상 데이터 출처: Open-Meteo Global Weather API (KMA/NOAA/ECMWF 통합 관측 데이터)
    </div>
    """, unsafe_allow_html=True)

except Exception:
    st.error("기상 서버와 통신하는 중 일시적인 오류가 발생했습니다. 잠시 후 새로고침해 주세요.")
