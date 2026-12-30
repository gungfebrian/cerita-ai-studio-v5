import Foundation
import CoreGraphics
import CoreText
import AppKit
import ImageIO

// MARK: - 2D Anime/Chibi Faces, Stylized Prop Textures & TikTok Comic FX Compositor

final class V2TextureAndFXBank {
    private let cs = CGColorSpaceCreateDeviceRGB()

    // Static baked prop textures (baked ONCE at init -> zero leak!)
    let boardRules: CGImage
    let boardBus: CGImage
    let copperPlate: CGImage
    let orangePatch: CGImage
    let envelopeFront: CGImage
    let photoSari: CGImage
    let envMorning: CGImage
    let outroAvatar: CGImage?

    // Fixed finite expression cache (2 characters * 8 expressions * 4 mouth * 2 blink = <=128 tiny cached CGImages)
    private struct FaceKey: Hashable {
        let isSari: Bool
        let expr: FaceExpression
        let mouthStep: Int
        let blink: Bool
    }
    private var faceCache: [FaceKey: CGImage] = [:]

    // Dynamic dirty-flag caches for stopwatch & phone
    private var lastWatchKey = ""
    private var cachedWatchImg: CGImage?
    private var lastPhoneKey = ""
    private var cachedPhoneImg: CGImage?

    // Reusable single full-frame CGContext overlay buffer? NO! Keep it ultra-lean & zero-leak:
    // Allocate ONE reusable BGRA overlay buffer once per (W, H) and draw cleanly in place!
    private var ovW: Int = 0
    private var ovH: Int = 0
    private var ovBytes: [UInt8] = []

    init(visualDir: String) {
        self.boardRules = V2TextureAndFXBank.makeSignboard(
            bg: (0.97, 0.94, 0.85), border: (0.14, 0.42, 0.44),
            top: "AIR 20 LITER =", bottom: "1 INGATAN", accentRed: true
        )
        self.boardBus = V2TextureAndFXBank.makeSignboard(
            bg: (0.96, 0.92, 0.82), border: (0.64, 0.25, 0.14),
            top: "BUS TERAKHIR 17.00", bottom: "20 L / KURSI", accentRed: false
        )
        self.copperPlate = V2TextureAndFXBank.makeCopperPlate()
        self.orangePatch = V2TextureAndFXBank.makeOrangePatch()
        self.envelopeFront = V2TextureAndFXBank.makeEnvelope()
        self.photoSari = V2TextureAndFXBank.makePhotoCard(path: "\(visualDir)/Foto-Sari-Amplop.png")
        self.envMorning = V2TextureAndFXBank.makeWarmCoastalEnv()
        self.outroAvatar = V2TextureAndFXBank.loadCGImage(path: "\(visualDir)/Loket-3D.png")
    }

    // MARK: - Helpers

    private static func makeCtx(_ w: Int, _ h: Int) -> CGContext {
        let cs = CGColorSpaceCreateDeviceRGB()
        let ctx = CGContext(
            data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4,
            space: cs,
            bitmapInfo: CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue
        )!
        ctx.interpolationQuality = .high
        ctx.setShouldAntialias(true)
        ctx.setAllowsAntialiasing(true)
        return ctx
    }

    private static func rgba(_ r: Double, _ g: Double, _ b: Double, _ a: Double = 1.0) -> CGColor {
        CGColor(colorSpace: CGColorSpaceCreateDeviceRGB(), components: [CGFloat(r), CGFloat(g), CGFloat(b), CGFloat(a)])!
    }

    private static func loadCGImage(path: String) -> CGImage? {
        guard let src = CGImageSourceCreateWithURL(URL(fileURLWithPath: path) as CFURL, nil) else { return nil }
        return CGImageSourceCreateImageAtIndex(src, 0, nil)
    }

    private static func drawCenteredText(
        _ text: String, in ctx: CGContext, cx: CGFloat, cy: CGFloat,
        fontName: String, size: CGFloat, fill: CGColor,
        strokeColor: CGColor? = nil, strokeWidth: CGFloat = 0
    ) {
        let font = CTFontCreateWithName(fontName as CFString, size, nil)
        let attrs: [NSAttributedString.Key: Any] = [
            NSAttributedString.Key(kCTFontAttributeName as String): font,
            NSAttributedString.Key(kCTForegroundColorAttributeName as String): fill
        ]
        let attrStr = NSAttributedString(string: text, attributes: attrs)
        let line = CTLineCreateWithAttributedString(attrStr)
        let bounds = CTLineGetBoundsWithOptions(line, .useGlyphPathBounds)
        let x = cx - bounds.midX
        let y = cy - bounds.midY

        ctx.saveGState()
        ctx.textMatrix = .identity
        if let sc = strokeColor, strokeWidth > 0 {
            let sAttrs: [NSAttributedString.Key: Any] = [
                NSAttributedString.Key(kCTFontAttributeName as String): font,
                NSAttributedString.Key(kCTStrokeColorAttributeName as String): sc,
                NSAttributedString.Key(kCTStrokeWidthAttributeName as String): NSNumber(value: Double(strokeWidth))
            ]
            let sLine = CTLineCreateWithAttributedString(NSAttributedString(string: text, attributes: sAttrs))
            ctx.textPosition = CGPoint(x: x, y: y)
            CTLineDraw(sLine, ctx)
        }
        ctx.textPosition = CGPoint(x: x, y: y)
        CTLineDraw(line, ctx)
        ctx.restoreGState()
    }

    // MARK: - 1. 2D Anime / Chibi Expressive Face Textures (Mapped onto Front of 3D Vinyl Block Head!)

    func faceTexture(isSari: Bool, expr: FaceExpression, mouthOpen: Double, blink: Bool) -> CGImage {
        let mStep: Int
        if mouthOpen < 0.08 { mStep = 0 }
        else if mouthOpen < 0.35 { mStep = 1 }
        else if mouthOpen < 0.68 { mStep = 2 }
        else { mStep = 3 }

        let key = FaceKey(isSari: isSari, expr: expr, mouthStep: mStep, blink: blink)
        if let cached = faceCache[key] { return cached }

        let img: CGImage = autoreleasepool {
            let W = 512, H = 512
            let ctx = V2TextureAndFXBank.makeCtx(W, H)
            ctx.clear(CGRect(x: 0, y: 0, width: W, height: H))

            let ink = V2TextureAndFXBank.rgba(0.11, 0.07, 0.09, 1.0)
            let white = V2TextureAndFXBank.rgba(1.0, 0.99, 0.98, 1.0)
            let irisBrown = V2TextureAndFXBank.rgba(0.24, 0.12, 0.08, 1.0)
            let blushPink = V2TextureAndFXBank.rgba(0.96, 0.56, 0.60, expr == .shockedOO ? 0.55 : 0.78)
            let mouthDark = V2TextureAndFXBank.rgba(0.32, 0.11, 0.12, 1.0)
            let tonguePink = V2TextureAndFXBank.rgba(0.92, 0.45, 0.48, 1.0)
            let tearBlue = V2TextureAndFXBank.rgba(0.62, 0.88, 1.0, 0.88)

            // Cute soft pink oval cheek blushes (signature @yan_animation3 warmth!)
            ctx.setFillColor(blushPink)
            ctx.fillEllipse(in: CGRect(x: 78, y: 174, width: 76, height: 42))
            ctx.fillEllipse(in: CGRect(x: 358, y: 174, width: 76, height: 42))

            // Bima's signature cute tiny dark mole near his left eyebrow (viewer's right!)
            if !isSari {
                ctx.setFillColor(ink)
                ctx.fillEllipse(in: CGRect(x: 368, y: 364, width: 15, height: 15))
            }

            // EYES (y centered around 272)
            let eyeCenters: [CGPoint] = [CGPoint(x: 168, y: 274), CGPoint(x: 344, y: 274)]
            ctx.setLineCap(.round)
            ctx.setLineJoin(.round)

            if blink {
                ctx.setStrokeColor(ink)
                ctx.setLineWidth(11)
                for c in eyeCenters {
                    let p = CGMutablePath()
                    p.move(to: CGPoint(x: c.x - 32, y: c.y))
                    p.addQuadCurve(to: CGPoint(x: c.x + 32, y: c.y), control: CGPoint(x: c.x, y: c.y - 18))
                    ctx.addPath(p); ctx.strokePath()
                }
            } else {
                switch expr {
                case .smugProud:
                    // Joyful proud ^ ^ curved eyes!
                    ctx.setStrokeColor(ink)
                    ctx.setLineWidth(12)
                    for c in eyeCenters {
                        let p = CGMutablePath()
                        p.move(to: CGPoint(x: c.x - 34, y: c.y - 10))
                        p.addQuadCurve(to: CGPoint(x: c.x + 34, y: c.y - 10), control: CGPoint(x: c.x, y: c.y + 30))
                        ctx.addPath(p); ctx.strokePath()
                    }
                case .shockedOO:
                    // Iconic @yan_animation3 GIANT white shock circles with tiny pinpoint pupils!
                    for c in eyeCenters {
                        let r: CGFloat = 46
                        ctx.setFillColor(white)
                        ctx.fillEllipse(in: CGRect(x: c.x - r, y: c.y - r, width: r * 2, height: r * 2))
                        ctx.setStrokeColor(ink); ctx.setLineWidth(9)
                        ctx.strokeEllipse(in: CGRect(x: c.x - r, y: c.y - r, width: r * 2, height: r * 2))
                        // Tiny pinpoint pupil
                        ctx.setFillColor(ink)
                        ctx.fillEllipse(in: CGRect(x: c.x - 10, y: c.y - 10, width: 20, height: 20))
                    }
                case .heartbroken:
                    // Glossy watery shimmering anime sad eyes!
                    for (idx, c) in eyeCenters.enumerated() {
                        let rx: CGFloat = 34, ry: CGFloat = 40
                        ctx.setFillColor(irisBrown)
                        ctx.fillEllipse(in: CGRect(x: c.x - rx, y: c.y - ry, width: rx * 2, height: ry * 2))
                        ctx.setStrokeColor(ink); ctx.setLineWidth(7)
                        ctx.strokeEllipse(in: CGRect(x: c.x - rx, y: c.y - ry, width: rx * 2, height: ry * 2))
                        // Shimmering tear pool at bottom of eyes
                        ctx.setFillColor(tearBlue)
                        ctx.fillEllipse(in: CGRect(x: c.x - 24, y: c.y - 32, width: 48, height: 20))
                        // Big sparkling catchlights
                        ctx.setFillColor(white)
                        ctx.fillEllipse(in: CGRect(x: c.x - 16, y: c.y + 8, width: 22, height: 22))
                        ctx.fillEllipse(in: CGRect(x: c.x + 8, y: c.y - 14, width: 12, height: 12))
                        // Tiny glistening teardrop at outer corner
                        let tx = (idx == 0) ? c.x - 32 : c.x + 20
                        ctx.setFillColor(tearBlue)
                        ctx.fillEllipse(in: CGRect(x: tx, y: c.y - 46, width: 16, height: 22))
                    }
                case .confused, .deadpan:
                    // Clean slightly smaller puzzled glossy eyes
                    for c in eyeCenters {
                        let rx: CGFloat = 28, ry: CGFloat = 34
                        ctx.setFillColor(irisBrown)
                        ctx.fillEllipse(in: CGRect(x: c.x - rx, y: c.y - ry, width: rx * 2, height: ry * 2))
                        ctx.setStrokeColor(ink); ctx.setLineWidth(6)
                        ctx.strokeEllipse(in: CGRect(x: c.x - rx, y: c.y - ry, width: rx * 2, height: ry * 2))
                        ctx.setFillColor(white)
                        ctx.fillEllipse(in: CGRect(x: c.x - 12, y: c.y + 7, width: 17, height: 17))
                        ctx.fillEllipse(in: CGRect(x: c.x + 6, y: c.y - 11, width: 9, height: 9))
                    }
                case .happyTease, .warmSoft, .hopeful:
                    // Bright charming big Pixar/chibi glossy brown eyes with twin sparkles + Sari lash flick
                    for (idx, c) in eyeCenters.enumerated() {
                        let rx: CGFloat = isSari ? 35 : 31
                        let ry: CGFloat = isSari ? 41 : 37
                        ctx.setFillColor(irisBrown)
                        ctx.fillEllipse(in: CGRect(x: c.x - rx, y: c.y - ry, width: rx * 2, height: ry * 2))
                        ctx.setStrokeColor(ink); ctx.setLineWidth(7)
                        ctx.strokeEllipse(in: CGRect(x: c.x - rx, y: c.y - ry, width: rx * 2, height: ry * 2))
                        // Big gleaming top-left + bottom-right catchlights
                        ctx.setFillColor(white)
                        ctx.fillEllipse(in: CGRect(x: c.x - 16, y: c.y + 8, width: 22, height: 22))
                        ctx.fillEllipse(in: CGRect(x: c.x + 8, y: c.y - 16, width: 11, height: 11))
                        if isSari {
                            // Subtle cute outer lash flick
                            ctx.setStrokeColor(ink); ctx.setLineWidth(8)
                            let dir: CGFloat = (idx == 0) ? -1 : 1
                            ctx.move(to: CGPoint(x: c.x + dir * (rx - 4), y: c.y + 18))
                            ctx.addLine(to: CGPoint(x: c.x + dir * (rx + 14), y: c.y + 28))
                            ctx.strokePath()
                        }
                    }
                }
            }

            // EYEBROWS (expressive tilt per emotion!)
            ctx.setStrokeColor(ink)
            ctx.setLineWidth(isSari ? 9.5 : 12.0)
            let browY: CGFloat = (expr == .shockedOO || expr == .hopeful) ? 354 : 344
            for (idx, c) in eyeCenters.enumerated() {
                let s: CGFloat = (idx == 0) ? -1 : 1 // -1 left, +1 right
                var dyIn: CGFloat = 0, dyOut: CGFloat = 0
                switch expr {
                case .happyTease:   dyIn = (idx == 0) ? -4 : 6; dyOut = (idx == 0) ? 10 : -2
                case .smugProud:    dyIn = 4; dyOut = 8
                case .warmSoft:     dyIn = 6; dyOut = -2
                case .hopeful:      dyIn = 10; dyOut = 2
                case .confused:     dyIn = (idx == 0) ? 14 : -4; dyOut = (idx == 0) ? -6 : 12
                case .deadpan:      dyIn = 0; dyOut = 0
                case .shockedOO:    dyIn = 16; dyOut = 10
                case .heartbroken:  dyIn = 20; dyOut = -10
                }
                let p = CGMutablePath()
                p.move(to: CGPoint(x: c.x - s * 28, y: browY + dyIn))
                p.addQuadCurve(to: CGPoint(x: c.x + s * 32, y: browY + dyOut),
                               control: CGPoint(x: c.x, y: browY + (dyIn + dyOut) * 0.5 + 8))
                ctx.addPath(p); ctx.strokePath()
            }

            // MOUTH (driven by BOTH expression AND real 30fps audio mouthStep!)
            let mc = CGPoint(x: 256, y: 156)
            if expr == .shockedOO {
                // Wide shocked O mouth with pink tongue
                let mw: CGFloat = 46 + CGFloat(mStep) * 6
                let mh: CGFloat = 58 + CGFloat(mStep) * 6
                ctx.setFillColor(mouthDark)
                ctx.fillEllipse(in: CGRect(x: mc.x - mw * 0.5, y: mc.y - mh * 0.5, width: mw, height: mh))
                ctx.setFillColor(tonguePink)
                ctx.fillEllipse(in: CGRect(x: mc.x - mw * 0.30, y: mc.y - mh * 0.42, width: mw * 0.60, height: mh * 0.36))
                ctx.setStrokeColor(ink); ctx.setLineWidth(7)
                ctx.strokeEllipse(in: CGRect(x: mc.x - mw * 0.5, y: mc.y - mh * 0.5, width: mw, height: mh))
            } else if mStep == 0 {
                // Closed expressive mouth curve
                ctx.setStrokeColor(ink); ctx.setLineWidth(9)
                let p = CGMutablePath()
                switch expr {
                case .happyTease, .smugProud, .hopeful:
                    p.move(to: CGPoint(x: mc.x - 40, y: mc.y + 8))
                    p.addQuadCurve(to: CGPoint(x: mc.x + 42, y: mc.y + 12), control: CGPoint(x: mc.x, y: mc.y - 26))
                case .warmSoft:
                    p.move(to: CGPoint(x: mc.x - 32, y: mc.y + 4))
                    p.addQuadCurve(to: CGPoint(x: mc.x + 32, y: mc.y + 4), control: CGPoint(x: mc.x, y: mc.y - 16))
                case .confused, .deadpan:
                    p.move(to: CGPoint(x: mc.x - 26, y: mc.y - 2))
                    p.addQuadCurve(to: CGPoint(x: mc.x + 26, y: mc.y - 2), control: CGPoint(x: mc.x, y: mc.y + 10))
                case .heartbroken:
                    p.move(to: CGPoint(x: mc.x - 30, y: mc.y - 10))
                    p.addQuadCurve(to: CGPoint(x: mc.x + 30, y: mc.y - 10), control: CGPoint(x: mc.x, y: mc.y + 18))
                case .shockedOO:
                    break
                }
                ctx.addPath(p); ctx.strokePath()
            } else {
                // Lively open talking mouth (scales cleanly across mStep 1, 2, 3!)
                let isHappy = (expr == .happyTease || expr == .smugProud || expr == .hopeful || expr == .warmSoft)
                let mw: CGFloat = isHappy ? (54 + CGFloat(mStep) * 10) : (38 + CGFloat(mStep) * 9)
                let mh: CGFloat = 20 + CGFloat(mStep) * 14
                if isHappy {
                    // Cute anime D-shaped open happy talking mouth!
                    let path = CGMutablePath()
                    path.move(to: CGPoint(x: mc.x - mw * 0.5, y: mc.y + mh * 0.35))
                    path.addLine(to: CGPoint(x: mc.x + mw * 0.5, y: mc.y + mh * 0.35))
                    path.addQuadCurve(to: CGPoint(x: mc.x - mw * 0.5, y: mc.y + mh * 0.35),
                                      control: CGPoint(x: mc.x, y: mc.y - mh * 1.1))
                    path.closeSubpath()
                    ctx.saveGState()
                    ctx.addPath(path); ctx.clip()
                    ctx.setFillColor(mouthDark); ctx.fill(CGRect(x: 0, y: 0, width: W, height: H))
                    ctx.setFillColor(tonguePink)
                    ctx.fillEllipse(in: CGRect(x: mc.x - mw * 0.34, y: mc.y - mh * 0.68, width: mw * 0.68, height: mh * 0.58))
                    ctx.setFillColor(white)
                    ctx.fill(CGRect(x: mc.x - mw * 0.5, y: mc.y + mh * 0.20, width: mw, height: 12))
                    ctx.restoreGState()
                    ctx.setStrokeColor(ink); ctx.setLineWidth(7)
                    ctx.addPath(path); ctx.strokePath()
                } else {
                    // Rounded oval serious/confused talking mouth
                    let r = CGRect(x: mc.x - mw * 0.5, y: mc.y - mh * 0.5, width: mw, height: mh)
                    ctx.setFillColor(mouthDark); ctx.fillEllipse(in: r)
                    ctx.setFillColor(tonguePink)
                    ctx.fillEllipse(in: CGRect(x: mc.x - mw * 0.28, y: mc.y - mh * 0.44, width: mw * 0.56, height: mh * 0.36))
                    ctx.setStrokeColor(ink); ctx.setLineWidth(7); ctx.strokeEllipse(in: r)
                }
            }

            return ctx.makeImage()!
        }

        faceCache[key] = img
        return img
    }

    // MARK: - 2. Static Prop & Environment Textures

    private static func makeSignboard(bg: (Double, Double, Double), border: (Double, Double, Double), top: String, bottom: String, accentRed: Bool) -> CGImage {
        let ctx = makeCtx(512, 256)
        ctx.setFillColor(rgba(bg.0, bg.1, bg.2, 1.0))
        ctx.fill(CGRect(x: 0, y: 0, width: 512, height: 256))
        ctx.setStrokeColor(rgba(border.0, border.1, border.2, 1.0))
        ctx.setLineWidth(18)
        ctx.stroke(CGRect(x: 10, y: 10, width: 492, height: 236))

        drawCenteredText(top, in: ctx, cx: 256, cy: 168, fontName: "HelveticaNeue-CondensedBlack", size: 42,
                         fill: rgba(0.11, 0.14, 0.16, 1.0))
        drawCenteredText(bottom, in: ctx, cx: 256, cy: 84, fontName: "HelveticaNeue-CondensedBlack", size: 54,
                         fill: accentRed ? rgba(0.84, 0.18, 0.16, 1.0) : rgba(0.10, 0.36, 0.40, 1.0))
        return ctx.makeImage()!
    }

    private static func makeCopperPlate() -> CGImage {
        let ctx = makeCtx(512, 320)
        ctx.setFillColor(rgba(0.72, 0.42, 0.25, 1.0))
        ctx.fill(CGRect(x: 0, y: 0, width: 512, height: 320))
        // Verdigris patina corners
        ctx.setFillColor(rgba(0.24, 0.56, 0.50, 0.45))
        ctx.fillEllipse(in: CGRect(x: -50, y: -40, width: 220, height: 160))
        ctx.fillEllipse(in: CGRect(x: 340, y: 200, width: 220, height: 160))
        // Polished warm palm target ring in center
        ctx.setStrokeColor(rgba(0.95, 0.72, 0.48, 0.75))
        ctx.setLineWidth(10)
        ctx.strokeEllipse(in: CGRect(x: 166, y: 70, width: 180, height: 180))
        ctx.setStrokeColor(rgba(0.22, 0.13, 0.08, 0.9))
        ctx.setLineWidth(14)
        ctx.stroke(CGRect(x: 8, y: 8, width: 496, height: 304))
        return ctx.makeImage()!
    }

    private static func makeOrangePatch() -> CGImage {
        let ctx = makeCtx(256, 256)
        ctx.setFillColor(rgba(0.90, 0.42, 0.14, 1.0))
        ctx.fill(CGRect(x: 0, y: 0, width: 256, height: 256))
        ctx.setStrokeColor(rgba(0.98, 0.93, 0.80, 0.95))
        ctx.setLineWidth(10)
        ctx.setLineDash(phase: 0, lengths: [22, 16])
        ctx.stroke(CGRect(x: 18, y: 18, width: 220, height: 220))
        return ctx.makeImage()!
    }

    private static func makeEnvelope() -> CGImage {
        let ctx = makeCtx(512, 320)
        ctx.setFillColor(rgba(0.94, 0.86, 0.68, 1.0))
        ctx.fill(CGRect(x: 0, y: 0, width: 512, height: 320))
        ctx.setStrokeColor(rgba(0.45, 0.34, 0.22, 0.85))
        ctx.setLineWidth(8)
        ctx.stroke(CGRect(x: 8, y: 8, width: 496, height: 304))
        ctx.move(to: CGPoint(x: 16, y: 308)); ctx.addLine(to: CGPoint(x: 256, y: 180)); ctx.addLine(to: CGPoint(x: 496, y: 308))
        ctx.strokePath()
        drawCenteredText("BUKA HABIS ISI AIR", in: ctx, cx: 256, cy: 108, fontName: "HelveticaNeue-Bold", size: 36,
                         fill: rgba(0.18, 0.14, 0.12, 1.0))
        return ctx.makeImage()!
    }

    private static func makePhotoCard(path: String) -> CGImage {
        let ctx = makeCtx(512, 512)
        ctx.setFillColor(rgba(0.98, 0.97, 0.94, 1.0))
        ctx.fill(CGRect(x: 0, y: 0, width: 512, height: 512))
        if let photo = loadCGImage(path: path) {
            ctx.draw(photo, in: CGRect(x: 34, y: 92, width: 444, height: 386))
        } else {
            ctx.setFillColor(rgba(0.32, 0.64, 0.68, 1.0))
            ctx.fill(CGRect(x: 34, y: 92, width: 444, height: 386))
        }
        drawCenteredText("SARI ♥", in: ctx, cx: 256, cy: 46, fontName: "HelveticaNeue-Bold", size: 34,
                         fill: rgba(0.18, 0.16, 0.18, 0.85))
        return ctx.makeImage()!
    }

    private static func makeWarmCoastalEnv() -> CGImage {
        let W = 512, H = 256
        let ctx = makeCtx(W, H)
        let grad = CGGradient(
            colorsSpace: CGColorSpaceCreateDeviceRGB(),
            colors: [
                rgba(0.34, 0.72, 0.94, 1.0), // crisp bright tropical sky zenith
                rgba(0.76, 0.91, 0.98, 1.0), // bright sunlit coastal horizon
                rgba(0.99, 0.96, 0.89, 1.0), // warm luminous white salt-flat bounce!
                rgba(0.92, 0.89, 0.84, 1.0)  // soft cream ground bounce
            ] as CFArray,
            locations: [0.0, 0.48, 0.54, 1.0]
        )!
        ctx.drawLinearGradient(grad, start: CGPoint(x: 0, y: CGFloat(H)), end: CGPoint(x: 0, y: 0), options: [])
        // Glowing sun disc
        ctx.setFillColor(rgba(1.0, 0.97, 0.84, 0.95))
        ctx.fillEllipse(in: CGRect(x: 330, y: 150, width: 76, height: 76))
        return ctx.makeImage()!
    }

    // MARK: - 3. Dynamic Dirty-Cached Prop Textures (Stopwatch & Phone)

    func stopwatchImage(seconds: Double, running: Bool, alarmRed: Bool) -> CGImage {
        let q = Int((max(0.0, seconds) * 10.0).rounded())
        let key = "\(q)|\(running)|\(alarmRed)"
        if key == lastWatchKey, let img = cachedWatchImg { return img }
        let img: CGImage = autoreleasepool {
            let W = 512, H = 512
            let ctx = V2TextureAndFXBank.makeCtx(W, H)
            ctx.setFillColor(V2TextureAndFXBank.rgba(alarmRed ? 1.0 : 0.97, alarmRed ? 0.88 : 0.97, alarmRed ? 0.88 : 0.95, 1.0))
            ctx.fill(CGRect(x: 0, y: 0, width: W, height: H))

            let cx: CGFloat = 256, cy: CGFloat = 256
            // Bold outer ring & 12 chunky ticks
            ctx.setStrokeColor(V2TextureAndFXBank.rgba(0.14, 0.14, 0.16, 1.0))
            ctx.setLineWidth(14)
            ctx.strokeEllipse(in: CGRect(x: 24, y: 24, width: 464, height: 464))
            for k in 0..<12 {
                let a = CGFloat(k) * CGFloat.pi / 6.0
                ctx.setLineWidth(k % 3 == 0 ? 12 : 6)
                ctx.move(to: CGPoint(x: cx + sin(a) * 185, y: cy + cos(a) * 185))
                ctx.addLine(to: CGPoint(x: cx + sin(a) * 218, y: cy + cos(a) * 218))
                ctx.strokePath()
            }
            // Sweeping red needle
            let secA = CGFloat((Double(q) * 0.1 / 60.0) * 2.0 * Double.pi)
            ctx.setStrokeColor(V2TextureAndFXBank.rgba(0.92, 0.20, 0.18, 1.0))
            ctx.setLineWidth(11); ctx.setLineCap(.round)
            ctx.move(to: CGPoint(x: cx - sin(secA) * 40, y: cy - cos(secA) * 40))
            ctx.addLine(to: CGPoint(x: cx + sin(secA) * 175, y: cy + cos(secA) * 175))
            ctx.strokePath()

            // Crisp bold LCD panel in center
            let lcd = CGRect(x: 84, y: 196, width: 344, height: 120)
            let p = CGPath(roundedRect: lcd, cornerWidth: 20, cornerHeight: 20, transform: nil)
            ctx.setFillColor(V2TextureAndFXBank.rgba(alarmRed ? 0.92 : 0.12, alarmRed ? 0.18 : 0.18, alarmRed ? 0.20 : 0.22, 1.0))
            ctx.addPath(p); ctx.fillPath()

            let whole = q / 10
            let mmss = String(format: "%02d:%02d", whole / 60, whole % 60)
            V2TextureAndFXBank.drawCenteredText(
                mmss, in: ctx, cx: 256, cy: 256,
                fontName: "Menlo-Bold", size: 84,
                fill: V2TextureAndFXBank.rgba(1.0, alarmRed ? 0.98 : 0.95, alarmRed ? 0.95 : 0.45, 1.0)
            )
            return ctx.makeImage()!
        }
        lastWatchKey = key
        cachedWatchImg = img
        return img
    }

    func phoneImage(playing: Bool, energy: Double, time: Double) -> CGImage {
        let bucket = playing ? Int((time * 15.0).rounded()) : 0
        let eBucket = Int((clamp01(energy) * 20.0).rounded())
        let key = "\(playing)|\(bucket)|\(eBucket)"
        if key == lastPhoneKey, let img = cachedPhoneImg { return img }
        let img: CGImage = autoreleasepool {
            let W = 384, H = 768
            let ctx = V2TextureAndFXBank.makeCtx(W, H)
            ctx.setFillColor(V2TextureAndFXBank.rgba(0.08, 0.10, 0.14, 1.0))
            ctx.fill(CGRect(x: 0, y: 0, width: W, height: H))

            // Header pill
            let hdr = CGPath(roundedRect: CGRect(x: 28, y: 580, width: 328, height: 110), cornerWidth: 24, cornerHeight: 24, transform: nil)
            ctx.setFillColor(V2TextureAndFXBank.rgba(0.16, 0.20, 0.27, 1.0))
            ctx.addPath(hdr); ctx.fillPath()

            V2TextureAndFXBank.drawCenteredText("PESAN SUARA", in: ctx, cx: 192, cy: 650, fontName: "HelveticaNeue-Bold", size: 30,
                                                fill: V2TextureAndFXBank.rgba(1.0, 0.85, 0.35, 1.0))
            V2TextureAndFXBank.drawCenteredText("BIMA • TADI PAGI", in: ctx, cx: 192, cy: 608, fontName: "HelveticaNeue-Medium", size: 22,
                                                fill: V2TextureAndFXBank.rgba(0.84, 0.88, 0.94, 1.0))

            // 18 big glowing audio-reactive waveform bars!
            let bars = 18
            let bw: CGFloat = 12, gap: CGFloat = 6
            let totalW = CGFloat(bars) * (bw + gap) - gap
            let x0 = (CGFloat(W) - totalW) * 0.5
            for i in 0..<bars {
                let u = Double(i) / Double(bars - 1)
                let wave = 0.25 + 0.75 * abs(sin(u * 5.2 + time * 9.5))
                let level = playing ? (0.18 + (0.35 + 0.65 * clamp01(energy)) * wave) : 0.14
                let bh = CGFloat(level * 220.0)
                let rect = CGRect(x: x0 + CGFloat(i) * (bw + gap), y: 380 - bh * 0.5, width: bw, height: bh)
                let col = (i < 12) ? V2TextureAndFXBank.rgba(1.0, 0.42, 0.38, 1.0) : V2TextureAndFXBank.rgba(0.38, 0.46, 0.56, 1.0)
                ctx.setFillColor(col)
                ctx.addPath(CGPath(roundedRect: rect, cornerWidth: 6, cornerHeight: 6, transform: nil))
                ctx.fillPath()
            }

            // Big coral play circle
            ctx.setFillColor(V2TextureAndFXBank.rgba(0.95, 0.32, 0.30, 1.0))
            ctx.fillEllipse(in: CGRect(x: 136, y: 120, width: 112, height: 112))
            ctx.setFillColor(V2TextureAndFXBank.rgba(1, 1, 1, 1))
            if playing {
                ctx.fill(CGRect(x: 170, y: 152, width: 15, height: 48))
                ctx.fill(CGRect(x: 199, y: 152, width: 15, height: 48))
            } else {
                let tri = CGMutablePath()
                tri.move(to: CGPoint(x: 176, y: 148)); tri.addLine(to: CGPoint(x: 220, y: 176)); tri.addLine(to: CGPoint(x: 176, y: 204)); tri.closeSubpath()
                ctx.addPath(tri); ctx.fillPath()
            }
            return ctx.makeImage()!
        }
        lastPhoneKey = key
        cachedPhoneImg = img
        return img
    }

    // MARK: - 4. Full-Craft 2D Comic FX, Manga Speed Lines, Timer HUD, Kinetic TikTok Subtitles & Outro Emblem

    func compositeOverlay(into bgra: inout [UInt8], width W: Int, height H: Int, state: OverlayState) {
        let hasAnything = state.captionText != nil || state.speedLinesAlpha > 0.01 || state.whiteFlashAlpha > 0.01
            || state.timerSeconds != nil || !state.sprites.isEmpty || state.outroAlpha > 0.01
        if !hasAnything { return }

        // Static ONE-TIME reusable overlay canvas buffer (zero per-frame heap leaks!)
        if ovW != W || ovH != H {
            ovW = W; ovH = H
            ovBytes = [UInt8](repeating: 0, count: W * H * 4)
        } else {
            ovBytes.withUnsafeMutableBytes { ptr in
                if let base = ptr.baseAddress { memset(base, 0, W * H * 4) }
            }
        }

        let wF = CGFloat(W), hF = CGFloat(H)
        let sF = wF / 720.0

        ovBytes.withUnsafeMutableBytes { rawPtr in
            guard let base = rawPtr.baseAddress,
                  let ctx = CGContext(
                    data: base, width: W, height: H, bitsPerComponent: 8, bytesPerRow: W * 4,
                    space: cs,
                    bitmapInfo: CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue
                  ) else { return }

            ctx.setShouldAntialias(true)
            ctx.setAllowsAntialiasing(true)
            let ink = V2TextureAndFXBank.rgba(0.08, 0.06, 0.08, 1.0)

            // A. Radial White Manga Speed Lines around screen perimeter!
            if state.speedLinesAlpha > 0.01 {
                ctx.saveGState()
                ctx.setFillColor(V2TextureAndFXBank.rgba(1.0, 0.99, 0.96, state.speedLinesAlpha * 0.88))
                let cx = wF * 0.5, cy = hF * 0.52
                let count = 34
                for i in 0..<count {
                    let ang = CGFloat(i) * (2.0 * CGFloat.pi / CGFloat(count))
                    let innerR = wF * (0.44 + 0.09 * CGFloat(sin(Double(i) * 3.7)))
                    let outerR = hF * 0.85
                    let halfW: CGFloat = 0.032 + 0.014 * CGFloat(cos(Double(i) * 2.3))
                    let path = CGMutablePath()
                    path.move(to: CGPoint(x: cx + cos(ang) * innerR, y: cy + sin(ang) * innerR))
                    path.addLine(to: CGPoint(x: cx + cos(ang - halfW) * outerR, y: cy + sin(ang - halfW) * outerR))
                    path.addLine(to: CGPoint(x: cx + cos(ang + halfW) * outerR, y: cy + sin(ang + halfW) * outerR))
                    path.closeSubpath()
                    ctx.addPath(path); ctx.fillPath()
                }
                ctx.restoreGState()
            }

            // B. Floating 2D Comic Emotion FX Sprites (!, ? ? ?, sweat, hearts, sparkles, broken heart)
            for sp in state.sprites where sp.scale > 0.02 {
                let px = CGFloat(sp.normX) * wF
                let py = (1.0 - CGFloat(sp.normY)) * hF
                let sc = CGFloat(sp.scale) * sF
                ctx.saveGState()
                ctx.translateBy(x: px, y: py)
                ctx.scaleBy(x: sc, y: sc)

                switch sp.kind {
                case .exclamationRed:
                    // Iconic @yan_animation3 bold red '!' with thick black outline!
                    let bar = CGPath(roundedRect: CGRect(x: -14, y: -6, width: 28, height: 68), cornerWidth: 8, cornerHeight: 8, transform: nil)
                    let dot = CGPath(roundedRect: CGRect(x: -14, y: -42, width: 28, height: 24), cornerWidth: 8, cornerHeight: 8, transform: nil)
                    ctx.setFillColor(V2TextureAndFXBank.rgba(0.97, 0.25, 0.22, 1.0))
                    ctx.addPath(bar); ctx.fillPath(); ctx.addPath(dot); ctx.fillPath()
                    ctx.setStrokeColor(ink); ctx.setLineWidth(7)
                    ctx.addPath(bar); ctx.strokePath(); ctx.addPath(dot); ctx.strokePath()

                case .questionTrio:
                    // 3 bouncing golden-yellow '?' marks with thick black outline!
                    let offs: [(CGFloat, CGFloat, CGFloat, CGFloat)] = [
                        (-66, 12, -0.22, 54), (0, 38, 0.04, 64), (66, 8, 0.24, 52)
                    ]
                    for (ox, oy, rot, fsz) in offs {
                        ctx.saveGState()
                        let bob = CGFloat(sin(sp.phase * 6.0 + Double(ox))) * 6.0
                        ctx.translateBy(x: ox, y: oy + bob)
                        ctx.rotate(by: rot)
                        V2TextureAndFXBank.drawCenteredText(
                            "?", in: ctx, cx: 0, cy: 0,
                            fontName: "HelveticaNeue-CondensedBlack", size: fsz,
                            fill: V2TextureAndFXBank.rgba(1.0, 0.84, 0.22, 1.0),
                            strokeColor: ink, strokeWidth: -12
                        )
                        ctx.restoreGState()
                    }

                case .sweatDrop:
                    // Glossy anime blue sweat drop!
                    let drop = CGMutablePath()
                    drop.move(to: CGPoint(x: 0, y: 36))
                    drop.addCurve(to: CGPoint(x: 0, y: -32), control1: CGPoint(x: 34, y: -4), control2: CGPoint(x: 26, y: -32))
                    drop.addCurve(to: CGPoint(x: 0, y: 36), control1: CGPoint(x: -26, y: -32), control2: CGPoint(x: -34, y: -4))
                    drop.closeSubpath()
                    ctx.setFillColor(V2TextureAndFXBank.rgba(0.45, 0.84, 1.0, 1.0))
                    ctx.addPath(drop); ctx.fillPath()
                    ctx.setStrokeColor(ink); ctx.setLineWidth(6)
                    ctx.addPath(drop); ctx.strokePath()
                    ctx.setFillColor(V2TextureAndFXBank.rgba(1, 1, 1, 0.92))
                    ctx.fillEllipse(in: CGRect(x: -10, y: -14, width: 10, height: 18))

                case .heartsAndSparkles:
                    let pts: [(CGFloat, CGFloat, CGFloat, Bool)] = [
                        (-54, 18, 1.0, true), (46, 36, 0.85, true), (0, 62, 0.72, false), (-74, -22, 0.68, false), (72, -16, 0.76, false)
                    ]
                    for (ox, oy, k, isHeart) in pts {
                        let bob = CGFloat(sin(sp.phase * 5.0 + Double(ox))) * 7.0
                        ctx.saveGState()
                        ctx.translateBy(x: ox, y: oy + bob)
                        ctx.scaleBy(x: k, y: k)
                        if isHeart {
                            V2TextureAndFXBank.drawHeart(in: ctx, fill: V2TextureAndFXBank.rgba(1.0, 0.36, 0.52, 1.0), stroke: ink, cracked: false)
                        } else {
                            V2TextureAndFXBank.drawSparkle(in: ctx, fill: V2TextureAndFXBank.rgba(1.0, 0.88, 0.28, 1.0), stroke: ink)
                        }
                        ctx.restoreGState()
                    }

                case .sparklesGold:
                    let pts: [(CGFloat, CGFloat, CGFloat)] = [(-60, 26, 1.05), (56, 34, 0.95), (0, 66, 0.82), (72, -18, 0.70)]
                    for (ox, oy, k) in pts {
                        let pulse = k * CGFloat(0.85 + 0.22 * sin(sp.phase * 8.0 + Double(ox)))
                        ctx.saveGState()
                        ctx.translateBy(x: ox, y: oy)
                        ctx.scaleBy(x: pulse, y: pulse)
                        V2TextureAndFXBank.drawSparkle(in: ctx, fill: V2TextureAndFXBank.rgba(1.0, 0.90, 0.32, 1.0), stroke: ink)
                        ctx.restoreGState()
                    }

                case .brokenHeart:
                    let jitter = CGFloat(sin(sp.phase * 42.0)) * 2.5
                    ctx.translateBy(x: jitter, y: 0)
                    ctx.scaleBy(x: 1.85, y: 1.85)
                    V2TextureAndFXBank.drawHeart(in: ctx, fill: V2TextureAndFXBank.rgba(0.96, 0.20, 0.28, 1.0), stroke: ink, cracked: true)
                }
                ctx.restoreGState()
            }

            // C. Live Chunky Stopwatch HUD Pill (top-center, turns glowing RED on 04:01!)
            if let sec = state.timerSeconds {
                let pillW = 248.0 * sF, pillH = 74.0 * sF
                let cx = wF * 0.5, cy = hF * 0.895
                let sc = CGFloat(state.timerScale)
                ctx.saveGState()
                ctx.translateBy(x: cx, y: cy)
                ctx.scaleBy(x: sc, y: sc)
                let rect = CGRect(x: -pillW * 0.5, y: -pillH * 0.5, width: pillW, height: pillH)
                let path = CGPath(roundedRect: rect, cornerWidth: pillH * 0.5, cornerHeight: pillH * 0.5, transform: nil)
                ctx.setFillColor(state.timerAlarmRed
                    ? V2TextureAndFXBank.rgba(0.92, 0.16, 0.18, 0.96)
                    : V2TextureAndFXBank.rgba(0.10, 0.16, 0.20, 0.90))
                ctx.addPath(path); ctx.fillPath()
                ctx.setStrokeColor(state.timerAlarmRed ? V2TextureAndFXBank.rgba(1.0, 0.88, 0.30, 1.0) : ink)
                ctx.setLineWidth(6.0 * sF)
                ctx.addPath(path); ctx.strokePath()

                // Glowing dot left of digits
                ctx.setFillColor(state.timerAlarmRed
                    ? V2TextureAndFXBank.rgba(1.0, 0.95, 0.35, 1.0)
                    : V2TextureAndFXBank.rgba(0.24, 0.92, 0.48, 1.0))
                ctx.fillEllipse(in: CGRect(x: -pillW * 0.5 + 24 * sF, y: -11 * sF, width: 22 * sF, height: 22 * sF))

                let whole = Int(max(0.0, sec).rounded(.down))
                let mmss = String(format: "%02d:%02d", whole / 60, whole % 60)
                V2TextureAndFXBank.drawCenteredText(
                    mmss, in: ctx, cx: 14 * sF, cy: 0,
                    fontName: "Menlo-Bold", size: 42 * sF,
                    fill: V2TextureAndFXBank.rgba(1.0, 0.99, 0.96, 1.0)
                )
                ctx.restoreGState()
            }

            // D. Kinetic Bold Black-Stroked TikTok Subtitles (exact @yan_animation3 + @lixx_lab punch!)
            if let capText = state.captionText, !capText.isEmpty, state.outroAlpha < 0.5 {
                let popSc = CGFloat(lerp(1.14, 1.0, smoothstep(0.0, 0.13, state.captionPopAge)))
                let cy = hF * 0.245  // lower-middle TikTok safe zone (clears bottom UI!)
                ctx.saveGState()
                ctx.translateBy(x: wF * 0.5, y: cy)
                ctx.scaleBy(x: popSc, y: popSc)
                V2TextureAndFXBank.drawKineticCaption(
                    text: capText, highlightWord: state.captionHighlight,
                    in: ctx, maxWidth: wF * 0.88, fontSize: 58 * sF, strokeWidth: -18.0 * sF
                )
                ctx.restoreGState()
            }

            // E. Brief White Comic Impact Flash (3 frames on memory wipe / breakup!)
            if state.whiteFlashAlpha > 0.01 {
                ctx.setFillColor(V2TextureAndFXBank.rgba(1.0, 0.99, 0.96, state.whiteFlashAlpha))
                ctx.fill(CGRect(x: 0, y: 0, width: wF, height: hF))
            }

            // F. Snappy @yan_animation3-Style Circular Emblem Outro Card ("LANJUT EP 02?")
            if state.outroAlpha > 0.01 {
                let a = CGFloat(state.outroAlpha)
                ctx.saveGState()
                ctx.setAlpha(a)
                ctx.setFillColor(V2TextureAndFXBank.rgba(0.06, 0.08, 0.11, 0.96))
                ctx.fill(CGRect(x: 0, y: 0, width: wF, height: hF))

                let sc = CGFloat(springPop(age: state.outroAge, dur: 0.34))
                let badgeCY = hF * 0.59
                let radius = 178.0 * sF

                ctx.saveGState()
                ctx.translateBy(x: wF * 0.5, y: badgeCY)
                ctx.scaleBy(x: sc, y: sc)

                // Sunburst warm golden backdrop circle
                ctx.setFillColor(V2TextureAndFXBank.rgba(1.0, 0.78, 0.24, 1.0))
                ctx.fillEllipse(in: CGRect(x: -radius, y: -radius, width: radius * 2, height: radius * 2))

                // Clipped circular avatar portrait from Loket-3D.png
                if let av = outroAvatar {
                    ctx.saveGState()
                    let innerR = radius - 10 * sF
                    ctx.addEllipse(in: CGRect(x: -innerR, y: -innerR, width: innerR * 2, height: innerR * 2))
                    ctx.clip()
                    // Draw center-upper portrait crop
                    let drawW = innerR * 2.15
                    let drawH = drawW * (CGFloat(av.height) / max(1.0, CGFloat(av.width)))
                    ctx.draw(av, in: CGRect(x: -drawW * 0.5, y: -drawH * 0.62, width: drawW, height: drawH))
                    ctx.restoreGState()
                }

                // Bold white + black emblem rim
                ctx.setStrokeColor(V2TextureAndFXBank.rgba(1.0, 0.99, 0.96, 1.0))
                ctx.setLineWidth(14 * sF)
                ctx.strokeEllipse(in: CGRect(x: -radius, y: -radius, width: radius * 2, height: radius * 2))
                ctx.restoreGState()

                // Bold Gold Title ("LANJUT EP 02?") + Curiosity Hook Subtitle
                let titleSc = CGFloat(springPop(age: max(0.0, state.outroAge - 0.12), dur: 0.32))
                ctx.saveGState()
                ctx.translateBy(x: wF * 0.5, y: hF * 0.375)
                ctx.scaleBy(x: titleSc, y: titleSc)
                V2TextureAndFXBank.drawCenteredText(
                    "LANJUT EP 02?", in: ctx, cx: 0, cy: 0,
                    fontName: "HelveticaNeue-CondensedBlack", size: 78 * sF,
                    fill: V2TextureAndFXBank.rgba(1.0, 0.84, 0.22, 1.0),
                    strokeColor: ink, strokeWidth: -10 * sF
                )
                ctx.restoreGState()

                V2TextureAndFXBank.drawCenteredText(
                    "Kenapa Bima mutusin Sari?", in: ctx, cx: wF * 0.5, cy: hF * 0.295,
                    fontName: "HelveticaNeue-Bold", size: 32 * sF,
                    fill: V2TextureAndFXBank.rgba(0.95, 0.96, 0.98, 0.95)
                )
                V2TextureAndFXBank.drawCenteredText(
                    "EMPAT MENIT • EPISODE 01", in: ctx, cx: wF * 0.5, cy: hF * 0.855,
                    fontName: "Menlo-Bold", size: 22 * sF,
                    fill: V2TextureAndFXBank.rgba(0.65, 0.84, 0.86, 0.92)
                )
                ctx.restoreGState()
            }
        }

        // Fast premultiplied-alpha composite directly onto Metal BGRA buffer
        let totalPixels = W * H
        ovBytes.withUnsafeBufferPointer { srcPtr in
            bgra.withUnsafeMutableBufferPointer { dstPtr in
                guard let s = srcPtr.baseAddress, let d = dstPtr.baseAddress else { return }
                var idx = 0
                for _ in 0..<totalPixels {
                    let a = Int(s[idx + 3])
                    if a > 0 {
                        if a == 255 {
                            d[idx]     = s[idx]
                            d[idx + 1] = s[idx + 1]
                            d[idx + 2] = s[idx + 2]
                            d[idx + 3] = 255
                        } else {
                            let invA = 255 - a
                            d[idx]     = UInt8(min(255, Int(s[idx])     + (Int(d[idx])     * invA + 127) / 255))
                            d[idx + 1] = UInt8(min(255, Int(s[idx + 1]) + (Int(d[idx + 1]) * invA + 127) / 255))
                            d[idx + 2] = UInt8(min(255, Int(s[idx + 2]) + (Int(d[idx + 2]) * invA + 127) / 255))
                            d[idx + 3] = 255
                        }
                    }
                    idx += 4
                }
            }
        }
    }

    private static func drawHeart(in ctx: CGContext, fill: CGColor, stroke: CGColor, cracked: Bool) {
        let p = CGMutablePath()
        p.move(to: CGPoint(x: 0, y: -22))
        p.addCurve(to: CGPoint(x: -26, y: 8), control1: CGPoint(x: -22, y: -12), control2: CGPoint(x: -28, y: -2))
        p.addCurve(to: CGPoint(x: 0, y: 12), control1: CGPoint(x: -24, y: 24), control2: CGPoint(x: -4, y: 24))
        p.addCurve(to: CGPoint(x: 26, y: 8), control1: CGPoint(x: 4, y: 24), control2: CGPoint(x: 24, y: 24))
        p.addCurve(to: CGPoint(x: 0, y: -22), control1: CGPoint(x: 28, y: -2), control2: CGPoint(x: 22, y: -12))
        p.closeSubpath()
        ctx.setFillColor(fill); ctx.addPath(p); ctx.fillPath()
        ctx.setStrokeColor(stroke); ctx.setLineWidth(5); ctx.addPath(p); ctx.strokePath()
        if cracked {
            let z = CGMutablePath()
            z.move(to: CGPoint(x: 1, y: 12))
            z.addLine(to: CGPoint(x: -6, y: 2))
            z.addLine(to: CGPoint(x: 5, y: -6))
            z.addLine(to: CGPoint(x: -2, y: -20))
            ctx.setStrokeColor(rgba(1.0, 0.96, 0.85, 1.0)); ctx.setLineWidth(4.5)
            ctx.addPath(z); ctx.strokePath()
            ctx.setStrokeColor(stroke); ctx.setLineWidth(2.2)
            ctx.addPath(z); ctx.strokePath()
        }
    }

    private static func drawSparkle(in ctx: CGContext, fill: CGColor, stroke: CGColor) {
        let p = CGMutablePath()
        let R: CGFloat = 24, r: CGFloat = 7
        for i in 0..<8 {
            let a = CGFloat(i) * CGFloat.pi * 0.25
            let rad = (i % 2 == 0) ? R : r
            let pt = CGPoint(x: cos(a) * rad, y: sin(a) * rad)
            if i == 0 { p.move(to: pt) } else { p.addLine(to: pt) }
        }
        p.closeSubpath()
        ctx.setFillColor(fill); ctx.addPath(p); ctx.fillPath()
        ctx.setStrokeColor(stroke); ctx.setLineWidth(4); ctx.addPath(p); ctx.strokePath()
    }

    private static func drawKineticCaption(
        text: String, highlightWord: String, in ctx: CGContext,
        maxWidth: CGFloat, fontSize: CGFloat, strokeWidth: CGFloat
    ) {
        let font = CTFontCreateWithName("HelveticaNeue-Heavy" as CFString, fontSize, nil)
        let white = rgba(1.0, 1.0, 1.0, 1.0)
        let gold = rgba(1.0, 0.86, 0.24, 1.0)
        let coral = rgba(1.0, 0.36, 0.38, 1.0)
        let black = rgba(0.05, 0.04, 0.06, 1.0)
        let hiUpper = highlightWord.uppercased()
        let isRedWord = (hiUpper == "PUTUS" || hiUpper == "NGELUPAIN" || hiUpper == "INGATAN")

        // Split cleanly into 1 or 2 balanced lines
        let words = text.split(separator: " ").map { String($0) }
        var lines: [[String]] = [words]
        if words.count >= 3 && text.count > 15 {
            let mid = (words.count + 1) / 2
            lines = [Array(words[0..<mid]), Array(words[mid...])]
        }

        let lineHeight = fontSize * 1.18
        let totalH = CGFloat(lines.count) * lineHeight

        for (li, lWords) in lines.enumerated() {
            let y = (totalH * 0.5) - (CGFloat(li) + 0.5) * lineHeight
            // Build rich attributed string with bold black stroke + gold/coral keyword pop!
            let strokeStr = NSMutableAttributedString()
            let fillStr = NSMutableAttributedString()
            for (wi, w) in lWords.enumerated() {
                let piece = (wi == 0 ? "" : " ") + w
                let clean = w.unicodeScalars.filter { CharacterSet.alphanumerics.contains($0) }.map { String($0) }.joined().uppercased()
                let isHi = (!hiUpper.isEmpty && clean == hiUpper)
                let col = isHi ? (isRedWord ? coral : gold) : white

                strokeStr.append(NSAttributedString(string: piece, attributes: [
                    NSAttributedString.Key(kCTFontAttributeName as String): font,
                    NSAttributedString.Key(kCTStrokeColorAttributeName as String): black,
                    NSAttributedString.Key(kCTStrokeWidthAttributeName as String): NSNumber(value: Double(abs(strokeWidth)))
                ]))
                fillStr.append(NSAttributedString(string: piece, attributes: [
                    NSAttributedString.Key(kCTFontAttributeName as String): font,
                    NSAttributedString.Key(kCTForegroundColorAttributeName as String): col
                ]))
            }
            let sLine = CTLineCreateWithAttributedString(strokeStr)
            let fLine = CTLineCreateWithAttributedString(fillStr)
            let b = CTLineGetBoundsWithOptions(fLine, .useGlyphPathBounds)
            let scaleX = min(1.0, maxWidth / max(1.0, b.width))

            ctx.saveGState()
            ctx.translateBy(x: 0, y: y)
            ctx.scaleBy(x: scaleX, y: scaleX)
            ctx.textMatrix = .identity
            // Soft drop shadow behind stroke
            ctx.setShadow(offset: CGSize(width: 0, height: -4), blur: 6, color: rgba(0, 0, 0, 0.55))
            ctx.textPosition = CGPoint(x: -b.midX, y: -b.midY)
            CTLineDraw(sLine, ctx)
            ctx.setShadow(offset: .zero, blur: 0, color: nil)
            ctx.textPosition = CGPoint(x: -b.midX, y: -b.midY)
            CTLineDraw(fLine, ctx)
            ctx.restoreGState()
        }
    }
}
