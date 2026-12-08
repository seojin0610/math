import streamlit as st
import pandas as pd

# 1. 웹 페이지 기본 설정
st.set_page_config(page_title="미적분 탐구: 전진법과 이차도함수 기온 예측", layout="wide")

st.title("🌡️ 미적분 탐구: 전진법(Marching Method)과 이차도함수 기온 예측기")
st.markdown("""
단기 변화율($f'$)을 이용해 다음 단계를 예측하는 **전진법(Marching Method)**과, 
변화의 가속·둔화를 판단하는 **이차도함수($f''$)**의 원리를 직접 데이터를 입력하며 탐구하는 프로그램입니다.
""")

# 2. 책 속 수학적 원리 설명 섹션
with st.expander("📘 탐구 보고서용 수학적 원리 (1차 근사 · 전진법 · 이차도함수)", expanded=True):
    st.markdown(r"""
    #### ① 단기간의 변화를 예측하는 수식 (일차 근사)
    시각 $t$에서의 기온을 $f(t)$라고 할 때, 직전 시간 간격 $\Delta t$ 동안의 변화율을 순간변화율 $f'(t)$로 근사하면 $\Delta t$ 후의 기온은 다음과 같이 예측할 수 있습니다.
    $$f(t + \Delta t) = f(t) + f'(t)\Delta t$$
    *(예: 어제 기온이 13°C, 오늘 기온이 15°C라면 온도 상승폭 $f'(t)=+2^\circ\text{C/일}$이므로 내일 기온은 $15 + 2 \times 1 = 17^\circ\text{C}$로 예측)*

    #### ② 전진법 (Marching Method)
    기울기 $f'(t)$는 시간이 지남에 따라 계속 변하므로, 한 번의 직선 기울기로 먼 미래까지 예측하면 실제 온도와 큰 오차가 생깁니다. 
    따라서 **짧은 간격($\Delta t$)마다 새로운 관측값으로 기울기 $f'(t)$를 매번 갱신**하면서 한 걸음씩 전진하듯 다음 기온을 예측합니다.

    #### ③ 이차도함수 $f''(t)$와 가속화 vs 안정화
    * **일차도함수 $f'(t)$ (기울기):** 기온이 올라가는지($f' > 0$) 내려가는지($f' < 0$) 방향을 알려줍니다.
    * **이차도함수 $f''(t)$ (기울기의 변화율):** 변화 속도가 빨라지는지 둔화되는지를 알려줍니다.
      * $f'(t) > 0$ 이고 **$f''(t) > 0$ (아래로 볼록):** 기온 상승폭이 점점 커지는 **가속화(상승작용)** 상태
      * $f'(t) > 0$ 이고 **$f''(t) < 0$ (위로 볼록):** 기온 상승폭이 점점 줄어드는 **안정화(둔화)** 상태
    """)

st.divider()

# 3. 3가지 탐구 탭 구성
tab1, tab2, tab3 = st.tabs([
    "1️⃣ 단기 예측 & 가속/안정화 진단",
    "2️⃣ 전진법(Marching Method) 시뮬레이션",
    "3️⃣ 직선 예측 vs 전진법 오차 비교"
])

# ==============================================================================
# 탭 1: 책 164~165쪽 & 171쪽 원리 (직전 3개 데이터로 f', f'' 계산 및 다음 단계 예측)
# ==============================================================================
with tab1:
    st.subheader("직전 3개 시점의 기온을 입력하여 다음 시점 예측하기")
    st.caption("시간 간격(Δt)이 일정한 3개의 기온(예: 그제·어제·오늘, 또는 2시간 전·1시간 전·현재)을 입력하세요.")

    col_unit, col_dt = st.columns(2)
    with col_unit:
        unit = st.selectbox("시간 단위 선택", ["일 (Day)", "시간 (Hour)"], index=0)
        unit_short = "일" if "일" in unit else "시간"
    with col_dt:
        dt = st.number_input(f"관측 시간 간격 Δt ({unit_short})", min_value=1, max_value=24, value=1)

    c1, c2, c3 = st.columns(3)
    with c1:
        f_prev2 = st.number_input(f"2단계 전 기온 f(t - 2Δt) (°C)", value=12.0, step=0.5, format="%.1f")
    with c2:
        f_prev1 = st.number_input(f"1단계 전 기온 f(t - Δt) (°C)", value=13.0, step=0.5, format="%.1f")
    with c3:
        f_now = st.number_input(f"현재 기온 f(t) (°C)", value=15.0, step=0.5, format="%.1f")

    # 일차도함수(최근 변화율) 근사: f'(t) ≈ (f(t) - f(t - Δt)) / Δt
    f_prime_prev = (f_prev1 - f_prev2) / dt
    f_prime_now = (f_now - f_prev1) / dt

    # 이차도함수(기울기의 변화율) 근사: f''(t) ≈ (f'(t) - f'(t - Δt)) / Δt
    f_double_prime = (f_prime_now - f_prime_prev) / dt

    # 다음 시점 예측: f(t + Δt) = f(t) + f'(t) * Δt
    f_next_1st = f_now + f_prime_now * dt
    # (심화) 이차도함수(가속도)까지 반영한 2차 테일러 근사 예측: f(t) + f'(t)Δt + 0.5 * f''(t) * (Δt)^2
    f_next_2nd = f_now + f_prime_now * dt + 0.5 * f_double_prime * (dt ** 2)

    st.markdown("---")
    st.subheader("📊 미분 분석 및 예측 결과")

    m1, m2, m3 = st.columns(3)
    m1.metric(
        f"현재 일차도함수 f'(t)",
        f"{f_prime_now:+.2f} °C/{unit_short}",
        f"직전 기울기 대비 {f_prime_now - f_prime_prev:+.2f}"
    )
    m2.metric(
        f"이차도함수 f''(t)",
        f"{f_double_prime:+.2f} °C/{unit_short}²",
        "가속화(양수) / 안정화(음수)"
    )
    m3.metric(
        f"다음({dt}{unit_short} 후) 예측 기온 [1차 근사]",
        f"{f_next_1st:.2f} °C",
        f"2차 근사(가속도 반영) 시: {f_next_2nd:.2f} °C"
    )

    # 책 171쪽 내용 기반 가속화/안정화 상태 자동 해석
    if f_prime_now > 0 and f_double_prime > 0:
        st.warning("🔥 **가속화(상승작용) 국면:** 일차도함수($f'>0$)와 이차도함수($f''>0$)가 모두 양수입니다. 기온 상승 속도가 점점 빨라지고 있어 1차 직선 예측보다 실제 기온이 더 높게 올라갈 가능성이 큽니다.")
    elif f_prime_now > 0 and f_double_prime < 0:
        st.info("🌿 **안정화(둔화) 국면:** 기온은 오르고 있지만($f'>0$), 이차도함수가 음수($f''<0$)입니다. 상승폭이 점점 둔화되어 평형점을 찾아가는 중이므로 1차 직선 예측보다 실제 기온이 낮을 수 있습니다.")
    elif f_prime_now < 0 and f_double_prime < 0:
        st.warning("❄️ **하강 가속 국면:** 일차도함수($f'<0$)와 이차도함수($f''<0$)가 모두 음수입니다. 기온이 떨어지는 속도가 점점 빨라지고 있습니다.")
    elif f_prime_now < 0 and f_double_prime > 0:
        st.info("🌤️ **하강 둔화(반등 준비) 국면:** 기온은 내려가고 있지만($f'<0$), 이차도함수가 양수($f''>0$)이므로 하락세가 진정되고 있습니다.")
    else:
        st.success("📏 **등속 변화 국면:** 이차도함수 $f''(t) = 0$ 으로, 일정한 비율로 직선처럼 변하고 있습니다.")

    # 그래프 시각화
    labels = [f"t - 2Δt", f"t - Δt", "현재 (t)", f"예측 (t + Δt)"]
    df_tab1 = pd.DataFrame({
        "시점": labels,
        "관측 기온 f(t)": [f_prev2, f_prev1, f_now, None],
        "1차 근사 예측 (f + f'Δt)": [None, None, f_now, f_next_1st],
        "2차 근사 예측 (f'' 반영)": [None, None, f_now, f_next_2nd]
    }).set_index("시점")
    st.line_chart(df_tab1, color=["#1f77b4", "#ff7f0e", "#2ca02c"])


# ==============================================================================
# 탭 2: 책 166~167쪽 원리 (전진법 Marching Method 표 직접 입력 및 실행)
# ==============================================================================
with tab2:
    st.subheader("전진법(Marching Method)으로 한 걸음씩 미래 예측하기")
    st.markdown("""
    책 166쪽의 그래프처럼 **매 단계($\Delta t$)마다 새로운 기온 데이터를 반영해 기울기 $f'(t)$를 갱신**하면서 다음 단계의 기온을 예측합니다.
    아래 표의 **'관측 기온(°C)'** 칸을 더블클릭해 원하는 숫자로 직접 수정해 보세요!
    """)

    default_marching = pd.DataFrame({
        "시점(t)": ["1일차", "2일차", "3일차", "4일차", "5일차", "6일차", "7일차", "8일차"],
        "관측 기온(°C)": [13.0, 15.0, 17.5, 20.5, 22.0, 22.5, 22.2, 21.0]
    })

    edited_df = st.data_editor(default_marching, num_rows="dynamic", use_container_width=True)

    if len(edited_df) >= 3:
        df_m = edited_df.copy()
        df_m["관측 기온(°C)"] = pd.to_numeric(df_m["관측 기온(°C)"], errors="coerce").interpolate().bfill().ffill()

        # 전진법 계산 (Δt = 1 단계 기준)
        # f'(t) = f(t) - f(t-1)
        df_m["일차도함수 f'(t)"] = df_m["관측 기온(°C)"].diff(1)
        # f''(t) = f'(t) - f'(t-1)
        df_m["이차도함수 f''(t)"] = df_m["일차도함수 f'(t)"].diff(1)

        # 전진법 예측값: t시점에서 계산한 f(t) + f'(t)*1 을 t+1시점에 배치
        df_m["전진법 예측 기온(°C)"] = (df_m["관측 기온(°C)"] + df_m["일차도함수 f'(t)"]).shift(1)
        df_m["예측 오차(|관측-예측|)"] = (df_m["관측 기온(°C)"] - df_m["전진법 예측 기온(°C)"]).abs()

        # 다음 미지의 미래 1단계 예측
        last_t = df_m["관측 기온(°C)"].iloc[-1]
        last_fp = df_m["일차도함수 f'(t)"].iloc[-1]
        next_marching_pred = last_t + last_fp
        mae_marching = df_m["예측 오차(|관측-예측|)"].mean()

        c_m1, c_m2 = st.columns(2)
        c_m1.metric("전진법 평균 절대 오차 (MAE)", f"{mae_marching:.2f} °C")
        c_m2.metric("마지막 데이터 다음 단계 예측 기온", f"{next_marching_pred:.2f} °C", f"갱신된 기울기 f' = {last_fp:+.2f}")

        # 그래프 출력
        st.line_chart(
            df_m.set_index("시점(t)")[["관측 기온(°C)", "전진법 예측 기온(°C)"]],
            color=["#1f77b4", "#ff7f0e"]
        )

        # 결과 표 출력
        st.dataframe(
            df_m.style.format({
                "관측 기온(°C)": "{:.1f}",
                "일차도함수 f'(t)": "{:+.2f}",
                "이차도함수 f''(t)": "{:+.2f}",
                "전진법 예측 기온(°C)": "{:.2f}",
                "예측 오차(|관측-예측|)": "{:.2f}"
            }, na_rep="-"),
            use_container_width=True
        )
    else:
        st.warning("최소 3개 이상의 시점 데이터를 입력해 주세요.")


# ==============================================================================
# 탭 3: 책 165~166쪽 핵심 비교 (단순 직선 연장 vs 매번 기울기를 갱신하는 전진법)
# ==============================================================================
with tab3:
    st.subheader("왜 한 번에 먼 미래를 예측하지 않고 '전진법'을 쓸까?")
    st.markdown("""
    책 165~166쪽의 설명처럼 **초기 기울기($f'(t_0)$) 하나로 끝까지 직선 예측한 경우(초록선)**와, 
    **매 단계 기울기를 갱신하는 전진법(주황선)**의 차이를 실제 곡선 데이터(파란선)와 비교해 봅니다.
    """)

    if len(edited_df) >= 3:
        df_comp = df_m[["시점(t)", "관측 기온(°C)", "전진법 예측 기온(°C)"]].copy()

        # 초기 두 지점의 기울기 f'(0) 하나만 가지고 끝까지 직선으로 예측한 경우: f(t_0) + f'(t_0) * n
        t0_temp = df_comp["관측 기온(°C)"].iloc[1]
        initial_slope = df_comp["관측 기온(°C)"].iloc[1] - df_comp["관측 기온(°C)"].iloc[0]

        linear_preds = [None]
        for idx in range(1, len(df_comp)):
            steps = idx - 1
            linear_preds.append(t0_temp + initial_slope * steps)

        df_comp["초기 직선 고정 예측(°C)"] = linear_preds

        mae_linear = (df_comp["관측 기온(°C)"] - df_comp["초기 직선 고정 예측(°C)"]).abs().iloc[2:].mean()

        comp_c1, comp_c2 = st.columns(2)
        comp_c1.metric("초기 기울기 고정 직선 예측 오차 (MAE)", f"{mae_linear:.2f} °C", "시간이 갈수록 오차 급증", delta_color="inverse")
        comp_c2.metric("매 단계 기울기 갱신 전진법 오차 (MAE)", f"{mae_marching:.2f} °C", f"오차 {mae_linear - mae_marching:+.2f} °C 감소")

        st.line_chart(
            df_comp.set_index("시점(t)")[["관측 기온(°C)", "전진법 예측 기온(°C)", "초기 직선 고정 예측(°C)"]],
            color=["#1f77b4", "#ff7f0e", "#2ca02c"]
        )
