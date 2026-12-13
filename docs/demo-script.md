# Demo video script (judges stop at 2:00)

Target length 1:50. India first, then the test in Brazil, then the evidence. Every number below is on screen when it
is said, so the narration and the app cannot disagree.

## Before recording

1. `streamlit run app.py` (raw files in `data/raw/`), browser window at least 1440 × 900, zoom 100%, sidebar open.
2. The app opens on **India, 15:30 UTC** (about 21:00 local). Wait for the first fit, then click Brazil once and back
   to India so both are cached and nothing loads on camera.
3. Close other tabs and notifications. Record the screen with the narration (QuickTime: File → New Screen Recording,
   or OBS). One take per row is fine; cut them together.

## Shot list

| Time | Screen | Say |
|---|---|---|
| 0:00–0:12 | Top of the app: title, kickoff phrase, the line *The gap*. | "In May 2024 the strongest geomagnetic storm since 2003 disrupted GPS guidance on farms. The headlines moved on. The blind spots it exposed did not." |
| 0:12–0:35 | India. Map layer **Coverage**, then **Uncertainty**, then **Blind-spot score**. Point at the dashed dip equator. | "This is India on the storm night. The Madrigal network has 13 receivers inside this box; Brazil has 220. Where there is no data the map is a guess, and the uncertainty says so: it is highest away from the receivers and around the equatorial anomaly, where storms disturb GNSS most." |
| 0:35–1:00 | Region **Brazil**. Slide **Receivers lost inside the box** to **75%**. Show the grey crosses, the open squares and the four data-loss numbers. | "India has too little data to test a fix, so we test in Brazil. We remove 75% of the receivers. Their data is held back, and the map is scored on it: this is the real error where the data was lost, and how often the truth stayed inside the uncertainty." |
| 1:00–1:18 | Policy **Farthest point**, k = 5, tick **Map uncertainty after adding them**. Stars and dotted circles appear; read the *With 5 new receivers* number. | "Now add five receivers, on land or islands. Each circle is what one sees. The model's uncertainty drops, but a model grading itself proves little." |
| 1:18–1:40 | **Benchmark** tab: the measured-error charts, then scroll to *Does it hold at other times, and on a quiet day?* | "So we measure it, on data no receiver revealed. New receivers win back most of the error the loss caused, and they lowered it at 30 of 32 times across a storm day and a quiet day. The uncertainty-driven rule beats simple spacing only slightly, and we say so." |
| 1:40–1:52 | Back to **India**, scroll to *Suggested sites*. | "So for India, these are the first five places to put a receiver. Code, data checksums and every number are in the repository. After the headlines, this is where to start." |

## If a judge asks

- *Is the receiver model realistic?* It is optimistic: a new receiver is assumed to see every cell within 536 km. If it
  sees only 10% of those cells, the policies still help on average but win back 23–50% of the lost error instead of
  85–135% (`docs/validation/summary.md` part 1).
- *Why not just use global ionosphere maps?* They map TEC where receivers already are; they do not test where one more
  receiver would help. See README section 2.
- *Is greedy better than farthest point?* Slightly and consistently (lower at 23 of 32 times, median 0.02 TECU,
  p = 0.003 over conditions), but rarely significantly in one case, and it costs 1.2 s against 0.007 s per choice.
  Both beat doing nothing (`docs/validation/summary.md` part 3).
- *Is the uncertainty honest?* Near nominal at 1σ; at the India anomaly crests the 2σ band is too narrow (87–91%
  instead of 95%) because the errors are heavy-tailed (part 4).
