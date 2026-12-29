# 03 — Vertical Film Psychology, Microdrama Retention & Double-Hook Narrative Arcs

> **Document Class:** Production-Ready Deep Research Dossier (AI Film Director & 3D Engine Spec)  
> **Domain:** Media Psychology, Cognitive Science, Vertical Microdrama (*Duanju*), Short-Form Retention Engineering  
> **Target Format:** 9:16 Vertical Animated/Narrative Shorts (20–90s episodes; core reference: **40s serialized microdrama**)  
> **Evidence Tags Used:** `[Peer-Reviewed]` = peer-reviewed journal/conference paper · `[Academic Book/Ch.]` = scholarly monograph/chapter · `[Industry Craft]` = non-peer-reviewed screenwriting canon · `[Industry Benchmark]` = platform/marketing report (secondary-cited; treat as directional) · `[Studio Heuristic]` = operationalized production rule derived from cited theory

---

## Executive Summary & Core Production Rules

Addictive vertical films do **not** succeed because viewers have "broken attention spans." They succeed when filmmakers engineer **low extraneous cognitive load** (`Sweller, 1988`) paired with **high curiosity tension** (`Loewenstein, 1994`), **behavioral resumption urge** (`Ghibellini & Meier, 2025` meta-analysis of Ovsiankina > Zeigarnik), **unpredictable emotional reward prediction errors** (`Schultz et al., 1997`), and **intimate handheld proxemics** (`Hall, 1966`; `Mulier et al., 2021`).

| Rule ID | Production Law | Concrete Numeric Target | Theoretical Anchor |
|---|---|---|---|
| `PSY-01` | **Specific Hook Gap** | Open **1 concrete visual/verbal question** inside `0.0–3.0s` | Loewenstein (1994) `[Peer-Reviewed]` |
| `PSY-02` | **Warmth Before Wound** | Earn **≥5–7s** of relatable character likability before betrayal/loss | Zillmann (1991) + Green & Brock (2000) |
| `PSY-03` | **Nested Open Loop Handoff** | Resolve Loop A at climax (`20–28s`), **plant Loop B before `38s`** | Ovsiankina Effect; Ghibellini & Meier (2025) |
| `PSY-04` | **Peredaan (Micro-Relief)** | Insert **`3–5s` emotional exhale** after peak shock before second spike | Excitation Transfer (`Zillmann, 1971`) + WM consolidation |
| `PSY-05` | **Intimate Portrait Default** | **≥60%** of emotional beats in MCU/CU/ECU (`0.45–1.2m` equiv. scale) | Hall (1966) + Horton & Wohl (1956) |
| `PSY-06` | **Clarity vs. Mystery Split** | **World rules = 100% clear; Character motives = ambiguous** | Sweller (1988); Cowan (2001) (`~4` WM chunks) |
| `PSY-07` | **Anti-Redundancy Subtitles** | Max **2–6 words/card**, **≤1.5–2.0s**, never compete with complex SFX/props | Mayer & Moreno (2003) `[Peer-Reviewed]` |

---

## 1. Peer-Reviewed Psychological Mechanisms Behind Vertical Film Addiction

### 1.1 Information-Gap Theory of Curiosity — George Loewenstein (1994) `[Peer-Reviewed]`
- **Source:** Loewenstein, G. (1994). *Psychological Bulletin*, 116(1), 75–98. DOI: `10.1037/0033-2909.116.1.75`.
- **Core Mechanism:** Curiosity is a **cognitively induced deprivation state** triggered when a viewer perceives a specific gap between *what they know* and *what they want to know*. Unlike vague confusion, a well-framed gap feels slightly aversive—pushing the brain to keep watching solely to remove the tension.
- **Why Seconds 0–3 Are Decisive:** Curiosity requires **baseline reference knowledge** first. If the viewer knows *nothing* (abstract surreal opening), no gap forms → swipe. If the viewer knows *everything* (spoiler-heavy setup), the gap is zero → swipe. Peak pull occurs when the premise is immediately clear **and** one critical piece is conspicuously missing.
- **Operational Formula (`0–3s`):** `[Crystal-Clear Status/Action] + [Impossible/Unexpected Anomaly] = Forced Gap`.
  - *Indonesian example:* *"Aku baru mau kasih cincin ke dia… tapi di tangannya udah ada foto kuburan namaku."* (Premise = proposal; Anomaly = grave with speaker's name → exact question: *Who put it there and why is he still alive?*)
- **Failure Mode:** Withholding *who*, *where*, and *what* simultaneously creates **disorientation**, not curiosity (see Section 3).

### 1.2 Zeigarnik Effect vs. Ovsiankina Effect — The 2025 Meta-Analytic Reality Check `[Peer-Reviewed]`
- **Classic Origins:**
  - **Zeigarnik Effect (1927):** Bluma Zeigarnik observed better recall for interrupted vs. completed tasks under Kurt Lewin's field-theory model (unfulfilled goals create persistent tension).
  - **Ovsiankina Effect (1928):** Maria Ovsiankina showed people exhibit a strong behavioral urge to **resume** interrupted tasks when given the chance.
- **Critical Modern Correction:** Ghibellini, R., & Meier, B. (2025), *"Interruption, recall and resumption: a meta-analysis of the Zeigarnik and Ovsiankina effects,"* *Humanities and Social Sciences Communications*, 12(1), Art. 962, DOI: `10.1057/s41599-025-05000-w`.
  - **Zeigarnik (memory advantage) does NOT replicate robustly:** Pooled recall advantage hovered near null (`~0.99` ratio), fragile outside early-20th-century lab settings.
  - **Ovsiankina (resumption urge) HOLDS strongly:** Across pooled studies, participants spontaneously resumed interrupted tasks **~67% of the time**.
- **Design Implication for AI Directors:** Stop claiming "cliffhangers make viewers remember facts better." Their real power is **motivational compulsion**—driving profile clicks, comments, rewatches, and Part-2 follows (`Ovsiankina` urge).
- **Supporting Mechanism — Masicampo & Baumeister (2011) `[Peer-Reviewed]`:** *Journal of Personality and Social Psychology*, 101(4), 667–683, DOI: `10.1037/a0024192`. Making a **concrete plan** quiets cognitive tension of unfulfilled goals. *Reverse-engineered for series retention:* **Do not give a complete resolution at Episode end.** Instead, offer a **partial payoff** (closing Loop A) while leaving **Loop B actively interrupted mid-action** (no closure plan yet—unless explicitly pointing to *"Lanjut Part 2"* as the resumption channel).

#### Nested Open Loops Architecture (`A → B` Handoff)
```mermaid
flowchart LR
    A0["0-3s: OPEN LOOP A<br/>(Surface Mystery / Hook)"] --> A1["10-20s: ESCALATE A<br/>+ Plant Subtle Clue for B"]
    A1 --> A2["20-28s: CLOSE LOOP A<br/>(Climax Payoff = Catharsis)"]
    A2 --> B0["28-33s: PEREDAAN<br/>(Emotional Exhale / Reset)"]
    B0 --> B1["33-40s: OPEN LOOP B<br/>(Deeper Threat / Twist!)"]
    B1 --> P2["Ovsiankina Pull (~67%<br/>resumption principle):<br/>Comment / Follow / Part 2"]
```
- **Why Nested > Single Cliffhanger:** Pure withholding with zero payoff breeds viewer anger ("clickbait fatigue" → unfollow). Closing **Loop A** delivers emotional trust and validates the viewer's 28-second investment; opening **Loop B** immediately re-charges unresolved tension for Episode 2.

### 1.3 Dopamine Reward Prediction Error (RPE), "Wanting vs. Liking," & Excitation Transfer
- **Reward Prediction Error `[Peer-Reviewed]`:**
  - Schultz, W., Dayan, P., & Montague, P. R. (1997). *"A neural substrate of prediction and reward."* *Science*, 275(5306), 1593–1599.
  - Schultz, W. (2016). *"Dopamine reward prediction error coding."* *Dialogues in Clinical Neuroscience*, 18(1), 23–32.
  - **Formula:** $\text{RPE} = \text{Actual Reward} - \text{Expected Reward}$.
    - **Positive RPE** (better/more surprising than expected) → sharp phasic dopamine burst reinforcing attention/scrolling.
    - **Zero RPE** (completely predictable trope payoff) → baseline firing → boredom/swipe.
    - **Negative RPE** (promised payoff turns out fake/cheap) → dip below baseline → distrust/scroll away.
- **Incentive Salience — "Wanting" ≠ "Liking" `[Peer-Reviewed]`:**
  - Berridge, K. C., & Robinson, T. E. (1998). *Brain Research Reviews*, 28(3), 309–369. DOI: `10.1016/S0165-0173(98)00019-8`.
  - Dopamine primarily encodes **motivational salience ("wanting" / pursuit)** rather than raw hedonic pleasure ("liking"). Short-form vertical feeds function as **variable-ratio reward environments** where unpredictable alternation of micro-beats keeps "wanting" firing even when every second is not equally pleasurable.
- **Excitation Transfer & Suspense `[Peer-Reviewed / Academic Book Ch.]`:**
  - Zillmann, D. (1971). *"Excitation transfer in communication-mediated aggressive behavior."* *Journal of Experimental Social Psychology*, 7(4), 419–434. DOI: `10.1016/0022-1031(71)90075-8`.
  - Zillmann, D. (1991). *"The psychology of suspense in dramatic exposition."* In Vorderer, Wulff, & Friedrichsen (Eds.), *Suspense* (pp. 199–231). Lawrence Erlbaum.
  - **Mechanism:** Sympathetic physiological arousal decays *slower* than cognitive appraisal. Residual arousal from Beat N (e.g., slapstick panic, warm romantic flutter, sudden jump-cut) **transfers into and amplifies** Beat N+1 (e.g., heartbreak, betrayal, revelation).
  - **Rule for Editing Rhythm:** Alternate **valence polarity** (warmth/humor ↔ dread/shock) rather than sustaining one flat volume. Flat constant yelling triggers habituation (`Zero RPE`); contrast maximizes perceived shock.

### 1.4 Vertical Intimacy, Proxemics, Parasocial Bonding & Processing Fluency
- **Proxemics — Edward T. Hall (1966) `[Academic Book]`:** *The Hidden Dimension*.
  - Mapped 4 interpersonal spatial zones. Handheld smartphone viewing (`~25–40 cm` from eyes) naturally seats the **entire screen inside the viewer's physical Intimate Zone**.

| Hall Proxemic Zone | Real-World Distance | Vertical 9:16 Shot Equivalent | Psychological Effect on Phone | Recommended Share of 40s Runtime |
|---|---|---|---|---|
| **Intimate** | `0–45 cm` (`0–18 in`) | **ECU / CU** (eyes, lips, trembling hand, prop clue) | Visceral empathy, vulnerability, menace, micro-expression detection | **30–40%** (hook, twist, re-hook) |
| **Personal** | `45 cm–1.2 m` (`1.5–4 ft`) | **MCU / MS** (chest-up / waist-up conversation) | Friend/confidant bond, conversational naturalness | **35–45%** (warmth, dialogue, *peredaan*) |
| **Social** | `1.2–3.6 m` (`4–12 ft`) | **MLS / Full Two-Shot** (vertical stack/doorway) | Power imbalance, spatial clarity, blocking transitions | **15–20%** (world rules, confrontation) |
| **Public** | `3.6 m+` (`12+ ft`) | **WS / EWS** (establishing architecture) | Emotional distance; tiny faces lose read on 6" screens | **≤5–10%** (max `1.5s` establishing cut) |

- **Parasocial Interaction — Horton & Wohl (1956) `[Peer-Reviewed]`:** *Psychiatry*, 19(3), 215–229. DOI: `10.1080/00332747.1956.11023049`. Direct-to-lens eye contact (especially in 9:16 where top lens sits near eye level) mimics face-to-face reciprocity, accelerating one-sided emotional attachment to fictional characters—even stylized 3D avatars.
- **Vertical Processing Fluency — Mulier, Slabbinck & Vermeir (2021) `[Peer-Reviewed]`:** *"This Way Up: The Effectiveness of Mobile Vertical Video Marketing."* *Journal of Interactive Marketing*, 55, 1–15. DOI: `10.1016/j.intmar.2020.12.002`.
  - Large-scale field study + lab experiments found **9:16 vertical video produces greater processing fluency, less physical/cognitive effort (no phone rotation), and higher consumer engagement** than horizontal 16:9 on mobile.
  - **Demographic Caveat:** Effect is **moderated by age**—significantly stronger for **Gen Z** than older cohorts (Gen X/Y) more habituated to landscape framing. (Note: sample studied marketing ads, not 40s fictional drama; directionally generalizes to ergonomic fluency.)
- **Narrative Transportation — Green & Brock (2000) `[Peer-Reviewed]`:** *Journal of Personality and Social Psychology*, 79(5), 701–721. DOI: `10.1037/0022-3514.79.5.701`. When viewers are deeply absorbed (*transported*), counterarguing drops and emotional beliefs/empathy sharpen—allowing stylized worlds (e.g., beveled-block 3D or heightened melodrama) to hit with live-action emotional weight *provided* continuity remains unbroken.

### 1.5 Verified Empirical Research on Short-Form Video & Microdramas (*Duanju*)

| Study (Year) | Venue & Evidence Type | Key Empirical Findings | Limitations / Scope Caveats |
|---|---|---|---|
| **Su et al. (2021)** | *NeuroImage*, 237, 118136. DOI: `10.1016/j.neuroimage.2021.118136` `[Peer-Reviewed fMRI]` | Viewing **personalized TikTok clips** (vs. generic clips) triggered significantly higher activation in **Default Mode Network (DMN)** sub-components and **Ventral Tegmental Area (VTA)** (midbrain dopamine hub), plus stronger coupling with visual/auditory & frontoparietal networks. Lower self-control correlated with problematic-use symptoms. | Young adult sample (ages 17–31, mean ~23–24; exact *N* not reproduced in retrieved summary). **Cross-sectional** (cannot prove causality) and performed supine inside MRI scanner (lower ecological validity than casual bed/commute scrolling). |
| **Guo, Kim & Rubin (2014)** | *ACM L@S '14*, 41–50. DOI: `10.1145/2556325.2566239` `[Peer-Reviewed]` | Empirical log study of edX MOOC videos showed **shorter videos drive far higher completion/engagement** (peak engagement clustered `<6 min`). | **Educational domain caveat:** MOOCs differ from entertainment TikToks; useful only for establishing the monotonic *duration–dropout pressure* curve, **not** exact 3-second TikTok hook ratios. |
| **Kalakutskaya (2026)** | *Culture and Art (Культура и искусство)*, Issue 8. DOI: `10.7256/2454-0625.2026.8.80722` `[Peer-Reviewed]` | Defines vertical microdrama (*duanju*) episodes as **compressed "micro-conflict units"** engineered for "clip-based thinking": inciting conflict → escalation → micro-climax → twist within 1–2 min. | Theoretical/dramaturgical analysis rather than controlled eye-tracking or fMRI retention experiment. |
| **Jayanti (2026)** | *Southeast Asian Language and Literature Studies (SALLS)*, BRIN, 3(1), 68–89. DOI: `10.55981/salls.2026.16777` `[Peer-Reviewed — Indonesia]` | Corpus study of **`n=200` Indonesian titles** of Chinese vertical microdramas on YouTube via Lexical Trigger–Persuasion Framework (LTPF): **Curiosity Gap = `46.0%`** and **Positive-Emotion Valence = `46.5%`** (nearly equal, **only `22.6–22.8%` overlap** → distinct entry routes!). **Status + Relational = `55.6%`** vs. Status + Economic = **`1.6%`**. **Romance = `85.0%`**; **Rebirth/Second-Chance = `9.5%`**. | Analyzes **Indonesian YouTube titles**, not inside-episode second-by-second retention curves or TikTok FYP watch-through data. Strongest direct Indonesian empirical anchor for *hook packaging*. |
| **TikTok for Business (multi-year reports)** | Marketing Creative Guides `[Industry Benchmark — secondary-cited]` | Frequently cited platform benchmark: **~`63%` of top-performing / highest-CTR videos** communicate their key message or hook within the **first `3` seconds**. | Commercial ad metric (CTR), self-reported by platform, **not peer-reviewed**. Treat as directional gatekeeping threshold, not universal drama law. |

> **Actionable Takeaway from Jayanti (2026) for Indonesian Packaging:** For episode titles/captions/opening text overlays, **pick ONE sharp persuasive lane**—either **Curiosity Gap** (mystery/contradiction) *or* **Positive-Emotion/Status Valence** (wish fulfillment/justice/warmth)—instead of cramming both into a cluttered sentence. Note that Indonesian audiences respond heavily to **relational status tension** (`55.6%`), not just raw money flexing (`1.6%`).

---

## 2. Structural Comparison & The Engineered Double-Hook Vertical Arc

### 2.1 Classical Frameworks vs. Engineered Vertical Retention Arc

| Dimension | Freytag's Pyramid (1863) `[Academic Book]` | Dan Harmon Story Circle `[Industry Craft]` | Engineered Vertical Microdrama Arc `[Studio Heuristic]` |
|---|---|---|---|
| **Origin** | *Die Technik des Dramas* (S. Hirzel, Leipzig) | 8-beat distillation of Campbell (1949) *The Hero with a Thousand Faces* | Synthesized from Loewenstein (1994), Ovsiankina/Ghibellini & Meier (2025), Zillmann (1971/1991), *duanju* craft |
| **Target Runtime** | 90–180 min stage/feature | 22–60 min TV / sitcom episode | **20–90 sec** (reference: **40s** 9:16 short) |
| **Opening Move** | Exposition (introduce normal world slowly) | Step 1: Zone of Comfort (`You`) | **`0–3s` In-Medias-Res Hook** (world rule + anomaly first; comfort comes *after* hook!) |
| **Midpoint Peak** | Act III Climax (`~50%`) | Step 5: `Find` (wanted thing) | **`20–28s` Climax / Reversal** (closes Loop A; ~50–70% mark) |
| **Post-Climax Beat** | Extended Falling Action → Catastrophe/Resolution | Steps 6–8: `Take → Return → Change` | **`28–33s` Peredaan (3–5s exhale)** → **`33–40s` Rising Re-Hook (Loop B cliffhanger!)** |
| **Core Algorithm Failure if Used Raw** | Opening exposition causes massive `0–3s` swipe-off | Full closure at Step 8 lowers Ep. 2 resumption urge | Overuse of fake twists without closing Loop A causes *Negative RPE* viewer betrayal |

### 2.2 The 40-Second Double-Hook Narrative Tension Curve

```mermaid
xychart-beta
    title "Engineered 40s Double-Hook Vertical Tension Curve (Relative Arousal 0-100)"
    x-axis "Time (seconds)" [0, 3, 6, 10, 15, 20, 24, 28, 31, 33, 36, 40]
    y-axis "Dramatic Tension / Arousal" 0 --> 100
    line [68, 76, 42, 50, 66, 82, 96, 88, 36, 40, 74, 99]
```
*Note: Curve illustrates relative dramatic tension (`[Studio Heuristic]` mapping). Note the deliberate dip at `3–10s` (humanize/warmth—contrast builds empathy!) and the critical **`28–33s` Peredaan** valley (`36–40`) that makes the `33–40s` second spike (`99`) hit far harder via Zillmann's Excitation Transfer + cognitive processing.*

### 2.3 Beat-by-Beat Production Blueprint (40s Reference Episode)

| Beat & Time | Share | Dramatic Function | Psychological Mechanism | Loop State | Default Framing (Hall) & Cut Cadence | Audio / SFX & Music Cue | Natural Indonesian Example Beat (Original 3D Microdrama) | Common Failure Mode |
|---|---|---|---|---|---|---|---|---|
| **1. Pattern-Interrupt Hook** (`0–3s`) | `7.5%` | Instant clear premise + visual/verbal shock or impossible anomaly. Zero logos/intros. | Loewenstein Info-Gap (`0–3s`); TikTok 3s gatekeeper `[Industry Benchmark]` | **Open Loop A** | **CU/ECU** (`0.5–1.0m` feel), high visual contrast, movement on frame 1. `2–3` cuts (`0.8–1.5s/shot`). | Sharp transient SFX (`record-scratch` / glass clink / slam) + crisp voice line ≤10 words + bold 2–4 word caption. | *(ECU tangan berdarah pegang kunci kos)* **"Setiap malam jam 12, kamar 4 selalu kebuka sendiri…"** | Slow establishing aerial, logo sting, or cryptic poetic prose nobody understands. |
| **2. Inciting Question + Relatable Warmth** (`3–10s`) | `17.5%` | Answer *"Who do we care about?"* Show likable charm/vulnerability/humor so the coming blow **hurts**. | Green & Brock Transportation; Affective Contrast / Zillmann disposition setup | Hold Loop A; ground stakes | **MCU/MS** (Personal zone), warmer key light, direct eye-line/gentle micro-expression. `2–3` cuts (`2.0–3.0s/shot`). | Light ambient/warm acoustic bed, soft comedic foley or sigh. | *(Raka ketawa gugup kasih teh hangat ke Nisa)* **"Nisa bilang ini cuma kucing. Aku juga pengen percaya… biar nggak diusir dari kos murah ini."** | Jumping straight to screaming misery with zero likability → viewer feels nothing. |
| **3. Escalation / Complication** (`10–20s`) | `25%` | Raise stakes, add time pressure or social taboo, **plant 1 concrete visual clue** (Chekhov prop) for Loop B. | Variable Reward build; schema tension + residual arousal accumulation | Escalate Loop A; **seed Clue B** | Mix **MS → CU** tightening gradually. Show clue prop cleanly in frame center `≥1.0s`. `4–5` cuts (`1.8–2.5s/shot`). | Low rhythmic pulse/heartbeat enters underneath; ambient noises drop out slightly before peak. | *(Jam 23:59; Raka intip celah pintu—**rekaman CCTV HP** & gelang merah Nisa tergeletak)* **"Tapi pas kutunggu di lorong, pintu kamar 4 malah kebuka dari *dalam*."** | Adding unrelated subplots or burying the Clue B prop in cluttered edge of frame (`9:16` UI safe-zone!). |
| **4. Climax / Reversal** (`20–28s`) | `20%` | Deliver sharp **Positive RPE** shock/twist answering the opening question (Loop A). | Schultz RPE spike; Zillmann Excitation Transfer from Beats 2–3 | **CLOSE Loop A** (catharsis/trust!) | Snap **CU → ECU** reaction double-beat (reveal shot → face shock reaction `≥1.2s`). `3–4` cuts (`1.0–2.0s/shot`). | **Audio drop/vacuum (`0.3–0.5s` silence)** → booming reveal sting + gasp/breath. | *(Pintu terbuka: di dalam cuma ada **kamar kosong**, tapi foto Raka tertempel di dinding dengan tulisan 'PENYEWA #4' dicoret)* **"Di balik pintu… nggak ada Nisa. Cuma papan nama: penghuni ke-4 yang hilang."** | Unfair "it was all a dream" fake-out (**Negative RPE** → unfollow) or skipping the reaction shot. |
| **5. Falling Beat / Micro-Relief ("Peredaan")** (`28–33s`) | `12.5%` | **Crucial exhale (`3–5s`).** Let viewer absorb the blow, reset baseline tension, feel fleeting false safety or grief. | Cognitive consolidation (`Sweller` load flush) + contrast springboard for Beat 6 | Brief pause (Loop A settled; false closure!) | **MCU/MS** slightly wider framing, softer breath rhythm, slowed motion/still hold. `1–2` cuts (`2.0–3.0s/shot`). | Music fades to lone room tone, cricket/AC hum, slow inhale/exhale SFX. | *(Raka mundur, ketawa lega kecut, pegang bahu Nisa yang tiba-tiba muncul di belakangnya)* **"Oh syukurlah, kirain kamu kenapa-kenapa…"** | Cutting too fast into Beat 6 with zero exhale → emotional flattening & cognitive fatigue. |
| **6. Second Rising Spike (Re-Hook / Cliffhanger)** (`33–40s`) | `17.5%` | **Twist the knife!** Flip Beat 5's false relief into a **deeper, more personal unanswered question** tied to Clue B. Cut abruptly on peak! | **Ovsiankina Resumption Urge** (~67% pull) + Loewenstein Gap #2 | **OPEN Loop B** (hard cut before closure!) | **Hard snap to ECU** (eye contact / prop detail from Beat 3). `2` rapid cuts (`1.0–1.5s`) + **instant black/freeze cut** (zero outro card!). | Sudden sub-bass riser / discordant chime → **cut dead on syllable/action** (hard silence triggers comment impulse + rewatch loop!). | *(ECU Nisa tersenyum tanpa berkedip; **HP Raka di tangan berbunyi**—video dari kamar 4 menunjukkan Nisa *belum pernah keluar sejak 2021*)* **"…tunggu. Kalau kamu di sini… siapa yang lagi manggil aku di rekaman ini?"** *(CUT!)* | Adding a 4-second *"Jangan lupa follow & subscribe"* outro that destroys the Ovsiankina charge! |

> **Why `Peredaan` (`28–33s`) Is the Secret Weapon:** Amateur short-form directors hold arousal at `90/100` for 40 straight seconds, causing sensory numbing (zero contrast = zero RPE). Giving the brain `3–5s` of *"oh, okay, it's over"* drops expected tension to `~36–40`, making the `33–40s` knife-twist register as a **massive `+60` Positive/Shock Prediction Error** instead of `+5`.

### 2.4 Scaling Table Across Vertical Runtimes (`[Studio Heuristic]`)

| Runtime | Hook | Warmth / Question | Escalation + Clue B | Climax (Close A) | *Peredaan* (Exhale) | Re-Hook (Open B) | Best Use Case |
|---|---|---|---|---|---|---|---|
| **20s** (Ultra-punch) | `0–2.5s` | `2.5–6s` | `6–11s` | `11–14.5s` | `14.5–16.5s` | `16.5–20s` | Single visual gag / jump-twist teaser |
| **30s** (Standard FYP) | `0–3s` | `3–8s` | `8–16s` | `16–22s` | `22–25s` | `25–30s` | High-velocity comedic drama / loopable myth |
| **40s** (Core Double-Hook) | `0–3s` | `3–10s` | `10–20s` | `20–28s` | `28–33s` | `33–40s` | **Sweet spot for serialized vertical 3D drama** |
| **60s** (*Duanju* Lite) | `0–3s` | `3–14s` | `14–32s` | `32–44s` | `44–50s` | `50–60s` | Two-character moral conflict + Part-2 cliffhanger |
| **90s** (Full *Duanju* Ep.) | `0–4s` | `4–18s` | `18–52s` (2 micro-turns) | `52–68s` | `68–76s` | `76–90s` | Paywall/episode-end cliffhanger unit |

### 2.5 When to Use vs. When to Avoid the Double-Hook Arc

| Scenario / Goal | Double-Hook (Loop A → *Peredaan* → Loop B) | Single-Loop Complete Payoff | Slow-Burn Poetic / Slice-of-Life |
|---|---|---|---|
| **Serialized Mystery / Horror / Revenge *Duanju*** | **USE (Primary Choice)** — maximizes Part-2 demand & comments | Avoid (kills binge urge) | Avoid (catastrophic 0–3s drop-off) |
| **Standalone Comedy Sketch / Branded Ad** | Avoid unless building mascot series (can feel frustrating) | **USE** — deliver full laugh/catharsis → shares & saves | Avoid |
| **Episode Finale (Series End)** | Avoid (leaves resentment unless Season 2 greenlit!) | **USE** — close Loop B cleanly for *Positive RPE* trust | Optional coda (`5–8s` warm exhale) |
| **Emotional Tearjerker / Nostalgia Reel** | Use **soft variant** (warm memory = A, bitter-sweet twist = B) | **USE** — full emotional release boosts DM shares | Use *only* with strong aesthetic hook in `0–3s` |

---

## 3. Why Ambiguous Copywriting Kills Retention (Cognitive Load Theory)

### 3.1 Cognitive Architecture Foundations `[Peer-Reviewed]`
- **Sweller, J. (1988).** *"Cognitive load during problem solving: Effects on learning."* *Cognitive Science*, 12(2), 257–285. DOI: `10.1207/s15516709cog1202_4`.
- **Sweller, J., Ayres, P., & Kalyuga, S. (2011).** *Cognitive Load Theory.* Springer. DOI: `10.1007/978-1-4419-8126-4`.
- **Cowan, N. (2001).** *"The magical number 4 in short-term memory: A reconsideration of mental storage capacity."* *Behavioral and Brain Sciences*, 24(1), 87–114. DOI: `10.1017/s0140525x01003922`.
  - Working memory holds only **`~4` meaningful chunks** at once under novel conditions (revised downward from Miller's classic 7±2). On a TikTok feed, the viewer also devotes capacity to thumb-scrolling readiness, background audio, UI icons, and reading captions → **effective story budget ≈ 2–3 new concepts per beat!**
- **Three Load Types Mapped to Vertical Film:**
  1. **Intrinsic Load:** Core story complexity (e.g., *"time-looping elevator"*). Manage via familiar schemas/tropes (*duanju* shortcut).
  2. **Extraneous Load (THE RETENTION KILLER):** Mental effort wasted decoding **bad writing, unclear spatial blocking, ambiguous pronouns, tiny subtitles, or audio-visual mismatch**. When Extraneous + Intrinsic > `~4` chunks → viewer instantaneously swipes because **confusion mimics boredom**.
  3. **Germane Processing (PRODUCTIVE):** Mental effort spent *theorizing about motives, predicting twists, noticing Clue B*—this is **fun** and drives comments!

### 3.2 Multimedia Design Rules — Mayer & Moreno (2003) `[Peer-Reviewed]`
- **Source:** Mayer, R. E., & Moreno, R. (2003). *"Nine ways to reduce cognitive load in multimedia learning."* *Educational Psychologist*, 38(1), 43–52. DOI: `10.1207/S15326985EP3801_6`.

| Multimedia Principle | Direct Vertical 9:16 Film Application | Quantitative Limit / Engine Gate |
|---|---|---|
| **Coherence (Cut Distractors)** | Strip decorative B-roll, random meme SFX, and unmotivated camera shakes during key dialogue clues. | **0** unrelated visual gags during Beats 1, 4, and 6. |
| **Signaling (Pre-Cue Focus)** | Visually highlight Clue B (rack focus, lighting contrast, brief pointer framing) when planted in Beat 3. | Clue prop occupies **≥12–18% frame height** inside safe zone for **≥1.0s**. |
| **Spatial Contiguity** | Place kinetic subtitles near the lower-center eye-line (above TikTok caption bar, below face chin)—never top corner during action. | Keep critical text & clues inside **9:16 Safe Zone** (avoid bottom `20%`, right `15%`, top `10%`). |
| **Redundancy / Split-Attention** | **Never** display a long different sentence on screen *while* VO narrates another sentence. Either match exact short spoken keywords OR let text be concise anchor label. | **2–6 words/caption card**; reading speed **≤160–180 wpm**; max **1 new concept/shot**. |
| **Segmenting / Off-loading** | Use Beat 5 (*Peredaan*) and `0.3s` pre-twist silence to let visual + auditory working memory flush before Beat 6. | **≥0.3s audio breath** before major reversal; **≤3 named characters** introduced in 40s. |

### 3.3 The Golden Separation Law: Clarity vs. Mystery

> **LAW `PSY-06`:** **WORLD RULES & STAKES = 100% CRYSTAL CLEAR** (zero extraneous load). **CHARACTER MOTIVES, SECRETS & OUTCOMES = MYSTERIOUS** (high germane curiosity gap).

| Story Element | Ambiguous (Kills Retention — High Extraneous Load) | Engineered Mystery (Drives Rewatches — Zero Extraneous Load) |
|---|---|---|
| **Indonesian Hook Copy** | *"Kadang hal yang kita kira nyata ternyata bukan bayangan dari masa lalu yang sunyi…"* (Poetic, zero referent, 0 stakes!) | *"Gaji pertamaku Rp3 juta. Tapi bosku transfer Rp300 juta… terus besoknya dia hilang."* (Crystal-clear rules/numbers; sharp motive mystery!) |
| **Pronoun & Spatial Referent** | *"Dia ngasih itu ke sana pas waktu itu kejadian."* (Who is *dia*? What is *itu*?) | *"Ibu ngasih kunci brankas ke **Raka** — padahal **Raka** baru meninggal minggu lalu."* (Named actors, concrete prop, impossible contradiction!) |
| **Supernatural / Sci-Fi Premise** | Shows glowing orbs and whispered Latin with no rule. | *"Aturan lift lantai 13: jangan tekan 'Tutup' kalau ada yang manggil namamu."* (1-sentence clear rule → instant suspense!) |
| **Episode 2 Title / Caption** | *"Rahasia yang terpendam akhirnya mulai terungkap… Part 2"* (Vague clickbait.) | *"Kenapa nama Raka dicoret di daftar penghuni kamar 4? (Part 2)"* (Specific Curiosity Gap matching Jayanti, 2026 findings!) |

### 3.4 Pre-Flight Cognitive Load & Clarity Audit (Pass/Fail Gates)
- [ ] **No-Context First-Frame Test:** Mute audio at `t=1.0s`. Can a stranger name *who*, *where*, and *what abnormal thing* is happening? If NO → **FAIL** (rewrite Hook shot).
- [ ] **Audio-Only Radio Test:** Close eyes for `0–10s`. Are speaker identities, stakes, and core rule clear without guessing vague pronouns? If NO → **FAIL** (replace *itu/dia/hal ini* with concrete nouns/names).
- [ ] **Chunk Budget Test:** Count newly introduced lore terms, character names, and timelines in `0–15s`. Total **≤3 chunks**? If `>3` → **FAIL** (move lore to Ep. 2).
- [ ] **Single Persuasive Lane Test (`Jayanti, 2026`):** Does the title/hook caption commit cleanly to *either* **Curiosity Gap** *or* **Emotional/Status Valence**? If muddy mix → **FAIL**.
- [ ] **UI Collision Test:** Are subtitles, faces, and Clue B outside TikTok's overlay UI (`bottom 20%`, `right 15%`, `top 10%`)? If NO → **FAIL**.

---

## 4. Executable Spec for AI Film Director / 3D Engine

Downstream scripting/3D-blocking agents can validate any 40-second vertical episode blueprint against this structured schema:

```yaml
episode_arc_validation:
  format: "9:16_vertical"
  target_duration_sec: 40
  safe_zone_margins: { top_pct: 10, bottom_pct: 20, right_pct: 15, left_pct: 5 }
  global_constraints:
    max_named_characters_introduced: 3     # Cowan (2001) ~4 WM chunk ceiling
    max_new_world_rules_per_episode: 1     # Sweller (1988) intrinsic load cap
    max_words_per_caption_card: 6          # Mayer & Moreno (2003) anti-redundancy
    min_intimate_or_personal_ratio: 0.70   # Hall (1966) CU/ECU + MCU/MS combined
    forbid_outro_cta_card_after_rehook: true # Preserve Ovsiankina charge
  beats:
    - { id: 1, name: "hook",       range_s: [0, 3],   shots: [2, 3], scale: ["ECU","CU"],  loop_op: "OPEN_A",  max_dialogue_words: 10 }
    - { id: 2, name: "warmth",     range_s: [3, 10],  shots: [2, 3], scale: ["MCU","MS"],  loop_op: "HOLD_A",  requires_likability_signal: true }
    - { id: 3, name: "escalation", range_s: [10, 20], shots: [4, 5], scale: ["MS","CU"],   loop_op: "SEED_B",  clue_b_min_hold_s: 1.0, clue_b_min_height_pct: 12 }
    - { id: 4, name: "climax",     range_s: [20, 28], shots: [3, 4], scale: ["CU","ECU"],  loop_op: "CLOSE_A", pre_reveal_silence_s: 0.3, reaction_hold_min_s: 1.2 }
    - { id: 5, name: "peredaan",   range_s: [28, 33], shots: [1, 2], scale: ["MCU","MS"],  loop_op: "PAUSE",   music_state: "minimal_room_tone" }
    - { id: 6, name: "re_hook",    range_s: [33, 40], shots: [2, 2], scale: ["ECU"],       loop_op: "OPEN_B",  cut_on_peak_action: true }
```

### Decision Matrix: Diagnostic Fixes for Retention Drop-Offs

| Drop-Off Pattern in Analytics | Likely Psychological Failure | Exact Production Fix |
|---|---|---|
| **Sharp cliff at `0–3s`** (`>45–55%` swipe) | No clear Information Gap (`Loewenstein`) OR high extraneous load / slow intro (`Sweller`) | Replace opening with ECU anomaly + concrete rule sentence in frame 1; cut logo/establishing WS. |
| **Steady bleed at `5–15s`** | Viewer doesn't care (*missing Warmth/Transportation*) OR lore overload (`>3` chunks) | Inject 4–6s of relatable charm/humor/vulnerability; delete exposition terms; simplify to 1 clear stake. |
| **Drop right after `20–28s` Climax** | Loop A closed cleanly **with zero *Peredaan* or no Clue B** → viewer feels "done" and swipes | Seed visual Clue B at `12–18s`; add `3–5s` exhale (`Peredaan`); launch sharper Loop B at `33s`. |
| **Low Part-2 clicks / comments despite high watch time** | Loop B is too vague (*"What happens next?"*) OR fake-out twist caused **Negative RPE** | Make Loop B a **specific binary/accusatory question** (*"Siapa yang kirim video itu?"*) and guarantee Loop A payoff was genuinely earned. |
| **Angry comments / unfollows on Ep. 2** | **Repeated Open-Loop Exhaustion** (never closing Loop B either) | Always close **previous episode's Loop B** inside Ep. 2's Climax (`20–28s`) before opening Loop C! |

---

## 5. Verified Sources & Evidence Register

> Every citation below was directly verified via web search in this research session. No authors, volumes, pages, statistics, or DOIs are fabricated.

1. **Loewenstein, G. (1994).** The psychology of curiosity: A review and reinterpretation. *Psychological Bulletin*, 116(1), 75–98. DOI: `10.1037/0033-2909.116.1.75`. `[Peer-Reviewed]` — *Grounds Information-Gap Theory & 0–3s cognitive gap mechanics.*
2. **Ghibellini, R., & Meier, B. (2025).** Interruption, recall and resumption: a meta-analysis of the Zeigarnik and Ovsiankina effects. *Humanities and Social Sciences Communications*, 12(1), Art. 962. DOI: `10.1057/s41599-025-05000-w`. `[Peer-Reviewed Meta-Analysis]` — *Refutes universal Zeigarnik memory recall advantage (~0.99 ratio); validates Ovsiankina task-resumption urge (~67%).*
3. **Masicampo, E. J., & Baumeister, R. F. (2011).** Consider it done! Plan making can eliminate the cognitive effects of unfulfilled goals. *Journal of Personality and Social Psychology*, 101(4), 667–683. DOI: `10.1037/a0024192`. `[Peer-Reviewed]` — *Explains cognitive tension release vs. keeping narrative loops open.*
4. **Schultz, W., Dayan, P., & Montague, P. R. (1997).** A neural substrate of prediction and reward. *Science*, 275(5306), 1593–1599. `[Peer-Reviewed]` — *Foundational dopamine Reward Prediction Error (RPE) discovery.*
5. **Schultz, W. (2016).** Dopamine reward prediction error coding. *Dialogues in Clinical Neuroscience*, 18(1), 23–32. `[Peer-Reviewed Review]` — *Formalizes positive/zero/negative RPE coding.*
6. **Berridge, K. C., & Robinson, T. E. (1998).** What is the role of dopamine in reward: Hedonic impact, reward learning, or incentive salience? *Brain Research Reviews*, 28(3), 309–369. DOI: `10.1016/S0165-0173(98)00019-8`. `[Peer-Reviewed]` — *Distinguishes dopamine "wanting" (incentive salience) from hedonic "liking".*
7. **Zillmann, D. (1971).** Excitation transfer in communication-mediated aggressive behavior. *Journal of Experimental Social Psychology*, 7(4), 419–434. DOI: `10.1016/0022-1031(71)90075-8`. `[Peer-Reviewed]` — *Residual physiological arousal intensifies subsequent emotional beat.*
8. **Zillmann, D. (1991).** The psychology of suspense in dramatic exposition. In P. Vorderer, H. J. Wulff, & M. Friedrichsen (Eds.), *Suspense: Conceptualizations, Theoretical Analyses, and Empirical Explorations* (pp. 199–231). Lawrence Erlbaum Associates. `[Academic Book Ch.]` — *Suspense theory & emotional contrast.*
9. **Hall, E. T. (1966).** *The Hidden Dimension.* (Foundational proxemics taxonomy: intimate `0–18 in`, personal `1.5–4 ft`, social `4–12 ft`, public `12+ ft`). `[Academic Book]` — *Spatial basis for 9:16 portrait close-up intimacy.*
10. **Horton, D., & Wohl, R. R. (1956).** Mass communication and para-social interaction: Observations on intimacy at a distance. *Psychiatry*, 19(3), 215–229. DOI: `10.1080/00332747.1956.11023049`. `[Peer-Reviewed]` — *Origin of parasocial bonding.*
11. **Mulier, L., Slabbinck, H., & Vermeir, I. (2021).** This way up: The effectiveness of mobile vertical video marketing. *Journal of Interactive Marketing*, 55, 1–15. DOI: `10.1016/j.intmar.2020.12.002`. `[Peer-Reviewed]` — *Vertical 9:16 processing fluency & Gen Z moderation. Caveat: advertising context.*
12. **Green, M. C., & Brock, T. C. (2000).** The role of transportation in the persuasiveness of public narratives. *Journal of Personality and Social Psychology*, 79(5), 701–721. DOI: `10.1037/0022-3514.79.5.701`. `[Peer-Reviewed]` — *Narrative immersion & empathy.*
13. **Su, C., Zhou, H., Gong, L., Teng, B., Geng, F., & Hu, Y. (2021).** Viewing personalized video clips recommended by TikTok activates default mode network and ventral tegmental area. *NeuroImage*, 237, 118136. DOI: `10.1016/j.neuroimage.2021.118136`. `[Peer-Reviewed fMRI]` — *Neurobiology of personalized TikTok feeds. Caveat: young adult sample, cross-sectional, MRI scanner setting.*
14. **Guo, P. J., Kim, J., & Rubin, R. (2014).** How video production affects student engagement: An empirical study of MOOC videos. *Proc. First ACM Conference on Learning @ Scale (L@S '14)*, 41–50. DOI: `10.1145/2556325.2566239`. `[Peer-Reviewed]` — *Duration–engagement drop-off. Caveat: educational MOOCs, not FYP drama.*
15. **Kalakutskaya, E. A. (2026).** The microdrama phenomenon: A new language of serial drama in the age of clip-based thinking. *Культура и искусство (Culture and Art)*, Issue 8. DOI: `10.7256/2454-0625.2026.8.80722`. `[Peer-Reviewed]` — *Duanju micro-conflict unit dramaturgy. Caveat: qualitative/theoretical.*
16. **Jayanti, C. T. (2026).** Persuasive strategies in Indonesian titles of Chinese vertical microdramas on YouTube. *Southeast Asian Language and Literature Studies (SALLS)*, BRIN, 3(1), 68–89. DOI: `10.55981/salls.2026.16777`. `[Peer-Reviewed — Indonesia]` — *Empirical `n=200` Indonesian microdrama title strategies (Curiosity Gap 46.0%, Positive-Emotion 46.5%, Status+Relational 55.6% vs. Economic 1.6%). Caveat: title corpus, not watch-time curve.*
17. **Sweller, J. (1988).** Cognitive load during problem solving: Effects on learning. *Cognitive Science*, 12(2), 257–285. DOI: `10.1207/s15516709cog1202_4`. `[Peer-Reviewed]` — *Foundational Cognitive Load Theory.*
18. **Sweller, J., Ayres, P., & Kalyuga, S. (2011).** *Cognitive Load Theory.* Springer. ISBN `978-1-4419-8125-7` / DOI: `10.1007/978-1-4419-8126-4`. `[Academic Book]` — *Modern evolutionary CLT framework.*
19. **Cowan, N. (2001).** The magical number 4 in short-term memory: A reconsideration of mental storage capacity. *Behavioral and Brain Sciences*, 24(1), 87–114. DOI: `10.1017/s0140525x01003922`. `[Peer-Reviewed]` — *~4 chunk working memory ceiling.*
20. **Mayer, R. E., & Moreno, R. (2003).** Nine ways to reduce cognitive load in multimedia learning. *Educational Psychologist*, 38(1), 43–52. DOI: `10.1207/S15326985EP3801_6`. `[Peer-Reviewed]` — *Coherence, signaling, contiguity, redundancy, segmenting rules.*
21. **Freytag, G. (1863).** *Die Technik des Dramas.* S. Hirzel, Leipzig. `[Classic Dramatic Treatise / Craft]` — *Baseline 5-act dramatic pyramid.*
22. **Campbell, J. (1949).** *The Hero with a Thousand Faces.* Pantheon Books. (Adapted into Dan Harmon's 8-step Story Circle `[Industry Craft]`).
23. **TikTok for Business 3-Second Hook Benchmark (secondary-cited marketing summaries).** ~63% of top-performing / high-CTR videos deliver their key message or hook inside the first 3 seconds. `[Industry Benchmark]` — *Not independently peer-reviewed; ad-CTR context.*
