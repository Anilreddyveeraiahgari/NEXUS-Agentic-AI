from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape
import re

import httpx
import streamlit as st
import reportlab

from docx import Document
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
)


def sync_report_scope(user):
    if not user:
        scope = "anonymous"
    elif isinstance(user, dict):
        identity = user.get("id") or user.get("email")
        scope = f"account:{identity}" if identity else None
    else:
        identity = getattr(user, "id", None)
        scope = f"account:{identity}" if identity else None

    if st.session_state.get("nexus_report_scope") != scope:
        for key in list(st.session_state.keys()):
            if key.startswith("nexus_report_"):
                del st.session_state[key]

        st.session_state["nexus_report_scope"] = scope


def clean_text(text):
    return re.sub(
        r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]",
        "",
        text,
    )


def report_lines(text):
    for line in clean_text(text).splitlines():
        line = line.strip()

        if not line or line.startswith("```"):
            continue

        heading = re.match(r"^(#{1,6})\s+(.+)$", line)

        if heading:
            yield "heading", heading.group(2)
        elif line.startswith(("- ", "* ")):
            yield "bullet", line[2:]
        else:
            yield "body", line


def plain_text(text):
    return text.replace("**", "").replace("`", "")


def create_docx(text):
    document = Document()

    document.core_properties.title = "NEXUS AI Report"
    document.add_heading("NEXUS AI Report", 0)

    for kind, line in report_lines(text):
        line = plain_text(line)

        if kind == "heading":
            document.add_heading(line, level=2)
        elif kind == "bullet":
            document.add_paragraph(line, style="List Bullet")
        else:
            document.add_paragraph(line)

    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def create_pdf(text):
    buffer = BytesIO()

    font_path = (
        Path(reportlab.__file__).parent
        / "fonts"
        / "Vera.ttf"
    )

    font = "Helvetica"

    if font_path.exists():
        font = "NexusSans"

        if font not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(
                TTFont(font, str(font_path))
            )

    document = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=50,
        leftMargin=50,
        topMargin=50,
        bottomMargin=50,
        title="NEXUS AI Report",
    )

    title_style = ParagraphStyle(
        "NexusTitle",
        fontName=font,
        fontSize=24,
        leading=30,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=20,
    )

    heading_style = ParagraphStyle(
        "NexusHeading",
        fontName=font,
        fontSize=14,
        leading=19,
        textColor=colors.HexColor("#0F766E"),
        spaceBefore=12,
        spaceAfter=8,
    )

    body_style = ParagraphStyle(
        "NexusBody",
        fontName=font,
        fontSize=10,
        leading=15,
        spaceAfter=7,
    )

    content = [
        Paragraph("NEXUS AI Report", title_style),
        Spacer(1, 8),
    ]

    for kind, line in report_lines(text):
        line = plain_text(line)

        if kind == "bullet":
            line = "- " + line

        content.append(
            Paragraph(
                escape(line),
                heading_style
                if kind == "heading"
                else body_style,
            )
        )

    document.build(content)
    return buffer.getvalue()


def render_report_workspace(generate):
    st.title("Report Generator")

    st.caption(
        "Create structured AI reports, review the draft "
        "and download your final document."
    )

    if not st.session_state.get("nexus_report_scope"):
        st.warning("Please reload your workspace.")
        return

    state = st.session_state.setdefault(
        "nexus_report_data",
        {},
    )

    report_type = st.selectbox(
        "Report type",
        [
            "Research Report",
            "Data Analysis",
            "Business Report",
            "Technical Report",
            "Project Plan",
            "Travel Plan",
            "General Report",
        ],
    )

    examples = {
        "Research": (
            "Explain the advantages and limitations "
            "of retrieval-augmented generation."
        ),
        "Data analysis": (
            "Analyze the numbers 12, 18, 24 and 30 "
            "using the available calculator tools."
        ),
        "Project plan": (
            "Create a four-week development plan "
            "for an AI portfolio application."
        ),
    }

    columns = st.columns(3)

    for column, (label, prompt) in zip(
        columns,
        examples.items(),
    ):
        if column.button(
            label,
            key=f"nexus_report_example_{label}",
            use_container_width=True,
        ):
            st.session_state["nexus_report_task"] = prompt

    query = st.text_area(
        "Describe your request",
        placeholder="What would you like NEXUS to generate?",
        height=140,
        max_chars=1000,
        key="nexus_report_task",
    )

    if st.button(
        "Generate Draft",
        type="primary",
        use_container_width=True,
    ):
        if not query.strip():
            st.warning("Enter a report request.")
            return

        state.clear()
        st.session_state.pop("nexus_report_edit", None)

        prompt = (
            f"Prepare a concise {report_type}.\n"
            f"Request: {query}\n\n"
            "Use clear Markdown headings and include "
            "an executive summary, key findings, "
            "recommendations and conclusion. "
            "Use available tools where appropriate. "
            "Distinguish verified findings from assumptions. "
            "Do not fabricate facts or citations."
        )

        try:
            with st.spinner("AI agents are preparing your draft..."):
                result = generate(prompt)

            answer = result.get("answer")

            if (
                result.get("status") == "completed"
                and isinstance(answer, str)
                and answer.strip()
            ):
                state["draft"] = answer
                state["agents"] = result.get("agents", [])
                state["tools"] = result.get("tool_calls", 0)
                state["steps"] = result.get("steps", 0)

            else:
                st.warning(
                    result.get("reason")
                    or "The report could not be completed."
                )

        except httpx.HTTPStatusError as error:
            if error.response.status_code == 429:
                st.warning("Message limit reached. Try again later.")
            else:
                st.error("The report request could not be completed.")

        except httpx.HTTPError:
            st.error("Cannot connect to the NEXUS backend.")

    if state.get("draft"):
        st.divider()
        st.subheader("Draft Review")

        a, b, c = st.columns(3)

        a.metric("Agents Used", len(state.get("agents", [])))
        b.metric("Tool Calls", state.get("tools", 0))
        c.metric("Workflow Steps", state.get("steps", 0))

        with st.form("nexus_report_review"):
            edited = st.text_area(
                "Review and edit your report",
                value=state["draft"],
                height=400,
                key="nexus_report_edit",
            )

            finalize = st.form_submit_button(
                "Finalize Report",
                type="primary",
            )

        if finalize:
            state.pop("exports", None)

            if not edited.strip():
                st.warning("The report cannot be empty.")
            elif len(edited) > 16000:
                st.warning("Keep the report under 16,000 characters.")
            else:
                try:
                    state["draft"] = edited

                    state["exports"] = {
                        "pdf": create_pdf(edited),
                        "docx": create_docx(edited),
                        "md": edited.encode("utf-8"),
                    }

                    st.success("Your final report is ready.")

                except Exception:
                    st.error("Document export failed.")

        if state.get("exports"):
            st.subheader("Download Report")
            st.caption(
                "Downloads contain the last finalized version."
            )

            pdf, word, markdown = st.columns(3)

            pdf.download_button(
                "Download PDF",
                data=state["exports"]["pdf"],
                file_name="NEXUS-Report.pdf",
                mime="application/pdf",
                on_click="ignore",
            )

            word.download_button(
                "Download Word",
                data=state["exports"]["docx"],
                file_name="NEXUS-Report.docx",
                mime=(
                    "application/vnd.openxmlformats-"
                    "officedocument.wordprocessingml.document"
                ),
                on_click="ignore",
            )

            markdown.download_button(
                "Download Markdown",
                data=state["exports"]["md"],
                file_name="NEXUS-Report.md",
                mime="text/markdown",
                on_click="ignore",
            )

    st.caption("Drafts are temporary. Download a copy to retain them.")
