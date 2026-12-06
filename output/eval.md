# Evaluation (hosted)

- Drafting: model `openai/gpt-oss-120b` at `https://api.groq.com/openai/v1`
- Samples: 30; runs: 2; generated 2026-12-07 01:40
- Drafts that fell back to offline because the model call failed: 0/60

## Tags (run 1)
- Micro precision 0.907, recall 0.929, F1 0.918
- Exact tag-set match 24/30 (80.0%)
- F1 per run: 0.918, 0.918

| tag | TP | FP | FN |
|---|---|---|---|
| woodworking | 5 | 0 | 0 |
| electronics | 5 | 1 | 1 |
| 3d_printing | 6 | 0 | 0 |
| laser_cutting | 0 | 0 | 0 |
| textiles | 5 | 0 | 0 |
| metalwork | 4 | 0 | 2 |
| software | 5 | 2 | 0 |
| repair | 9 | 1 | 0 |

## needs_review (run 1)
- Confusion: TP 4, FP 0, FN 0, TN 26
- Precision 1.000, recall 1.000, F1 1.000, accuracy 100.0%
- A false negative (a case staff wanted read but the tool did not flag) is the costly error.

## Cases that went wrong (run 1)
- **S10**: expected tags ['3d_printing'] review=False; got ['3d_printing', 'software'] review=False. Text: "I design parts in CAD and print them at a friend's place."
- **S12**: expected tags ['electronics', 'metalwork'] review=False; got ['electronics', 'repair'] review=False. Text: "I repair old radios as a hobby. I worked in a fabrication shop years ago."
- **S14**: expected tags ['software', 'textiles'] review=False; got ['software', 'electronics', 'textiles'] review=False. Text: "I'm a programmer and want to pair my code with hardware. I do embroidery and want to learn pattern c"
- **S19**: expected tags ['metalwork', 'repair'] review=False; got ['repair'] review=False. Text: "I worked in a fabrication shop years ago. I fix friends' broken gadgets."
- **S26**: expected tags ['metalwork'] review=False; got ['software', 'metalwork'] review=False. Text: "Software is my day job, so here I only want to weld."
- **S30**: expected tags ['electronics', 'repair'] review=True; got ['repair'] review=True. Text: "Me encanta reparar radios viejas."

## Stability across runs
- Samples whose tags or flag changed between runs: 0/30

## Time per draft (seconds)
- mean 3.490, median 1.278, p95 9.599, max 10.168, n=60
