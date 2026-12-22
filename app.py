import html
import json
import os
import re

import streamlit as st
from dotenv import load_dotenv
from google import genai

from database import (
    get_document_status,
    login_employee,
    register_employee,
    save_chatbot_feedback,
    update_document_status,
)
from knowledge_base import KNOWLEDGE_BASE


# ==================================================
# 1. CONFIGURATION AND GEMINI CONNECTION
# ==================================================

load_dotenv()

st.set_page_config(
    page_title="NOVA | Employee Onboarding",
    page_icon="🏢",
    layout="wide",
)



GEMINI_MODEL = "gemini-3.5-flash-lite"

# Read API key from local environment first
api_key = os.getenv("GEMINI_API_KEY", "").strip()

# Read Streamlit Cloud Secrets if available
try:
    cloud_api_key = st.secrets.get("GEMINI_API_KEY", "")
    if cloud_api_key:
        api_key = cloud_api_key.strip()
except Exception:
    pass

client = None
gemini_error = None

if api_key:
    try:
        client = genai.Client(api_key=api_key)
    except Exception as error:
        gemini_error = str(error)
        print("Gemini initialization error:", gemini_error)
else:
    gemini_error = "Gemini API key not found."
    print(gemini_error)


# ==================================================
# 2. MINIMAL LUXURY DESIGN
# ==================================================

st.markdown(
    """
<style>

/* MAIN APPLICATION */

.stApp {
    background: #F4F1EA;
    color: #26343A;
    font-family: 'Inter', 'Segoe UI', sans-serif;
}

.block-container {
    max-width: 1250px;
    padding-top: 2.5rem;
    padding-bottom: 3rem;
}

/* SIDEBAR */

section[data-testid="stSidebar"] {
    background: #172C35;
    border-right: 1px solid #30434A;
}

section[data-testid="stSidebar"] * {
    color: #F4F1EA;
}

section[data-testid="stSidebar"] .block-container {
    padding-top: 2rem;
}

/* BRAND */

.brand {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 8px 0 18px;
}

.brand-icon {
    background: #D6BD8B;
    color: #172C35;
    width: 42px;
    height: 42px;
    border-radius: 12px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 23px;
    font-weight: 700;
}

.brand-name {
    color: #F8F4EB;
    font-size: 19px;
    font-weight: 700;
    letter-spacing: 2px;
}

.brand-subtitle {
    color: #D6BD8B;
    font-size: 9px;
    letter-spacing: 1.5px;
}

/* SIDEBAR NAVIGATION */

.sidebar-label {
    color: #D6BD8B;
    font-size: 10px;
    letter-spacing: 2px;
    font-weight: 600;
}

section[data-testid="stSidebar"] [data-testid="stRadio"] > div {
    gap: 9px;
}

section[data-testid="stSidebar"] [data-testid="stRadio"] label {
    background: #203A43;
    border: 1px solid #304951;
    border-radius: 10px;
    padding: 10px 12px;
    transition: all 0.2s ease;
}

section[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
    background: #304951;
    border-color: #A58B5C;
}

section[data-testid="stSidebar"] [data-testid="stRadio"] label p {
    color: #F4F1EA !important;
    font-size: 13px;
}

section[data-testid="stSidebar"] [data-testid="stRadio"] div[role="radio"] {
    display: none;
}

/* SIDEBAR PROFILE */

.sidebar-profile {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 12px 5px;
}

.avatar {
    width: 38px;
    height: 38px;
    border-radius: 50%;
    background: #D6BD8B;
    color: #172C35;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 16px;
    font-weight: 700;
}

.profile-name {
    color: #FFFFFF;
    font-size: 13px;
    font-weight: 600;
}

.profile-department {
    color: #C4BDAF;
    font-size: 11px;
}

/* SIDEBAR BUTTONS */

section[data-testid="stSidebar"] .stButton button {
    background: #29434B;
    color: #F4F1EA;
    border: 1px solid #40565C;
    border-radius: 10px;
}

section[data-testid="stSidebar"] .stButton button:hover {
    background: #A58B5C;
    color: white;
}

/* HEADINGS */

h1, h2, h3 {
    color: #172C35 !important;
    font-weight: 600 !important;
    letter-spacing: -0.6px;
}

/* HERO BANNERS */

.login-hero,
.hero {
    background: linear-gradient(
        125deg,
        #172C35 0%,
        #29434B 100%
    );
    padding: 42px;
    border-radius: 18px;
    margin-bottom: 28px;
    border: 1px solid #3A5158;
}

.login-hero h1,
.hero h1 {
    color: #F7F3EA !important;
    font-size: 34px;
    font-weight: 600;
}

.login-hero p,
.hero p {
    color: #D6BD8B;
    font-size: 15px;
    line-height: 1.7;
}

/* DASHBOARD CARDS */

.stat-card {
    background: #FFFFFF;
    padding: 25px;
    border-radius: 16px;
    border: 1px solid #E8E1D5;
    box-shadow: 0 4px 16px rgba(23, 44, 53, 0.04);
    min-height: 125px;
}

.stat-card h2 {
    color: #172C35 !important;
    font-size: 25px;
    margin: 0 0 6px 0;
}

.stat-card p {
    color: #81796C;
    font-size: 13px;
    margin: 0;
}

/* BUTTONS */

.stButton > button,
.stFormSubmitButton > button {
    background: #172C35;
    color: #F8F4EB;
    border: 1px solid #172C35;
    border-radius: 9px;
    padding: 10px 18px;
    font-weight: 500;
    transition: all 0.2s ease;
}

.stButton > button:hover,
.stFormSubmitButton > button:hover {
    background: #A58B5C;
    color: #FFFFFF;
    border-color: #A58B5C;
}

/* INPUT FIELDS */

.stTextInput input,
.stTextArea textarea {
    background: #FFFFFF;
    border: 1px solid #DED7CB;
    border-radius: 9px;
    color: #26343A;
}

/* TABS */

.stTabs [data-baseweb="tab-list"] {
    gap: 15px;
    border-bottom: 1px solid #DDD5C8;
}

.stTabs [data-baseweb="tab"] {
    color: #81796C;
}

.stTabs [aria-selected="true"] {
    color: #172C35 !important;
}

/* CHAT MESSAGES */

[data-testid="stChatMessage"] {
    background: #FFFFFF;
    border: 1px solid #E8E1D5;
    border-radius: 14px;
    padding: 14px;
    margin-bottom: 12px;
}

[data-testid="stChatMessage"],
[data-testid="stChatMessage"] p,
[data-testid="stChatMessage"] li,
[data-testid="stChatMessage"] span,
[data-testid="stChatMessage"] div {
    color: #26343A !important;
}

/* PROGRESS BAR */

.stProgress > div > div > div > div {
    background: #A58B5C;
}

/* DIVIDERS */

hr {
    border-color: #DED7CB;
}

/* FOOTER */

.footer {
    color: #81796C;
    text-align: center;
    font-size: 12px;
    padding: 20px;
}

</style>
""",
    unsafe_allow_html=True,
)


# ==================================================
# 3. SESSION STATE
# ==================================================

PAGES = [
    "Dashboard",
    "Document Checklist",
    "Onboarding Assistant",
    "Employee Profile",
]

PAGE_LABELS = {
    "Dashboard": "⌂   Overview",
    "Document Checklist": "▤   Documents",
    "Onboarding Assistant": "✧   AI Assistant",
    "Employee Profile": "◉   My Profile",
}

if "employee" not in st.session_state:
    st.session_state.employee = None

if "messages" not in st.session_state:
    st.session_state.messages = []

if "current_page" not in st.session_state or st.session_state.current_page not in PAGES:
    st.session_state.current_page = "Dashboard"

if "pending_question" not in st.session_state:
    st.session_state.pending_question = None

if "doc_seed_employee_id" not in st.session_state:
    st.session_state.doc_seed_employee_id = None


# ==================================================
# 4. FAQ CHATBOT
# ==================================================


def get_faq_answer(question):
    question = question.lower().strip()

    keywords = {
        "joining documents": [
            "document", "documents", "certificate",
            "identity proof", "address proof",
            "joining paperwork", "what should i submit",
            "what do i need to submit",
        ],

        "first day": [
            "first day", "joining day", "orientation",
            "joining formalities", "how do i join",
            "how to join", "what do i do now",
            "what should i do now", "next step",
            "what happens next", "start onboarding",
            "new employee", "new joiner",
        ],

        "leave policy": [
            "leave", "holiday", "vacation",
        ],

        "employee id": [
            "employee id", "id card", "identity card",
        ],

        "it support": [
            "laptop", "password", "email", "wifi",
            "network", "software", "it support",
        ],

        "working hours": [
            "working hours", "office timings",
            "work timings", "attendance",
        ],

        "payroll": [
            "salary", "payslip", "payroll",
        ],
    }

    for topic, words in keywords.items():
        if any(word in question for word in words):
            return KNOWLEDGE_BASE.get(
                topic,
                "Please contact HR for verified information.",
            )

    return (
        "I don't have verified information about this topic. "
        "Please contact HR for accurate guidance."
    )

# 
# ==================================================
# 5. GEMINI AI ASSISTANT
# ==================================================


def get_ai_answer(question, previous_messages):

    question_lower = question.strip().lower()
    question_lower = re.sub(
        r"(.)\1{2,}", r"\1\1", question_lower
    )

    # 1. HANDLE GREETINGS
    greetings = [
        "hi", "hii", "hello", "hey",
        "hi there", "hello there",
        "good morning", "good afternoon",
        "good evening"
    ]

    if question_lower in greetings:
        return (
            "Hello! 😊 Welcome to NOVA. "
            "I'm happy to help with your employee onboarding. "
            "You can ask about joining formalities, documents, "
            "employee ID, leave guidance or IT support. "
            "What would you like to know?"
        )

    # 2. HANDLE CASUAL CONVERSATION
    if question_lower in ["how are you", "how are you doing"]:
        return (
            "I'm doing great, thank you for asking! 😊 "
            "I'm here to make your onboarding journey easier. "
            "How can I help you today?"
        )

    # 3. CHECK VERIFIED FAQ KNOWLEDGE FIRST
    faq_answer = get_faq_answer(question)

    fallback_message = (
        "I don't have verified information about this topic. "
        "Please contact HR for accurate guidance."
    )

    if faq_answer != fallback_message:
        return faq_answer

    # 4. CHECK GEMINI CONNECTION
    if client is None:
        return fallback_message

    # 5. BUILD CONVERSATION HISTORY
    conversation = []

    for message in previous_messages[-8:]:
        role = (
            "Employee"
            if message["role"] == "user"
            else "Assistant"
        )
        conversation.append(
            f"{role}: {message['content']}"
        )

    conversation.append(f"Employee: {question}")
    conversation_text = "\n".join(conversation)

    # 6. GEMINI PROMPT
    prompt = f"""
You are NOVA, a friendly and professional
Employee Onboarding Assistant.

Your purpose is to help employees understand
their onboarding journey and workplace procedures.

APPROVED KNOWLEDGE BASE:

{KNOWLEDGE_BASE}

CONVERSATION HISTORY:

{conversation_text}

INSTRUCTIONS:

1. Understand the meaning and intent of the employee's question.
2. Respond naturally, politely and conversationally.
3. Understand different ways of asking the same onboarding question.
4. Use the approved knowledge base for company-specific answers.
5. For general onboarding guidance, explain the relevant
   information available in the knowledge base.
6. Never invent company policies, procedures or benefits.
7. Never guess salary, attendance or leave rules.
8. If verified information is unavailable, direct the employee
   to HR or the appropriate department.
9. Do not claim to have completed any HR operation.
10. Keep answers clear, helpful and concise.
11. For unrelated questions, politely explain your purpose.

Answer the latest employee question.
"""

    # 7. GENERATE GEMINI RESPONSE
    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
        )

        answer = response.text

        if answer and answer.strip():
            return answer.strip()

        return fallback_message

    except Exception as e:
        print("Gemini API Error:", e)
        return fallback_message



# ==================================================
# 6. LOGIN AND REGISTRATION
# ==================================================

if st.session_state.employee is None:
    st.markdown(
        """
        <div class="login-hero">
            <p style="letter-spacing: 3px; font-size: 11px;">
                YOUR EMPLOYEE EXPERIENCE
            </p>
            <h1>A better beginning starts here.</h1>
            <p>
                Your onboarding journey, resources and support
                are all in one place.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    login_tab, register_tab = st.tabs([
        "🔐 Employee Login",
        "📝 New Employee Registration",
    ])

    # --------------------------------------------------
    # LOGIN TAB
    # --------------------------------------------------
    with login_tab:
        st.subheader("Welcome back")
        st.caption("Sign in to access your employee portal.")

        with st.form("login_form"):
            email = st.text_input("Email Address")
            password = st.text_input("Password", type="password")
            login_button = st.form_submit_button(
                "Login",
                use_container_width=True,
            )

        if login_button:
            if not email.strip() or not password:
                st.error("Please enter your email and password.")
            else:
                employee = login_employee(email.strip(), password)
                if employee:
                    st.session_state.employee = employee
                    st.session_state.doc_seed_employee_id = None
                    st.session_state.messages = [
                        {
                            "role": "assistant",
                            "content": (
                                f"Hello {employee['name']}! 👋 "
                                "Welcome to your onboarding assistant. "
                                "How can I help you today?"
                            ),
                        }
                    ]
                    st.session_state.current_page = "Dashboard"
                    st.rerun()
                else:
                    st.error("Invalid email or password.")

    # --------------------------------------------------
    # REGISTRATION TAB
    # --------------------------------------------------
    with register_tab:
        st.subheader("Create your employee account")
        st.caption("Enter your details to get started.")

        with st.form("registration_form"):
            name = st.text_input("Full Name")
            registration_email = st.text_input("Email Address")
            department = st.selectbox(
                "Department",
                [
                    "Information Technology",
                    "Human Resources",
                    "Finance",
                    "Marketing",
                    "Operations",
                    "Sales",
                    "Other",
                ],
            )
            registration_password = st.text_input(
                "Create Password",
                type="password",
            )
            confirm_password = st.text_input(
                "Confirm Password",
                type="password",
            )
            register_button = st.form_submit_button(
                "Register Employee",
                use_container_width=True,
            )

        if register_button:
            if (
                not name.strip()
                or not registration_email.strip()
                or not registration_password
                or not confirm_password
            ):
                st.error("Please complete all required fields.")
            elif not re.fullmatch(
                r"[^@\s]+@[^@\s]+\.[^@\s]+",
                registration_email.strip(),
            ):
                st.error("Please enter a valid email address.")
            elif len(registration_password) < 8:
                st.error("Password must contain at least 8 characters.")
            elif registration_password != confirm_password:
                st.error("Passwords do not match.")
            else:
                success, message = register_employee(
                    name.strip(),
                    registration_email.strip(),
                    department,
                    registration_password,
                )
                if success:
                    st.success(
                        "Registration successful! Please go to the Login tab."
                    )
                else:
                    st.error(message)

    st.stop()


# ==================================================
# 7. LOGGED-IN EMPLOYEE
# ==================================================

employee = st.session_state.employee


# ==================================================
# 8. SIDEBAR NAVIGATION
# ==================================================

with st.sidebar:
    st.html(
        """
        <div class="brand">
            <div class="brand-icon">N</div>
            <div>
                <div class="brand-name">NOVA</div>
                <div class="brand-subtitle">EMPLOYEE EXPERIENCE</div>
            </div>
        </div>
        """
    )

    st.divider()

    st.html('<p class="sidebar-label">WORKSPACE</p>')

    selected_page = st.radio(
        "Navigation",
        PAGES,
        index=PAGES.index(st.session_state.current_page),
        format_func=lambda x: PAGE_LABELS[x],
        label_visibility="collapsed",
    )

    if selected_page != st.session_state.current_page:
        st.session_state.current_page = selected_page
        st.rerun()

    page = st.session_state.current_page

    st.divider()

    safe_employee_name = html.escape(str(employee["name"]))
    safe_department = html.escape(str(employee["department"]))
    employee_initial = html.escape(str(employee["name"])[:1].upper())

    st.html(
        f"""
        <div class="sidebar-profile">
            <div class="avatar">{employee_initial}</div>
            <div>
                <div class="profile-name">{safe_employee_name}</div>
                <div class="profile-department">{safe_department}</div>
            </div>
        </div>
        """
    )

    st.write("")

    if client:
        st.caption("● NOVA CONNECTED")
    else:
        st.caption("● FAQ ASSISTANT MODE")
        if gemini_error:
            st.caption("Gemini initialization failed.")

    st.divider()

    if st.button("↪ Sign out", use_container_width=True):
        st.session_state.employee = None
        st.session_state.messages = []
        st.session_state.pending_question = None
        st.session_state.doc_seed_employee_id = None
        st.session_state.current_page = "Dashboard"
        st.rerun()


# ==================================================
# 9. DASHBOARD
# ==================================================

if page == "Dashboard":
    safe_name = html.escape(str(employee["name"]))
    safe_dept = html.escape(str(employee["department"]))

    st.markdown(
        f"""
        <div class="hero">
            <p style="letter-spacing: 3px; font-size: 11px;">
                ONBOARDING OVERVIEW
            </p>
            <h1>Welcome back, {safe_name}.</h1>
            <p>
                Department: {safe_dept} · Track your joining paperwork
                and get verified onboarding answers in one place.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    documents = get_document_status(employee["id"])
    submitted_count = sum(1 for _, status in documents if status)
    total_documents = len(documents)
    progress = submitted_count / total_documents if total_documents > 0 else 0

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown(
            f"""
            <div class="stat-card">
                <h2>{submitted_count} / {total_documents}</h2>
                <p>Documents Submitted</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col2:
        st.markdown(
            f"""
            <div class="stat-card">
                <h2>{int(progress * 100)}%</h2>
                <p>Onboarding Completion</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col3:
        ai_status = "Nova AI" if client else "FAQ Mode"
        st.markdown(
            f"""
            <div class="stat-card">
                <h2>{ai_status}</h2>
                <p>Assistant Status</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.write("")
    st.subheader("Document Progress")
    st.progress(progress)

    st.divider()
    st.subheader("Quick Actions")

    action_col1, action_col2 = st.columns(2)
    with action_col1:
        if st.button("Open Document Checklist", use_container_width=True):
            st.session_state.current_page = "Document Checklist"
            st.rerun()
    with action_col2:
        if st.button("Ask NOVA AI Assistant", use_container_width=True):
            st.session_state.current_page = "Onboarding Assistant"
            st.rerun()


# ==================================================
# 10. DOCUMENT CHECKLIST
# ==================================================

elif page == "Document Checklist":
    st.title("📄 Employee Document Checklist")
    st.write("Track your joining document submission progress.")

    employee_id = employee["id"]
    documents = get_document_status(employee_id)

    if st.session_state.doc_seed_employee_id != employee_id:
        for document_name, submitted in documents:
            checkbox_key = f"doc_{employee_id}_{document_name}"
            st.session_state[checkbox_key] = bool(submitted)
        st.session_state.doc_seed_employee_id = employee_id

    submitted_count = sum(1 for _, status in documents if status)
    total_documents = len(documents)
    progress = submitted_count / total_documents if total_documents > 0 else 0

    st.subheader("Your Submission Progress")
    st.progress(progress)
    st.write(f"**{submitted_count} of {total_documents} documents submitted**")

    st.divider()

    st.subheader("Required Documents")
    st.caption(
        "These are sample documents for this academic project. "
        "Actual requirements must be confirmed with HR."
    )

    for document_name, submitted in documents:
        checkbox_key = f"doc_{employee_id}_{document_name}"
        if checkbox_key not in st.session_state:
            st.session_state[checkbox_key] = bool(submitted)
        st.checkbox(document_name, key=checkbox_key)

    st.write("")

    if st.button("💾 Save Document Progress", use_container_width=True):
        for document_name, _ in documents:
            checkbox_key = f"doc_{employee_id}_{document_name}"
            checked = bool(st.session_state.get(checkbox_key, False))
            update_document_status(employee_id, document_name, checked)

        st.success("Document progress saved successfully!")
        st.rerun()


# ==================================================
# 11. ONBOARDING ASSISTANT
# ==================================================

elif page == "Onboarding Assistant":
    st.title("✧ NOVA AI Assistant")
    st.write("Your personal assistant for onboarding-related questions.")
    st.caption(
        "Ask about documents, leave, employee ID, payroll and IT support."
    )

    if client:
        st.success("Nova AI is ready to assist you.")
    else:
        st.info(
            "Using the built-in FAQ assistant because "
            "Nova AI is currently unavailable."
        )

    st.divider()

    st.subheader("Suggested Questions")
    suggestions = [
        "What documents are required?",
        "What happens on my first day?",
        "How can I apply for leave?",
        "How do I get my employee ID?",
        "How do I contact IT support?",
        "Who can help me with payroll?",
    ]

    suggestion_columns = st.columns(2)
    for index, question in enumerate(suggestions):
        with suggestion_columns[index % 2]:
            if st.button(
                question,
                key=f"suggestion_{index}",
                use_container_width=True,
            ):
                st.session_state.pending_question = question
                st.rerun()

    st.divider()

    # ------------------------------------------
    # DOCUMENT UPLOAD
    # ------------------------------------------
    st.subheader("📎 Upload Onboarding Documents")
    st.caption(
        "Attach a document if you need help identifying or discussing it. "
        "Do not upload sensitive personal information in this demo."
    )
    uploaded_file = st.file_uploader(
        "Choose a file",
        type=["pdf", "docx", "png", "jpg", "jpeg"],
        key="nova_document_upload",
    )
    if uploaded_file is not None:
        if uploaded_file.size > 5 * 1024 * 1024:
            st.error("File is too large. Maximum allowed size is 5 MB.")
        else:
            st.success(f"File selected: {uploaded_file.name}")
            st.caption(
                "Your file is selected in this session. "
                "It has not been verified or permanently stored."
            )

    st.divider()

    # ------------------------------------------
    # CHAT HISTORY WITH VOICE OUTPUT
    # ------------------------------------------
    for index, message in enumerate(st.session_state.messages):
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message["role"] == "assistant":
                safe_text = json.dumps(message["content"])
                st.components.v1.html(
                    f"""
                    <button id="tts-btn-{index}" onclick='
                        window.speechSynthesis.cancel();
                        const text = {safe_text};
                        const speech = new SpeechSynthesisUtterance(text);
                        speech.lang = "en-IN";
                        speech.rate = 1;
                        window.speechSynthesis.speak(speech);
                    ' style="
                        background:#172C35;
                        color:#F8F4EB;
                        border:none;
                        border-radius:8px;
                        padding:8px 14px;
                        cursor:pointer;
                    ">
                        🔊 Listen to Response
                    </button>
                    """,
                    height=45,
                )

    user_question = st.chat_input("Ask your onboarding question...")

    if st.session_state.pending_question:
        user_question = st.session_state.pending_question
        st.session_state.pending_question = None

    if user_question:
        previous_messages = st.session_state.messages.copy()
        st.session_state.messages.append(
            {"role": "user", "content": user_question}
        )

        with st.chat_message("user"):
            st.markdown(user_question)

        with st.chat_message("assistant"):
            with st.spinner("NOVA is preparing your answer..."):
                try:
                    answer = get_ai_answer(user_question, previous_messages)
                    st.markdown(answer)
                except Exception:
                    answer = (
                        "I'm sorry, I couldn't connect to the AI "
                        "service right now. Please try again later. "
                        "For immediate guidance, please contact HR."
                    )
                    st.error(answer)

        st.session_state.messages.append(
            {"role": "assistant", "content": answer}
        )
        st.rerun()

    # ------------------------------------------
    # CHATBOT FEEDBACK
    # ------------------------------------------
    st.divider()
    st.subheader("⭐ Rate Your NOVA Experience")
    st.caption(
        "Your feedback helps us improve the employee onboarding assistant."
    )

    with st.form("chatbot_feedback_form", clear_on_submit=True):
        rating = st.select_slider(
            "How helpful was NOVA?",
            options=[1, 2, 3, 4, 5],
            value=5,
            format_func=lambda x: "⭐" * x,
        )
        comments = st.text_area(
            "Additional comments (optional)",
            placeholder="Tell us what went well or what could be improved...",
        )
        feedback_submit = st.form_submit_button(
            "Submit Feedback",
            use_container_width=True,
        )

    if feedback_submit:
        success = save_chatbot_feedback(
            employee["id"],
            int(rating),
            comments,
        )
        if success:
            st.success("Thank you! Your feedback has been saved.")
        else:
            st.error("Could not save your feedback. Please try again.")

    # ------------------------------------------
    # HELP AND HR SUPPORT
    # ------------------------------------------
    st.divider()
    st.subheader("❓ Need More Help?")
    st.write(
        "NOVA can help with general onboarding questions. "
        "For company-specific policies, approvals or personal concerns, "
        "please contact your HR department."
    )
    with st.expander("View Help and Support"):
        st.markdown(
            """
            **How can HR help you?**
            - Employee ID and joining formalities
            - Document verification
            - Leave and attendance queries
            - Payroll and salary-related questions
            - Other onboarding concerns

            **Need assistance?**
            Please contact your organization's HR department
            through its official communication channel.
            """
        )

    st.write("")

    if st.button("Clear Chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()


# ==================================================
# 12. EMPLOYEE PROFILE
# ==================================================

elif page == "Employee Profile":
    st.title("👤 Employee Profile")
    st.write("View your registered employee information.")

    st.divider()

    st.subheader("Personal Information")
    st.write("**Employee ID:**", employee["id"])
    st.write("**Full Name:**", employee["name"])
    st.write("**Email:**", employee["email"])
    st.write("**Department:**", employee["department"])

    st.divider()

    st.info(
        "Your profile information is stored in the local "
        "SQLite employee database."
    )


# ==================================================
# 13. FOOTER
# ==================================================

st.divider()

st.markdown(
    """
    <div class="footer">
        NOVA | Employee Onboarding Portal
        <br>
        Built using Python, Streamlit, SQLite and Google Gemini
    </div>
    """,
    unsafe_allow_html=True,
)
