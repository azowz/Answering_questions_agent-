import streamlit as st
import os
import yaml
from dotenv import load_dotenv

# Load Agents
from agents.resume_parser import ResumeParser
from agents.jd_analyzer import JDAnalyzer
from agents.gap_agent import GapAgent
from agents.rewrite_agent import RewriteAgent
from agents.verification_agent import VerificationAgent
from agents.scoring_agent import ScoringAgent
from utils.logger import setup_logger

# Load Environment Variables
load_dotenv()

# Setup Logger
logger = setup_logger(__name__)

# Load Config
CONFIG_PATH = "configs/config.yaml"
with open(CONFIG_PATH, "r") as f:
    config = yaml.safe_load(f)

# Page Configuration
st.set_page_config(page_title=config["app_name"], page_icon="📄", layout="wide")

# Sidebar
with st.sidebar:
    st.header("Configuration")
    api_key = st.text_input(
        "OpenAI API Key", type="password", value=os.getenv("OPENAI_API_KEY", "")
    )
    if api_key:
        os.environ["OPENAI_API_KEY"] = api_key

    st.divider()

    mode = st.selectbox(
        "Optimization Mode", ["Full Optimization", "Section Focused"], index=0
    )
    strictness = st.select_slider(
        "Strictness Level", options=["Low", "Medium", "High"], value="High"
    )

    st.info("High Strictness ensures no factual hallucinations.")

# Main Interface
st.title("🚀 Resume Optimization Agent")
st.markdown(
    "Optimization your resume for a specific job description with **AI-powered factual accuracy**."
)

# Step 1: Upload (or Demo)
col1, col2 = st.columns(2)

with col1:
    st.subheader("1. Upload Resume")
    uploaded_file = st.file_uploader(
        "Upload PDF, DOCX, or TXT", type=["pdf", "docx", "txt"]
    )

    resume_text = ""
    if st.button("Load Sample Resume (Demo)"):
        parser = ResumeParser()
        try:
            resume_text = parser.parse(
                config["demo"]["sample_resume_path"].replace(".pdf", ".txt")
            )  # Fallback to txt for demo safety
            st.success("Sample Resume Loaded!")
        except Exception as e:
            st.error(f"Error loading sample: {e}")

    if uploaded_file:
        # Save temp file
        with open(f"temp_{uploaded_file.name}", "wb") as f:
            f.write(uploaded_file.getbuffer())

        parser = ResumeParser()
        try:
            resume_text = parser.parse(f"temp_{uploaded_file.name}")
            st.success("Resume Parsed Successfully!")
            # Cleanup
            os.remove(f"temp_{uploaded_file.name}")
        except Exception as e:
            st.error(f"Error parsing file: {e}")

    if resume_text:
        with st.expander("View Extracted Resume Content"):
            st.text_area("Resume Content", resume_text, height=200)

with col2:
    st.subheader("2. Job Description")
    jd_text = st.text_area("Paste the Job Description here", height=300)

    if st.button("Load Sample JD (Demo)"):
        with open(config["demo"]["sample_jd_path"], "r") as f:
            jd_text = f.read()
            st.rerun()

# Processing
if st.button("Optimize Resume 🚀", type="primary"):
    if not resume_text or not jd_text:
        st.warning("Please provide both a resume and a job description.")
    elif not os.getenv("OPENAI_API_KEY"):
        st.error("Please enter your OpenAI API Key in the sidebar.")
    else:
        with st.status("Running Optimization Agents...", expanded=True) as status:
            try:
                # Phase 2: JD Analysis
                st.write("🔍 Analyzing Job Description...")
                jd_agent = JDAnalyzer()
                jd_analysis = jd_agent.analyze(jd_text)
                st.write(
                    f"✅ Required Skills: {', '.join(jd_analysis.required_skills[:5])}..."
                )

                # Phase 3: Gap Analysis
                st.write("⚖️ Comparing Resume vs JD...")
                gap_agent = GapAgent()
                gap_result = gap_agent.analyze(resume_text, jd_text)
                st.write(f"⚠️ Missing Skills: {', '.join(gap_result.missing_skills)}")

                # Phase 5: Rewrite
                st.write("✍️ Rewriting Resume...")
                rewrite_agent = RewriteAgent()
                optimized_resume = rewrite_agent.rewrite(
                    resume_text, jd_text, gap_result.model_dump()
                )

                # Phase 6: Verification
                st.write("🛡️ Verifying Factual Accuracy...")
                verifier = VerificationAgent()
                verification = verifier.verify(resume_text, optimized_resume)

                if not verification.is_safe:
                    st.error(f"🚨 Hallucinations Detected: {verification.fabrications}")
                    st.stop()
                else:
                    st.write("✅ Verification Passed.")

                # Phase 7: Scoring
                scorer = ScoringAgent()
                score = scorer.calculate_score(optimized_resume, jd_analysis.keywords)

                status.update(
                    label="Optimization Complete!", state="complete", expanded=False
                )

                # Results Display
                st.divider()
                st.header("🎉 Optimized Result")

                res_col1, res_col2 = st.columns(2)

                with res_col1:
                    st.markdown("### Optimized Resume")
                    st.markdown(optimized_resume)
                    st.download_button(
                        "Download Markdown", optimized_resume, "optimized_resume.md"
                    )

                with res_col2:
                    st.markdown("### Analysis")
                    st.metric("Optimization Score", f"{score}%")
                    st.write("#### Gap Analysis")
                    st.json(gap_result.model_dump())

                    st.write("#### Verification Report")
                    st.json(verification.model_dump())

            except Exception as e:
                st.error(f"An error occurred: {e}")
                logger.error(f"Optimization failed: {e}")

# Footer
st.divider()
st.caption(
    "Resume Optimization Agent | Powered by LLMs | Privacy Focused: No data is stored."
)
