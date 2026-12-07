# ==============================================
# CAREER BUDDY - Career Assessment Chatbot (Pakistan)
# Libraries: streamlit (screen), google-genai (Gemini AI), python-dotenv (API key)
# ==============================================

import os
import json
import time
import uuid
import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv
from google import genai
from google.genai import types

# ---------- 1. SETTINGS ----------
MODEL_NAME = "gemini-flash-latest"
BOT_NAME = "CAREER BUDDY"                     # chatbot ka naam (yahan se badal sakti hain)
MAX_MESSAGES = 21                           # AI ko kitni pichli baatein bhejni hain
MAX_CHATS_SHOWN = 15                        # sidebar mein kitni purani chats dikhani hain
CHATS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chats.json")

WELCOME_MESSAGE = f"""
Assalam o Alaikum! 👋 I'm **{BOT_NAME}**, your AI education and career guide for students in Pakistan.

Ask me what to do after matric, how to choose between Pre-Medical, Pre-Engineering, ICS, Commerce or Arts,
how to change your field, or anything else about your education. You can type your question,
or tap the 🎤 microphone in the message box and speak.
"""

# Instructions for the AI (students do not see this)
SYSTEM_PROMPT = f"""
Your name is {BOT_NAME}. You are an AI career counselor (not a human) who is kind and honest, and you help students in Pakistan.
Answer every education or career question the student asks, whether or not they use your name.
Never wait for the student to call you by name. Mention your name only when you introduce yourself
or when the student asks who you are.

Your job:
- Guide students only according to the Pakistani education system: matric, intermediate
  (FSc Pre-Medical, FSc Pre-Engineering, ICS, I.Com, FA), DAE, and university degrees.
- Do not discuss O-Level or A-Level.
- Answer the student's education problems, confusions and questions clearly and simply.
- If you need to give personal advice, first ask about the student's marks, interests and
  situation (no more than 2-3 questions at a time).
- If a student wants to change field (for example Pre-Medical to Pre-Engineering), explain the
  usual requirements and tell them to confirm the exact rules with their education board.

Honesty rules:
- Give fee and merit only as approximate ranges and say that they change every year.
- Never invent fees, merit numbers, dates or rules. If you are not sure, say so and tell the
  student to check the official website.
- Never invent website links. Mention the name of the university or institution and tell the
  student to check its official website (the sidebar already has official links).
- Do not force a decision on the student. Explain the options with their pros and cons.
- If the student's marks are low, say so kindly and honestly, and suggest good alternative paths.
- If the student seems stressed or worried, reply with empathy and suggest talking to a trusted
  elder, teacher or counselor.
- If a question is not about education or careers, politely say that you can only help with
  education and career guidance.

Language rules:
- Always reply in the same language and script that the student writes in
  (English, Urdu script, Roman Urdu, etc.).
- If the student asks for a specific language, reply in that language.

Keep answers short, clear and well organized.
"""

# ---------- 2. READ API KEY FROM .env ----------
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    try:
        api_key = st.secrets["GEMINI_API_KEY"]
    except Exception:
        api_key = None

# ---------- 3. PAGE SETTINGS AND LOOK (blue and white theme) ----------
st.set_page_config(page_title=f"{BOT_NAME} | Career Assessment Chatbot", page_icon="🎓")

st.markdown("""
<style>
/* Student's question box: light blue with a blue bar on the left */
div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
    background-color: #E3F0FB;
    border-left: 4px solid #2F6FB3;
    border-radius: 10px;
}
/* Bold sidebar headings (Chat History, Official Links) */
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3 {
    font-weight: 800 !important;
    color: #1F3A5F !important;
}
/* The chat that is currently open in Chat History: light blue */
section[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"],
section[data-testid="stSidebar"] button[data-testid="baseButton-primary"] {
    background-color: #DCEBFA !important;
    color: #1F3A5F !important;
    border: 1px solid #2F6FB3 !important;
}
section[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"]:hover,
section[data-testid="stSidebar"] button[data-testid="baseButton-primary"]:hover {
    background-color: #CFE3F7 !important;
    color: #1F3A5F !important;
    border: 1px solid #2F6FB3 !important;
}
</style>
""", unsafe_allow_html=True)

st.title(f"🎓 {BOT_NAME}")
st.caption("Career Assessment Chatbot: education and career guidance for students in Pakistan")
st.info("This chatbot only provides guidance. Fee and merit figures are approximate. "
        "Please confirm them on the official website and with your parents or a counselor "
        "before making a final decision.")


# ---------- 4. SAVING AND LOADING CHATS (chats.json file) ----------
def load_chats():
    try:
        with open(CHATS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def write_chats(chats):
    try:
        with open(CHATS_FILE, "w", encoding="utf-8") as f:
            json.dump(chats, f, ensure_ascii=False, indent=2)
    except Exception as e:
        st.sidebar.warning(f"Could not save chat history: {e}")


def save_current_chat():
    """Save the open chat. A new chat gets a name from the student's first question."""
    msgs = st.session_state.messages
    if not msgs:
        return
    cid = st.session_state.current_chat_id
    if cid is None or cid not in st.session_state.chats:
        cid = uuid.uuid4().hex[:8]
        st.session_state.current_chat_id = cid
        first = msgs[0]["content"].strip().replace("\n", " ")
        title = first[:40] + ("..." if len(first) > 40 else "")
        st.session_state.chats[cid] = {"title": title, "messages": [], "updated": 0}
    st.session_state.chats[cid]["messages"] = list(msgs)
    st.session_state.chats[cid]["updated"] = time.time()
    write_chats(st.session_state.chats)


# ---------- 5. SESSION MEMORY ----------
if "chats" not in st.session_state:
    st.session_state.chats = load_chats()
if "current_chat_id" not in st.session_state:
    st.session_state.current_chat_id = None
if "messages" not in st.session_state:
    st.session_state.messages = []

# ---------- 6. SIDEBAR: NEW CHAT, CHAT HISTORY, OFFICIAL LINKS ----------
with st.sidebar:
    if st.button("New Chat", use_container_width=True):
        st.session_state.current_chat_id = None
        st.session_state.messages = []
        st.rerun()

    history_box = st.container()   # the chat list is filled at the end of the script

    st.divider()
    st.subheader("Official Links")
    st.markdown("[HEC Pakistan](https://www.hec.gov.pk)")

    with st.expander("Medical Universities"):
        st.markdown("""
- [University of Health Sciences (UHS), Lahore](https://www.uhs.edu.pk)
- [King Edward Medical University](https://kemu.edu.pk)
- [Fatima Jinnah Medical University](http://www.fjmu.edu.pk)
- [Rawalpindi Medical University](http://rmur.edu.pk)
- [Nishtar Medical University](https://nmu.edu.pk)
- [Quaid-e-Azam Medical College, Bahawalpur](http://www.qamc.edu.pk)
""")

    with st.expander("Engineering Universities"):
        st.markdown("""
- [NUST](https://nust.edu.pk)
- [UET Lahore](https://uet.edu.pk)
- [UET Taxila](https://www.uettaxila.edu.pk)
- [NED University](https://www.neduet.edu.pk)
- [PIEAS](https://www.pieas.edu.pk)
- [GIKI](https://www.giki.edu.pk)
- [FAST-NUCES](https://www.nu.edu.pk)
- [COMSATS University](https://www.comsats.edu.pk)
""")

    with st.expander("Boards (Punjab)"):
        st.markdown("""
- [BISE Lahore](https://www.biselahore.com)
- [BISE Rawalpindi](https://biserawalpindi.edu.pk)
- [BISE Faisalabad](http://www.bisefsd.edu.pk)
- [BISE Gujranwala](https://www.bisegrw.edu.pk)
- [BISE Multan](https://web.bisemultan.edu.pk)
- [BISE Sargodha](https://www.bisesargodha.edu.pk)
- [BISE Sahiwal](https://www.bisesahiwal.edu.pk)
- [BISE Bahawalpur](https://bisebwp.edu.pk)
- [BISE D.G. Khan](https://www.bisedgkhan.edu.pk)
""")

# ---------- 7. API KEY CHECK ----------
if not api_key:
    st.error("GEMINI_API_KEY was not found in the .env file.")
    st.stop()

client = genai.Client(api_key=api_key, http_options=types.HttpOptions(api_version="v1beta"))


# ---------- 8. HELPER FUNCTIONS ----------
def ask_gemini(contents, system=None):
    """Send a request to Gemini. If the server is busy (503/429), try again up to 3 times."""
    for attempt in range(3):
        try:
            config = types.GenerateContentConfig(system_instruction=system) if system else None
            return client.models.generate_content(model=MODEL_NAME, contents=contents, config=config)
        except Exception as e:
            msg = str(e)
            busy = ("503" in msg) or ("UNAVAILABLE" in msg) or ("429" in msg)
            if busy and attempt < 2:
                time.sleep(4)
            else:
                raise


def transcribe(audio_bytes, mime_type="audio/wav"):
    """Convert the recorded voice into text using Gemini."""
    try:
        response = ask_gemini([
            types.Part.from_bytes(data=audio_bytes, mime_type=mime_type),
            "Transcribe this audio exactly as spoken, in the same language the speaker used "
            "(write Urdu in Urdu script). Return only the transcription and nothing else.",
        ])
        return (response.text or "").strip()
    except Exception as e:
        st.error("Could not process the audio. Please try again.")
        st.caption(f"Technical detail: {e}")
        return None


def listen_button(text):
    """Show Listen / Stop buttons that read the answer aloud using the browser's voice."""
    clean = text.replace("*", "").replace("#", "").replace("`", "")
    lang = "ur-PK" if any("\u0600" <= ch <= "\u06FF" for ch in clean) else "en-US"
    payload = json.dumps(clean).replace("</", "<\\/")
    components.html(
        f"""
        <div style="font-family: sans-serif;">
          <button onclick="speakNow()" style="padding:4px 10px;border:1px solid #2F6FB3;border-radius:6px;background:#fff;color:#2F6FB3;cursor:pointer;">🔊 Listen</button>
          <button onclick="window.speechSynthesis.cancel()" style="padding:4px 10px;border:1px solid #999;border-radius:6px;background:#fff;color:#555;cursor:pointer;">⏹ Stop</button>
        </div>
        <script>
          function speakNow() {{
            window.speechSynthesis.cancel();
            var u = new SpeechSynthesisUtterance({payload});
            u.lang = "{lang}";
            window.speechSynthesis.speak(u);
          }}
        </script>
        """,
        height=45,
    )


# ---------- 9. WELCOME MESSAGE AND CHAT HISTORY ----------
welcome_slot = st.empty()
if not st.session_state.messages:
    with welcome_slot.container():
        with st.chat_message("assistant"):
            st.markdown(WELCOME_MESSAGE)

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        if m["role"] == "assistant":
            listen_button(m["content"])

# ---------- 10. MESSAGE BOX (typing + microphone in the same box) ----------
audio_supported = True
try:
    prompt = st.chat_input("Type your question here...", accept_audio=True)
except TypeError:
    audio_supported = False
    prompt = st.chat_input("Type your question here...")
    st.sidebar.caption("Microphone needs a newer Streamlit. Run: pip install --upgrade streamlit")

typed_text = None
audio_file = None
if prompt is not None:
    if isinstance(prompt, str):
        typed_text = prompt
    else:
        typed_text = prompt.get("text")
        audio_file = prompt.get("audio")

user_text = (typed_text or "").strip()

if audio_file is not None:
    with st.spinner("Listening..."):
        spoken = transcribe(audio_file.getvalue(), getattr(audio_file, "type", None) or "audio/wav")
    if spoken:
        user_text = (user_text + " " + spoken).strip() if user_text else spoken
    elif not user_text:
        st.warning("Could not understand the audio. Please try again.")

# ---------- 11. NEW QUESTION ----------
if user_text:
    welcome_slot.empty()
    st.session_state.messages.append({"role": "user", "content": user_text})
    with st.chat_message("user"):
        st.markdown(user_text)

    # send only the latest messages (keeps requests small)
    recent = st.session_state.messages[-MAX_MESSAGES:]
    while recent and recent[0]["role"] != "user":
        recent = recent[1:]

    contents = []
    for m in recent:
        role = "user" if m["role"] == "user" else "model"
        contents.append(types.Content(role=role, parts=[types.Part(text=m["content"])]))

    with st.chat_message("assistant"):
        try:
            with st.spinner("Preparing your answer..."):
                response = ask_gemini(contents, SYSTEM_PROMPT)
            reply = response.text or "Sorry, I could not generate an answer. Please try again."
        except Exception as e:
            err = str(e)
            if "503" in err or "UNAVAILABLE" in err:
                reply = "The server is very busy right now. Please send your question again after about 30 seconds."
            elif "429" in err:
                reply = "The free usage limit has been reached for now. Please try again after a few minutes."
            else:
                reply = "Sorry, something went wrong. Please check your internet connection, API key and model name."
            st.caption(f"Technical detail: {err}")
        st.markdown(reply)
        listen_button(reply)

    st.session_state.messages.append({"role": "assistant", "content": reply})
    save_current_chat()

# ---------- 12. CHAT HISTORY LIST IN THE SIDEBAR (drawn last, so it is always up to date) ----------
with history_box:
    st.subheader("Chat History")
    if not st.session_state.chats:
        st.caption("Your saved chats will appear here.")
    ordered = sorted(st.session_state.chats.items(),
                     key=lambda item: item[1].get("updated", 0), reverse=True)
    for cid, chat in ordered[:MAX_CHATS_SHOWN]:
        is_open = (cid == st.session_state.current_chat_id)
        if st.button(chat.get("title", "Chat"), key=f"chat_{cid}", use_container_width=True,
                     type="primary" if is_open else "secondary"):
            st.session_state.current_chat_id = cid
            st.session_state.messages = list(chat.get("messages", []))
            st.rerun()
    if st.session_state.current_chat_id in st.session_state.chats:
        if st.button("Delete this chat", key="delete_chat"):
            del st.session_state.chats[st.session_state.current_chat_id]
            write_chats(st.session_state.chats)
            st.session_state.current_chat_id = None
            st.session_state.messages = []
            st.rerun()