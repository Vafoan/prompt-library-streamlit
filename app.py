import json
import os
import pandas as pd
import streamlit as st
from datetime import datetime

st.set_page_config(page_title="Prompt Library & Builder", layout="wide")

def load_csv(path, empty_df):
    if os.path.exists(path):
        return pd.read_csv(path)
    else:
        return empty_df.copy()

def save_csv(df, path):
    df.to_csv(path, index=False)

def assemble_prompt(pattern_text, values):
    out = pattern_text
    for k, v in values.items():
        out = out.replace("{" + k + "}", v.strip() if isinstance(v, str) else str(v))
    return out

DATA_DIR = os.path.dirname(__file__)
patterns_csv = os.path.join(DATA_DIR, "patterns.csv")
prompts_csv = os.path.join(DATA_DIR, "prompts.csv")

patterns_df = load_csv(patterns_csv, pd.DataFrame(columns=["pattern_name","description","template_text"]))
prompts_df = load_csv(prompts_csv, pd.DataFrame(columns=[
    "id","title","category","tags","persona","objective","audience","context","task",
    "format","tone","length","language","constraints","quality_checks","template",
    "variables_json","version","rating","notes"
]))

st.sidebar.title("Navigation")
st.sidebar.page_link("app.py", label="📚 Prompt Library")
st.sidebar.page_link("pages/1_Email_Campaign_Builder.py", label="🫁 AsthmaEmail Pro")
st.sidebar.markdown("---")
st.sidebar.title("Prompt Library")
mode = st.sidebar.radio("Mode", ["Browse Library", "Prompt Builder", "Import/Export", "About"])
st.sidebar.markdown("---")
st.sidebar.write("Filters")
categories = ["All"] + sorted([c for c in prompts_df["category"].dropna().unique()])
selected_category = st.sidebar.selectbox("Category", categories)
search = st.sidebar.text_input("Search title/tags")

if mode == "Browse Library":
    st.title("📚 Browse Library")
    df = prompts_df.copy()
    if selected_category != "All":
        df = df[df["category"] == selected_category]
    if search:
        m = df["title"].str.contains(search, case=False, na=False) | df["tags"].str.contains(search, case=False, na=False)
        df = df[m]
    st.caption(f"{len(df)} prompt(s)")
    if len(df):
        for _, row in df.sort_values(by=["category","title"]).iterrows():
            with st.expander(f"{row['title']} · {row['category']} · ⭐ {row.get('rating','')}"):
                meta_cols = st.columns(4)
                meta_cols[0].markdown(f"**Persona:** {row['persona']}")
                meta_cols[1].markdown(f"**Audience:** {row['audience']}")
                meta_cols[2].markdown(f"**Tone:** {row['tone']}")
                meta_cols[3].markdown(f"**Language:** {row['language']}")
                st.markdown(f"**Objective:** {row['objective']}")
                st.markdown(f"**Context:** {row['context']}")
                st.markdown(f"**Task:** {row['task']}")
                st.markdown("---")
                template_name = row.get("template","")
                pattern_text = ""
                if template_name in set(patterns_df["pattern_name"]):
                    pattern_text = patterns_df[patterns_df["pattern_name"]==template_name]["template_text"].iloc[0]
                try:
                    vars_json = json.loads(row.get("variables_json","{}"))
                except Exception:
                    vars_json = {}
                values = {
                    "persona": row.get("persona",""),
                    "objective": row.get("objective",""),
                    "audience": row.get("audience",""),
                    "context": row.get("context",""),
                    "task": row.get("task",""),
                    "format": row.get("format",""),
                    "tone": row.get("tone",""),
                    "length": row.get("length",""),
                    "language": row.get("language",""),
                    "constraints": row.get("constraints",""),
                    "quality_checks": row.get("quality_checks",""),
                    "source_text": "",
                    "source_text_or_link": "",
                    "visual_pref": ""
                }
                values.update(vars_json if isinstance(vars_json, dict) else {})
                preview = assemble_prompt(pattern_text, values) if pattern_text else ""
                st.markdown("**Preview**")
                st.code(preview or "No linked pattern/template found.", language="markdown")
                st.markdown("---")
                colx = st.columns([1,1,1,3])
                new_rating = colx[0].selectbox("Rate", ["","⭐","⭐⭐","⭐⭐⭐","⭐⭐⭐⭐","⭐⭐⭐⭐⭐"], index=0, key=f"rate_{row['id']}")
                if colx[1].button("Save rating", key=f"save_{row['id']}"):
                    prompts_df.loc[prompts_df["id"]==row["id"], "rating"] = new_rating
                    save_csv(prompts_df, prompts_csv)
                    st.success("Saved.")
                if colx[2].button("Export this prompt", key=f"exp_{row['id']}"):
                    st.download_button("Download .txt", (preview or "").encode("utf-8"), file_name=f"{row['title'].replace(' ','_')}.txt")

elif mode == "Prompt Builder":
    st.title("🧪 Prompt Builder (Wizard)")
    left, right = st.columns([2,1])
    with left:
        template_name = st.selectbox("Pattern", list(patterns_df["pattern_name"]))
        pattern_text = patterns_df[patterns_df["pattern_name"]==template_name]["template_text"].iloc[0]
        st.caption(patterns_df[patterns_df["pattern_name"]==template_name]["description"].iloc[0])
        persona = st.text_input("Persona (role)", value="AI expert & strategist")
        objective = st.text_input("Objective (outcome)", value="Create a usable prompt quickly")
        audience = st.text_input("Audience", value="Self / team")
        context = st.text_area("Context (concise)", height=80, value="")
        task = st.text_area("Task", height=80, value="")
        format_ = st.text_input("Output format", value="Bulleted list + final prompt")
        tone = st.text_input("Tone/style", value="Confident, clear, concise")
        length = st.text_input("Length", value="Short")
        language = st.text_input("Language", value="English")
        constraints = st.text_area("Constraints", height=60, value="Avoid private data; keep it reproducible.")
        quality_checks = st.text_area("Quality checks", height=60, value="Clarity, brevity, actionability.")
        source_text = st.text_area("Source text (optional)", height=80, value="")
        source_text_or_link = st.text_area("Source text or link (optional)", height=60, value="")
        visual_pref = st.text_input("Visual preference (optional)", value="")
        values = {
            "persona": persona, "objective": objective, "audience": audience, "context": context,
            "task": task, "format": format_, "tone": tone, "length": length, "language": language,
            "constraints": constraints, "quality_checks": quality_checks,
            "source_text": source_text, "source_text_or_link": source_text_or_link, "visual_pref": visual_pref
        }
        preview = assemble_prompt(pattern_text, values)
        st.markdown("**Generated Prompt**")
        st.code(preview, language="markdown")
        st.download_button("Download prompt (.txt)", preview.encode("utf-8"), file_name="prompt.txt")
    with right:
        st.subheader("Save to Library")
        title = st.text_input("Title", value=f"{template_name} - {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        category = st.selectbox("Category", ["Communication","Slides","Analysis","Research","HCP","Coding","Other"])
        tags = st.text_input("Tags (comma-separated)", value="builder,template")
        notes = st.text_area("Notes (optional)", height=80)
        if st.button("➕ Save"):
            new_id = (prompts_df["id"].max() + 1) if len(prompts_df) else 1
            row = {
                "id": new_id, "title": title, "category": category, "tags": tags,
                "persona": persona, "objective": objective, "audience": audience, "context": context,
                "task": task, "format": format_, "tone": tone, "length": length, "language": language,
                "constraints": constraints, "quality_checks": quality_checks,
                "template": template_name, "variables_json": json.dumps({}),
                "version": "1.0", "rating": "", "notes": notes
            }
            prompts_df = pd.concat([prompts_df, pd.DataFrame([row])], ignore_index=True)
            save_csv(prompts_df, prompts_csv)
            st.success("Saved to library.")

elif mode == "Import/Export":
    st.title("↕️ Import / Export")
    st.subheader("Export current CSVs")
    col1, col2 = st.columns(2)
    col1.download_button("Download patterns.csv", patterns_df.to_csv(index=False).encode("utf-8"), "patterns.csv")
    col2.download_button("Download prompts.csv", prompts_df.to_csv(index=False).encode("utf-8"), "prompts.csv")
    st.subheader("Import (replace)")
    p_upload = st.file_uploader("Upload patterns.csv", type=["csv"])
    if p_upload is not None:
        new_patterns = pd.read_csv(p_upload)
        save_csv(new_patterns, patterns_csv)
        st.success("patterns.csv replaced. Reload app.")
    pr_upload = st.file_uploader("Upload prompts.csv", type=["csv"])
    if pr_upload is not None:
        new_prompts = pd.read_csv(pr_upload)
        save_csv(new_prompts, prompts_csv)
        st.success("prompts.csv replaced. Reload app.")

else:
    st.title("ℹ️ About")
    st.markdown("""
    **Prompt Library & Builder** — a simple Streamlit app to store, search, and compose prompts using proven patterns.

    - Browse, filter, and rate saved prompts
    - Compose new prompts with a wizard
    - Import/export CSVs

    Tips:
    - Keep prompts short; favor variables for reuse.
    - Add categories and tags for quick retrieval.
    - Use **constraints** and **quality checks** to enforce standards.
    """)
