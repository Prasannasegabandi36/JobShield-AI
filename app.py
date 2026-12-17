"""JobShield AI • Streamlit entry point."""

import hashlib
import os
import streamlit as st
from screening import review, advice, mask, BASE
from documents import read

st.set_page_config(page_title="JobShield AI", page_icon="🛡️", layout="centered")
st.markdown(
    """<style>
.block-container{max-width:960px;padding-top:3.5rem}
.hero{padding:26px 30px;border-radius:20px;background:linear-gradient(115deg,#102539,#134954);color:#fff;margin-bottom:20px}
.hero small{color:#96ead9;font-weight:700;letter-spacing:2px}
.hero h1{color:white;font-size:2.2rem;padding:7px 0}
.hero p{margin:0;color:#d9eff2}
</style><div class="hero"><small>JOBSHIELD AI &nbsp; / &nbsp; OFFER REVIEW</small>
<h1>Check a job or internship</h1><p>Find warning signs in a message, offer letter or recruiter screenshot.</p></div>""",
    unsafe_allow_html=True,
)
state = st.session_state
state.setdefault("history", [])


def reset():
    for k in list(state):
        if k != "history":
            del state[k]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def groq_key():
    try:
        return os.getenv("GROQ_API_KEY") or st.secrets.get("GROQ_API_KEY")
    except Exception:
        return None


examples = {
    "Interview invitation": "You have been shortlisted for a technical interview for the AI internship. Stipend ₹15,000 per month. No registration fees are required.",
    "Informal selection": "You have been selected for an internship without an interview. Contact us via WhatsApp.",
    "Payment and OTP": "Pay ₹999 as a registration fee immediately. Send your OTP to confirm the internship.",
}
check, history, about = st.tabs(["Check offer", "Session history", "How it works"])
with check:
    mode = st.radio(
        "Input method",
        ["Paste text", "Upload file", "Try example"],
        horizontal=True,
        label_visibility="collapsed",
        key="mode",
    )
    text = ""
    source = mode
    if mode == "Paste text":
        text = st.text_area(
            "Recruiter message or offer",
            height=155,
            placeholder="Paste the original email, job listing or WhatsApp message…",
            key="offer",
            max_chars=60000,
        )
    elif mode == "Try example":
        name = st.selectbox("Fictional example", list(examples))
        text = examples[name]
        st.text(text)
    else:
        f = st.file_uploader(
            "Offer letter or screenshot",
            type=["pdf", "docx", "txt", "md", "jpg", "jpeg", "png", "webp"],
            key="upload",
            help="20 MB maximum. English OCR. Up to 15 PDF pages.",
        )
        if f is not None:
            force = f.name.lower().endswith(".pdf") and st.checkbox(
                "Read every page with OCR",
                help="Use for mixed scans or incomplete text.",
            )
            try:
                source = digest(f.getvalue()) + str(force)
                with st.spinner("Reading your document…"):
                    extracted = read(f, force)
                if not extracted.strip():
                    st.warning(
                        "No readable text. Try a clearer scan or paste the message."
                    )
                else:
                    st.caption(
                        "Check names, numbers and missing lines. OCR can misread text."
                    )
                    text = st.text_area(
                        "Review and correct the extracted text",
                        extracted,
                        height=200,
                        key="edit" + source,
                    )
            except ValueError as error:
                st.warning(str(error))
            except Exception:
                st.warning(
                    "Could not decode this document. Export a fresh copy or paste the text."
                )
    excerpt = False
    if mode != "Try example":
        excerpt = st.checkbox(
            "This is only part of a message or document",
            value=mode == "Paste text",
            key="partial" + mode,
        )
        if excerpt:
            st.caption(
                "Only the visible words are checked. Missing context can change the result."
            )
    follow = ""
    if text.strip() and mode != "Try example":
        with st.expander("Add a follow-up from the same recruiter"):
            follow = st.text_area(
                "Later message",
                key="follow" + digest((source + text).encode()),
                max_chars=10000,
            )
    combined = (text.strip() + "\n\n" + follow.strip()).strip()
    if text.strip() and mode != "Try example":
        with st.expander("Confirm exactly what will be analyzed"):
            st.text(combined)
    key = groq_key()
    ai = False
    if key:
        ai = st.checkbox(
            "Let AI prioritize suggested checks",
            help="Only matched category IDs and fixed tips go to Groq. The score stays local.",
        )
    st.caption(
        "Remove personal identifiers before uploading. Files are processed on the app server."
    )
    a, b = st.columns([3, 1])
    run = a.button(
        "Analyze risk", type="primary", width="stretch", disabled=not combined
    )
    b.button("Reset", on_click=reset, width="stretch")
    fingerprint = digest((source + combined + str(ai) + str(excerpt)).encode())
    if state.get("last") != fingerprint:
        state.pop("result", None)
    if run and len(combined) > 60000:
        st.warning("Use at most 60,000 characters including follow-ups.")
    elif run:
        level, score, hits = review(combined, excerpt)
        tips, status = advice(combined, hits, key if ai else None)
        state.last = fingerprint
        state.result = (level, score, hits, tips, status)
        state.history = (
            [
                dict(
                    Source=mode + " (excerpt)" if excerpt else mode,
                    Rating=level,
                    Points=str(score) if score is not None else "—",
                    Findings=len(hits),
                )
            ]
            + state.history
        )[:20]
    if "result" in state:
        level, score, hits, tips, status = state.result
        if score is None:
            st.info(
                "Insufficient information. No warning signs matched this excerpt or brief message. Include the role, hiring steps and recruiter requests before judging the offer."
            )
        else:
            st.divider()
            heading = (
                f"{level} risk · {score}/100"
                if level != "Check context"
                else f"Check context · {score} indicator points"
            )
            if excerpt:
                heading = "Excerpt only · " + heading
            {
                "Check context": st.warning,
                "Low": st.success,
                "Medium": st.warning,
                "High": st.error,
            }[level](heading)
            st.caption(
                "Rule points, not a fraud probability. Employer identity remains unverified."
            )
            report = [
                "JobShield AI",
                heading,
                "Employer unverified. Score is a rule total, not a probability.",
            ]
            if follow.strip() and not excerpt:
                prior = review(text)[1]
                if prior is not None:
                    st.caption(
                        f"Original message {prior}/100  →  With follow-up {score}/100"
                    )
            if not hits:
                st.write("No configured warning signs matched this text.")
            for h in hits.values():
                with st.container(border=True):
                    st.markdown(f"**{h['title']} · +{h['points']}**")
                    st.text(h["evidence"])
                report.append(f"+{h['points']} {h['title']} — {h['evidence']}")
            st.subheader("What to do next")
            for tip in tips:
                st.write("• " + tip)
            st.caption(status + " · Each category counts once. Total capped at 100.")
            st.download_button(
                "Download review",
                data="\n".join(report + ["", *tips]),
                file_name="JobShield_review.txt",
                mime="text/plain",
            )
            with st.expander("Review the text after automatic masking"):
                st.caption(
                    "Names and some identifiers may remain. Review before sharing."
                )
                st.text(mask(combined))
with history:
    st.caption(
        "Latest 20 checks in this session, newest first. No uploaded documents are listed."
    )
    if state.history:
        st.dataframe(state.history, hide_index=True, width="stretch")
    else:
        st.write("No reviews yet.")
    if st.button("Clear history"):
        state.history = []
        st.rerun()
with about:
    st.write(
        "English phrase rules identify possible requests. Low covers 0–29 points, Medium 30–64 and High 65–100. These are design choices. A low score cannot authenticate an employer."
    )
    st.write(
        "The app compares matched categories with fixed guidance using TF-IDF. Optional Groq assistance can reorder checks. It cannot change the score."
    )
    st.write(
        "Check the extracted text before relying on any result. The tool does not verify employers or open recruiter links. Closing this session clears its working history."
    )
