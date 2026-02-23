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
if 'show_paywall' not in st.session_state: st.session_state.show_paywall = False

# ==========================================
# 3. 입시 확률 계산 엔진 (누적 백분위 기반)
# ==========================================
def calculate_admission_prob(target_uni, kor, math, inq1, inq2):
    """
    엑셀 기반 누적 백분위 시뮬레이터 (추후 실제 DB 연동)
    과목별 가중치를 단순화하여 평균 백분위 산출 후, 목표 대학 기준선과 비교합니다.
    """
    avg_pct = (kor + math + ((inq1 + inq2) / 2)) / 3
    
    # 목표 대학별 대략적인 안정(80%) 기준선 세팅 (Demo 용)
    if target_uni == "의치한약수": base = 98.5
    elif target_uni == "서울대": base = 97.0
    elif target_uni in ["연세대", "고려대"]: base = 94.0
    elif target_uni in ["서강대", "성균관대", "한양대"]: base = 91.0
    else: base = 88.0
        
    diff = avg_pct - base
    
    # 원장님 기획 요구사항 100% 반영: 확률 맵핑 알고리즘
    if diff >= 0: prob = 80 + min(20, diff * 10)           # 80~100 (안정)
    elif diff >= -1.5: prob = 70 + ((diff + 1.5) / 1.5) * 10 # 70~80 (적정)
    elif diff >= -4.0: prob = 50 + ((diff + 4.0) / 2.5) * 20 # 50~70 (소신)
    elif diff >= -8.0: prob = 30 + ((diff + 8.0) / 4.0) * 20 # 30~50 (상향)
    else: prob = max(0, 30 + diff * 3)                       # 0~30 (우주상향)
    
    prob = max(0, min(100, prob))
    
    # 밴드 판별 및 시각화 컬러 지정
    if prob >= 80: band, color = "안정 (Safe)", "#22C55E"
    elif prob >= 70: band, color = "적정 (Optimal)", "#3B82F6"
    elif prob >= 50: band, color = "소신 (추가합격권)", "#F59E0B"
    elif prob >= 30: band, color = "상향 (Reach)", "#F97316"
    else: band, color = "우주상향 (Danger)", "#EF4444"
    
    return prob, band, color, avg_pct

def generate_dynamic_factbomb(school, gpa, avg_pct, band_name, target_uni):
    """학교별 가중치와 성적 대역에 맞춘 AI 팩트폭격 멘트 생성"""
    msg = f"어이 {school} 2학년. "
    
    # 1. 학교별 정성평가 멘트
    if school in ["낙생고", "서현고", "분당대진고", "영덕여고"]:
        msg += f"너희 학교 내신 따기 지옥인 거 안다. 내신 {gpa}등급이면 치열하게 산 건 맞는데, "
    elif school == "성남외고":
        msg += f"외고 타이틀이 밥 먹여주지 않는다. 수능 백분위 안 챙기면 피눈물 날 텐데, "
    else:
        msg += f"솔직히 분당 일반고에서 내신 {gpa}등급이면 긴장 늦추면 안 된다. "
        
    # 2. 결과 밴드별 팩폭 분기
    if "우주상향" in band_name:
        msg += f"모의고사 평균 백분위 {avg_pct:.1f}%? 이걸로 {target_uni}를 간다고? 넌 지금 상향 지원이 아니라 허공에 '원서비 기부'를 하려는 거다. 정신 안 차리면 마지노선도 못 가고 재수학원 직행이다. 당장 스마트폰 끄고 기출 펴라."
    elif "상향" in band_name:
        msg += f"백분위 {avg_pct:.1f}%. {target_uni} 가기엔 턱없이 부족한 '상향' 구간이다. 수시 논술을 파든가 정시 킬러 문항을 잡든가 하나만 골라라. 애매하게 양다리 걸치면 다 떨어진다."
    elif "소신" in band_name:
        msg += f"평균 백분위 {avg_pct:.1f}%. 예비번호 받고 피 말리면서 전화기 쳐다볼 점수다. {target_uni} 문 닫고 들어가고 싶으면, 이번 방학 때 탐구 과목 백분위 3%만 더 끌어올려라. 할 수 있지?"
    else:
        msg += f"백분위 {avg_pct:.1f}%, 현재 페이스 훌륭하다. {target_uni} 지원 시 '{band_name}' 뜬다. 근데 방심하는 순간 재수생들한테 깔개 되는 거 알지? 멘탈 잡고 킬러 문항 방어에만 집중해라."
    
    return msg

# ==========================================
# 4. 로그인 화면
# ==========================================
if not st.session_state.logged_in:
    st.markdown("<h1 style='text-align: center; margin-top: 50px;'>🚀 포켓쌤 (PocketSsam)</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #64748B;'>분당 최상위 200인을 위한 마이크로 입시 생태계</p>", unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        # 관리자 모드 복구 유지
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
                if login_type == "🛠️ 관리자 모드" and admin_pwd != "admin123":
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
            menu = st.radio("메뉴", ["🎮 도파민 대시보드", "⚖️ 초정밀 팩트폭격기", "📚 AI 출처 역추적"])
        
        elif st.session_state.user_type == "👩‍🏫 학부모 모드":
            st.title("👩‍🏫 학부모 컨트롤 센터")
            menu = st.radio("메뉴", ["💳 자녀 결제 기안서 확인"])
            
        elif st.session_state.user_type == "🛠️ 관리자 모드":
            st.title("🛠️ 원장님 지휘 통제실")
            menu = st.radio("메뉴", ["📊 200인 베타테스터 현황", "📂 분당 기출 DB 주입"])

        st.markdown("---")
        if st.button("로그아웃"):
            st.session_state.logged_in = False
            st.rerun()

    # ------------------------------------------
    # Scene 1: 대시보드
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

    # ------------------------------------------
    # Scene 2: 팩트폭격기 (데이터 입력폼 대폭 업그레이드)
    # ------------------------------------------
    elif st.session_state.user_type == "👨‍🎓 학생 모드" and menu == "⚖️ 초정밀 팩트폭격기":
        st.header(f"📊 {st.session_state.school} 누적 데이터 기반 팩트체크")
        st.caption("전국 50만 수험생 누적 백분위 데이터를 기반으로 소수점까지 예리하게 분석합니다.")
        
        with st.form("fact_bomb_form"):
            st.markdown("##### 📝 현재 성적 입력")
            
            # 내신, 영어, 한국사 라인
            col_a, col_b, col_c = st.columns(3)
            gpa = col_a.number_input("내신 (등급)", 1.0, 9.0, 2.5, step=0.1)
            eng_grade = col_b.selectbox("영어 (등급)", [1, 2, 3, 4, 5, 6, 7, 8, 9])
            hist_grade = col_c.selectbox("한국사 (등급)", [1, 2, 3, 4, 5, 6, 7, 8, 9])
            
            st.markdown("<hr style='margin: 10px 0;'>", unsafe_allow_html=True)
            
            # 국, 수, 탐1, 탐2 백분위 라인
            col_d, col_e, col_f, col_g = st.columns(4)
            kor_pct = col_d.number_input("국어 백분위(%)", 0.0, 100.0, 88.0, step=0.5)
            math_pct = col_e.number_input("수학 백분위(%)", 0.0, 100.0, 92.0, step=0.5)
            inq1_pct = col_f.number_input("탐구1 백분위(%)", 0.0, 100.0, 85.0, step=0.5)
            inq2_pct = col_g.number_input("탐구2 백분위(%)", 0.0, 100.0, 82.0, step=0.5)
            
            st.markdown("<hr style='margin: 10px 0;'>", unsafe_allow_html=True)
            floor_uni = st.selectbox("마지노선 대학 설정", ["성균관대", "서강대", "한양대", "중앙대", "경희대", "건국대", "동국대"])
            
            if st.form_submit_button("원장님 AI 팩트폭격 맞기 🚀"):
                # 목표 대학 및 마지노선 대학 확률 계산
                t_prob, t_band, t_color, avg_pct = calculate_admission_prob(st.session_state.target_uni, kor_pct, math_pct, inq1_pct, inq2_pct)
                f_prob, f_band, f_color, _ = calculate_admission_prob(floor_uni, kor_pct, math_pct, inq1_pct, inq2_pct)
                
                # 듀얼 게이지 직접 렌더링 (컬러 및 텍스트 동적 변경)
                fig = go.Figure()
                fig.add_trace(go.Indicator(
                    mode="gauge+number", value=t_prob, 
                    title={'text': f"🎯 {st.session_state.target_uni}<br><span style='color:{t_color};font-size:16px;'>{t_band}</span>", 'font': {'size': 18}}, 
                    domain={'x': [0, 0.45], 'y': [0, 1]}, 
                    gauge={'axis': {'range': [0, 100]}, 'bar': {'color': t_color}}
                ))
                fig.add_trace(go.Indicator(
                    mode="gauge+number", value=f_prob, 
                    title={'text': f"🛡️ {floor_uni}<br><span style='color:{f_color};font-size:16px;'>{f_band}</span>", 'font': {'size': 18}}, 
                    domain={'x': [0.55, 1], 'y': [0, 1]}, 
                    gauge={'axis': {'range': [0, 100]}, 'bar': {'color': f_color}}
                ))
                fig.update_layout(height=300, margin=dict(l=10, r=10, t=60, b=10), paper_bgcolor='rgba(0,0,0,0)')
                st.plotly_chart(fig, use_container_width=True)
                
                # AI 동적 팩트폭격 출력
                fact_msg = generate_dynamic_factbomb(st.session_state.school, gpa, avg_pct, t_band, st.session_state.target_uni)
                st.markdown(f"<div class='fact-bomb-box' style='border-color:{t_color}; background-color:{t_color}10;'><b style='color:{t_color};'>🚨 [AI 원장님의 팩트폭격]</b><br><br>{fact_msg}</div>", unsafe_allow_html=True)

    # ------------------------------------------
    # Scene 3: AI 출처 역추적 
    # ------------------------------------------
    elif st.session_state.user_type == "👨‍🎓 학생 모드" and menu == "📚 AI 출처 역추적":
        st.header("📸 AI 기출 스나이퍼")
        st.info("학교 선생님이 낸 변형 문제의 진짜 출처(족보)를 10초 만에 역추적합니다.")
        
        uploaded_file = st.file_uploader("모르는 문제 사진 업로드", type=["jpg", "png"])
        
        if uploaded_file:
            if st.button("🔍 AI 출처 역추적 실행 (100 EP 소모)"):
                if not st.session_state.premium:
                    st.session_state.show_paywall = True 
                else:
                    my_bar = st.progress(0, text="이미지 노이즈 제거 중...")
                    time.sleep(1); my_bar.progress(50, text="분당 DB 대조 중...")
                    time.sleep(1); my_bar.progress(100, text="완료!")
                    st.success("✅ 출처 역추적 완료!")
                    st.markdown("<div class='card'><h4>📌 예상 출처: 2024년 6월 모의고사 변형</h4></div>", unsafe_allow_html=True)

            if st.session_state.show_paywall and not st.session_state.premium:
                st.error("🔒 이 기능은 '프리미엄 멤버십' 전용입니다. (분당 1만 권 DB 스캔 권한)")
                st.markdown("<div class='card' style='border-color:#4F46E5;'>", unsafe_allow_html=True)
                st.markdown("### 부모님께 프리미엄 승인을 요청할까요?")
                st.markdown("포켓쌤 AI가 너의 1주일치 데이터를 모아 **완벽한 논리의 결제 기안서**를 부모님 카톡으로 쏴줍니다.")
                
                if st.button("🚀 부모님께 결제 기안서 전송하기"):
                    st.session_state.parent_req = True  
                    st.session_state.show_paywall = False 
                    st.success("✅ 학부모 앱으로 결제 요청서가 전송되었습니다! 엄마한테 확인해달라고 하세요.")
                    st.rerun() 
                st.markdown("</div>", unsafe_allow_html=True)

    # ------------------------------------------
    # Scene 4: 학부모 모드
    # ------------------------------------------
    elif st.session_state.user_type == "👩‍🏫 학부모 모드":
        st.header("💳 자녀의 결제 기안서 수신함")
        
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
                st.session_state.parent_req = False 
                st.balloons()
                st.success("✅ 결제가 완료되었습니다! 자녀의 앱에 즉시 프리미엄 락업이 해제됩니다.")
                st.rerun()
        
        elif st.session_state.premium:
            st.success("✨ 프리미엄 구독 중입니다. 다음 결제일은 4월 1일입니다.")
        else:
            st.info("현재 자녀가 보낸 결제 승인 요청이 없습니다.")

    # ------------------------------------------
    # Scene 5: 관리자 모드
    # ------------------------------------------
    elif st.session_state.user_type == "🛠️ 관리자 모드":
        if menu == "📊 200인 베타테스터 현황":
            st.header("📈 분당 파운더스 클럽(200인) 실시간 데이터")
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
