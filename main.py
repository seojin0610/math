import streamlit as st
import pandas as pd
import urllib.request
import json
from datetime import datetime, timedelta

# 1. 웹 페이지 기본 설정
st.set_page_config(page_title="고2 미적분Ⅰ 탐구: 기온 예측 대시보드", page_icon="🌡️", layout="wide")

# 2. 프로젝터/교실 화면에서도 선명하게 보이는 고대비 & 고가독성 스타일
st.markdown("""
    <style>
    .block-container {
        padding-top: 1.8rem;
        padding-bottom: 2rem;
    }
    /* 요약 카드 디자인: 선명한 테두리와 그림자 */
    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 2px solid #CBD5E1;
        border-left: 6px solid #1D4ED8;
        padding: 16px 20px;
        border-radius: 10px;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.06);
    }
    div[data-testid="stMetricLabel"] {
        font-size: 1.05rem !important;
        font-weight: 700 !important;
        color: #1E293B !important;
    }
    div[data-testid="stMetricValue"] {
        font-size: 2.0rem !important;
        font-weight: 800 !important;
        color: #0F172A !important;
    }
    /* 공식 안내 박스 */
    .formula-box {
        background-color: #EFF6FF;
        border: 1.5px solid #93C5FD;
        border-radius: 10px;
        padding: 16px 20px;
        margin-bottom: 16px;
        color: #1E3A8A;
    }
    </style>
""", unsafe_allow_html=True)

# 3. 상단 타이틀 및 고2 교과서 핵심 공식 배너
st.title("🌡️ [고2 미적분Ⅰ] 평균변화율과 접선의 방정식을 이용한 기온 예측")
st.markdown("**데이터 출처:** Open-Meteo 기상 관측 API (국가 기상기관 통합 데이터 · 대한민국 표준시 KST 기준)")

st.markdown("""
<div class="formula-box">
    <b>📘 적용된 고2 미적분Ⅰ 핵심 원리</b><br>
    • <b>① 평균변화율로 미분계수 어림:</b> 최근 Δx시간 동안의 평균변화율을 현재 시각의 접선의 기울기 <b>f'(a)</b>로 사용<br>
    • <b>② 접선의 방정식 예측:</b> 점 (a, f(a))에서의 접선 <b>y = f(a) + f'(a)(x - a)</b>에 x = a + h를 대입하여 <b>예측 기온 = f(a) + f'(a)·h</b> 계산
</div>
""", unsafe_allow_html=True)

# 4. 주요 도시 좌표
CITIES = {
    "용인시 수지구": (37.3219, 127.0978),
    "서울특별시": (37.5665, 126.9780),
    "인천광역시": (37.4563, 126.7052),
    "강원도 강릉시": (37.7519, 128.8761),
    "강원도 대관령": (37.6772, 128.7183),
    "대전광역시": (36.3504, 127.3845),
    "대구광역시": (35.8714, 128.6014),
    "부산광역시": (35.1796, 129.0756),
    "제주특별자치도": (33.4996, 126.5312),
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

# 6. 사용자 설정 컨트롤 패널
now_kst = datetime.utcnow() + timedelta(hours=9)
today = now_kst.date()

st.subheader("⚙️ 1. 관측 조건 설정")
c1, c2, c3, c4 = st.columns([1.2, 1.4, 1.2, 1.2])
with c1:
    city = st.selectbox("📍 관측 지역", list(CITIES.keys()), index=0)
with c2:
    date_range = st.date_input(
        "📅 분석 기간 (시작일 ~ 종료일)",
        value=(today - timedelta(days=3), today),
        min_value=today - timedelta(days=365),
        max_value=today
    )
with c3:
    dx_hours = st.selectbox("📐 평균변화율 구간 (Δx)", [1, 2, 3, 6], index=1, format_func=lambda x: f"최근 {x}시간 평균변화율")
with c4:
    pred_h = st.radio("⏰ 예측 시간 (h)", [1, 2, 3], format_func=lambda x: f"{x}시간 뒤", horizontal=True)

if not (isinstance(date_range, tuple) and len(date_range) == 2):
    st.info("달력에서 시작 날짜와 끝 날짜를 모두 선택해 주세요.")
    st.stop()

start_d, end_d = date_range
if start_d > end_d:
    st.error("시작 날짜가 끝 날짜보다 빠르도록 선택해 주세요.")
    st.stop()

lat, lon = CITIES[city]
is_archive = (today - start_d).days > 7

try:
    with st.spinner(f"{city}의 기상 관측 데이터를 불러오는 중입니다..."):
        df_raw = get_weather(lat, lon, start_d.strftime("%Y-%m-%d"), end_d.strftime("%Y-%m-%d"), is_archive)

    df = df_raw[df_raw["시각"] <= now_kst.replace(minute=0, second=0, microsecond=0)].copy().reset_index(drop=True)
    df["실제 기온"] = pd.to_numeric(df["실제 기온"], errors="coerce").interpolate().bfill().ffill()

    if len(df) < dx_hours + pred_h + 3:
        st.warning("선택한 기간의 데이터가 부족합니다. 기간을 2일 이상으로 선택해 주세요.")
        st.stop()

    # 7. 고2 미적분Ⅰ 계산
    df["접선의 기울기 f'(a)"] = (df["실제 기온"] - df["실제 기온"].shift(dx_hours)) / float(dx_hours)
    df["접선 예측 기온"] = (df["실제 기온"] + df["접선의 기울기 f'(a)"] * pred_h).shift(pred_h)
    df["예측 오차"] = (df["실제 기온"] - df["접선 예측 기온"]).abs()

    curr_time = df["시각"].iloc[-1]
    curr_temp = df["실제 기온"].iloc[-1]
    curr_slope = df["접선의 기울기 f'(a)"].iloc[-1]
    future_time = curr_time + timedelta(hours=pred_h)
    future_temp = curr_temp + curr_slope * pred_h
    avg_error = df["예측 오차"].mean()

    st.divider()
    st.subheader(f"📊 2. {city} 실시간 미분 분석 요약")

    # 8. 고대비 요약 카드 4개
    m1, m2, m3, m4 = st.columns(4)
    m1.metric(f"현재 기온 ({curr_time.strftime('%H:%M')})", f"{curr_temp:.1f} °C")
    m2.metric(
        f"{pred_h}시간 뒤 ({future_time.strftime('%H:%M')}) 예측",
        f"{future_temp:.1f} °C",
        f"{curr_slope * pred_h:+.1f} °C 변화 예상"
    )
    m3.metric(
        "현재 접선의 기울기 f'(a)",
        f"{curr_slope:+.2f} °C/h",
        "기온 증가 구간 (f'>0)" if curr_slope > 0 else ("기온 감소 구간 (f'<0)" if curr_slope < 0 else "변화 없음 (f'=0)")
    )
    m4.metric("기간 내 평균 오차", f"± {avg_error:.2f} °C", "실제 기온과의 평균 차이")

    st.markdown("<br>", unsafe_allow_html=True)

    # 9. 고2 교과서 개념별 심층 탐구 탭
    tab1, tab2, tab3, tab4 = st.tabs([
        "📈 1. 실제 기온 vs 접선 예측 그래프",
        "⛰️ 2. 극대·극소와 오차 원인 분석",
        "📐 3. 평균값 정리(MVT) 실제 검증",
        "📋 4. 시간별 전체 데이터 표"
    ])

    # [탭 1] 선명한 고대비 색상 차트 (진한 파랑 vs 선명한 주황)
    with tab1:
        st.markdown(f"#### ① {city} 실제 관측 기온(파란선)과 접선 예측 기온(주황선) 비교")
        st.caption("파란색: 실제 관측 기온  |  주황색: 접선의 방정식 f(a) + f'(a)·h 예측 기온")
        df_chart = df.set_index("시각")
        st.line_chart(df_chart[["실제 기온", "접선 예측 기온"]], color=["#1D4ED8", "#EA580C"], height=380)

        st.markdown("#### ② 시간별 기온 변화율 — 접선의 기울기 f'(a) 추이")
        st.caption("0보다 크면(+) 기온 상승 구간, 0보다 작으면(-) 기온 하강 구간입니다.")
        st.bar_chart(df_chart[["접선의 기울기 f'(a)"]], color="#059669", height=240)

    # [탭 2] 극대·극소와 오차 분석
    with tab2:
        st.markdown("#### 함수의 극대·극소 부근에서 예측 오차가 커지는 이유")
        st.info("낮 최고 기온(**극댓값**)과 새벽 최저 기온(**극솟값**) 부근에서는 접선의 기울기 **f'(x)가 0을 지나며 부호가 반대로 바뀝니다.** 따라서 직전 기울기로 예측한 값과 실제 기온 사이에 가장 큰 오차가 발생합니다.")

        max_idx = df["실제 기온"].idxmax()
        min_idx = df["실제 기온"].idxmin()

        col_ext1, col_ext2 = st.columns(2)
        col_ext1.success(f"☀️ **기간 내 극댓값 (최고 기온):** `{df.loc[max_idx, '실제 기온']:.1f} °C`  ({df.loc[max_idx, '시각'].strftime('%m월 %d일 %H:%M')})")
        col_ext2.warning(f"🌙 **기간 내 극솟값 (최저 기온):** `{df.loc[min_idx, '실제 기온']:.1f} °C`  ({df.loc[min_idx, '시각'].strftime('%m월 %d일 %H:%M')})")

        st.markdown("**🔍 예측 오차가 가장 컸던 상위 5개 시점 (극대·극소 부근인지 확인)**")
        top_err = df.nlargest(5, "예측 오차")[["시각", "실제 기온", "접선의 기울기 f'(a)", "접선 예측 기온", "예측 오차"]].copy()
        top_err["시각"] = top_err["시각"].dt.strftime("%Y-%m-%d %H:%M")
        st.dataframe(
            top_err.style.format({
                "실제 기온": "{:.1f} °C",
                "접선의 기울기 f'(a)": "{:+.2f} °C/h",
                "접선 예측 기온": "{:.1f} °C",
                "예측 오차": "{:.2f} °C"
            }),
            use_container_width=True
        )

    # [탭 3] 평균값 정리(MVT) 검증
    with tab3:
        st.markdown("#### 실제 기온 데이터로 확인하는 '평균값 정리'")
        st.latex(r"\frac{f(b) - f(a)}{b - a} = f'(c)")
        st.write("선택한 기간의 시작 시각($a$)과 끝 시각($b$)을 잇는 **전체 평균변화율**과, 그와 같은 기울기를 갖는 **순간변화율 시점 $c$**를 실제 데이터에서 찾아냅니다.")

        t_start = df["실제 기온"].iloc[0]
        t_end = df["실제 기온"].iloc[-1]
        total_h = (df["시각"].iloc[-1] - df["시각"].iloc[0]).total_seconds() / 3600.0
        overall_avg = (t_end - t_start) / total_h

        df["1시간_변화율"] = df["실제 기온"].diff(1)
        c_idx = (df["1시간_변화율"] - overall_avg).abs().idxmin()
        c_time = df.loc[c_idx, "시각"].strftime("%Y-%m-%d %H:%M")
        c_rate = df.loc[c_idx, "1시간_변화율"]

        col_mvt1, col_mvt2, col_mvt3 = st.columns(3)
        col_mvt1.metric("기간 전체 평균변화율", f"{overall_avg:+.3f} °C/h", f"{t_start:.1f}°C → {t_end:.1f}°C")
        col_mvt2.metric("평균값 정리를 만족하는 시점 c", c_time)
        col_mvt3.metric("시점 c에서의 순간변화율 f'(c)", f"{c_rate:+.2f} °C/h")

    # [탭 4] 상세 데이터 표
    with tab4:
        table_df = df[["시각", "실제 기온", "접선의 기울기 f'(a)", "접선 예측 기온", "예측 오차"]].iloc[::-1].copy()
        table_df["시각"] = table_df["시각"].dt.strftime("%Y-%m-%d %H:%M")
        st.dataframe(
            table_df.style.format({
                "실제 기온": "{:.1f} °C",
                "접선의 기울기 f'(a)": "{:+.2f} °C/h",
                "접선 예측 기온": "{:.1f} °C",
                "예측 오차": "{:.2f} °C"
            }, na_rep="-"),
            use_container_width=True
        )

except Exception:
    st.error("기상 데이터를 불러오는 중 문제가 발생했습니다. 잠시 후 페이지를 새로고침해 주세요.")
