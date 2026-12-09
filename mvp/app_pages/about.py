"""About: what the system does, what it does not do, and who decides."""
import streamlit as st

st.info("**The AI drafts and cites; a person decides.**", icon=":material/person_check:")
st.markdown("**Data label: synthetic.** All projects, people and documents are invented. Do "
            "not use this prototype with real data.")

st.header("Which data is real", anchor=False)
st.markdown("""
- **Real (public):** the extract from the Marktstammdatenregister (MaStR), the German
  register of energy installations. It is used only on the Tableau dashboard.
- **Synthetic:** all projects, deadlines, reports, e-mails, people and contact details in
  this app, and the sample letters in `mvp/samples/`.
- **Check a new letter** adds a letter that you paste or upload to one project for one
  check. Use synthetic letters only. In a pilot, letters would come from the project
  mailbox, after the data protection checks.
""")

st.header("What the system does", anchor=False)
st.markdown("""
- The AI model looks for a commissioning date in grid operator e-mails and quotes its source.
- Fixed rules in code check the quote, calculate the buffer to the deadline and set the
  status. The AI model never sets the status.
- If the evidence does not pass these checks, the status is NO EVIDENCE, never a colour
  such as green. NO EVIDENCE is shown in grey.
- A person approves or rejects each draft. Only approved statuses reach the CEO report.
- Each decision is saved in a log with its source, model and run ID.
""")

st.header("What it does not do", anchor=False)
st.markdown("""
- It does not score, rank or monitor people. It assesses projects.
- It does not give legal advice. The deadlines are invented and are not a legal calculation.
- It does not contact grid operators or authorities, or make them act faster.
- It does not understand everything it reads. It can miss a cancelled date or a newer
  e-mail, so check the source of every draft, including green ones.
- It replaces names and contact details with placeholders before the AI model sees the
  text, but this was tested only on synthetic text. There is no sign-in. Run it only on your own computer.
- Text in a letter cannot change the rules. The AI model has no tools, and code checks every
  quote and date, so a letter with hidden instructions can at most lead to a wrong draft,
  which a person must still check and approve.
""")

st.header("EU AI Act and human oversight", anchor=False)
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
