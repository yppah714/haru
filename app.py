"""
Haru - 하루를 쓰면, 마음과 지갑을 함께 읽어드려요
일기(감정) + 거래내역(지출)을 묶어 분석하는 AI 에이전트
"""

import json
import streamlit as st
from google import genai
from google.genai import types

# ──────────────────────────────────────────────
# 기본 설정
# ──────────────────────────────────────────────
st.set_page_config(page_title="Haru", page_icon="🌱", layout="centered")

MODEL = "gemini-2.5-flash"

# 예시 데이터 (데모용 안전판)
EXAMPLE_DIARY = """오늘은 프로젝트 마감 때문에 종일 예민하고 정신없었다.
점심도 거르고 일하다가, 저녁엔 다 귀찮아서 또 배달을 시켜버렸다.
퇴근길엔 스트레스 풀겠다고 충동적으로 옷도 한 벌 샀다.
집에 와서 보니 좀 후회된다. 내일은 좀 더 차분하게 보내고 싶다."""

EXAMPLE_TX = """06-29 배달의민족 23,000
06-29 ZARA 59,000
06-29 스타벅스 5,800
06-29 GS25 4,200
06-29 카카오택시 9,300"""


# ──────────────────────────────────────────────
# Gemini 클라이언트 (API 키는 Secrets에서 가져옴)
# ──────────────────────────────────────────────
def get_client():
    api_key = st.secrets.get("GEMINI_API_KEY", "")
    if not api_key:
        return None
    return genai.Client(api_key=api_key)


# ──────────────────────────────────────────────
# 에이전트 핵심: 일기 + 거래내역 -> 구조화된 분석
# ──────────────────────────────────────────────
def analyze(client, diary: str, transactions: str) -> dict:
    prompt = f"""당신은 사용자의 하루 일기와 거래내역을 함께 읽고,
감정과 소비의 관계를 분석해 따뜻하게 코칭하는 AI 에이전트입니다.

[오늘의 일기]
{diary}

[오늘의 거래내역]
{transactions}

다음을 분석해서 반드시 아래 JSON 형식으로만 답하세요. 다른 말은 절대 쓰지 마세요.

{{
  "emotions": ["일기에서 읽은 핵심 감정 키워드 2~4개 (예: 스트레스, 피로, 후회)"],
  "expenses": [
    {{"category": "카테고리(예: 식비·배달)", "merchant": "가맹점명", "amount": 숫자(원, 정수)}}
  ],
  "total": 오늘_총지출_정수,
  "insight": "감정과 소비를 연결한 핵심 인사이트 1~2문장. 일반 가계부는 못 하는, 감정×소비 패턴에 대한 따뜻한 통찰.",
  "suggestion": "내일을 위한 부드럽고 구체적인 제안 한 문장",
  "needs_clarification": "거래내역에 금액이 없거나 모호해서 사용자에게 되물어야 하면 그 질문, 없으면 빈 문자열"
}}

거래내역에 금액이 명시돼 있으면 그대로 쓰고, 일기에만 언급되고 금액이 없는 지출은 needs_clarification에 질문으로 남기세요."""

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.7,
            response_mime_type="application/json",
        ),
    )
    return json.loads(response.text)


# ──────────────────────────────────────────────
# 화면 그리기
# ──────────────────────────────────────────────
def main():
    # 헤더
    st.markdown(
        """
        <div style="display:flex; align-items:center; gap:10px; margin-bottom:0.2rem;">
          <span style="font-size:28px;">🌱</span>
          <span style="font-size:26px; font-weight:700;">Haru</span>
        </div>
        <p style="color:#6b6b6b; margin-top:0;">하루를 쓰면, 마음과 지갑을 함께 읽어드려요</p>
        """,
        unsafe_allow_html=True,
    )
    st.divider()

    # 세션 상태 초기화 (예시 버튼용)
    if "diary" not in st.session_state:
        st.session_state.diary = ""
    if "tx" not in st.session_state:
        st.session_state.tx = ""

    # 예시 데이터 버튼
    if st.button("✨ 예시 데이터 불러오기"):
        st.session_state.diary = EXAMPLE_DIARY
        st.session_state.tx = EXAMPLE_TX

    # 입력 영역 (좌우 배치)
    col1, col2 = st.columns(2)
    with col1:
        diary = st.text_area(
            "📝 오늘의 일기",
            value=st.session_state.diary,
            height=200,
            placeholder="오늘 하루는 어땠나요? 기분과 있었던 일을 편하게 적어보세요.",
        )
    with col2:
        tx = st.text_area(
            "🧾 거래내역 붙여넣기",
            value=st.session_state.tx,
            height=200,
            placeholder="날짜 가맹점 금액 형식으로 붙여넣어 주세요.\n예) 06-29 스타벅스 5,800",
        )

    # 분석 버튼
    analyze_clicked = st.button("🔍 분석하기", type="primary", use_container_width=True)

    if analyze_clicked:
        if not diary.strip() and not tx.strip():
            st.warning("일기나 거래내역 중 하나는 입력해 주세요.")
            return

        client = get_client()
        if client is None:
            st.error(
                "API 키가 설정되지 않았어요. (배포 시 Secrets에 GEMINI_API_KEY를 넣어주세요.)"
            )
            return

        with st.spinner("Haru가 오늘 하루를 읽고 있어요..."):
            try:
                result = analyze(client, diary, tx)
            except Exception as e:
                st.error(f"분석 중 문제가 생겼어요: {e}")
                return

        st.divider()

        # 감정 태그
        emotions = result.get("emotions", [])
        if emotions:
            st.markdown("##### 오늘의 감정")
            tag_html = " ".join(
                f'<span style="background:#eef0ff; color:#3c34a8; '
                f'padding:5px 12px; border-radius:14px; font-size:14px; '
                f'margin-right:4px;">{e}</span>'
                for e in emotions
            )
            st.markdown(tag_html, unsafe_allow_html=True)
            st.write("")

        # 가계부 표
        expenses = result.get("expenses", [])
        if expenses:
            st.markdown("##### 오늘의 가계부")
            rows = [
                {
                    "카테고리": x.get("category", ""),
                    "가맹점": x.get("merchant", ""),
                    "금액(원)": f"{int(x.get('amount', 0)):,}",
                }
                for x in expenses
            ]
            st.dataframe(rows, use_container_width=True, hide_index=True)
            total = result.get("total", 0)
            st.markdown(f"**오늘 총지출: {int(total):,}원**")

        # 인사이트 (핵심!)
        insight = result.get("insight", "")
        if insight:
            st.markdown(
                f"""
                <div style="background:#eef0ff; border-radius:10px; padding:14px 16px; margin-top:8px;">
                  <p style="margin:0 0 4px; font-weight:600; color:#3c34a8;">💡 오늘의 인사이트</p>
                  <p style="margin:0; color:#3c34a8; line-height:1.6;">{insight}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

        # 내일을 위한 제안
        suggestion = result.get("suggestion", "")
        if suggestion:
            st.markdown(
                f"""
                <div style="background:#e7f5ee; border-radius:10px; padding:14px 16px; margin-top:10px;">
                  <p style="margin:0 0 4px; font-weight:600; color:#0f6e56;">🌿 내일을 위한 제안</p>
                  <p style="margin:0; color:#0f6e56; line-height:1.6;">{suggestion}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

        # 에이전트가 되묻기 (금액 불명확 시)
        clarify = result.get("needs_clarification", "")
        if clarify:
            st.info(f"🤔 {clarify}")


if __name__ == "__main__":
    main()
