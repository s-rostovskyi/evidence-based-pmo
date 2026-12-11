# MVP demo video (synthetic data)

[mvp_demo_synthetic.mp4](mvp_demo_synthetic.mp4) shows the review app from the portfolio to the decision log in **3:16**. The video has an AI voice narration (ElevenLabs text-to-speech, voice "Brian", generated on a paid plan) that reads the caption text, and English captions burned in. The same text is in the caption file [mvp_demo_synthetic.srt](mvp_demo_synthetic.srt).

- **Data:** synthetic only (corpus v2). Every project, letter, name, e-mail address and phone number in the video is synthetic.
- **Recording:** 2026-12-09, with the live AI model on all 30 synthetic projects, at 1600x900. The video has no browser interface.
- **Voice:** AI-generated (ElevenLabs). The narration reads the caption text; no real person's voice is used.
- **Design:** the current design of the review app (Slate dark theme).
- **Preparation:** six statuses were approved by "Demo reviewer" before the recording, so the CEO report is not empty. Bramble and Heather were still waiting for a decision when the recording started.
- **Method:** the browser steps were scripted with Playwright and paced to the captions. The video shows what the MVP does on synthetic data. It does not show business value, which only a pilot can show.

## Scenes

| Start | Scene |
|---|---|
| 0:07 | 1 Portfolio: reported status and evidence status side by side |
| 0:41 | 2 Bramble: German quote, translation, RED approved with an action |
| 1:30 | 3 Heather: draft rejected with a reason |
| 1:50 | 4 Aster: a new letter turns GREEN into RED within seconds |
| 2:25 | 5 CEO report: coverage first (7 of 30 projects approved), then Bramble with its quote |
| 2:57 | 6 Decision log |

The Jasmine letter (two dates, so the result is NO EVIDENCE) and the manipulated-message case are not in this video; both are covered by tests, the Jasmine letter is one of the sample letters in [mvp/samples/](../samples/), and the manipulated message is part of the synthetic corpus.

The silent captioned version of 2026-12-09, the voiced version of 2026-12-04 and the 4:16 version of 2026-12-07 are in the git history.
