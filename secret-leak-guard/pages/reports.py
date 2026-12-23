
import streamlit as st
import pandas as pd
import json

from scanner.report import prepare_report

st.title("🛡️ Security Reports")
st.caption("Review your repository's potential security exposures.")

findings = st.session_state.get("findings", [])

if not st.session_state.get("repo_info"):
    st.info("Scan a repository first.")
    st.stop()

results = prepare_report(findings)

st.metric("Total potential secrets", len(results))

if results:
    df = pd.DataFrame(results)

    st.dataframe(df, width="stretch", hide_index=True)

    json_data = json.dumps({
        "total_findings": len(results),
        "findings": results
    }, indent=4)

    csv_data = df.to_csv(index=False)

    col1, col2 = st.columns(2)

    with col1:
        st.download_button(
            "Download JSON",
            json_data,
            "leaklens_report.json",
            "application/json",
            use_container_width=True
        )

    with col2:
        st.download_button(
            "Download CSV",
            csv_data,
            "leaklens_report.csv",
            "text/csv",
            use_container_width=True
        )

else:
    st.success("No potential secrets were detected.")

if st.button("← Back to Dashboard"):
    st.switch_page("pages/home.py")
