import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import io

# 한글 폰트 깨짐 방지 설정 (Windows/Mac 자동 대응)
import platform
if platform.system() == 'Windows':
    plt.rc('font', family='Malgun Gothic')
elif platform.system() == 'Darwin': # Mac
    plt.rc('font', family='AppleGothic')
plt.rcParams['axes.unicode_minus'] = False # 마이너스 기호 깨짐 방지

# 1. 웹 페이지 기본 설정
st.set_page_config(page_title="미적분Ⅰ 탐구: 기온 변화율 예측기", layout="wide")

st.title("🌡️ 미적분Ⅰ 탐구: 기온 변화율을 이용한 단기 기온 예측")
st.markdown("""
기상청에서 다운로드한 **시간별 기온 CSV 자료**를 바탕으로, 미분(평균변화율과 순간변화율의 근사)의 원리를 이용해 
**1시간 뒤의 기온을 예측**하고 실제 관측값과 비교하는 탐구 프로그램입니다.
""")

# 2. 수학적 원리 설명 섹션 (요구사항 8번)
with st.expander("📘 탐구 보고서용 수학적 원리 보기 (클릭해서 열기)", expanded=True):
    st.markdown(r"""
    #### ① 평균변화율과 미분계수(순간변화율)의 관계
    함수 $T(t)$를 시각 $t$에서의 기온이라고 할 때, $t-3$시부터 $t$시까지 3시간 동안의 **평균변화율($r$)**은 다음과 같습니다.
    $$r = \frac{\Delta T}{\Delta t} = \frac{T(t) - T(t-3)}{3}$$
    기상 데이터는 1시간 단위로 측정되므로 $\Delta t \to 0$인 극한(미분계수 $T'(t)$)을 직접 구할 수 없습니다. 
    따라서 **최근 3시간의 평균변화율 $r$을 현재 시각 $t$에서의 순간변화율(접선의 기울기) $T'(t)$의 근삿값**으로 사용합니다.

    #### ② 일차근사(선형근사)를 이용한 다음 $h$시간 뒤 기온 예측
    기온 변화가 짧은 시간($h=1$) 동안 일정한 기울기 $r$을 유지하며 변한다고 가정하면, $t+h$시간 뒤의 예측 기온 $\hat{T}(t+h)$는 **접선의 방정식**을 이용해 다음과 같이 예측할 수 있습니다.
    $$\hat{T}(t+h) = T(t) + r \cdot h$$
    우리 프로그램에서는 1시간 뒤($h=1$)를 예측하므로 $\hat{T}(t+1) = T(t) + r$ 이 됩니다.
    """)

st.divider()

# 3. 기상청 CSV 파일 읽기 도우미 함수 (인코딩 및 헤더 자동 처리)
def load_kma_csv(uploaded_file):
    raw_bytes = uploaded_file.getvalue()
    # 기상청 파일은 주로 cp949(euc-kr) 또는 utf-8 인코딩을 사용함
    for enc in ['cp949', 'utf-8', 'euc-kr']:
        try:
            text = raw_bytes.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        st.error("파일 인코딩을 읽을 수 없습니다. UTF-8 또는 CP949 형식의 CSV 파일을 올려주세요.")
        return None

    # 기상청 CSV 상단의 불필요한 설명 줄 건너뛰기 ('일시'와 '기온'이 포함된 줄 찾기)
    lines = text.splitlines()
    header_idx = 0
    for i, line in enumerate(lines):
        if ('일시' in line or '시간' in line) and '기온' in line:
            header_idx = i
            break

    df = pd.read_csv(io.StringIO("\n".join(lines[header_idx:])))
    return df

# 4. CSV 파일 업로드 (요구사항 1번)
uploaded_file = st.file_uploader("📂 기상청 시간별 기온 데이터(CSV)를 업로드하세요", type=["csv"])

if uploaded_file is not None:
    df_raw = load_kma_csv(uploaded_file)

    if df_raw is not None:
        # 5. 시간과 기온 데이터 자동 인식 (요구사항 2번)
        time_col = next((col for col in df_raw.columns if '일시' in col or '시간' in col or 'date' in col.lower()), None)
        temp_col = next((col for col in df_raw.columns if '기온' in col or 'temp' in col.lower()), None)

        if time_col is None or temp_col is None:
            st.error("CSV 파일에서 '일시(시간)' 또는 '기온' 열을 자동으로 찾지 못했습니다. 열 이름을 확인해 주세요.")
        else:
            # 필요한 열만 추출하여 깔끔한 데이터프레임 생성
            df = df_raw[[time_col, temp_col]].copy()
            df.columns = ['시간', '실제_기온']

            # 데이터 타입 변환 및 결측값 처리 (구현 조건: 결측값 처리)
            df['시간'] = pd.to_datetime(df['시간'], errors='coerce')
            df['실제_기온'] = pd.to_numeric(df['실제_기온'], errors='coerce')
            df = df.dropna(subset=['시간']).sort_values('시간').reset_index(drop=True)

            missing_count = df['실제_기온'].isna().sum()
            if missing_count > 0:
                st.warning(f"⚠️ 기온 데이터에 결측값(빈칸)이 {missing_count}개 발견되어, 앞뒤 시간의 기온을 이용한 선형 보간법으로 채웠습니다.")
                df['실제_기온'] = df['실제_기온'].interpolate(method='linear').bfill().ffill()

            # 6. 미분 원리를 이용한 변화율 및 예측값 계산 (요구사항 4, 5, 7번)
            # 1시간 전 대비 순간 변화율 근사: T(t) - T(t-1)
            df['1시간_변화율(°C/h)'] = df['실제_기온'].diff(1)

            # 최근 3시간 평균 변화율: r = (T(t) - T(t-3)) / 3
            df['최근3시간_평균변화율_r'] = (df['실제_기온'] - df['실제_기온'].shift(3)) / 3.0

            # 다음 1시간(h=1) 예측 기온: T_pred(t+1) = T(t) + r * 1
            # 주의: t시점에서 계산한 예측값은 't+1시점'의 기온이므로 한 칸 아래(.shift(1))로 내려야 실제 관측값과 같은 행에서 비교 가능!
            df['예측_기온'] = (df['실제_기온'] + df['최근3시간_평균변화율_r'] * 1).shift(1)

            # 예측 오차 계산: |실제 기온 - 예측 기온|
            df['오차(실제-예측)'] = df['실제_기온'] - df['예측_기온']
            df['절대오차(|오차|)'] = df['오차(실제-예측)'].abs()

            # 7. 핵심 요약 지표 출력
            st.subheader("📊 분석 및 예측 결과 요약")
            mae = df['절대오차(|오차|)'].mean()  # 평균 절대 오차(MAE)
            max_err = df['절대오차(|오차|)'].max()

            # 가장 마지막 데이터 기준 다음 1시간 미래 예측값 계산
            last_time = df['시간'].iloc[-1]
            last_temp = df['실제_기온'].iloc[-1]
            last_r = df['최근3시간_평균변화율_r'].iloc[-1]
            next_time = last_time + pd.Timedelta(hours=1)
            next_pred_temp = last_temp + last_r * 1

            col1, col2, col3 = st.columns(3)
            col1.metric("전체 기간 평균 절대 오차 (MAE)", f"{mae:.2f} °C", help="예측값이 실제 기온과 평균적으로 얼마나 차이 나는지 나타냅니다.")
            col2.metric("최대 예측 오차", f"{max_err:.2f} °C")
            col3.metric(f"다음 시간({next_time.strftime('%H:%M')}) 예측 기온", f"{next_pred_temp:.2f} °C", f"변화율 r = {last_r:+.2f} °C/h")

            # 8. 그래프 시각화 (요구사항 3, 6번)
            st.subheader("📈 실제 관측 기온 vs 미분 예측 기온 비교 그래프")
            
            # 데이터가 너무 많으면 그래프가 겹치므로 슬라이더로 최근 N시간 조절 가능하게 구성
            max_rows = len(df)
            view_hours = st.slider("그래프에 표시할 최근 데이터 개수(시간) 선택", min_value=12, max_value=max_rows, value=min(48, max_rows))
            df_plot = df.tail(view_hours)

            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), sharex=True, gridspec_kw={'height_ratios': [2, 1]})

            # 상단 그래프: 실제 기온 vs 예측 기온 (색상과 선 스타일을 명확히 구분)
            ax1.plot(df_plot['시간'], df_plot['실제_기온'], label='실제 관측 기온 (°C)', color='#1f77b4', marker='o', linewidth=2)
            ax1.plot(df_plot['시간'], df_plot['예측_기온'], label='미분 예측 기온 (°C)', color='#ff7f0e', linestyle='--', marker='x', linewidth=2)
            ax1.set_ylabel("기온 (°C)", fontsize=11)
            ax1.set_title("시간에 따른 실제 기온과 예측 기온 비교", fontsize=13, fontweight='bold')
            ax1.legend(loc='upper left', fontsize=10)
            ax1.grid(True, linestyle=':', alpha=0.6)

            # 하단 그래프: 시간별 기온 변화율(도함수 근삿값)
            ax2.bar(df_plot['시간'], df_plot['최근3시간_평균변화율_r'], width=0.03, color='#2ca02c', alpha=0.7, label='최근 3시간 평균변화율 r (°C/h)')
            ax2.axhline(0, color='black', linewidth=1)
            ax2.set_ylabel("변화율 (°C/h)", fontsize=11)
            ax2.set_xlabel("관측 시각", fontsize=11)
            ax2.legend(loc='upper left', fontsize=10)
            ax2.grid(True, linestyle=':', alpha=0.6)

            plt.xticks(rotation=30)
            plt.tight_layout()
            st.pyplot(fig)

            # 9. 상세 데이터 표 출력 (실제값과 예측값 명확히 구분)
            st.subheader("📋 시간별 계산 및 오차 상세 데이터")
            st.caption("※ 처음 3시간은 '3시간 전 기온'이 없으므로 예측값이 비어(NaN) 있습니다.")
            
            # 소수점 둘째 자리까지 깔끔하게 표시
            display_df = df.copy()
            display_df['시간'] = display_df['시간'].dt.strftime('%Y-%m-%d %H:%M')
            st.dataframe(
                display_df.style.format({
                    '실제_기온': '{:.1f} °C',
                    '1시간_변화율(°C/h)': '{:+.2f}',
                    '최근3시간_평균변화율_r': '{:+.2f}',
                    '예측_기온': '{:.2f} °C',
                    '오차(실제-예측)': '{:+.2f} °C',
                    '절대오차(|오차|)': '{:.2f} °C'
                }, na_rep="-"),
                use_container_width=True
            )
