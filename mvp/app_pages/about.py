"""About: what the system does, what it does not do, and who decides."""
import streamlit as st

st.info("**A person decides. The AI drafts and cites.**", icon=":material/person_check:")
st.markdown("**Data label: synthetic.** All projects, people and documents are invented. Do "
            "not use this prototype with real data.")

st.header("What the system does")
st.markdown("""
- The AI looks for a commissioning date in grid operator e-mails and quotes its source.
- Fixed rules in code check the quote, calculate the buffer to the deadline and set the
  status. The AI never sets the status.
- If the evidence does not pass these checks, the status is NO EVIDENCE, never a colour
  such as green. NO EVIDENCE is shown in grey.
- A person approves or rejects each draft. Only approved statuses reach the CEO report.
- Each decision is saved in a log with its source, model and run ID.
""")

st.header("What it does not do")
st.markdown("""
- It does not score, rank or monitor people. It assesses projects.
- It does not give legal advice. The deadlines are invented and are not a legal calculation.
- It does not contact grid operators or authorities, or make them act faster.
- It does not understand everything it reads. It can miss a cancelled date or a newer
  e-mail, so check the source of every draft, including green ones.
- It does not hide personal data or search large sets of documents yet, and there is no
  sign-in. Run it only on your own computer.
""")

st.header("AI Act and human oversight")
st.markdown("""
- The working classification is minimal risk with AI literacy (Art. 4). This is not legal
  advice, and a lawyer must check it before a pilot with real data.
- As a precaution, every draft is labelled "AI-drafted, needs approval" until a person
  decides (Art. 50(1)).
- As a precaution, each log record and CSV row includes `ai_generated`, the model and the
  run ID (Art. 50(2)).
- Rejecting a draft always requires a comment, and so does approving a RED status. This
  helps to stop people from approving drafts without checking them.
- Read the original quote and the full source before you decide. Translations are not
  checked.
""")
