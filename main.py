import streamlit as st
import pandas as pd
import urllib.request
import json
from datetime import datetime, timedelta

# 1. 웹 페이지 기본 설정
st.set_page_config(page_title="미적분Ⅰ 탐구 & 심화: 기간별 기온 예측 실험실", layout="wide")

st.title("🌡️ 미적분Ⅰ 탐구 & 확장: 도시·기간별 기온 변화율 및 예측 실험실")
st.markdown("""
원하는 **도시와 날짜 기간**을 선택하면 실제 기상 관측 데이터를 불러와, 
**고2 미적분Ⅰ(평균변화율·접선의 방정식·극값·평균값 정리)**과 **심화 확장(이차도함수와 2차 근사)**의 예측 정확도를 비교·분석합니다.
""")

# 2. 고2 미적분Ⅰ & 심화 확장 수학적 원리 안내
with st.expander("📘 탐구 보고서용 수학적 원리 (고2 미적분Ⅰ 기본 → 심화 확장)", expanded=True):
    col_math1, col_math2 = st.columns(2)
    with col_math1:
        st.markdown(r"""
        #### [기본] 고2 미적분Ⅰ: 접선의 방정식 (1차 선형 근사)
        * **순간변화율 근사:** 직전 $\Delta t$시간 동안의 평균변화율로 미분계수 $f'(t)$를 근사합니다.
          $$f'(t) \approx \frac{f(t) - f(t-\Delta t)}{\Delta t}$$
        * **1차 예측식 (전진법):** 점 $(t, f(t))$에서의 접선을 따라 $h$시간 뒤를 예측합니다.
          $$\hat{f}_1(t+h) = f(t) + f'(t) \cdot h$$
        * **극대·극소와 오차:** 최고기온(극대)·최저기온(극소) 부근에서는 $f'(t)$의 부호가 바뀌므로 직선 예측의 오차가 커집니다.
        """)
    with col_math2:
        st.markdown(r"""
        #### [확장] 심화 탐구: 이차도함수 $f''(t)$와 2차 근사
        * **이차도함수 근사:** 기울기 $f'(t)$의 변화율을 구해 기온 상승이 **가속($f''>0$)**되는지 **둔화($f''<0$)**되는지 파악합니다.
          $$f''(t) \approx \frac{f'(t) - f'(t-1)}{1}$$
        * **2차 예측식 (테일러 근사 확장):** 곡선의 휘어짐(볼록성)까지 반영하여 예측 정확도를 높입니다.
          $$\hat{f}_2(t+h) = f(t) + f'(t)h + \frac{1}{2}f''(t)h^2$$
        """)

st.divider()

# 3. 주요 도시 좌표 데이터
CITIES = {
    "경기도 용인시 (수지구)": (37.3219, 127.0978),
    "서울특별시": (37.5665, 126.9780),
    "인천광역시": (37.4563, 126.7052),
    "강원도 강릉시 (동해안)": (37.7519, 128.8761),
    "강원도 대관령 (고산지대)": (37.6772, 128.7183),
    "대전광역시": (36.3504, 127.3845),
    "대구광역시": (35.8714, 128.6014),
    "부산광역시": (35.1796, 129.0756),
    "제주특별자치도": (33.4996, 126.5312),
}

# 4. Open-Meteo 기상 데이터 호출 함수 (과거 기록 + 최근 데이터 모두 지원)
@st.cache_data(ttl=1800)
def fetch_period_weather(lat, lon, start_date_str, end_date_str, is_archive=False):
    if is_archive:
        base_url = "https://archive-api.open-meteo.com/v1/archive"
    else:
        base_url = "https://api.open-meteo.com/v1/forecast"

    url = (
        f"{base_url}?latitude={lat}&longitude={lon}&hourly=temperature_2m"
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

# 5. 도시 및 기간 설정 컨트롤 패널
st.subheader("🌍 1. 분석할 도시와 날짜 기간 선택")

now_kst = datetime.utcnow() + timedelta(hours=9)
today_date = now_kst.date()

col1, col2, col3, col4 = st.columns([1.3, 1.5, 1, 1])

with col1:
    selected_city = st.selectbox("관측 도시 선택", list(CITIES.keys()), index=0)

with col2:
    # 기본값: 4일 전 ~ 오늘
    default_start = today_date - timedelta(days=4)
    date_range = st.date_input(
        "조회 기간 선택 (시작일 ~ 종료일)",
        value=(default_start, today_date),
        min_value=today_date - timedelta(days=365),
        max_value=today_date
    )

with col3:
    dt_hours = st.slider("변화율 계산 간격 Δt (시간)", min_value=1, max_value=6, value=2, help="평균변화율을 구할 시간 간격입니다.")

with col4:
    pred_h = st.slider("예측할 미래 시간 h (시간 뒤)", min_value=1, max_value=4, value=1, help="현재 시점에서 몇 시간 뒤 기온을 예측할지 설정합니다.")

# 날짜 선택 유효성 확인
if isinstance(date_range, tuple) and len(date_range) == 2:
    start_d, end_d = date_range
else:
    st.warning("달력에서 시작일과 종료일을 모두 선택해 주세요.")
    st.stop()

if start_d > end_d:
    st.error("시작일이 종료일보다 늦을 수 없습니다.")
    st.stop()

lat, lon = CITIES[selected_city]

# 7일 이전 과거 데이터는 archive API, 최근 데이터는 forecast API 사용
use_archive = (today_date - start_d).days > 7

try:
    with st.spinner(f"{selected_city} ({start_d} ~ {end_d}) 기온 데이터를 불러오는 중..."):
        df_raw = fetch_period_weather(lat, lon, start_d.strftime("%Y-%m-%d"), end_d.strftime("%Y-%m-%d"), is_archive=use_archive)

    # 현재 시각 이후의 미관측 데이터 제외
    df = df_raw[df_raw["시각"] <= now_kst.replace(minute=0, second=0, microsecond=0)].copy().reset_index(drop=True)
    df["실제_기온"] = pd.to_numeric(df["실제_기온"], errors="coerce").interpolate(method="linear").bfill().ffill()

    if len(df) < dt_hours + pred_h + 3:
        st.warning("선택한 기간의 데이터가 너무 적습니다. 최소 2일 이상 기간을 선택해 주세요.")
        st.stop()

    # 6. 미분 계산: 일차도함수(평균변화율), 이차도함수, 1차 예측, 2차 확장 예측
    df["일차도함수_f'(°C/h)"] = (df["실제_기온"] - df["실제_기온"].shift(dt_hours)) / float(dt_hours)
    df["이차도함수_f''(°C/h²)"] = df["일차도함수_f'(°C/h)"].diff(1)

    # [모델 A] 고2 미적분Ⅰ: 1차 접선 근사 예측 -> f(t) + f'(t) * h
    df["1차_예측기온(°C)"] = (df["실제_기온"] + df["일차도함수_f'(°C/h)"] * pred_h).shift(pred_h)

    # [모델 B] 심화 확장: 2차 테일러 근사 예측 -> f(t) + f'(t)*h + 0.5*f''(t)*h^2
    df["2차_확장예측(°C)"] = (
        df["실제_기온"]
        + df["일차도함수_f'(°C/h)"] * pred_h
        + 0.5 * df["이차도함수_f''(°C/h²)"] * (pred_h ** 2)
    ).shift(pred_h)

    # 오차 계산
    df["1차_절대오차"] = (df["실제_기온"] - df["1차_예측기온(°C)"]).abs()
    df["2차_절대오차"] = (df["실제_기온"] - df["2차_확장예측(°C)"]).abs()

    mae_1st = df["1차_절대오차"].mean()
    mae_2nd = df["2차_절대오차"].mean()

    # 7. 핵심 요약 지표 출력
    st.divider()
    st.subheader(f"📊 2. {selected_city} ({start_d} ~ {end_d}) 예측 성능 분석")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric(
        f"[고2 기본] 1차 접선 예측 오차 (MAE)",
        f"{mae_1st:.2f} °C",
        help="f(t) + f'(t)h 공식만 사용했을 때의 평균 오차입니다."
    )
    m2.metric(
        f"[심화 확장] 2차 근사 예측 오차 (MAE)",
        f"{mae_2nd:.2f} °C",
        f"1차 대비 {mae_2nd - mae_1st:+.2f} °C",
        delta_color="inverse",
        help="이차도함수 f''(t)까지 반영했을 때의 평균 오차입니다."
    )
    m3.metric(
        "기간 내 최고 기온 (극댓값)",
        f"{df['실제_기온'].max():.1f} °C",
        df.loc[df['실제_기온'].idxmax(), '시각'].strftime("%m/%d %H:%M")
    )
    m4.metric(
        "기간 내 최저 기온 (극솟값)",
        f"{df['실제_기온'].min():.1f} °C",
        df.loc[df['실제_기온'].idxmin(), '시각'].strftime("%m/%d %H:%M")
    )

    # 8. 기간 전체 시각화 그래프
    st.subheader(f"📈 3. 선택한 기간 전체의 실제 기온 vs 예측 기온 그래프 ({pred_h}시간 뒤 예측)")
    st.caption("그래프 위에 마우스를 올리면 각 시각의 실제 기온, 1차 접선 예측, 2차 확장 예측 수치를 비교할 수 있습니다.")

    df_plot = df.set_index("시각")
    st.line_chart(
        df_plot[["실제_기온", "1차_예측기온(°C)", "2차_확장예측(°C)"]],
        color=["#1f77b4", "#ff7f0e", "#2ca02c"]
    )

    # 9. 고2 미적분Ⅰ 교과 개념 심화 검증 탭
    st.subheader("🔬 4. 고2 미적분Ⅰ 교과 개념으로 데이터 깊이 읽기")
    tab_ext1, tab_ext2, tab_ext3 = st.tabs([
        "📌 ① 극대·극소 부근에서 오차가 커지는 이유",
        "📐 ② 평균값 정리(MVT) 실제 데이터 검증",
        "📋 ③ 시간별 전체 계산 데이터표"
    ])

    with tab_ext1:
        st.markdown("""
        **고2 미적분Ⅰ '함수의 극대와 극소' 연결:**  
        기온이 올라가다 멈추는 **극댓값(낮 최고기온)**과 내려가다 멈추는 **극솟값(새벽 최저기온)** 부근에서는 접선의 기울기 $f'(t)$가 $0$을 지나며 부호가 바뀝니다. 
        따라서 직전 기울기를 그대로 연장하는 예측은 극값 부근에서 가장 큰 오차를 보입니다.
        """)
        top_errors = df.nlargest(5, "1차_절대오차")[["시각", "실제_기온", "일차도함수_f'(°C/h)", "1차_예측기온(°C)", "1차_절대오차"]].copy()
        top_errors["시각"] = top_errors["시각"].dt.strftime("%Y-%m-%d %H:%M")
        st.write("**선택한 기간 중 예측 오차가 가장 컸던 상위 5개 시점:**")
        st.dataframe(top_errors.style.format({
            "실제_기온": "{:.1f} °C",
            "일차도함수_f'(°C/h)": "{:+.2f}",
            "1차_예측기온(°C)": "{:.2f} °C",
            "1차_절대오차": "{:.2f} °C"
        }), use_container_width=True)

    with tab_ext2:
        st.markdown(r"""
        **고2 미적분Ⅰ '평균값 정리' 연결:**  
        닫힌구간 $[a, b]$에서 연속이고 열린구간 $(a, b)$에서 미분가능할 때, 구간의 평균변화율과 순간변화율이 같아지는 지점 $c$가 적어도 하나 존재합니다.
        $$\frac{f(b) - f(a)}{b - a} = f'(c)$$
        """)
        t_start_val = df["실제_기온"].iloc[0]
        t_end_val = df["실제_기온"].iloc[-1]
        total_hours_diff = (df["시각"].iloc[-1] - df["시각"].iloc[0]).total_seconds() / 3600.0
        overall_avg_rate = (t_end_val - t_start_val) / total_hours_diff

        # 전체 평균변화율과 순간변화율(1시간 변화율)이 가장 가까운 시점 찾기
        df["1시간_순간변화율"] = df["실제_기온"].diff(1)
        mvt_idx = (df["1시간_순간변화율"] - overall_avg_rate).abs().idxmin()
        mvt_time = df.loc[mvt_idx, "시각"].strftime("%Y-%m-%d %H:%M")
        mvt_rate = df.loc[mvt_idx, "1시간_순간변화율"]

        st.success(
            f"선택한 기간 전체({start_d} ~ {end_d})의 **평균변화율**은 `{overall_avg_rate:+.4f} °C/h` 이며, "
            f"이와 순간변화율이 가장 일치하는 시점 $c$는 **{mvt_time}** (당시 변화율 `{mvt_rate:+.2f} °C/h`)입니다."
        )

    with tab_ext3:
        display_df = df[["시각", "실제_기온", "일차도함수_f'(°C/h)", "이차도함수_f''(°C/h²)", "1차_예측기온(°C)", "2차_확장예측(°C)", "1차_절대오차", "2차_절대오차"]].copy()
        display_df["시각"] = display_df["시각"].dt.strftime("%Y-%m-%d %H:%M")
        st.dataframe(
            display_df.style.format({
                "실제_기온": "{:.1f}",
                "일차도함수_f'(°C/h)": "{:+.2f}",
                "이차도함수_f''(°C/h²)": "{:+.2f}",
                "1차_예측기온(°C)": "{:.2f}",
                "2차_확장예측(°C)": "{:.2f}",
                "1차_절대오차": "{:.2f}",
                "2차_절대오차": "{:.2f}"
            }, na_rep="-"),
            use_container_width=True
        )

except Exception as e:
    st.error(f"데이터를 불러오는 중 오류가 발생했습니다: {e}")
    st.info("종료일을 오늘 날짜 이하로 설정했는지 확인하거나 잠시 후 다시 시도해 주세요.")
