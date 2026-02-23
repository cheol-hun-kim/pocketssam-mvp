import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime
import time

# ==========================================
# 1. 페이지 및 환경 설정
# ==========================================
st.set_page_config(page_title="포켓쌤 | 분당 마이크로 독점 입시 플랫폼", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
    <style>
    .main { background-color: #F8FAFC; font-family: 'Pretendard', sans-serif; }
    .stButton>button { 
        border-radius: 12px; height: 3.2em; width: 100%; 
        background: linear-gradient(135deg, #1E293B, #334155); 
        color: white; border: none; font-weight: 800; font-size: 16px;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1); box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
    }
    .stButton>button:hover { transform: translateY(-2px); box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1); }
    .btn-premium>button { background: linear-gradient(135deg, #4F46E5, #3B82F6); }
    .card { background: white; padding: 25px; border-radius: 24px; box-shadow: 0 10px 30px rgba(0,0,0,0.04); margin-bottom: 20px; border: 1px solid #E2E8F0; }
    .avatar-box { text-align: center; padding: 30px; background: linear-gradient(180deg, #F1F5F9 0%, #FFFFFF 100%); border-radius: 24px; border: 2px solid #E2E8F0; position: relative; overflow: hidden;}
    .fact-bomb-box { padding: 20px; border-radius: 16px; border-left: 6px solid #EF4444; background: #FEF2F2; color: #991B1B; font-size: 15px; line-height: 1.6; }
    </style>
""", unsafe_allow_html=True)

# ==========================================
# 2. 데이터 & 세션 상태 (DB 및 경제 시스템)
# ==========================================
BUNDANG_SCHOOLS = [
    "낙생고", "서현고", "분당대진고", "분당중앙고", "영덕여고", "성남외고", 
    "보평고", "분당고", "태원고", "이매고", "불곡고", "늘푸른고", "운중고", 
    "효성고", "송림고", "한솔고", "돌마고", "수내고", "판교고", "야탑고", "기타"
]

uni_symbols = {
    "서울대": {"color": "#0F0F8C", "logo": "🏛️"},
    "의치한약수": {"color": "#22C55E", "logo": "⚕️"},
    "연세대": {"color": "#1D4ED8", "logo": "🦅"},
    "고려대": {"color": "#B91C1C", "logo": "🐯"}
}

if 'logged_in' not in st.session_state: st.session_state.logged_in = False
if 'ep' not in st.session_state: st.session_state.ep = 5000 
if 'streak' not in st.session_state: st.session_state.streak = 14 
if 'premium' not in st.session_state: st.session_state.premium = False
if 'parent_req' not in st.session_state: st.session_state.parent_req = False
if 'quests' not in st.session_state: st.session_state.quests = {"q1": False, "q2": False}
if 'show_paywall' not in st.session_state: st.session_state.show_paywall = False # 중첩 버튼 버그 해결용 상태값

# ==========================================
# 3. 듀얼 게이지 시각화 함수
# ==========================================
def dual_gauge_chart(gpa, mock, target, floor):
    target_prob = max(0, min(100, (3.5 - gpa) * 25 + (2.5 - mock) * 15))
    floor_prob = max(0, min(100, (4.5 - gpa) * 20 + (3.5 - mock) * 20))
    fig = go.Figure()
    fig.add_trace(go.Indicator(mode="gauge+number", value=target_prob, title={'text': f"🎯 {target} 합격률", 'font': {'size': 16}}, domain={'x': [0, 0.45], 'y': [0, 1]}, gauge={'axis': {'range': [0, 100]}, 'bar': {'color': "#EF4444"}}))
    fig.add_trace(go.Indicator(mode="gauge+number", value=floor_prob, title={'text': f"🛡️ {floor} 방어선", 'font': {'size': 16}}, domain={'x': [0.55, 1], 'y': [0, 1]}, gauge={'axis': {'range': [0, 100]}, 'bar': {'color': "#3B82F6"}}))
    fig.update_layout(height=300, margin=dict(l=10, r=10, t=40, b=10), paper_bgcolor='rgba(0,0,0,0)')
    return fig, target_prob, floor_prob

# ==========================================
# 4. 로그인 화면
# ==========================================
if not st.session_state.logged_in:
    st.markdown("<h1 style='text-align: center; margin-top: 50px;'>🚀 포켓쌤 (PocketSsam)</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #64748B;'>분당 최상위 200인을 위한 마이크로 입시 생태계</p>", unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        # 관리자 모드 복구!
        login_type = st.radio("접속 계정", ["👨‍🎓 학생 모드", "👩‍🏫 학부모 모드", "🛠️ 관리자 모드"], horizontal=True)
        
        if login_type == "👨‍🎓 학생 모드":
            invite_code = st.text_input("🔑 VVIP 초대 코드 (분당 파운더스 전용)")
            school = st.selectbox("🏫 재학 중인 고등학교", BUNDANG_SCHOOLS)
            target = st.selectbox("🎯 목표 대학", list(uni_symbols.keys()))
            if st.button("포켓쌤 접속하기"):
                if invite_code == "BUNDANG-TOP200":
                    st.session_state.logged_in = True
                    st.session_state.user_type = login_type
                    st.session_state.school = school
                    st.session_state.target_uni = target
                    st.rerun()
                else:
                    st.error("올바른 초대 코드가 아닙니다.")
        else:
            admin_pwd = ""
            if login_type == "🛠️ 관리자 모드":
                admin_pwd = st.text_input("원장님 마스터 비밀번호", type="password")
            
            if st.button(f"{login_type.split()[1]} 접속"):
                if login_type == "🛠️ 관리자 모드" and admin_pwd != "admin123": # 임시 비번
                    st.error("비밀번호가 틀렸습니다.")
                else:
                    st.session_state.logged_in = True
                    st.session_state.user_type = login_type
                    st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

# ==========================================
# 5. 메인 어플리케이션
# ==========================================
else:
    with st.sidebar:
        if st.session_state.user_type == "👨‍🎓 학생 모드":
            uni = uni_symbols[st.session_state.target_uni]
            st.markdown(f"<h3 style='color:{uni['color']}; text-align:center;'>{uni['logo']} {st.session_state.target_uni} 지망생</h3>", unsafe_allow_html=True)
            st.markdown(f"<p style='text-align:center; font-size:12px; color:#64748B;'>{st.session_state.school} 2학년</p><hr>", unsafe_allow_html=True)
            
            st.metric("💎 보유 자산", f"{st.session_state.ep:,} EP")
            st.metric("🔥 연속 퀘스트 달성", f"{st.session_state.streak}일 (스트릭)")
            if st.session_state.premium: st.success("👑 프리미엄 활성화됨")
            else: st.warning("🔒 베이직 멤버십")
            
            st.markdown("---")
            menu = st.radio("메뉴", ["🎮 도파민 대시보드", "⚖️ 분당 팩트폭격기", "📚 AI 출처 역추적"])
        
        elif st.session_state.user_type == "👩‍🏫 학부모 모드":
            st.title("👩‍🏫 학부모 컨트롤 센터")
            menu = st.radio("메뉴", ["💳 자녀 결제 기안서 확인"])
            
        elif st.session_state.user_type == "🛠️ 관리자 모드":
            st.title("🛠️ 원장님 지휘 통제실")
            menu = st.radio("메뉴", ["📊 200인 베타테스터 현황", "📂 분당 기출 DB 주입"])

        st.markdown("---")
        if st.button("로그아웃"):
            st.session_state.logged_in = False
            # 초기화 (로그아웃 시 결제창 등 상태 리셋 방지를 원하면 생략 가능하지만 깔끔한 테스트를 위해 유지)
            st.rerun()

    # ------------------------------------------
    # Scene 1 & 2: 대시보드 및 팩트폭격기 (기존과 동일)
    # ------------------------------------------
    if st.session_state.user_type == "👨‍🎓 학생 모드" and menu == "🎮 도파민 대시보드":
        st.header(f"오늘도 {st.session_state.target_uni}를 향해!")
        c1, c2 = st.columns([1, 2])
        with c1:
            st.markdown("<div class='avatar-box'>", unsafe_allow_html=True)
            jacket = "🧥 과잠바 장착 중!" if st.session_state.streak >= 14 else "👕 기본 티셔츠"
            st.markdown("<h1 style='font-size: 80px;'>🧑‍🎓</h1>", unsafe_allow_html=True)
            st.markdown(f"<h3>Lv.12 입시전사</h3><p style='color:#4F46E5; font-weight:bold;'>{jacket}</p>", unsafe_allow_html=True)
            st.progress(0.85)
            st.markdown("</div>", unsafe_allow_html=True)
        with c2:
            st.markdown("<div class='card'>", unsafe_allow_html=True)
            st.markdown("### 📜 일일 도파민 퀘스트")
            if not st.session_state.quests["q1"]:
                if st.button("🌅 [1분 컷] 아침 6시 기상 인증 (+50 EP)"):
                    st.session_state.quests["q1"] = True; st.session_state.ep += 50
                    st.balloons(); st.rerun()
            else: st.success("🌅 기상 인증 완료! (+50 EP 획득)")
            st.markdown("</div>", unsafe_allow_html=True)

    elif st.session_state.user_type == "👨‍🎓 학생 모드" and menu == "⚖️ 분당 팩트폭격기":
        st.header(f"📊 {st.session_state.school} 한정 팩트체크")
        with st.form("fact_bomb_form"):
            c1, c2, c3 = st.columns(3)
            gpa = c1.number_input("현재 내신 (등급)", 1.0, 9.0, 2.5, step=0.1)
            mock = c2.number_input("모의고사 (평균 등급)", 1.0, 9.0, 2.0, step=0.1)
            floor_uni = c3.selectbox("마지노선 대학", ["성균관대", "중앙대", "경희대"])
            if st.form_submit_button("원장님 AI 팩트폭격 맞기 🚀"):
                fig, t_prob, f_prob = dual_gauge_chart(gpa, mock, st.session_state.target_uni, floor_uni)
                st.plotly_chart(fig, use_container_width=True)
                st.markdown(f"<div class='fact-bomb-box'><b>🚨 [AI 원장님의 팩트폭격]</b><br><br>너 {st.session_state.school}지? 거기서 내신 {gpa}면 반에서 애매한 중간이네. 모의고사 믿고 자위하지 마라. 지금 당장 기출 3회독부터 해라.</div>", unsafe_allow_html=True)

    # ------------------------------------------
    # Scene 3. AI 출처 역추적 (결제 버그 완벽 해결!)
    # ------------------------------------------
    elif st.session_state.user_type == "👨‍🎓 학생 모드" and menu == "📚 AI 출처 역추적":
        st.header("📸 AI 기출 스나이퍼")
        st.info("학교 선생님이 낸 변형 문제의 진짜 출처(족보)를 10초 만에 역추적합니다.")
        
        uploaded_file = st.file_uploader("모르는 문제 사진 업로드", type=["jpg", "png"])
        
        if uploaded_file:
            # 첫 번째 버튼: 분석 실행
            if st.button("🔍 AI 출처 역추적 실행 (100 EP 소모)"):
                if not st.session_state.premium:
                    st.session_state.show_paywall = True # 페이월 상태 ON!
                else:
                    # 프리미엄 유저일 경우 바로 분석 시작
                    my_bar = st.progress(0, text="이미지 노이즈 제거 중...")
                    time.sleep(1); my_bar.progress(50, text="분당 DB 대조 중...")
                    time.sleep(1); my_bar.progress(100, text="완료!")
                    st.success("✅ 출처 역추적 완료!")
                    st.markdown("<div class='card'><h4>📌 예상 출처: 2024년 6월 모의고사 변형</h4></div>", unsafe_allow_html=True)

            # 페이월 상태가 True일 때만 독립적으로 노출 (중첩 버튼 아님!)
            if st.session_state.show_paywall and not st.session_state.premium:
                st.error("🔒 이 기능은 '프리미엄 멤버십' 전용입니다. (분당 1만 권 DB 스캔 권한)")
                st.markdown("<div class='card' style='border-color:#4F46E5;'>", unsafe_allow_html=True)
                st.markdown("### 부모님께 프리미엄 승인을 요청할까요?")
                st.markdown("포켓쌤 AI가 너의 1주일치 데이터를 모아 **완벽한 논리의 결제 기안서**를 부모님 카톡으로 쏴줍니다.")
                
                # 독립된 두 번째 버튼
                if st.button("🚀 부모님께 결제 기안서 전송하기"):
                    st.session_state.parent_req = True  # 학부모 앱으로 신호 전송
                    st.session_state.show_paywall = False # 요청했으니 페이월 숨김
                    st.success("✅ 학부모 앱으로 결제 요청서가 전송되었습니다! 엄마한테 확인해달라고 하세요.")
                    st.rerun() # 화면 깔끔하게 갱신
                st.markdown("</div>", unsafe_allow_html=True)

    # ------------------------------------------
    # Scene 4. 학부모 모드 (기안서 수신 & 결제)
    # ------------------------------------------
    elif st.session_state.user_type == "👩‍🏫 학부모 모드":
        st.header("💳 자녀의 결제 기안서 수신함")
        
        # parent_req가 정상적으로 True로 넘어와서 이 블록이 실행됩니다.
        if st.session_state.parent_req and not st.session_state.premium:
            st.markdown(f"""
                <div class='card' style='border-left: 8px solid #4F46E5;'>
                    <h3 style='color:#1E293B;'>🚨 [결제 승인 요청] 합격을 위한 필수 투자</h3>
                    <p style='color:#475569; font-size:15px;'>
                    어머니, 자녀 분이 이번 주 <b>아침 6시 기상 미션을 100% 달성</b>했습니다!<br><br>
                    하지만 팩트폭격 AI 분석 결과, 현재 내신으로는 마지노선 대학 진학 확률이 40%로 위험 수준입니다. 자녀가 약점을 보완하기 위해 <b>'분당 지역 기출 딥스캔 기능'</b> 열람을 간절히 요청하고 있습니다.<br><br>
                    월 49,000원으로 대치동 컨설팅급 약점 방어 시스템을 구독하시겠습니까?
                    </p>
                </div>
            """, unsafe_allow_html=True)
            
            if st.button("💳 네, 월 49,000원 정기결제 승인합니다"):
                st.session_state.premium = True
                st.session_state.parent_req = False # 결제 완료 후 기안서 닫기
                st.balloons()
                st.success("✅ 결제가 완료되었습니다! 자녀의 앱에 즉시 프리미엄 락업이 해제됩니다.")
                st.rerun()
        
        elif st.session_state.premium:
            st.success("✨ 프리미엄 구독 중입니다. 다음 결제일은 4월 1일입니다.")
        else:
            st.info("현재 자녀가 보낸 결제 승인 요청이 없습니다.")

    # ------------------------------------------
    # Scene 5. 관리자(원장님) 모드 복구!
    # ------------------------------------------
    elif st.session_state.user_type == "🛠️ 관리자 모드":
        if menu == "📊 200인 베타테스터 현황":
            st.header("📈 분당 파운더스 클럽(200인) 실시간 데이터")
            # 가상의 학원생 데이터프레임
            df = pd.DataFrame({
                "학생 이름": ["김낙생", "이서현", "박대진", "최수내", "정영덕"],
                "소속 고교": ["낙생고", "서현고", "분당대진고", "수내고", "영덕여고"],
                "목표 대학": ["서울대", "연세대", "의대", "고려대", "성균관대"],
                "보유 EP": [5150, 4800, 6200, 1500, 8900],
                "스트릭(일)": [14, 2, 8, 0, 21],
                "프리미엄 여부": ["무료", "결제완료", "결제완료", "무료", "무료"]
            })
            st.dataframe(df, use_container_width=True)
            
            c1, c2 = st.columns(2)
            c1.metric("총 발행 EP", "26,550 EP")
            c2.metric("프리미엄 전환율", "40% (2명/5명)")
            
        elif menu == "📂 분당 기출 DB 주입":
            st.header("📂 하이브리드 절대 흡수 엔진")
            st.info("학원생들이 올려준 학교 기출문제를 중앙 AI DB에 벡터화하여 주입합니다.")
            school_select = st.selectbox("타겟 학교", BUNDANG_SCHOOLS)
            pdf_file = st.file_uploader(f"{school_select} 기출문제 PDF/이미지 업로드", type=["pdf", "jpg", "png"])
            
            if pdf_file and st.button("🚀 절대 흡수 시작 (DB 병합)"):
                with st.spinner(f"AI가 {school_select} 출제 패턴을 분석 및 병합 중입니다..."):
                    time.sleep(2)
                st.success(f"✅ {school_select} 기출 데이터가 완벽하게 무기화 되었습니다!")