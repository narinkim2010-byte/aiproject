
import streamlit as st
from google import genai

# 페이지 설정
st.set_page_config(
    page_title="AI 소감문 작성소",
    page_icon="✍️",
    layout="centered"
)

# 디자인
st.markdown("""
<style>
.stApp {
    background-color: #F8F6FF;
}
.main-title {
    text-align: center;
    color: #7254A6;
    font-size: 35px;
    font-weight: bold;
}
.sub-title {
    text-align: center;
    color: #77718A;
    font-size: 16px;
}
.section-title {
    color: #7254A6;
    font-size: 21px;
    font-weight: bold;
}
.stButton > button {
    background-color: #8064B5;
    color: white;
    border-radius: 10px;
    border: none;
    height: 48px;
    font-weight: bold;
}
.stButton > button:hover {
    background-color: #684C9B;
    color: white;
}
</style>
""", unsafe_allow_html=True)

# 제목
st.markdown(
    '<div class="main-title">✍️ AI 소감문 작성소</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="sub-title">교육을 통해 느낀 점을 나만의 소감문으로 작성해 보세요!</div>',
    unsafe_allow_html=True
)

st.write("")
st.divider()

# 단어 목록
words = {
    "📚 배움과 깨달음": [
        "통찰", "일깨우다", "체감하다", "시야",
        "관점", "성찰", "터득하다", "함양하다"
    ],
    "💗 감정과 태도": [
        "벅차다", "경외감", "뿌듯하다", "설렘",
        "진정성", "사명감", "겸손", "열정"
    ],
    "🤝 과정과 협력": [
        "시행착오", "우여곡절", "원동력", "시너지",
        "유대감", "소통", "조율하다", "헌신"
    ],
    "🌱 다짐과 미래": [
        "밑거름", "발판", "마중물", "도약",
        "정진하다", "실천"
    ]
}

# 1. 교육 정보
st.markdown(
    '<p class="section-title">1. 교육 정보 입력</p>',
    unsafe_allow_html=True
)

education = st.text_input(
    "어떤 교육에 대한 소감문인가요?",
    placeholder="예: 장애이해교육, 학교폭력예방교육"
)

char_count = st.number_input(
    "원하는 소감문 글자 수",
    min_value=50,
    max_value=3000,
    value=400,
    step=50
)

st.caption("공백과 문장부호를 포함한 글자 수입니다.")

# 선택사항 소감 입력
user_opinion = st.text_area(
    "교육을 듣고 느낀 점이 있나요? (선택사항)",
    placeholder="예: 평소에는 잘 몰랐던 내용인데 이번 교육을 통해 중요성을 알게 되었다.",
    height=120
)

st.caption("간단한 소감을 입력하면 해당 내용을 반영해 작성합니다. 입력하지 않아도 생성할 수 있습니다.")

st.divider()

# 2. 단어 선택
st.markdown(
    '<p class="section-title">2. 소감문에 사용할 단어 선택</p>',
    unsafe_allow_html=True
)

st.info(
    "아래 4가지 분야에서 단어를 선택해 주세요. "
    "최소 5개부터 최대 20개까지 선택할 수 있습니다."
)

selected_words = []

for category, word_list in words.items():
    with st.expander(category, expanded=True):
        selected = st.multiselect(
            "사용할 단어를 선택하세요.",
            options=word_list,
            key=category,
            placeholder="단어 선택",
        )
        selected_words.extend(selected)

# 선택 현황
word_count = len(selected_words)

col1, col2 = st.columns(2)

with col1:
    st.metric("선택한 단어", f"{word_count}개")

with col2:
    st.metric("선택 가능 범위", "5~20개")

if word_count < 5:
    st.warning(f"단어를 {5 - word_count}개 더 선택해 주세요.")
elif word_count > 20:
    st.error("단어는 최대 20개까지 선택할 수 있습니다.")
else:
    st.success("단어 선택이 완료되었습니다!")

st.divider()

# 3. 소감문 생성
st.markdown(
    '<p class="section-title">3. 소감문 생성하기</p>',
    unsafe_allow_html=True
)

if st.button("✨ AI 소감문 생성하기", use_container_width=True):

    if not education.strip():
        st.error("교육명을 입력해 주세요.")

    elif word_count < 5 or word_count > 20:
        st.error("단어를 최소 5개, 최대 20개 선택해 주세요.")

    else:
        try:
            api_key = st.secrets["gemini_api"]
            client = genai.Client(api_key=api_key)

            opinion_text = (
                user_opinion.strip()
                if user_opinion.strip()
                else "사용자가 별도의 소감을 입력하지 않았습니다."
            )

            prompt = f"""
너는 한국 고등학생의 학교 교육 소감문 작성을 도와주는 글쓰기 도우미야.

다음 조건에 맞춰 소감문을 작성해 줘.

[교육 정보]
교육명: {education}

[목표 글자 수]
약 {char_count}자

[사용할 단어]
{', '.join(selected_words)}

[사용자가 직접 작성한 소감]
{opinion_text}

[작성 조건]
1. 고등학생이 직접 작성한 것처럼 자연스럽게 작성해.
2. 지나치게 어려운 표현이나 전문적인 문장은 사용하지 마.
3. 선택한 단어를 모두 문맥에 맞게 자연스럽게 활용해.
4. 단어를 억지로 나열하지 마.
5. 교육의 내용과 중요성, 새롭게 알게 된 점,
   교육을 통해 느낀 점과 앞으로의 다짐을 포함해.
6. 실제로 경험하지 않은 사건이나 활동을 만들어 내지 마.
7. 사용자가 소감을 입력했다면 그 내용을 중심으로 반영해.
8. 사용자의 생각을 임의로 바꾸거나 왜곡하지 마.
9. 소감을 입력하지 않았다면 교육 주제와 선택 단어를
   바탕으로 자연스럽게 작성해.
10. 지나치게 형식적이거나 반복적인 표현은 피하고
    학생다운 진솔한 문체를 사용해.
11. 공백과 문장부호를 포함하여 목표 글자 수인
    {char_count}자에 최대한 가깝게 작성해.
12. 제목이나 설명 없이 소감문만 출력해.

소감문을 작성해 줘.
"""

            with st.spinner("AI가 소감문을 작성하고 있습니다..."):
                response = client.models.generate_content(
                    model="gemini-3.8-flash",
                    contents=prompt
                )

                essay = response.text

                if not essay:
                    st.error("생성된 내용이 없습니다. 다시 시도해 주세요.")

                else:
                    st.session_state["essay"] = essay.strip()
                    st.session_state["edited_essay"] = essay.strip()
                    st.session_state["target_count"] = char_count
                    st.success("소감문이 완성되었습니다!")

        except KeyError:
            st.error(
                "API 키를 찾을 수 없습니다. "
                "Streamlit Secrets 설정을 확인해 주세요."
            )

        except Exception as e:
            st.error(f"오류가 발생했습니다: {e}")

# 4. 결과 출력
if "essay" in st.session_state:

    st.divider()

    st.markdown(
        '<p class="section-title">4. 생성된 소감문</p>',
        unsafe_allow_html=True
    )

    edited_essay = st.text_area(
        "소감문 확인 및 수정",
        height=350,
        key="edited_essay"
    )

    actual_count = len(edited_essay)
    target_count = st.session_state["target_count"]

    col1, col2 = st.columns(2)

    with col1:
        st.metric("현재 글자 수", f"{actual_count}자")

    with col2:
        st.metric("목표 글자 수", f"{target_count}자")

    st.download_button(
        label="📥 소감문 다운로드",
        data=edited_essay,
        file_name="교육_소감문.txt",
        mime="text/plain",
        use_container_width=True
    )

    st.caption(
        "생성된 소감문을 직접 읽어 보고 "
        "실제 교육에서 느낀 점과 다르다면 수정해 주세요."
    )

st.divider()

st.markdown(
    '<div style="text-align:center; color:#999;">'
    'AI Reflection Writer · 나만의 소감문 만들기'
    '</div>',
    unsafe_allow_html=True
)
