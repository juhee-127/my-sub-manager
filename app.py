import streamlit as st
import pandas as pd
from datetime import date
import json
import os

# --- 기존 데이터 및 로직 ---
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

def save_data(subscriptions):
    with open(DATA_FILE, "w", encoding="utf-8") as file:
        json.dump(subscriptions, file, ensure_ascii=False, indent=4)

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    return []

def calculate_cost_per_hour(price, usage_time):
    if usage_time > 0:
        return price / usage_time
    else:
        return price

def get_cost_grade(cost_per_hour):
    if cost_per_hour <= 2000:
        return "좋음", "🟢"
    elif cost_per_hour <= 5000:
        return "보통", "🟡"
    else:
        return "나쁨", "🔴"

# --- 스트림릿 화면 구성 ---
st.set_page_config(page_title="구독 통합 관리", page_icon="💸", layout="wide")
st.title("💸 개인용 구독 서비스 통합 관리 시스템")

# 데이터 불러오기 (세션 상태에 저장)
if 'subs' not in st.session_state:
    st.session_state.subs = load_data()

# -----------------------------------
# 사이드바: 구독 서비스 입력 (input 대체)
# -----------------------------------
st.sidebar.header("새 구독 추가하기")

# 서비스 선택 (사전 데이터 활용)
choice = st.sidebar.selectbox("서비스 선택", ["(직접 입력)"] + list(service_data.keys()))

if choice == "(직접 입력)":
    name = st.sidebar.text_input("서비스 이름")
    price = st.sidebar.number_input("가격(원)", min_value=0, step=100)
    category = st.sidebar.text_input("카테고리 (예: OTT, 음악)")
else:
    name = choice
    price = service_data[choice]["가격"]
    category = service_data[choice]["카테고리"]
    st.sidebar.info(f"선택한 서비스: {price:,}원 / {category}")

month = st.sidebar.number_input("결제월(1~12)", min_value=1, max_value=12, value=date.today().month)
day = st.sidebar.number_input("결제일(1~31)", min_value=1, max_value=31, value=1)
usage_time = st.sidebar.number_input("월별 예상 사용 시간(시간)", min_value=0.0, step=1.0, value=10.0)

if st.sidebar.button("구독 추가"):
    if name and price > 0:
        cost_per_hour = calculate_cost_per_hour(price, usage_time)
        grade, color = get_cost_grade(cost_per_hour)
        
        new_sub = {
            "이름": name, "가격": price, "결제월": month, "결제일": day,
            "카테고리": category, "사용시간": usage_time, 
            "시간당비용": cost_per_hour, "등급": grade, "색상": color
        }
        st.session_state.subs.append(new_sub)
        save_data(st.session_state.subs)
        st.sidebar.success(f"{name} 추가 완료!")
    else:
        st.sidebar.error("이름과 가격을 입력해주세요.")

if st.sidebar.button("모든 데이터 초기화"):
    st.session_state.subs = []
    save_data([])
    st.sidebar.warning("데이터가 초기화되었습니다.")

# -----------------------------------
# 메인 화면: 탭으로 나누어 분석 결과 보여주기 (print 대체)
# -----------------------------------
if not st.session_state.subs:
    st.info("👈 왼쪽에서 구독 중인 서비스를 추가해주세요!")
else:
    # 결제 예정 알림 (화면 상단에 항상 표시)
    today_day = date.today().day
    alerts = []
    for s in st.session_state.subs:
        days_left = s["결제일"] - today_day
        if 0 <= days_left <= 3:
            alerts.append(f"**{s['이름']}** 결제가 {days_left}일 남았습니다.")
    
    if alerts:
        st.error("🚨 **결제 예정 알림**\n\n" + "\n\n".join(alerts))

    # 화면을 3개의 탭으로 나눔
    tab1, tab2, tab3 = st.tabs(["📊 통합 대시보드", "✂️ 구독 다이어트 제안", "📅 결제 달력"])

    with tab1:
        st.subheader("💰 월간 소비 분석")
        total_price = sum(s["가격"] for s in st.session_state.subs)
        col1, col2 = st.columns(2)
        col1.metric("월 총 구독료", f"{total_price:,.0f} 원")
        col2.metric("연간 예상 구독료", f"{total_price * 12:,.0f} 원")
        
        st.subheader("📋 구독 서비스 목록")
        # 보기 예쁘게 데이터프레임으로 변환
        df = pd.DataFrame(st.session_state.subs)
        df_display = df[["이름", "카테고리", "가격", "결제일", "사용시간", "시간당비용", "등급", "색상"]]
        st.dataframe(df_display, use_container_width=True)

    with tab2:
        st.subheader("✂️ 구독 다이어트 제안")
        
        # 1. 해지 권고 (사용시간, 가성비)
        st.markdown("#### 1. 가성비 및 사용량 기반 권고")
        cancel_found = False
        for s in st.session_state.subs:
            if s["사용시간"] <= 3:
                st.warning(f"📉 **{s['이름']}**: 한 달에 3시간 이하로 사용 중입니다. 해지를 검토해 월 {s['가격']:,}원을 아껴보세요.")
                cancel_found = True
            elif s["시간당비용"] > 5000:
                st.warning(f"💸 **{s['이름']}**: 시간당 비용이 {s['시간당비용']:,.0f}원으로 가성비가 낮습니다.")
                cancel_found = True
        if not cancel_found:
            st.success("현재 해지를 권고할 만큼 가성비가 나쁜 서비스가 없습니다! 알뜰하게 잘 쓰고 계시네요.")

        # 2. 카테고리 중복 분석
        st.markdown("#### 2. 중복 카테고리 기반 절약 제안")
        category_services = {}
        for s in st.session_state.subs:
            cat = s["카테고리"]
            if cat not in category_services:
                category_services[cat] = []
            category_services[cat].append(s)

        found_dup = False
        for cat, services in category_services.items():
            if len(services) >= 2:
                found_dup = True
                best_service = min(services, key=lambda x: x["시간당비용"])
                st.info(f"**[{cat}] 카테고리에 중복 구독이 {len(services)}개 있습니다!**")
                
                savings = 0
                for s in services:
                    if s["이름"] != best_service["이름"]:
                        savings += s["가격"] * 12
                
                st.write(f"💡 가성비가 가장 좋은 **{best_service['이름']}**만 남기고 나머지를 해지하면, **연간 {savings:,.0f}원**을 절약할 수 있습니다.")
        
        if not found_dup:
            st.success("중복으로 구독 중인 카테고리가 없습니다.")

    with tab3:
        st.subheader("📅 이번 달 구독료 통합 캘린더")
        sorted_subs = sorted(st.session_state.subs, key=lambda x: x["결제일"])
        
        for s in sorted_subs:
            st.markdown(f"**{s['결제일']}일** : {s['이름']} ( {s['가격']:,} 원 )")
