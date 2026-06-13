import streamlit as st
import pandas as pd
import pymupdf
import re
from io import BytesIO

st.set_page_config(page_title="TenderFlow Lite", layout="wide")

st.title("TenderFlow Lite")
st.write("AI-assisted tender document analyzer for requirement extraction and compliance review.")

uploaded_file = st.file_uploader("Upload Tender / RFP PDF", type=["pdf"])

st.sidebar.title("TenderFlow Lite")

st.sidebar.info("""
AI-powered Tender Analysis System

Tech Stack:
- Python
- Streamlit
- Pandas
- PyMuPDF
""")

def extract_text_from_pdf(file):
    doc = pymupdf.open(stream=file.read(), filetype="pdf")
    text = ""

    for page in doc:
        text += page.get_text("text") + "\n"

    return text, len(doc)


def classify_requirement(sentence):
    s = sentence.lower()

    if any(word in s for word in ["deadline", "date", "submit", "submission", "proposal"]):
        return "Submission"

    if any(word in s for word in ["technical", "system", "software", "platform", "solution"]):
        return "Technical"

    if any(word in s for word in ["financial", "price", "cost", "budget", "payment"]):
        return "Financial"

    if any(word in s for word in ["experience", "certificate", "license", "qualification"]):
        return "Eligibility"

    return "General"


def assign_priority(sentence):
    s = sentence.lower()

    high_words = ["must", "shall", "mandatory", "required", "deadline"]
    medium_words = ["should", "provide", "include", "submit"]

    if any(word in s for word in high_words):
        return "High"

    if any(word in s for word in medium_words):
        return "Medium"

    return "Low"


def extract_requirements(text):
    keywords = [
        "must", "shall", "required", "requirement", "mandatory",
        "should", "submit", "provide", "include", "deadline",
        "experience", "certificate", "license", "technical",
        "financial", "proposal", "cost", "price"
    ]

    sentences = re.split(r'(?<=[.!?])\s+|\n', text)
    rows = []

    for sentence in sentences:
        clean = " ".join(sentence.split())

        if len(clean) > 35 and any(k in clean.lower() for k in keywords):
            rows.append({
                "Requirement": clean,
                "Category": classify_requirement(clean),
                "Priority": assign_priority(clean),
                "Compliance": "To Review",
                "Notes": ""
            })

    return pd.DataFrame(rows)


def build_summary(df, pages):
    return {
        "Pages": pages,
        "Total Requirements": len(df),
        "Technical": len(df[df["Category"] == "Technical"]) if not df.empty else 0,
        "Financial": len(df[df["Category"] == "Financial"]) if not df.empty else 0,
        "Submission": len(df[df["Category"] == "Submission"]) if not df.empty else 0,
        "Eligibility": len(df[df["Category"] == "Eligibility"]) if not df.empty else 0
    }


def calculate_risk(df):
    if df.empty:
        return "Low", 0

    high_count = len(df[df["Priority"] == "High"])
    total = len(df)

    risk_score = round((high_count / total) * 100, 1)

    if risk_score >= 50:
        return "High", risk_score

    if risk_score >= 25:
        return "Medium", risk_score

    return "Low", risk_score


def to_excel(df, summary, risk_level, risk_score):
    output = BytesIO()

    summary_df = pd.DataFrame([
        {"Metric": key, "Value": value}
        for key, value in summary.items()
    ])

    risk_df = pd.DataFrame([
        {"Risk Level": risk_level, "Risk Score": risk_score}
    ])

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        summary_df.to_excel(writer, index=False, sheet_name="Summary")
        df.to_excel(writer, index=False, sheet_name="Compliance Matrix")
        risk_df.to_excel(writer, index=False, sheet_name="Risk Assessment")

    return output.getvalue()


if uploaded_file:
    text, pages = extract_text_from_pdf(uploaded_file)
    df = extract_requirements(text)

    summary = build_summary(df, pages)
    risk_level, risk_score = calculate_risk(df)

    st.subheader("Document Overview")

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Pages", summary["Pages"])
    col2.metric("Total Requirements", summary["Total Requirements"])
    col3.metric("Technical", summary["Technical"])
    col4.metric("Submission", summary["Submission"])

    col5, col6, col7 = st.columns(3)
    col5.metric("Financial", summary["Financial"])
    col6.metric("Eligibility", summary["Eligibility"])
    col7.metric("Risk Level", risk_level, f"{risk_score}%")

    st.subheader("Extracted Text Preview")
    st.text_area("Preview", text[:3000], height=250)

    st.subheader("Compliance Matrix")
    st.dataframe(df, use_container_width=True)

    excel_file = to_excel(df, summary, risk_level, risk_score)

    st.download_button(
        label="Download Excel Report",
        data=excel_file,
        file_name="tenderflow_compliance_report.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

st.markdown("---")
st.caption("Developed by Dania Abu Zidan")