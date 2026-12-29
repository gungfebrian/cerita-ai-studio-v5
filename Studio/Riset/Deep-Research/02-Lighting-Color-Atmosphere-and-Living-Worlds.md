# 02 · Cinema Lighting, Color Scripting, Atmospheric Depth & Living 3D Worlds

**Target Consumers:** AI Film Director, Lighting TD, Shader/FX Engineer, 3D Animator (Metal/SceneKit, Three.js, Blender)  
**Format Context:** Vertical 9:16 stylized 3D narrative shorts (24 fps or 30 fps; *Pulau Lamat* / *01R Empat Menit* reference world)  
**Evidence Tags:** `[Peer-Reviewed]` = scientific literature · `[Craft Manual]` = canonical cinematography/animation text · `[Case Study]` = studio talk/production breakdown · `[Studio Heuristic]` = concrete engineering target derived from craft standards

---

## Executive Quick-Reference (Engine Defaults)

| Parameter | Comedy / Warmth | Romance / Nostalgia | Heartbreak / Dread / Twist |
|---|---|---|---|
| **Key-to-Fill Ratio** `(K+F):F` | **2:1 – 3:1** (1.0 – 1.6 stops) | **4:1** (2.0 stops) | **6:1 – 8:1** (2.6 – 3.0 stops) |
| **Linear Light Multiplier** `K / F` | `1.0 – 2.0` | `3.0` | `5.0 – 7.0` |
| **Key Temp / Color** | 5200–5800 K (clean morning sun) | 2800–3500 K (golden amber) | 6800–9500 K (cold teal/cyan) *or* stark 3200 K overhead cone |
| **Shadow Fill Temp / Color** | 7000–8500 K (airy sky teal `#6E95A8`) | 6500–8500 K (deep indigo `#34476B`) | 10000 K+ muted `#162B38` (never `#000000`) |
| **Negative Fill Side** | None (keep bounce open) | 30–50% bounce suppression on far cheek | 75–95% bounce suppression (Rembrandt / split) |
| **Eye Catchlight State** | Bright twin 10/2 o'clock (100% intensity) | Warm golden crescent + subtle tear gloss | Dimmed 25–40%, fractured, dropped lower, or **OFF** (shock beat) |
| **HSV Arc Target** | High V (0.72–0.92), Med-High S (0.35–0.58) | Mid-High V (0.55–0.80), Warm S (0.45–0.68) | Low-Mid V (0.18–0.45), Low S (0.12–0.32) |
| **Atmospheric Fog Density** | Light crisp (`0.008–0.015` exp2) | Golden scatter (`0.015–0.028` exp2) | Heavy isolating haze (`0.025–0.045` exp2) |

---

## 1. Motivated Cinema Lighting & Emotional Mood

### 1.1 Motivated Lighting & Subtractive Shaping (Deakins Method)
Every light in a 3D scene must trace to an **on-screen or implied physical source** (window, sun, corrugated loket awning bounce, bus interior bulb, phone screen) `[Craft Manual: Birn, Digital Lighting & Rendering; Deakins cinematography philosophy]`. Unmotivated frontal "lamp-on-camera" lights flatten form and immediately signal cheap CGI.

**Three-Step Subtractive Lighting Workflow `[Craft Manual]`:**
1. **Locate the Motivator:** Place the key light along the vector of the dominant practical/sun source — never defaulted to camera axis.
2. **Shape with Key + Rim:** Use a 3/4 side key (`35°–55°` horizontal off-axis, `25°–45°` elevation) to reveal cheek planes; add a back-side **rim/kicker** (`130°–160°` behind subject, opposite key side) to separate silhouette hair/shoulders from the background.
3. **Subtract Before Adding (Negative Fill):** Instead of brightening shadows with extra fill lamps, place virtual **negative fill** (matte black `#050505` non-reflective blocker planes or reduced GI/hemisphere bounce on the shadow side) to deepen contrast and carve cheekbones into a painterly chiaroscuro `[Craft Manual: Deakins; Brown]`.

### 1.2 Key-to-Fill Contrast Ratios & Exact PBR Math
In linear PBR engines (SceneKit/Metal, Three.js, Blender Cycles/EEVEE), both Key irradiance ($K$) and Fill irradiance ($F$) illuminate the lit side.  
$$\text{Contrast Ratio } R = \frac{K + F}{F} = \frac{K}{F} + 1 \quad \Longrightarrow \quad \frac{K}{F} = R - 1 \quad \text{and} \quad \Delta\text{Stops} = \log_2(R)$$

> **Common CG Mistake:** Setting `Key = 4.0, Fill = 1.0` creates a **5:1** ratio (2.32 stops), *not* 4:1. Always compute `K = (R - 1) * F`.

| Mood / Beat | Ratio `R` | Stops $\Delta$EV | `K : F` Ratio | Key Angle (Az / El) | Shadow Pattern | Primary Narrative Use |
|---|---:|---:|---:|---|---|---|
| **Comedy / Warmth** | `2:1 – 3:1` | `1.0 – 1.58` | `1:1 – 2:1` | Az `25°–40°`, El `20°–35°` | Soft broad/open shadow; high-key | Hooks, banter, safe daily routines, comedic reaction readability |
| **Romance / Nostalgia** | `4:1` | `2.0` | `3:1` | Az `45°–60°` (key) + `140°` (warm golden rim) | Moderate modeling + luminous hair/shoulder rim | Memory beats, tenderness, longing, shared silence |
| **Heartbreak / Dread** | `6:1 – 8:1` | `2.58 – 3.0` | `5:1 – 7:1` | Az `55°–80°`, El `35°–55°` (or steep overhead) | **Rembrandt triangle** on far cheek (key 45°–60° side/up) or split lighting | Betrayal, memory wipe, isolation, cliffhanger shock |
| **Shock Isolation (Extreme)** | `12:1+` | `3.58+` | `11:1+` | Az `90°` or overhead `75°–85°` cone | Chiaroscuro / pool of light in deep cool void | Brief 1–3 s punch beat only; never hold full episode |

*(Ratio-to-stop correspondence verified against `[Craft Manual: Blain Brown, Cinematography: Theory and Practice]`: 2:1 = 1 stop, 4:1 = 2 stops, 8:1 = 3 stops; Rembrandt lighting lives in 4:1–8:1+.)*

### 1.3 Why NEVER Pure Black Shadows (Colored Shadows Law)
Pure `#000000` shadows destroy depth, compress badly under TikTok H.264/HEVC chroma subsampling (4:2:0 banding/blocking), and read as "unlit CG voids."

- **Optical Rule `[Craft Manual: James Gurney, Color and Light]`:** Shadows are illuminated by secondary ambient sources (typically the blue sky dome). Under two colored sources, *the cast shadow of Light A fills with the color of opposing Light B*:
  - **Warm Key (2800–5200 K golden/amber)** $\Longleftrightarrow$ **Cool Shadow Fill (6800–10000 K+ teal / indigo / slate-violet)**.
  - **Up-facing planes in shadow** shift cool (open sky bounce); **down-facing planes** catch subtle warm ground bounce (salt flat/sand/wood) `[Craft Manual: Gurney]`.
- **Kelvin Anchors `[Craft Manual: Gurney]`:** Candle `~1800 K` · Low morning/sunset sun `2400–3000 K` · Interior warm tungsten `3200 K` · Overcast sky `6000–7000 K` · Clear blue sky shade `10000 K+`.
- **Stylized Shadow Lesson `[Case Study: Studio Ghibli / Michiyo Yasuda; Spider-Verse SIGGRAPH 2019]`:** Replace neutral grey shadow ramps with **chromatic occlusion** — deep forest green, twilight violet, or cyan-teal — keeping shadow **luminance floor** at `sRGB V ≥ 0.06–0.14` (`linear ≥ 0.005–0.018`) for TikTok mobile OLED/LCD legibility.
- **3D Engine Rule `[Craft Manual: Jeremy Birn, Digital Lighting & Rendering]`:** **Do NOT crank a single directional light's `shadowColor` to bright blue** (it breaks physical contact grounding and colors ambient-lit cavities unnaturally). Instead, keep the key light's shadow neutral/dark and tint shadows via a **separate cool Fill/Hemisphere/Environment light** (`intensity = F`, color `#5C8DA6`–`#34476B`). *Exception:* toon/stylized ramp shaders (e.g., *Spider-Verse* halftone/chromatic shadows) may explicitly lerp shadowed `N·L` bands toward a cool hue.

### 1.4 Practical Lights & Eye Catchlights ("Creating Soul")
Eye catchlights (corneal specular reflections) are the single highest-ROI visual signal separating a "living soul" from a "dead plastic doll" `[Craft Manual: Birn; studio animation lookdev practice]`.

| Emotional State | Catchlight Spec | Specular Roughness (Cornea) | Pupil / Lower-Lid / Moisture Adjustment |
|---|---|---|---|
| **Alive / Joy / Comedy** | **ON (100%)**, crisp single key dot at **10 or 2 o'clock** (0.08–0.14 of iris diameter) + faint secondary sky bounce | `0.02 – 0.05` (wet mirror clearcoat) | Upper lid open; warm iris subsurface bounce |
| **Romance / Fondness** | **ON (100–115%)**, warm golden soft rectangle/crescent at **10/2 o'clock** | `0.02 – 0.04` | Slightly enlarged pupil (+8–12%); subtle lower-waterline sheen |
| **Heartbreak / Holding Tears** | **Fractured / Doubled**, **lowered onto bottom half of iris/waterline** as gaze drops | `0.01` on wet tear meniscus band | Add thin translucent tear-rim specular strip along lower eyelid; upper iris falls into brow shadow |
| **Shock / Memory Wipe / Dissociation** | **DIM 25–40% or OFF** (unlink eye-light for 12–36 frames) | Raise slightly (`0.12–0.20`) or mute env map | Freeze blinks briefly, micro-shrink pupil (-10%), let overhead brow cast shadow across cornea |

**Implementation Rule (Light Linking) `[Craft Manual: Birn]`:** Use a dedicated tiny `SCNLight` / `PointLight` (or shader-injected corneal glint) **linked ONLY to eye cornea meshes** (`categoryBitMask` in SceneKit; light-linking collection in Blender) so characters always read clearly on phone screens without over-lighting cheeks or walls.

### 1.5 Lighting Mood — When to Use / When to Avoid

| Technique | Use When | Avoid When |
|---|---|---|
| **2:1 High-Key Warm** | Establishing comedy, witty Indonesian banter, morning daily life | Delivering heartbreak/betrayal (flattens emotional punch) |
| **4:1 Golden Rim** | Flashbacks, longing, confessions, quiet emotional reconnection | Harsh midday comedy or sterile bureaucratic dread |
| **6:1–8:1 Negative Fill + Rembrandt** | Close-ups during realizations, heartbreak, quiet tension | Fast wide-shot slapstick (loses silhouette/prop clarity) |
| **Chromatic Colored Shadows** | **Always** (outdoor/indoor stylized 3D) | Never use pure `#000000` crush except brief intentional hard-cut silhouettes |
| **Unlinked / Killed Catchlight** | 0.5–2.0 s shock/dissociation/memory-wipe beats | Entire dialogue scenes (reads as buggy render or dead rig) |

### 1.6 Executable Engine Specs (Linear PBR Ready)

**A. Swift / SceneKit (Metal-backed, matches Studio `EngineV2`):**
```swift
// Mood preset helper: computes linear K = (R - 1) * F automatically
struct MoodLighting {
    let ratio: CGFloat; let fillIntensity: CGFloat
    let keyKelvin: CGFloat; let fillHex: UIColor; let rimHex: UIColor; let fogDensity: CGFloat
}
// Romance / Nostalgia (4:1): K = 3 * 350 = 1050
let romance = MoodLighting(ratio: 4.0, fillIntensity: 350, keyKelvin: 3200,
    fillHex: UIColor(red: 0.25, green: 0.36, blue: 0.52, alpha: 1),
    rimHex:  UIColor(red: 1.00, green: 0.72, blue: 0.38, alpha: 1), fogDensity: 0.018)

camera.wantsHDR = true
camera.wantsExposureAdaptation = false // Lock exposure so lighting shifts feel intentional!
camera.bloomIntensity = 0.22; camera.bloomThreshold = 1.15

keyLight.type = .directional
keyLight.temperature = romance.keyKelvin // Native Kelvin support in SceneKit
keyLight.intensity = (romance.ratio - 1.0) * romance.fillIntensity
keyLight.castsShadow = true
keyLight.shadowMode = .deferred
keyLight.shadowColor = UIColor(white: 0.0, alpha: 0.85) // Keep dark; fillLight tints the shadow!
keyLight.shadowRadius = 2.8 // Soft cinema penumbra

// Cool fill simulates sky bounce without pure black crush
fillLight.type = .ambient // or secondary directional/probe opposite key
fillLight.color = romance.fillHex
fillLight.intensity = romance.fillIntensity

// Dedicated eye catchlight linked ONLY to eye cornea category bit (1 << 4)
eyeLight.type = .spot
eyeLight.intensity = 180
eyeLight.categoryBitMask = (1 << 4)
eyeCorneaNode.categoryBitMask = (1 << 4)
```

**B. Three.js (WebGL2 / ACES Filmic):**
```js
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
const fillInt = 0.65, ratio = 4.0; // Romance 4:1 -> Key = 3 * 0.65 = 1.95
const key = new THREE.DirectionalLight(0xffb56b, (ratio - 1) * fillInt);
key.position.set(4, 5, 3); key.castShadow = true; key.shadow.radius = 3;
// Cool sky hemisphere + warm ground bounce (salt/wood)
const hemi = new THREE.HemisphereLight(0x4b6e94, 0x8f6b47, fillInt);
const rim = new THREE.DirectionalLight(0xffc978, 1.4);
rim.position.set(-4, 3, -5);
scene.fog = new THREE.FogExp2(0xd8c3a5, 0.018);
```

**C. Blender (EEVEE Next / Cycles — AgX):**
- **Color Management:** View Transform = `AgX`, Look = `AgX - Medium High Contrast` (Romance/Dread) or `AgX - Base Contrast` (Comedy).
- **Sun / Key Light:** `ShaderNodeBlackbody` node plugged into Emission Color (`3200 K` Romance, `5500 K` Morning, `7800 K` Dread); Sun `Angle = 1.5°–3.5°` (soft golden morning) vs `0.53°–1.0°` (crisp salt glare).
- **Negative Fill:** Plane `Scale (3, 3, 1)` on shadow side, `Principled BSDF` Base Color `#020202`, Roughness `1.0`, Specular `0.0`.
- **Eye Light Linking:** In Blender 4.x+, put Eye Cornea mesh in collection `Eyes_Only` and add to Spot Light's `Light Linking > Receiver Collection`.

---

## 2. Color Scripting Across an Episode's Emotional Arc

### 2.1 Pixar Color Script Methodology
At Pixar, pioneers **Sharon Calahan** (DP/Lighting: *Toy Story*, *A Bug's Life*, *Finding Nemo*, *Ratatouille*) and **Lou Romano** (Art Director: *The Incredibles*, *Up*) construct a sequential **color script** mapping **Hue, Saturation, and Value (HSV)** across every story beat before final lighting `[Craft Manual / Case Study]`. Color functions like a silent musical score: the viewer feels safety, warmth, dread, or loss *before processing dialogue*.

| Axis | Emotional Control | High Value | Low / Muted Value |
|---|---|---|---|
| **Hue** | Safety, era, psychological realm | Warm amber/orange/terracotta = intimacy, memory, home | Cool cyan/teal/indigo = distance, alienation, clinical grief |
| **Saturation** | Vitality & emotional pulse | Vibrant (`S 0.45–0.70`) = peak joy, romance, heightened comedy | Desaturated (`S 0.10–0.28`) = drained shock, grief, oppression |
| **Value** | Readability & drama | High-key (`V 0.70–0.92`) = innocence, openness, safety | Low-key (`V 0.15–0.45`) = suspense, interior turmoil, isolation |

### 2.2 Universal 4-Beat Short-Form Episode Arc (50–70 s TikTok Vertical)
```
Act 1 (0–12 s)           Act 2 (12–34 s)          Twist (34–50 s)            Cliffhanger (50–66 s)
Warm Hook / Comedy   ──► Rising Stakes        ──► Desaturated Cool /     ──► Split-Complementary
V: 0.78–0.92             V: 0.60–0.78             Spotlight Isolation        Twilight Tension
S: 0.40–0.58             S: 0.45–0.65 (warmer)    V: 0.22–0.42               V: 0.28–0.52
Ratio: 2:1–3:1           Ratio: 3:1–4:1           S: 0.12–0.28 (drained!)    S: 0.35–0.60 (split)
                                                  Ratio: 6:1–8:1+            Ratio: 5:1–7:1
```
**Key Transition Rule `[Studio Heuristic]`:** Never jump HSV abruptly between unrelated shots *unless* hitting an intentional twist/flashback smash-cut. On gradual emotional turns, interpolate Kelvin, fog hue, and saturation over **1.5–3.0 s** (45–90 frames @ 30fps) so the eye accepts the shift subconsciously while the gut registers the chill. Reserve **single-frame hard palette snap** solely for the Twist cue (e.g., two mechanical clicks of the water machine!).

### 2.3 Pulau Lamat Official Color Script (`01R · Empat Menit` World)
Built directly on real world-bible props: **Sari** (faded indigo shirt + hand-stitched orange shoulder patch `#E86F2C`, green loket apron in flashback), **Bima** (terracotta/brick cotton shirt `#A64432`), **yellow jerrycan with red rope**, **brass latch & copper plate**, **banana-leaf salted egg**, **blue bus tickets**.

| Act / Scene State | Dominant Sky/Ambient | Key Light (Hex / Kelvin) | Shadow Tint (Hex) | Hero Prop Pop Color | V / S Target | Contrast Ratio | Fog Tint & Density |
|---|---|---|---|---|---|---|---|
| **1. Morning Salt Glare** *(07:30 Loket & Bench — Hook/Comedy)* | Chalky cyan-cream `#DCEEF2` (sun bouncing off salt pans) | `#FFF1D6` (`5300 K`) | `#6992A6` (cool sea-teal) | Yellow jerrycan `#F2C12E` + Red rope `#C9382B` + Orange stitch `#E86F2C` | `V 0.78–0.90`, `S 0.38–0.52` | **2.5:1** (`K/F = 1.5`) | `#E6EEF0`, exp2 `0.010` |
| **2. Warm Golden Nostalgia** *(16:48 Bench & 12-Week Flashback — Salted Egg / First Stitch)* | Soft honey-peach `#F4CFA0` | `#FFC472` (`3100 K` low sun) | `#4B587A` (warm-violet indigo) | Banana leaf `#5B8C45`, salted-egg yolk `#F2A42B`, terracotta `#A64432` | `V 0.62–0.80`, `S 0.48–0.65` | **4:1** (`K/F = 3.0`) + warm rim | `#E8C49B`, exp2 `0.018` |
| **3. Cool Teal Shock Isolation** *(Two Clicks → Memory Wipe / "Kita putus, ya" / 1-Ticket Reveal)* | Muted slate-teal `#233F4D` (Loket shade + drained world) | `#A6CCD9` (`7600 K` cold) *or* weak `#E3C79B` pool on face | `#132530` (deep oceanic teal, never black!) | Faded indigo shirt dissolves into BG; only **tiny stopwatch LCD** or **yellow jerrycan** stays muted focal anchor | `V 0.22–0.44`, `S 0.14–0.28` | **7:1** (`K/F = 6.0`) + 85% neg fill | `#274352`, exp2 `0.032` |
| **4. Twilight Bus Cliffhanger** *(17:00 Bus Departure — Split Complementary)* | Deep coastal indigo `#1F304F` | Interior bulb `#FFBA63` (`2900 K`) vs exterior `#5A82AB` (`8500 K`) | `#182640` (rich twilight blue) | **Two blue tickets** catch warm bulb; stopwatch stops at `00:06` | `V 0.30–0.56`, `S 0.38–0.58` | **6:1** (`K/F = 5.0`) | `#2B3E5E`, exp2 `0.024` |

**Palette Discipline (60-30-10 Rule) `[Studio Heuristic]`:**
- **60% Environment/Sky/Salt Flats:** Lower saturation (`S ≤ 0.30`) so characters never fight the background.
- **30% Character Wardrobe/Midtones:** Sari's indigo & Bima's terracotta sit at complementary temperature anchors (`S 0.35–0.55`).
- **10% Story-Prop Accent:** Only high-chroma props (**orange stitch patch, red rope, yellow jerrycan, egg yolk, stopwatch digits**) exceed `S 0.70`, pulling the viewer's eye automatically in vertical 9:16 thumbnails.

**Decision Rule — When to Use / Avoid Palette Shifts:**
- **Use** desaturated cool shifts when a character *loses memory, safety, or connection*.
- **Avoid** oversaturating the *entire* frame in Act 1 (`S > 0.75` globally causes mobile compression bleed and ruins the pop of hero story props).

---

## 3. Atmospheric Depth & Environmental Storytelling

### 3.1 Three-Plane Separation & Aerial Perspective
Depth in vertical 9:16 frames cannot rely on wide horizontal vistas; it must stack **Foreground (FG) → Midground (MG) → Background (BG)** along the camera Z-axis `[Craft Manual: Gurney; Case Study: Studio Ghibli / Michiyo Yasuda; Arcane / Fortiche]`.

| Depth Plane | Distance (9:16 Typical 35–50 mm) | Contrast & Detail | Color / Temperature Rule | Visual Role in Pulau Lamat |
|---|---|---|---|---|
| **FG (Framing)** | `0.4 – 1.8 m` | Soft **DoF blur** (f/2.0–f/2.8 equiv), darker silhouette (`V 0.12–0.32`), low micro-detail | Cool or slightly backlit rim; **keep clear of TikTok right-side UI & bottom caption zone!** | Wooden loket frame edge, hanging salt-bag rope, blurred palm frond, edge of yellow jerrycan |
| **MG (Story)** | `2.0 – 5.5 m` | **Sharpest focus**, full contrast ratio (4:1/7:1), crisp eye catchlights | Warmest/purest local chroma; orange stitch & terracotta read cleanly | Sari & Bima acting, copper plate, stopwatch, banana leaf |
| **BG (World)** | `6.5 – 60+ m` | Contrast compressed **35–65%**; **desaturated 30–60%**; softened silhouette | Shifts toward ambient sky horizon color (cool muted teal/blue — *or* **reverse aerial perspective** warm peach-gold when looking toward a low sunset!) `[Craft Manual: Gurney]` | Salt evaporation pans, distant palms, wooden huts, sea horizon, cumulus clouds |

**Stylized Lighting Enhancement `[Case Study: Arcane / Fortiche & Spider-Verse]`:**
- *Arcane* pairs hand-painted UV textures with **colored volumetric light shafts** (dusty amber shafts in Piltover vs tinted indigo/teal fog in Zaun) and **compositor-sculpted chiaroscuro** that pushes BG separation beyond raw ray-tracing.
- *Ghibli* treats **air itself as a painted layer**: Michiyo Yasuda layered pale turquoise, lavender, and warm cream gradients with chromatic tree/building shadows so scenes feel "full of breathable air."
- *Avoid* heavy *Spider-Verse* halftone dots or chromatic aberration across tiny Indonesian subtitle/stopwatch UI details on mobile — keep stylized grain/halftone strictly subtle (`opacity ≤ 0.08`) in shadow gradients only.

### 3.2 "No Dead-Still Frame" Environmental Motion Matrix
Every shot — even a quiet held close-up (*ma* / 間 pause) — must maintain subtle living world motion `[Case Study: Ghibli; Studio Heuristic]`.

| Ambient Layer | Exact Numeric Spec (Executable) | Engine Implementation | Emotional Modulation |
|---|---|---|---|
| **Exponential Haze / Fog** | Color = horizon sky color (never `#808080`!); Exp2 density `0.010` (morning) → `0.032` (shock) | SceneKit `scene.fogStartDistance`/`EndDistance`/`DensityExponent` · Three.js `FogExp2` · Blender Principled Volume (`Density 0.01–0.04`, `Anisotropy 0.55` for golden god rays!) | Thickens & cools in Twist; thins in Comedy |
| **Salt-Breeze / Dust Motes** | `35–80` particles in MG volume; size `0.008–0.025 m`; drift `0.15–0.45 m/s` horizontal + curl wobble `0.08 m/s`; additive alpha `0.15–0.38` | `SCNParticleSystem` / GPU `InstancedMesh` / Blender Geometry Nodes; soft radial bokeh sprite | Golden slow upward float in Nostalgia; stalled or faint sideways mist in Shock |
| **Moving Cloud Shadows (Gobo)** | Low-freq fBM noise texture scrolling at `0.04–0.10 m/s` world-UV; darkness modulation `15–28%` across BG/MG ground | Projected light cookie / directional shader `gobo` multiplier (`mix(0.76, 1.0, cloudMask)`) | Subtle calm drift in Act 1/2; **single shadow sweeps over character face** right on Twist cue! |
| **Wind Sway (Hair / Cloth / Grass / Leaves)** | Dual-sine wave (`ω₁ = 1.6 rad/s` base breeze + `ω₂ = 4.1 rad/s` flutter); amplitude: hair tips `1.5°–3.5°`, grass `4°–9°`, apron/shirt hem `2°–5°`, banana leaf/palm `3°–7°` | Vertex shader `offset.x += sin(t*ω₁ + pos.y*2.0 + phase) * amp * heightMask^2` (or bone-spring noise) | Livelier sea breeze in Morning Glare; **drops to near-still (`×0.25`)** during Shock hold for acoustic/visual vacuum |

**Compact GLSL / Metal Vertex Wind Snippet (Drop-In Ready):**
```glsl
// heightMask: 0 at root/stem/shoulder, 1 at tip/hem; phase: hash(objectID)
float sway = sin(uTime * 1.6 + worldPos.x * 0.7 + phase) * 0.035
           + sin(uTime * 4.1 + worldPos.z * 1.9 + phase) * 0.012;
position.xz += windDir.xz * sway * (heightMask * heightMask);
```

### 3.3 TikTok 9:16 Depth & UI Safe-Zone Rule
Keep FG silhouettes, bokeh particles, and secondary environmental storytelling props out of the **TikTok overlay zones** `[Studio Heuristic]`:
- **Right edge (`x > 84%`):** Like / Comment / Save / Share icons — avoid bright specular salt glares here.
- **Bottom (`y > 78%`):** Caption, audio ticker, subtitle line — keep FG shadow slightly darker/calmer (`V 0.10–0.28`) so white/yellow Indonesian subtitles stay effortless to read without harsh black boxes.

---

## 4. Making 3D Characters Feel Truly ALIVE (Disney's 12 Principles for Vertical 3D)

Rooted in **Ollie Johnston & Frank Thomas**, *Disney Animation: The Illusion of Life* (1981) `[Craft Manual]`, **Richard Williams**, *The Animator's Survival Kit* `[Craft Manual]`, and peer-reviewed human oculomotor/facial physiology `[Peer-Reviewed]`.

### 4.1 Frame-Accurate Timing Table (24 fps Cinema & 30 fps Studio Pipeline)
*(Note: `01R`'s audio/lipsync CSV runs at **30 fps**; keep exact millisecond equivalence across rigs.)*

| Principle | Action Type | **24 fps** Frames | **30 fps** Frames | Duration (ms) | Concrete Vertical-3D Execution Rule |
|---|---|---:|---:|---:|---|
| **Anticipation** | Quick snappy move (reach, blink-nod, head snap) | `2–4 fr` | `3–5 fr` | `83–167 ms` | Move `10–25%` **opposite direction** first (e.g., dip chin/torso down slightly before looking up; pull hand back before sliding stopwatch) |
| **Anticipation** | Heavy / dramatic move (stand up, wipe tear, press copper plate) | `6–12 fr` | `8–15 fr` | `250–500 ms` | Load weight onto opposite hip/foot + subtle inhale chest rise before commit |
| **Follow-Through & Overlap** | Hair ponytail / loose cheek strands / cloth hem / apron | `3–6 fr` lag | `4–8 fr` lag | `125–267 ms` | Continue past main body stop by `8–18%` overshoot, then damped settle back (2 half-swings max) |
| **Overlap (Joint Chain)** | Spine Turn (Hips → Chest → Neck → Head) | `1–2 fr` step | `2–3 fr` step | `42–100 ms` per joint | Never rotate torso + neck + head on the exact same keyframe! |
| **Breaking Joints** | Fast whip gesture / comic hand flick | `1–2 fr` | `1–2 fr` | `33–67 ms` | Allow brief hyper-extension/curve on breakdown frame `[Craft Manual: Williams]` |
| **Eye Saccade Leads Head** | Gaze shift → Neck/Head follows | **`2–4 fr` lead** | **`2–5 fr` lead** | `67–167 ms` | Snap eyes first (saccade takes **30–100 ms** `[Peer-Reviewed: Bahill et al. 1975]`); head begins rotating **after** eyes land! |
| **Eyebrows Lead Expression** | Emotion change (realization, frown, surprise) | **`2 fr` lead** | **`2–3 fr` lead** | `67–100 ms` | Brows hit apex 2 frames *before* mouth corners/jaw finish pose |
| **Ease-In / Ease-Out** | Natural start & stop | ~35–45% ease | ~35–45% ease | Proportional | Never linear `t`! Use cubic Bézier `P1(0.42, 0), P2(0.58, 1)` (smooth) or snappy `P1(0.22, 1), P2(0.36, 1)` (comedy pop-out) |
| **Hold-With-Breath** | Listening / emotional *ma* pause (`> 0.6 s`) | Never `v=0` | Never `v=0` | Continuous | Add moving hold: subtle **3–6% continued drift** + chest/clavicle breathing + 1 micro eye-dart every 1.2–2.5 s |

**Damped Harmonic Settle Formula (for Follow-Through in Swift / JS / Blender Expressions):**
```text
x(t) = A * exp(-zeta * omega_n * t) * cos(omega_d * t),   omega_d = omega_n * sqrt(1 - zeta^2)
```
- **Ponytail / cloth:** `omega_n = 11–16 rad/s`, damping ratio `zeta = 0.28–0.42` (lively 1–2 overshoots settling in ~0.25–0.45 s).
- **Heavy shoulders / torso settle:** `omega_n = 7–10 rad/s`, `zeta = 0.55–0.70` (grounded, weighty settle).

### 4.2 Arcs (Killing Robotic Straight Lines)
Living limbs pivot around bone sockets — hands, heads, and glances **never travel on straight Cartesian lines** `[Craft Manual: Johnston & Thomas]`:
- For any head turn from `yaw -25°` to `+25°`, inject a **3°–6° downward dip** (or slight upward lift for arrogance) at `t = 0.5` so the nose traces a shallow **U-arc** rather than sliding horizontally like a turret.
- For hand reaches/props (e.g., sliding the blue ticket or picking up the pen), add a perpendicular parabolic arc offset: `arcOffset = 4 * h * t * (1 - t)` (`h = 0.03–0.08 m` vertical lift).
- Rotate quaternions via **slerp**, never component-wise Euler lerp that wobbles diagonally.

### 4.3 Biological Micro-Acting (Peer-Reviewed Grounding)

**A. Spontaneous Blink Rates `[Peer-Reviewed: Bentivoglio et al., 1997, Movement Disorders]`:**  
*(Study of 150 healthy volunteers established baseline rates per minute):*
- **Quiet rest / listening:** **`17 blinks/min`** (avg 1 blink every `~3.5 s`, randomized ±35% so never metronomic!)
- **Free conversation / speaking:** **`26 blinks/min`** (avg 1 every `~2.3 s`; sync blinks to head turns & clause changes!)
- **Intense focus / reading / staring at stopwatch or letter:** **`4.5 blinks/min`** (avg 1 every `~13 s` — drops dramatically!)
- **Shock / memory-wipe freeze beat `[Studio Heuristic]`:** Pause blinks `1.5–2.5 s`, then execute a **slow heavy blink** (close `4 fr`, hold `3–5 fr`, open `6–8 fr` at 30fps) as reality sinks in.

**B. Oculomotor Saccades `[Peer-Reviewed: Bahill et al., 1975; NIH eye-tracking summaries]`:**
- Saccade execution follows the **main sequence**: **30–100+ ms** duration depending on angular amplitude (`1°` microsaccade `~30–40 ms`, `10°–30°` gaze shift `40–100 ms`).
- **Rule:** *Snap* eye rotation in **1–3 frames** (never smooth 15-frame lazy gliding!). Add tiny `0.5°–1.5°` microsaccade fixations between left eye / right eye / lips / prop during close-ups.

**C. FACS Facial Action Units (Emotion Blueprint) `[Peer-Reviewed: Ekman & Friesen, 1978]`:**
- **Sadness / Heartbreak:** **AU1** (*frontalis pars medialis*, inner brow raiser) + **AU4** (*corrugator supercilii / depressor glabellae / depressor supercilii*, brow lowerer/pinch) + **AU15** (lip corner depressor). Co-firing AU1+AU4 creates the iconic pulled-up-and-inward grief brow.
- **Asymmetry Rule `[Studio Heuristic]`:** Offset left vs right brow/mouth corner by **10–20% amplitude** and **1–2 frames timing delay**. Perfect L/R mirror symmetry reads as artificial/uncanny and hides inner conflict.
- **Breathing Cycle `[Standard Physiology / Studio Heuristic]`:** Adult quiet rest `~12–16 breaths/min` (`3.75–5.0 s` cycle: 40% inhale, 50% exhale, 10% pause). Drive **chest `+1.5°–2.5°` pitch**, **clavicle/shoulder `+0.004–0.008 m` Y-rise**, slight head counter-nod `-0.6°`. Under anxiety/holding tears: shorten cycle to `1.8–2.5 s` with higher chest bias.

### 4.4 Stepped Frame Rates ("On Twos" vs Smooth 24/30 fps)
Derived from ***Spider-Man: Into the Spider-Verse* (SIGGRAPH 2019)** `[Case Study]`:
- **Use "Twos" (12 fps stepped) when:** Deliberately signaling comic-book illustration style, stylized awkwardness (e.g., character panic/clumsiness), or matching hand-painted brush boil. **Warning:** cloth/hair simulations running at stepped 12 fps strobe horribly unless smoothed or solved separately!
- **Avoid "Twos" (use smooth 24/30 fps + crisp ease curves) when:** Delivering tender emotional micro-acting, tearful close-ups, subtle eye saccades, and fast vertical scrolling TikTok drama — stepped frames chew up 2-frame brow leads and 30–100 ms saccades! *Hybrid option:* keep body poses snappy on 2s, keep camera/eyes/lipsync smooth on 1s.

### 4.5 Remaining Disney Principles — Fast Vertical-3D Mapping
- **Squash & Stretch (subtle stylized block/3D):** Volume-preserving (`scaleXZ = 1 / sqrt(scaleY)`), subtle **4–10%** on comedic pop/landings; **0–2%** on heartfelt drama.
- **Staging:** One clear silhouette idea per 9:16 beat; never overlap key prop (stopwatch, red rope, egg) on noisy shirt pattern.
- **Pose-to-Pose vs Straight Ahead:** Use **pose-to-pose** for acting beats/dialogue; **straight ahead** (procedural noise/physics) for smoke, salt breeze, cloth tails, falling pen.
- **Secondary Action:** Supports *without* competing (e.g., Sari fidgeting with the loose orange thread while Bima speaks).
- **Exaggeration:** Push silhouettes **+15–25%** on wide shots so emotions read at 360 px mobile thumbnail width; dial down to **+0–8%** on ECU emotional beats.
- **Solid Drawing / Appeal:** Maintain weight on planted foot (no floating/moonwalking), clear asymmetric posture, iconic silhouette read (kuncir + tambalan jingga vs ikal + tahi lalat).

---

## 5. Diagnostic Checklist: Dead Prototype 3D vs Alive Production 3D

Use this **15-point pass/fail gate** (directly automatable in Python/Swift audit scripts) before exporting any episode:

| # | Dimension | ❌ Prototype 3D Looks **DEAD** | ✅ Production-Ready 3D Feels **ALIVE** | Target Metric / Audit Check |
|---|---|---|---|---|
| 1 | **Lighting Ratio** | Flat frontal `1:1–1.5:1`; no shadow side | Motivated key + neg fill (`2.5:1` / `4:1` / `7:1`) | Verify `(K+F)/F` matches scene mood |
| 2 | **Shadow Color** | Crushed `#000000` or neutral grey | Cool teal/indigo fill opposing warm key | Min shadow `sRGB V ≥ 0.06`, `hue ≠ neutral` |
| 3 | **Eye Catchlights** | Missing, flat, or blinding twin LEDs | Linked 10/2 o'clock glint; lowered/dimmed on grief | Catchlight luminance active ≥ 90% shots |
| 4 | **Exposure Lock** | Auto-exposure washes out Twist shadows | Locked camera EV across mood shift | `wantsExposureAdaptation == false` |
| 5 | **Color Script** | Same mid-bright pastel from sec 0→60 | Shifts HSV/Kelvin across Act 1 → 2 → Twist → End | ΔKelvin ≥ `1500 K` & ΔV ≥ `0.25` into Twist |
| 6 | **Depth Planes** | Character pasted against sharp flat wall | FG soft silhouette + sharp MG + hazy cool BG | ≥ 3 distinct Z-planes + fog exp2 active |
| 7 | **Ambient Motion** | Zero air/wind/dust motion during pauses | Dust motes + cloud shadow gobo + foliage/cloth sway | Frame-diff in BG > `0.2%` even on held shot |
| 8 | **Anticipation** | Limb teleports straight into action | `3–5 fr` opposite wind-up (or `8–15 fr` heavy) | Opposite velocity sign prior to key peak |
| 9 | **Follow-Through** | Hair/clothes freeze exact frame body stops | Settle `4–8 fr` (@30fps) after root stop | Secondary spring lag `≥ 125 ms` |
| 10 | **Joint Overlap** | Hips+torso+head turn as one rigid brick | `2–3 fr` cascade offset (eyes→head→neck→spine) | Non-zero phase lag across bone chain |
| 11 | **Path Curves** | Straight robotic linear interpolation | Ease-in/out + U-arcs + quaternion slerp | Zero linear tangents on acting bones |
| 12 | **Eye Saccades** | Eyes glued dead-center or glide slowly | `1–3 fr` snap saccades, **2–5 fr before head turn** | Eye velocity peak precedes head yaw peak |
| 13 | **Blink Biology** | Metronomic 3.0 s timer or zero blinks | `~17/min` rest, `~26/min` talk, `~4.5/min` focus + variance | Randomized interval (`σ ≥ 30%`) + state tie |
| 14 | **Facial Asymmetry** | Perfect mirror L/R brows & smile | `10–20%` amplitude & `1–2 fr` offset; brow leads `2 fr` | `abs(left - right) > 0.05` on hero poses |
| 15 | **Moving Holds** | Transform velocity hits `0.000` freeze | Chest breathing (`3.75–5 s`) + 3–6% pose drift | Non-zero micro-motion on every idle frame |

---

## 6. Verified References & Sources

### Peer-Reviewed Scientific Studies `[Peer-Reviewed]`
1. **Bentivoglio, A. R., Bressman, S. B., Cassetta, E., Carretta, D., Tonali, P., & Albanese, A. (1997).** *"Analysis of blink rate patterns in normal subjects."* *Movement Disorders* (indexed via PubMed/NIH). Findings used: mean spontaneous blink rate = **17/min** resting, **26/min** conversation, **4.5/min** reading (n = 150 healthy subjects).
2. **Bahill, A. T., Clark, M. R., & Stark, L. (1975).** *"The main sequence, a tool for studying human eye movements."* (Foundational oculomotor literature defining non-linear amplitude–velocity–duration scaling of saccades, ~30–100+ ms).
3. **Ekman, P., & Friesen, W. V. (1978).** *Facial Action Coding System (FACS).* Anatomical basis for **AU1** (*frontalis pars medialis*), **AU4** (*corrugator supercilii / depressor glabellae / depressor supercilii*), and **AU15** (*lip corner depressor*) in sadness/distress blends.
4. **NIH / NCBI Eye-Tracking Literature Summaries:** Human saccade planning latency ranges typically `100–1000 ms` depending on cognitive/emotional task.

### Canonical Cinematography, Color & Animation Manuals `[Craft Manual]`
5. **Brown, Blain.** *Cinematography: Theory and Practice.* Key-to-fill contrast ratios & stops (`2:1 = 1 stop`, `4:1 = 2 stops`, `8:1 = 3 stops`), Rembrandt lighting ratios (`4:1–8:1+`).
6. **Birn, Jeremy.** *Digital Lighting & Rendering* (Peachpit Press / New Riders; Pixar Lighting TD). Motivated lighting, avoiding pure black shadows via cool fill light rather than heavily tinting single-light `shadowColor`, eye catchlights & light linking.
7. **Gurney, James.** *Color and Light: A Guide for the Realist Painter.* Kelvin temperature anchors (`~1800 K` candle, `~2400–3000 K` low sun, `6000–7000 K` overcast, `10000 K+` blue sky shade), colored shadows law, warm key / cool fill, aerial perspective & reverse aerial perspective.
8. **Johnston, Ollie, & Thomas, Frank (1981).** *Disney Animation: The Illusion of Life.* The 12 Basic Principles of Animation.
9. **Williams, Richard.** *The Animator's Survival Kit.* 24 fps timing charts, anticipation frames (`2–4 fr` snappy vs `12+ fr` heavy), follow-through/overlapping drag & overshoot, breaking joints (`1–2 fr` breakdowns).
10. **Deakins, Roger (Cinematography Practice / Interviews).** Motivated practical lighting and subtractive lighting / negative fill (black flags/duvetyne) for chiaroscuro facial sculpting.

### Production Talks, Color Scripts & Studio Case Studies `[Case Study]`
11. **Pixar Animation Studios — Sharon Calahan (DP/Lighting) & Lou Romano (Art Director).** Color scripts mapping sequential hue, saturation, and value across emotional arcs (*A Bug's Life*, *Toy Story*, *The Incredibles*, *Up*).
12. **Sony Pictures Imageworks — SIGGRAPH 2019 Production Session:** *"Swing into another dimension: the making of Spider-Man: Into the Spider-Verse."* Colored graphic shadows, halftone/Ben-Day dots & hatching, CMYK misregistration, animating on "twos" (12 fps) vs "ones" (24 fps) & mixed frame rates (simulation strobing caveat).
13. **Fortiche Production / Riot Games — *Arcane* Production Breakdowns.** Hand-painted UV textures (Mari), compositing-stage chiaroscuro sculpting via normal/position passes, colored volumetric fog/light shafts, tuned SSS blended with painted skin.
14. **Studio Ghibli — Michiyo Yasuda (Color Designer, *Nausicaä* through *The Wind Rises*).** Chromatic colored shadows (avoiding default black/grey), multi-plane air perspective, luminous layered skies & wind-responsive palette shifts.
15. **Internal Studio Continuity Reference:** [01R-Empat-Menit/Cerita.md](../../../01R-Empat-Menit/Cerita.md) (Pulau Lamat characters, props, and episode time-of-day arc).

---
*Note on evidence boundaries: All engine-specific numeric presets (SceneKit `intensity`, FogExp2 `density`, particle velocity, sine wind amplitudes, TikTok safe-zone percentages, and 30 fps frame conversions) are `[Studio Heuristic]` starting values calibrated to implement the verified `[Peer-Reviewed]`, `[Craft Manual]`, and `[Case Study]` principles above — fine-tune per shot in lookdev.*
