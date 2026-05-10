import streamlit as st
import pandas as pd
import plotly.express as px
import json
import os
from datetime import date

# -----------------------------------
# 1. 사전 정의된 서비스 데이터 및 파일 설정
# -----------------------------------
service_data = {
    "넷플릭스": {"가격": 17000, "카테고리": "OTT"},
    "디즈니 플러스": {"가격": 9900, "카테고리": "OTT"},
    "티빙": {"가격": 9500, "카테고리": "OTT"},
    "왓챠": {"가격": 7900, "카테고리": "OTT"},
    "쿠팡플레이": {"가격": 7890, "카테고리": "OTT"},
    "유튜브 프리미엄": {"가격": 14900, "카테고리": "OTT"},
    "스포티파이": {"가격": 10900, "카테고리": "음악"},
    "애플뮤직": {"가격": 8900, "카테고리": "음악"},
    "멜론": {"가격": 10900, "카테고리": "음악"}
}

DATA_FILE = "subscriptions.json"

# -----------------------------------
# 2. 핵심 함수 (알고리즘 및 저장 로직)
# -----------------------------------
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    return []

def save_data(subscriptions):
    with open(DATA_FILE, "w", encoding="utf-8") as file:
        json.dump(subscriptions, file, ensure_ascii=False, indent=4)

def calculate_cost_per_hour(price, usage_time):
    if usage_time > 0:
        return price / usage_time
    else:
        return price

def get_cost_grade(cost_per_hour):
    if cost_per_hour <= 2000:
        return "좋음", "🟢 초록색"
    elif cost_per_hour < 5000:  # 5000원 미만은 보통
        return "보통", "🟡 노란색"
    else:                       # 5000원 이상은 나쁨
        return "나쁨", "🔴 빨간색"

# -----------------------------------
# 3. 화면 기본 설정 및 상태 초기화
# -----------------------------------
st.set_page_config(page_title="구독 최적화 시스템", page_icon="💸", layout="wide")
st.title("💸 내 지출을 지켜줘! 구독 관리 대시보드")

if 'subscriptions' not in st.session_state:
    st.session_state.subscriptions = load_data()

# ==========================================
# 4. 좌측 사이드바: 입력부 (Input Form)
# ==========================================
st.sidebar.header("📝 새로운 구독 추가")

selected_service = st.sidebar.selectbox(
    "서비스 선택", 
    list(service_data.keys()) + ["기타(직접 입력)"]
)

if selected_service == "기타(직접 입력)":
    name = st.sidebar.text_input("서비스명을 직접 적어주세요")
    default_price = 0  
    default_category = ""
else:
    name = selected_service
    default_price = service_data[name]["가격"]
    default_category = service_data[name]["카테고리"]
    
price = st.sidebar.number_input("월 결제 금액(원)", min_value=0, step=100, value=default_price)
category = st.sidebar.text_input("카테고리", value=default_category)
day = st.sidebar.number_input("매월 결제일", min_value=1, max_value=31, step=1)
usage_time = st.sidebar.number_input("한 달 사용시간(시간)", min_value=0.0, step=1.0, value=10.0)

if st.sidebar.button("내 목록에 추가하기"):
    if name and price > 0:
        cost_per_hour = calculate_cost_per_hour(price, usage_time)
        grade, color = get_cost_grade(cost_per_hour)
        
        st.session_state.subscriptions.append({
            "이름": name, 
            "가격": price, 
            "결제일": day,
            "카테고리": category, 
            "사용시간": usage_time,
            "시간당비용": cost_per_hour,
            "등급": grade,
            "색상": color
        })
        save_data(st.session_state.subscriptions)
        st.sidebar.success(f"'{name}' 추가 완료!")
    else:
        st.sidebar.error("서비스명과 가격을 정확히 입력해주세요.")

if st.sidebar.button("전체 데이터 초기화"):
    st.session_state.subscriptions = []
    save_data([])
    st.sidebar.warning("데이터가 초기화되었습니다.")

# ==========================================
# 5. 우측 메인 화면: 출력부 (Report & Visualization)
# ==========================================
if not st.session_state.subscriptions:
    st.info("👈 왼쪽 메뉴에서 구독 중인 서비스를 추가하여 대시보드를 활성화하세요.")
else:
    df = pd.DataFrame(st.session_state.subscriptions)
    
    total_monthly = df['가격'].sum()
    total_yearly = total_monthly * 12
    
    col1, col2 = st.columns(2)
    col1.metric("월간 총 구독료", f"{total_monthly:,.0f} 원")
    col2.metric("연간 예상 구독료", f"{total_yearly:,.0f} 원")
    st.divider()

    st.subheader("📊 서비스별 가성비 (시간당 비용) 분석")
    st.markdown("막대가 높을수록 **시간당 비용(가성비 나쁨)**이 높습니다.")
    
    color_map = {"좋음": "#2E7D32", "보통": "#FBC02D", "나쁨": "#C62828"}
    fig = px.bar(
        df, 
        x='이름', 
        y='시간당비용', 
        color='등급',
        color_discrete_map=color_map,
        text=df['시간당비용'].apply(lambda x: f"{x:,.0f}원"),
        labels={'이름': '서비스명', '시간당비용': '시간당 비용(원/시간)'}
    )
    fig.update_traces(textposition='outside')
    fig.update_layout(height=400, margin=dict(t=20, b=20))
    st.plotly_chart(fig, use_container_width=True)

    tab1, tab2, tab3 = st.tabs(["📋 전체 리포트", "✂️ 구독 다이어트 제안", "📅 결제 통합 캘린더"])

    with tab1:
        st.markdown("#### 등록된 구독 리스트")
        display_df = df[['이름', '카테고리', '가격', '결제일', '사용시간', '시간당비용', '등급', '색상']].copy()
        display_df['시간당비용'] = display_df['시간당비용'].apply(lambda x: f"{x:,.0f}원")
        st.dataframe(display_df, use_container_width=True)

    with tab2:
        st.subheader("💡 경제적 인사이트 강화")
        
        # 1. 해지 권고 (기준: 3시간 이하 or 5000원 이상)
        st.markdown("#### 1. 사용량 및 가성비 기반 해지 권고")
        cancel_found = False
        
        for _, row in df.iterrows():
            # 조건 1: 사용시간 3시간 이하
            if row['사용시간'] <= 3:
                yearly_saving = row['가격'] * 12
                st.warning(f"📉 **{row['이름']}**: 한 달 사용 시간이 {row['사용시간']}시간 이하로 매우 적습니다. "
                           f"해지를 통해 **연간 {yearly_saving:,.0f}원**을 절약해 보세요!")
                cancel_found = True
            
            # 조건 2: 시간당 비용 5000원 이상
            elif row['시간당비용'] >= 5000:
                yearly_saving = row['가격'] * 12
                st.error(f"💸 **{row['이름']}**: 시간당 비용이 {row['시간당비용']:,.0f}원으로 "
                         f"가성비 기준치(5,000원)를 초과했습니다. 해지 시 **연간 {yearly_saving:,.0f}원**을 아낄 수 있습니다!")
                cancel_found = True

        if not cancel_found:
            st.success("현재 기준(사용시간 3시간 이하 또는 시간당 비용 5,000원 이상)에 해당하는 해지 권고 서비스가 없습니다. 알뜰하게 잘 사용 중이시네요!")

        st.markdown("---")

        # 2. 카테고리 중복 분석
        st.markdown("#### 2. 중복 카테고리 기반 절약 제안")
        category_groups = df.groupby('카테고리')
        diet_found = False
        
        for category, group in category_groups:
            if len(group) >= 2:
                diet_found = True
                best_service = group.loc[group['시간당비용'].idxmin()]
                other_services = group[group['이름'] != best_service['이름']]
                
                savings_yearly = other_services['가격'].sum() * 12
                target_names = ", ".join(other_services['이름'].tolist())
                
                st.info(
                    f"🚨 **[{category}] 카테고리 중복!**\n\n"
                    f"현재 가성비가 가장 좋은 것은 **{best_service['이름']}**입니다.\n\n"
                    f"**{target_names}**을(를) 해지하고 **{best_service['이름']}**만 유지할 경우, "
                    f"**연간 {savings_yearly:,.0f}원**을 절약할 수 있습니다!"
                )
            
        if not diet_found:
            st.success("중복으로 구독 중인 카테고리가 없습니다.")

    with tab3:
        st.markdown("#### 📅 이번 달 결제 타임라인")
        sorted_df = df.sort_values(by='결제일')
        
        for _, row in sorted_df.iterrows():
            with st.container():
                col_date, col_desc = st.columns([1, 4])
                with col_date:
                    st.markdown(f"### {row['결제일']}일")
                with col_desc:
                    st.markdown(f"**{row['이름']}** 결제 예정")
                    st.caption(f"금액: {row['가격']:,}원 | 카테고리: {row['카테고리']}")
                st.divider()
