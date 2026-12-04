# Sample letters (synthetic)

**Data label: synthetic.** These letters, the person and the contact details in them are invented. They are for the **Check a new letter** page of the MVP and for the tests in `mvp/tests/test_letters.py`.

| File | Project | What it shows | Expected result |
|---|---|---|---|
| `letter_aster_delay_synthetic_de.txt` | Project Aster (SYN2-01), deadline 2027-05-19 | The grid operator moves commissioning to 15 July 2027, after the deadline | RED, citing the uploaded letter |
| `letter_aster_no_date_synthetic_de.txt` | Project Aster (SYN2-01) | The grid operator cannot give a date for the grid connection yet | NO_EVIDENCE, because the newest grid operator letter mentions the grid connection but gives no date |

To try one: open **Check a new letter**, choose Project Aster, upload the file or paste its text, set the language to German, and confirm that the letter is synthetic. The draft opens on the **Project review** page.

The expected results were checked in offline test mode. With an AI model, the result can differ, and the rules still decide the colour.
