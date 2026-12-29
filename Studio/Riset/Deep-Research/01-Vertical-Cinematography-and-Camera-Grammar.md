# 01 — Vertical Cinematography & Camera Grammar (9:16 Short Cinema)

> **Purpose:** Production-ready camera, lens, staging, and editing grammar engineered for native **9:16 (1080×1920)** vertical short cinema and programmatic 3D film engines (e.g., Three.js, Blender, Unreal).  
> **Evidence Tagging:** Every rule is labeled by source tier:
> - `[Academic]` — Peer-reviewed journal, conference paper, or scholarly book chapter.
> - `[Craft Manual]` — Foundational cinematography or editing textbook.
> - `[Industry / Heuristic]` — Trade guide, platform UI spec, or studio production range requiring creative tuning per project.

---

## 0. The 9:16 Paradigm Shift: From X-Axis Horizon to Y/Z-Axis Column

Classical cinema (`4:3`, `16:9`, `2.39:1`) privileges **lateral X-axis staging** (side-by-side blocking and wide pans). In **9:16 (`aspect = 0.5625`)**, horizontal real estate drops dramatically relative to height `[Academic]` (Ross, 2014; Tandian, 2026).

* **Historical Anchor:** Sergei Eisenstein's 1930 essay *"The Dynamic Square"* argued against forcing all cinema into horizontal rectangles because it suppresses vertical composition `[Academic]` (Eisenstein, [1930] 1988).
* **Modern Empirical Reality:** In Indonesian vertical microdramas, narrow 9:16 frames create *"framing disruption"* that physically restrains intimacy in traditional horizontal romance shots (e.g., *medium two-shot*), forcing creators to invent compensatory blocking or even rotate cameras 90° during specific setups `[Academic]` (Tandian, 2026).
* **3D Engine Rule — The Three-Layer Column:** Replace horizontal left-right composition with stacked **Z-axis depth** and **Y-axis verticality** `[Academic]` (Ross & Glen, 2014; vertical cinema staging research):
  1. **Foreground (0.3–1.2 m from lens):** Interactive anchor, soft-focus framing edge (doorframe, shoulder, rain glass, hanging cloth, coffee cup rim). Creates tactile depth.
  2. **Midground (1.2–3.5 m):** Primary acting plane — dialogue, facial micro-expressions, hands.
  3. **Background (3.5 m+):** Towering vertical context (stairs, neon signs, bookshelves, rain-streaked windows, silhouette of a rival or memory).

### 0.1 TikTok / Reels / Shorts Safe Zone (1080×1920 Native Canvas)
`[Industry / Heuristic]` — Exact UI occlusion margins vary slightly by OS, app version, and ad format, so use conservative inner margins for **critical faces, eyes, props, and subtitles**:

| Region | Approximate Occluded Area | Pixel Range (1080×1920) | Director's Rule |
| :--- | :--- | :--- | :--- |
| **Top Bar** (Tabs, Search, LIVE) | Top ~10–12% | `y = 0..220 px` | Sky/ceiling/headroom margin only; zero critical titles or eyes. |
| **Right Rail** (Like, Comment, Bookmark, Share, Audio Disc) | Right ~15–22% | `x = 850..1080 px` | Never park primary eyes, active hands, or right-edge subtitles here. Bias subjects slightly left of center (`x ≈ 460–520 px`). |
| **Bottom Block** (Handle, Caption, Audio, CTA) | Bottom ~22–34% | `y = 1280..1920 px` | Keep hero props, lower-body gestures, and dialogue captions above `y = 1260 px` (or upper-middle safe area). |
| **Golden Vertical Safe Zone** | Inner action box | `x = 90..840 px`, `y = 240..1260 px` | Place primary eyeline at **25–33% down from top (`y ≈ 480–630 px`)**. |

### 0.2 Full-Frame 35mm Equivalent Lens ↔ 9:16 Vertical FOV Table
Calculated for **35mm Full-Frame rotated 90° to Portrait 9:16** (vertical sensor height $S_v = 36\,\text{mm}$, horizontal sensor width $S_h = 20.25\,\text{mm}$). For comparison, the right two columns show a center-crop from a `16:9` horizontal master ($S_v = 20.25\,\text{mm}$). Always set `camera.fov` explicitly in 3D engines:

$$\text{vFOV} = 2 \cdot \arctan\!\left(\frac{S_v}{2 f}\right), \qquad \text{hFOV} = 2 \cdot \arctan\!\left(\tan\!\left(\frac{\text{vFOV}}{2}\right) \cdot \frac{9}{16}\right)$$

| Focal Length $f$ (mm) | Portrait Full `vFOV` | Portrait Full `hFOV` | 16:9 Center-Crop `vFOV` | 16:9 Center-Crop `hFOV` | Best Use in 9:16 Cinema |
| :---: | :---: | :---: | :---: | :---: | :--- |
| **16 mm** | `96.7°` | `64.7°` | `64.7°` | `39.2°` | Extreme vertical architecture, worm's-eye dread, claustrophobic interiors. Avoid for close faces (nasal distortion). |
| **24 mm** | `73.7°` | `45.7°` | `45.7°` | `26.7°` | Establishing vertical spaces, energetic Z-axis walk-ins, stylized low-angle heroism. |
| **28 mm** | `65.5°` | `39.8°` | `39.8°` | `23.0°` | Tight room blocking, handheld documentary intimacy, dynamic action. |
| **35 mm** | `54.4°` | `32.3°` | `32.3°` | `18.5°` | **Workhorse storytelling lens:** natural eye perspective, MS/MCU with legible Z-axis background. |
| **50 mm** | `39.6°` | `22.9°` | `22.9°` | `13.0°` | Honest human intimacy, romantic MCU/CU, dialogue without optical exaggeration. |
| **85 mm** | `23.9°` | `13.6°` | `13.6°` | `7.7°` | Compression portraits, emotional CU/ECU, isolating character from bokeh city lights. |
| **135 mm** | `15.2°` | `8.6°` | `8.6°` | `4.8°` | Voyeuristic/surveillance isolation, dramatic flat compression, extreme detail inserts. |

> **3D Engine Note (Three.js `PerspectiveCamera`):** `camera.fov` is always vertical degrees. To preserve horizontal framing when switching from `16:9` to `9:16` (*Open Gate* / Hor+ scaling), compute `hFOV` from the `16:9` camera first, then solve `vFOV_916 = 2 * atan(tan(hFOV / 2) / (9/16))`. To simulate a hard social-media crop instead, leave `vFOV` fixed and update `camera.aspect = 9/16`.

---

## 1. Camera Angles & Psychological Meaning

Grounded in `[Craft Manual]` Mascelli (1965), Mercado (2011/2022), and Brown (2016/2021). Because 9:16 exaggerates vertical pitch lines, **use smaller pitch angles in 9:16 than in widescreen**—extreme angles read much louder on a tall handheld phone screen `[Industry / Heuristic]`.

| Angle | 3D Pitch / Height (Relative to Subject Eyes) | Psychological Meaning | 9:16 Adaptation Rule | When to Use | When to Avoid |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Eye-Level** | `0°` (`±3°`), camera height = eye height (`~1.55–1.72 m` standing; `~1.12–1.22 m` seated) | **Equality, empathy, emotional honesty, neutrality.** Blain Brown frames this as objective-intimate observation. | Eyes at **28–33% from top** (`y ≈ 540–630 px`). Pair with 50 mm or 85 mm for confession beats. | Romantic dialogue, grief, honest confession (*"Aku nggak pernah bohong sama kamu"*), direct-to-lens hook. | When you need clear power asymmetry or villain threat. |
| **Low Angle** | **`+10°` to `+30°`** looking up (lens at chest to waist: `0.75–1.30 m`) | **Dominance, authority, heroism, threat, awe.** Makes vertical silhouettes tower. | Frame vertical architecture behind subject (pillars, stairwells, neon towers). Avoid `>+35°` on faces with wide lenses unless caricaturing or showing monstrous authority. | Mentor/boss entrance, protagonist resolve beat, villain reveal, overcoming defeat. | Vulnerability, apologies, warm peer-level romance (feels intimidating/cold). |
| **High Angle** | **`-12°` to `-35°`** looking down (lens `2.0–3.2 m`) | **Vulnerability, isolation, guilt, loss of agency, being watched.** Shrinks body inside tall floor plane. | Show vertical floor space *below* subject (above the bottom UI zone!). Keep head above `y = 1000 px`. | Post-breakup silence, caught lying, begging, lonely room after everyone leaves. | Triumphant endings or equal debates where both sides deserve dignity. |
| **Over-the-Shoulder (OTS)** | `0°` to `±8°` pitch, offset `0.25–0.45 m` laterally behind listener's shoulder | **Spatial linkage, relational tension, voyeuristic closeness.** Connects speaker & listener without breaking intimacy. | **Anchor foreground shoulder on the LEFT edge** (`x = 0..240 px`) to avoid TikTok's right-rail icons `[Industry / Heuristic]`. Blur shoulder heavily (`f/1.8–f/2.8` eq.) and occupy **≤20–28% of frame width**. | 2-person romance, quiet confrontation, whispered secret, handing over a crucial prop. | Extended >6s static monologue (feels claustrophobic); tight rooms where lens clips wall. |
| **Dutch / Canted Angle** | Roll **`5°` to `15°`** (`15°–25°` only for acute shock/horror) | **Psychological instability, paranoia, disorientation, moral fracture, sudden shock.** Breaks the gravity anchor of the tall 9:16 bezel. | Subtle `5°–8°` is *far* more unsettling on phones than cartoonish `30°` tilts. Always motivate with a beat change (betrayal, dizziness, alarm). | Realizing a lie, panic attack, memory glitch, ticking-clock climax, drunk/concussed POV. | Neutral exposition, romantic warmth, or consecutive multi-shot stretches (causes viewer fatigue & cheap music-video look). |
| **Bird's-Eye / Top-Down (God's-Eye)** | **`-80°` to `-90°`**, height `2.8–6.0+ m` | **Fate, detachment, systemic trap, geometric pattern, object shrine.** Turns humans into chess pieces. | **9:16 superpower for inserts:** vertical tabletops, bedsheets, crosswalks, spiral stairs, copper engraving plates. | Opening world-pattern shot, protagonist lying defeated in wide empty space, forensic/prop clue tableau. | Emotional facial nuance (you lose eye expression completely). |
| **Worm's-Eye (Extreme Low)** | **`+50°` to `+85°`**, lens height `0.05–0.35 m` | **Mythic scale, crushing dread, helplessness looking up at fate/skyscrapers.** | Use `16–24 mm` lens so vertical lines converge dramatically toward top frame edge. | Towering antagonist, stepping off edge, staring up at skyscraper/rain/bell tower before jump. | Ordinary dialogue (visually distracting gimmick; kills emotional realism). |

> **Subtlety Rule `[Craft Manual]`:** As Mascelli (1965) and Mercado (2011) emphasize, angles do not work in isolation — a **high-angle `85 mm` close-up** feels suffocating and tragically intimate, whereas a **high-angle `24 mm` wide shot** feels cosmic and lonely.

---

## 2. Camera Movements & Emotional Grammar

Every camera move must be **motivated** by either *(a) physical subject motion* or *(b) an internal psychological shift* `[Craft Manual]` (Brown, 2021; Mercado, 2022). Unmotivated floating cameras read immediately as "cheap AI / game cutscene."

### 2.1 Pan Left → Right vs Pan Right → Left (Reading-Direction Psychology)
Grounded in `[Academic]` **Egizii, Denny, Neuendorf, Skalski, & Campbell (2012 ICA; 2018 *Visual Communication*, DOI: `10.1177/1470357217738733`)**. Researchers mirrored identical film sequences so all character and camera lateral motion flipped between Left→Right (L→R) and Right→Left (R→L); viewers rated emotional tone, tension, and character traits differently solely due to directionality `[Academic]`.

| Lateral Vector | Cognitive / Orthographic Effect (L→R Readers: Latin/English/Indonesian) | Emotional Read | Optimal Use in Narrative | Avoid When |
| :--- | :--- | :--- | :--- | :--- |
| **Left → Right (L→R)** | **Fluent, frictionless, future-oriented.** Aligns with habitual text scanning and timeline progression `[Academic]`. | Forward momentum, hope, discovery, proactive journey, natural time progression. | Leaving home, chase progression, optimism, revealing a new solution or love interest ahead. | Creating dread or indicating retreat (unless inverted intentionally). |
| **Right → Left (R→L)** | **Subtle visual friction / resistance.** Runs against scanning habit `[Academic]`. | Struggle, regression, returning to the past, ominous force approaching, obstacle/headwind. | Character retreating, flashback cue, antagonist intercepting hero, unveiling a secret lurking behind. | Cheerful travel montage or effortless forward progress. |

* **Cross-Cultural Caveat `[Academic]`:** Orthographic effects are statistical *tendencies*, not rigid biological laws—narrative context overrides directionality when strongly cued (e.g., an explicitly framed triumphant return home). However, for Indonesian & global Latin-script TikTok audiences, L→R = *maju / masa depan*, R→L = *melawan arus / masa lalu*.
* **9:16 Panning Speed Limit `[Industry / Heuristic]`:** Because horizontal angular width (`hFOV`) is ~56% narrower than `16:9` for the same vertical framing, pans cross the narrow 9:16 screen *much faster* and trigger strobing/judder sooner at `24 fps`. Keep slow narrative pans to **`8°–18°/s`** (≥3–5 s for a reveal); reserve **`>90°/s`** strictly for stylized whip pans with motion blur.

### 2.2 Tilt Up vs Tilt Down
* **Tilt Up (`pitch` increasing, `8°–20°/s`, ease-in-out):** Native king of 9:16. Travels effortlessly up the vertical frame from *prop/shoes → posture → eyes → looming ceiling/sky*. **Meaning:** Revelation of stature, ambition, hope, awe, or hidden threat standing above.
* **Tilt Down (`pitch` decreasing, `8°–22°/s`):** Travels from *eyes/face → trembling hands → dropped ring/blood/clock*. **Meaning:** Defeat, shame, object discovery, lowering guard, grounding an emotional consequence.

### 2.3 Dolly In (Push-In) vs Dolly Out (Pull-Back) — Z-Axis Workhorses
In 9:16, **Z-axis camera translation** beats zooming for emotional realism because physical movement creates foreground/background **parallax**, mimicking human leaning-in or stepping-back `[Academic]` (vertical cinema staging literature) `[Craft Manual]` (Mercado, 2011; Brown, 2021).

| Move | Exact Speed Range (`3D Engine`) | Easing Curve | Duration | Emotional Meaning | When to Use / Avoid |
| :--- | :--- | :--- | :---: | :--- | :--- |
| **Subtle Push-In (Creep)** | **`0.04–0.12 m/s`** | Linear or ultra-gentle `cubic-bezier(0.35, 0, 0.25, 1)` | `3.0–6.0 s` | **Mounting intimacy, hypnotic focus, creeping dread, internal epiphany.** | Use on monologue climax, silent realization, eyes welling up. Avoid during rapid back-and-forth banter (feels sluggish/over-dramatic). |
| **Aggressive Push-In (Punch-Dolly)** | **`0.6–1.8 m/s`** | `ease-out` (`cubic-bezier(0.16, 1, 0.3, 1)`) ending in hard settle | `0.6–1.4 s` | **Sudden shock, accusation, heartbeat spike, comedic zoom-slam.** | Use on reveal of a weapon/text message/twist line (*"Kamu tau dari awal?"*). Avoid back-to-back >2 times per 60s. |
| **Slow Pull-Back (Dolly Out)** | **`0.10–0.35 m/s`** | `ease-in-out` (`cubic-bezier(0.45, 0, 0.55, 1)`) | `2.5–5.5 s` | **Isolation, abandonment, sudden context reveal, emotional exhale.** | Use at scene endings, after rejection, revealing an empty room/crowd watching. Avoid if background lacks storytelling value. |
| **Rapid Pull-Back (Reveal)** | **`0.8–2.5 m/s`** | `ease-in-out` or `ease-out` | `1.2–2.2 s` | **Dramatic scale twist** (cozy bedroom → actually an interrogation stage/ruins). | Use for visual plot twists or Act-1 hooks (0–3 s). |

### 2.4 Dolly Zoom (Vertigo / Zolly / Contra-Zoom) — Exact Math & Beat Rule
Physically moves the camera along the Z-axis (distance $d(t)$) while scaling focal length $f(t)$ in the **exact opposite direction** so the subject's projected sensor height $H'$ remains **mathematically invariant** `[Craft Manual]` (optics/pinhole geometry):

$$H' = h \cdot \frac{f}{d} = \text{const} \implies \frac{f_0}{d_0} = \frac{f(t)}{d(t)} \implies \boxed{f(t) = f_0 \cdot \frac{d(t)}{d_0}}$$

And for a 3D engine expecting vertical FOV in degrees (with vertical sensor height $S_v = 36\,\text{mm}$):
$$\boxed{\text{vFOV}(t) = 2 \cdot \arctan\!\left(\frac{S_v}{2 \cdot f(t)}\right)}$$

Because background objects sit at distance $d(t) + D_{\text{bg}}$, their size **relative to the locked subject** shifts by:
$$\text{Relative BG Ratio}(t) = \frac{d(t)}{d(t) + D_{\text{bg}}} \div \frac{d_0}{d_0 + D_{\text{bg}}}$$

#### Verified 9:16 Presets (Computed for $D_{\text{bg}} = 6.0\,\text{m}$ behind subject, $S_v = 36\,\text{mm}$)
| Preset | Motion | Lens $f$ & Distance $d$ | Vertical FOV | Background Scale Change | Psychological Effect & Exact Story Beat |
| :--- | :--- | :--- | :---: | :---: | :--- |
| **Looming Dread / Claustrophobic Memory** | **Dolly Out + Zoom In** (`d ↑, f ↑`) | `f: 24 → 72 mm` while `d: 1.50 → 4.50 m` | `73.7° → 28.1°` | **2.14× larger** (world slams forward, swallows subject) | Sudden memory shock, impending betrayal, realizing someone is behind you, overwhelming guilt. |
| **Tunnel Realization / Free-Fall** | **Dolly In + Zoom Out** (`d ↓, f ↓`) | `f: 85 → 28 mm` while `d: 4.25 → 1.40 m` | `23.9° → 65.5°` | **0.46× smaller** (corridor stretches away) | Sudden emotional vacuum, vertigo, hearing bad news (*"Dia udah nggak ada"*), dissociation. |

* **Executable Timing Rules `[Industry / Heuristic]`:**
  * Duration: **`1.5–3.2 s`** (fast zolly `0.9–1.4 s` for sharp twist; slow `3.5–5.0 s` for creeping horror).
  * Easing: **`ease-in-out`** (`cubic-bezier(0.42, 0, 0.58, 1)`), updating `d(t)` and `f(t)` *every frame identically* — any desync causes jittery breathing.
  * **Strict Budget:** **Max 1 Dolly Zoom per 60–90 s episode** (reserve strictly for the single peak realization beat). Requires visible depth markers in the background (doorway, pillars, corridor lights, bookshelf) — against a blank wall it does nothing!

```ts
// Engine-agnostic 9:16 Dolly Zoom step (t ∈ [0, 1])
function updateDollyZoom(t: number, d0: number, d1: number, f0Mm: number, sensorHeightMm = 36) {
  const ease = t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2; // smooth ease-in-out
  const distance = d0 + (d1 - d0) * ease;
  const focalLengthMm = f0Mm * (distance / d0);
  const vFovDeg = 2 * Math.atan(sensorHeightMm / (2 * focalLengthMm)) * (180 / Math.PI);
  return { distance, focalLengthMm, vFovDeg };
}
```

### 2.5 Whip Pan (Swish Pan)
* **Mechanics `[Industry / Heuristic]`:** Ultra-fast rotational pan (**`180°–360°/s`**) spanning **`0.18–0.32 s`** (approx. 5–8 frames at 24 fps). Always pair with **directional motion blur** (`180°–270°` shutter angle equivalent, i.e., `1/48–1/32 s` exposure blur at 24 fps) so individual background frames smear into streaks.
* **Cut Hidden Inside:** Cut exactly at peak angular velocity (midpoint, frame 3–4 of smear) into an incoming shot panning in the **same screen direction** to create an invisible energetic transition / time jump / cause-and-effect link `[Industry / Heuristic]` (StudioBinder).
* **Use:** Rapid dialogue slap-back, comedic reaction, energetic time skip (*"Pagi → Malam"*), high-tempo montage.
* **Avoid:** Grief, tender romance, quiet suspense (shatters contemplative rhythm).

### 2.6 Trucking / Tracking Shot (Lateral / Follow)
* **Lateral Truck:** Camera moves parallel to subject along X-axis (`0.5–1.6 m/s`). Because 9:16 is narrow, **foreground occlusion pillars/trees** passing across the lens amplify speed and parallax (`1–2` soft dark wipes per 3 s).
* **Z-Axis Lead / Follow Track:** Superior in 9:16. *Lead shot* (walking backward ahead of actor) reveals facial tension + approaching world behind actor; *Follow shot* (behind shoulders) puts viewer into protagonist's shoes entering the unknown.

### 2.7 Arc / Orbit Shot
* **Mechanics:** Camera orbits target at constant radius `R` (`1.2–3.0 m`), angular sweep **`45°–120°`** (subtle dramatic pivot) or **`180°–360°`** (full romantic climax / hero epiphany) at **`12°–35°/s`** (slow romantic) or **`45°–90°/s`** (dizzying panic).
* **Psychological Meaning `[Industry / Heuristic]` (StudioBinder):** Isolates subject from reality, elevates status (*hero shot*), or signals "the world just stopped / started spinning around this moment."
* **9:16 Rule:** Always orbit around a **clean 360° background** with varied vertical light accents (bokeh lamps, rain curtains, pillars) so parallax reads unmistakably in the narrow vertical strip. Avoid `360°` if only 1–2 walls are dressed; use a **`60°–90°` half-arc** instead.

### 2.8 Handheld Micro-Breathing vs Impact Shake
Shutter & motion discipline `[Craft Manual]` (Brown, 2021) `[Industry / Heuristic]` (StudioBinder):

| Mode | Procedural Noise Params (3D Engine) | Shutter Angle Equivalent (`24 fps`) | Psychological Effect | When to Use |
| :--- | :--- | :---: | :--- | :--- |
| **Locked-Off Tripod** | `0` amplitude | `180°` (`1/48 s`) | Precision, fate, control, cold dread, comedy deadpan. | Wes Anderson-style symmetry, interrogation, stillness before shock. |
| **Handheld Micro-Breathing** | Multi-octave Perlin/Simplex noise: pos `±0.004–0.015 m`, rot `±0.15°–0.45°`, freq `0.18–0.38 Hz` (~human breath rate) | `180°` (`1/48 s`) | **Alive presence, empathy, vulnerability, subtle anxiety.** | Documentary-feeling romance, quiet tension, realistic dialogue (eliminates "dead CG tripod" feel!). |
| **Anxious Handheld** | Pos `±0.02–0.05 m`, rot `±0.7°–1.8°`, freq `0.8–2.2 Hz` | `90°–135°` (`1/96–1/64 s` — crisper, edgier) | Panic, argument, pursuit, fragile mental state. | Escalating fight, running through alley, ticking-clock climax. |
| **Impact / Impulse Shake** | Damped spring/decay sine burst: initial impulse `±0.04–0.12 m` / `±1.5°–4.0°`, freq `12–24 Hz`, exponential decay **`τ = 0.12–0.35 s`** | `45°–90°` (`1/192–1/96 s` — visceral staccato) | Physical shock, slam, explosion, slap, car brake. | Table slam, door burst, punch, thunderclap. Never sustain >0.5 s without decay. |
| **Dissociative Blur (Wide Shutter)** | Slow drifting micro-sway `0.12–0.25 Hz` | **`270°–360°`** (`1/32–1/24 s` smeared motion) | Shock, trauma, intoxication, dream memory. | Fainting, hallucination, grief-stricken montage. |

---

## 3. Editing & Cut Grammar (Making 9:16 Feel Like Real Cinema)

### 3.1 Theoretical Foundation: Murch's Rule of Six & Smith's AToCC
* **Walter Murch — *The Rule of Six* `[Craft Manual]` (Murch, 1995/2001):** Decide every cut in strict priority order:
  1. **Emotion (51%)** — True to the emotional beat? (Overrides continuity blemishes!)
  2. **Story (23%)** — Advances the narrative?
  3. **Rhythm (10%)** — Cuts at the musical/dramatic pulse?
  4. **Eye-Trace (7%)** — Next shot's focal point lands near where viewer's eye already rests?
  5. **2D Plane of Screen (5%)** — Respects 180° screen direction / planarity?
  6. **3D Space of Action (4%)** — Respects literal room geometry?
* **Tim J. Smith — *Attentional Theory of Cinematic Continuity* (AToCC) `[Academic]` (Smith, 2012, *Projections*, DOI: `10.3167/proj.2012.060102`):** Eye-tracking proves audiences do **not** construct complete 3D mental maps of rooms. Cuts feel invisible when visual cues (**gaze direction, motion continuation, luminance/face salience**) steer attention across the cut boundary to match perceptual expectation.

### 3.2 The 180-Degree Rule & Eyeline Matching in Narrow 9:16
* **The Vertical Problem:** Side-by-side horizontal blocking fails in 9:16 because shoulders clip or actors look awkwardly squeezed `[Academic]` (Tandian, 2026).
* **The Diagonal / Z-Axis Fix:** Rotate the "line of action" diagonally across depth (Actor A foreground-left, Actor B midground-right), staying strictly on the chosen side of that imaginary axis:
  * **Shot A (Character A):** Positioned slightly left-of-center (`x ≈ 38–46%` to clear TikTok right rail), **looking screen-right (`+10° to +22°` yaw off lens)**, nose-room toward right side.
  * **Shot B (Character B):** Positioned slightly center-left (`x ≈ 42–50%` so face clears right rail!), **looking screen-left (`-10° to -22°` yaw off lens)**.
  * **Exact Vertical Eyeline Match:** Measure both actors' eye `y` coordinate in the frame! Match eye height within **`±5%` of frame height (`±96 px`)** for peers (`y ≈ 520–620 px`). *Deliberately raise* the dominant character's eye level + drop the vulnerable character's eye level (matching subtle upward/downward pitch) ONLY to signal power shift.
  * **3D-Engine Anti-Confusion Trick:** Never place both characters dead-center facing straight left vs right at matching tight focal lengths without an **OTS edge, distinct background color temperature** (e.g., A = warm amber lamp behind, B = cool cyan rain window behind), or a quick **establishing Z-axis two-shot** every time spatial positions change.
  * **Intentional 180° Axis Crossing:** Allowed ONLY via *(a)* visible neutral bridge shot (front-on/back-on along the axis), *(b)* continuous camera orbit crossing the line in real time, or *(c)* deliberate disorientation when a relationship snaps/betrayal flips power.

### 3.3 L-Cuts & J-Cuts (Split Edits — Exact Timing)
Cutting picture and sound on the exact same frame feels robotic and "PowerPoint-like." Separate audio and video edit points `[Industry / Heuristic]`:

| Split Edit | Timeline Mechanics | Subtle Dialogue Overlap | Scene Transition / Dramatic Overlap | Cinematic Purpose |
| :--- | :--- | :---: | :---: | :--- |
| **J-Cut (Audio Lead)** | Incoming shot's audio starts **BEFORE** its video cuts in. | **`0.25–0.80 s`** (6–19 frames @ 24 fps) | **`1.2–3.0 s`** (room tone, alarm, rain, breath, footsteps) | Pulls viewer curiosity forward; creates seamless momentum across locations (*"hear the next world before seeing it"*). |
| **L-Cut (Audio Lag)** | Outgoing shot's audio **lingers** AFTER video cuts to next shot. | **`0.30–0.85 s`** (7–20 frames @ 24 fps) | **`1.0–2.5 s`** (music tail, whispered line over listener's face) | **Essential for drama:** lets the audience watch the *reaction* while the devastating line is still finishing! |

> **Indonesian Vertical Short-Cinema Example:**  
> *J-Cut (`-0.45 s`)*: Still on close-up of Raka staring at his coffee — we hear Mira's voice softly: *"Mas, kamu lupa ya..."* — cut to Mira's eyes already holding back tears.  
> *L-Cut (`+0.60 s`)*: Cut away from Mira's face onto Raka's knuckles tightening around the cup while her line finishes: *"...hari ini kan tanggal jadian kita."*

### 3.4 Match Cuts & Cut on Action
* **Cut on Action (Match-on-Action):** Cut mid-gesture (**40–60% through the arc** of standing up, slamming a door, turning a head, pouring tea, reaching for a hand). The kinetic visual transient masks the edit point `[Academic]` (Smith, 2012). **3D Engine Rule:** Overlap/trim `2–3 frames` (80–125 ms) if action feels slightly slow, or cut *just before* impact peak for punchy momentum; keep velocity vector continuous across the cut.
* **Graphic Match Cut:** Two disparate shots share identical **screen position (`x, y`), silhouette shape, diameter, and motion direction** (`Eye-Trace` match = 7% of Murch's Rule of Six).
  * *Shape / Texture Example:* Tight ECU circular **copper plate press** stamping downward → hard cut to circular **water droplet / wax seal / coffee ripple** centered at exact `(x, y)` coordinates with same scale!
* **Temporal / Numeric Match Cut:** Identical framing & object anchor while time leaps.
  * *Example:* Locked-off ECU macro of **stopwatch reading `00:00`** (warm morning key) → match cut on identical screen coordinates to **stopwatch reading `03:58`** (harsh cold blue flicker, sweat drop hitting glass). Pair with a crisp mechanical *tick* or *riser cut-out*.
* **Sound Match Cut (Audio Bridge):** Visual leaps scene while similar sonic envelope bridges seamlessly (scream → kettle whistle; train horn → bass swell; camera shutter → gun cock).

### 3.5 Jump Cuts vs Continuity Cuts
| Cut Type | Geometric Rule | Psychological Effect | When to Use | When to Avoid |
| :--- | :--- | :--- | :--- | :--- |
| **Continuity Cut** | **30° Rule `[Craft Manual]`:** Change camera angle by **≥30°** OR change shot size by **≥1 full step** (e.g., MS → CU) when cutting on the same subject. | Invisible, smooth, dramatic immersion. | Standard scripted romance, thriller, drama, emotional reveals. | Intentionally stylized montage or anxious ellipsis. |
| **Jump Cut** | Same camera axis (`<30°` change, similar shot size) with time removed. | Urgent, jittery, compressed time, fractured psyche, TikTok native energy. | **Fast-paced hooks (0–3 s)**, comedic escalation, *"waiting for hours"* montage, panic/insomnia. | Serious grieving or romantic climax (makes 3D/cinematic scenes look glitchy or like amateur YouTube editing). |

### 3.6 Shot Size Progression & Anti-Monotony Pacing
Progress shots intentionally rather than looping endlessly between identical framing:

| Code | Shot Size | Body Framing (9:16) | Narrative Role | Optimal Lens (Full-Frame Portrait) | Typical Duration (`9:16` Short) |
| :---: | :--- | :--- | :--- | :---: | :---: |
| **EWS / WS** | Extreme Wide / Wide | Full environment + tiny or full head-to-toe figure | Scale, isolation, vertical world-building, establishing Z-axis geometry. | `16–28 mm` | `1.8–3.5 s` |
| **MS** | Medium Shot | Knees/hips up to headroom | Body language, prop interaction, 2-person stacked Z-axis blocking. | `28–35 mm` | `1.8–3.2 s` |
| **MCU** | Medium Close-Up | Mid-chest to slightly above crown | **9:16 Dialogue Workhorse:** balances eyes + hand/shoulder nuance + vertical background. | `35–50 mm` | `1.6–3.0 s` |
| **CU** | Close-Up | Chin/collarbone to top of head (tight) | Emotional truth, subtle micro-expression, eye-line intimacy. | `50–85 mm` | `1.5–2.8 s` |
| **ECU** | Extreme Close-Up | Eyes only, trembling lips, ring, stopwatch digits, copper grain | Peak tension, sensory shock, narrative clue, tactile metaphor. | `85–135 mm` (or macro) | `0.8–1.8 s` |

* **Classic Emotional Arc Pattern:** `WS (context) → MS (action) → MCU (dialogue) → CU (vulnerability) → ECU (peak truth / object clue) → WS Pull-Back (aftermath/isolation)`.
* **In-Medias-Res Hook Pattern (0–3 s TikTok Opening):** Invert the classic order! Open directly on **`ECU` (action/anomaly/clue) → `CU` (shocked eyes) → `WS` (sudden context reveal)** to capture immediate Z-axis attention before the swipe threshold `[Industry / Heuristic]`.

---

## 4. Executable Director's Cheat-Sheet Matrix

Direct lookup table for AI Film Directors & 3D Camera Controllers. All durations assume `24 fps` cinematic cadence for **30–90 s vertical short cinema**; adjust by `±20%` to match spoken dialogue rhythm `[Industry / Heuristic]`.

| Story Beat / Emotion | Shot Size | Angle (Pitch / Roll) | Lens (mm) | Camera Move (+ Speed / Easing) | Transition Type | Duration (s) |
| :--- | :---: | :--- | :---: | :--- | :--- | :---: |
| **Scroll-Stopper Hook (0–3 s)** | `ECU` → `CU` | Eye-level `0°` or subtle Low `+8°` | `35–50 mm` | Punch Dolly-In (`0.8–1.5 m/s`, `ease-out`) or Impact Shake (`τ=0.18 s`) | Hard Cut on Action + J-Cut SFX (`-0.25 s`) | `0.8–1.5 s` |
| **World / Vertical Scale Reveal** | `WS` | Low `+18°` or Bird's-Eye `-85°` | `16–24 mm` | Slow Tilt Up (`10–15°/s`) or Z-axis Slow Pull-Back (`0.25 m/s`) | J-Cut ambient (`-1.0 s`) or Graphic Match | `2.0–3.2 s` |
| **Warm Empathy / Honest Confession** | `MCU` / `CU` | Eye-Level `0°` | `50–85 mm` | Locked or Handheld Micro-Breathing (`±0.008 m`, `0.25 Hz`) + tiny Push-In (`0.05 m/s`) | L-Cut reaction (`+0.55 s`) | `2.4–4.2 s` |
| **2-Person Romantic Dialogue (A/B)** | `OTS` ↔ `CU` | Eye-Level `0°` (`±4°`), left-edge foreground shoulder | `50 mm` | Micro-Breathing (`0.22 Hz`) | J-Cut / L-Cut (`0.30–0.60 s`) alternating | `1.8–3.0 s` / shot |
| **Romantic Climax / "World Stops"** | `MCU` → `CU` | Eye-Level `0°` (slightly warm Low `+5°`) | `50–85 mm` | Smooth Half-Arc / Orbit (`60°–120°` at `15°–25°/s`) | Dissolve (`0.4 s`) or L-Cut music swell | `3.0–5.0 s` |
| **Power Dominance / Villain Entrance** | `MS` → `MCU` | Low `+20°` to `+30°` | `24–35 mm` | Slow Push-In (`0.15 m/s`) or Tilt Up (`12°/s`) from shoes to eyes | J-Cut low bass / footsteps (`-0.6 s`) | `2.2–3.5 s` |
| **Vulnerability / Defeat / Shame** | `MS` → `WS` | High `-18°` to `-32°` | `28–35 mm` | Slow Pull-Back (`0.22 m/s`, `ease-in-out`) | L-Cut dying dialogue (`+0.7 s`) | `2.5–4.0 s` |
| **Mounting Dread / Suspicion** | `CU` | Eye-Level `0°`, subtle Dutch `5°–7°` | `50–85 mm` | Ultra-slow Creep Push-In (`0.04–0.08 m/s`, linear) | Hard cut to ECU prop / shadow | `3.0–4.8 s` |
| **Peak Realization / Memory Shock** | `MCU` / `CU` | Eye-Level `0°` (or Dutch `6°–10°`) | **`24→72 mm`** or **`85→28 mm`** | **Dolly Zoom (Zolly)** (`d: 1.5→4.5 m` or `4.25→1.4 m`, `ease-in-out`) | Smash Cut to Flashback / Black (`0.15 s` silence) | `1.6–2.8 s` |
| **Forensic Clue / Prop Reveal** | `ECU` | Top-Down `-85°` or Eye-Level `0°` | `85–135 mm` (macro) | Locked or subtle Tilt Down (`10°/s`) / micro Push-In | Cut on Action / Graphic Match Cut | `1.0–1.8 s` |
| **Forward Journey / Optimism** | `MS` / `WS` | Eye-Level `0°` | `28–35 mm` | **Pan / Track L → R** (`0.8–1.4 m/s`) | Cut on Action (matching L→R vector) | `1.8–3.0 s` |
| **Retreat / Obstacle / Past Memory** | `MS` / `CU` | Eye-Level `0°` or slight High `-10°` | `35–50 mm` | **Pan / Track R → L** (`0.6–1.2 m/s`) | Audio Match Cut / J-Cut echo | `2.0–3.2 s` |
| **Panic / Argument / Escalation** | `CU` / `OTS` | Slightly Low/High `±10°`, Dutch `8°–12°` | `28 mm` | Anxious Handheld (`±0.03 m`, `1.4 Hz`, `110°` shutter) | Hard Jump Cut / J-Cut overlap (`-0.25 s`) | `0.8–1.5 s` |
| **High-Energy Time Jump / Scene Switch** | `MS` → `MS` | Matching pitch | `28–35 mm` | **Whip Pan** (`220°–320°/s`, `220°` shutter blur) | Mid-blur Cut (same direction) | `0.20–0.32 s` (blur span) |
| **Physical Impact (Slam / Slap / Fall)** | `MCU` / `ECU` | Eye-Level `0°` or Low `+15°` | `24–35 mm` | **Impact Shake** (`τ=0.15–0.30 s`, `45°–90°` shutter) | Cut on Action (1–2 frames *before* peak hit) | `0.5–1.0 s` |
| **Aftermath / Lingering Ending** | `WS` / `MS` | High `-15°` or locked Eye-Level `0°` | `24–35 mm` | Slow Pull-Back (`0.15–0.28 m/s`) or dead-still Tripod | Fade/Hold + L-Cut room tone (`+1.2 s`) | `3.0–5.0 s` |

---

## 5. Verified References & Sources

### A. Peer-Reviewed Academic Studies & Scholarly Texts
1. **Egizii, M. L., Denny, J., Neuendorf, K. A., Skalski, P. D., & Campbell, R.** (2018). *Which way did he go? Film lateral movement and spectator interpretation.* **Visual Communication**, 17(2), 221–243. DOI: `https://doi.org/10.1177/1470357217738733` *(Expanded journal version of their 2012 ICA conference paper, Cleveland State University.)*
2. **Smith, T. J.** (2012). *The Attentional Theory of Cinematic Continuity.* **Projections: The Journal for Movies and Mind**, 6(1), 1–27. Berghahn Books. DOI: `https://doi.org/10.3167/proj.2012.060102`
3. **Tandian, E. A.** (2026). *Framing Romance Scenes in Vertical-Ratio Film Series: Pembingkaian Adegan Romansa dalam Serial Film dengan Rasio Vertikal.* **IMAJI** (Fakultas Film dan Televisi, Institut Kesenian Jakarta / IKJ), Vol. 17, No. 1. *(Empirical Indonesian scholarship on 9:16 framing disruption and medium two-shot constraints.)*
4. **Ross, M.** (2014). *Vertical Framing: Authenticity and New Aesthetic Practice in Online Videos.* **Refractory: A Journal of Entertainment Media**, 24.
5. **Ross, M., & Glen, M.** (2014). *Vertical Cinema: New Digital Possibilities.* **Rhizomes: Cultural Studies in Emerging Knowledge**, 26.
6. **Ross, M.** (2020). *Reconfigurations of Screen Borders: The New or Not-So-New Aspect Ratios.* In S. Ø. Sæther & S. T. Bull (Eds.), *Screen Space Reconfigured* (pp. 105–126). Amsterdam University Press.
7. **Eisenstein, S.** ([1930] 1988). *The Dynamic Square.* In R. Taylor (Ed. & Trans.), *Sergei Eisenstein: Selected Works, Volume I: Writings, 1922–1934* (pp. 206–218). London: British Film Institute (BFI).

### B. Foundational Cinematography & Editing Craft Manuals
8. **Mascelli, J. V.** (1965). *The Five C's of Cinematography: Motion Picture Filming Techniques.* Cine/Grafic Publications (reissued by Silman-James Press). *(Camera angles, continuity, cutting, close-ups, composition; 30° rule & screen direction.)*
9. **Mercado, G.** (2011; 2nd ed. 2022). *The Filmmaker's Eye: Learning (and Breaking) the Rules of Cinematic Composition.* Focal Press / Elsevier. *(Shot psychology, framing geometry, dolly-in/out subtext.)*
10. **Brown, B.** (3rd ed. 2016; 4th ed. 2021). *Cinematography: Theory and Practice: For Cinematographers and Directors.* Routledge / Focal Press. ISBN: `978-0367373450` (4th ed.). *(Objective vs. subjective POV, optical geometry, motivated camera movement, shutter & motion.)*
11. **Murch, W.** (1995; 2nd ed. 2001). *In the Blink of an Eye: A Perspective on Film Editing.* Silman-James Press. *(The Rule of Six: Emotion 51%, Story 23%, Rhythm 10%, Eye-Trace 7%, 2D Plane 5%, 3D Space 4%.)*

### C. Technical Documentation, Optics & Industry Craft Guides
12. **Three.js Documentation** — `PerspectiveCamera` (`fov`, `aspect`, `filmGauge`, `setFocalLength`). `https://threejs.org/docs/#api/en/cameras/PerspectiveCamera`
13. **StudioBinder** — Camera Movement, Whip Pan, Shutter Angle, and Arc/Orbit Shot craft breakdowns (`https://www.studiobinder.com/`).
14. **No Film School** — Practical cinematography & editing technique guides (`https://nofilmschool.com/`).
15. **Pinhole Camera / Dolly Zoom Optical Geometry** — Standard similar-triangles invariant ($f/d = \text{const}$), verified numerically for 9:16 portrait full-frame sensor ($S_v = 36\,\text{mm}, S_h = 20.25\,\text{mm}$).
