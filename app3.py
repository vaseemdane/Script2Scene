import warnings
warnings.filterwarnings("ignore", category=RuntimeWarning, message=".*ffmpeg.*")

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
from langchain_core.prompts import PromptTemplate
import subprocess
import re
import streamlit as st
import ast
import os
import time
import hashlib
import json
from functools import lru_cache
from multiprocessing import cpu_count

load_dotenv()

# ================= SESSION STATE =================
if 'generation_count' not in st.session_state:
    st.session_state.generation_count = 0
if 'cache_hits' not in st.session_state:
    st.session_state.cache_hits = 0

# ================= CACHE =================
class ScriptCache:
    def __init__(self):
        self.cache_dir = "./cache"
        os.makedirs(self.cache_dir, exist_ok=True)

    def get_cache_key(self, concept, model_name):
        return hashlib.md5(f"{concept}_{model_name}".encode()).hexdigest()

    def get_cached_script(self, concept, model_name):
        cache_file = os.path.join(self.cache_dir, f"{self.get_cache_key(concept, model_name)}.json")
        if os.path.exists(cache_file):
            try:
                with open(cache_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if time.time() - data['timestamp'] < 86400:  # 24h
                        return data['script']
            except:
                pass
        return None

    def cache_script(self, concept, model_name, script):
        cache_file = os.path.join(self.cache_dir, f"{self.get_cache_key(concept, model_name)}.json")
        with open(cache_file, 'w', encoding='utf-8') as f:
            json.dump({'script': script, 'timestamp': time.time(), 'concept': concept[:100]}, f)

cache = ScriptCache()

# ================= UI =================
st.set_page_config(page_title="🎬 Script2Scene Pro", page_icon="🎬", layout="wide")

col1, col2, col3 = st.columns([2,1,1])
with col1:
    st.title("🎬 Script2Scene Pro")
    st.markdown("*AI-powered educational animation generator*")
with col2:
    st.metric("Videos Generated", st.session_state.generation_count)
with col3:
    st.metric("Cache Hits", st.session_state.cache_hits)

with st.sidebar:
    st.header("⚙️ Generation Settings")
    model_choice = st.selectbox("AI Model", ["gemini-2.5-flash", "gpt-4o-mini"])
    quality = st.selectbox("Render Quality", ["preview", "low", "medium", "high"], index=0)
    use_cache = st.checkbox("Enable Caching", value=True)
    auto_repair = st.checkbox("Auto-repair Scripts", value=True)
    show_code = st.checkbox("Show Generated Code", value=False)
    st.header("🚀 Performance")
    max_workers = st.slider("Max Workers", 1, cpu_count(), min(4, cpu_count()))
    timeout_seconds = st.slider("Timeout (seconds)", 30, 300, 120)

concept_input = st.text_area(
    "🎯 Describe your concept:",
    placeholder="e.g., How does photosynthesis work?",
    height=120
)

# Quick examples
st.markdown("### 🚀 Quick Examples")
examples = [
    "How neural networks learn",
    "Bubble sort algorithm",
    "Photosynthesis process",
    "Supply and demand curves",
    "DNA replication process",
    "Binary tree traversal"
]
cols = st.columns(3)
for i, ex in enumerate(examples):
    with cols[i % 3]:
        if st.button(ex, key=f"ex_{i}", use_container_width=True):
            concept_input = ex
            st.rerun()

# ================= HELPERS =================
def strip_code_fences(s: str) -> str:
    return re.sub(r"^```.*\n?|```$", "", s.strip(), flags=re.MULTILINE).strip()

@lru_cache(maxsize=128)
def get_model(model_choice, temperature=0.1):
    if model_choice == "gemini-2.5-flash":
        return ChatGoogleGenerativeAI(model='gemini-2.5-flash', temperature=temperature)
    return ChatOpenAI(model='gpt-4o-mini', temperature=temperature)

def validate_manim_script(code_text: str):
    errors, scene_classes = [], []
    try:
        tree = ast.parse(code_text)
    except SyntaxError as e:
        return False, [f"Syntax Error: {e}"], []
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            for base in node.bases:
                if getattr(base, "id", None) == "Scene" or getattr(base, "attr", None) == "Scene":
                    scene_classes.append(node.name)
    if not scene_classes:
        errors.append("No class inheriting from Scene")
    return len(errors) == 0, errors, scene_classes

def repair_script(original_code: str, errors_text: str, model):
    fix_template = PromptTemplate(
        input_variables=["script", "errors"],
        template="""Fix this Manim script.

ERRORS:
{errors}

ORIGINAL SCRIPT:
{script}

RULES:
- Must begin with: from manim import *
- Class name: ConceptScene(Scene)
- Must define construct(self)
- Output ONLY fixed Python code
"""
    )
    try:
        resp = (fix_template | model).invoke({"script": original_code, "errors": errors_text})
        return strip_code_fences(resp.content)
    except:
        return None

def setup_manim_environment():
    os.environ["MANIM_DISABLE_CACHING"] = "False"
    os.environ["MANIM_WORKERS"] = str(min(max_workers, 4))

def clear_old_videos():
    video_dir = "./media/videos"
    if os.path.exists(video_dir):
        for root, _, files in os.walk(video_dir):
            for f in files:
                if f.endswith(".mp4"):
                    os.remove(os.path.join(root, f))

def render_with_progress(scene_class, quality="preview"):
    setup_manim_environment()
    clear_old_videos()
    flags = {
        "preview": ["-pql"], "low": ["-pql"],
        "medium": ["-pqm"], "high": ["-pqh"]
    }.get(quality, ["-pql"])
    cmd = ["manim"] + flags + ["concept.py", scene_class]
    try:
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=timeout_seconds)
        if proc.returncode != 0:
            st.error(f"Manim error:\n{proc.stderr}")
            return False
        return True
    except subprocess.TimeoutExpired:
        st.error("⏱️ Rendering timed out")
        return False

def find_latest_video():
    video_dir = "./media/videos/"
    mp4s = []
    for root, _, files in os.walk(video_dir):
        for f in files:
            if f.endswith(".mp4"):
                mp4s.append(os.path.join(root, f))
    return max(mp4s, key=os.path.getmtime) if mp4s else None

# ================= MAIN =================
if concept_input and st.button("🚀 Generate Animation", type="primary", use_container_width=True):
    start_time = time.time()

    # ====== CACHE CHECK ======
    if use_cache:
        cached = cache.get_cached_script(concept_input, model_choice)
        if cached:
            st.success("⚡ Using cached script!")
            with open("concept.py", "w", encoding="utf-8") as f:
                f.write(cached)
            if render_with_progress("ConceptScene", quality):
                vid = find_latest_video()
                if vid: st.video(vid)
            st.stop()

    # ====== GENERATE NEW SCRIPT ======
    model = get_model(model_choice)
    manim_prompt = PromptTemplate(
        input_variables=["concept"],
        template="""Create a Manim script for: "{concept}"

Rules:
- from manim import *
- class ConceptScene(Scene):
- def construct(self): with simple animations (<=30s)
- Output ONLY code
"""
    )
    try:
        result = (manim_prompt | model).invoke({"concept": concept_input})
        code = strip_code_fences(result.content)
        if not code.startswith("from manim"):
            code = "from manim import *\n\n" + code
    except Exception as e:
        st.error(f"LLM generation failed: {e}")
        st.stop()

    # ====== VALIDATE & REPAIR ======
    valid, errors, scene_classes = validate_manim_script(code)
    if not valid and auto_repair:
        repaired = repair_script(code, "\n".join(errors), model)
        if repaired:
            code = repaired
            valid, errors, scene_classes = validate_manim_script(code)

    if not valid:
        st.error("❌ Validation failed")
        st.code(code, language="python")
        st.stop()

    # ====== SAVE & CACHE ======
    with open("concept.py", "w", encoding="utf-8") as f:
        f.write(code)
    if use_cache:
        cache.cache_script(concept_input, model_choice, code)

    # ====== RENDER ANIMATION ======
    st.info(f"🎬 Rendering ConceptScene in {quality} quality...")
    if render_with_progress("ConceptScene", quality):
        vid = find_latest_video()
        if vid:
            st.success("✅ Animation complete!")
            st.video(vid)
            with open(vid, "rb") as vf:
                st.download_button("⬇️ Download Video", vf, "animation.mp4", "video/mp4")
    st.session_state.generation_count += 1
    st.success(f"Total time: {time.time()-start_time:.1f}s")

st.markdown("---")
st.markdown("**Script2Scene Pro** - Transform concepts into visual stories with AI 🎬")
