"""
Ask the UK Rulebook
Premium Streamlit interface for grounded UK data-protection Q&A.

Run:
    streamlit run app.py

API:
    http://127.0.0.1:8000/ask
"""

import html
import requests
import streamlit as st


# ============================================================================
# CONFIGURATION
# ============================================================================

API_URL = "http://127.0.0.1:8000/ask"

st.set_page_config(
    page_title="Ask the UK Rulebook",
    page_icon="⚖️",
    layout="centered",
    initial_sidebar_state="collapsed",
)


# ============================================================================
# CUSTOM CSS
# ============================================================================

st.markdown(
    """
<style>

@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');


/* ==========================================================================
   VARIABLES
========================================================================== */

:root {
    --bg: #080b12;
    --bg-soft: #0d111a;

    --card: #111722;
    --card-hover: #151c29;

    --border: rgba(255,255,255,0.08);
    --border-strong: rgba(255,255,255,0.13);

    --text: #f4f7fb;
    --text-soft: #b4bfd0;
    --text-muted: #737f94;

    --blue: #4f7cff;
    --blue-light: #7c9cff;
    --blue-soft: rgba(79,124,255,0.12);

    --green: #35d49a;
    --green-soft: rgba(53,212,154,0.10);

    --amber: #f0b35b;
    --amber-soft: rgba(240,179,91,0.10);

    --paper: #f7f5ee;
    --paper-text: #20242d;
}


/* ==========================================================================
   GLOBAL
========================================================================== */

html,
body,
[class*="css"] {
    font-family: "DM Sans", sans-serif;
}

.stApp {
    background:
        radial-gradient(
            circle at 50% -15%,
            rgba(79,124,255,0.15),
            transparent 42%
        ),
        radial-gradient(
            circle at 100% 35%,
            rgba(79,124,255,0.04),
            transparent 30%
        ),
        var(--bg);

    color: var(--text);
}


/* Hide Streamlit default chrome */

#MainMenu {
    visibility: hidden;
}

footer {
    visibility: hidden;
}

header {
    visibility: hidden;
}


/* Main container */

.block-container {
    max-width: 900px;

    padding-top: 48px;
    padding-bottom: 50px;
}


/* ==========================================================================
   HERO
========================================================================== */

.hero {
    text-align: center;

    margin-bottom: 26px;
}


.hero-badge {
    display: inline-flex;

    align-items: center;
    justify-content: center;

    gap: 8px;

    padding: 7px 13px;

    border-radius: 999px;

    background: rgba(79,124,255,0.08);

    border: 1px solid rgba(79,124,255,0.20);

    color: #a4b9ff;

    font-size: 10.5px;

    font-weight: 700;

    letter-spacing: 0.9px;

    text-transform: uppercase;

    margin-bottom: 17px;
}


.hero-badge-dot {
    width: 6px;
    height: 6px;

    border-radius: 50%;

    background: var(--green);

    box-shadow:
        0 0 10px rgba(53,212,154,0.8);
}


.hero h1 {
    font-family: "Space Grotesk", sans-serif;

    font-size: clamp(40px, 6vw, 58px);

    line-height: 1.02;

    letter-spacing: -2.7px;

    margin: 0;

    color: #ffffff;
}


.hero h1 .accent {
    color: var(--blue-light);
}


.hero p {
    max-width: 660px;

    margin: 18px auto 0;

    color: var(--text-soft);

    font-size: 15px;

    line-height: 1.7;
}


/* ==========================================================================
   TRUST BADGES
========================================================================== */

.trust-row {
    display: flex;

    justify-content: center;

    flex-wrap: wrap;

    gap: 8px;

    margin: 0 0 30px;
}


.trust-item {
    display: inline-flex;

    align-items: center;

    gap: 7px;

    padding: 8px 12px;

    background: rgba(255,255,255,0.035);

    border: 1px solid var(--border);

    border-radius: 999px;

    color: #9ca9bd;

    font-size: 11px;

    font-weight: 500;
}


.trust-icon {
    color: var(--green);

    font-weight: 700;
}


/* ==========================================================================
   SEARCH AREA
========================================================================== */

.search-card {
    background:
        linear-gradient(
            145deg,
            rgba(255,255,255,0.045),
            rgba(255,255,255,0.018)
        );

    border: 1px solid var(--border-strong);

    border-radius: 20px;

    padding: 21px 22px 18px;

    margin-bottom: 12px;

    box-shadow:
        0 25px 70px rgba(0,0,0,0.28),
        inset 0 1px rgba(255,255,255,0.035);
}


.search-label {
    color: #dce3ef;

    font-size: 11px;

    font-weight: 700;

    letter-spacing: 0.8px;

    text-transform: uppercase;

    margin-bottom: 10px;
}


/* Streamlit text input */

div[data-testid="stTextInput"] {
    margin-bottom: 10px;
}


div[data-testid="stTextInput"] > div {
    width: 100%;
}


div[data-testid="stTextInput"] > div > div {
    background: #0b1019 !important;

    border: 1px solid rgba(255,255,255,0.10) !important;

    border-radius: 13px !important;

    transition:
        border-color 0.2s ease,
        box-shadow 0.2s ease;
}


div[data-testid="stTextInput"] > div > div:focus-within {
    border-color: rgba(79,124,255,0.65) !important;

    box-shadow:
        0 0 0 3px rgba(79,124,255,0.10),
        0 0 25px rgba(79,124,255,0.08) !important;
}


div[data-testid="stTextInput"] input {
    color: #f5f7fb !important;

    background: transparent !important;

    font-family: "DM Sans", sans-serif !important;

    font-size: 15px !important;

    padding: 14px 16px !important;
}


div[data-testid="stTextInput"] input::placeholder {
    color: #68758a !important;
}


/* Ask button */

div[data-testid="stButton"] > button {
    border-radius: 12px !important;

    min-height: 46px;

    padding: 11px 18px !important;

    font-family: "DM Sans", sans-serif !important;

    font-size: 13.5px !important;

    font-weight: 700 !important;

    transition:
        transform 0.2s ease,
        box-shadow 0.2s ease,
        border-color 0.2s ease;
}


/* Primary Ask button */

div[data-testid="stButton"] > button[kind="primary"] {
    background:
        linear-gradient(
            135deg,
            #547fff,
            #4269e8
        ) !important;

    color: white !important;

    border: none !important;

    box-shadow:
        0 8px 25px rgba(66,105,232,0.24);
}


div[data-testid="stButton"] > button[kind="primary"]:hover {
    transform: translateY(-1px);

    box-shadow:
        0 12px 32px rgba(66,105,232,0.35);
}


/* ==========================================================================
   EXAMPLES
========================================================================== */

.examples-label {
    color: var(--text-muted);

    font-size: 10.5px;

    font-weight: 700;

    letter-spacing: 0.9px;

    text-transform: uppercase;

    margin: 20px 0 10px;
}


/* Example buttons */

.example-button {
    min-height: 62px !important;

    background: rgba(255,255,255,0.025) !important;

    border: 1px solid var(--border) !important;

    color: #aeb9ca !important;

    font-size: 11.5px !important;

    line-height: 1.45 !important;
}


.example-button:hover {
    background: rgba(79,124,255,0.06) !important;

    border-color: rgba(79,124,255,0.25) !important;

    color: #dce5ff !important;
}


/* ==========================================================================
   ANSWER SECTION
========================================================================== */

.answer-section {
    margin-top: 38px;
}


.section-eyebrow {
    display: flex;

    align-items: center;

    gap: 11px;

    color: #8491a6;

    font-size: 10.5px;

    font-weight: 700;

    letter-spacing: 0.9px;

    text-transform: uppercase;

    margin-bottom: 11px;
}


.section-eyebrow-line {
    height: 1px;

    flex: 1;

    background: var(--border);
}


/* ==========================================================================
   ANSWER CARD
========================================================================== */

.answer {
    position: relative;

    background: var(--paper);

    color: var(--paper-text);

    border-radius: 16px;

    padding: 27px 29px 29px;

    box-shadow:
        0 25px 60px rgba(0,0,0,0.35);

    overflow: hidden;
}


/* Top accent */

.answer::before {
    content: "";

    position: absolute;

    top: 0;
    left: 0;
    right: 0;

    height: 3px;

    background:
        linear-gradient(
            90deg,
            var(--blue),
            #91a9ff
        );
}


.answer.hold::before {
    background: var(--amber);
}


/* Verdict badge */

.verdict {
    display: inline-flex;

    align-items: center;

    gap: 7px;

    font-size: 9.5px;

    font-weight: 800;

    letter-spacing: 0.8px;

    padding: 6px 10px;

    border-radius: 999px;

    margin-bottom: 16px;
}


.verdict.grounded {
    background: var(--green-soft);

    color: #16845e;
}


.verdict.hold {
    background: var(--amber-soft);

    color: #9b681b;
}


.verdict-dot {
    width: 6px;
    height: 6px;

    border-radius: 50%;

    background: currentColor;
}


/* Answer text */

.answer-text {
    font-family: "DM Sans", sans-serif;

    color: #252933;

    font-size: 16px;

    line-height: 1.75;

    white-space: pre-wrap;
}


/* ==========================================================================
   SOURCES
========================================================================== */

.sources-heading {
    display: flex;

    align-items: center;

    gap: 12px;

    color: #a8b3c6;

    font-size: 10.5px;

    font-weight: 700;

    letter-spacing: 0.9px;

    text-transform: uppercase;

    margin: 34px 0 13px;
}


.sources-heading::after {
    content: "";

    height: 1px;

    flex: 1;

    background: var(--border);
}


/* Source card */

.src {
    position: relative;

    background: var(--card);

    border: 1px solid var(--border);

    border-radius: 14px;

    padding: 17px 18px 16px;

    margin-bottom: 10px;

    transition:
        border-color 0.2s ease,
        background 0.2s ease,
        transform 0.2s ease;
}


.src:hover {
    background: var(--card-hover);

    border-color: rgba(79,124,255,0.24);

    transform: translateY(-1px);
}


.src-top {
    display: flex;

    align-items: flex-start;

    gap: 11px;
}


.source-number {
    flex: 0 0 auto;

    width: 29px;
    height: 29px;

    display: flex;

    align-items: center;
    justify-content: center;

    border-radius: 8px;

    background: var(--blue-soft);

    color: #91aaff;

    font-size: 10px;

    font-weight: 800;
}


.src-title {
    color: #e3e8f1;

    font-size: 13px;

    line-height: 1.45;

    font-weight: 650;

    padding-top: 4px;
}


.src-body {
    color: #8490a4;

    font-size: 12px;

    line-height: 1.65;

    margin: 12px 0 12px 40px;
}


.src-link {
    margin-left: 40px;
}


.src-link a {
    color: #7595ff;

    font-size: 11.5px;

    font-weight: 600;

    text-decoration: none;
}


.src-link a:hover {
    text-decoration: underline;
}


/* ==========================================================================
   EMPTY STATE
========================================================================== */

.empty-state {
    text-align: center;

    margin-top: 35px;

    padding: 30px 20px;

    color: var(--text-muted);
}


.empty-icon {
    font-size: 25px;

    margin-bottom: 10px;

    opacity: 0.75;
}


.empty-title {
    color: #aeb9ca;

    font-size: 13px;

    font-weight: 600;

    margin-bottom: 5px;
}


.empty-text {
    color: #69768b;

    font-size: 11.5px;

    line-height: 1.6;
}


/* ==========================================================================
   ERROR
========================================================================== */

div[data-testid="stAlert"] {
    border-radius: 12px !important;

    border: 1px solid rgba(255,255,255,0.08) !important;
}


/* ==========================================================================
   SPINNER
========================================================================== */

.stSpinner > div {
    border-top-color: var(--blue) !important;
}


/* ==========================================================================
   FOOTER
========================================================================== */

.footer {
    margin-top: 48px;

    padding-top: 20px;

    border-top: 1px solid var(--border);

    text-align: center;

    color: #5f6b7e;

    font-size: 10.5px;

    line-height: 1.75;
}


.footer strong {
    color: #7e899c;
}


/* ==========================================================================
   MOBILE
========================================================================== */

@media (max-width: 650px) {

    .block-container {
        padding: 30px 17px 40px;
    }


    .hero h1 {
        font-size: 40px;

        letter-spacing: -1.9px;
    }


    .hero p {
        font-size: 13.5px;
    }


    .search-card {
        padding: 17px;

        border-radius: 16px;
    }


    .answer {
        padding: 23px 20px 24px;
    }


    .answer-text {
        font-size: 15px;
    }


    .src-body,
    .src-link {
        margin-left: 0;
    }


    .trust-row {
        gap: 6px;
    }


    .trust-item {
        font-size: 10px;

        padding: 7px 9px;
    }

}

</style>
""",
    unsafe_allow_html=True,
)


# ============================================================================
# SESSION STATE
# ============================================================================

if "q" not in st.session_state:
    st.session_state.q = ""


if "has_searched" not in st.session_state:
    st.session_state.has_searched = False


# ============================================================================
# HERO
# ============================================================================

st.html(
    """
    <div class="hero">

        <div class="hero-badge">
            <span class="hero-badge-dot"></span>
            Official UK guidance only
        </div>

        <h1>
            Ask the UK <span class="accent">Rulebook</span>
        </h1>

        <p>
            Ask questions about UK data protection in plain English.
            Every answer is grounded in official GOV.UK guidance —
            with the evidence shown alongside it.
        </p>

    </div>

    <div class="trust-row">

        <div class="trust-item">
            <span class="trust-icon">✓</span>
            GOV.UK sources
        </div>

        <div class="trust-item">
            <span class="trust-icon">✓</span>
            Citation grounded
        </div>

        <div class="trust-item">
            <span class="trust-icon">✓</span>
            No guessing
        </div>

        <div class="trust-item">
            <span class="trust-icon">✓</span>
            Plain English
        </div>

    </div>
    """
)


# ============================================================================
# SEARCH CARD
# ============================================================================

st.html(
    """
    <div class="search-card">

        <div class="search-label">
            What would you like to know?
        </div>

    </div>
    """
)


# ============================================================================
# QUESTION INPUT
# ============================================================================

question = st.text_input(
    "Your question",
    value=st.session_state.q,
    placeholder="e.g. Can I ask a company to delete my personal data?",
    label_visibility="collapsed",
)


# ============================================================================
# ASK BUTTON
# ============================================================================

ask = st.button(
    "⚖  Ask the Rulebook",
    type="primary",
    use_container_width=True,
)


# ============================================================================
# EXAMPLE QUESTIONS
# ============================================================================

st.html(
    """
    <div class="examples-label">
        Start with an example
    </div>
    """
)


examples = [
    "What rights do I have over my personal data?",
    "What laws govern data protection in the UK?",
    "What personal data can my employer keep about me?",
]


cols = st.columns(3)


for index, (col, example) in enumerate(zip(cols, examples)):

    with col:

        if st.button(
            example,
            key=f"example_{index}",
            use_container_width=True,
        ):
            st.session_state.q = example
            st.rerun()


# ============================================================================
# ANSWER
# ============================================================================

if ask and question.strip():

    st.session_state.q = question
    st.session_state.has_searched = True

    with st.spinner("Searching official guidance..."):

        try:

            response = requests.post(
                API_URL,
                json={
                    "question": question.strip()
                },
                timeout=60,
            )

            response.raise_for_status()

            data = response.json()

        except requests.exceptions.ConnectionError:

            st.error(
                "⚠️ **Couldn't connect to the Rulebook API.**\n\n"
                "Make sure your FastAPI server is running:\n\n"
                "```bash\n"
                "uvicorn app.api:app --reload\n"
                "```"
            )

            st.stop()

        except requests.exceptions.Timeout:

            st.error(
                "⏱️ **The request timed out.**\n\n"
                "The API took longer than 60 seconds to respond."
            )

            st.stop()

        except requests.exceptions.RequestException as error:

            st.error(
                f"⚠️ **API request failed.**\n\n"
                f"`{error}`"
            )

            st.stop()

        except ValueError:

            st.error(
                "⚠️ **The API returned an invalid response.**\n\n"
                "Check that your FastAPI endpoint returns JSON."
            )

            st.stop()


    # ------------------------------------------------------------------------
    # GET RESPONSE DATA
    # ------------------------------------------------------------------------

    answer = str(
        data.get(
            "answer",
            "No answer was returned by the Rulebook API."
        )
    )

    sources = data.get("sources", [])

    if not isinstance(sources, list):
        sources = []


    # ------------------------------------------------------------------------
    # DETERMINE VERDICT
    # ------------------------------------------------------------------------

    refused = "not covered" in answer.lower()


    # ------------------------------------------------------------------------
    # ANSWER HEADER
    # ------------------------------------------------------------------------

    st.html(
        """
        <div class="answer-section">

            <div class="section-eyebrow">
                <span>Your answer</span>
                <span class="section-eyebrow-line"></span>
            </div>

        </div>
        """
    )


    # ------------------------------------------------------------------------
    # ESCAPE API CONTENT
    # ------------------------------------------------------------------------

    safe_answer = html.escape(answer)


    # Preserve line breaks
    safe_answer = safe_answer.replace("\n", "<br>")


    # ------------------------------------------------------------------------
    # GROUNDED ANSWER
    # ------------------------------------------------------------------------

    if not refused:

        st.html(
            f"""
            <div class="answer">

                <div class="verdict grounded">
                    <span class="verdict-dot"></span>
                    GROUNDED IN SOURCES
                </div>

                <div class="answer-text">
                    {safe_answer}
                </div>

            </div>
            """
        )


    # ------------------------------------------------------------------------
    # NOT COVERED ANSWER
    # ------------------------------------------------------------------------

    else:

        st.html(
            f"""
            <div class="answer hold">

                <div class="verdict hold">
                    <span class="verdict-dot"></span>
                    NOT IN THE GUIDANCE
                </div>

                <div class="answer-text">
                    {safe_answer}
                </div>

            </div>
            """
        )


    # ------------------------------------------------------------------------
    # SOURCES
    # ------------------------------------------------------------------------

    if sources:

        st.html(
            """
            <div class="sources-heading">
                Evidence behind this answer
            </div>
            """
        )


        for source in sources:

            number = html.escape(
                str(source.get("number", ""))
            )

            title = html.escape(
                str(source.get("source_title", ""))
            )

            source_text = str(
                source.get("text", "")
            )

            source_url = str(
                source.get("source_url", "")
            )


            # Preview

            preview = source_text[:350].strip()

            if len(source_text) > 350:
                preview += "..."


            preview = html.escape(preview)

            preview = preview.replace(
                "\n",
                "<br>"
            )


            # URL escaping

            safe_url = html.escape(
                source_url,
                quote=True
            )


            # Source card

            st.html(
                f"""
                <div class="src">

                    <div class="src-top">

                        <div class="source-number">
                            [{number}]
                        </div>

                        <div class="src-title">
                            {title}
                        </div>

                    </div>

                    <div class="src-body">
                        {preview}
                    </div>

                    <div class="src-link">
                        <a
                            href="{safe_url}"
                            target="_blank"
                            rel="noopener noreferrer"
                        >
                            Open official source →
                        </a>
                    </div>

                </div>
                """
            )


    # ------------------------------------------------------------------------
    # NO SOURCES
    # ------------------------------------------------------------------------

    else:

        st.html(
            """
            <div class="empty-state">

                <div class="empty-icon">
                    ◇
                </div>

                <div class="empty-title">
                    No source passages returned
                </div>

                <div class="empty-text">
                    The API did not return supporting source passages
                    for this response.
                </div>

            </div>
            """
        )


# ============================================================================
# INITIAL EMPTY STATE
# ============================================================================

elif not st.session_state.has_searched:

    st.html(
        """
        <div class="empty-state">

            <div class="empty-icon">
                ⚖
            </div>

            <div class="empty-title">
                Ask the Rulebook a question
            </div>

            <div class="empty-text">
                Your answer will be generated from the official
                UK guidance available to the system.
            </div>

        </div>
        """
    )


# ============================================================================
# FOOTER
# ============================================================================

st.html(
    """
    <div class="footer">

        <strong>Ask the UK Rulebook</strong><br>

        Retrieval-augmented Q&A with citation grounding
        and an evaluation layer.

        <br>

        Built for research and decision support —
        <strong>not legal advice.</strong>

        <br><br>

        Answers are limited to a bounded public collection
        of UK data-protection guidance.

    </div>
    """
)