"""AEGIS showcase deck: 30 slides with the publication plots, embedded videos (AEGIS succeeding and one failure case), the earlier 83 %
milestone, and speaker notes on every slide.

    <aerial-contact python> Code/aegis/slides/build_showcase_deck.py     # writes Plots/AEGIS/AEGIS_Showcase_30.pptx

Every number is from the registered results (AEGIS_results_manifest.md / AEGIS_claims_vs_evidence.md) or, for the 83 % milestone, from
Plots/armature_damping.md (Nov 19, 30 test flights per method, earlier "no crash" rule; audit in Plots/benchmark/audit_83_percent.md).
AEGIS videos: Code/aegis/render_videos.py (development seeds, missions picked by fixed rules). Earlier-controller videos are labelled as such.
"""
import sys
from pathlib import Path

import imageio.v2 as iio
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from deck_style import (AQUA, BG, BLUE, CARD, FIG, GOLD, H, HEAD, INK, LINE, MUTED, NAVY, ORANGE, OUT, ROOT, V4C, W, Inches, MSO_ANCHOR,  # noqa: E402
                        MSO_SHAPE, PP_ALIGN, Pt, bar_chart, base, card, chip, image, notes, prs, rect, rgb, stat, text)

VID = ROOT / "Videos"
POST = ROOT / "Plots" / "AEGIS" / "figures" / "video_posters"


def poster(name, t=11.0):
    POST.mkdir(parents=True, exist_ok=True)
    out = POST / f"{name}.png"
    r = iio.get_reader(str(VID / f"{name}.mp4"))
    fps = r.get_meta_data().get("fps", 30)
    n = r.count_frames()
    Image.fromarray(r.get_data(min(int(t * fps), n - 1))).save(out)
    r.close()
    return out


def video(slide, name, x, y, w, t=11.0):
    p = poster(name, t)
    iw, ih = Image.open(p).size
    h = w * ih / iw
    slide.shapes.add_movie(str(VID / f"{name}.mp4"), Inches(x), Inches(y), Inches(w), Inches(h), poster_frame_image=str(p), mime_type="video/mp4")
    return h


def bullets(s, x, y, w, h, items, size=16):
    text(s, x, y, w, h, items, size=size, bullets=True, spacing=9)


def section_strip(s, label):
    rect(s, 0, 0, 0.18, H, BLUE, shape=MSO_SHAPE.RECTANGLE)


# 1 ------------------------------------------------------------------ title
s = base("", dark=True)
image(s, "render_aegis_title.png", 7.2, 0.0, w=6.133, h=7.5)
rect(s, 0, 0, 7.2, 7.5, NAVY, shape=MSO_SHAPE.RECTANGLE)
text(s, 0.7, 1.3, 6.3, 1.2, [("AEGIS", {"bold": True})], size=66, color="FFFFFF", font=HEAD)
text(s, 0.7, 2.5, 6.3, 0.6, "Adaptive Estimation and Gust-resilient Integrated Stabilization", size=17, color="A9C4EA")
text(s, 0.7, 3.3, 6.2, 1.5, [("Payload-Aware Flight Control for Robust Aerial Transportation in Gusty Environments", {"bold": True})], size=24,
     color="FFFFFF", font=HEAD)
text(s, 0.7, 5.3, 6.2, 0.9, ["Ashish Sukumar  ·  Sahil Gajera", "RBE 594 Capstone  ·  Worcester Polytechnic Institute  ·  December 2026"], size=14,
     color="C9D6E8", spacing=3)
text(s, 0.7, 6.6, 6.2, 0.4, "MuJoCo 3.16 simulation study. Image: rendered simulation model.", size=10, color="8FA3BF")
notes(s, "AEGIS is our payload-aware flight controller for a quadrotor with a four-joint arm that picks up unknown parcels and carries them "
         "through strong gusts. Everything shown is simulation. Over the next slides: the problem, how AEGIS works, the independent results, "
         "videos of it flying, where it fails, and what we can and cannot claim.")

# 2 ------------------------------------------------------------------ motivation
s = base("The problem: an unknown parcel in strong wind", "A light drone, a heavy arm, a parcel it has never weighed, and gusts", "Motivation")
image(s, "render_aegis_wide.png", 0.55, 1.7, w=7.4, h=4.9)
card(s, 8.3, 1.7, 4.5, 1.45, "Unknown payload", "Mass, centre of mass and inertia change the instant the gripper closes.", BLUE)
card(s, 8.3, 3.3, 4.5, 1.45, "Gusts on a weathervane", "A parcel held out on the arm turns wind into a yaw moment.", ORANGE)
card(s, 8.3, 4.9, 4.5, 1.45, "Weak yaw authority", "Rotor drag gives at most 0.32 N·m, about 0.1 N·m after roll and pitch.", AQUA)
notes(s, "Three things make this hard. The parcel's mass is unknown until the gripper closes. Holding it out on the arm offsets the centre of "
         "mass, so wind on the body produces a yaw moment. And a quadrotor's yaw authority is weak: 0.32 N m at most, about 0.1 N m left "
         "after roll and pitch. That last point turned out to be the dominant failure.")

# 3 ------------------------------------------------------------------ transport vs tracking
s = base("Transport is not trajectory tracking", "A mission counts only if the parcel arrives safely", "Problem")
for i, (hd, bd, c) in enumerate([("1  Complete the mission", "No crash, no floor contact, reach the end of the path.", BLUE),
                                 ("2  Stay in the corridor", "Never more than 1 m from the reference path.", AQUA),
                                 ("3  Protect the parcel", "Payload acceleration never above 0.5 g for 50 ms.", ORANGE)]):
    card(s, 0.6 + i * 4.1, 1.9, 3.8, 2.0, hd, bd, c, size=15)
text(s, 0.6, 4.3, 12.1, 1.6, [[("Delivered", {"bold": True, "color": BLUE}), (" = all three. ", {}),
                               ("The 0.5 g limit is an acceleration threshold standing in for retention: the simulator has no grasp contact model, so "
                                "an exceedance is not an observed slip.", {"color": MUTED})]], size=17)
text(s, 0.6, 5.6, 12.1, 0.9, "Low tracking error alone can hide failed deliveries; we score every controller on delivery first, tracking second.",
     size=15, color=INK)
notes(s, "Our primary metric is delivery: complete, stay within one metre, and keep payload acceleration under 0.5 g for 50 ms. "
         "The 0.5 g is a threshold, not a measured slip; the simulator has no contact model at the grasp.")

# 4 ------------------------------------------------------------------ research questions
s = base("Research questions", "Kept separate; each has its own evidence", "Questions")
qs = ["Can payload-aware flight control improve transport reliability under strong gusts?",
      "Does AEGIS beat competently tuned competitors in its intended application?",
      "Does the advantage survive when competitors get our shared mission-layer mechanisms?",
      "Does gradual heading recovery reduce heading-related failures?",
      "Where are the reliable operating boundaries in payload mass and wind?",
      "Can learning improve rapid payload mass estimation, independently of transport?"]
for i, q in enumerate(qs):
    y = 1.75 + i * 0.82
    o = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.7), Inches(y - 0.03), Inches(0.62), Inches(0.62))
    o.fill.solid(); o.fill.fore_color.rgb = rgb(BLUE); o.line.fill.background()
    tf = o.text_frame; tf.word_wrap = False; tf.margin_left = tf.margin_right = 0; tf.vertical_anchor = MSO_ANCHOR.MIDDLE; tf.paragraphs[0].alignment = PP_ALIGN.CENTER
    r = tf.paragraphs[0].add_run(); r.text = f"Q{i + 1}"; r.font.size = Pt(12); r.font.bold = True; r.font.color.rgb = rgb("FFFFFF")
    text(s, 1.45, y + 0.04, 11.2, 0.6, q, size=17)
notes(s, "Six questions. The 0.2 to 0.4 kg strong-gust envelope was identified from development results and then tested on reserved seeds; "
         "we say that openly.")

# 5 ------------------------------------------------------------------ platform
s = base("Platform and simulation", "1.52 kg quadrotor with a 4-joint arm, MuJoCo 3.16, realistic sensing and actuation", "Platform", chiplabel="SIMULATION MODEL")
image(s, "fig02_aerial_manipulator_geometry.png", 0.55, 1.7, w=8.2, h=3.6)
bullets(s, 9.0, 1.75, 3.9, 4.8, ["Rotors 10 N each at ±0.1 m, 35 ms lag, ±5 % thrust error",
                                 "Servos 3 N·m falling to 0 at 10 rad/s, friction, armature",
                                 "IMU, encoders, motion capture; state estimate 10 ms old",
                                 "Ornstein-Uhlenbeck gusts: x1 = 1.38 m/s RMS",
                                 "Parcels 0.1-0.5 kg grasped at 5 s"], size=14)
text(s, 0.55, 5.5, 8.2, 1.0, "Controller runs at 500 Hz; mass estimator at 10 Hz. Nothing the plant does (true mass, wind, rotor errors) is given to the controller.",
     size=13, color=MUTED)
notes(s, "The robot is a 1.05 kg body plus a 0.47 kg four-link arm. The simulator adds rotor lag and thrust errors, servo torque limits and "
         "friction, sensor noise and a 10 ms estimation delay. The controller sees only estimated states.")

# 6 ------------------------------------------------------------------ architecture
s = base("AEGIS architecture", "Established components, integrated for unknown-payload transport", "Method", chiplabel="CONCEPTUAL")
image(s, "fig01_aegis_architecture.png", 0.55, 1.55, w=8.0, h=5.3)
bullets(s, 8.85, 1.7, 4.0, 5.0, ["Geometric SE(3) control about the composite CoM",
                                 "Momentum wind observer + gust-adaptive attitude gains",
                                 "Joint-torque weighing with a temporary 0.3 kg prior",
                                 "Inertia-scaled arm damping, planned arm-momentum compensation, payload-aware reach",
                                 "0.40 g horizontal acceleration cap while carrying",
                                 [("Gradual heading recovery (60°)", {"bold": True, "color": BLUE})]], size=14)
notes(s, "None of the building blocks is new by itself. The contribution is integrating them for this task, plus one validated improvement: "
         "gradual heading recovery, highlighted in blue.")

# 7 ------------------------------------------------------------------ information flow
s = base("One control cycle", "What happens every 2 ms", "Method", chiplabel="CONCEPTUAL")
image(s, "fig03_information_flow.png", 0.55, 1.55, w=8.0, h=5.4)
bullets(s, 8.85, 1.8, 4.0, 4.8, ["Estimate state (10 ms delayed)", "Update wind observer and gust level",
                                 "Heading target: wind-aware, governed to ±60° of current heading", "Capped acceleration command",
                                 "SE(3) thrust and moments + arm feed-forward", "Yaw-last rotor allocation"], size=14)
notes(s, "The execution order matters: the heading reference is computed from the observer's wind estimate, then limited by the governor, "
         "then the capped acceleration command goes into the geometric controller, and the allocator gives yaw only the room left after roll and pitch.")

# 8 ------------------------------------------------------------------ payload identification
s = base("Payload identification: weigh, then protect the grasp", "Accurate early mass matters less than a safe grasp transient", "Method", chiplabel="DEVELOPMENT")
stat(s, 0.6, 1.8, 3.9, "96.4 %", "accuracy of the calibrated joint-torque weighing (development)")
stat(s, 4.75, 1.8, 3.9, "+16.7 pp", "delivery from the temporary 0.3 kg prior (2x2 decomposition)")
stat(s, 8.9, 1.8, 3.9, "1963 vs 1576", "delivered of 2240 with vs without the prior")
bullets(s, 0.6, 3.6, 12.2, 3.0, ["From the grasp (5.0 s) to 5.6 s the controller assumes 0.3 kg; then the 10 Hz joint-torque weighing takes over.",
                                 "Light parcels: the prior shifts and partly cancels the reach-out transient (33 -> 3 reach-window failures).",
                                 "Medium and heavy parcels: it compensates the parcel at the grasp instant (body pitch rate 0.59 -> 0.14 rad/s at 0.5 kg)."], size=15)
notes(s, "The arm weighs the parcel from its joint torques. Surprisingly, the biggest gain came from a conservative fixed prior over the grasp "
         "transient rather than from a faster estimate.")

# 9 ------------------------------------------------------------------ wind
s = base("Wind rejection and gust adaptation", "Measure the wind from momentum balance, stiffen with the gusts, cap the acceleration", "Method")
card(s, 0.6, 1.8, 4.0, 2.4, "Momentum observer", "Wind force = what the known mass and commanded thrust cannot explain; fed forward inside the cap.", BLUE)
card(s, 4.75, 1.8, 4.0, 2.4, "Gust-adaptive gains", "Attitude bandwidth moves from load-softened to gust-stiffened with the 2 s gust level (4-12 rad/s).", AQUA)
card(s, 8.9, 1.8, 4.0, 2.4, "Acceleration cap", "0.40 g on the total horizontal command while a parcel is carried; nothing later undoes it.", ORANGE)
text(s, 0.6, 4.6, 12.2, 1.6, "In the historical factorial (earlier finish rule), disabling gust-adaptive stiffness cut finishing from 88-89 % to 45-51 %: "
                             "the largest single component effect we measured.", size=15, color=MUTED)
notes(s, "The observer gives us the wind once the mass is known; the gains stiffen in gusts; the cap protects the parcel. The factorial numbers "
         "use our earlier finish rule, so read them as direction, not current rates.")

# 10 ----------------------------------------------------------------- diagnosis
s = base("Diagnosis: heading loss is the dominant failure", "Instrumented failures of canonical V4 in strong gusts", "Heading", chiplabel="DEVELOPMENT")
image(s, "fig14_heading_failure_mechanisms.png", 0.55, 1.6, w=12.2, h=4.4)
text(s, 0.55, 6.15, 12.2, 0.6, "Heading lost while the yaw demand was still feasible: the reference demanded the lost heading back at once, saturating the weak yaw axis.",
     size=14, color=INK)
notes(s, "We instrumented every failure. Heading demand is the first failure event in most heavy-parcel losses, and at the strongest gusts many "
         "failures happen while the yaw demand is still physically feasible. That pointed at heading management rather than hardware.")

# 11 ----------------------------------------------------------------- governor
s = base("Gradual heading recovery", "Keep the heading reference within ±60° of where the drone actually points", "Heading", chiplabel="CONCEPTUAL")
image(s, "fig15_heading_governor_illustration.png", 0.55, 1.6, w=7.8, h=4.6)
rect(s, 8.7, 1.7, 4.2, 1.5, CARD, line=LINE)
text(s, 8.85, 1.8, 3.9, 1.3, [[("ψ_ref ← ψ + clip(wrap(ψ_target − ψ), −60°, +60°)", {"bold": True, "font": "Cambria Math"})],
                              "then the 45°/s rate limit applies as before"], size=14)
bullets(s, 8.7, 3.45, 4.2, 3.2, ["Does not add yaw authority: rotors still give 0.32 N·m at most",
                                 "Does not change the scoring rule or any physical requirement",
                                 "A lost heading is recovered at the rate limit instead of demanded back at once"], size=14)
notes(s, "The governor is one line: the commanded heading may never be more than 60 degrees from the current heading. It does not create yaw "
         "authority; it stops the controller from asking for an impossible correction that saturates yaw and loses the drone.")

# 12 ----------------------------------------------------------------- heading series
s = base("What the governor changes in flight", "Same mission, canonical V4 vs AEGIS", "Heading", chiplabel="DEVELOPMENT")
image(s, "fig16_heading_time_series.png", 0.55, 1.55, w=8.0, h=5.4)
stat(s, 8.9, 1.7, 3.9, "1054 → 538", "heading-loss episodes (> 60° for ≥ 0.5 s), replication")
stat(s, 8.9, 3.35, 3.9, "0.74 → 0.41 s", "time beyond 60° per mission")
stat(s, 8.9, 5.0, 3.9, "0.101 → 0.099", "yaw moment requested (N·m RMS): no extra demand", color=AQUA, bigsize=32)
notes(s, "In the pre-registered development replication, episodes halved and time off heading dropped from 0.74 to 0.41 seconds per mission, "
         "while the requested yaw moment did not increase. The first, smaller test failed its criterion; the larger replication passed.")

# 13 ----------------------------------------------------------------- methodology
s = base("Fair, pre-registered evaluation", "Designed so the result could have gone against us", "Method")
steps = [("Tune competitors", "40 candidates x 60 missions each, our own budget"), ("Freeze & register", "protocol, seeds, analysis, hashes (Nov 30 09:24)"),
         ("Reserved seeds", "24000-24799: never used in development"), ("Cluster-aware tests", "clustered McNemar, Holm, seed-cluster CIs"),
         ("Report everything", "negative results kept, no retuning after results")]
for i, (a, b) in enumerate(steps):
    x = 0.6 + i * 2.5
    rect(s, x, 2.0, 2.3, 2.6, CARD, line=LINE)
    text(s, x + 0.12, 2.1, 2.1, 0.5, [(f"{i + 1}", {"bold": True, "color": BLUE})], size=26, font=HEAD)
    text(s, x + 0.12, 2.75, 2.1, 0.6, [(a, {"bold": True})], size=15)
    text(s, x + 0.12, 3.35, 2.1, 1.2, b, size=12.5, color=MUTED)
text(s, 0.6, 5.0, 12.2, 1.4, [[("Complete system", {"bold": True}), (": each competitor with its own mission handling.   ", {}),
                               ("Shared component", {"bold": True}), (": the competitor given our mission layer and 0.3 kg prior, to isolate the flight controller.", {})]],
     size=15)
notes(s, "Every competitor was tuned with the same budget we used. The protocol, seeds and analysis were registered before any reserved flight. "
         "We test both complete systems and shared-component versions where competitors get our mission layer.")

# 14 ----------------------------------------------------------------- headline
s = base("", dark=True)
text(s, 0.7, 0.6, 12, 0.8, [("Independent result: 1,600 matched missions, 0.2-0.4 kg, gusts 2.1-4.1 m/s RMS", {"bold": True})], size=26, color="FFFFFF", font=HEAD)
for i, (big, lab, col) in enumerate([("75.1 %", "AEGIS delivered (1201 / 1600)", "7FB2F0"), ("+19.7 pp", "vs tuned L1  [+17.3, +22.1]", "FFFFFF"),
                                     ("+12.7 pp", "vs tuned NMPC with our shared mass handling  [+10.4, +15.1]", "FFFFFF"),
                                     ("+6.1 pp", "vs canonical V4: gradual heading recovery  [+4.8, +7.4]", "FFFFFF")]):
    x = 0.7 + i * 3.05
    rect(s, x, 2.0, 2.85, 3.0, "16365F", radius=0.06)
    text(s, x + 0.15, 2.25, 2.6, 1.0, [(big, {"bold": True})], size=40, color=col, font=HEAD)
    text(s, x + 0.15, 3.45, 2.6, 1.4, lab, size=14, color="C9D6E8")
text(s, 0.7, 5.5, 12, 1.0, "Addendum K, reserved seeds 24000-24799, clustered McNemar with Holm correction; all comparisons supported (p < 1e-17). "
                           "AEGIS also beat the other eight tuned configurations (+15.5 to +32.8 pp).", size=14, color="A9C4EA")
notes(s, "This is the headline. On 1,600 independent matched missions AEGIS delivered 1,201 parcels: 19.7 points more than tuned L1, 12.7 more "
         "than tuned NMPC given our own mass handling, and 6.1 more than our own controller without the heading governor. Every confidence "
         "interval excludes zero by a wide margin.")

# 15 ----------------------------------------------------------------- vs competitors
s = base("AEGIS vs ten tuned configurations", "Delivered share of matched independent missions", "Results", chiplabel="INDEPENDENT")
image(s, "fig05_aegis_vs_competitors.png", 0.55, 1.5, w=12.2, h=5.4)
notes(s, "AEGIS is first, canonical V4 second, then the shared-component NMPC and L1. The grey bars are the other tuned competitors with and "
         "without our shared mass handling. Error bars are 95 percent Wilson intervals.")

# 16 ----------------------------------------------------------------- paired effects
s = base("Paired effects with corrected families", "Every AEGIS comparison clears zero; the broader J test does not show superiority over shared NMPC", "Results",
         chiplabel="INDEPENDENT")
image(s, "fig07_paired_effect_sizes.png", 0.55, 1.5, w=12.2, h=5.4)
notes(s, "Blue rows are AEGIS, light blue canonical V4, dashed grey the broader Addendum J test of canonical V4. In J, against NMPC with our "
         "shared mass handling, the difference is minus 0.6 points with an interval from minus 5.9 to plus 4.6: inconclusive, not equivalence.")

# 17 ----------------------------------------------------------------- vs canonical V4
s = base("Gradual heading recovery, independently validated", "AEGIS vs canonical V4 on identical missions", "Results", chiplabel="INDEPENDENT")
image(s, "fig06_aegis_vs_canonical_v4.png", 0.55, 1.5, w=8.4, h=5.2)
stat(s, 9.2, 1.7, 3.6, "109 : 12", "missions only AEGIS delivers : only V4 delivers")
stat(s, 9.2, 3.35, 3.6, "+5.5 pp", "completion  [+4.3, +6.8]", color=AQUA)
stat(s, 9.2, 5.0, 3.6, "−0.6 pp", "payload-threshold exceedances  [−1.8, +0.8]", color=V4C)
notes(s, "The gain appears at every gust level and every mass. Of the missions where the two differ, AEGIS wins 109 and loses 12. Completion "
         "rises and payload-threshold exceedances do not increase, so the improvement is not bought with rougher flying.")

# 18 ----------------------------------------------------------------- VIDEO AEGIS vs V4
s = base("Video: the governor saves a heading-loss flight", "Left: canonical V4 (strict heading).  Right: AEGIS.  Same wind, same parcel", "Videos", chiplabel="DEVELOPMENT")
video(s, "aegis_vs_v4_heading", 1.97, 1.5, 9.4)
notes(s, "Same development mission for both, chosen by a fixed rule: the first replication seed where canonical V4 fails and AEGIS delivers. "
         "Watch the heading after the gust hits: V4 demands it back at once and saturates yaw; AEGIS lets the reference follow and recovers.")

# 19 ----------------------------------------------------------------- VIDEO AEGIS vs L1
s = base("Video: AEGIS vs tuned L1 adaptive control", "Strong gusts (3.4 m/s RMS), 0.3 kg parcel", "Videos", chiplabel="DEVELOPMENT")
video(s, "aegis_vs_l1", 1.97, 1.5, 9.4)
notes(s, "Tuned L1 is the strongest complete-system competitor. This development mission was chosen by rule: the first benchmark mission at "
         "gusts x2.5 with 0.3 kg where tuned L1 failed and AEGIS delivered. The caption states both outcomes under the registered rule.")

# 20 ----------------------------------------------------------------- representative flight
s = base("Anatomy of a delivered mission", "Path, tracking error and payload acceleration on an independent mission", "Results", chiplabel="INDEPENDENT")
image(s, "fig04_representative_flight.png", 0.55, 1.5, w=12.2, h=5.4)
notes(s, "An independent Addendum K mission selected by a fixed rule. AEGIS keeps the parcel below the 0.5 g threshold and finishes the path; "
         "canonical V4 loses the mission.")

# 21 ----------------------------------------------------------------- reliability vs wind
s = base("Reliability vs wind", "AEGIS keeps ≥ 90 % delivery up to an estimated 2.75 m/s RMS [2.64, 2.86]", "Envelope", chiplabel="INDEPENDENT")
image(s, "fig08_reliability_vs_wind.png", 0.55, 1.5, w=8.6, h=5.4)
bullets(s, 9.4, 1.8, 3.5, 4.8, ["Points: observed rates (Wilson 95 %)", "Lines: logistic fits within the tested range",
                                "Canonical V4 w90 = 2.51 m/s, reproducing development (2.61)", "Estimates, not guarantees; no extrapolation"], size=14)
notes(s, "Delivery falls with wind for every controller, but AEGIS stays highest across the range. The 90 percent threshold is a model estimate "
         "with its interval; we do not extrapolate beyond the tested gusts.")

# 22 ----------------------------------------------------------------- reliability vs mass
s = base("Reliability vs parcel mass", "The advantage grows with mass; no advantage over L1 at 0.2 kg", "Envelope", chiplabel="INDEPENDENT")
image(s, "fig09_reliability_vs_mass.png", 0.55, 1.5, w=8.6, h=5.4)
bullets(s, 9.4, 1.8, 3.5, 4.8, ["vs L1 at 0.2 kg: −0.3 pp [−5.6, +5.0]", "vs L1 at 0.4 kg: +25.9 pp [+20.6, +31.2]",
                                "Heavier parcels make the CoM offset and the heading problem worse"], size=14)
notes(s, "At 0.2 kg L1 is as good; the advantage appears and grows as the parcel gets heavier, which is consistent with the heading mechanism.")

# 23 ----------------------------------------------------------------- envelope heatmap
s = base("Operating envelope", "Observed delivery per mass x wind cell (not fitted)", "Envelope", chiplabel="INDEPENDENT")
image(s, "fig10_envelope_heatmap.png", 0.55, 1.45, w=6.4, h=5.6)
bullets(s, 7.3, 1.8, 5.6, 4.8, ["Reliable: 0.2-0.4 kg up to gust x2 (2.8 m/s RMS)", "Degrading: x2.5 (3.4 m/s), 60-75 %",
                                "At x3 (4.1 m/s) AEGIS still delivers 40-48 % per mass",
                                "Competitors collapse first at 0.35-0.4 kg"], size=15)
notes(s, "Each cell is an observed rate from 40 to 80 missions. The useful envelope is 0.2 to 0.4 kg up to about 2.8 m/s RMS gusts; beyond that "
         "every controller degrades, AEGIS least.")

# 24 ----------------------------------------------------------------- tracking + completion
s = base("Tracking, completion and payload protection", "Better tracking without trading away completion or parcel safety", "Results", chiplabel="INDEPENDENT")
image(s, "fig12_tracking.png", 0.4, 1.5, w=6.4, h=4.6)
image(s, "fig13_completion_exceedance.png", 6.9, 1.5, w=6.1, h=4.6)
text(s, 0.55, 6.25, 12.2, 0.6, "Median tracking error about 16 cm vs 21-30 cm for the tuned competitors; claim C (tracking without losing completion or protection) holds.",
     size=13.5, color=INK)
notes(s, "Left: tracking error, including failure-aware medians so failed missions are not hidden. Right: completion with the share that "
         "exceeded the payload threshold hatched.")

# 25 ----------------------------------------------------------------- 83 % milestone
s = base("Earlier milestone: 83 % vs 53 % in strong wind", "Wind-aware flight + payload-aware arm damping, Nov 19 study", "History",
         chiplabel="EARLIER MILESTONE")
bar_chart(s, 0.45, 1.55, 6.8, 3.3, ["Ours (wind-aware + arm damping)", "Ours told true wind and mass", "L1 adaptive (tuned)", "INDI (tuned)", "PID + I (tuned)"],
          [83.3, 83.3, 53.3, 53.3, 46.7], [BLUE, V4C, ORANGE, "A3A19B", "A3A19B"], "Finished, heavy parcels")
text(s, 0.55, 4.9, 6.6, 0.4, [("25 / 30  vs  16 / 30 (L1, INDI)  vs  14 / 30 (PID + I)", {"bold": True})], size=14, color=INK)
text(s, 0.55, 5.35, 6.6, 1.5, "Test seeds 200-204, 0.3-0.5 kg, gusts x2, 30 flights per method, earlier 'no crash' rule; baselines without the arm damping. "
                             "This result motivated the fair, pre-registered study that replaced it (+19.7 pp vs tuned L1 on 1,600 missions).",
     size=12, color=MUTED)
video(s, "research_vs_L1", 7.4, 1.6, 5.4)
text(s, 7.4, 4.75, 5.4, 0.7, "Video: same-era controller vs tuned L1 (earlier controller stage, not AEGIS).", size=11.5, color=MUTED)
notes(s, "This is the result from our November 19 deck: heavy parcels in strong wind, 83 percent for our controller then, against 53 percent for "
         "tuned L1 and INDI. It used 30 flights per method and the earlier 'no crash' rule, and the baselines did not have arm damping, so we "
         "replaced it with the larger pre-registered evaluation. The independent result is the one on the headline slide.")

# 26 ----------------------------------------------------------------- mass estimation
s = base("Learning-assisted rapid mass estimation", "Better estimates, but no transport benefit when used in the controller", "Estimation", chiplabel="INDEPENDENT")
image(s, "fig22_mass_estimation_vs_time.png", 0.4, 1.5, w=6.3, h=4.4)
image(s, "fig23_mass_estimation_conventional_vs_learned.png", 6.85, 1.6, w=6.1, h=3.2)
bullets(s, 6.9, 5.0, 6.0, 1.9, ["50 ms after grasp: 30 g vs 95 g error (pooled physics calibration)",
                                "In the controller: 1749 / 1727 vs 1963 delivered with the fixed prior (development)"], size=13)
notes(s, "A residual ridge model corrects a physics estimate from 308 features of the first 100 ms after the grasp. It beats the pooled physics "
         "baseline on independent seeds, but using it in the controller never beat the simple 0.3 kg prior. AEGIS itself is not ML-controlled.")

# 27 ----------------------------------------------------------------- AQB
s = base("Outside the envelope: general-purpose benchmark", "AdaptiveQuadBench (third-party): the V4 flight-controller port ranks 6th of 9", "Scope",
         chiplabel="THIRD-PARTY")
image(s, "fig20_aqb_ranking.png", 0.55, 1.5, w=7.6, h=5.0)
bullets(s, 8.4, 1.8, 4.5, 4.8, ["Evaluated the V4 port (no arm, parcel or heading layers), never AEGIS", "6th of 9 on seed 42 and held-out seed 2026",
                                "Strong: force disturbances, largest delay margin (0.06 s)", "Weak: rotor efficiency, torque, model uncertainty"], size=14)
notes(s, "AEGIS is a transport specialist, not a universal controller. On a third-party general benchmark the V4 flight-controller port is mid-table "
         "on both seeds.")

# 28 ----------------------------------------------------------------- VIDEO failure
s = base("Where it fails: parcel protection on a sharp zigzag", "Both controllers finish the path but exceed the 0.5 g payload threshold: not delivered",
         "Failure case", chiplabel="DEVELOPMENT")
video(s, "aegis_failure", 1.97, 1.5, 9.4)
notes(s, "Chosen by rule: the first nominal heading-replication mission where both canonical V4 and AEGIS fail. Here, seed 363, zigzag, 0.4 kg, "
         "gusts x2, both stay airborne and finish, but the payload acceleration exceeds the 0.5 g threshold, so neither counts as delivered. "
         "The governor fixes heading recovery; it does not remove the acceleration peaks of abrupt path changes with a heavy parcel.")

# 29 ----------------------------------------------------------------- limitations
s = base("Limitations and negative findings", "Stated with every result", "Limitations")
card(s, 0.6, 1.7, 6.0, 1.55, "Latency", "+20 ms actuation latency: every controller tested delivered 0 of 200.", ORANGE, size=13)
card(s, 6.8, 1.7, 6.0, 1.55, "Broader transport (Addendum J)", "No superiority over NMPC with shared mass handling: −0.6 pp [−5.9, +4.6].", ORANGE, size=13)
card(s, 0.6, 3.4, 6.0, 1.55, "Envelope", "No advantage at 0.2 kg vs L1 or at the weakest gusts; range selected after development.", ORANGE, size=13)
card(s, 6.8, 3.4, 6.0, 1.55, "General benchmark", "V4 port 6th of 9 on AdaptiveQuadBench; weak under torque disturbances.", ORANGE, size=13)
card(s, 0.6, 5.1, 6.0, 1.55, "Physics", "Yaw authority 0.32 N·m; heading remains the binding limit at the strongest gusts.", ORANGE, size=13)
card(s, 6.8, 5.1, 6.0, 1.55, "Simulation only", "Attached-mass parcel without contact; no hardware validation.", ORANGE, size=13)
notes(s, "We report every negative result: latency breaks every controller, the broader J test does not show superiority over shared NMPC, "
         "the advantage is a strong-gust and heavier-parcel advantage, and all of this is simulation.")

# 30 ----------------------------------------------------------------- conclusion
s = base("", dark=True)
text(s, 0.7, 0.6, 12, 0.8, [("Conclusion", {"bold": True})], size=34, color="FFFFFF", font=HEAD)
items = ["AEGIS delivers 75.1 % of independent strong-gust missions: +19.7 pp vs tuned L1, +12.7 pp vs shared NMPC",
         "Gradual heading recovery is independently validated: +6.1 pp, more completions, no extra exceedances",
         "A quantified operating envelope: ≥ 90 % delivery up to about 2.75 m/s RMS gusts for 0.2-0.4 kg",
         "Learning improves mass estimates but not transport: the physics-based controller stays in charge",
         "A transport specialist, not a universal controller; simulation only"]
for i, it in enumerate(items):
    y = 1.7 + i * 0.95
    rect(s, 0.7, y + 0.12, 0.14, 0.5, "7FB2F0", shape=MSO_SHAPE.RECTANGLE)
    text(s, 1.05, y, 11.6, 0.8, it, size=19, color="FFFFFF")
text(s, 0.7, 6.65, 12, 0.4, "Code, registered protocols and results: github.com/Yami1106/Capstone_Ashish_Sahil (main); history: versions branch", size=12, color="A9C4EA")
notes(s, "To conclude: within its envelope, AEGIS is the most reliable controller we tested, by a large and independently verified margin; the "
         "heading governor is a small, validated improvement; and we know where it stops working. Thank you.")

prs.save(str(OUT))
print("wrote", OUT, len(prs.slides._sldIdLst), "slides")
# Cups_Y1106
