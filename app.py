from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
from langchain_core.prompts import PromptTemplate
import subprocess
import re
import streamlit as st
import ast
import os
import shutil
from pathlib import Path

load_dotenv()

st.title("🎞️ Script2Scene")
concept_input = st.text_area("Enter a concept to visualize:")

if st.button("Generate Animation"):
    with st.spinner("⏳ Generating Manim script..."):

        # Choose model
        model = ChatGoogleGenerativeAI(model='gemini-2.5-flash', temperature=0.2)
        # model = ChatOpenAI(model='gpt-4o', temperature=0)

        # 🔹 Strict Prompt Template
        manim_prompt = PromptTemplate(
            input_variables=["concept"],
            template="""
You are generating a valid **ManimCE (Community Edition)** script.

TASK:
Create a clear, structured Manim animation that demonstrates: "{concept}"

RULES:
1. Output ONLY valid Python code (no markdown, no explanations, no backticks).
2. Import must be exactly: `from manim import *`
3. Define ONE scene class ONLY:
   class ConceptScene(Scene):
       def construct(self):
           ...
4. Animation length: 15–20 seconds.
5. Allowed objects: Text, MathTex, Circle, Square, Rectangle, Line, Arrow, VGroup, Dot.
6. Allowed animations: Write, Create, FadeIn, FadeOut, Transform, ReplacementTransform, MoveToTarget, Rotate.
7. Must use self.play() and self.wait() to control timing.
8. Use step-by-step progression: Title → steps → conclusion.

Output format:
from manim import *

class ConceptScene(Scene):
    def construct(self):
        # Title
        title = Text("TITLE HERE").to_edge(UP)
        self.play(Write(title))
        self.wait(1)

        # Step 1 ...
        # Step 2 ...

        # Conclusion
        conclusion = Text("Key Idea").next_to(title, DOWN*3)
        self.play(FadeIn(conclusion))
        self.wait(2)
"""
        )

        chain = manim_prompt | model
        result = chain.invoke({'concept': concept_input})

        # Clean code
        clean_code = re.sub(r"^```(?:python)?\\s*|```$", "", result.content.strip(), flags=re.MULTILINE)

        # Save to file
        with open("concept.py", "w", encoding="utf-8") as f:
            f.write(clean_code)

        st.success("✅ Manim script generated successfully.")

        # Extract Scene class name
        def get_scene_class_name(filepath):
            with open(filepath, "r", encoding="utf-8") as f:
                tree = ast.parse(f.read())
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    for base in node.bases:
                        if getattr(base, 'id', None) == "Scene":
                            return node.name
            return None

        scene_class_name = get_scene_class_name("concept.py")
        if scene_class_name:
            st.info(f"🎬 Detected Scene Class: `{scene_class_name}`")
        else:
            st.error("❌ Could not detect any Scene class in the script.")
            st.stop()

        # Clean previous media folder
        if os.path.exists("./media/videos"):
            shutil.rmtree("./media/videos")

        # Run Manim command
        with st.spinner("🎥 Rendering animation with Manim..."):
            try:
                result = subprocess.run(
                    ["manim", "-pql", "concept.py", scene_class_name],
                    capture_output=True,
                    text=True,
                    timeout=120,
                    check=True
                )
                st.success("✅ Video rendered successfully.")
            except subprocess.CalledProcessError as e:
                st.error(f"❌ Error running Manim:\n\nSTDOUT:\n{e.stdout}\n\nSTDERR:\n{e.stderr}")
                st.stop()
            except subprocess.TimeoutExpired:
                st.error("❌ Manim rendering timed out.")
                st.stop()

        # Find latest generated video
        def find_latest_video():
            video_dir = Path("./media/videos")
            if not video_dir.exists():
                return None
            mp4_files = list(video_dir.rglob("*.mp4"))
            if not mp4_files:
                return None
            return max(mp4_files, key=lambda f: f.stat().st_mtime)

        video_path = find_latest_video()

        if video_path and video_path.exists():
            st.video(str(video_path))
            with open(video_path, "rb") as video_file:
                st.download_button(
                    label="⬇️ Download Video",
                    data=video_file,
                    file_name=video_path.name,
                    mime="video/mp4"
                )
        else:
            st.error("❌ Could not find the generated video file.")
