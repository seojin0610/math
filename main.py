import streamlit as st
import pandas as pd
import urllib.request
import json
from datetime import datetime, timedelta

# 1. 웹 페이지 기본 설정
st.set_page_config(page_title="미적분Ⅰ 탐구: 실시간 기상 데이터 미분 예측기", layout="wide")

st.title("🌡️ 미적분Ⅰ 탐구: 실시간 기상 데이터로 미래 기온 예측하기")
st.markdown("""
전 세계 기상 데이터베이스(Open-Meteo API)에서 **원하는 지역과 기간의 실제 시간별 기온을 실시간으로 불러와**, 
고2 미적분Ⅰ의 **평균변화율·접선의 방정식(전진법)**과 심화 개념인 **이차도함수($f''$)**로 기온을 예측하고 오차를 분석하는 프로그램입니다.
""")

# 2. 수학적 원리 및 고2 미적분Ⅰ 확장 설명 섹션
with st.expander("📘 탐구 보고서용 수학적 원리 (접선의 방정식 · 전진법 · 극값과 오차)", expanded=True):
    st.markdown(r"""
    #### ① 고2 미적분Ⅰ '접선의 방정식'에서 출발하는 예측식
    함수 $f(t)$를 시각 $t$에서의 기온이라고 할 때, 점 $(t, f(t))$에서의 접선의 방정식은 다음과 같습니다.
    $$y = f(t) + f'(t)(x - t)$$
    여기서 $x = t + \Delta t$를 대입하면 $\Delta t$시간 뒤의 예측 기온식을 얻습니다.
    $$f(t + \Delta t) = f(t) + f'(t)\Delta t$$
    실제 관측에서는 $\Delta t \to 0$을 취할 수 없으므로, 직전 시간 간격($\Delta t$)의 **평균변화율** $\frac{f(t) - f(t-\Delta t)}{\Delta t}$을 순간변화율 $f'(t)$의 근삿값으로 사용합니다.

    #### ② 전진법 (Marching Method)과 극대·극소에서의 오차
    * **전진법:** 한 번의 접선 기울기로 먼 미래까지 예측하면 오차가 커지므로, 매 시간($\Delta t$)마다 새로운 관측값으로 기울기 $f'(t)$를 갱신하며 한 걸음씩 예측합니다.
    * **극대·극소 부근의 한계:** 낮 최고 기온(**극댓값**)이나 새벽 최저 기온(**극솟값**) 부근에서는 접선의 기울기 $f'(t)$의 부호가 바뀌므로 직전 기울기로 예측할 때 오차가 가장 크게 발생합니다.
    """)

st.divider()

# 3. 주요 도시 위도·경도 좌표 데이터
CITIES = {
    "경기도 용인시 (수지구)": (37.3219, 127.0978),
    "서울특별시": (37.5665, 126.9780),
    "인천광역시": (37.4563, 126.7052),
    "강원도 강릉시 (동해안)": (37.7519, 128.8761),
    "대전광역시": (36.3504, 127.3845),
    "대구광역시": (35.8714, 128.6014),
    "부산광역시": (35.1796, 129.0756),
    "제주특별자치도": (33.4996, 126.5312),
}

# 4. Open-Meteo 실시간/과거 기상 데이터 호출 함수 (추가 라이브러리 불필요)
@st.cache_data(ttl=1800) # 30분간 데이터 캐싱으로 빠른 속도 유지
def fetch_weather_data(lat, lon, start_date_str, end_date_str):
    url = (
        f"https://api.open-meteo.com/v1/forecast?"
        f"latitude={lat}&longitude={lon}&hourly=temperature_2m"
        f"&start_date={start_date_str}&end_date={end_date_str}&timezone=Asia%2FSeoul"
    )
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=10) as response:
        data = json.loads(response.read().decode('utf-8'))

    df = pd.DataFrame({
        "시각": pd.to_datetime(data["hourly"]["time"]),
        "실제_기온": data["hourly"]["temperature_2m"]
    })
    return df

# 5. 사용자 조건 선택 컨트롤 패널
st.subheader("🌍 1. 관측 지역 및 기간 설정")
col_ctrl1, col_ctrl2, col_ctrl3, col_ctrl4 = st.columns(4)

with col_ctrl1:
    selected_city = st.selectbox("관측 지역 선택", list(CITIES.keys()), index=0)
with col_ctrl2:
    days_back = st.selectbox("조회 기간 선택", [1, 2, 3, 5, 7], index=2, format_func=lambda x: f"최근 {x}일간 (시간별)")
with col_ctrl3:
    dt_hours = st.slider("평균변화율 계산 간격 Δt (시간)", min_value=1, max_value=6, value=1, help="1시간 전과 비교할지, 3시간 평균변화율을 쓸지 선택합니다.")
with col_ctrl4:
    st.write("") # 여백 맞추기
    refresh_btn = st.button("🔄 최신 기상 데이터 불러오기", use_container_width=True)

if refresh_btn:
    st.cache_data.clear()

# 날짜 범위 계산 (오늘 기준 과거 N일 ~ 오늘)
now_kst = datetime.utcnow() + timedelta(hours=9)
today_str = now_kst.strftime("%Y-%m-%d")
start_str = (now_kst - timedelta(days=days_back)).strftime("%Y-%m-%d")

lat, lon = CITIES[selected_city]

try:
    with st.spinner(f"{selected_city}의 실시간 기상 데이터를 불러오는 중입니다..."):
        df_raw = fetch_weather_data(lat, lon, start_str, today_str)

    # 현재 시각 이전까지의 실제 관측 데이터만 필터링 (미래 예보 데이터 제외)
    df = df_raw[df_raw["시각"] <= now_kst.replace(minute=0, second=0, microsecond=0)].copy().reset_index(drop=True)

    # 결측값 보간 처리
    df["실제_기온"] = pd.to_numeric(df["실제_기온"], errors="coerce").interpolate(method="linear").bfill().ffill()

    # 6. 미분 원리를 이용한 변화율 및 예측 계산
    # 일차도함수(평균변화율): f'(t) ≈ (f(t) - f(t - Δt)) / Δt
    df["일차도함수_f'(°C/h)"] = (df["실제_기온"] - df["실제_기온"].shift(dt_hours)) / float(dt_hours)

    # 이차도함수(기울기의 변화율): f''(t) ≈ (f'(t) - f'(t - 1)) / 1
    df["이차도함수_f''(°C/h²)"] = df["일차도함수_f'(°C/h)"].diff(1)

    # 전진법 1시간 뒤 예측: f(t + 1) = f(t) + f'(t) * 1
    df["전진법_예측기온(°C)"] = (df["실제_기온"] + df["일차도함수_f'(°C/h)"] * 1).shift(1)

    # 오차 계산
    df["오차(실제-예측)"] = df["실제_기온"] - df["전진법_예측기온(°C)"]
    df["절대오차(|오차|)"] = df["오차(실제-예측)"].abs()

    # 7. 핵심 요약 지표 및 다음 1시간 실시간 예측
    st.divider()
    st.subheader(f"📊 2. {selected_city} 실시간 미분 분석 및 예측 결과")

    last_time = df["시각"].iloc[-1]
    last_temp = df["실제_기온"].iloc[-1]
    last_fp = df["일차도함수_f'(°C/h)"].iloc[-1]
    last_fpp = df["이차도함수_f''(°C/h²)"].iloc[-1]

    next_time = last_time + timedelta(hours=1)
    next_pred_1st = last_temp + last_fp * 1
    mae = df["절대오차(|오차|)"].mean()
    max_err_idx = df["절대오차(|오차|)"].idxmax()
    max_err_time = df.loc[max_err_idx, "시각"].strftime("%m/%d %H:%M")
    max_err_val = df.loc[max_err_idx, "절대오차(|오차|)"]

    m1, m2, m3, m4 = st.columns(4)
    m1.metric(
        f"현재 관측 기온 ({last_time.strftime('%H:%M')})",
        f"{last_temp:.1f} °C",
        f"변화율 f'(t) = {last_fp:+.2f} °C/h"
    )
    m2.metric(
        f"다음 1시간({next_time.strftime('%H:%M')}) 예측 기온",
        f"{next_pred_1st:.2f} °C",
        f"예상 변화폭 {last_fp:+.2f} °C"
    )
    m3.metric(
        "선택 기간 평균 절대 오차 (MAE)",
        f"{mae:.2f} °C",
        help="실제 관측 기온과 전진법 예측 기온 차이의 평균입니다."
    )
    m4.metric(
        "최대 오차 발생 시각 (극값 부근)",
        f"{max_err_val:.2f} °C",
        f"발생 시각: {max_err_time}",
        delta_color="inverse"
    )

    # 현재 기온 변화 국면 자동 진단 (일차도함수 + 이차도함수)
    if last_fp > 0 and last_fpp > 0:
        st.info(f"📈 **현재 상태 진단 ($f'={last_fp:+.2f}, f''={last_fpp:+.2f}$):** 기온이 오르고 있으며 상승 속도도 빨라지는 **가속 국면**입니다.")
    elif last_fp > 0 and last_fpp <= 0:
        st.info(f"🌤️ **현재 상태 진단 ($f'={last_fp:+.2f}, f''={last_fpp:+.2f}$):** 기온이 오르고 있지만 상승폭이 점차 줄어들어 낮 최고기온(**극댓값**)에 가까워지는 **안정화 국면**입니다.")
    elif last_fp < 0 and last_fpp < 0:
        st.info(f"📉 **현재 상태 진단 ($f'={last_fp:+.2f}, f''={last_fpp:+.2f}$):** 기온이 떨어지고 있으며 하강 속도도 빨라지는 **하강 가속 국면**입니다.")
    else:
        st.info(f"🌙 **현재 상태 진단 ($f'={last_fp:+.2f}, f''={last_fpp:+.2f}$):** 기온 하강세가 둔화되어 새벽 최저기온(**극솟값**)에 가까워지는 **반등 준비 국면**입니다.")

    # 8. 기간별 인터랙티브 그래프 시각화
    st.subheader("📈 3. 시간에 따른 실제 기온 vs 전진법 예측 기온 그래프")
    
    # 그래프에 표시할 최근 시간 범위 슬라이더
    total_hours = len(df)
    view_range = st.slider(
        "그래프 확대/축소 (최근 몇 시간 데이터를 볼까요?)",
        min_value=12,
        max_value=total_hours,
        value=min(48, total_hours)
    )
    df_plot = df.tail(view_range).set_index("시각")

    st.markdown("**① 실제 관측 기온(파란선) vs 미분 전진법 예측 기온(주황선)**")
    st.line_chart(
        df_plot[["실제_기온", "전진법_예측기온(°C)"]],
        color=["#1f77b4", "#ff7f0e"]
    )

    st.markdown("**② 시간별 기온 변화율 $f'(t)$ (도함수 근삿값) 추이**")
    st.bar_chart(
        df_plot[["일차도함수_f'(°C/h)"]],
        color="#2ca02c"
    )

    # 9. 상세 데이터 테이블
    st.subheader("📋 4. 시간별 관측·예측·오차 상세 데이터표")
    display_df = df.iloc[::-1].copy() # 최신 시간이 맨 위에 오도록 역순 정렬
    display_df["시각"] = display_df["시각"].dt.strftime("%Y-%m-%d %H:%M")

    st.dataframe(
        display_df.style.format({
            "실제_기온": "{:.1f} °C",
            "일차도함수_f'(°C/h)": "{:+.2f}",
            "이차도함수_f''(°C/h²)": "{:+.2f}",
            "전진법_예측기온(°C)": "{:.2f} °C",
            "오차(실제-예측)": "{:+.2f} °C",
            "절대오차(|오차|)": "{:.2f} °C"
        }, na_rep="-"),
        use_container_width=True
    )

except Exception as e:
    st.error(f"기상 데이터를 불러오는 중 오류가 발생했습니다: {e}")
    st.info("잠시 후 '최신 기상 데이터 불러오기' 버튼을 다시 눌러주세요.")
