# MVP demo video (synthetic data)

[mvp_demo_synthetic.mp4](mvp_demo_synthetic.mp4) shows the review app from the first assessment to the decision log in **4:16**. The video has no sound: English captions are burned in, and the same text is in the caption file [mvp_demo_synthetic.srt](mvp_demo_synthetic.srt). In the talk, the presenter narrates live.

- **Data:** synthetic only (corpus v2). Every project, letter, name, e-mail address and phone number in the video is synthetic.
- **Recording:** 2026-12-07, with the live AI model on all 30 synthetic projects, at 1600x900. The video has no browser interface.
- **Design:** The demo video shows the previous design (recorded 2026-12-07); the workflow is the same.
- **Preparation:** six statuses were approved by "Demo reviewer" before the recording, so the CEO report is not empty. Bramble and Heather were still waiting for a decision when the recording started.
- **Method:** the browser steps were scripted with Playwright and paced to the narration. The video shows what the MVP does on synthetic data. It does not show business value, which only a pilot can show.

## Scenes

| Start | Scene |
|---|---|
| 0:06 | 1 Portfolio: reported status and evidence status side by side |
| 0:47 | 2 Bramble: German quote, translation, RED approved with a comment |
| 1:46 | 3 Heather: draft rejected with a reason |
| 2:10 | 4 Aster: a new letter turns GREEN into RED |
| 2:42 | 5 Jasmine: one sentence cancels a date and names another, so the result is NO EVIDENCE |
| 3:11 | 6 CEO report: coverage first (7 of 30 projects approved), then the NO EVIDENCE section |
| 3:45 | 7 Decision log |

The earlier voiced version (2026-12-04, AI voice by ElevenLabs) remains in the git history.
