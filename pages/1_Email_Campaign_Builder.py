"""
AsthmaEmail Pro — Claim-to-Campaign Builder
Converts clinical evidence (PDF / Word) into bilingual HCP email campaigns
with built-in SFEE Code of Ethics compliance checking.
"""

import io
import json
import os
import re
from datetime import datetime
from typing import Optional

import anthropic
import streamlit as st

st.set_page_config(
    page_title="AsthmaEmail Pro",
    page_icon="🫁",
    layout="wide",
)

st.markdown("""
<style>
.app-title  { font-size:2rem; font-weight:700; color:#1e3a5f; margin-bottom:0; }
.app-sub    { color:#5a7a9a; font-size:0.9rem; margin-bottom:1.5rem; }
.email-box  { border:1px solid #d0e0f0; border-radius:8px; padding:1.2rem;
              margin-bottom:1rem; background:#fafcff; }
.step-badge { background:#1e3a5f; color:white; border-radius:12px;
              padding:2px 10px; font-size:0.78rem; margin-right:6px; }
</style>
""", unsafe_allow_html=True)

# ── Text extraction ────────────────────────────────────────────────────────────

def _read_pdf(data: bytes) -> str:
    import pypdf
    reader = pypdf.PdfReader(io.BytesIO(data))
    return "\n".join(p.extract_text() or "" for p in reader.pages)


def _read_docx(data: bytes) -> str:
    from docx import Document
    doc = Document(io.BytesIO(data))
    return "\n".join(p.text for p in doc.paragraphs if p.text.strip())


def extract_text(file) -> str:
    name = file.name.lower()
    data = file.read()
    try:
        if name.endswith(".pdf"):
            return _read_pdf(data)
        if name.endswith((".docx", ".doc")):
            return _read_docx(data)
        return data.decode("utf-8", errors="ignore")
    except Exception as exc:
        return f"[Extraction error for {file.name}: {exc}]"


# ── Claude helpers ─────────────────────────────────────────────────────────────

MODEL = "claude-opus-4-7"


def _call(client: anthropic.Anthropic, prompt: str, max_tokens: int = 2000) -> str:
    resp = client.messages.create(
        model=MODEL,
        max_tokens=max_tokens,
        messages=[{"role": "user", "content": prompt}],
    )
    return resp.content[0].text


def _parse_obj(text: str) -> Optional[dict]:
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if m:
        try:
            return json.loads(m.group())
        except json.JSONDecodeError:
            pass
    return None


def _parse_arr(text: str) -> Optional[list]:
    m = re.search(r"\[.*\]", text, re.DOTALL)
    if m:
        try:
            return json.loads(m.group())
        except json.JSONDecodeError:
            pass
    return None


# ── AI functions ───────────────────────────────────────────────────────────────

def ai_extract_claims(client: anthropic.Anthropic, source: str) -> str:
    return _call(client, f"""You are a medical affairs expert in respiratory biologics for severe asthma.

Analyse the clinical/brand documents below. Extract and rank the most impactful evidence points for HCP communication (pulmonologists, allergists, immunologists).

For each claim provide:
• Claim statement (concise, quotable)
• Supporting evidence: study name, primary endpoint, key result, sample size if available
• HCP communication impact: HIGH / MEDIUM / LOW
• Citation required: YES / NO

Organise under four sections:
EFFICACY CLAIMS | SAFETY PROFILE | PATIENT OUTCOMES | QUALITY OF LIFE

SOURCE DOCUMENTS:
{source[:8000]}""", 2000)


def ai_generate_campaign(
    client: anthropic.Anthropic,
    source: str,
    claims: str,
    product: str,
    specialty: str,
    campaign_type: str,
    n_emails: int,
    campaign_name: str,
) -> dict:
    raw = _call(client, f"""You are a pharmaceutical medical communications expert specialising in \
respiratory biologics for severe asthma.

CAMPAIGN INPUTS:
• Product / brand: {product}
• Target HCP specialty: {specialty}
• Campaign type: {campaign_type}
• Campaign name: {campaign_name}
• Emails in sequence: {n_emails}

CLINICAL EVIDENCE EXCERPT:
{source[:4000]}

PRE-EXTRACTED KEY CLAIMS:
{claims[:2000]}

TASK: Write a {n_emails}-email sequence targeting {specialty} HCPs.

Each email must include exactly these fields:
- subject      : compelling subject line ≤60 characters
- preheader    : preview text ≤90 characters
- body         : 150–200 words — open with a real-world clinical hook (patient scenario or \
unmet need), present 1–2 evidence-backed claims with data, close with a forward-looking insight
- cta          : one clear call-to-action sentence
- footer_note  : "For full prescribing information refer to the SmPC. [REF: StudyName Year]"

Tone & compliance rules:
• Peer-to-peer scientific tone — never salesy
• No absolute superlatives ("best", "unique", "only") without supporting data
• All numerical claims must carry a [REF: StudyName] placeholder
• Each email builds logically on the previous (escalating evidence arc)

Return ONLY valid JSON, no markdown, no preamble:
{{
  "campaign_name": "{campaign_name}",
  "emails_en": [
    {{
      "email_number": 1,
      "subject": "...",
      "preheader": "...",
      "body": "...",
      "cta": "...",
      "footer_note": "..."
    }}
  ]
}}""", 4000)
    result = _parse_obj(raw)
    return result if result else {"error": raw[:600]}


def ai_translate_greek(client: anthropic.Anthropic, emails_en: list) -> list:
    raw = _call(client, f"""You are a professional pharmaceutical translator for the Greek market \
with expertise in respiratory biologics terminology.

Translate the email campaign below into Greek. Rules:
• Use standard Greek pharmaceutical language:
  βαριά άσθμα, ηωσινόφιλα, βιολογική θεραπεία, εκπνευσμένο μονοξείδιο του αζώτου,
  εξάρσεις, κορτικοστεροειδή, ανεξέλεγκτα συμπτώματα, κλπ.
• Preserve ALL [REF: ...] placeholders exactly as written — do not translate them
• Do NOT translate: brand names, INN drug names, study acronyms (PATHWAY, LIBERTY, etc.)
• Maintain scientific peer-to-peer tone — never salesy
• Use the same JSON field names as the input

Emails to translate:
{json.dumps(emails_en, ensure_ascii=False, indent=2)}

Return ONLY a valid JSON array with the same structure, all text in Greek.""", 4000)
    result = _parse_arr(raw)
    return result if result else []


def ai_sfee_check(client: anthropic.Anthropic, emails_en: list) -> str:
    return _call(client, f"""You are a regulatory affairs expert specialised in the SFEE \
(Σύνδεσμος Φαρμακευτικών Επιχειρήσεων Ελλάδος) Code of Ethics for pharmaceutical \
promotion in Greece, aligned with EFPIA guidelines.

Review the HCP email campaign below for SFEE compliance.

SFEE RULE SET TO CHECK:
1. ACCURACY          — All claims accurate, up-to-date, verifiable, not misleading
2. EVIDENCE-BASED    — Every data claim backed by peer-reviewed study data
3. REFERENCES        — All numerical/comparative claims carry [REF:] citation placeholders
4. SUPERLATIVES      — No absolute superlatives ("best", "most effective") without evidence
5. COMPARATIVE CLAIMS — Direct comparisons only from head-to-head study data
6. FAIR BALANCE      — No selective presentation; safety context alongside efficacy
7. OFF-LABEL         — No promotion of unapproved indications or doses
8. PRESCRIBING INFO  — Footer references SmPC / prescribing information
9. NON-INCENTIVISING — No language implying financial or prescribing incentives
10. PROFESSIONAL TONE — Appropriate for HCP audience; not exaggerated

EMAILS TO REVIEW:
{json.dumps(emails_en, ensure_ascii=False, indent=2)}

Structure your report as follows:

**A — Issues Found**
| Rule # | Issue Type | Email # | Text Flagged | Recommendation | Risk |

**B — Compliance Score**: X / 100

**C — Verdict**: COMPLIANT / NEEDS REVISION / NON-COMPLIANT

**D — Top 3 Priority Fixes** (numbered, actionable)""", 2500)


# ── UI helpers ─────────────────────────────────────────────────────────────────

def render_email_card(email: dict):
    n    = email.get("email_number", "?")
    subj = email.get("subject", "")
    pre  = email.get("preheader", "")
    body = email.get("body", "")
    cta  = email.get("cta", "")
    foot = email.get("footer_note", "")
    st.markdown(f"**Email {n} · {subj}**")
    st.caption(f"Pre-header: {pre}")
    st.markdown("---")
    st.markdown(body)
    st.markdown("---")
    st.info(cta, icon="📣")
    st.caption(foot)
    st.markdown(" ")


def build_txt_export(campaign: dict, compliance: str) -> str:
    sep = "=" * 60
    lines = [
        f"CAMPAIGN: {campaign.get('campaign_name', '')}",
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        sep,
    ]
    for lang, key in [("ENGLISH", "emails_en"), ("GREEK", "emails_gr")]:
        lines.append(f"\n\n{'─' * 20} {lang} EMAILS {'─' * 20}")
        for e in campaign.get(key, []):
            lines += [
                f"\n[Email {e.get('email_number')}]",
                f"Subject    : {e.get('subject', '')}",
                f"Pre-header : {e.get('preheader', '')}",
                "",
                e.get("body", ""),
                f"\nCTA    : {e.get('cta', '')}",
                f"Footer : {e.get('footer_note', '')}",
            ]
    lines += [
        f"\n\n{'─' * 20} SFEE COMPLIANCE REPORT {'─' * 20}",
        compliance,
        "\n⚠️  AI pre-check only. Must be reviewed by Medical/Regulatory Affairs before distribution.",
    ]
    return "\n".join(lines)


# ── Sidebar ────────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("## 🫁 AsthmaEmail Pro")
    st.caption("Claim-to-Campaign Builder\nSevere Asthma Biologics")
    st.markdown("---")

    api_key = st.text_input(
        "Anthropic API Key",
        type="password",
        value=os.environ.get("ANTHROPIC_API_KEY", ""),
        help="Your Claude API key",
    )

    st.markdown("---")
    st.subheader("Campaign Settings")

    product = st.text_input(
        "Product / Brand Name",
        value="[Product Name]",
        placeholder="e.g. Tezspire™",
    )
    specialty = st.selectbox(
        "Target HCP Specialty",
        [
            "Pulmonologist",
            "Allergist / Immunologist",
            "Internal Medicine",
            "Pediatric Pulmonologist",
            "Mixed HCP Audience",
        ],
    )
    campaign_type = st.selectbox(
        "Campaign Type",
        [
            "Efficacy Launch",
            "New Evidence Update",
            "Patient Profile Education",
            "Congress Follow-up",
            "Re-engagement",
        ],
    )
    n_emails = st.slider("Emails in Sequence", min_value=1, max_value=5, value=3)

    st.markdown("---")
    st.caption("🇬🇷 Bilingual: English + Greek")
    st.caption("⚖️ SFEE Code of Ethics check")
    st.caption("📄 PDF · Word · TXT supported")


# ── App header ─────────────────────────────────────────────────────────────────

st.markdown("<div class='app-title'>🫁 AsthmaEmail Pro</div>", unsafe_allow_html=True)
st.markdown(
    "<div class='app-sub'>Transforms clinical evidence into bilingual HCP email campaigns "
    "· SFEE compliant · English + Greek</div>",
    unsafe_allow_html=True,
)

tab_upload, tab_campaign, tab_compliance, tab_download = st.tabs(
    ["📄 Upload & Extract", "📧 Email Campaign", "✅ SFEE Compliance", "⬇️ Download"]
)


# ── Tab 1: Upload & Extract ────────────────────────────────────────────────────

with tab_upload:

    st.markdown(
        "<span class='step-badge'>STEP 1</span> **Upload Source Documents**",
        unsafe_allow_html=True,
    )
    st.markdown(
        "Upload clinical study PDFs, brand slides, congress abstracts, or SmPC excerpts. "
        "Multiple files are merged automatically."
    )

    uploaded = st.file_uploader(
        "Drop files here",
        type=["pdf", "docx", "doc", "txt"],
        accept_multiple_files=True,
        label_visibility="collapsed",
    )

    if uploaded:
        file_key = "|".join(f"{f.name}:{f.size}" for f in uploaded)

        if st.session_state.get("_file_key") != file_key:
            with st.spinner("Extracting text from documents…"):
                combined = ""
                for f in uploaded:
                    text = extract_text(f)
                    combined += f"\n\n{'=' * 40}\nFILE: {f.name}\n{'=' * 40}\n{text}"
            st.session_state["_source_text"] = combined
            st.session_state["_file_key"] = file_key
            for k in ("_claims", "_campaign", "_compliance"):
                st.session_state.pop(k, None)

        char_count = len(st.session_state["_source_text"])
        st.success(f"{len(uploaded)} file(s) loaded · {char_count:,} characters extracted")

        with st.expander("Preview extracted text"):
            preview = st.session_state["_source_text"]
            st.text(preview[:3000] + ("\n…[truncated]" if len(preview) > 3000 else ""))

        st.markdown("---")
        st.markdown(
            "<span class='step-badge'>STEP 2</span> **Extract & Rank Clinical Claims**",
            unsafe_allow_html=True,
        )

        if st.button("🔍 Extract Claims from Documents", type="primary", disabled=not api_key):
            if not api_key:
                st.error("Enter your Anthropic API key in the sidebar.")
            else:
                with st.spinner("Analysing documents and ranking claims by HCP impact…"):
                    client = anthropic.Anthropic(api_key=api_key)
                    claims = ai_extract_claims(client, st.session_state["_source_text"])
                    st.session_state["_claims"] = claims

        if "_claims" in st.session_state:
            st.markdown("#### Extracted Claims")
            st.markdown(st.session_state["_claims"])

            st.markdown("---")
            st.markdown(
                "<span class='step-badge'>STEP 3</span> **Generate Bilingual Campaign**",
                unsafe_allow_html=True,
            )

            campaign_name = st.text_input(
                "Campaign Name",
                value=f"{product} — {campaign_type} — {datetime.now().strftime('%b %Y')}",
                key="_campaign_name",
            )

            if st.button(
                "🚀 Generate Campaign + Greek Translation + SFEE Check",
                type="primary",
                disabled=not api_key,
            ):
                client = anthropic.Anthropic(api_key=api_key)

                with st.spinner("Generating English email sequence…"):
                    campaign = ai_generate_campaign(
                        client,
                        st.session_state["_source_text"],
                        st.session_state["_claims"],
                        product,
                        specialty,
                        campaign_type,
                        n_emails,
                        campaign_name,
                    )

                if "error" in campaign:
                    st.error(f"Generation failed: {campaign['error']}")
                else:
                    with st.spinner("Translating campaign to Greek…"):
                        emails_gr = ai_translate_greek(
                            client, campaign.get("emails_en", [])
                        )
                        campaign["emails_gr"] = emails_gr

                    with st.spinner("Running SFEE compliance check…"):
                        compliance = ai_sfee_check(client, campaign.get("emails_en", []))
                        st.session_state["_compliance"] = compliance

                    st.session_state["_campaign"] = campaign
                    st.success(
                        "Campaign ready! Open the **Email Campaign** tab to review it."
                    )

    else:
        st.info(
            "Upload at least one document (PDF, Word, or TXT) to begin. "
            "You can combine multiple source files — they will be merged for analysis."
        )


# ── Tab 2: Email Campaign ──────────────────────────────────────────────────────

with tab_campaign:
    if "_campaign" not in st.session_state:
        st.info("Generate a campaign first in the **Upload & Extract** tab.")
    else:
        campaign  = st.session_state["_campaign"]
        emails_en = campaign.get("emails_en", [])
        emails_gr = campaign.get("emails_gr", [])

        st.subheader(campaign.get("campaign_name", "Campaign"))
        st.caption(
            f"Specialty: {specialty}  ·  Type: {campaign_type}  ·  "
            f"{len(emails_en)} email(s)  ·  2 languages"
        )

        view = st.radio(
            "View mode",
            ["🇬🇧 🇬🇷  Side by Side", "🇬🇧  English Only", "🇬🇷  Greek Only"],
            horizontal=True,
        )

        n_items = max(len(emails_en), len(emails_gr))
        for i in range(n_items):
            if view == "🇬🇧 🇬🇷  Side by Side":
                col_en, col_gr = st.columns(2)
                with col_en:
                    st.markdown("##### 🇬🇧 English")
                    if i < len(emails_en):
                        render_email_card(emails_en[i])
                with col_gr:
                    st.markdown("##### 🇬🇷 Greek")
                    if i < len(emails_gr):
                        render_email_card(emails_gr[i])
                    elif i < len(emails_en):
                        st.warning("Greek version not available for this email.")
            elif view == "🇬🇧  English Only":
                if i < len(emails_en):
                    render_email_card(emails_en[i])
            else:
                if i < len(emails_gr):
                    render_email_card(emails_gr[i])
                elif not emails_gr:
                    st.warning("Greek translation was not generated.")
                    break


# ── Tab 3: SFEE Compliance ─────────────────────────────────────────────────────

with tab_compliance:
    if "_compliance" not in st.session_state:
        st.info("Generate a campaign first to see the SFEE compliance report.")
    else:
        st.subheader("SFEE Code of Ethics — Compliance Report")
        st.caption(
            "Based on SFEE (Σύνδεσμος Φαρμακευτικών Επιχειρήσεων Ελλάδος) "
            "Code of Ethics for pharmaceutical promotion in Greece, aligned with EFPIA guidelines."
        )
        st.markdown("---")
        st.markdown(st.session_state["_compliance"])
        st.markdown("---")
        st.warning(
            "**Disclaimer:** This is an AI-assisted compliance pre-screening only. "
            "All promotional materials must be reviewed and formally approved by your "
            "Medical Affairs and Regulatory Affairs departments before distribution to HCPs."
        )


# ── Tab 4: Download ────────────────────────────────────────────────────────────

with tab_download:
    if "_campaign" not in st.session_state:
        st.info("Generate a campaign first to download.")
    else:
        campaign   = st.session_state["_campaign"]
        compliance = st.session_state.get("_compliance", "Compliance report not generated.")
        safe_name  = (
            campaign.get("campaign_name", "campaign")
            .replace(" ", "_")
            .replace("/", "-")
            .replace("—", "-")
            .replace("·", "")
            .strip("_")
        )

        st.subheader("Export Campaign Package")
        st.markdown(
            "Download the full bilingual campaign and SFEE compliance report "
            "for your Medical/Regulatory review process."
        )

        txt_data  = build_txt_export(campaign, compliance).encode("utf-8")
        json_data = json.dumps(campaign, ensure_ascii=False, indent=2).encode("utf-8")

        col1, col2 = st.columns(2)
        col1.download_button(
            "📄 Download as TXT",
            data=txt_data,
            file_name=f"{safe_name}.txt",
            mime="text/plain",
            use_container_width=True,
        )
        col2.download_button(
            "📦 Download as JSON",
            data=json_data,
            file_name=f"{safe_name}.json",
            mime="application/json",
            use_container_width=True,
        )

        st.markdown("---")
        st.subheader("Campaign Summary")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Emails Generated", len(campaign.get("emails_en", [])))
        m2.metric("Languages", "2  (EN + GR)")
        m3.metric("SFEE Check", "✅ Completed")
        m4.metric("Specialty", specialty.split("/")[0].strip())
