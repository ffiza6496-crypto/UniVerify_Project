import os
import sqlite3
from datetime import date, datetime
from difflib import SequenceMatcher
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import streamlit as st

DB_PATH = "univerify.db"
ADMIN_PASSWORD = os.getenv("UNIVERIFY_ADMIN_PASSWORD", "change-this-password")

st.set_page_config(page_title="UniVerify", page_icon="🎓", layout="wide")


def connect():
    return sqlite3.connect(DB_PATH)


def init_db():
    with connect() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS notices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                notice_text TEXT NOT NULL,
                category TEXT NOT NULL,
                issue_date TEXT NOT NULL,
                expiry_date TEXT,
                source TEXT NOT NULL,
                reference_code TEXT UNIQUE
            )
        """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS checks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                submitted_text TEXT NOT NULL,
                verdict TEXT NOT NULL,
                matched_title TEXT,
                similarity REAL,
                checked_at TEXT NOT NULL
            )
        """)
        # Clearly labelled sample records for demonstration; replace with real notices.
        count = con.execute("SELECT COUNT(*) FROM notices").fetchone()[0]
        if count == 0:
            samples = [
                ("Sample: Classes on Monday", "The university will hold regular classes on Monday. Students should follow their normal timetable.", "Classes", "2026-12-01", "2027-12-31", "DEMO DATA - NOT AN OFFICIAL NOTICE", "DEMO-001"),
                ("Sample: Midterm examination schedule", "Midterm examinations will be conducted according to the schedule issued by the examination department. Students must check the official date sheet.", "Exams", "2026-12-02", "2027-12-31", "DEMO DATA - NOT AN OFFICIAL NOTICE", "DEMO-002"),
            ]
            con.executemany("""
                INSERT OR IGNORE INTO notices
                (title, notice_text, category, issue_date, expiry_date, source, reference_code)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, samples)


def get_notices():
    with connect() as con:
        return con.execute("""
            SELECT id, title, notice_text, category, issue_date, expiry_date, source, reference_code
            FROM notices ORDER BY issue_date DESC
        """).fetchall()

def similarity(a, b):
    texts = [a, b]

    vectorizer = TfidfVectorizer()
    tfidf_matrix = vectorizer.fit_transform(texts)

    score = cosine_similarity(
        tfidf_matrix[0:1],
        tfidf_matrix[1:2]
    )[0][0]

    return float(score)

def verify(submitted):
    notices = get_notices()

    if not notices:
        return "UNVERIFIED", None, 0.0, "No official notices have been added to the database yet."

    scored = [(similarity(submitted, row[2]), row) for row in notices]
    score, best = max(scored, key=lambda x: x[0])

    today = date.today()
    issue = date.fromisoformat(best[4])
    expiry = date.fromisoformat(best[5]) if best[5] else None

    if expiry and today > expiry:
        verdict = "OUTDATED"
        reason = "The closest matching notice has passed its expiry date."
    elif score >= 0.62:
        verdict = "POSSIBLE MATCH — CHECK SOURCE"
        reason = "The text resembles a notice in the database, but similarity alone cannot prove that the message is genuine. Confirm the reference code and official source."
    else:
        verdict = "UNVERIFIED"
        reason = "No sufficiently close match was found in the official-notice database."

    return verdict, best, score, reason
init_db()

st.title("🎓 UniVerify")
st.subheader("University Fake News & Rumor Verification System")
st.warning("Prototype notice: the sample records are DEMO DATA, not real university announcements. Replace them with notices approved by your university.")

tab_check, tab_notices, tab_admin, tab_history = st.tabs(
    ["🔎 Check a Rumor", "📢 Official Notices", "🔐 Admin Panel", "🕘 Check History"]
)

with tab_check:
    st.write("Paste a message about holidays, exams, classes, or university circulars.")
    submitted = st.text_area("Rumor / message text", height=150)

    if st.button("Verify message", type="primary"):
        if len(submitted.strip()) < 10:
            st.error("Please enter a little more text (at least 10 characters).")
        else:
            verdict, match, score, reason = verify(submitted.strip())

            if verdict == "POSSIBLE MATCH — CHECK SOURCE":
                st.info(f"Result: **{verdict}**")
            elif verdict == "OUTDATED":
                st.warning(f"Result: **{verdict}**")
            else:
                st.error(f"Result: **{verdict}**")

            st.write(reason)

            if match:
                st.markdown("**Closest database notice**")
                st.write(f"Title: {match[1]}")
                st.write(f"Category: {match[3]}")
                st.write(f"Issue date: {match[4]}")
                st.write(f"Expiry date: {match[5] or 'Not specified'}")
                st.write(f"Source: {match[6]}")
                st.write(f"Reference code: {match[7] or 'Not provided'}")

                st.subheader("AI Text Analysis")
                st.metric("Text Similarity Score", f"{score:.0%}")
                st.progress(float(score))

            with connect() as con:
                con.execute("""
                    INSERT INTO checks (submitted_text, verdict, matched_title, similarity, checked_at)
                    VALUES (?, ?, ?, ?, ?)
                """, (submitted.strip(), verdict, match[1] if match else None, score,
                      datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
with tab_notices:
    st.write("Notices currently stored in the local database.")
    rows = get_notices()
    if rows:
        for row in rows:
            with st.expander(f"{row[1]} — {row[3]}"):
                st.write(row[2])
                st.caption(f"Issued: {row[4]} | Expires: {row[5] or 'Not specified'}")
                st.caption(f"Source: {row[6]} | Reference: {row[7] or 'N/A'}")
    else:
        st.info("No notices yet. An administrator can add official notices in the Admin Panel.")

with tab_admin:
    st.write("Only an authorized university representative should add or edit official notices.")
    password = st.text_input("Admin password", type="password")
    if password == ADMIN_PASSWORD:
        st.success("Admin access enabled.")
        with st.form("add_notice_form"):
            title = st.text_input("Notice title")
            category = st.selectbox("Category", ["Holiday", "Exams", "Classes", "Admissions", "Other"])
            notice_text = st.text_area("Full official notice text")
            issue_date = st.date_input("Issue date", value=date.today())
            expiry_date = st.date_input("Expiry date (optional)", value=date.today())
            source = st.text_input("Official source / department", placeholder="e.g. Registrar Office")
            ref_code = st.text_input("Reference code (optional)")
            submitted_form = st.form_submit_button("Save notice")
            if submitted_form:
                if not title.strip() or not notice_text.strip() or not source.strip():
                    st.error("Title, notice text, and official source are required.")
                else:
                    expiry = expiry_date.isoformat() if expiry_date >= issue_date else None
                    try:
                        with connect() as con:
                            con.execute("""
                                INSERT INTO notices
                                (title, notice_text, category, issue_date, expiry_date, source, reference_code)
                                VALUES (?, ?, ?, ?, ?, ?, ?)
                            """, (title.strip(), notice_text.strip(), category, issue_date.isoformat(),
                                  expiry, source.strip(), ref_code.strip() or None))
                        st.success("Notice saved. Refresh the page to see it.")
                    except sqlite3.IntegrityError:
                        st.error("That reference code already exists. Use a unique code.")
        st.divider()
        st.markdown("**Delete a notice**")
        current = get_notices()
        if current:
            labels = {f"{r[0]} — {r[1]}": r[0] for r in current}
            choice = st.selectbox("Select notice", list(labels.keys()))
            if st.button("Delete selected notice"):
                with connect() as con:
                    con.execute("DELETE FROM notices WHERE id = ?", (labels[choice],))
                st.success("Notice deleted. Refresh the page.")
    elif password:
        st.error("Incorrect password.")
    else:
        st.caption("Default demo password is `change-this-password`. Set a private password before using real data.")

with tab_history:
    with connect() as con:
        history = con.execute("""
            SELECT submitted_text, verdict, matched_title, similarity, checked_at
            FROM checks ORDER BY id DESC LIMIT 50
        """).fetchall()
    if history:
        for item in history:
            with st.expander(f"{item[1]} — {item[4]}"):
                st.write(item[0])
                st.caption(f"Closest match: {item[2] or 'None'} | Similarity: {(item[3] or 0):.0%}")
    else:
        st.info("No checks have been performed yet.")

st.divider()
st.caption("Academic prototype only. It does not access live university websites or WhatsApp. Always verify important announcements through the university's official website, portal, or authorized office.")
