import streamlit as st
import pandas as pd

# 1. 웹 페이지 기본 설정
st.set_page_config(page_title="미적분Ⅰ 탐구: 직접 입력 기온 예측기", layout="wide")

st.title("🌡️ 미적분Ⅰ 탐구: 내가 입력한 데이터로 기온 예측하기")
st.markdown("""
CSV 파일 없이 **원하는 기온 데이터를 직접 입력**하여, 미분의 원리(평균변화율과 접선의 기울기 근사)로 
**미래의 기온을 예측**해 보는 탐구 프로그램입니다.
""")

# 2. 수학적 원리 설명 섹션
with st.expander("📘 탐구 보고서용 수학적 원리 보기 (클릭해서 열기)", expanded=True):
    st.markdown(r"""
    #### ① 평균변화율을 이용한 순간변화율(미분계수) 근사
    시각 $t$에서의 기온을 $T(t)$라고 할 때, 최근 3시간 동안의 **평균변화율($r$)**은 다음과 같습니다.
    $$r = \frac{\Delta T}{\Delta t} = \frac{T(t) - T(t-3)}{3}$$
    우리는 이 평균변화율 $r$을 현재 시각 $t$에서의 **순간변화율(접선의 기울기) $T'(t)$의 근삿값**으로 사용합니다.

    #### ② 일차근사(선형근사)를 이용한 $h$시간 뒤 예측 기온
    기온이 짧은 시간 $h$ 동안 현재의 변화율 $r$을 유지하며 변한다고 가정하면, $h$시간 뒤의 예측 기온 $\hat{T}(t+h)$는 **접선의 방정식**을 통해 다음과 같이 계산됩니다.
    $$\hat{T}(t+h) = T(t) + r \cdot h$$
    """)

st.divider()

# 3. 입력 방식 선택 탭
tab1, tab2 = st.tabs(["🔢 1. 간편 모드 (4개 기온 직접 입력)", "📊 2. 표 입력 모드 (여러 시간대 직접 작성)"])

# ==========================================
# 탭 1: 4개의 기온 숫자만 넣어서 바로 예측하기
# ==========================================
with tab1:
    st.subheader("최근 기온 4개를 직접 입력해 보세요")
    st.caption("예시: 오늘 아침 6시~9시의 기온을 입력하면 10시(또는 h시간 뒤) 기온을 예측합니다.")

    col_in1, col_in2, col_in3, col_in4 = st.columns(4)
    with col_in1:
        t_minus_3 = st.number_input("3시간 전 기온 T(t-3) (°C)", value=10.0, step=0.5, format="%.1f")
    with col_in2:
        t_minus_2 = st.number_input("2시간 전 기온 T(t-2) (°C)", value=11.2, step=0.5, format="%.1f")
    with col_in3:
        t_minus_1 = st.number_input("1시간 전 기온 T(t-1) (°C)", value=12.5, step=0.5, format="%.1f")
    with col_in4:
        t_now = st.number_input("현재 기온 T(t) (°C)", value=14.0, step=0.5, format="%.1f")

    h_hours = st.slider("몇 시간 뒤(h)의 기온을 예측할까요?", min_value=1, max_value=6, value=1)

    # 미분 원리 계산
    r = (t_now - t_minus_3) / 3.0
    t_pred = t_now + r * h_hours

    st.markdown("---")
    st.subheader("🎯 계산 및 예측 결과")

    res_col1, res_col2, res_col3 = st.columns(3)
    res_col1.metric("최근 3시간 평균변화율 (r)", f"{r:+.2f} °C/시간", help="(현재 기온 - 3시간 전 기온) ÷ 3")
    res_col2.metric(f"{h_hours}시간 뒤 예측 기온", f"{t_pred:.2f} °C", f"{r * h_hours:+.2f} °C 변화 예상")
    
    # 실제 기온을 입력해 오차까지 바로 확인하는 기능
    with res_col3:
        actual_future = st.number_input(f"(선택) 실제 관측된 {h_hours}시간 뒤 기온 (°C)", value=t_pred, step=0.1, format="%.2f")
        error_val = abs(actual_future - t_pred)
        st.write(f"👉 **예측 오차(|실제 - 예측|):** `{error_val:.2f} °C`")

    # 그래프 시각화 (과거 3시간 ~ 현재 ~ 미래 예측)
    st.markdown("**📈 기온 변화 추이 및 접선 방향 예측 그래프**")
    time_labels = ["3시간 전 (t-3)", "2시간 전 (t-2)", "1시간 전 (t-1)", "현재 (t)", f"{h_hours}시간 뒤 예측 (t+{h_hours})"]
    
    chart_df = pd.DataFrame({
        "시점": time_labels,
        "실제 입력 기온 (°C)": [t_minus_3, t_minus_2, t_minus_1, t_now, None],
        "접선 기반 예측 기온 (°C)": [None, None, None, t_now, t_pred]
    }).set_index("시점")

    st.line_chart(chart_df, color=["#1f77b4", "#ff7f0e"])


# ==========================================
# 탭 2: 표에 여러 시간대의 기온을 직접 적어 넣기
# ==========================================
with tab2:
    st.subheader("표의 숫자를 직접 클릭해서 수정하거나 행을 추가해 보세요")
    st.caption("아래 표의 '기온(°C)' 칸을 더블클릭하면 원하는 숫자로 바꿀 수 있습니다. 맨 아래 '+'를 눌러 시간을 더 추가할 수도 있습니다.")

    # 기본 샘플 데이터 제공 (사용자가 바로 수정 가능)
    default_data = pd.DataFrame({
        "시각": ["06:00", "07:00", "08:00", "09:00", "10:00", "11:00", "12:00", "13:00", "14:00", "15:00"],
        "기온(°C)": [8.0, 8.5, 9.8, 11.5, 13.4, 15.2, 16.8, 17.5, 17.3, 16.5]
    })

    # 사용자가 직접 편집 가능한 데이터 에디터
    edited_df = st.data_editor(
        default_data,
        num_rows="dynamic",
        use_container_width=True
    )

    if len(edited_df) >= 4:
        df_calc = edited_df.copy()
        df_calc['기온(°C)'] = pd.to_numeric(df_calc['기온(°C)'], errors='coerce')
        df_calc['기온(°C)'] = df_calc['기온(°C)'].interpolate(method='linear').bfill().ffill()

        # 변화율 및 1시간 뒤 예측 기온 계산
        df_calc['최근3시간_평균변화율_r'] = (df_calc['기온(°C)'] - df_calc['기온(°C)'].shift(3)) / 3.0
        df_calc['예측_기온(°C)'] = (df_calc['기온(°C)'] + df_calc['최근3시간_평균변화율_r'] * 1).shift(1)
        df_calc['절대오차(|오차|)'] = (df_calc['기온(°C)'] - df_calc['예측_기온(°C)']).abs()

        # 마지막 시각 기준 다음 1시간 미래 예측
        last_temp = df_calc['기온(°C)'].iloc[-1]
        last_r = df_calc['최근3시간_평균변화율_r'].iloc[-1]
        next_pred = last_temp + last_r
        mae = df_calc['절대오차(|오차|)'].mean()

        st.markdown("---")
        c1, c2 = st.columns(2)
        c1.metric("입력한 구간의 평균 절대 오차 (MAE)", f"{mae:.2f} °C")
        c2.metric("마지막 시각 이후 다음 1시간 예측 기온", f"{next_pred:.2f} °C", f"변화율 r = {last_r:+.2f} °C/h")

        # 그래프 출력
        st.markdown("**📈 입력한 기온 vs 미분 예측 기온 비교 그래프**")
        plot_df = df_calc.set_index("시각")[['기온(°C)', '예측_기온(°C)']]
        st.line_chart(plot_df, color=["#1f77b4", "#ff7f0e"])

        # 계산 결과 표 출력
        st.markdown("**📋 시간별 변화율 및 오차 계산 결과**")
        st.dataframe(
            df_calc.style.format({
                '기온(°C)': '{:.1f}',
                '최근3시간_평균변화율_r': '{:+.2f}',
                '예측_기온(°C)': '{:.2f}',
                '절대오차(|오차|)': '{:.2f}'
            }, na_rep="-"),
            use_container_width=True
        )
    else:
        st.warning("⚠️ 3시간 평균변화율을 계산하려면 최소 4개 이상의 시간 데이터가 필요합니다.")
