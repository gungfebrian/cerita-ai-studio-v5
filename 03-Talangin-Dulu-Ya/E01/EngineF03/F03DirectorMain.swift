import Foundation
import Metal
import SceneKit
import CoreGraphics
import CoreText
import AppKit
import ImageIO
import UniformTypeIdentifiers
import Darwin

// MARK: - Clean Safe-Zone Overlay Compositor (Supports RAW & BLEEP Subtitles!)

struct F03OverlayState {
    var captionText: String? = nil
    var captionHighlight: String = ""
    var captionAlpha: Double = 1.0
    var isInnerRant: Bool = false
    var endCardAlpha: Double = 0.0
}

final class F03OverlayCompositor {
    static func composite(into bgra: inout [UInt8], width W: Int, height H: Int, state: F03OverlayState) {
        let cs = CGColorSpaceCreateDeviceRGB()
        let bi = CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue
        bgra.withUnsafeMutableBytes { raw in
            guard let base = raw.baseAddress,
                  let ctx = CGContext(data: base, width: W, height: H, bitsPerComponent: 8, bytesPerRow: W*4, space: cs, bitmapInfo: bi)
            else { return }
            let fw = CGFloat(W), fh = CGFloat(H)

            // Subtle top-left series pill
            let pillRect = CGRect(x: fw * 0.065, y: fh * 0.895, width: fw * 0.46, height: fh * 0.036)
            let pp = CGPath(roundedRect: pillRect, cornerWidth: pillRect.height*0.5, cornerHeight: pillRect.height*0.5, transform: nil)
            ctx.setFillColor(red: 0.07, green: 0.09, blue: 0.12, alpha: 0.64)
            ctx.addPath(pp); ctx.fillPath()
            F03TextureBank.drawCenteredLine(ctx: ctx, text: "EP 01 · TALANGIN DULU YA", fontName: "HelveticaNeue-Bold", fontSize: fw * 0.028,
                                            color: NSColor(calibratedRed: 0.97, green: 0.95, blue: 0.90, alpha: 0.95), cx: pillRect.midX, cy: pillRect.midY)

            // Inner-Rant POV micro-badge ("DALAM HATI DIKA") so muted viewers instantly get the contrast!
            if state.isInnerRant {
                let rRect = CGRect(x: fw * 0.56, y: fh * 0.895, width: fw * 0.34, height: fh * 0.036)
                let rp = CGPath(roundedRect: rRect, cornerWidth: rRect.height*0.5, cornerHeight: rRect.height*0.5, transform: nil)
                ctx.setFillColor(red: 0.78, green: 0.14, blue: 0.16, alpha: 0.88)
                ctx.addPath(rp); ctx.fillPath()
                F03TextureBank.drawCenteredLine(ctx: ctx, text: "DALAM HATI", fontName: "HelveticaNeue-CondensedBlack", fontSize: fw * 0.028,
                                                color: NSColor(calibratedRed: 1.0, green: 0.96, blue: 0.92, alpha: 0.98), cx: rRect.midX, cy: rRect.midY)
            }

            // Crisp TikTok-Safe Captions (auto-hidden when endCard fades in -> ZERO overlap!)
            if let rawText = state.captionText, !rawText.isEmpty, state.captionAlpha > 0.01, state.endCardAlpha < 0.05 {
                let lines = rawText.components(separatedBy: "\n")
                let fontSize = fw * 0.039
                let lineH = fontSize * 1.34
                let blockH = CGFloat(lines.count) * lineH + fh * 0.022
                let boxRect = CGRect(x: fw * 0.065, y: fh * 0.275 - blockH * 0.5, width: fw * 0.84, height: blockH)
                let bp = CGPath(roundedRect: boxRect, cornerWidth: 18, cornerHeight: 18, transform: nil)
                if state.isInnerRant {
                    ctx.setFillColor(red: 0.14, green: 0.04, blue: 0.05, alpha: CGFloat(0.76 * state.captionAlpha))
                } else {
                    ctx.setFillColor(red: 0.06, green: 0.08, blue: 0.11, alpha: CGFloat(0.64 * state.captionAlpha))
                }
                ctx.addPath(bp); ctx.fillPath()
                if state.isInnerRant {
                    ctx.setStrokeColor(red: 0.92, green: 0.24, blue: 0.26, alpha: CGFloat(0.72 * state.captionAlpha))
                    ctx.setLineWidth(2.0); ctx.addPath(bp); ctx.strokePath()
                }
                for (i, line) in lines.enumerated() {
                    let cy = boxRect.maxY - fh * 0.014 - CGFloat(i) * lineH - lineH * 0.5
                    let col = state.isInnerRant
                        ? NSColor(calibratedRed: 1.0, green: 0.94, blue: 0.86, alpha: CGFloat(state.captionAlpha))
                        : NSColor(calibratedRed: 0.98, green: 0.97, blue: 0.95, alpha: CGFloat(state.captionAlpha))
                    F03TextureBank.drawCenteredLine(ctx: ctx, text: line, fontName: state.isInnerRant ? "HelveticaNeue-Bold" : "HelveticaNeue-Medium",
                                                    fontSize: fontSize, color: col, cx: boxRect.midX, cy: cy)
                }
            }

            // Re-Hook End Card
            if state.endCardAlpha > 0.01 {
                let a = CGFloat(clamp01(state.endCardAlpha))
                let band = CGRect(x: fw * 0.065, y: fh * 0.175, width: fw * 0.84, height: fh * 0.095)
                let ep = CGPath(roundedRect: band, cornerWidth: 18, cornerHeight: 18, transform: nil)
                ctx.setFillColor(red: 0.08, green: 0.09, blue: 0.12, alpha: 0.86 * a)
                ctx.addPath(ep); ctx.fillPath()
                ctx.setStrokeColor(red: 0.95, green: 0.72, blue: 0.24, alpha: 0.82 * a)
                ctx.setLineWidth(2.2); ctx.addPath(ep); ctx.strokePath()
                F03TextureBank.drawCenteredLine(ctx: ctx, text: "Punya temen kayak Rafi? Tag orangnya!", fontName: "HelveticaNeue-Bold", fontSize: fw * 0.036,
                                                color: NSColor(calibratedRed: 0.99, green: 0.96, blue: 0.90, alpha: a), cx: band.midX, cy: band.midY + fh * 0.018)
                F03TextureBank.drawCenteredLine(ctx: ctx, text: "LANJUT EP 02 · NAGIH UTANG  →", fontName: "HelveticaNeue-CondensedBlack", fontSize: fw * 0.034,
                                                color: NSColor(calibratedRed: 0.98, green: 0.76, blue: 0.28, alpha: a), cx: band.midX, cy: band.midY - fh * 0.018)
            }
        }
    }
}

// MARK: - 6-Beat Director: Internal-Monologue ↔ Live-Convo Comedic Rant

final class F03Director {
    let timeline: F03Timeline
    let lipSync: F03LipSync
    let isBleep: Bool

    init(timeline: F03Timeline, lipSync: F03LipSync, isBleep: Bool) {
        self.timeline = timeline; self.lipSync = lipSync; self.isBleep = isBleep
    }

    private func blink(_ t: Double, off: Double) -> Double {
        let c = (t + off).truncatingRemainder(dividingBy: 3.15)
        if c < 2.94 { return 0 }
        let b = c - 2.94
        return b < 0.07 ? b / 0.07 : max(0, 1.0 - (b - 0.07) / 0.14)
    }

    func update(time t: Double, frame: Int, scene: SCNScene, world: JakartaCafeWorldF03,
                dika: CafeCharacterRig, rafi: CafeCharacterRig, camNode: SCNNode, ov: inout F03OverlayState) {
        let b = timeline.beats
        let ls = lipSync.sample(atFrame: frame)
        world.resetFrame()
        ov = F03OverlayState()

        if let ln = timeline.activeLine(at: t) {
            ov.captionText = isBleep ? ln.sub_bleep : ln.sub_raw
            ov.isInnerRant = (ln.speaker == "dika_vo")
            ov.captionAlpha = smoothstep(ln.start - 0.03, ln.start + 0.08, t) * (1.0 - smoothstep(ln.end - 0.03, ln.end + 0.08, t))
        }

        var dp = CafePose(); var rp = CafePose()
        dp.position = v3(-0.34, 0.0, 0.02); dp.yawDeg = 22.0
        rp.position = v3(0.34, 0.0, 0.02); rp.yawDeg = -22.0
        dp.breathPhase = t * 1.7; rp.breathPhase = t * 1.5 + 1.0
        dp.blinkAmount = blink(t, off: 0.4); rp.blinkAmount = blink(t, off: 1.9)
        dp.mouthOpen = ls.dikaMouth; rp.mouthOpen = ls.rafiMouth

        var camPos = v3(0, 0.94, 2.22), camTarget = v3(0, 0.74, 0.06)
        var focalMM = 36.0, fStop = 2.8, focusDist = 2.15, rantMood = 0.0

        // B01: HOOK — Red bag drop + snap punch-in to Dika's frozen fake smile + internal monologue!
        if t < b.b01_end {
            let age = t
            let snapToDika = age > 0.85
            rantMood = snapToDika ? 0.85 : 0.0
            dp.emotion = snapToDika ? .innerVolcanoRage : .fakePoliteSmile
            dp.browTwitch = snapToDika ? sin(t * 28.0) * 0.65 : 0.0
            dp.eyeGazeYawDeg = 10.0
            rp.emotion = .smugBreezy
            rp.rightArmPitchDeg = 55.0

            if !snapToDika {
                camPos = v3(0.24, 0.78, 1.08); camTarget = v3(0.24, 0.62, 0.32); focalMM = 48.0
            } else {
                let u = smoothstep(0.85, b.b01_end, t)
                camPos = lerpV3(v3(-0.32, 1.02, 1.32), v3(-0.32, 1.00, 1.12), u)
                camTarget = v3(-0.34, 0.92, 0.04); focalMM = 54.0
            }
            focusDist = distV3(camPos, camTarget)
        }
        // B02: LIVE CONVO SNAP — Cozy neutral cafe daylight! Rafi smugly asks to pay -> Dika overly polite!
        else if t < b.b02_end {
            rantMood = 0.0
            let u = smoothstep(b.b02_start, b.b02_end, t)
            let isDikaTurn = t > (b.b02_end - 2.4)
            rp.emotion = .smugBreezy
            rp.leftArmPitchDeg = 48.0 + sin(t * 4.5) * 6.0
            rp.headRollDeg = -6.0 + sin(t * 3.0) * 3.0
            dp.emotion = .fakePoliteSmile
            dp.headPitchDeg = isDikaTurn ? sin(t * 9.0) * 6.0 : 0.0
            dp.rightArmPitchDeg = isDikaTurn ? 52.0 : 26.0
            world.receiptNode.position = lerpV3(v3(0.08, 0.530, 0.34), v3(-0.10, 0.530, 0.34), smoothstep(0.25, 0.60, u))

            camPos = lerpV3(v3(0.04, 1.02, 2.24), v3(-0.04, 1.00, 2.14), u)
            camTarget = v3(0.0, 0.86, 0.06); focalMM = 36.0; focusDist = 2.12
        }
        // B03: VOLCANIC INNER RANT — Snap crimson rim! Rapid inserts (Sneaker -> Matcha -> Red Bag -> Dika tight rage!)
        else if t < b.b03_end {
            rantMood = 1.0
            dp.emotion = .innerVolcanoRage
            dp.browTwitch = sin(t * 34.0) * 0.90
            dp.headPitchDeg = 4.0
            rp.emotion = .smugBreezy
            world.receiptNode.position = v3(-0.10, 0.530, 0.34)

            if t < b.items_t {
                camPos = v3(-0.32, 1.00, 1.08); camTarget = v3(-0.34, 0.93, 0.04); focalMM = 58.0
            } else if t < b.items_t + 1.05 {
                world.sneakerHeroNode.isHidden = false
                world.sneakerHeroNode.position = v3(0.32, 0.62, 0.36)
                world.sneakerHeroNode.eulerAngles = v3(0.18, -0.45 + (t - b.items_t) * 0.4, 0.12)
                camPos = v3(0.32, 0.74, 1.02); camTarget = v3(0.32, 0.63, 0.36); focalMM = 56.0
            } else if t < b.bangsat_t {
                camPos = v3(0.28, 0.78, 1.08); camTarget = v3(0.28, 0.63, 0.34); focalMM = 52.0
            } else {
                let ru = smoothstep(b.bangsat_t, b.b03_end, t)
                camPos = lerpV3(v3(-0.32, 1.00, 1.12), v3(-0.32, 0.99, 0.92), ru)
                camTarget = v3(-0.34, 0.93, 0.04); focalMM = lerp(58.0, 68.0, ru)
            }
            focusDist = distV3(camPos, camTarget); fStop = 2.0
        }
        // B04: NEAR-SLIP CLIMAX — Angrily leans forward -> INSTANT SNAP BACK to neutral daylight + panicked fake-sweet!
        else if t < b.b04_end {
            let caught = (t >= b.slip_snap)
            rantMood = caught ? 0.0 : 0.90
            world.receiptNode.position = v3(-0.10, 0.530, 0.34)
            world.receiptNode.scale = v3(0.86, 2.2, 0.86)

            if !caught {
                dp.emotion = .innerVolcanoRage
                dp.torsoPitchDeg = 14.0
                dp.rightArmPitchDeg = 66.0
                rp.emotion = .deadInside
                camPos = v3(-0.22, 0.98, 1.34); camTarget = v3(-0.26, 0.90, 0.04); focalMM = 50.0
            } else {
                dp.emotion = .panicFakeSweet
                dp.torsoPitchDeg = -2.0
                dp.headRollDeg = 9.0
                dp.rightArmPitchDeg = 58.0
                rp.emotion = .smugBreezy
                camPos = v3(0.0, 1.02, 2.18); camTarget = v3(0.0, 0.86, 0.06); focalMM = 36.0
            }
            focusDist = distV3(camPos, camTarget)
        }
        // B05: PEREDAAN — Rafi beams smugly -> Slow push-in on Dika dying inside ("Hehe. Mantap.")
        else if t < b.b05_end {
            let dikaCut = (t >= b.clink_t - 0.12)
            rantMood = dikaCut ? 0.22 : 0.0
            rp.emotion = .smugBreezy; rp.torsoPitchDeg = -6.0; rp.leftArmPitchDeg = 56.0
            dp.emotion = .deadInside; dp.headPitchDeg = 5.0; dp.eyeGazeYawDeg = 0.0

            if !dikaCut {
                camPos = v3(0.32, 1.02, 1.44); camTarget = v3(0.34, 0.92, 0.04); focalMM = 46.0
            } else {
                let du = smoothstep(b.clink_t - 0.12, b.b05_end, t)
                camPos = lerpV3(v3(-0.32, 1.02, 1.40), v3(-0.32, 1.00, 1.14), du)
                camTarget = v3(-0.34, 0.92, 0.04); focalMM = 54.0
            }
            focusDist = distV3(camPos, camTarget)
        }
        // B06: RISING RE-HOOK — Croffle box slides onto bill -> PayLater phone alert buzzes -> Dika 4th-wall menace stare!
        else {
            world.croffleBoxNode.isHidden = false
            let slideU = smoothstep(b.b06_start, b.b06_start + 0.9, t)
            world.croffleBoxNode.position = lerpV3(v3(0.34, 0.572, 0.34), v3(-0.04, 0.572, 0.34), slideU)
            let alertOn = (t >= b.buzz_t)
            world.phoneAlertNode.isHidden = !alertOn
            world.phoneAlertNode.position = v3(-0.14, 0.72, 0.44)
            rantMood = alertOn ? 0.92 : 0.0

            rp.emotion = .smugBreezy; rp.rightArmPitchDeg = 54.0
            dp.emotion = alertOn ? .coldMenace : .deadInside
            dp.headYawDeg = alertOn ? -22.0 : 0.0
            dp.eyeGazeYawDeg = alertOn ? 0.0 : 8.0

            if !alertOn {
                camPos = v3(0.02, 1.02, 2.16); camTarget = v3(0.0, 0.84, 0.14); focalMM = 36.0
            } else {
                let mu = smoothstep(b.buzz_t, b.b06_end, t)
                camPos = lerpV3(v3(-0.24, 0.98, 1.38), v3(-0.26, 0.96, 1.12), mu)
                camTarget = v3(-0.26, 0.88, 0.14); focalMM = 52.0
                // End-card fades in cleanly ONLY after final dialogue line finishes -> ZERO overlap!
                ov.endCardAlpha = smoothstep(b.b06_end - 1.15, b.b06_end - 0.80, t)
            }
            focusDist = distV3(camPos, camTarget); fStop = 2.2
        }

        world.setMood(scene: scene, rantAmount: rantMood)
        dika.apply(pose: dp)
        rafi.apply(pose: rp)

        camNode.position = camPos
        camNode.look(at: camTarget)
        if let cam = camNode.camera {
            cam.zNear = 0.04; cam.zFar = 35.0
            cam.focalLength = CGFloat(focalMM); cam.sensorHeight = 36.0
            cam.wantsHDR = true; cam.wantsExposureAdaptation = false
            cam.exposureOffset = CGFloat(lerp(-0.40, -0.18, rantMood))
            cam.whitePoint = 1.38
            // Real Hardware Metal SSAO!
            cam.screenSpaceAmbientOcclusionIntensity = 1.45
            cam.screenSpaceAmbientOcclusionRadius = 0.12
            cam.screenSpaceAmbientOcclusionBias = 0.014
            cam.screenSpaceAmbientOcclusionDepthThreshold = 0.22
            cam.screenSpaceAmbientOcclusionNormalThreshold = 0.32
            cam.wantsDepthOfField = true
            cam.focusDistance = CGFloat(max(0.15, focusDist))
            cam.fStop = CGFloat(fStop); cam.apertureBladeCount = 7
            cam.vignettingIntensity = CGFloat(lerp(0.12, 0.34, rantMood))
            cam.saturation = CGFloat(lerp(1.04, 0.78, rantMood))
            cam.contrast = CGFloat(lerp(0.06, 0.16, rantMood))
        }
    }
}

func savePNG(_ bytes: UnsafePointer<UInt8>, width: Int, height: Int, path: String) {
    let cs = CGColorSpaceCreateDeviceRGB()
    let bi = CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue
    guard let ctx = CGContext(data: UnsafeMutableRawPointer(mutating: bytes), width: width, height: height, bitsPerComponent: 8, bytesPerRow: width*4, space: cs, bitmapInfo: bi),
          let img = ctx.makeImage(),
          let dst = CGImageDestinationCreateWithURL(URL(fileURLWithPath: path) as CFURL, UTType.png.identifier as CFString, 1, nil)
    else { return }
    CGImageDestinationAddImage(dst, img, nil); CGImageDestinationFinalize(dst)
}

@main
struct TalanginDuluYaApp {
    static func main() {
        let args = CommandLine.arguments
        var epRoot = "", mode = "stream", variant = "raw", outDir = ""
        var width = 720
        var i = 1
        while i < args.count {
            switch args[i] {
            case "--ep-root": if i+1 < args.count { epRoot = args[i+1]; i += 1 }
            case "--mode":    if i+1 < args.count { mode = args[i+1]; i += 1 }
            case "--variant": if i+1 < args.count { variant = args[i+1]; i += 1 }
            case "--width":   if i+1 < args.count { width = Int(args[i+1]) ?? 720; i += 1 }
            case "--out-dir": if i+1 < args.count { outDir = args[i+1]; i += 1 }
            default: break
            }
            i += 1
        }
        let W = max(180, min(1080, (width / 18) * 18)), H = W * 16 / 9
        let timeline = F03Timeline.load(path: "\(epRoot)/Audio/timeline_f03_e01.json")
        let lipSync = F03LipSync.load(csvPath: "\(epRoot)/Audio/F03_E01_lipsync_30fps.csv")
        let director = F03Director(timeline: timeline, lipSync: lipSync, isBleep: variant == "bleep")

        guard let dev = MTLCreateSystemDefaultDevice(), let queue = dev.makeCommandQueue() else { exit(3) }
        let scene = SCNScene()
        let world = JakartaCafeWorldF03(); world.bind(to: scene)
        let dika = CafeCharacterRig(isDika: true); let rafi = CafeCharacterRig(isDika: false)
        scene.rootNode.addChildNode(dika.rootNode); scene.rootNode.addChildNode(rafi.rootNode)
        let camNode = SCNNode(); camNode.camera = SCNCamera(); scene.rootNode.addChildNode(camNode)

        let renderer = SCNRenderer(device: dev, options: nil)
        renderer.scene = scene; renderer.pointOfView = camNode; renderer.autoenablesDefaultLighting = false; renderer.isJitteringEnabled = false

        let cDesc = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: W, height: H, mipmapped: false)
        cDesc.usage = [.renderTarget, .shaderRead]; cDesc.storageMode = .shared
        let colorTex = dev.makeTexture(descriptor: cDesc)!
        let dDesc = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .depth32Float, width: W, height: H, mipmapped: false)
        dDesc.usage = [.renderTarget]; dDesc.storageMode = .private
        let depthTex = dev.makeTexture(descriptor: dDesc)!

        var bgra = [UInt8](repeating: 0, count: W*H*4)
        let region = MTLRegionMake2D(0, 0, W, H), viewport = CGRect(x: 0, y: 0, width: W, height: H)

        func renderFrame(_ f: Int) {
            autoreleasepool {
                let t = Double(f) / Double(timeline.fps)
                var ov = F03OverlayState()
                SCNTransaction.begin(); SCNTransaction.animationDuration = 0; SCNTransaction.disableActions = true
                director.update(time: t, frame: f, scene: scene, world: world, dika: dika, rafi: rafi, camNode: camNode, ov: &ov)
                SCNTransaction.commit(); SCNTransaction.flush()
                renderer.update(atTime: t)
                let rpd = MTLRenderPassDescriptor()
                rpd.colorAttachments[0].texture = colorTex; rpd.colorAttachments[0].loadAction = .clear; rpd.colorAttachments[0].storeAction = .store
                rpd.colorAttachments[0].clearColor = MTLClearColor(red: 0.14, green: 0.16, blue: 0.20, alpha: 1)
                rpd.depthAttachment.texture = depthTex; rpd.depthAttachment.loadAction = .clear; rpd.depthAttachment.storeAction = .dontCare; rpd.depthAttachment.clearDepth = 1.0
                guard let cb = queue.makeCommandBuffer() else { return }
                renderer.render(withViewport: viewport, commandBuffer: cb, passDescriptor: rpd)
                cb.commit(); cb.waitUntilCompleted()
                bgra.withUnsafeMutableBytes { if let base = $0.baseAddress { colorTex.getBytes(base, bytesPerRow: W*4, from: region, mipmapLevel: 0) } }
                F03OverlayCompositor.composite(into: &bgra, width: W, height: H, state: ov)
            }
        }

        let t0 = CFAbsoluteTimeGetCurrent()
        if mode == "keyframes" {
            let b = timeline.beats
            let kfs: [(String, Double)] = [
                ("01_BagHook", 0.35), ("02_DikaVO", 1.8), ("03_RafiConvo", b.b02_start + 1.5),
                ("04_DikaPolite", b.b02_end - 0.8), ("05_Sneaker", b.items_t + 0.5),
                ("06_RantBangsat", b.bangsat_t + 0.8), ("07_SlipAngry", b.b04_start + 0.4),
                ("08_FakeSweet", b.slip_snap + 1.0), ("09_DeadInside", b.clink_t + 0.6),
                ("10_ReHookPaylater", b.b06_end - 0.35),
            ]
            try? FileManager.default.createDirectory(atPath: outDir, withIntermediateDirectories: true)
            for (name, kt) in kfs {
                renderFrame(max(0, min(timeline.total_frames - 1, Int((kt * Double(timeline.fps)).rounded()))))
                bgra.withUnsafeBufferPointer { savePNG($0.baseAddress!, width: W, height: H, path: "\(outDir)/KF_\(name).png") }
            }
            fputs(String(format: "KF_DONE count=%d elapsed=%.2fs peak=%.1f MiB\n", kfs.count, CFAbsoluteTimeGetCurrent() - t0, MemoryTelemetryF03.peakRSSMiB()), stderr)
            return
        }

        for f in 0..<timeline.total_frames {
            renderFrame(f)
            let w = bgra.withUnsafeBytes { fwrite($0.baseAddress!, 1, $0.count, stdout) }
            if w != bgra.count { exit(6) }
            if f == 0 || f % 200 == 0 || f == timeline.total_frames - 1 {
                fputs(String(format: "TEL frame=%d/%d rss=%.1f peak=%.1f\n", f, timeline.total_frames, MemoryTelemetryF03.currentRSSMiB(), MemoryTelemetryF03.peakRSSMiB()), stderr)
            }
        }
        fflush(stdout)
        fputs(String(format: "STREAM_DONE frames=%d elapsed=%.2fs peak=%.1f MiB\n", timeline.total_frames, CFAbsoluteTimeGetCurrent() - t0, MemoryTelemetryF03.peakRSSMiB()), stderr)
    }
}
