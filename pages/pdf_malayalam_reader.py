import asyncio
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import re
import streamlit as st

from functions.functions_ai_diagnosis import (
    MALAYALAM_CATEGORIES,
    get_active_diagnosis_jobs,
    get_latest_malayalam_report,
)

try:
    import edge_tts

    HAS_EDGE_TTS = True
except ImportError:
    HAS_EDGE_TTS = False

try:
    from gtts import gTTS

    HAS_GTTS = True
except ImportError:
    HAS_GTTS = False

try:
    from pypdf import PdfReader

    HAS_PYPDF = True
except ImportError:
    HAS_PYPDF = False


st.set_page_config(page_title="Burkin Auto — Malayalam Voice Reader", layout="wide")


def _has_value(val) -> bool:
    return val is not None and str(val).strip() != ""


async def _collect_edge_tts_mp3(text: str, voice: str = "ml-IN-SobhanaNeural", rate: str = "+0%") -> bytes:
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    buf = bytearray()
    async for chunk in communicate.stream():
        if chunk.get("type") == "audio":
            buf.extend(chunk["data"])
    return bytes(buf)


def _synthesize_malayalam_voice(
    text: str,
    voice: str = "ml-IN-SobhanaNeural",
    slow_mode: bool = False,
) -> tuple[bool, bytes | str]:
    clean = (text or "").strip()
    if not clean:
        return False, "No Malayalam text available to play."

    if HAS_EDGE_TTS:
        rate = "-15%" if slow_mode else "+0%"

        def _runner() -> bytes:
            loop = asyncio.new_event_loop()
            try:
                asyncio.set_event_loop(loop)
                return loop.run_until_complete(_collect_edge_tts_mp3(clean, voice=voice, rate=rate))
            finally:
                loop.close()

        try:
            try:
                asyncio.get_running_loop()
                with ThreadPoolExecutor(max_workers=1) as pool:
                    audio_bytes = pool.submit(_runner).result()
            except RuntimeError:
                audio_bytes = _runner()
            if audio_bytes:
                return True, audio_bytes
        except Exception as exc:
            if not HAS_GTTS:
                return False, f"edge-tts error: {exc}"

    if HAS_GTTS:
        try:
            mp3_buf = BytesIO()
            for idx in range(0, len(clean), 1200):
                seg = clean[idx : idx + 1200].strip()
                if seg:
                    tts = gTTS(text=seg, lang="ml", slow=slow_mode)
                    tts.write_to_fp(mp3_buf)
            data = mp3_buf.getvalue()
            if data:
                return True, data
        except Exception as exc:
            return False, f"gTTS error: {exc}"

    return False, "Install `edge-tts` or `gTTS` to generate Malayalam voice audio."


st.title("🎧 Malayalam Voice Reader — Job Diagnosis & PDF")
st.caption("Pick a job to view the latest categorized Malayalam report and play its voice, or upload an English PDF.")

mode = st.radio(
    "Source Mode",
    options=["Saved Job Malayalam Report (Latest Version)", "Upload English PDF"],
    horizontal=True,
    key="ml_reader_source_mode",
)

voice_col1, voice_col2 = st.columns([1.4, 1.0])
with voice_col1:
    selected_voice = st.selectbox(
        "Malayalam Voice",
        options=["ml-IN-SobhanaNeural", "ml-IN-MidhunNeural"],
        index=0,
        key="ml_voice_choice",
    )
with voice_col2:
    slow_pace = st.checkbox("Slower Speech Pace", value=False, key="ml_voice_slow")

text_to_speak = ""

if mode == "Saved Job Malayalam Report (Latest Version)":
    jobs = get_active_diagnosis_jobs()
    if not jobs:
        st.info("No active jobs available.")
        st.stop()

    job_map: dict[str, str] = {}
    for j in jobs:
        reg = j["registration_number"] if _has_value(j.get("registration_number")) else "No Reg"
        veh = " ".join(str(x) for x in [j.get("make"), j.get("model")] if _has_value(x)).strip()
        label = f"{j['job_id']}  |  {reg}" + (f" ({veh})" if veh else "")
        job_map[label] = j["job_id"]

    chosen_job_label = st.selectbox("Pick Job", options=list(job_map.keys()), key="ml_reader_job_pick")
    chosen_job_id = job_map[chosen_job_label]

    latest_report = get_latest_malayalam_report(chosen_job_id)
    if not latest_report:
        st.warning(
            f"No Malayalam text report saved yet for **{chosen_job_id}**. "
            "Select **Malayalam** in **AI Diagnosis & Reports** and save the response first."
        )
    else:
        st.success(
            f"Showing Latest Version: **v{latest_report['version']}** "
            f"(`{latest_report['filename']}`, updated `{latest_report['updated_at']}`)"
        )

        categories_data: dict[str, list[str]] = latest_report.get("categories", {})
        cols = st.columns(2, gap="large")
        for idx, cat in enumerate(MALAYALAM_CATEGORIES):
            with cols[idx % 2]:
                st.markdown(f"#### {cat}")
                items = categories_data.get(cat, [])
                if items:
                    for item in items:
                        st.markdown(f"- {item}")
                else:
                    st.caption("No entries in this category.")

        speak_scope = st.selectbox(
            "What would you like to play?",
            options=["All 4 Categories"] + MALAYALAM_CATEGORIES,
            index=0,
            key=f"ml_speak_scope_{chosen_job_id}",
        )

        if speak_scope == "All 4 Categories":
            spoken_blocks = []
            for cat in MALAYALAM_CATEGORIES:
                items = categories_data.get(cat, [])
                if items:
                    spoken_blocks.append(f"{cat}. " + ". ".join(items))
            text_to_speak = "\n\n".join(spoken_blocks).strip()
        else:
            items = categories_data.get(speak_scope, [])
            text_to_speak = f"{speak_scope}. " + ". ".join(items) if items else ""

else:
    if not HAS_PYPDF:
        st.error("Install `pypdf` to extract text from uploaded PDFs.")
        st.stop()

    uploaded_pdf = st.file_uploader("Upload English PDF", type=["pdf"], key="ml_reader_upload_pdf")
    if uploaded_pdf is not None:
        reader = PdfReader(BytesIO(uploaded_pdf.getvalue()))
        extracted = "\n".join(
            re.sub(r"\s+", " ", p.extract_text() or "").strip()
            for p in reader.pages
            if (p.extract_text() or "").strip()
        ).strip()
        text_to_speak = st.text_area("Extracted Text to Read", value=extracted, height=200, key="ml_pdf_text_area")

st.markdown("---")
st.markdown("### 🔊 Play Voice")

if st.button("▶️ Play Voice", type="primary", key="btn_play_ml_voice", use_container_width=True):
    with st.spinner("Generating Malayalam voice..."):
        ok_voice, voice_out = _synthesize_malayalam_voice(
            text=text_to_speak,
            voice=selected_voice,
            slow_mode=slow_pace,
        )
    if ok_voice and isinstance(voice_out, bytes):
        st.session_state["ml_reader_audio_bytes"] = voice_out
        st.session_state["ml_reader_audio_key"] = f"{mode}_{selected_voice}_{slow_pace}"
    else:
        st.error(str(voice_out))

if st.session_state.get("ml_reader_audio_bytes"):
    st.audio(st.session_state["ml_reader_audio_bytes"], format="audio/mp3", autoplay=True)