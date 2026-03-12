
import streamlit as st
import ollama
import random
import json
import os
import hashlib
import speech_recognition as sr
from datetime import datetime

# -------------------------------
# PAGE CONFIG
# -------------------------------
st.set_page_config(page_title="WriterBuddy", layout="wide")

USER_FILE = "users.json"

def get_user_data_file(username):
    return f"stories_{username}.json"

# -------------------------------
# USER MANAGEMENT
# -------------------------------
def load_users():
    if os.path.exists(USER_FILE):
        with open(USER_FILE, "r") as f:
            return json.load(f)
    return {}

def save_users(users):
    with open(USER_FILE, "w") as f:
        json.dump(users, f)

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# -------------------------------
# LOAD & SAVE USER STORIES
# -------------------------------
def load_stories(username):
    data_file = get_user_data_file(username)
    if os.path.exists(data_file):
        with open(data_file, "r") as f:
            return json.load(f)
    return {}

def save_stories():
    if "username" in st.session_state:
        data_file = get_user_data_file(st.session_state.username)
        with open(data_file, "w") as f:
            json.dump(st.session_state.stories, f)

# -------------------------------
# SESSION STATE
# -------------------------------
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if "username" not in st.session_state:
    st.session_state.username = None

if "auth_mode" not in st.session_state:
    st.session_state.auth_mode = "Login"

if st.session_state.authenticated:
    if "stories" not in st.session_state:
        st.session_state.stories = load_stories(st.session_state.username)
else:
    st.session_state.stories = {}

if "current_story" not in st.session_state:
    st.session_state.current_story = None

if "genre" not in st.session_state:
    st.session_state.genre = "Fantasy"

if "response_length" not in st.session_state:
    st.session_state.response_length = "Medium"

if "pending_input" not in st.session_state:
    st.session_state.pending_input = ""

if "characters" not in st.session_state:
    st.session_state.characters = []

# -------------------------------
# GENRE BACKGROUND IMAGES
# -------------------------------
def apply_theme(genre):

    backgrounds = {
        "Fantasy": "https://images.unsplash.com/photo-1518709268805-4e9042af9f23?q=80&w=2600&auto=format&fit=crop",
        "Horror": "https://images.unsplash.com/photo-1509248961158-e54f6934749c?q=80&w=2600&auto=format&fit=crop",
        "Romance": "https://images.unsplash.com/photo-1516589178581-6cd7833ae3b2?q=80&w=2600&auto=format&fit=crop",
        "Sci-Fi": "https://images.unsplash.com/photo-1446776811953-b23d57bd21aa?q=80&w=2600&auto=format&fit=crop",
        "Thriller": "https://images.unsplash.com/photo-1478720568477-152d9b164e26?q=80&w=2600&auto=format&fit=crop"
    }

    bg = backgrounds.get(genre)

    st.markdown(f"""
        <style>
        .stApp {{
            background: linear-gradient(rgba(0,0,0,0.5), rgba(0,0,0,0.5)), url("{bg}");
            background-size: cover;
            background-position: center;
            background-attachment: fixed;
        }}

        /* Glassmorphism for the main container */
        .block-container {{
            background: rgba(255, 255, 255, 0.1);
            backdrop-filter: blur(15px);
            -webkit-backdrop-filter: blur(15px);
            border: 1px solid rgba(255, 255, 255, 0.2);
            padding: 40px;
            border-radius: 20px;
            color: white;
            box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
            margin-top: 50px;
        }}

        /* Sidebar Glassmorphism */
        [data-testid="stSidebar"] {{
            background: rgba(0, 0, 0, 0.4);
            backdrop-filter: blur(20px);
            -webkit-backdrop-filter: blur(20px);
            border-right: 1px solid rgba(255, 255, 255, 0.1);
        }}

        [data-testid="stSidebar"] * {{
            color: white !important;
        }}

        [data-testid="stSidebar"] .stButton>button {{
            background: rgba(255, 255, 255, 0.1);
            border: 1px solid rgba(255, 255, 255, 0.2);
            width: 100%;
        }}

        [data-testid="stSidebar"] .stButton>button:hover {{
            background: rgba(255, 255, 255, 0.2);
            border: 1px solid rgba(255, 255, 255, 0.4);
        }}

        h1, h2, h3, p, span, label {{
            color: white !important;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.5);
        }}

        .stButton>button {{
            background: linear-gradient(135deg, #6e8efb, #a777e3);
            color: white;
            border: none;
            border-radius: 12px;
            padding: 10px 24px;
            font-weight: 600;
            transition: all 0.3s ease;
            box-shadow: 0 4px 15px rgba(0,0,0,0.2);
        }}

        .stButton>button:hover {{
            transform: translateY(-2px);
            box-shadow: 0 6px 20px rgba(0,0,0,0.3);
            background: linear-gradient(135deg, #a777e3, #6e8efb);
        }}

        /* Chat styling */
        .stChatMessage {{
            background: rgba(255, 255, 255, 0.15) !important;
            border-radius: 15px !important;
            margin-bottom: 10px;
            backdrop-filter: blur(5px);
            border: 1px solid rgba(255, 255, 255, 0.1);
        }}
        </style>
    """, unsafe_allow_html=True)

# -------------------------------
# STORY FUNCTIONS
# -------------------------------
def create_story():
    title = f"Story {len(st.session_state.stories)+1}"
    st.session_state.stories[title] = {
        "created": str(datetime.now()),
        "messages": []
    }
    st.session_state.current_story = title
    save_stories()

def save_message(role, content):
    st.session_state.stories[st.session_state.current_story]["messages"].append({
        "role": role,
        "content": content
    })
    save_stories()

# -------------------------------
# RESPONSE LENGTH
# -------------------------------
def length_instruction():
    if st.session_state.response_length == "Short":
        return "Write only 3 short sentences."
    elif st.session_state.response_length == "Medium":
        return "Write one well-developed paragraph."
    else:
        return "Write a detailed, descriptive long response."

# -------------------------------
# GUARDRAILS
# -------------------------------
def check_guardrails(text):
    """Checks for sensitive content and returns (is_safe, message)."""
    if not text:
        return True, ""
        
    sensitive_keywords = ["sex", "harm", "violence", "porn", "blood", "kill", "death"]
    
    text_lower = text.lower()
    for word in sensitive_keywords:
        if word in text_lower:
            return False, "lets get into our topic"
            
    return True, ""

# -------------------------------
# OLLAMA RESPONSE
# -------------------------------
def generate_ai_response():

    story = st.session_state.current_story
    messages = st.session_state.stories[story]["messages"]

    # Pre-check: Is the latest user message safe?
    if messages and messages[-1]["role"] == "user":
        is_safe, warning = check_guardrails(messages[-1]["content"])
        if not is_safe:
            return warning

    system_prompt = {
        "role": "system",
        "content": f"You are a creative story writer in {st.session_state.genre} genre. {length_instruction()}"
    }

    # Filter out any internal warning messages from the conversation history sent to AI
    filtered_messages = [m for m in messages if "⚠" not in m["content"]]
    
    full_messages = [system_prompt] + filtered_messages

    try:
        response = ollama.chat(
            model="phi",
            messages=full_messages
        )
        ai_content = response["message"]["content"]
        
        # Post-check: Is the AI response safe?
        is_safe, warning = check_guardrails(ai_content)
        if not is_safe:
            return f"⚠ Guardrail Triggered: {warning}"
            
        return ai_content
    except Exception as e:
        return f"⚠ Ollama Error: {str(e)}. Please ensure Ollama is running (`ollama serve`)."

# -------------------------------
# VOICE INPUT
# -------------------------------
def voice_input():
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        st.info("🎤 Listening...")
        audio = recognizer.listen(source, timeout=5)
    try:
        text = recognizer.recognize_google(audio)
        return text
    except:
        return ""

# -------------------------------
# MAGIC SUGGESTIONS
# -------------------------------
def get_magic():
    ideas = [
        "Introduce betrayal.",
        "Add mysterious stranger.",
        "Reveal hidden secret.",
        "Create emotional tension.",
        "Add shocking plot twist.",
        "Introduce internal conflict."
    ]
    return random.sample(ideas, 3)

# -------------------------------
# AUTHENTICATION UI
# -------------------------------
def auth_ui():
    apply_theme("Fantasy") # Default theme for login
    cols = st.columns([1, 2, 1])
    with cols[1]:
        st.markdown("<div style='text-align: center; margin-bottom: 20px;'><h1>🔑 WriterBuddy Access</h1></div>", unsafe_allow_html=True)
        
        mode = st.radio("Choose Mode", ["Login", "Sign Up"], horizontal=True, label_visibility="collapsed")
        
        user = st.text_input("Username")
        pwd = st.text_input("Password", type="password")
        
        if mode == "Login":
            if st.button("Log In", use_container_width=True):
                users = load_users()
                if user in users and users[user] == hash_password(pwd):
                    st.session_state.authenticated = True
                    st.session_state.username = user
                    st.session_state.stories = load_stories(user)
                    st.rerun()
                else:
                    st.error("Invalid credentials")
        else:
            if st.button("Sign Up", use_container_width=True):
                users = load_users()
                if user in users:
                    st.error("User already exists")
                elif len(user) < 3 or len(pwd) < 4:
                    st.error("Username (3+) and Password (4+) are too short")
                else:
                    users[user] = hash_password(pwd)
                    save_users(users)
                    st.success("Account created! Now log in.")

# -------------------------------
# EXPORT FUNCTION
# -------------------------------
def export_story():
    story = st.session_state.stories[st.session_state.current_story]
    text_content = f"Title: {st.session_state.current_story}\n"
    text_content += f"Created: {story['created']}\n"
    text_content += "-"*20 + "\n\n"
    for msg in story['messages']:
        role = "WRITER" if msg['role'] == "user" else "BUDDY"
        text_content += f"{role}: {msg['content']}\n\n"
    return text_content

# -------------------------------
# SIDEBAR
# -------------------------------
if not st.session_state.authenticated:
    auth_ui()
    st.stop()

with st.sidebar:

    st.title("✍️ WriterBuddy")
    st.markdown(f"**Welcome, {st.session_state.username}!**")
    
    if st.button("🚪 Logout"):
        st.session_state.authenticated = False
        st.session_state.username = None
        st.rerun()

    st.markdown("---")

    if st.button("➕ New Story"):
        create_story()
        st.rerun()

    st.session_state.genre = st.selectbox(
        "Genre",
        ["Fantasy", "Horror", "Romance", "Sci-Fi", "Thriller"]
    )

    st.session_state.response_length = st.radio(
        "Response Length",
        ["Short", "Medium", "Long"]
    )

    st.markdown("---")
    
    if st.session_state.current_story:
        st.subheader("🛠 Story Tools")
        
        # Word Count
        story_msgs = st.session_state.stories[st.session_state.current_story]["messages"]
        word_count = sum(len(m["content"].split()) for m in story_msgs)
        st.info(f"📝 Word Count: {word_count}")
        
        # Export
        story_text = export_story()
        st.download_button(
            label="💾 Export as .txt",
            data=story_text,
            file_name=f"{st.session_state.current_story}.txt",
            mime="text/plain"
        )
        
        st.markdown("---")
        
        # Character Tracker
        st.subheader("👥 Character Tracker")
        new_char = st.text_input("Add Character")
        if st.button("Add"):
            if new_char and new_char not in st.session_state.characters:
                st.session_state.characters.append(new_char)
        
        for char in st.session_state.characters:
            st.markdown(f"- {char}")

    st.markdown("---")
    st.subheader("📚 Story History")

    for story in st.session_state.stories:
        if st.button(story):
            st.session_state.current_story = story
            st.rerun()

    if st.session_state.current_story:
        st.markdown("---")
        new_title = st.text_input("Rename Story", value=st.session_state.current_story)
        if st.button("Save Title"):
            if new_title not in st.session_state.stories:
                st.session_state.stories[new_title] = st.session_state.stories.pop(
                    st.session_state.current_story
                )
                st.session_state.current_story = new_title
                save_stories()
                st.rerun()

# Apply theme
apply_theme(st.session_state.genre)

# -------------------------------
# MAIN PAGE
# -------------------------------
st.title("WriterBuddy – AI Story Co-Writer")

if not st.session_state.current_story:
    st.info("Create a New Story to begin ✨")
    st.stop()

for msg in st.session_state.stories[st.session_state.current_story]["messages"]:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# -------------------------------
# MAGIC BUTTON
# -------------------------------
if st.button("✨ Magic Suggestion"):
    for idea in get_magic():
        if st.button(idea):
            st.session_state.pending_input = idea

# -------------------------------
# QUICK BOOST
# -------------------------------
st.markdown("### 💡 Quick Boost")
cols = st.columns(5)

boosts = [
    "Add tension.",
    "Add plot twist.",
    "Deepen emotion.",
    "Introduce character.",
    "Improve dialogue."
]
for col, text in zip(cols, boosts):
    if col.button(text):
        st.session_state.pending_input = text

# -------------------------------
# USER INPUT + VOICE
# -------------------------------
col1, col2 = st.columns([4,1])

user_input = col1.chat_input("Continue your story...")

if col2.button("🎤"):
    voice_text = voice_input()
    if voice_text:
        user_input = voice_text

if st.session_state.pending_input:
    user_input = st.session_state.pending_input
    st.session_state.pending_input = ""

if user_input:

    save_message("user", user_input)

    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            response = generate_ai_response()
            st.markdown(response)

    save_message("assistant", response)