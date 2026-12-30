import Foundation
import Metal
import SceneKit
import CoreGraphics
import CoreText
import AppKit
import ImageIO
import UniformTypeIdentifiers
import Darwin

// MARK: - Clean Cinema Safe-Zone Overlay State & Compositor (ZERO Cheesy Cartoon Stickers!)

struct CinemaOverlayState {
    var captionText: String? = nil
    var captionHighlight: String = ""
    var captionAlpha: Double = 1.0
    var timerSeconds: Double? = nil
    var timerAlarmRed: Bool = false
    var whiteFlashAlpha: Double = 0.0
    var endCardAlpha: Double = 0.0
    var episodeTagAlpha: Double = 0.0
}

final class CinemaOverlayCompositor {
    static func composite(into bgra: inout [UInt8], width W: Int, height H: Int, state: CinemaOverlayState) {
        let cs = CGColorSpaceCreateDeviceRGB()
        let bi = CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue
        bgra.withUnsafeMutableBytes { raw in
            guard let base = raw.baseAddress,
                  let ctx = CGContext(data: base, width: W, height: H, bitsPerComponent: 8, bytesPerRow: W * 4, space: cs, bitmapInfo: bi)
            else { return }

            let fw = CGFloat(W), fh = CGFloat(H)

            // 1. Subtle 2-frame warm white flash ONLY on copper plate memory wipe
            if state.whiteFlashAlpha > 0.01 {
                ctx.setFillColor(red: 1.0, green: 0.97, blue: 0.90, alpha: CGFloat(clamp01(state.whiteFlashAlpha)))
                ctx.fill(CGRect(x: 0, y: 0, width: fw, height: fh))
            }

            // 2. Minimal Top-Left Episode Series Pill (subtle, TikTok-safe Y: 8.5%)
            if state.episodeTagAlpha > 0.01 {
                let a = CGFloat(clamp01(state.episodeTagAlpha))
                let pillRect = CGRect(x: fw * 0.065, y: fh * 0.895, width: fw * 0.42, height: fh * 0.036)
                let path = CGPath(roundedRect: pillRect, cornerWidth: pillRect.height * 0.5, cornerHeight: pillRect.height * 0.5, transform: nil)
                ctx.setFillColor(red: 0.06, green: 0.10, blue: 0.14, alpha: 0.58 * a)
                ctx.addPath(path)
                ctx.fillPath()

                drawCenteredText(
                    ctx: ctx,
                    text: "EP 01 · EMPAT MENIT",
                    centerX: pillRect.midX,
                    baselineY: pillRect.midY - fh * 0.007,
                    fontName: "HelveticaNeue-Bold",
                    fontSize: fw * 0.029,
                    color: NSColor(calibratedRed: 0.96, green: 0.94, blue: 0.88, alpha: 0.95 * a)
                )
            }

            // 3. Minimal Cinema Stopwatch HUD Pill (top-center safe zone Y: 14% from top)
            if let sec = state.timerSeconds {
                let tot = max(0, Int(sec.rounded(.down)))
                let mm = tot / 60, ss = tot % 60
                let label = String(format: "%02d:%02d", mm, ss)
                let pw = fw * 0.30, ph = fh * 0.052
                let rect = CGRect(x: (fw - pw) * 0.5, y: fh * 0.825, width: pw, height: ph)
                let path = CGPath(roundedRect: rect, cornerWidth: ph * 0.45, cornerHeight: ph * 0.45, transform: nil)
                if state.timerAlarmRed {
                    ctx.setFillColor(red: 0.68, green: 0.10, blue: 0.13, alpha: 0.90)
                } else {
                    ctx.setFillColor(red: 0.07, green: 0.11, blue: 0.15, alpha: 0.72)
                }
                ctx.addPath(path)
                ctx.fillPath()

                ctx.setStrokeColor(red: 1.0, green: 1.0, blue: 1.0, alpha: state.timerAlarmRed ? 0.55 : 0.22)
                ctx.setLineWidth(2.0)
                ctx.addPath(path)
                ctx.strokePath()

                drawCenteredText(
                    ctx: ctx,
                    text: label,
                    centerX: rect.midX,
                    baselineY: rect.midY - fh * 0.011,
                    fontName: "Menlo-Bold",
                    fontSize: fw * 0.052,
                    color: NSColor(calibratedRed: 1.0, green: 0.98, blue: 0.95, alpha: 0.98)
                )
            }

            // 4. Clean Netflix/Cinema Indonesian Captions in TikTok Safe Zone (Y: 25%..34% from bottom = clears bottom UI!)
            if let rawText = state.captionText, !rawText.isEmpty, state.captionAlpha > 0.01 {
                let lines = rawText.components(separatedBy: "\n")
                let fontSize = fw * 0.0375
                let lineH = fontSize * 1.34
                let blockH = CGFloat(lines.count) * lineH + fh * 0.022
                let centerY = fh * 0.275
                let boxW = fw * 0.84
                let boxX = fw * 0.065
                let boxRect = CGRect(x: boxX, y: centerY - blockH * 0.5, width: boxW, height: blockH)
                let path = CGPath(roundedRect: boxRect, cornerWidth: 18, cornerHeight: 18, transform: nil)
                ctx.setFillColor(red: 0.05, green: 0.08, blue: 0.11, alpha: CGFloat(0.62 * state.captionAlpha))
                ctx.addPath(path)
                ctx.fillPath()

                for (i, line) in lines.enumerated() {
                    let yOff = boxRect.maxY - fh * 0.015 - CGFloat(i + 1) * lineH + fontSize * 0.25
                    drawStyledCaptionLine(
                        ctx: ctx,
                        text: line,
                        highlight: state.captionHighlight,
                        centerX: boxRect.midX,
                        baselineY: yOff,
                        fontSize: fontSize,
                        alpha: CGFloat(state.captionAlpha)
                    )
                }
            }

            // 5. Clean Re-Hook End-Card Overlay (B06b cliffhanger)
            if state.endCardAlpha > 0.01 {
                let a = CGFloat(clamp01(state.endCardAlpha))
                let band = CGRect(x: fw * 0.075, y: fh * 0.22, width: fw * 0.82, height: fh * 0.115)
                let path = CGPath(roundedRect: band, cornerWidth: 20, cornerHeight: 20, transform: nil)
                ctx.setFillColor(red: 0.06, green: 0.09, blue: 0.13, alpha: 0.82 * a)
                ctx.addPath(path)
                ctx.fillPath()
                ctx.setStrokeColor(red: 0.95, green: 0.72, blue: 0.32, alpha: 0.75 * a)
                ctx.setLineWidth(2.2)
                ctx.addPath(path)
                ctx.strokePath()

                drawCenteredText(
                    ctx: ctx,
                    text: "Kenapa Bima mutusin Sari?",
                    centerX: band.midX,
                    baselineY: band.midY + fh * 0.012,
                    fontName: "HelveticaNeue-Bold",
                    fontSize: fw * 0.044,
                    color: NSColor(calibratedRed: 0.99, green: 0.96, blue: 0.90, alpha: a)
                )
                drawCenteredText(
                    ctx: ctx,
                    text: "LANJUT EP 02 · EMPAT MENIT  →",
                    centerX: band.midX,
                    baselineY: band.midY - fh * 0.028,
                    fontName: "HelveticaNeue-CondensedBlack",
                    fontSize: fw * 0.036,
                    color: NSColor(calibratedRed: 0.96, green: 0.75, blue: 0.34, alpha: a)
                )
            }
        }
    }

    private static func drawCenteredText(ctx: CGContext, text: String, centerX: CGFloat, baselineY: CGFloat, fontName: String, fontSize: CGFloat, color: NSColor) {
        let font = CTFontCreateWithName(fontName as CFString, fontSize, nil)
        let attr = NSAttributedString(string: text, attributes: [.font: font, .foregroundColor: color])
        let line = CTLineCreateWithAttributedString(attr)
        var ascent: CGFloat = 0, descent: CGFloat = 0, leading: CGFloat = 0
        let w = CGFloat(CTLineGetTypographicBounds(line, &ascent, &descent, &leading))
        ctx.textPosition = CGPoint(x: centerX - w * 0.5, y: baselineY)
        CTLineDraw(line, ctx)
    }

    private static func drawStyledCaptionLine(ctx: CGContext, text: String, highlight: String, centerX: CGFloat, baselineY: CGFloat, fontSize: CGFloat, alpha: CGFloat) {
        let font = CTFontCreateWithName("HelveticaNeue-Medium" as CFString, fontSize, nil)
        let boldFont = CTFontCreateWithName("HelveticaNeue-Bold" as CFString, fontSize, nil)
        let baseColor = NSColor(calibratedRed: 0.98, green: 0.97, blue: 0.95, alpha: alpha)
        let hiColor = highlight == "Mbak"
            ? NSColor(calibratedRed: 0.62, green: 0.86, blue: 0.98, alpha: alpha)
            : NSColor(calibratedRed: 0.99, green: 0.80, blue: 0.36, alpha: alpha)

        let ms = NSMutableAttributedString(string: text, attributes: [.font: font, .foregroundColor: baseColor])
        if !highlight.isEmpty, let range = text.range(of: highlight) {
            let nsRange = NSRange(range, in: text)
            ms.addAttributes([.font: boldFont, .foregroundColor: hiColor], range: nsRange)
        }

        let shadowAttr = NSMutableAttributedString(string: text, attributes: [
            .font: font,
            .foregroundColor: NSColor(calibratedRed: 0.0, green: 0.0, blue: 0.0, alpha: 0.58 * alpha)
        ])
        let sLine = CTLineCreateWithAttributedString(shadowAttr)
        let mLine = CTLineCreateWithAttributedString(ms)
        var ascent: CGFloat = 0, descent: CGFloat = 0, leading: CGFloat = 0
        let w = CGFloat(CTLineGetTypographicBounds(mLine, &ascent, &descent, &leading))
        let tx = centerX - w * 0.5
        ctx.textPosition = CGPoint(x: tx + 1.5, y: baselineY - 1.5)
        CTLineDraw(sLine, ctx)
        ctx.textPosition = CGPoint(x: tx, y: baselineY)
        CTLineDraw(mLine, ctx)
    }
}

// MARK: - 6-Beat Production Vertical Cinema Director (Hitchcock Dolly Zoom + Blain Brown Lighting!)

final class EmpatMenitV3Director {
    let timeline: TimelineV3
    let lipSync: LipSyncV3

    init(timeline: TimelineV3, lipSync: LipSyncV3) {
        self.timeline = timeline
        self.lipSync = lipSync
    }

    /// Natural spontaneous human blink (Bentivoglio 1997: ~3.2s cycle, 70ms close + 140ms open)
    private func blinkCurve(_ t: Double, offset: Double) -> Double {
        let c = (t + offset).truncatingRemainder(dividingBy: 3.35)
        if c < 3.12 { return 0.0 }
        let b = c - 3.12
        if b < 0.07 { return b / 0.07 }
        if b < 0.21 { return max(0.0, 1.0 - (b - 0.07) / 0.14) }
        return 0.0
    }

    func update(
        time t: Double,
        frame: Int,
        scene: SCNScene,
        world: PulauLamatWorldV3,
        sari: DesignerVinylCharacter,
        bima: DesignerVinylCharacter,
        cameraNode: SCNNode,
        overlay: inout CinemaOverlayState
    ) {
        let b = timeline.beats
        let ls = lipSync.sample(atFrame: frame)
        world.resetFrame()
        overlay = CinemaOverlayState()

        // Active caption & subtle episode tag
        overlay.episodeTagAlpha = (t > 0.3 && t < b.rehook_start) ? 0.90 : 0.0
        if let ln = timeline.activeLine(at: t) {
            overlay.captionText = ln.sub_display
            if ln.id == "V4_04a_Bima_Stranger" { overlay.captionHighlight = "Mbak" }
            else if ln.id == "V4_05b_Bima_Memo2" { overlay.captionHighlight = "putus" }
            else if ln.id == "V4_01a_Sari_VO_Rule" { overlay.captionHighlight = "ingatan" }
            else if ln.id == "V4_01b_Sari_VO_Hook" { overlay.captionHighlight = "lupa" }
            else if ln.id == "V4_02b_Bima_Bet" { overlay.captionHighlight = "empat menit" }
            let fadeIn = smoothstep(ln.start - 0.04, ln.start + 0.10, t)
            let fadeOut = 1.0 - smoothstep(ln.end - 0.04, ln.end + 0.10, t)
            overlay.captionAlpha = fadeIn * fadeOut
        }

        // Default poses with living breathing + natural spontaneous blinks
        var sp = VinylPose()
        var bp = VinylPose()
        sp.breathPhase = t * 1.65
        bp.breathPhase = t * 1.50 + 1.2
        sp.blinkAmount = blinkCurve(t, offset: 0.45)
        bp.blinkAmount = blinkCurve(t, offset: 1.85)
        sp.mouthOpen = ls.sariMouth
        bp.mouthOpen = ls.bimaMouth
        sp.hairSway = sin(t * 2.4) * 0.45 + ls.sariMouth * sin(t * 11.0) * 0.25

        // Camera defaults
        var camPos = v3(0.0, 0.92, 2.05)
        var camTarget = v3(0.0, 0.78, 0.0)
        var focalMM = 44.0
        var fStop = 3.2
        var focusDist = 1.85
        var useDOF = true

        // =========================================================================
        // BEAT 1 (0.0 .. b01_end): HOOK — Golden Morning Kiosk (2.5:1, 4900K)
        // ECU Copper Plate + 20L Jerrycan -> Smooth Pull-Back & L->R Reveal to MCU!
        // =========================================================================
        if t < b.b01_end {
            let u = smoothstep(0.0, b.b01_end, t)
            world.kioskGroup.isHidden = false
            world.benchGroup.isHidden = true
            world.animateDustMotes(time: t, visible: true)
            world.setLighting(scene: scene, warmth: 1.0, keyFillRatio: 2.5)

            // Sari (left) playfully leaning over turquoise counter holding chrome stopwatch
            sp.position = v3(-0.30, 0.12, 0.02)
            sp.yawDeg = 28.0
            sp.torsoPitchDeg = 6.0
            sp.headYawDeg = -4.0
            sp.headRollDeg = -5.0 + sin(t * 2.8) * 3.0
            sp.rightArmPitchDeg = 64.0 + sin(t * 3.2) * 5.0
            sp.rightArmRollDeg = 18.0
            sp.rightForearmBendDeg = 32.0
            sp.leftArmPitchDeg = 36.0
            sp.leftArmRollDeg = 16.0
            sp.emotion = .playfulTease
            sp.eyeGazeYawDeg = 6.0

            // Bima (right) hovering right mitten above copper plate, smiling warmly
            bp.position = v3(0.32, 0.12, 0.08)
            bp.yawDeg = -30.0
            bp.headRollDeg = 4.0 + sin(t * 2.1) * 2.0
            bp.rightArmPitchDeg = 52.0 + sin(t * 3.6) * 4.0
            bp.rightArmRollDeg = 16.0
            bp.rightForearmBendDeg = 28.0
            bp.leftArmPitchDeg = 16.0
            bp.leftArmRollDeg = 14.0
            bp.emotion = .warmFond
            bp.eyeGazeYawDeg = -7.0

            // Stopwatch held cleanly in front of Sari's raised right hand
            world.stopwatchNode.isHidden = false
            world.updateStopwatch(seconds: 0.0, alarmRed: false)
            world.stopwatchNode.position = v3(-0.07, 0.72 + sin(t * 3.2) * 0.012, 0.30)
            world.stopwatchNode.eulerAngles = v3(-0.08, 0.18, 0.06)

            // Smooth pull-back + L->R reveal from copper plate / 20L -> MCU Two-Shot!
            let p0 = v3(0.24, 0.68, 1.25)
            let p1 = v3(0.00, 0.90, 2.28)
            let t0 = v3(0.18, 0.56, 0.28)
            let t1 = v3(0.01, 0.70, 0.06)
            let camU = smoothstep(0.0, 0.72, u)
            camPos = lerpV3(p0, p1, camU)
            camTarget = lerpV3(t0, t1, camU)
            focalMM = lerp(48.0, 35.0, camU)
            focusDist = distV3(camPos, camTarget)
            fStop = 2.8

            if t > 1.8 { overlay.timerSeconds = 0.0 }
        }
        // =========================================================================
        // BEAT 2 (b01_end .. b02_end): WARMTH + QUESTION — Intimate L->R Drift
        // Bima grins proudly, pats chest pocket envelope, softens on "Tapi Ri..."
        // =========================================================================
        else if t < b.b02_end {
            let u = smoothstep(b.b01_end, b.b02_end, t)
            let tenderPhase = smoothstep(b.b01_end + 2.1, b.b01_end + 2.9, t)
            world.kioskGroup.isHidden = false
            world.benchGroup.isHidden = true
            world.animateDustMotes(time: t, visible: true)
            world.setLighting(scene: scene, warmth: lerp(1.0, 0.90, tenderPhase), keyFillRatio: lerp(2.5, 3.0, tenderPhase))

            sp.position = v3(-0.30, 0.12, 0.02)
            sp.yawDeg = 34.0
            sp.headRollDeg = lerp(-7.0, 4.0, tenderPhase)
            sp.headPitchDeg = lerp(-3.0, 2.0, tenderPhase)
            sp.rightArmPitchDeg = 44.0
            sp.rightArmRollDeg = 16.0
            sp.emotion = tenderPhase < 0.5 ? .playfulTease : .warmFond
            sp.eyeGazeYawDeg = 7.0

            bp.position = v3(0.30, 0.12, 0.08)
            bp.yawDeg = -32.0
            bp.torsoPitchDeg = lerp(-4.0, 5.0, tenderPhase)
            bp.headRollDeg = lerp(7.0, -4.0, tenderPhase)
            bp.headPitchDeg = lerp(-4.0, 4.0, tenderPhase)
            // Left hand pats chest pocket envelope around t = b01_end + 1.8s!
            let pat = sin(clamp01((t - (b.b01_end + 1.4)) / 1.1) * Double.pi)
            bp.leftArmPitchDeg = 16.0 + pat * 52.0
            bp.leftArmRollDeg = 16.0 + pat * 6.0
            bp.leftForearmBendDeg = 18.0 + pat * 48.0
            bp.rightArmPitchDeg = 34.0
            bp.rightArmRollDeg = 16.0
            bp.emotion = .warmFond
            bp.eyeGazeYawDeg = -6.0
            bp.eyeGazePitchDeg = pat * -6.0

            // Intimate L->R camera drift slightly favoring Bima (subtle low 3 deg warmth angle)
            camPos = lerpV3(v3(-0.08, 0.88, 2.05), v3(0.16, 0.86, 1.86), u)
            camTarget = lerpV3(v3(0.02, 0.74, 0.12), v3(0.14, 0.75, 0.15), u)
            focalMM = 38.0
            focusDist = distV3(camPos, camTarget)
            fStop = 2.6
        }
        // =========================================================================
        // BEAT 3A (b02_end .. bench_cut): MEMORY WIPE — ECU Copper Plate + Water Surge!
        // =========================================================================
        else if t < b.bench_cut {
            world.kioskGroup.isHidden = false
            world.benchGroup.isHidden = true
            world.animateDustMotes(time: t, visible: true)
            world.setLighting(scene: scene, warmth: 0.88, keyFillRatio: 3.0)

            let pressU = smoothstep(b.b02_end, b.plate_click1, t)
            let waterOn = (t >= b.water_surge)

            sp.position = v3(-0.44, 0.12, 0.02)
            sp.yawDeg = 42.0
            sp.emotion = .warmFond

            bp.position = v3(0.24, 0.12, 0.08)
            bp.yawDeg = -18.0
            bp.rightArmPitchDeg = lerp(52.0, 72.0, pressU)
            bp.rightArmRollDeg = 14.0
            bp.rightForearmBendDeg = lerp(42.0, 14.0, pressU)
            bp.emotion = .warmFond

            if t >= b.plate_click1 {
                world.plateLedMat.diffuse.contents = colorRGB(1.0, 0.42, 0.22)
            }
            let flashAge = abs(t - b.plate_click2)
            if flashAge < 0.075 {
                overlay.whiteFlashAlpha = (1.0 - flashAge / 0.075) * 0.78
            }

            if waterOn {
                world.waterStreamNode.isHidden = false
                let wScale = 0.88 + 0.18 * sin(t * 36.0)
                world.waterStreamNode.scale = v3(wScale, 1.0, wScale)
                let wu = smoothstep(b.water_surge, b.bench_cut, t)
                camPos = lerpV3(v3(0.24, 0.76, 1.32), v3(0.48, 0.82, 1.38), wu)
                camTarget = lerpV3(v3(0.24, 0.56, 0.28), v3(0.46, 0.68, 0.28), wu)
                focalMM = 46.0
            } else {
                camPos = v3(0.20, 0.76, 1.24)
                camTarget = v3(0.16, 0.54, 0.30)
                focalMM = 48.0
            }
            focusDist = distV3(camPos, camTarget)
            fStop = 2.4
        }
        // =========================================================================
        // BEAT 3B (bench_cut .. b03_end): ESCALATION — Coastal Bench Countdown (01:12 -> 03:59)
        // Light cools 5200K -> 5800K (3.5:1), Sari's shoes swing then stop dead at 03:58!
        // =========================================================================
        else if t < b.b03_end {
            let u = smoothstep(b.bench_cut, b.b03_end, t)
            world.kioskGroup.isHidden = true
            world.benchGroup.isHidden = false
            world.animateDustMotes(time: t, visible: false)
            world.setLighting(scene: scene, warmth: lerp(0.72, 0.34, u), keyFillRatio: lerp(3.2, 4.4, u))

            // Stopwatch climbs rapidly 01:12 -> 03:59!
            let simSec = lerp(72.0, 239.4, pow(u, 0.85))
            overlay.timerSeconds = simSec
            overlay.timerAlarmRed = false

            // Sari seated on wooden bench swinging shoes joyfully, stopping dead as u -> 0.82!
            let swingAmp = 1.0 - smoothstep(0.68, 0.86, u)
            sp.position = v3(-0.26, 0.14, -0.08)
            sp.yawDeg = 12.0
            sp.seated = true
            sp.footSwingDeg = sin(t * 5.2) * 14.0 * swingAmp
            sp.headYawDeg = lerp(0.0, 22.0, smoothstep(0.58, 0.92, u)) // Glances down pier road right!
            sp.headRollDeg = lerp(-6.0, 2.0, u)
            sp.rightArmPitchDeg = 46.0
            sp.rightArmRollDeg = 16.0
            sp.rightForearmBendDeg = 36.0
            sp.leftArmPitchDeg = 34.0
            sp.leftArmRollDeg = 16.0
            sp.emotion = u < 0.72 ? .confidentWait : .hopeFreeze
            sp.eyeGazeYawDeg = lerp(-4.0, 12.0, smoothstep(0.55, 0.92, u))

            // Blue pen held in Sari's right hand
            world.penNode.isHidden = false
            world.penNode.position = v3(-0.10, 0.61, 0.12)
            world.penNode.eulerAngles = v3(0.35, 0.2, -0.65 + sin(t * 4.5) * 0.25 * swingAmp)

            // Bima hidden offstage right until 04:01
            bp.position = v3(3.0, 0.0, 0.0)

            // Slow subtle push-in as countdown nears 03:59
            camPos = lerpV3(v3(-0.22, 0.86, 1.56), v3(-0.22, 0.84, 1.32), u)
            camTarget = v3(-0.24, 0.68, -0.06)
            focalMM = lerp(46.0, 52.0, u)
            focusDist = distV3(camPos, camTarget)
            fStop = 2.6
        }
        // =========================================================================
        // BEAT 4 (b03_end .. b04_end): CLIMAX PART 1 — 04:01 RED + 7:1 COOL TEAL REMBRANDT!
        // Bima enters R->L (opposition vector!) stopping 1.2m away. "Permisi... Mbak Sari, ya?"
        // Sari offers blue pen -> FREEZES MID-AIR!
        // =========================================================================
        else if t < b.b04_end {
            let age = t - b.b04_start
            let enterU = smoothstep(0.0, 0.65, age)
            let sariReact = smoothstep(2.85, 3.35, age)
            let freezeU = smoothstep(3.85, 4.30, age)

            world.kioskGroup.isHidden = true
            world.benchGroup.isHidden = false
            world.animateDustMotes(time: t, visible: false)
            world.setLighting(scene: scene, warmth: 0.06, keyFillRatio: 7.0)

            if age < 2.2 {
                overlay.timerSeconds = 241.0 // 04:01 CRIMSON!
                overlay.timerAlarmRed = true
            }

            // Sari seated left -> leans forward hopeful offering pen -> FREEZES cold!
            sp.position = v3(-0.42, 0.14, -0.08)
            sp.yawDeg = 38.0
            sp.seated = true
            sp.torsoPitchDeg = lerp(2.0, 12.0, sariReact) * (1.0 - 0.35 * freezeU)
            sp.headYawDeg = 14.0
            sp.headPitchDeg = lerp(-4.0, 3.0, freezeU)
            sp.rightArmPitchDeg = lerp(34.0, 74.0, sariReact)
            sp.rightArmRollDeg = 16.0
            sp.rightForearmBendDeg = lerp(34.0, 14.0, sariReact)
            sp.emotion = (sariReact > 0.2 && freezeU < 0.5) ? .warmFond : .hopeFreeze
            sp.catchlightIntensity = lerp(0.88, 0.58, freezeU)
            sp.eyeGazeYawDeg = 10.0

            // Offered blue pen frozen mid-air!
            world.penNode.isHidden = false
            world.penNode.position = lerpV3(v3(-0.28, 0.60, 0.08), v3(-0.18, 0.68, 0.16), sariReact)
            world.penNode.eulerAngles = v3(0.45, 0.2, -0.85)

            // Bima walks in R->L (resistance vector!) and stops 1.1m short with polite stranger posture!
            bp.position = lerpV3(v3(0.95, 0.0, 0.18), v3(0.42, 0.0, 0.14), enterU)
            bp.yawDeg = -52.0
            bp.headPitchDeg = lerp(12.0, 0.0, smoothstep(0.55, 1.05, age)) // glances down at note -> looks up at Sari
            bp.rightArmPitchDeg = 46.0
            bp.rightArmRollDeg = 16.0
            bp.rightForearmBendDeg = 45.0
            bp.emotion = .politeStranger
            bp.eyeGazeYawDeg = -8.0

            // Locked tripod MS (stillness amplifies cold distance; slight high 6 deg angle on Sari)
            camPos = v3(0.00, 0.98, 2.38)
            camTarget = v3(0.00, 0.68, 0.02)
            focalMM = 36.0
            focusDist = 2.36
            fStop = 3.2
        }
        // =========================================================================
        // BEAT 5 (b04_end .. b05_end): CLIMAX PART 2 — Z-AXIS SHALLOW DOF + HITCHCOCK DOLLY ZOOM!
        // Matches approved Keyframe right panel: Foreground-Right bokeh smartphone + Sari Midground-Left!
        // =========================================================================
        else if t < b.b05_end {
            let u = smoothstep(b.b05_start, b.b05_end, t)
            let memoU = smoothstep(b.phone_tap, b.sub_drop + 0.6, t)
            let confusedPhase = smoothstep(b.sub_drop + 1.0, b.sub_drop + 1.5, t)

            world.kioskGroup.isHidden = true
            world.benchGroup.isHidden = false
            world.animateDustMotes(time: t, visible: false)
            world.setLighting(scene: scene, warmth: 0.0, keyFillRatio: 7.2, phoneGlow: 0.90)

            // Sari midground-left: shoulders slump, tears glisten, catchlights dim 55%!
            sp.position = v3(-0.28, 0.14, -0.08)
            sp.yawDeg = 18.0
            sp.seated = true
            sp.shoulderSlump = memoU * 0.85
            sp.headYawDeg = lerp(8.0, 14.0, confusedPhase)
            sp.headPitchDeg = lerp(4.0, 9.0, memoU)
            sp.headRollDeg = -4.0 * memoU
            sp.leftArmPitchDeg = 22.0
            sp.leftArmRollDeg = 14.0
            sp.rightArmPitchDeg = 26.0
            sp.rightArmRollDeg = 14.0
            sp.emotion = .heartbreak
            sp.catchlightIntensity = lerp(0.75, 0.36, memoU)
            sp.tearLevel = smoothstep(0.25, 0.85, memoU)
            sp.eyeGazeYawDeg = lerp(10.0, 12.0, confusedPhase)
            sp.eyeGazePitchDeg = lerp(-4.0, 2.0, confusedPhase)

            // Bima foreground-right (Z-axis depth staging! Out-of-focus silhouette framing right third!)
            bp.position = v3(0.32, 0.02, 0.56)
            bp.yawDeg = -118.0
            bp.headYawDeg = lerp(-10.0, -18.0, confusedPhase)
            bp.headRollDeg = confusedPhase * 12.0 // Genuine innocent puzzled head-tilt!
            bp.rightArmPitchDeg = 72.0
            bp.rightArmRollDeg = 18.0
            bp.rightForearmBendDeg = 38.0
            bp.emotion = confusedPhase > 0.3 ? .puzzledStranger : .politeStranger

            // Glowing smartphone held in foreground-right Z-axis layer!
            world.phoneNode.isHidden = false
            world.updatePhoneScreen(level: ls.phoneWave, time: t)
            world.phoneNode.position = v3(0.06, 0.65, 0.44)
            world.phoneNode.eulerAngles = v3(-0.18, -0.52, 0.12)
            world.phoneLightNode.position = v3(0.02, 0.67, 0.36)

            // REAL HITCHCOCK DOLLY ZOOM: f(t) = f0 * (d(t) / d0)!
            // Locks Sari's face scale while compressing weathered turquoise wall behind her!
            let sariHeadPos = v3(-0.26, 0.72, -0.06)
            let d0 = 1.38
            let dT = lerp(1.38, 1.98, smoothstep(0.0, 0.85, u))
            let f0 = 38.0
            focalMM = f0 * (dT / d0) // Mathematically exact 38mm -> 54.5mm Dolly Zoom!

            let dirX = 0.20, dirY = 0.13, dirZ = 0.970
            camPos = v3(Double(sariHeadPos.x) + dirX * dT, Double(sariHeadPos.y) + dirY * dT, Double(sariHeadPos.z) + dirZ * dT)
            camTarget = v3(-0.14, 0.68, 0.02)
            focusDist = distV3(camPos, sariHeadPos)
            fStop = 2.0
        }
        // =========================================================================
        // BEAT 6A (b05_end .. rehook_start): PEREDAAN EXHALE!
        // Blue pen slips & bounces onto wooden bench -> Tight shallow-DOF CU on Sari's whisper!
        // =========================================================================
        else if t < b.rehook_start {
            let age = t - b.b06_start
            let u = smoothstep(b.b06_start, b.rehook_start, t)
            world.kioskGroup.isHidden = true
            world.benchGroup.isHidden = false
            world.animateDustMotes(time: t, visible: false)
            world.setLighting(scene: scene, warmth: 0.02, keyFillRatio: 7.4)

            sp.position = v3(-0.26, 0.14, -0.08)
            sp.yawDeg = 8.0
            sp.seated = true
            sp.shoulderSlump = 1.0
            sp.headPitchDeg = 12.0 + sin(t * 1.4) * 1.5
            sp.headRollDeg = -5.0
            sp.emotion = .heartbreak
            sp.catchlightIntensity = 0.34
            sp.tearLevel = 1.0
            sp.eyeGazePitchDeg = -9.0 // looking down at dropped pen

            bp.position = v3(3.0, 0.0, 0.0) // Bima already turning away

            // Animated blue pen falling & bouncing onto wooden bench at pen_drop!
            world.penNode.isHidden = false
            let dropAge = max(0.0, t - b.pen_drop)
            let benchTopY = 0.378
            var py = 0.56 - 2.6 * dropAge * dropAge
            if py < benchTopY {
                // Damped micro-bounces matching clack-tink-roll foley!
                let over = dropAge - sqrt((0.56 - benchTopY) / 2.6)
                py = benchTopY + abs(sin(over * 22.0)) * exp(-over * 7.5) * 0.032
            }
            let rollX = 0.02 + min(0.09, max(0.0, dropAge - 0.22) * 0.14)
            world.penNode.position = v3(rollX, py, 0.03)
            world.penNode.eulerAngles = v3(0.05, 0.35 + min(1.1, dropAge * 2.4), Double.pi * 0.5)

            if age < 0.95 {
                // Insert low bench shot of the blue pen hitting bare wood (0% hand clipping!)
                camPos = v3(0.06, 0.52, 0.54)
                camTarget = v3(0.04, 0.38, 0.03)
                focalMM = 56.0
                focusDist = 0.54
                fStop = 2.0
            } else {
                // Intimate shallow-DOF High 8 deg CU on Sari's quiet heartbreaking whisper!
                let cuU = smoothstep(0.95, b.rehook_start - b.b06_start, age)
                camPos = lerpV3(v3(-0.18, 0.84, 1.15), v3(-0.20, 0.82, 1.00), cuU)
                camTarget = v3(-0.25, 0.70, -0.06)
                focalMM = 54.0
                focusDist = distV3(camPos, v3(-0.25, 0.72, 0.04))
                fStop = 2.0
            }
        }
        // =========================================================================
        // BEAT 6B (rehook_start .. end): RISING RE-HOOK CLIFFHANGER!
        // Crisp ECU Rack-Focus on Bima's Cream Envelope: "JANGAN BUKA SEBELUM 17.00"
        // Warm 3800K practical amber rim catches the stamp against cool 6500K coastal dusk!
        // =========================================================================
        else {
            let age = t - b.rehook_start
            let u = smoothstep(b.rehook_start, b.b06_end, t)
            world.kioskGroup.isHidden = true
            world.benchGroup.isHidden = false
            world.animateDustMotes(time: t, visible: false)
            world.setLighting(scene: scene, warmth: 0.05, keyFillRatio: 6.2, mysteryAmberRim: 0.95)

            sp.position = v3(-3.0, 0.0, 0.0)
            // Bima's terracotta chest fills upper background behind hero envelope!
            bp.position = v3(0.0, 0.0, 0.0)
            bp.yawDeg = 6.0
            bp.leftArmPitchDeg = 46.0
            bp.leftArmRollDeg = 18.0
            bp.leftForearmBendDeg = 55.0
            bp.emotion = .politeStranger

            // Hero Cream Envelope with razor-sharp red stamp "JANGAN BUKA SEBELUM 17.00"
            world.clueEnvelopeNode.isHidden = false
            let slideUp = smoothstep(0.0, 0.55, age)
            world.clueEnvelopeNode.position = v3(0.02, 0.52 + slideUp * 0.04, 0.16)
            world.clueEnvelopeNode.eulerAngles = v3(-0.06, -0.08 + u * 0.06, -0.05)

            // Crisp dramatic push-in on the envelope stamp (100% unclipped inside 9:16 frame!)
            camPos = lerpV3(v3(0.02, 0.56, 0.92), v3(0.02, 0.56, 0.74), u)
            camTarget = v3(0.02, 0.55, 0.16)
            focalMM = 50.0
            // Subtle rack-focus locking razor-sharp onto the red stamp in 0.35s!
            focusDist = lerp(0.85, distV3(camPos, world.clueEnvelopeNode.position), smoothstep(0.0, 0.38, age))
            fStop = 2.2

            overlay.endCardAlpha = smoothstep(0.55, 1.10, age)
        }

        // Apply character rigs
        sari.apply(pose: sp)
        bima.apply(pose: bp)

        // Apply real optical perspective camera + Metal Depth-of-Field + Pixar Color Script filmic grade!
        cameraNode.position = camPos
        cameraNode.look(at: camTarget)
        if let cam = cameraNode.camera {
            cam.zNear = 0.04
            cam.zFar = 40.0
            cam.focalLength = CGFloat(focalMM)
            cam.sensorHeight = 36.0 // Vertical 9:16 35mm cinema gate!
            cam.wantsHDR = true
            cam.wantsExposureAdaptation = false
            cam.exposureOffset = t < b.bench_cut ? -0.42 : (t < b.b03_end ? -0.35 : -0.15)
            cam.whitePoint = 1.38
            // Real Hardware Metal SSAO (Screen-Space Ambient Occlusion!) for rich Pop-Mart clay-vinyl crevices!
            cam.screenSpaceAmbientOcclusionIntensity = 1.45
            cam.screenSpaceAmbientOcclusionRadius = 0.12
            cam.screenSpaceAmbientOcclusionBias = 0.014
            cam.screenSpaceAmbientOcclusionDepthThreshold = 0.22
            cam.screenSpaceAmbientOcclusionNormalThreshold = 0.32
            cam.wantsDepthOfField = useDOF
            cam.focusDistance = CGFloat(max(0.15, focusDist))
            cam.fStop = CGFloat(fStop)
            cam.apertureBladeCount = 7
            cam.bloomIntensity = t < b.b03_end ? 0.08 : 0.04
            cam.bloomThreshold = 1.18
            cam.vignettingIntensity = t < b.b03_end ? 0.12 : 0.28
            let sat: Double
            if t < b.b02_end { sat = 1.04 }
            else if t < b.b03_end { sat = lerp(1.02, 0.88, smoothstep(b.bench_cut, b.b03_end, t)) }
            else if t < b.rehook_start { sat = 0.80 }
            else { sat = 0.92 }
            cam.saturation = CGFloat(sat)
            cam.contrast = t < b.b03_end ? 0.06 : 0.12
        }
    }
}

// MARK: - Zero-Leak 30 FPS Apple M5 Metal Renderer Entrypoint

func saveBGRAPNG(_ bytes: UnsafePointer<UInt8>, width: Int, height: Int, path: String) -> Bool {
    let cs = CGColorSpaceCreateDeviceRGB()
    let bi = CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue
    guard let ctx = CGContext(data: UnsafeMutableRawPointer(mutating: bytes), width: width, height: height,
                              bitsPerComponent: 8, bytesPerRow: width * 4, space: cs, bitmapInfo: bi),
          let img = ctx.makeImage(),
          let dest = CGImageDestinationCreateWithURL(URL(fileURLWithPath: path) as CFURL, UTType.png.identifier as CFString, 1, nil)
    else { return false }
    CGImageDestinationAddImage(dest, img, nil)
    return CGImageDestinationFinalize(dest)
}

@main
struct EmpatMenitV3App {
    static func main() {
        let args = CommandLine.arguments
        var v3Root = ""
        var mode = "stream"
        var width = 720
        var outDir = ""

        var i = 1
        while i < args.count {
            switch args[i] {
            case "--v3-root": if i + 1 < args.count { v3Root = args[i + 1]; i += 1 }
            case "--mode":    if i + 1 < args.count { mode = args[i + 1]; i += 1 }
            case "--width":   if i + 1 < args.count { width = Int(args[i + 1]) ?? 720; i += 1 }
            case "--out-dir": if i + 1 < args.count { outDir = args[i + 1]; i += 1 }
            default: break
            }
            i += 1
        }
        guard !v3Root.isEmpty else { fputs("ERROR: --v3-root required\n", stderr); exit(2) }
        let W = max(180, min(1080, (width / 18) * 18))
        let H = W * 16 / 9

        let timeline = TimelineV3.load(path: "\(v3Root)/Audio/timeline_v3.json")
        let lipSync = LipSyncV3.load(csvPath: "\(v3Root)/Audio/E01_v3_lipsync_30fps.csv")
        let director = EmpatMenitV3Director(timeline: timeline, lipSync: lipSync)

        guard let dev = MTLCreateSystemDefaultDevice(), let queue = dev.makeCommandQueue() else {
            fputs("ERROR: Metal unavailable\n", stderr); exit(3)
        }

        let scene = SCNScene()
        let world = PulauLamatWorldV3()
        world.bind(to: scene)
        let sari = DesignerVinylCharacter(isSari: true)
        let bima = DesignerVinylCharacter(isSari: false)
        scene.rootNode.addChildNode(sari.rootNode)
        scene.rootNode.addChildNode(bima.rootNode)

        let camNode = SCNNode()
        camNode.camera = SCNCamera()
        scene.rootNode.addChildNode(camNode)

        let renderer = SCNRenderer(device: dev, options: nil)
        renderer.scene = scene
        renderer.pointOfView = camNode
        renderer.autoenablesDefaultLighting = false
        renderer.isJitteringEnabled = false

        // Static ONE-TIME GPU targets + CPU pixel buffer (ZERO per-frame reallocation!)
        let cDesc = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: W, height: H, mipmapped: false)
        cDesc.usage = [.renderTarget, .shaderRead]; cDesc.storageMode = .shared
        let colorTex = dev.makeTexture(descriptor: cDesc)!
        let dDesc = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .depth32Float, width: W, height: H, mipmapped: false)
        dDesc.usage = [.renderTarget]; dDesc.storageMode = .private
        let depthTex = dev.makeTexture(descriptor: dDesc)!

        var bgra = [UInt8](repeating: 0, count: W * H * 4)
        let region = MTLRegionMake2D(0, 0, W, H)
        let viewport = CGRect(x: 0, y: 0, width: W, height: H)

        func renderFrame(frameIdx: Int) {
            autoreleasepool {
                let t = Double(frameIdx) / Double(timeline.fps)
                var ov = CinemaOverlayState()
                SCNTransaction.begin()
                SCNTransaction.animationDuration = 0.0
                SCNTransaction.disableActions = true
                director.update(time: t, frame: frameIdx, scene: scene, world: world, sari: sari, bima: bima, cameraNode: camNode, overlay: &ov)
                SCNTransaction.commit()
                SCNTransaction.flush()

                renderer.update(atTime: t)

                let rpd = MTLRenderPassDescriptor()
                rpd.colorAttachments[0].texture = colorTex
                rpd.colorAttachments[0].loadAction = .clear
                rpd.colorAttachments[0].storeAction = .store
                rpd.colorAttachments[0].clearColor = MTLClearColor(red: 0.14, green: 0.25, blue: 0.34, alpha: 1.0)
                rpd.depthAttachment.texture = depthTex
                rpd.depthAttachment.loadAction = .clear
                rpd.depthAttachment.storeAction = .dontCare
                rpd.depthAttachment.clearDepth = 1.0

                guard let cb = queue.makeCommandBuffer() else { return }
                renderer.render(withViewport: viewport, commandBuffer: cb, passDescriptor: rpd)
                cb.commit()
                cb.waitUntilCompleted()

                bgra.withUnsafeMutableBytes { ptr in
                    if let base = ptr.baseAddress {
                        colorTex.getBytes(base, bytesPerRow: W * 4, from: region, mipmapLevel: 0)
                    }
                }
                CinemaOverlayCompositor.composite(into: &bgra, width: W, height: H, state: ov)
            }
        }

        let t0 = CFAbsoluteTimeGetCurrent()

        if mode == "keyframes" {
            let b = timeline.beats
            let shots: [(String, Double)] = [
                ("01_HookPlate", 0.35),
                ("02_HookKiosk", 2.80),
                ("03_WarmthBima", b.b02_start + 2.2),
                ("04_WipeWater", b.water_surge + 0.35),
                ("05_BenchWait", b.bench_cut + 2.4),
                ("06_ColdMbak", b.b04_start + 1.4),
                ("07_DollyZoomMemo", b.phone_tap + 1.6),
                ("08_PeredaanPen", b.pen_drop + 0.35),
                ("09_PeredaanSari", b.b06_start + 2.4),
                ("10_ReHookEnvelope", b.rehook_start + 1.5),
            ]
            try? FileManager.default.createDirectory(atPath: outDir, withIntermediateDirectories: true)
            for (name, kt) in shots {
                let f = max(0, min(timeline.total_frames - 1, Int((kt * Double(timeline.fps)).rounded())))
                renderFrame(frameIdx: f)
                let p = "\(outDir)/KF_\(name).png"
                _ = bgra.withUnsafeBufferPointer { saveBGRAPNG($0.baseAddress!, width: W, height: H, path: p) }
                fputs(String(format: "KF %@ t=%.2fs rss=%.1f MiB\n", name, kt, MemoryTelemetryV3.currentRSSMiB()), stderr)
            }
            fputs(String(format: "KF_DONE count=%d elapsed=%.2fs peak=%.1f MiB\n", shots.count, CFAbsoluteTimeGetCurrent() - t0, MemoryTelemetryV3.peakRSSMiB()), stderr)
            return
        }

        var warmupRSS = -1.0
        var lastRSS = -1.0
        for f in 0..<timeline.total_frames {
            renderFrame(frameIdx: f)
            let wrote = bgra.withUnsafeBytes { fwrite($0.baseAddress!, 1, $0.count, stdout) }
            if wrote != bgra.count { fputs("ERROR: broken pipe\n", stderr); exit(6) }
            if f == 0 || f == 60 || f % 150 == 0 || f == timeline.total_frames - 1 {
                let r = MemoryTelemetryV3.currentRSSMiB()
                if f == 60 { warmupRSS = r }
                lastRSS = r
                fputs(String(format: "TEL frame=%d/%d rss=%.2f peak=%.2f\n", f, timeline.total_frames, r, MemoryTelemetryV3.peakRSSMiB()), stderr)
                fflush(stderr)
            }
        }
        fflush(stdout)
        let dt = CFAbsoluteTimeGetCurrent() - t0
        fputs(String(format: "STREAM_DONE frames=%d elapsed=%.2fs fps=%.1f warmup=%.2f end=%.2f drift=%+.2f peak=%.2f\n",
                     timeline.total_frames, dt, Double(timeline.total_frames) / max(0.01, dt),
                     warmupRSS, lastRSS, lastRSS - warmupRSS, MemoryTelemetryV3.peakRSSMiB()), stderr)
    }
}
