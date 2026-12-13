# Demo video script, Team TerraTrace (judges stop at 2:00)

Four speakers, about 330 words in all: at a normal speaking pace (about 170 words a minute) that is 1:57. The app is on screen the whole time; each part
says what to show. Every number said is on screen or in the README.

## Before recording

1. `streamlit run app.py` (raw files in `data/raw/`), browser window at least 1440 × 900, zoom 100%, sidebar open.
2. The app opens on **India, 15:30 UTC**. Wait for the first fit, then click Brazil once and back to India so nothing
   loads on camera.
3. Record screen and voices together (QuickTime: File → New Screen Recording, or OBS). One take per speaker is fine.

## 1. Sashreek: the problem (0:00–0:30)

*Screen: top of the app, then the India map with the line "The gap".*

"Hi, I'm Sashreek, and we're Team TerraTrace: Logan on the statistical model, Prithwijit on the data pipeline and
benchmark, Rudra on the app, and I led the physics and research direction.

In May 2024 the strongest geomagnetic storm since 2003 disrupted GPS guidance on farms. The headlines moved on; the
blind spots it exposed did not. That day the Madrigal network had 220 receivers in our Brazil box and only 13 in
India. So where should the next receiver go? And how do we know the answer is right, not just the model's own guess?
Logan."

## 2. Logan: the model (0:30–0:55)

*Screen: India, Map layer **Uncertainty**, then **Blind-spot score**; point at the dashed dip equator.*

"Thanks. We rebuild the map of total electron content with a Gaussian process, and it also tells us how unsure it is.
Over India the uncertainty is highest far from receivers and near the equatorial anomaly, where storms disturb GNSS
most. These are the blind spots. We also checked how honest that uncertainty is: near the anomaly crests over India it is
a little too confident, and we show where. Prithwijit."

## 3. Prithwijit: the test (0:55–1:27)

*Screen: Region **Brazil**, slide **Receivers lost inside the box** to **75%**; then the **Benchmark** tab charts.*

"India has too little data to test a fix, so we test in Brazil. We remove 75% of the receivers and score the map on
the data they took with them. Then each placement rule adds five receivers, and we measure the error on cells no
receiver revealed: 1,920 runs, reproduced on a second machine. Spreading receivers out, or placing them by
uncertainty, wins back most of the lost accuracy; random placement wins back less. Rudra."

## 4. Rudra: the answer (1:27–1:57)

*Screen: Benchmark tab, the chart "Does it hold at other times, and on a quiet day?"; then back to **India**, tick
**Map uncertainty after adding them**, scroll to *Suggested sites*.*

"It holds at 30 of 32 times across the storm day and a quiet day. If a new receiver sees fewer cells than we assume, even a tenth of them, it still helps, winning back a quarter to
a half of the lost accuracy. The uncertainty-based rule is only slightly better
than simple spacing, and we say so. For India, here are the first five sites, and the uncertainty they remove.
That's Ionosphere Blindspot: after the headlines, a tested answer to where the next receiver should go. Thanks for
watching."
