import Foundation
import SceneKit
import CoreGraphics
import CoreText
import AppKit
import Darwin

// MARK: - Deterministic PRNG & Procedural Noise (Zero Allocation)

private struct SplitMix64 {
    private var state: UInt64

    init(seed: UInt64) {
        self.state = seed == 0 ? 0x9E3779B97F4A7C15 : seed
    }

    mutating func nextUInt64() -> UInt64 {
        state &+= 0x9E3779B97F4A7C15
        var z = state
        z = (z ^ (z >> 30)) &* 0xBF58476D1CE4E5B9
        z = (z ^ (z >> 27)) &* 0x94D049BB133111EB
        return z ^ (z >> 31)
    }

    mutating func nextDouble() -> Double {
        return Double(nextUInt64() >> 11) * (1.0 / 9007199254740992.0)
    }

    mutating func range(_ lo: Double, _ hi: Double) -> Double {
        return lo + (hi - lo) * nextDouble()
    }
}

@inline(__always)
private func hash2D(_ ix: Int, _ iy: Int, _ seed: UInt64) -> Double {
    var h = UInt64(bitPattern: Int64(ix)) &* 0x9E3779B185EBCA87
    h ^= UInt64(bitPattern: Int64(iy)) &* 0xC2B2AE3D27D4EB4F
    h ^= seed &* 0x165667B19E3779F9
    h ^= h >> 33
    h &*= 0xFF51AFD7ED558CCD
    h ^= h >> 33
    h &*= 0xC4CEB9FE1A85EC53
    h ^= h >> 33
    return Double(h >> 11) * (1.0 / 9007199254740992.0)
}

@inline(__always)
private func valueNoise2D(_ x: Double, _ y: Double, _ seed: UInt64) -> Double {
    let fx = floor(x)
    let fy = floor(y)
    let ix = Int(fx)
    let iy = Int(fy)
    let tx = x - fx
    let ty = y - fy
    let ux = tx * tx * (3.0 - 2.0 * tx)
    let uy = ty * ty * (3.0 - 2.0 * ty)
    let n00 = hash2D(ix, iy, seed)
    let n10 = hash2D(ix + 1, iy, seed)
    let n01 = hash2D(ix, iy + 1, seed)
    let n11 = hash2D(ix + 1, iy + 1, seed)
    let nx0 = n00 + (n10 - n00) * ux
    let nx1 = n01 + (n11 - n01) * ux
    return nx0 + (nx1 - nx0) * uy
}

@inline(__always)
private func fbm2D(_ x: Double, _ y: Double, _ seed: UInt64, octaves: Int = 3) -> Double {
    var val = 0.0
    var amp = 0.5
    var freq = 1.0
    var norm = 0.0
    for o in 0..<octaves {
        val += amp * valueNoise2D(x * freq, y * freq, seed &+ UInt64(o) &* 131)
        norm += amp
        freq *= 2.03
        amp *= 0.5
    }
    return val / max(1e-6, norm)
}

@inline(__always)
private func toByte(_ v: Double) -> UInt8 {
    return UInt8(max(0.0, min(255.0, (v * 255.0).rounded())))
}

// MARK: - CoreGraphics & CoreText Helpers

private let sharedRGBColorSpace: CGColorSpace = CGColorSpaceCreateDeviceRGB()

private func makeRGBAContext(width: Int, height: Int) -> CGContext {
    let info = CGImageAlphaInfo.premultipliedLast.rawValue
    guard let ctx = CGContext(
        data: nil,
        width: width,
        height: height,
        bitsPerComponent: 8,
        bytesPerRow: width * 4,
        space: sharedRGBColorSpace,
        bitmapInfo: info
    ) else {
        fatalError("TextureBank: failed to allocate \(width)x\(height) RGBA CGContext")
    }
    ctx.setAllowsAntialiasing(true)
    ctx.setShouldAntialias(true)
    ctx.setShouldSmoothFonts(true)
    ctx.interpolationQuality = .high
    return ctx
}

private func cgRGBA(_ r: Double, _ g: Double, _ b: Double, _ a: Double = 1.0) -> CGColor {
    return CGColor(
        colorSpace: sharedRGBColorSpace,
        components: [CGFloat(r), CGFloat(g), CGFloat(b), CGFloat(a)]
    )!
}

private func makeCTFont(
    name: String,
    size: CGFloat,
    fallbackWeight: NSFont.Weight = .regular,
    monospaced: Bool = false
) -> CTFont {
    if let f = NSFont(name: name, size: size) {
        return f as CTFont
    }
    if monospaced {
        return NSFont.monospacedSystemFont(ofSize: size, weight: fallbackWeight) as CTFont
    }
    return NSFont.systemFont(ofSize: size, weight: fallbackWeight) as CTFont
}

private func makeCTLine(_ text: String, font: CTFont, color: CGColor, kern: CGFloat = 0.0) -> CTLine {
    var attrs: [NSAttributedString.Key: Any] = [
        NSAttributedString.Key(kCTFontAttributeName as String): font,
        NSAttributedString.Key(kCTForegroundColorAttributeName as String): color
    ]
    if abs(kern) > 0.001 {
        attrs[NSAttributedString.Key(kCTKernAttributeName as String)] = NSNumber(value: Double(kern))
    }
    let attrStr = NSAttributedString(string: text, attributes: attrs)
    return CTLineCreateWithAttributedString(attrStr as CFAttributedString)
}

private func measureCTLine(_ line: CTLine) -> (width: CGFloat, ascent: CGFloat, descent: CGFloat) {
    var ascent: CGFloat = 0
    var descent: CGFloat = 0
    var leading: CGFloat = 0
    let w = CGFloat(CTLineGetTypographicBounds(line, &ascent, &descent, &leading))
    return (w, ascent, descent)
}

private func drawCenteredText(
    _ text: String,
    in ctx: CGContext,
    cx: CGFloat,
    cy: CGFloat,
    font: CTFont,
    color: CGColor,
    kern: CGFloat = 0.0,
    capCentered: Bool = false
) {
    let line = makeCTLine(text, font: font, color: color, kern: kern)
    let m = measureCTLine(line)
    let tx = cx - m.width * 0.5
    let ty: CGFloat
    if capCentered {
        ty = cy - CTFontGetCapHeight(font) * 0.5
    } else {
        ty = cy - (m.ascent - m.descent) * 0.5
    }
    ctx.textMatrix = .identity
    ctx.textPosition = CGPoint(x: tx, y: ty)
    CTLineDraw(line, ctx)
}

private func drawLeftText(
    _ text: String,
    in ctx: CGContext,
    x: CGFloat,
    cy: CGFloat,
    font: CTFont,
    color: CGColor,
    kern: CGFloat = 0.0,
    capCentered: Bool = false
) {
    let line = makeCTLine(text, font: font, color: color, kern: kern)
    let m = measureCTLine(line)
    let ty: CGFloat = capCentered ? (cy - CTFontGetCapHeight(font) * 0.5) : (cy - (m.ascent - m.descent) * 0.5)
    ctx.textMatrix = .identity
    ctx.textPosition = CGPoint(x: x, y: ty)
    CTLineDraw(line, ctx)
}

private func drawRightText(
    _ text: String,
    in ctx: CGContext,
    rightX: CGFloat,
    cy: CGFloat,
    font: CTFont,
    color: CGColor,
    kern: CGFloat = 0.0,
    capCentered: Bool = false
) {
    let line = makeCTLine(text, font: font, color: color, kern: kern)
    let m = measureCTLine(line)
    let ty: CGFloat = capCentered ? (cy - CTFontGetCapHeight(font) * 0.5) : (cy - (m.ascent - m.descent) * 0.5)
    ctx.textMatrix = .identity
    ctx.textPosition = CGPoint(x: rightX - m.width, y: ty)
    CTLineDraw(line, ctx)
}

private func roundedRectPath(_ rect: CGRect, radius: CGFloat) -> CGPath {
    let r = min(radius, min(rect.width, rect.height) * 0.5)
    return CGPath(roundedRect: rect, cornerWidth: r, cornerHeight: r, transform: nil)
}

private func loadDiskCGImage(path: String) -> CGImage? {
    let url = URL(fileURLWithPath: path)
    if let data = try? Data(contentsOf: url),
       let rep = NSBitmapImageRep(data: data),
       let cg = rep.cgImage {
        return cg
    }
    if let nsImg = NSImage(contentsOfFile: path) {
        return nsImg.cgImage(forProposedRect: nil, context: nil, hints: nil)
    }
    return nil
}

// MARK: - TextureBank

final class TextureBank {
    // 1. Static Material & Prop Textures (all baked ONCE at init)
    let woodCounter: CGImage
    let woodBench: CGImage
    let woodTealKiosk: CGImage
    let bambooRoof: CGImage
    let saltCrystal: CGImage
    let copperPlate: CGImage
    let brassMetal: CGImage
    let jerrycanYellow: CGImage
    let clothIndigo: CGImage
    let clothOrangePatch: CGImage
    let clothRust: CGImage
    let clothGreenApron: CGImage
    let busVinylTeal: CGImage
    let bananaLeaf: CGImage
    let skinSari: CGImage
    let skinBima: CGImage
    let boardRules: CGImage
    let boardBus: CGImage
    let envelopeFront: CGImage
    let photoSari: CGImage
    let photoOldShift: CGImage
    let oldCard: CGImage
    let newCard: CGImage
    let receiptOld: CGImage
    let receiptFreshSari: CGImage
    let receiptFreshBima: CGImage
    let blueTicket: CGImage
    let jobLetter: CGImage
    let mechanicFolder: CGImage

    // 2. Pre-baked Equirectangular Environment Maps (512x256)
    private let envMorning: CGImage
    private let envNoon: CGImage
    private let envSunset: CGImage
    private let envBusSunset: CGImage

    // 3. Dynamic Prop Texture Caches (Zero Per-Frame Allocation When Unchanged)
    private let stopwatchBaseDial: CGImage
    private var cachedStopwatchTenths: Int = -1
    private var cachedStopwatchRunning: Bool = false
    private var cachedStopwatchImage: CGImage?

    private struct PhoneCacheKey: Equatable {
        let title: String
        let subtitle: String
        let progressStep: Int
        let playing: Bool
        let timeBucket: Int
        let energyBucket: Int
    }
    private var cachedPhoneKey: PhoneCacheKey?
    private var cachedPhoneImage: CGImage?

    // 4. Ultra-Fast Cached Subtitle & Badge Overlay Strips (BGRA Premultiplied)
    private struct OverlayCacheKey: Equatable {
        let width: Int
        let height: Int
        let subtitle: String
        let badge: String
    }
    private var cachedOverlayKey: OverlayCacheKey?
    private var topStripBuf: [UInt8] = []
    private var topStripH: Int = 0
    private var topActiveMinY: Int = 0
    private var topActiveMaxY: Int = 0
    private var hasTopOverlay: Bool = false

    private var botStripBuf: [UInt8] = []
    private var botStripY: Int = 0
    private var botStripH: Int = 0
    private var botActiveMinY: Int = 0
    private var botActiveMaxY: Int = 0
    private var hasBotOverlay: Bool = false

    // MARK: - Initialization (Bake Everything Static ONCE)

    init(paths: RuntimePaths) {
        var tWoodCounter: CGImage!
        var tWoodBench: CGImage!
        var tWoodTealKiosk: CGImage!
        var tBambooRoof: CGImage!
        var tSaltCrystal: CGImage!
        var tCopperPlate: CGImage!
        var tBrassMetal: CGImage!
        var tJerrycanYellow: CGImage!

        autoreleasepool {
            tWoodCounter = TextureBank.bakeWoodCounter()
            tWoodBench = TextureBank.bakeWoodBench()
            tWoodTealKiosk = TextureBank.bakeWoodTealKiosk()
            tBambooRoof = TextureBank.bakeBambooRoof()
            tSaltCrystal = TextureBank.bakeSaltCrystal()
            tCopperPlate = TextureBank.bakeCopperPlate()
            tBrassMetal = TextureBank.bakeBrassMetal()
            tJerrycanYellow = TextureBank.bakeJerrycanYellow()
        }

        var tClothIndigo: CGImage!
        var tClothOrangePatch: CGImage!
        var tClothRust: CGImage!
        var tClothGreenApron: CGImage!
        var tBusVinylTeal: CGImage!
        var tBananaLeaf: CGImage!
        var tSkinSari: CGImage!
        var tSkinBima: CGImage!

        autoreleasepool {
            tClothIndigo = TextureBank.bakeClothIndigo()
            tClothOrangePatch = TextureBank.bakeClothOrangePatch()
            tClothRust = TextureBank.bakeClothRust()
            tClothGreenApron = TextureBank.bakeClothGreenApron()
            tBusVinylTeal = TextureBank.bakeBusVinylTeal()
            tBananaLeaf = TextureBank.bakeBananaLeaf()
            tSkinSari = TextureBank.bakeSkinSari()
            tSkinBima = TextureBank.bakeSkinBima()
        }

        var tBoardRules: CGImage!
        var tBoardBus: CGImage!
        var tEnvelopeFront: CGImage!
        var tPhotoSari: CGImage!
        var tPhotoOldShift: CGImage!
        var tOldCard: CGImage!
        var tNewCard: CGImage!
        var tReceiptOld: CGImage!
        var tReceiptFreshSari: CGImage!
        var tReceiptFreshBima: CGImage!
        var tBlueTicket: CGImage!
        var tJobLetter: CGImage!
        var tMechanicFolder: CGImage!

        autoreleasepool {
            tBoardRules = TextureBank.bakeBoardRules()
            tBoardBus = TextureBank.bakeBoardBus()
            tEnvelopeFront = TextureBank.bakeEnvelopeFront()
            tPhotoSari = TextureBank.bakePhotoSari(path: paths.visualFile("Foto-Sari-Amplop.png"))
            tPhotoOldShift = TextureBank.bakePhotoOldShift(path: paths.visualFile("Foto-Piket-Lama.png"))
            tOldCard = TextureBank.bakeOldCard()
            tNewCard = TextureBank.bakeNewCard()
            tReceiptOld = TextureBank.bakeReceipt(name: "SARI", aged: true)
            tReceiptFreshSari = TextureBank.bakeReceipt(name: "SARI", aged: false)
            tReceiptFreshBima = TextureBank.bakeReceipt(name: "BIMA", aged: false)
            tBlueTicket = TextureBank.bakeBlueTicket()
            tJobLetter = TextureBank.bakeJobLetter()
            tMechanicFolder = TextureBank.bakeMechanicFolder()
        }

        var eMorning: CGImage!
        var eNoon: CGImage!
        var eSunset: CGImage!
        var eBusSunset: CGImage!
        var swBase: CGImage!

        autoreleasepool {
            eMorning = TextureBank.bakeEnvironment(tod: .morning)
            eNoon = TextureBank.bakeEnvironment(tod: .noonFlashback)
            eSunset = TextureBank.bakeEnvironment(tod: .sunset)
            eBusSunset = TextureBank.bakeEnvironment(tod: .busSunset)
            swBase = TextureBank.bakeStopwatchBaseDial()
        }

        self.woodCounter = tWoodCounter
        self.woodBench = tWoodBench
        self.woodTealKiosk = tWoodTealKiosk
        self.bambooRoof = tBambooRoof
        self.saltCrystal = tSaltCrystal
        self.copperPlate = tCopperPlate
        self.brassMetal = tBrassMetal
        self.jerrycanYellow = tJerrycanYellow
        self.clothIndigo = tClothIndigo
        self.clothOrangePatch = tClothOrangePatch
        self.clothRust = tClothRust
        self.clothGreenApron = tClothGreenApron
        self.busVinylTeal = tBusVinylTeal
        self.bananaLeaf = tBananaLeaf
        self.skinSari = tSkinSari
        self.skinBima = tSkinBima
        self.boardRules = tBoardRules
        self.boardBus = tBoardBus
        self.envelopeFront = tEnvelopeFront
        self.photoSari = tPhotoSari
        self.photoOldShift = tPhotoOldShift
        self.oldCard = tOldCard
        self.newCard = tNewCard
        self.receiptOld = tReceiptOld
        self.receiptFreshSari = tReceiptFreshSari
        self.receiptFreshBima = tReceiptFreshBima
        self.blueTicket = tBlueTicket
        self.jobLetter = tJobLetter
        self.mechanicFolder = tMechanicFolder
        self.envMorning = eMorning
        self.envNoon = eNoon
        self.envSunset = eSunset
        self.envBusSunset = eBusSunset
        self.stopwatchBaseDial = swBase
    }

    // MARK: - 2. Equirectangular Environment Accessor

    func environment(for tod: TimeOfDay) -> CGImage {
        switch tod {
        case .morning: return envMorning
        case .noonFlashback: return envNoon
        case .sunset: return envSunset
        case .busSunset: return envBusSunset
        }
    }

    // MARK: - 3. Dirty-Cached Dynamic Prop Textures

    func stopwatchImage(seconds: Double, running: Bool) -> CGImage {
        let clampedSec = max(0.0, seconds)
        let tenths = Int((clampedSec * 10.0).rounded())
        if let cached = cachedStopwatchImage,
           cachedStopwatchTenths == tenths && cachedStopwatchRunning == running {
            return cached
        }

        let img: CGImage = autoreleasepool {
            let w = 512
            let h = 512
            let ctx = makeRGBAContext(width: w, height: h)
            let fullRect = CGRect(x: 0, y: 0, width: w, height: h)
            ctx.draw(stopwatchBaseDial, in: fullRect)

            let cx: CGFloat = 256.0
            let cy: CGFloat = 256.0

            // Sweeping analog second needle (clockwise from 12 o'clock) drawn cleanly under center LCD/status
            let qSeconds = Double(tenths) * 0.1
            let secAngle = (qSeconds / 60.0) * 2.0 * Double.pi
            let dirX = CGFloat(sin(secAngle))
            let dirY = CGFloat(cos(secAngle))
            let perpX = -dirY
            let perpY = dirX

            ctx.saveGState()
            ctx.setShadow(offset: CGSize(width: 2.0, height: -3.0), blur: 5.0, color: cgRGBA(0, 0, 0, 0.28))
            let needlePath = CGMutablePath()
            let tip = CGPoint(x: cx + dirX * 204.0, y: cy + dirY * 204.0)
            let tail = CGPoint(x: cx - dirX * 64.0, y: cy - dirY * 64.0)
            needlePath.move(to: CGPoint(x: tail.x + perpX * 4.5, y: tail.y + perpY * 4.5))
            needlePath.addLine(to: CGPoint(x: tip.x + perpX * 1.8, y: tip.y + perpY * 1.8))
            needlePath.addLine(to: CGPoint(x: tip.x - perpX * 1.8, y: tip.y - perpY * 1.8))
            needlePath.addLine(to: CGPoint(x: tail.x - perpX * 4.5, y: tail.y - perpY * 4.5))
            needlePath.closeSubpath()
            ctx.setFillColor(cgRGBA(0.86, 0.18, 0.16, 0.96))
            ctx.addPath(needlePath)
            ctx.fillPath()
            ctx.restoreGState()

            // Running / stopped status LED indicator dot (top center below 60)
            let ledCenter = CGPoint(x: cx, y: 374.0)
            let ledColor = running ? cgRGBA(0.11, 0.72, 0.34, 1.0) : cgRGBA(0.84, 0.21, 0.19, 1.0)
            let ledGlow = running ? cgRGBA(0.15, 0.88, 0.42, 0.34) : cgRGBA(0.92, 0.25, 0.22, 0.28)
            ctx.setFillColor(ledGlow)
            ctx.fillEllipse(in: CGRect(x: ledCenter.x - 15, y: ledCenter.y - 15, width: 30, height: 30))
            ctx.setFillColor(ledColor)
            ctx.fillEllipse(in: CGRect(x: ledCenter.x - 8.5, y: ledCenter.y - 8.5, width: 17, height: 17))
            ctx.setFillColor(cgRGBA(1.0, 1.0, 1.0, 0.65))
            ctx.fillEllipse(in: CGRect(x: ledCenter.x - 3.5, y: ledCenter.y + 1, width: 4.5, height: 4.5))

            let statusFont = makeCTFont(name: "HelveticaNeue-Bold", size: 14, fallbackWeight: .bold)
            drawCenteredText(
                running ? "BERJALAN" : "BERHENTI",
                in: ctx,
                cx: cx,
                cy: 344.0,
                font: statusFont,
                color: running ? cgRGBA(0.10, 0.48, 0.24, 0.96) : cgRGBA(0.68, 0.16, 0.16, 0.96),
                kern: 1.6,
                capCentered: true
            )

            // High-contrast recessed central digital MM:SS readout window (readable instantly on mobile!)
            let lcdRect = CGRect(x: 112, y: 200, width: 288, height: 112)
            let lcdPath = roundedRectPath(lcdRect, radius: 18)
            ctx.saveGState()
            ctx.setShadow(offset: CGSize(width: 0, height: -2), blur: 6, color: cgRGBA(0, 0, 0, 0.24))
            ctx.setFillColor(cgRGBA(0.93, 0.96, 0.93, 0.97))
            ctx.addPath(lcdPath)
            ctx.fillPath()
            ctx.restoreGState()

            ctx.setStrokeColor(cgRGBA(0.24, 0.30, 0.33, 0.88))
            ctx.setLineWidth(3.0)
            ctx.addPath(lcdPath)
            ctx.strokePath()

            // Inner subtle bevel highlight on LCD
            let innerLCD = lcdRect.insetBy(dx: 4, dy: 4)
            ctx.setStrokeColor(cgRGBA(1.0, 1.0, 1.0, 0.72))
            ctx.setLineWidth(1.5)
            ctx.addPath(roundedRectPath(innerLCD, radius: 14))
            ctx.strokePath()

            let wholeSec = tenths / 10
            let mins = wholeSec / 60
            let secs = wholeSec % 60
            let mmss = String(format: "%02d:%02d", mins, secs)

            let digitFont = makeCTFont(name: "Menlo-Bold", size: 74, fallbackWeight: .bold, monospaced: true)
            drawCenteredText(
                mmss,
                in: ctx,
                cx: cx,
                cy: lcdRect.midY + 3.0,
                font: digitFont,
                color: cgRGBA(0.06, 0.09, 0.11, 1.0),
                kern: 1.5,
                capCentered: true
            )

            // Subtle small tenth-second below LCD
            let subFont = makeCTFont(name: "Menlo-Bold", size: 17, fallbackWeight: .semibold, monospaced: true)
            let fracStr = String(format: ".%d s", tenths % 10)
            drawCenteredText(
                fracStr,
                in: ctx,
                cx: cx,
                cy: 168.0,
                font: subFont,
                color: cgRGBA(0.22, 0.28, 0.32, 0.90),
                kern: 1.0,
                capCentered: true
            )

            return ctx.makeImage()!
        }

        cachedStopwatchTenths = tenths
        cachedStopwatchRunning = running
        cachedStopwatchImage = img
        return img
    }

    func phoneWaveformImage(title: String, subtitle: String, progress: Double, playing: Bool, time: Double, audioEnergy: Double? = nil) -> CGImage {
        let clampedProg = clamp01(progress)
        let energyBucket = audioEnergy.map { Int((clamp01($0) * 20.0).rounded()) } ?? -1
        let key = PhoneCacheKey(
            title: title,
            subtitle: subtitle,
            progressStep: Int((clampedProg * 200.0).rounded()),
            playing: playing,
            timeBucket: Int((time * 12.0).rounded()),
            energyBucket: energyBucket
        )
        if let cached = cachedPhoneImage, cachedPhoneKey == key {
            return cached
        }

        let img: CGImage = autoreleasepool {
            let w = 384
            let h = 768
            let ctx = makeRGBAContext(width: w, height: h)
            let full = CGRect(x: 0, y: 0, width: w, height: h)

            // Sleek dark charcoal-slate screen gradient
            if let grad = CGGradient(
                colorsSpace: sharedRGBColorSpace,
                colors: [
                    cgRGBA(0.065, 0.085, 0.100, 1.0),
                    cgRGBA(0.095, 0.125, 0.145, 1.0),
                    cgRGBA(0.055, 0.070, 0.082, 1.0)
                ] as CFArray,
                locations: [0.0, 0.52, 1.0]
            ) {
                ctx.drawLinearGradient(
                    grad,
                    start: CGPoint(x: 0, y: CGFloat(h)),
                    end: CGPoint(x: 0, y: 0),
                    options: []
                )
            } else {
                ctx.setFillColor(cgRGBA(0.07, 0.09, 0.10, 1.0))
                ctx.fill(full)
            }

            // Subtle warm amber ambient glow behind active waveform area (pulses with real audio energy when available)
            let glowAlpha: Double
            if playing {
                if let e = audioEnergy {
                    glowAlpha = 0.11 + 0.17 * pow(clamp01(e), 0.78)
                } else {
                    glowAlpha = 0.18
                }
            } else {
                glowAlpha = 0.09
            }
            if let glowGrad = CGGradient(
                colorsSpace: sharedRGBColorSpace,
                colors: [
                    cgRGBA(0.95, 0.65, 0.22, glowAlpha),
                    cgRGBA(0.95, 0.65, 0.22, 0.0)
                ] as CFArray,
                locations: [0.0, 1.0]
            ) {
                ctx.drawRadialGradient(
                    glowGrad,
                    startCenter: CGPoint(x: 192, y: 405),
                    startRadius: 10,
                    endCenter: CGPoint(x: 192, y: 405),
                    endRadius: 185,
                    options: []
                )
            }

            // Top dynamic speaker pill
            ctx.setFillColor(cgRGBA(0.02, 0.03, 0.03, 0.95))
            ctx.addPath(roundedRectPath(CGRect(x: 146, y: 736, width: 92, height: 18), radius: 9))
            ctx.fillPath()

            // Status bar: 07:14 + signal bars + battery
            let statusFont = makeCTFont(name: "HelveticaNeue-Medium", size: 17, fallbackWeight: .semibold)
            drawLeftText("07:14", in: ctx, x: 24, cy: 732, font: statusFont, color: cgRGBA(0.93, 0.94, 0.92, 0.92), capCentered: true)

            // Signal bars
            for i in 0..<4 {
                let bh = CGFloat(6 + i * 3)
                let bx = CGFloat(292 + i * 7)
                ctx.setFillColor(cgRGBA(0.92, 0.94, 0.92, i < 3 ? 0.90 : 0.40))
                ctx.fill(CGRect(x: bx, y: 725, width: 4.5, height: bh))
            }
            // Battery outline + fill
            ctx.setStrokeColor(cgRGBA(0.92, 0.94, 0.92, 0.85))
            ctx.setLineWidth(1.5)
            ctx.addPath(roundedRectPath(CGRect(x: 328, y: 725, width: 28, height: 14), radius: 3))
            ctx.strokePath()
            ctx.setFillColor(cgRGBA(0.92, 0.94, 0.92, 0.85))
            ctx.fill(CGRect(x: 357, y: 729, width: 2.5, height: 6))
            ctx.fill(CGRect(x: 330.5, y: 727.5, width: 19, height: 9))

            // Voice memo badge pill
            let tagRect = CGRect(x: 112, y: 660, width: 160, height: 28)
            ctx.setFillColor(cgRGBA(0.96, 0.67, 0.24, 0.16))
            ctx.addPath(roundedRectPath(tagRect, radius: 14))
            ctx.fillPath()
            ctx.setStrokeColor(cgRGBA(0.96, 0.67, 0.24, 0.45))
            ctx.setLineWidth(1.0)
            ctx.addPath(roundedRectPath(tagRect, radius: 14))
            ctx.strokePath()
            ctx.setFillColor(cgRGBA(0.98, 0.68, 0.22, 1.0))
            ctx.fillEllipse(in: CGRect(x: 125, y: 670, width: 8, height: 8))
            let tagFont = makeCTFont(name: "Menlo-Bold", size: 12, fallbackWeight: .bold, monospaced: true)
            drawCenteredText(
                playing ? "MEMUTAR AUDIO" : "REKAMAN SUARA",
                in: ctx,
                cx: 198,
                cy: 674,
                font: tagFont,
                color: cgRGBA(0.98, 0.80, 0.46, 0.95),
                kern: 0.8,
                capCentered: true
            )

            // Title (wrap up to 2 lines cleanly if long)
            let titleFont = makeCTFont(name: "HelveticaNeue-Bold", size: 22, fallbackWeight: .bold)
            let wrappedTitle = TextureBank.wrapTextToLines(title, font: titleFont, maxWidth: 336, maxLines: 2)
            let titleStartY: CGFloat = wrappedTitle.count > 1 ? 620.0 : 608.0
            for (idx, lineText) in wrappedTitle.enumerated() {
                drawCenteredText(
                    lineText,
                    in: ctx,
                    cx: 192,
                    cy: titleStartY - CGFloat(idx) * 28.0,
                    font: titleFont,
                    color: cgRGBA(0.97, 0.96, 0.93, 0.98),
                    kern: 0.4,
                    capCentered: true
                )
            }

            // Subtitle
            let subFont = makeCTFont(name: "HelveticaNeue-Regular", size: 16, fallbackWeight: .regular)
            let wrappedSub = TextureBank.wrapTextToLines(subtitle, font: subFont, maxWidth: 330, maxLines: 2)
            let subStartY: CGFloat = wrappedTitle.count > 1 ? 556.0 : 566.0
            for (idx, lineText) in wrappedSub.enumerated() {
                drawCenteredText(
                    lineText,
                    in: ctx,
                    cx: 192,
                    cy: subStartY - CGFloat(idx) * 22.0,
                    font: subFont,
                    color: cgRGBA(0.68, 0.76, 0.80, 0.88),
                    capCentered: true
                )
            }

            // Center card backdrop for waveform
            let waveBox = CGRect(x: 24, y: 312, width: 336, height: 196)
            ctx.setFillColor(cgRGBA(0.05, 0.07, 0.085, 0.72))
            ctx.addPath(roundedRectPath(waveBox, radius: 22))
            ctx.fillPath()
            ctx.setStrokeColor(cgRGBA(0.45, 0.58, 0.64, 0.22))
            ctx.setLineWidth(1.2)
            ctx.addPath(roundedRectPath(waveBox, radius: 22))
            ctx.strokePath()

            // Subtle horizontal center reference line
            let waveMidY: CGFloat = waveBox.midY
            ctx.setStrokeColor(cgRGBA(0.50, 0.62, 0.68, 0.16))
            ctx.setLineWidth(1.0)
            ctx.move(to: CGPoint(x: 38, y: waveMidY))
            ctx.addLine(to: CGPoint(x: 346, y: waveMidY))
            ctx.strokePath()

            // 28 glowing animated vertical waveform bars
            let barCount = 28
            let marginX: CGFloat = 42.0
            let usableW: CGFloat = CGFloat(w) - marginX * 2.0
            let stepX: CGFloat = usableW / CGFloat(barCount)
            let barW: CGFloat = max(4.5, stepX * 0.56)
            let qTime = Double(key.timeBucket) / 12.0

            for i in 0..<barCount {
                let frac = (Double(i) + 0.5) / Double(barCount)
                // Speech-like natural multi-harmonic envelope
                let env = sin(frac * Double.pi) * 0.65 + 0.35
                let baseWave = 0.28
                    + 0.42 * abs(sin(Double(i) * 0.87 + 0.6))
                    + 0.24 * abs(cos(Double(i) * 1.73 - 0.4))
                let bounce: Double
                if playing {
                    let playheadProximity = exp(-pow((frac - clampedProg) * 7.0, 2.0))
                    if let realEnergy = audioEnergy {
                        let e = pow(clamp01(realEnergy), 0.75)
                        let shimmer = 0.84 + 0.16 * sin(qTime * 8.4 + Double(i) * 0.85)
                            + 0.10 * cos(qTime * 13.0 - Double(i) * 1.25)
                        bounce = (0.32 + 0.84 * e) * shimmer + 0.40 * e * playheadProximity
                    } else {
                        let anim = 0.78 + 0.24 * sin(qTime * 6.8 + Double(i) * 0.75)
                            + 0.16 * cos(qTime * 11.2 - Double(i) * 1.15)
                        bounce = anim + 0.26 * playheadProximity * (0.5 + 0.5 * sin(qTime * 15.0 + Double(i)))
                    }
                } else {
                    bounce = 0.76
                }
                let amp = clamp(baseWave * env * bounce, 0.14, 1.0)
                let barH = CGFloat(amp * 144.0)
                let bx = marginX + CGFloat(i) * stepX + (stepX - barW) * 0.5
                let by = waveMidY - barH * 0.5
                let barRect = CGRect(x: bx, y: by, width: barW, height: barH)
                let barPath = roundedRectPath(barRect, radius: barW * 0.5)

                let isPlayed = frac <= clampedProg + 0.005
                if isPlayed {
                    // Warm amber-gold glow + bright core
                    ctx.saveGState()
                    ctx.setShadow(offset: .zero, blur: playing ? 8.0 : 4.0, color: cgRGBA(0.98, 0.66, 0.20, 0.65))
                    ctx.setFillColor(cgRGBA(0.98, 0.70, 0.26, 0.98))
                    ctx.addPath(barPath)
                    ctx.fillPath()
                    ctx.restoreGState()
                } else {
                    ctx.setFillColor(cgRGBA(0.32, 0.40, 0.45, 0.85))
                    ctx.addPath(barPath)
                    ctx.fillPath()
                }
            }

            // Progress scrubber bar
            let trackX: CGFloat = 34.0
            let trackW: CGFloat = 316.0
            let trackY: CGFloat = 252.0
            let trackH: CGFloat = 6.0
            ctx.setFillColor(cgRGBA(0.24, 0.30, 0.34, 0.90))
            ctx.addPath(roundedRectPath(CGRect(x: trackX, y: trackY, width: trackW, height: trackH), radius: 3))
            ctx.fillPath()

            let filledW = max(6.0, trackW * CGFloat(clampedProg))
            ctx.setFillColor(cgRGBA(0.96, 0.67, 0.24, 1.0))
            ctx.addPath(roundedRectPath(CGRect(x: trackX, y: trackY, width: filledW, height: trackH), radius: 3))
            ctx.fillPath()

            // Scrubber thumb
            let thumbX = trackX + trackW * CGFloat(clampedProg)
            ctx.saveGState()
            ctx.setShadow(offset: .zero, blur: 7, color: cgRGBA(0.98, 0.70, 0.24, 0.75))
            ctx.setFillColor(cgRGBA(1.0, 0.95, 0.84, 1.0))
            ctx.fillEllipse(in: CGRect(x: thumbX - 9, y: trackY + trackH * 0.5 - 9, width: 18, height: 18))
            ctx.restoreGState()

            // Elapsed / remaining timestamps
            let totalMemoSec = 28
            let curSec = Int((clampedProg * Double(totalMemoSec)).rounded())
            let remSec = max(0, totalMemoSec - curSec)
            let timeFont = makeCTFont(name: "Menlo-Regular", size: 13, fallbackWeight: .medium, monospaced: true)
            drawLeftText(
                String(format: "0:%02d", curSec),
                in: ctx,
                x: trackX,
                cy: 230,
                font: timeFont,
                color: cgRGBA(0.86, 0.88, 0.88, 0.82),
                capCentered: true
            )
            drawRightText(
                String(format: "-0:%02d", remSec),
                in: ctx,
                rightX: trackX + trackW,
                cy: 230,
                font: timeFont,
                color: cgRGBA(0.60, 0.68, 0.72, 0.80),
                capCentered: true
            )

            // Play / Pause circular button
            let btnCenter = CGPoint(x: 192, y: 146)
            let btnR: CGFloat = 42.0
            ctx.saveGState()
            ctx.setShadow(offset: CGSize(width: 0, height: -4), blur: 14, color: cgRGBA(0.96, 0.64, 0.18, 0.42))
            ctx.setFillColor(cgRGBA(0.95, 0.65, 0.22, 1.0))
            ctx.fillEllipse(in: CGRect(x: btnCenter.x - btnR, y: btnCenter.y - btnR, width: btnR * 2, height: btnR * 2))
            ctx.restoreGState()

            // Inner play or pause glyph
            ctx.setFillColor(cgRGBA(0.08, 0.10, 0.12, 1.0))
            if playing {
                let barH: CGFloat = 32.0
                let barW: CGFloat = 10.0
                ctx.addPath(roundedRectPath(CGRect(x: btnCenter.x - 14, y: btnCenter.y - barH * 0.5, width: barW, height: barH), radius: 3))
                ctx.addPath(roundedRectPath(CGRect(x: btnCenter.x + 4, y: btnCenter.y - barH * 0.5, width: barW, height: barH), radius: 3))
                ctx.fillPath()
            } else {
                let tri = CGMutablePath()
                tri.move(to: CGPoint(x: btnCenter.x - 11, y: btnCenter.y + 18))
                tri.addLine(to: CGPoint(x: btnCenter.x + 19, y: btnCenter.y))
                tri.addLine(to: CGPoint(x: btnCenter.x - 11, y: btnCenter.y - 18))
                tri.closeSubpath()
                ctx.addPath(tri)
                ctx.fillPath()
            }

            // Flanking subtle 15s skip glyphs
            let skipFont = makeCTFont(name: "HelveticaNeue-Bold", size: 15, fallbackWeight: .bold)
            drawCenteredText("-15s", in: ctx, cx: 92, cy: 146, font: skipFont, color: cgRGBA(0.65, 0.72, 0.76, 0.72), capCentered: true)
            drawCenteredText("+15s", in: ctx, cx: 292, cy: 146, font: skipFont, color: cgRGBA(0.65, 0.72, 0.76, 0.72), capCentered: true)

            // Bottom home bar indicator
            ctx.setFillColor(cgRGBA(0.92, 0.94, 0.94, 0.30))
            ctx.addPath(roundedRectPath(CGRect(x: 126, y: 20, width: 132, height: 6), radius: 3))
            ctx.fillPath()

            // Subtle glass screen rim
            ctx.setStrokeColor(cgRGBA(0.75, 0.85, 0.90, 0.15))
            ctx.setLineWidth(2.0)
            ctx.stroke(full.insetBy(dx: 1, dy: 1))

            return ctx.makeImage()!
        }

        cachedPhoneKey = key
        cachedPhoneImage = img
        return img
    }

    // MARK: - 4. Ultra-Fast Cached Subtitle + Top-Left Badge Overlay Compositor

    func compositeOverlay(into bgraBuffer: inout [UInt8], width: Int, height: Int, subtitle: String?, badge: String?) {
        guard width > 0, height > 0, bgraBuffer.count >= width * height * 4 else { return }

        let cleanSub = (subtitle ?? "").trimmingCharacters(in: .whitespacesAndNewlines)
        let cleanBadge = (badge ?? "").trimmingCharacters(in: .whitespacesAndNewlines)

        if cleanSub.isEmpty && cleanBadge.isEmpty {
            return
        }

        let key = OverlayCacheKey(width: width, height: height, subtitle: cleanSub, badge: cleanBadge)
        if cachedOverlayKey != key {
            rebuildOverlayStrips(width: width, height: height, subtitle: cleanSub, badge: cleanBadge)
            cachedOverlayKey = key
        }

        bgraBuffer.withUnsafeMutableBufferPointer { dstPtr in
            guard let dstBase = dstPtr.baseAddress else { return }

            if hasTopOverlay && topActiveMaxY > topActiveMinY {
                topStripBuf.withUnsafeBufferPointer { srcPtr in
                    guard let srcBase = srcPtr.baseAddress else { return }
                    TextureBank.blendStrip(
                        src: srcBase,
                        dst: dstBase,
                        width: width,
                        srcStartRow: topActiveMinY,
                        srcEndRow: topActiveMaxY,
                        dstOffsetY: 0
                    )
                }
            }

            if hasBotOverlay && botActiveMaxY > botActiveMinY {
                botStripBuf.withUnsafeBufferPointer { srcPtr in
                    guard let srcBase = srcPtr.baseAddress else { return }
                    TextureBank.blendStrip(
                        src: srcBase,
                        dst: dstBase,
                        width: width,
                        srcStartRow: botActiveMinY,
                        srcEndRow: botActiveMaxY,
                        dstOffsetY: botStripY
                    )
                }
            }
        }
    }

    private func rebuildOverlayStrips(width: Int, height: Int, subtitle: String, badge: String) {
        let bitmapInfo = CGImageAlphaInfo.premultipliedFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue

        // --- Top Badge Strip: y in 0 ..< topH ---
        let desiredTopH = max(1, min(height, Int((Double(height) * 0.16).rounded(.up))))
        let topBytesNeeded = width * desiredTopH * 4
        if badge.isEmpty {
            hasTopOverlay = false
            topActiveMinY = 0
            topActiveMaxY = 0
        } else {
            if topStripBuf.count != topBytesNeeded {
                topStripBuf = [UInt8](repeating: 0, count: topBytesNeeded)
            } else {
                topStripBuf.withUnsafeMutableBytes { ptr in
                    if let base = ptr.baseAddress {
                        memset(base, 0, topBytesNeeded)
                    }
                }
            }
            topStripH = desiredTopH

            autoreleasepool {
                topStripBuf.withUnsafeMutableBytes { rawBuf in
                    guard let baseAddr = rawBuf.baseAddress,
                          let ctx = CGContext(
                            data: baseAddr,
                            width: width,
                            height: desiredTopH,
                            bitsPerComponent: 8,
                            bytesPerRow: width * 4,
                            space: sharedRGBColorSpace,
                            bitmapInfo: bitmapInfo
                          ) else { return }

                    ctx.setAllowsAntialiasing(true)
                    ctx.setShouldAntialias(true)
                    ctx.setShouldSmoothFonts(true)

                    let scale = CGFloat(width) / 720.0
                    let fontSize = max(11.0, 18.0 * scale)
                    let badgeFont = makeCTFont(name: "Menlo-Bold", size: fontSize, fallbackWeight: .bold, monospaced: true)
                    let textColor = cgRGBA(0.97, 0.94, 0.87, 0.96)
                    let line = makeCTLine(badge, font: badgeFont, color: textColor, kern: 1.0 * scale)
                    let m = measureCTLine(line)

                    let padX = 16.0 * scale
                    let dotSpacing = 14.0 * scale
                    let pillW = min(CGFloat(width) * 0.78, m.width + padX * 2.0 + dotSpacing)
                    let pillH = max(fontSize * 1.95, m.ascent + m.descent + 12.0 * scale)

                    // Top-left at x = 6%, y = 7% from top of full video frame
                    let pillLeft = CGFloat(width) * 0.06
                    let topFromFrameTop = CGFloat(height) * 0.07
                    // In strip CGContext (y=0 is bottom of strip, y=desiredTopH is top of frame):
                    let pillTopCG = CGFloat(desiredTopH) - topFromFrameTop
                    let pillBottomCG = max(4.0 * scale, pillTopCG - pillH)
                    let pillRect = CGRect(x: pillLeft, y: pillBottomCG, width: pillW, height: pillH)
                    let pillPath = roundedRectPath(pillRect, radius: pillH * 0.48)

                    ctx.saveGState()
                    ctx.setShadow(offset: CGSize(width: 0, height: -2 * scale), blur: 6 * scale, color: cgRGBA(0, 0, 0, 0.35))
                    ctx.setFillColor(cgRGBA(0.055, 0.165, 0.180, 0.78))
                    ctx.addPath(pillPath)
                    ctx.fillPath()
                    ctx.restoreGState()

                    ctx.setStrokeColor(cgRGBA(0.96, 0.92, 0.84, 0.30))
                    ctx.setLineWidth(max(1.0, 1.2 * scale))
                    ctx.addPath(pillPath)
                    ctx.strokePath()

                    // Warm amber editorial indicator dot
                    let dotR = 3.5 * scale
                    let dotCx = pillRect.minX + padX + dotR
                    let dotCy = pillRect.midY
                    ctx.setFillColor(cgRGBA(0.94, 0.66, 0.28, 0.95))
                    ctx.fillEllipse(in: CGRect(x: dotCx - dotR, y: dotCy - dotR, width: dotR * 2, height: dotR * 2))

                    let textX = pillRect.minX + padX + dotSpacing
                    let textY = pillRect.midY - CTFontGetCapHeight(badgeFont) * 0.5
                    ctx.textMatrix = .identity
                    ctx.textPosition = CGPoint(x: textX, y: textY)
                    CTLineDraw(line, ctx)

                    // Track tight active row bounds for blending
                    let padRows = Int((10.0 * scale).rounded(.up))
                    let rowTop = max(0, desiredTopH - Int((pillRect.maxY).rounded(.up)) - padRows)
                    let rowBot = min(desiredTopH, desiredTopH - Int((pillRect.minY).rounded(.down)) + padRows)
                    self.topActiveMinY = rowTop
                    self.topActiveMaxY = rowBot
                }
            }
            hasTopOverlay = true
        }

        // --- Bottom Subtitle Strip: y in botY ..< height ---
        let desiredBotY = max(0, min(height - 1, Int((Double(height) * 0.68).rounded(.down))))
        let desiredBotH = height - desiredBotY
        let botBytesNeeded = width * desiredBotH * 4
        if subtitle.isEmpty {
            hasBotOverlay = false
            botActiveMinY = 0
            botActiveMaxY = 0
        } else {
            if botStripBuf.count != botBytesNeeded {
                botStripBuf = [UInt8](repeating: 0, count: botBytesNeeded)
            } else {
                botStripBuf.withUnsafeMutableBytes { ptr in
                    if let base = ptr.baseAddress {
                        memset(base, 0, botBytesNeeded)
                    }
                }
            }
            botStripY = desiredBotY
            botStripH = desiredBotH

            autoreleasepool {
                botStripBuf.withUnsafeMutableBytes { rawBuf in
                    guard let baseAddr = rawBuf.baseAddress,
                          let ctx = CGContext(
                            data: baseAddr,
                            width: width,
                            height: desiredBotH,
                            bitsPerComponent: 8,
                            bytesPerRow: width * 4,
                            space: sharedRGBColorSpace,
                            bitmapInfo: bitmapInfo
                          ) else { return }

                    ctx.setAllowsAntialiasing(true)
                    ctx.setShouldAntialias(true)
                    ctx.setShouldSmoothFonts(true)

                    let scale = CGFloat(width) / 720.0
                    var fontSize = max(14.0, 30.0 * scale)
                    let padX = 22.0 * scale
                    let padY = 12.0 * scale

                    // TikTok / Reels safe horizontal window: 9% .. 86% of width
                    let safeLeft = CGFloat(width) * 0.09
                    let safeRight = CGFloat(width) * 0.86
                    let safeCenterX = (safeLeft + safeRight) * 0.5
                    let maxPillWidth = safeRight - safeLeft
                    let maxTextWidth = max(60.0, maxPillWidth - padX * 2.0)

                    var subFont = makeCTFont(name: "HelveticaNeue-Bold", size: fontSize, fallbackWeight: .bold)
                    var lines = TextureBank.wrapTextToLines(subtitle, font: subFont, maxWidth: maxTextWidth, maxLines: 2)

                    // Gently shrink font if 2 lines still overflow horizontal safe width
                    let textColor = cgRGBA(0.99, 0.975, 0.94, 1.0)
                    var ctLines = lines.map { makeCTLine($0, font: subFont, color: textColor) }
                    var maxLineW = ctLines.map { measureCTLine($0).width }.max() ?? 0.0
                    if maxLineW > maxTextWidth && maxLineW > 1.0 {
                        let shrink = max(0.76, maxTextWidth / maxLineW)
                        fontSize *= shrink
                        subFont = makeCTFont(name: "HelveticaNeue-Bold", size: fontSize, fallbackWeight: .bold)
                        lines = TextureBank.wrapTextToLines(subtitle, font: subFont, maxWidth: maxTextWidth, maxLines: 2)
                        ctLines = lines.map { makeCTLine($0, font: subFont, color: textColor) }
                        maxLineW = ctLines.map { measureCTLine($0).width }.max() ?? 0.0
                    }

                    let lineSpacing = fontSize * 1.24
                    let lineCount = max(1, ctLines.count)
                    let textBlockH = CGFloat(lineCount - 1) * lineSpacing + fontSize * 1.12
                    let pillW = min(maxPillWidth, maxLineW + padX * 2.0)
                    let pillH = textBlockH + padY * 2.0

                    // Vertical TikTok safe zone: center around 81% from top (leaving bottom 14% completely clear!)
                    // In bottom strip CGContext, y=0 is bottom of frame (100% from top), so 81% from top is y = 0.19 * height.
                    let minBottomMargin = CGFloat(height) * 0.142
                    let desiredCenterY = CGFloat(height) * 0.19
                    var pillBottomY = desiredCenterY - pillH * 0.5
                    if pillBottomY < minBottomMargin {
                        pillBottomY = minBottomMargin
                    }
                    if pillBottomY + pillH > CGFloat(desiredBotH) - 8.0 * scale {
                        pillBottomY = max(minBottomMargin, CGFloat(desiredBotH) - 8.0 * scale - pillH)
                    }

                    let pillRect = CGRect(
                        x: safeCenterX - pillW * 0.5,
                        y: pillBottomY,
                        width: pillW,
                        height: pillH
                    )
                    let pillPath = roundedRectPath(pillRect, radius: fontSize * 0.44)

                    // Soft translucent dark coastal pill rgba(10, 22, 24, 0.72)
                    ctx.saveGState()
                    ctx.setShadow(offset: CGSize(width: 0, height: -3 * scale), blur: 10 * scale, color: cgRGBA(0, 0, 0, 0.34))
                    ctx.setFillColor(cgRGBA(10.0 / 255.0, 22.0 / 255.0, 24.0 / 255.0, 0.72))
                    ctx.addPath(pillPath)
                    ctx.fillPath()
                    ctx.restoreGState()

                    // Subtle hairline warm-ivory edge
                    ctx.setStrokeColor(cgRGBA(0.96, 0.94, 0.89, 0.14))
                    ctx.setLineWidth(max(1.0, 1.0 * scale))
                    ctx.addPath(pillPath)
                    ctx.strokePath()

                    // Draw centered lines with subtle drop shadow for razor-sharp contrast
                    ctx.saveGState()
                    ctx.setShadow(offset: CGSize(width: 0, height: -1.2 * scale), blur: 2.5 * scale, color: cgRGBA(0, 0, 0, 0.48))
                    let topCenterY = pillRect.midY + CGFloat(lineCount - 1) * lineSpacing * 0.5
                    for (idx, ctLine) in ctLines.enumerated() {
                        let m = measureCTLine(ctLine)
                        let lineCy = topCenterY - CGFloat(idx) * lineSpacing
                        let tx = safeCenterX - m.width * 0.5
                        let ty = lineCy - (m.ascent - m.descent) * 0.5
                        ctx.textMatrix = .identity
                        ctx.textPosition = CGPoint(x: tx, y: ty)
                        CTLineDraw(ctLine, ctx)
                    }
                    ctx.restoreGState()

                    let padRows = Int((14.0 * scale).rounded(.up))
                    let rowTop = max(0, desiredBotH - Int((pillRect.maxY).rounded(.up)) - padRows)
                    let rowBot = min(desiredBotH, desiredBotH - Int((pillRect.minY).rounded(.down)) + padRows)
                    self.botActiveMinY = rowTop
                    self.botActiveMaxY = rowBot
                }
            }
            hasBotOverlay = true
        }
    }

    @inline(__always)
    private static func blendStrip(
        src: UnsafePointer<UInt8>,
        dst: UnsafeMutablePointer<UInt8>,
        width: Int,
        srcStartRow: Int,
        srcEndRow: Int,
        dstOffsetY: Int
    ) {
        let rowBytes = width * 4
        for r in srcStartRow..<srcEndRow {
            let srcRow = src.advanced(by: r * rowBytes)
            let dstRow = dst.advanced(by: (dstOffsetY + r) * rowBytes)
            var idx = 0
            while idx < rowBytes {
                let sa = Int(srcRow[idx + 3])
                if sa != 0 {
                    if sa == 255 {
                        dstRow[idx]     = srcRow[idx]
                        dstRow[idx + 1] = srcRow[idx + 1]
                        dstRow[idx + 2] = srcRow[idx + 2]
                        dstRow[idx + 3] = 255
                    } else {
                        let invA = 255 - sa
                        let b = Int(srcRow[idx])     + (Int(dstRow[idx])     * invA + 127) / 255
                        let g = Int(srcRow[idx + 1]) + (Int(dstRow[idx + 1]) * invA + 127) / 255
                        let red = Int(srcRow[idx + 2]) + (Int(dstRow[idx + 2]) * invA + 127) / 255
                        let a = sa + (Int(dstRow[idx + 3]) * invA + 127) / 255
                        dstRow[idx]     = UInt8(b > 255 ? 255 : b)
                        dstRow[idx + 1] = UInt8(g > 255 ? 255 : g)
                        dstRow[idx + 2] = UInt8(red > 255 ? 255 : red)
                        dstRow[idx + 3] = UInt8(a > 255 ? 255 : a)
                    }
                }
                idx += 4
            }
        }
    }

    private static func wrapTextToLines(_ text: String, font: CTFont, maxWidth: CGFloat, maxLines: Int) -> [String] {
        let color = cgRGBA(1, 1, 1, 1)
        func widthOf(_ s: String) -> CGFloat {
            return measureCTLine(makeCTLine(s, font: font, color: color)).width
        }

        let explicitLines = text
            .replacingOccurrences(of: "\r\n", with: "\n")
            .split(separator: "\n", omittingEmptySubsequences: true)
            .map { $0.trimmingCharacters(in: .whitespaces) }
            .filter { !$0.isEmpty }

        if explicitLines.isEmpty { return [] }
        if explicitLines.count == 2 && maxLines >= 2 {
            if widthOf(explicitLines[0]) <= maxWidth && widthOf(explicitLines[1]) <= maxWidth {
                return explicitLines
            }
        }

        let joined = explicitLines.joined(separator: " ")
        if widthOf(joined) <= maxWidth || maxLines <= 1 {
            return [joined]
        }

        let words = joined.split(separator: " ").map(String.init)
        if words.count <= 1 { return [joined] }

        // Balanced 2-line split minimizing max line width while preferring clean balance
        var bestSplit = 1
        var bestScore = CGFloat.greatestFiniteMagnitude
        for split in 1..<words.count {
            let l1 = words[0..<split].joined(separator: " ")
            let l2 = words[split...].joined(separator: " ")
            let w1 = widthOf(l1)
            let w2 = widthOf(l2)
            let ov1: CGFloat = max(0.0, w1 - maxWidth)
            let ov2: CGFloat = max(0.0, w2 - maxWidth)
            let overflow: CGFloat = ov1 + ov2
            let maxW: CGFloat = max(w1, w2)
            let balancePen: CGFloat = abs(w1 - w2) * 0.35
            let score: CGFloat = maxW + balancePen + overflow * 4.0
            if score < bestScore {
                bestScore = score
                bestSplit = split
            }
        }
        return [
            words[0..<bestSplit].joined(separator: " "),
            words[bestSplit...].joined(separator: " ")
        ]
    }
}

// MARK: - Static Material Texture Bakers

private extension TextureBank {

    static func bakeWoodCounter() -> CGImage {
        let w = 512, h = 512
        let ctx = makeRGBAContext(width: w, height: h)
        guard let ptr = ctx.data?.assumingMemoryBound(to: UInt8.self) else { return ctx.makeImage()! }

        let plankCount = 5
        let plankH = Double(h) / Double(plankCount)

        for y in 0..<h {
            let plankIdx = min(plankCount - 1, Int(Double(y) / plankH))
            let localY = (Double(y) - Double(plankIdx) * plankH) / plankH
            let plankTint = (hash2D(plankIdx, 7, 101) - 0.5) * 0.08
            let seamDist = min(localY, 1.0 - localY)
            let seamShade = smoothstep(0.0, 0.045, seamDist)

            for x in 0..<w {
                let u = Double(x) / Double(w)
                let v = Double(y) / Double(h)
                let offsetX = hash2D(plankIdx, 19, 102) * 14.0

                // Elongated warm timber grain fibers
                let warp = fbm2D(u * 3.5 + offsetX, v * 12.0, 103, octaves: 3) * 1.8
                let ring = sin((v * 46.0 + warp * 5.2 + Double(plankIdx) * 3.1))
                let grain = 0.5 + 0.5 * ring
                let fineFiber = fbm2D(u * 24.0 + offsetX, v * 92.0, 104, octaves: 2)

                // Subtle counter moisture sheen / darker damp rings near counter middle
                let d1 = hypot((u - 0.48) * 1.15, (v - 0.52) * 1.35)
                let dampPatch = (1.0 - smoothstep(0.14, 0.34, d1)) * 0.14
                let ringEdge = exp(-pow((d1 - 0.21) * 28.0, 2.0)) * 0.08

                let tone = 0.78 + grain * 0.16 + (fineFiber - 0.5) * 0.12 + plankTint - dampPatch - ringEdge
                let r = clamp01(0.36 * tone * (0.28 + 0.72 * seamShade))
                let g = clamp01(0.225 * tone * (0.26 + 0.74 * seamShade))
                let b = clamp01(0.135 * tone * (0.25 + 0.75 * seamShade))

                let idx = (y * w + x) * 4
                ptr[idx]     = toByte(r)
                ptr[idx + 1] = toByte(g)
                ptr[idx + 2] = toByte(b)
                ptr[idx + 3] = 255
            }
        }

        // Scratches from sliding jerrycans & copper plate wear
        var rng = SplitMix64(seed: 0xC0FFEE01)
        ctx.setLineCap(.round)
        for _ in 0..<55 {
            let x0 = CGFloat(rng.range(10, 502))
            let y0 = CGFloat(rng.range(10, 502))
            let len = CGFloat(rng.range(24, 130))
            let ang = CGFloat(rng.range(-0.22, 0.22))
            ctx.setStrokeColor(cgRGBA(0.62, 0.48, 0.33, rng.range(0.08, 0.22)))
            ctx.setLineWidth(CGFloat(rng.range(0.7, 1.8)))
            ctx.move(to: CGPoint(x: x0, y: y0))
            ctx.addLine(to: CGPoint(x: x0 + cos(ang) * len, y: y0 + sin(ang) * len))
            ctx.strokePath()
        }

        // Subtle counter moisture sheen highlight near work area
        if let sheen = CGGradient(
            colorsSpace: sharedRGBColorSpace,
            colors: [cgRGBA(0.86, 0.78, 0.68, 0.11), cgRGBA(0.86, 0.78, 0.68, 0.0)] as CFArray,
            locations: [0.0, 1.0]
        ) {
            ctx.drawRadialGradient(
                sheen,
                startCenter: CGPoint(x: 256, y: 245),
                startRadius: 12,
                endCenter: CGPoint(x: 256, y: 245),
                endRadius: 148,
                options: []
            )
        }

        return ctx.makeImage()!
    }

    static func bakeWoodBench() -> CGImage {
        let w = 512, h = 512
        let ctx = makeRGBAContext(width: w, height: h)
        guard let ptr = ctx.data?.assumingMemoryBound(to: UInt8.self) else { return ctx.makeImage()! }

        let plankCount = 4
        let plankH = Double(h) / Double(plankCount)

        for y in 0..<h {
            let plankIdx = min(plankCount - 1, Int(Double(y) / plankH))
            let localY = (Double(y) - Double(plankIdx) * plankH) / plankH
            let plankVar = (hash2D(plankIdx, 3, 201) - 0.5) * 0.09
            let seam = smoothstep(0.0, 0.04, min(localY, 1.0 - localY))

            for x in 0..<w {
                let u = Double(x) / Double(w)
                let v = Double(y) / Double(h)
                let ox = hash2D(plankIdx, 11, 202) * 9.0
                let warp = fbm2D(u * 4.0 + ox, v * 10.0, 203, octaves: 3)
                let grain = 0.5 + 0.5 * sin(v * 52.0 + warp * 8.0 + Double(plankIdx) * 2.1)
                let dryCracks = pow(fbm2D(u * 18.0 + ox, v * 84.0, 204, octaves: 2), 2.4)
                let saltBleach = smoothstep(0.55, 0.88, fbm2D(u * 6.0, v * 6.0, 205, octaves: 3))

                // Sun-bleached silvery coastal driftwood + warm pale timber
                var r = lerp(0.56, 0.72, grain) + plankVar - dryCracks * 0.14
                var g = lerp(0.51, 0.66, grain) + plankVar * 0.9 - dryCracks * 0.14
                var b = lerp(0.45, 0.58, grain) + plankVar * 0.8 - dryCracks * 0.12

                r = lerp(r, 0.80, saltBleach * 0.42) * (0.24 + 0.76 * seam)
                g = lerp(g, 0.78, saltBleach * 0.42) * (0.24 + 0.76 * seam)
                b = lerp(b, 0.74, saltBleach * 0.42) * (0.24 + 0.76 * seam)

                let idx = (y * w + x) * 4
                ptr[idx]     = toByte(clamp01(r))
                ptr[idx + 1] = toByte(clamp01(g))
                ptr[idx + 2] = toByte(clamp01(b))
                ptr[idx + 3] = 255
            }
        }

        // Rusted coastal nail heads at plank ends
        for p in 0..<plankCount {
            let cy = CGFloat((Double(p) + 0.5) * plankH)
            for nx in [36.0, 476.0] {
                ctx.setFillColor(cgRGBA(0.32, 0.23, 0.18, 0.72))
                ctx.fillEllipse(in: CGRect(x: CGFloat(nx) - 4.5, y: cy - 4.5, width: 9, height: 9))
                ctx.setFillColor(cgRGBA(0.44, 0.27, 0.17, 0.35))
                ctx.fillEllipse(in: CGRect(x: CGFloat(nx) - 7.5, y: cy - 7.5, width: 15, height: 15))
            }
        }
        return ctx.makeImage()!
    }

    static func bakeWoodTealKiosk() -> CGImage {
        let w = 512, h = 512
        let ctx = makeRGBAContext(width: w, height: h)
        guard let ptr = ctx.data?.assumingMemoryBound(to: UInt8.self) else { return ctx.makeImage()! }

        let plankCount = 6
        let plankW = Double(w) / Double(plankCount)

        for y in 0..<h {
            let v = Double(y) / Double(h) // 0 = top of image, 1 = bottom of image
            for x in 0..<w {
                let u = Double(x) / Double(w)
                let plankIdx = min(plankCount - 1, Int(Double(x) / plankW))
                let localX = (Double(x) - Double(plankIdx) * plankW) / plankW
                let seam = smoothstep(0.0, 0.05, min(localX, 1.0 - localX))
                let oy = hash2D(plankIdx, 5, 301) * 11.0

                // Vertical wood grain underneath
                let grain = fbm2D(u * 55.0, v * 8.0 + oy, 302, octaves: 3)
                let woodR = 0.42 + grain * 0.15
                let woodG = 0.32 + grain * 0.11
                let woodB = 0.22 + grain * 0.08

                // Weathered Pulau Lamat turquoise/toska paint
                let paintVar = fbm2D(u * 5.0 + Double(plankIdx) * 0.7, v * 5.0, 303, octaves: 3)
                let sunFade = smoothstep(0.0, 0.65, 1.0 - v) * 0.12
                let tealR = 0.18 + paintVar * 0.11 + sunFade * 0.6
                let tealG = 0.49 + paintVar * 0.14 + sunFade * 0.4
                let tealB = 0.49 + paintVar * 0.13 + sunFade * 0.35

                // Peeling paint mask: stronger peeling near vertical plank edges & lower skirt
                let edgeBias = (1.0 - smoothstep(0.0, 0.16, min(localX, 1.0 - localX))) * 0.30
                let bottomWear = smoothstep(0.62, 0.98, v) * 0.22
                let peelNoise = fbm2D(u * 11.0, v * 11.0, 304, octaves: 3) + edgeBias + bottomWear
                let paintCover = 1.0 - smoothstep(0.68, 0.76, peelNoise)

                // Slight pale paint-chip lip right at peel boundary
                let chipLip = exp(-pow((peelNoise - 0.72) * 24.0, 2.0)) * 0.12

                var r = lerp(woodR, tealR, paintCover) + chipLip
                var g = lerp(woodG, tealG, paintCover) + chipLip
                var b = lerp(woodB, tealB, paintCover) + chipLip

                // Coastal chalk-white salt dust clinging near lower 30% & crevices
                let saltMask = smoothstep(0.56, 0.96, v) * smoothstep(0.36, 0.78, fbm2D(u * 14.0, v * 14.0, 305, octaves: 3))
                r = lerp(r, 0.90, saltMask * 0.48)
                g = lerp(g, 0.91, saltMask * 0.48)
                b = lerp(b, 0.89, saltMask * 0.48)

                let shade = 0.32 + 0.68 * seam
                let idx = (y * w + x) * 4
                ptr[idx]     = toByte(clamp01(r * shade))
                ptr[idx + 1] = toByte(clamp01(g * shade))
                ptr[idx + 2] = toByte(clamp01(b * shade))
                ptr[idx + 3] = 255
            }
        }
        return ctx.makeImage()!
    }

    static func bakeBambooRoof() -> CGImage {
        let w = 256, h = 256
        let ctx = makeRGBAContext(width: w, height: h)
        guard let ptr = ctx.data?.assumingMemoryBound(to: UInt8.self) else { return ctx.makeImage()! }

        let strips = 8.0
        for y in 0..<h {
            let v = Double(y) / Double(h)
            for x in 0..<w {
                let u = Double(x) / Double(w)
                let gx = u * strips
                let gy = v * strips
                let cx = Int(floor(gx))
                let cy = Int(floor(gy))
                let fx = gx - floor(gx)
                let fy = gy - floor(gy)

                let horizOver = ((cx + cy) & 1) == 0
                let along = horizOver ? fx : fy
                let across = horizOver ? fy : fx

                // Rounded bamboo slat cross-section + shadow near crossings
                let profile = sin(across * Double.pi)
                let crossShadow = 0.55 + 0.45 * sin(along * Double.pi)
                let gap = smoothstep(0.0, 0.08, min(across, 1.0 - across))
                let fiber = fbm2D(horizOver ? u * 10.0 : u * 48.0, horizOver ? v * 48.0 : v * 10.0, 401, octaves: 2)
                let slatVar = (hash2D(horizOver ? cy : cx, horizOver ? 1 : 2, 402) - 0.5) * 0.14

                let lit = (0.58 + 0.42 * profile) * crossShadow * (0.28 + 0.72 * gap)
                let r = clamp01((0.55 + slatVar + (fiber - 0.5) * 0.12) * lit)
                let g = clamp01((0.40 + slatVar * 0.8 + (fiber - 0.5) * 0.10) * lit)
                let b = clamp01((0.23 + slatVar * 0.5 + (fiber - 0.5) * 0.07) * lit)

                let idx = (y * w + x) * 4
                ptr[idx]     = toByte(r)
                ptr[idx + 1] = toByte(g)
                ptr[idx + 2] = toByte(b)
                ptr[idx + 3] = 255
            }
        }
        return ctx.makeImage()!
    }

    static func bakeSaltCrystal() -> CGImage {
        let w = 512, h = 512
        let ctx = makeRGBAContext(width: w, height: h)
        guard let ptr = ctx.data?.assumingMemoryBound(to: UInt8.self) else { return ctx.makeImage()! }

        for y in 0..<h {
            let v = Double(y) / Double(h)
            for x in 0..<w {
                let u = Double(x) / Double(w)
                // Terraced evaporation pan crust ridges
                let baseField = fbm2D(u * 5.0, v * 5.0, 501, octaves: 3)
                let terrace = sin(baseField * 18.0 + u * 6.0)
                let ridge = smoothstep(-0.35, 0.75, terrace)
                let fineCrust = fbm2D(u * 26.0, v * 26.0, 502, octaves: 3)
                let micro = hash2D(x, y, 503)

                // Cool coastal shadow in troughs, warm dazzling ivory on crystal crests
                var r = lerp(0.84, 0.985, ridge) + (fineCrust - 0.5) * 0.07
                var g = lerp(0.885, 0.985, ridge) + (fineCrust - 0.5) * 0.06
                var b = lerp(0.905, 0.970, ridge) + (fineCrust - 0.5) * 0.05

                if micro > 0.986 {
                    // Sparkling micro-crystal glint
                    r = 1.0; g = 1.0; b = 1.0
                }

                let idx = (y * w + x) * 4
                ptr[idx]     = toByte(clamp01(r))
                ptr[idx + 1] = toByte(clamp01(g))
                ptr[idx + 2] = toByte(clamp01(b))
                ptr[idx + 3] = 255
            }
        }

        // Crisp crystalline micro-facets catching tropical coastal sunlight
        var rng = SplitMix64(seed: 0x5A17C0DE)
        for _ in 0..<240 {
            let cx = CGFloat(rng.range(6, 506))
            let cy = CGFloat(rng.range(6, 506))
            let sz = CGFloat(rng.range(2.5, 9.0))
            let bright = rng.nextDouble() > 0.32
            if bright {
                ctx.setFillColor(cgRGBA(1.0, 0.995, 0.98, rng.range(0.35, 0.85)))
            } else {
                ctx.setFillColor(cgRGBA(0.76, 0.84, 0.87, rng.range(0.18, 0.42)))
            }
            let p = CGMutablePath()
            p.move(to: CGPoint(x: cx, y: cy + sz))
            p.addLine(to: CGPoint(x: cx + sz * 0.85, y: cy))
            p.addLine(to: CGPoint(x: cx, y: cy - sz * 0.75))
            p.addLine(to: CGPoint(x: cx - sz * 0.85, y: cy))
            p.closeSubpath()
            ctx.addPath(p)
            ctx.fillPath()
        }

        return ctx.makeImage()!
    }

    static func bakeCopperPlate() -> CGImage {
        let w = 512, h = 512
        let ctx = makeRGBAContext(width: w, height: h)
        guard let ptr = ctx.data?.assumingMemoryBound(to: UInt8.self) else { return ctx.makeImage()! }

        for y in 0..<h {
            let v = Double(y) / Double(h)
            for x in 0..<w {
                let u = Double(x) / Double(w)
                let dx = u - 0.5
                let dy = v - 0.5
                let distCenter = hypot(dx * 1.05, dy * 0.92)

                // Aged oxidized copper base
                let metalNoise = fbm2D(u * 10.0, v * 10.0, 601, octaves: 3)
                let brush = valueNoise2D(u * 55.0, v * 8.0, 602)
                var r = 0.52 + (metalNoise - 0.5) * 0.14 + (brush - 0.5) * 0.05
                var g = 0.28 + (metalNoise - 0.5) * 0.09 + (brush - 0.5) * 0.03
                var b = 0.17 + (metalNoise - 0.5) * 0.06 + (brush - 0.5) * 0.02

                // Verdigris oxidized green-turquoise patina around edges & organic blotches
                let borderFactor = smoothstep(0.24, 0.56, distCenter)
                let patinaField = fbm2D(u * 8.5, v * 8.5, 603, octaves: 3) * 0.65 + borderFactor * 0.58
                let patina = smoothstep(0.56, 0.84, patinaField)
                r = lerp(r, 0.28, patina * 0.82)
                g = lerp(g, 0.60, patina * 0.85)
                b = lerp(b, 0.52, patina * 0.82)

                // Worn warm burnished palm-center polish (oval palm + gentle upper finger-touch warmth)
                let palmDist = hypot((u - 0.50) * 1.32, (v - 0.54) * 1.18)
                let fingerDist = hypot((u - 0.50) * 1.15, (v - 0.34) * 1.65)
                let palmPolish = max(1.0 - smoothstep(0.10, 0.32, palmDist), (1.0 - smoothstep(0.08, 0.24, fingerDist)) * 0.72)
                r = lerp(r, 0.86, palmPolish * 0.72)
                g = lerp(g, 0.56, palmPolish * 0.68)
                b = lerp(b, 0.36, palmPolish * 0.60)

                // Outer beveled frame darkening
                let edgeDist = min(min(u, 1.0 - u), min(v, 1.0 - v))
                let bevel = smoothstep(0.0, 0.032, edgeDist)
                let ridgeHighlight = exp(-pow((edgeDist - 0.036) * 90.0, 2.0)) * 0.18

                let idx = (y * w + x) * 4
                ptr[idx]     = toByte(clamp01(r * (0.45 + 0.55 * bevel) + ridgeHighlight))
                ptr[idx + 1] = toByte(clamp01(g * (0.45 + 0.55 * bevel) + ridgeHighlight * 0.75))
                ptr[idx + 2] = toByte(clamp01(b * (0.45 + 0.55 * bevel) + ridgeHighlight * 0.55))
                ptr[idx + 3] = 255
            }
        }

        // Scratched metallic edges & subtle micro-scuffs
        var rng = SplitMix64(seed: 0xC099E201)
        for _ in 0..<70 {
            let x0 = CGFloat(rng.range(16, 496))
            let y0 = CGFloat(rng.range(16, 496))
            let len = CGFloat(rng.range(10, 56))
            let ang = CGFloat(rng.range(0, Double.pi * 2.0))
            ctx.setStrokeColor(cgRGBA(0.92, 0.72, 0.52, rng.range(0.08, 0.24)))
            ctx.setLineWidth(CGFloat(rng.range(0.6, 1.5)))
            ctx.move(to: CGPoint(x: x0, y: y0))
            ctx.addLine(to: CGPoint(x: x0 + cos(ang) * len, y: y0 + sin(ang) * len))
            ctx.strokePath()
        }

        // Four oxidized corner rivets
        for (rx, ry) in [(40.0, 40.0), (472.0, 40.0), (40.0, 472.0), (472.0, 472.0)] {
            ctx.setFillColor(cgRGBA(0.24, 0.54, 0.47, 0.55))
            ctx.fillEllipse(in: CGRect(x: CGFloat(rx) - 15, y: CGFloat(ry) - 15, width: 30, height: 30))
            ctx.setFillColor(cgRGBA(0.35, 0.20, 0.12, 0.95))
            ctx.fillEllipse(in: CGRect(x: CGFloat(rx) - 9, y: CGFloat(ry) - 9, width: 18, height: 18))
            ctx.setFillColor(cgRGBA(0.84, 0.60, 0.42, 0.75))
            ctx.fillEllipse(in: CGRect(x: CGFloat(rx) - 5, y: CGFloat(ry) + 1, width: 6, height: 5))
        }

        return ctx.makeImage()!
    }

    static func bakeBrassMetal() -> CGImage {
        let w = 256, h = 256
        let ctx = makeRGBAContext(width: w, height: h)
        guard let ptr = ctx.data?.assumingMemoryBound(to: UInt8.self) else { return ctx.makeImage()! }

        for y in 0..<h {
            let v = Double(y) / Double(h)
            for x in 0..<w {
                let u = Double(x) / Double(w)
                let brush = valueNoise2D(u * 7.0, v * 110.0, 701)
                let tarnish = smoothstep(0.45, 0.82, fbm2D(u * 6.0, v * 6.0, 702, octaves: 3))
                let sheen = 0.85 + 0.15 * sin((u + v * 0.4) * Double.pi * 2.0)

                var r = (0.74 + (brush - 0.5) * 0.10) * sheen
                var g = (0.60 + (brush - 0.5) * 0.08) * sheen
                var b = (0.29 + (brush - 0.5) * 0.05) * sheen

                r = lerp(r, 0.40, tarnish * 0.55)
                g = lerp(g, 0.34, tarnish * 0.55)
                b = lerp(b, 0.18, tarnish * 0.55)

                let idx = (y * w + x) * 4
                ptr[idx]     = toByte(clamp01(r))
                ptr[idx + 1] = toByte(clamp01(g))
                ptr[idx + 2] = toByte(clamp01(b))
                ptr[idx + 3] = 255
            }
        }
        return ctx.makeImage()!
    }

    static func bakeJerrycanYellow() -> CGImage {
        let w = 512, h = 512
        let ctx = makeRGBAContext(width: w, height: h)
        guard let ptr = ctx.data?.assumingMemoryBound(to: UInt8.self) else { return ctx.makeImage()! }

        for y in 0..<h {
            let v = Double(y) / Double(h) // 0 top, 1 bottom
            let rib = sin(v * Double.pi * 10.0) * 0.03
            for x in 0..<w {
                let u = Double(x) / Double(w)
                let grain = fbm2D(u * 18.0, v * 18.0, 801, octaves: 2)
                let grime = fbm2D(u * 7.0, v * 7.0, 802, octaves: 3)
                let sunFade = (1.0 - v) * 0.06

                // Dusty coastal mustard-yellow HDPE plastic
                var r = 0.82 + sunFade + rib + (grain - 0.5) * 0.05 - grime * 0.08
                var g = 0.63 + sunFade * 0.9 + rib + (grain - 0.5) * 0.05 - grime * 0.09
                var b = 0.16 + sunFade * 0.6 + (grain - 0.5) * 0.03

                // Chalky salt scuffs near lower body & edges
                let saltDust = smoothstep(0.54, 0.95, v) * smoothstep(0.42, 0.78, fbm2D(u * 12.0, v * 12.0, 803, octaves: 3))
                r = lerp(r, 0.88, saltDust * 0.44)
                g = lerp(g, 0.87, saltDust * 0.44)
                b = lerp(b, 0.82, saltDust * 0.44)

                let idx = (y * w + x) * 4
                ptr[idx]     = toByte(clamp01(r))
                ptr[idx + 1] = toByte(clamp01(g))
                ptr[idx + 2] = toByte(clamp01(b))
                ptr[idx + 3] = 255
            }
        }

        // Scuff marks & matte drag scratches
        var rng = SplitMix64(seed: 0x7E227C01)
        for _ in 0..<85 {
            let x0 = CGFloat(rng.range(12, 500))
            let y0 = CGFloat(rng.range(12, 420))
            let len = CGFloat(rng.range(12, 62))
            let ang = CGFloat(rng.range(-0.6, 0.6))
            let pale = rng.nextDouble() > 0.35
            ctx.setStrokeColor(pale ? cgRGBA(0.92, 0.89, 0.78, rng.range(0.14, 0.32)) : cgRGBA(0.45, 0.35, 0.12, rng.range(0.10, 0.22)))
            ctx.setLineWidth(CGFloat(rng.range(1.0, 3.0)))
            ctx.move(to: CGPoint(x: x0, y: y0))
            ctx.addLine(to: CGPoint(x: x0 + cos(ang) * len, y: y0 + sin(ang) * len))
            ctx.strokePath()
        }
        return ctx.makeImage()!
    }

    static func bakeClothIndigo() -> CGImage {
        let w = 512, h = 512
        let ctx = makeRGBAContext(width: w, height: h)
        guard let ptr = ctx.data?.assumingMemoryBound(to: UInt8.self) else { return ctx.makeImage()! }

        for y in 0..<h {
            let v = Double(y) / Double(h)
            for x in 0..<w {
                let u = Double(x) / Double(w)
                // Diagonal denim twill weave
                let twill = ((x + y) % 4 == 0) ? 1.0 : 0.0
                let warp = sin(Double(x) * 1.57) * 0.5 + 0.5
                let weft = sin(Double(y) * 1.57) * 0.5 + 0.5
                let fade = fbm2D(u * 4.5, v * 4.5, 901, octaves: 3)
                let crease = sin((u * 3.8 + v * 2.2) * Double.pi + fade * 2.4) * 0.045

                let baseR = 0.19 + fade * 0.09 + crease
                let baseG = 0.28 + fade * 0.10 + crease
                let baseB = 0.39 + fade * 0.11 + crease

                let threadLight = twill * 0.08 + (warp * 0.025 + weft * 0.02)
                let idx = (y * w + x) * 4
                ptr[idx]     = toByte(clamp01(baseR + threadLight * 0.95))
                ptr[idx + 1] = toByte(clamp01(baseG + threadLight * 0.95))
                ptr[idx + 2] = toByte(clamp01(baseB + threadLight * 0.85))
                ptr[idx + 3] = 255
            }
        }
        return ctx.makeImage()!
    }

    static func bakeClothOrangePatch() -> CGImage {
        let w = 256, h = 256
        let ctx = makeRGBAContext(width: w, height: h)
        guard let ptr = ctx.data?.assumingMemoryBound(to: UInt8.self) else { return ctx.makeImage()! }

        // Woven burnt-orange fabric with narrow worn indigo cloth peek around outer 14px
        let margin = 14
        for y in 0..<h {
            let v = Double(y) / Double(h)
            for x in 0..<w {
                let u = Double(x) / Double(w)
                let weave = (((x / 2) + (y / 2)) & 1) == 0 ? 0.045 : -0.035
                let slub = (fbm2D(u * 14.0, v * 14.0, 951, octaves: 2) - 0.5) * 0.10
                let edgeJitter = Int((valueNoise2D(u * 20.0, v * 20.0, 952) - 0.5) * 3.0)
                let inPatch = x >= margin + edgeJitter && x < w - margin + edgeJitter
                    && y >= margin + edgeJitter && y < h - margin + edgeJitter

                let r: Double
                let g: Double
                let b: Double
                if inPatch {
                    r = 0.78 + weave + slub
                    g = 0.34 + weave * 0.7 + slub * 0.7
                    b = 0.15 + weave * 0.4 + slub * 0.4
                } else {
                    // Indigo shirt fabric peeking right outside the sewn patch edge
                    r = 0.19 + weave * 0.5
                    g = 0.28 + weave * 0.5
                    b = 0.39 + weave * 0.5
                }

                let idx = (y * w + x) * 4
                ptr[idx]     = toByte(clamp01(r))
                ptr[idx + 1] = toByte(clamp01(g))
                ptr[idx + 2] = toByte(clamp01(b))
                ptr[idx + 3] = 255
            }
        }

        // Subtle shadow around patch perimeter
        let patchRect = CGRect(x: 15, y: 15, width: 226, height: 226)
        ctx.setStrokeColor(cgRGBA(0.18, 0.10, 0.06, 0.45))
        ctx.setLineWidth(3.0)
        ctx.stroke(patchRect)

        // Visible hand-stitched cream cross-stitches (X) marching around ALL 4 edges!
        func drawCrossStitch(cx: CGFloat, cy: CGFloat, size: CGFloat, jitter: CGFloat) {
            // Tiny dark stitch shadow
            ctx.setStrokeColor(cgRGBA(0.28, 0.11, 0.04, 0.55))
            ctx.setLineWidth(4.0)
            ctx.setLineCap(.round)
            ctx.move(to: CGPoint(x: cx - size + 1, y: cy - size - 1))
            ctx.addLine(to: CGPoint(x: cx + size + 1, y: cy + size - 1))
            ctx.move(to: CGPoint(x: cx - size + 1, y: cy + size - 1))
            ctx.addLine(to: CGPoint(x: cx + size + 1, y: cy - size - 1))
            ctx.strokePath()

            // Warm cream hand-sewn thread
            ctx.setStrokeColor(cgRGBA(0.96, 0.91, 0.80, 0.98))
            ctx.setLineWidth(2.8)
            ctx.move(to: CGPoint(x: cx - size, y: cy - size + jitter))
            ctx.addLine(to: CGPoint(x: cx + size, y: cy + size - jitter))
            ctx.move(to: CGPoint(x: cx - size, y: cy + size + jitter))
            ctx.addLine(to: CGPoint(x: cx + size, y: cy - size - jitter))
            ctx.strokePath()
        }

        var rng = SplitMix64(seed: 0x5717C401)
        let inset: CGFloat = 20.0
        let count = 9
        let step = (CGFloat(w) - inset * 2.0) / CGFloat(count - 1)
        let sSize: CGFloat = 7.2

        for i in 0..<count {
            let pos = inset + CGFloat(i) * step
            // Bottom & top edges
            drawCrossStitch(cx: pos, cy: inset, size: sSize, jitter: CGFloat(rng.range(-1.0, 1.0)))
            drawCrossStitch(cx: pos, cy: CGFloat(h) - inset, size: sSize, jitter: CGFloat(rng.range(-1.0, 1.0)))
            // Left & right edges (skip corners already drawn)
            if i > 0 && i < count - 1 {
                drawCrossStitch(cx: inset, cy: pos, size: sSize, jitter: CGFloat(rng.range(-1.0, 1.0)))
                drawCrossStitch(cx: CGFloat(w) - inset, cy: pos, size: sSize, jitter: CGFloat(rng.range(-1.0, 1.0)))
            }
        }

        return ctx.makeImage()!
    }

    static func bakeClothRust() -> CGImage {
        let w = 512, h = 512
        let ctx = makeRGBAContext(width: w, height: h)
        guard let ptr = ctx.data?.assumingMemoryBound(to: UInt8.self) else { return ctx.makeImage()! }

        for y in 0..<h {
            let v = Double(y) / Double(h)
            let rowSlub = (hash2D(y / 2, 13, 1001) - 0.5) * 0.045
            for x in 0..<w {
                let u = Double(x) / Double(w)
                let colSlub = (hash2D(x / 2, 29, 1002) - 0.5) * 0.045
                let basket = (((x / 2) + (y / 2)) & 1) == 0 ? 0.025 : -0.025
                let wash = fbm2D(u * 5.0, v * 5.0, 1003, octaves: 3)
                let crease = sin((u * 2.5 - v * 3.5) * Double.pi + wash * 2.0) * 0.035

                // Warm terracotta / bata Indonesian linen-cotton
                let r = 0.65 + (wash - 0.5) * 0.11 + rowSlub + colSlub + basket + crease
                let g = 0.30 + (wash - 0.5) * 0.07 + (rowSlub + colSlub) * 0.7 + basket * 0.7 + crease * 0.7
                let b = 0.20 + (wash - 0.5) * 0.05 + (rowSlub + colSlub) * 0.5 + basket * 0.5 + crease * 0.5

                let idx = (y * w + x) * 4
                ptr[idx]     = toByte(clamp01(r))
                ptr[idx + 1] = toByte(clamp01(g))
                ptr[idx + 2] = toByte(clamp01(b))
                ptr[idx + 3] = 255
            }
        }
        return ctx.makeImage()!
    }

    static func bakeClothGreenApron() -> CGImage {
        let w = 256, h = 256
        let ctx = makeRGBAContext(width: w, height: h)
        guard let ptr = ctx.data?.assumingMemoryBound(to: UInt8.self) else { return ctx.makeImage()! }

        for y in 0..<h {
            let v = Double(y) / Double(h)
            for x in 0..<w {
                let u = Double(x) / Double(w)
                let duck = (((x % 3 == 0) ? 0.03 : 0.0) + ((y % 3 == 0) ? -0.02 : 0.015))
                let wear = fbm2D(u * 7.0, v * 7.0, 1101, octaves: 3)
                let damp = smoothstep(0.65, 0.98, v) * 0.08

                let r = 0.34 + (wear - 0.5) * 0.08 + duck - damp
                let g = 0.45 + (wear - 0.5) * 0.09 + duck - damp * 0.8
                let b = 0.36 + (wear - 0.5) * 0.07 + duck - damp * 0.8

                let idx = (y * w + x) * 4
                ptr[idx]     = toByte(clamp01(r))
                ptr[idx + 1] = toByte(clamp01(g))
                ptr[idx + 2] = toByte(clamp01(b))
                ptr[idx + 3] = 255
            }
        }
        // Subtle stitched utility pocket top seam across lower half
        ctx.setStrokeColor(cgRGBA(0.76, 0.80, 0.72, 0.55))
        ctx.setLineWidth(1.5)
        ctx.setLineDash(phase: 0, lengths: [6, 4])
        ctx.move(to: CGPoint(x: 24, y: 108))
        ctx.addLine(to: CGPoint(x: 232, y: 108))
        ctx.strokePath()
        return ctx.makeImage()!
    }

    static func bakeBusVinylTeal() -> CGImage {
        let w = 512, h = 512
        let ctx = makeRGBAContext(width: w, height: h)
        guard let ptr = ctx.data?.assumingMemoryBound(to: UInt8.self) else { return ctx.makeImage()! }

        for y in 0..<h {
            let v = Double(y) / Double(h)
            for x in 0..<w {
                let u = Double(x) / Double(w)
                // Pebbled vintage vinyl leatherette grain + subtle vertical seat pleats
                let pebble = valueNoise2D(u * 130.0, v * 130.0, 1201)
                let pleat = 0.5 + 0.5 * cos(u * Double.pi * 8.0)
                let pleatShadow = 0.82 + 0.18 * pow(pleat, 0.45)
                let wear = smoothstep(0.55, 0.88, fbm2D(u * 6.0, v * 6.0, 1202, octaves: 3))

                var r = (0.095 + pebble * 0.032) * pleatShadow
                var g = (0.285 + pebble * 0.048) * pleatShadow
                var b = (0.310 + pebble * 0.052) * pleatShadow

                // Subtle faded scuffs along worn raised ridges
                let scuff = wear * pleat * 0.16
                r = lerp(r, 0.34, scuff)
                g = lerp(g, 0.48, scuff)
                b = lerp(b, 0.50, scuff)

                let idx = (y * w + x) * 4
                ptr[idx]     = toByte(clamp01(r))
                ptr[idx + 1] = toByte(clamp01(g))
                ptr[idx + 2] = toByte(clamp01(b))
                ptr[idx + 3] = 255
            }
        }
        return ctx.makeImage()!
    }

    static func bakeBananaLeaf() -> CGImage {
        let w = 512, h = 512
        let ctx = makeRGBAContext(width: w, height: h)
        guard let ptr = ctx.data?.assumingMemoryBound(to: UInt8.self) else { return ctx.makeImage()! }

        for y in 0..<h {
            let v = Double(y) / Double(h)
            for x in 0..<w {
                let u = Double(x) / Double(w)
                let dx = abs(u - 0.5)
                // Parallel diagonal lateral banana-leaf ribs branching from central midrib
                let ribCoord = (v * 34.0 - dx * 14.0) * Double.pi * 2.0
                let rib = 0.5 + 0.5 * sin(ribCoord)
                let fineVein = 0.5 + 0.5 * sin(ribCoord * 4.0)
                let sheen = 0.88 + 0.14 * sin(u * Double.pi) * (0.6 + 0.4 * fbm2D(u * 5.0, v * 5.0, 1301, octaves: 2))

                var r = (0.16 + rib * 0.07 + fineVein * 0.025) * sheen
                var g = (0.43 + rib * 0.13 + fineVein * 0.040) * sheen
                var b = (0.14 + rib * 0.04 + fineVein * 0.015) * sheen

                // Lighter tropical yellow-green central midrib
                let midribWidth = 0.028 * (0.45 + 0.55 * v)
                let midribMask = 1.0 - smoothstep(midribWidth * 0.4, midribWidth, dx)
                r = lerp(r, 0.50, midribMask * 0.85)
                g = lerp(g, 0.69, midribMask * 0.85)
                b = lerp(b, 0.28, midribMask * 0.85)

                let idx = (y * w + x) * 4
                ptr[idx]     = toByte(clamp01(r))
                ptr[idx + 1] = toByte(clamp01(g))
                ptr[idx + 2] = toByte(clamp01(b))
                ptr[idx + 3] = 255
            }
        }
        return ctx.makeImage()!
    }

    // MARK: - MediaPipe Canonical Face UV Skin Textures
    // Verified against canonical_face_model.obj ModelIO->SceneKit UV mapping:
    // CGContext coordinates (x = u * 512, y = vt_y * 512) map directly to OBJ vt=(u, vt_y):
    // Forehead: (0.50, 0.89), Brows: R(0.23..0.44, 0.70..0.745), L(0.56..0.77, 0.70..0.745),
    // Eyes: R(0.28..0.42, 0.618), L(0.58..0.72, 0.618), Nose: (0.50, 0.453),
    // Cheeks: (0.31, 0.44) & (0.69, 0.44), Lips: (0.38..0.62, 0.27..0.345), Chin: (0.50, 0.046).

    static func bakeSkinSari() -> CGImage {
        return bakeCanonicalFaceSkin(
            baseRGB: (0.785, 0.575, 0.435),
            shadowRGB: (0.620, 0.415, 0.305),
            cheekRGB: (0.840, 0.480, 0.405),
            cheekAlpha: 0.24,
            lipRGB: (0.755, 0.415, 0.390),
            browRGB: (0.205, 0.145, 0.115),
            browThickness: 12.5,
            addFreckles: true,
            addLeftBrowMole: false,
            seed: 0x5A21FA01
        )
    }

    static func bakeSkinBima() -> CGImage {
        return bakeCanonicalFaceSkin(
            baseRGB: (0.695, 0.485, 0.350),
            shadowRGB: (0.535, 0.345, 0.240),
            cheekRGB: (0.740, 0.435, 0.320),
            cheekAlpha: 0.14,
            lipRGB: (0.635, 0.375, 0.320),
            browRGB: (0.165, 0.115, 0.090),
            browThickness: 16.0,
            addFreckles: false,
            addLeftBrowMole: true,
            seed: 0xB13AFA02
        )
    }

    private static func bakeCanonicalFaceSkin(
        baseRGB: (Double, Double, Double),
        shadowRGB: (Double, Double, Double),
        cheekRGB: (Double, Double, Double),
        cheekAlpha: Double,
        lipRGB: (Double, Double, Double),
        browRGB: (Double, Double, Double),
        browThickness: CGFloat,
        addFreckles: Bool,
        addLeftBrowMole: Bool,
        seed: UInt64
    ) -> CGImage {
        let w = 512, h = 512
        let ctx = makeRGBAContext(width: w, height: h)
        guard let ptr = ctx.data?.assumingMemoryBound(to: UInt8.self) else { return ctx.makeImage()! }

        for py in 0..<h {
            // Convert buffer row py (0=top) to OBJ vt_y (1=top forehead, 0=bottom chin)
            let vtY = 1.0 - Double(py) / Double(h - 1)
            for px in 0..<w {
                let u = Double(px) / Double(w - 1)
                let pores = (fbm2D(u * 44.0, vtY * 44.0, seed, octaves: 2) - 0.5) * 0.028
                let toneVar = (fbm2D(u * 5.0, vtY * 5.0, seed &+ 17, octaves: 3) - 0.5) * 0.040

                // Natural facial contour luminance: warm highlight on forehead/nose-bridge/cheekbones, subtle depth at outer perimeter
                let edgeDist = hypot((u - 0.5) * 1.12, (vtY - 0.50) * 1.02)
                let perimeterShade = smoothstep(0.32, 0.64, edgeDist) * 0.45

                // Subtle nose-bridge & forehead sheen
                let noseBridge = exp(-pow((u - 0.5) * 15.0, 2.0)) * exp(-pow((vtY - 0.54) * 5.5, 2.0)) * 0.075
                let foreheadLight = exp(-pow((u - 0.5) * 4.5, 2.0)) * exp(-pow((vtY - 0.80) * 7.0, 2.0)) * 0.055

                // Soft under-nose & orbital socket warmth
                let eyeR = exp(-pow((u - 0.35) * 11.0, 2.0) - pow((vtY - 0.62) * 16.0, 2.0))
                let eyeL = exp(-pow((u - 0.65) * 11.0, 2.0) - pow((vtY - 0.62) * 16.0, 2.0))
                let orbital = (eyeR + eyeL) * 0.16

                let sh = clamp01(perimeterShade + orbital)
                let r = lerp(baseRGB.0, shadowRGB.0, sh) + noseBridge + foreheadLight + toneVar + pores
                let g = lerp(baseRGB.1, shadowRGB.1, sh) + (noseBridge + foreheadLight) * 0.85 + toneVar * 0.85 + pores
                let b = lerp(baseRGB.2, shadowRGB.2, sh) + (noseBridge + foreheadLight) * 0.70 + toneVar * 0.72 + pores

                let idx = (py * w + px) * 4
                ptr[idx]     = toByte(clamp01(r))
                ptr[idx + 1] = toByte(clamp01(g))
                ptr[idx + 2] = toByte(clamp01(b))
                ptr[idx + 3] = 255
            }
        }

        // Subtle rosy warm cheek glow
        for cx in [CGFloat(0.305 * 512.0), CGFloat(0.695 * 512.0)] {
            let cy = CGFloat(0.455 * 512.0)
            if let grad = CGGradient(
                colorsSpace: sharedRGBColorSpace,
                colors: [
                    cgRGBA(cheekRGB.0, cheekRGB.1, cheekRGB.2, cheekAlpha),
                    cgRGBA(cheekRGB.0, cheekRGB.1, cheekRGB.2, 0.0)
                ] as CFArray,
                locations: [0.0, 1.0]
            ) {
                ctx.drawRadialGradient(
                    grad,
                    startCenter: CGPoint(x: cx, y: cy),
                    startRadius: 4,
                    endCenter: CGPoint(x: cx, y: cy),
                    endRadius: 68,
                    options: []
                )
            }
        }

        // Soft upper eyelid crease & lash-line shading
        ctx.saveGState()
        ctx.setLineCap(.round)
        ctx.setStrokeColor(cgRGBA(shadowRGB.0 * 0.55, shadowRGB.1 * 0.50, shadowRGB.2 * 0.48, 0.34))
        ctx.setLineWidth(4.5)
        for sign in [-1.0, 1.0] {
            let innerX = CGFloat((0.5 + sign * 0.085) * 512.0)
            let midX = CGFloat((0.5 + sign * 0.155) * 512.0)
            let outerX = CGFloat((0.5 + sign * 0.220) * 512.0)
            ctx.move(to: CGPoint(x: innerX, y: 0.625 * 512.0))
            ctx.addQuadCurve(to: CGPoint(x: outerX, y: 0.630 * 512.0), control: CGPoint(x: midX, y: 0.658 * 512.0))
            ctx.strokePath()
        }
        ctx.restoreGState()

        // Natural soft dark-brown eyebrows aligned to exact MediaPipe brow landmarks
        ctx.saveGState()
        ctx.setLineCap(.round)
        for sign in [-1.0, 1.0] {
            let p0 = CGPoint(x: CGFloat((0.5 + sign * 0.062) * 512.0), y: CGFloat(0.736 * 512.0))
            let pCtrl = CGPoint(x: CGFloat((0.5 + sign * 0.172) * 512.0), y: CGFloat(0.764 * 512.0))
            let p1 = CGPoint(x: CGFloat((0.5 + sign * 0.264) * 512.0), y: CGFloat(0.703 * 512.0))

            // Soft feathered base pass
            ctx.setStrokeColor(cgRGBA(browRGB.0, browRGB.1, browRGB.2, 0.38))
            ctx.setLineWidth(browThickness * 1.45)
            ctx.move(to: p0)
            ctx.addQuadCurve(to: p1, control: pCtrl)
            ctx.strokePath()

            // Main brow body
            ctx.setStrokeColor(cgRGBA(browRGB.0, browRGB.1, browRGB.2, 0.68))
            ctx.setLineWidth(browThickness * 0.88)
            ctx.move(to: p0)
            ctx.addQuadCurve(to: p1, control: pCtrl)
            ctx.strokePath()

            // Fine hair strokes along brow arc
            var browRng = SplitMix64(seed: seed &+ (sign > 0 ? 77 : 99))
            ctx.setStrokeColor(cgRGBA(browRGB.0 * 0.85, browRGB.1 * 0.85, browRGB.2 * 0.85, 0.45))
            ctx.setLineWidth(1.4)
            for s in 0..<24 {
                let t = Double(s) / 23.0
                let mt = 1.0 - t
                let bx = mt * mt * Double(p0.x) + 2.0 * mt * t * Double(pCtrl.x) + t * t * Double(p1.x)
                let by = mt * mt * Double(p0.y) + 2.0 * mt * t * Double(pCtrl.y) + t * t * Double(p1.y)
                let jx = browRng.range(-2.0, 2.0)
                let jy = browRng.range(-3.0, 3.0)
                ctx.move(to: CGPoint(x: bx + jx, y: by + jy - 3.0))
                ctx.addLine(to: CGPoint(x: bx + jx + sign * 4.5, y: by + jy + 3.5))
            }
            ctx.strokePath()
        }
        ctx.restoreGState()

        // Soft muted warm lips aligned to exact MediaPipe lip landmarks (u: 0.382..0.618, vt_y: 0.263..0.347)
        ctx.saveGState()
        let lipL = CGPoint(x: 0.384 * 512.0, y: 0.306 * 512.0)
        let lipR = CGPoint(x: 0.616 * 512.0, y: 0.306 * 512.0)
        let lipPath = CGMutablePath()
        lipPath.move(to: lipL)
        lipPath.addCurve(
            to: CGPoint(x: 0.500 * 512.0, y: 0.338 * 512.0),
            control1: CGPoint(x: 0.435 * 512.0, y: 0.348 * 512.0),
            control2: CGPoint(x: 0.476 * 512.0, y: 0.348 * 512.0)
        )
        lipPath.addCurve(
            to: lipR,
            control1: CGPoint(x: 0.524 * 512.0, y: 0.348 * 512.0),
            control2: CGPoint(x: 0.565 * 512.0, y: 0.348 * 512.0)
        )
        lipPath.addQuadCurve(to: lipL, control: CGPoint(x: 0.500 * 512.0, y: 0.252 * 512.0))
        lipPath.closeSubpath()

        ctx.setShadow(offset: .zero, blur: 7.0, color: cgRGBA(lipRGB.0, lipRGB.1, lipRGB.2, 0.55))
        ctx.setFillColor(cgRGBA(lipRGB.0, lipRGB.1, lipRGB.2, 0.68))
        ctx.addPath(lipPath)
        ctx.fillPath()
        ctx.restoreGState()

        // Subtle lip parting line & gentle lower-lip highlight
        ctx.setStrokeColor(cgRGBA(shadowRGB.0 * 0.52, shadowRGB.1 * 0.42, shadowRGB.2 * 0.38, 0.45))
        ctx.setLineWidth(2.0)
        ctx.move(to: CGPoint(x: 0.398 * 512.0, y: 0.306 * 512.0))
        ctx.addQuadCurve(to: CGPoint(x: 0.602 * 512.0, y: 0.306 * 512.0), control: CGPoint(x: 0.500 * 512.0, y: 0.302 * 512.0))
        ctx.strokePath()

        ctx.setFillColor(cgRGBA(0.95, 0.78, 0.72, 0.16))
        ctx.fillEllipse(in: CGRect(x: 0.460 * 512.0, y: 0.278 * 512.0, width: 0.080 * 512.0, height: 0.018 * 512.0))

        // Sari's delicate tiny sun-kissed freckles across nose bridge & upper cheeks
        if addFreckles {
            var fRng = SplitMix64(seed: seed &+ 505)
            for _ in 0..<38 {
                let fx = CGFloat(fRng.range(0.31, 0.69) * 512.0)
                let fy = CGFloat(fRng.range(0.45, 0.54) * 512.0)
                let fr = CGFloat(fRng.range(0.9, 2.0))
                ctx.setFillColor(cgRGBA(0.46, 0.28, 0.18, fRng.range(0.14, 0.28)))
                ctx.fillEllipse(in: CGRect(x: fx - fr, y: fy - fr, width: fr * 2, height: fr * 2))
            }
        }

        // Bima's signature clear tiny dark mole just above/near his left eyebrow (+X side = u ~ 0.715, vt_y ~ 0.774)
        if addLeftBrowMole {
            let mx = CGFloat(0.715 * 512.0)
            let my = CGFloat(0.774 * 512.0)
            ctx.setFillColor(cgRGBA(0.24, 0.15, 0.10, 0.35))
            ctx.fillEllipse(in: CGRect(x: mx - 4.8, y: my - 4.8, width: 9.6, height: 9.6))
            ctx.setFillColor(cgRGBA(0.13, 0.08, 0.06, 0.94))
            ctx.fillEllipse(in: CGRect(x: mx - 3.3, y: my - 3.3, width: 6.6, height: 6.6))
        }

        return ctx.makeImage()!
    }

    // MARK: - Signage, Paper, Photo, Card, Receipt & Ticket Bakers

    static func bakeBoardRules() -> CGImage {
        let w = 512, h = 256
        let ctx = makeRGBAContext(width: w, height: h)
        paintWeatheredSignBase(in: ctx, width: w, height: h, baseRGB: (0.85, 0.89, 0.86), trimRGB: (0.14, 0.42, 0.43), seed: 1501)

        let titleFont = makeCTFont(name: "HelveticaNeue-CondensedBold", size: 42, fallbackWeight: .heavy)
        let eqFont = makeCTFont(name: "HelveticaNeue-Bold", size: 54, fallbackWeight: .heavy)
        let ink = cgRGBA(0.08, 0.21, 0.23, 0.94)

        drawCenteredText("LUPAKAN SATU ORANG", in: ctx, cx: 256, cy: 162, font: titleFont, color: ink, kern: 1.4, capCentered: true)

        // Coastal painted horizontal accent divider
        ctx.setStrokeColor(cgRGBA(0.16, 0.43, 0.44, 0.55))
        ctx.setLineWidth(3.0)
        ctx.move(to: CGPoint(x: 96, y: 122))
        ctx.addLine(to: CGPoint(x: 416, y: 122))
        ctx.strokePath()

        drawCenteredText("= 20 L", in: ctx, cx: 256, cy: 76, font: eqFont, color: cgRGBA(0.68, 0.26, 0.13, 0.95), kern: 2.2, capCentered: true)
        return ctx.makeImage()!
    }

    static func bakeBoardBus() -> CGImage {
        let w = 512, h = 256
        let ctx = makeRGBAContext(width: w, height: h)
        paintWeatheredSignBase(in: ctx, width: w, height: h, baseRGB: (0.87, 0.84, 0.76), trimRGB: (0.16, 0.36, 0.40), seed: 1601)

        let topFont = makeCTFont(name: "HelveticaNeue-CondensedBold", size: 44, fallbackWeight: .heavy)
        let botFont = makeCTFont(name: "HelveticaNeue-Bold", size: 36, fallbackWeight: .bold)

        drawCenteredText("BUS TERAKHIR 17.00", in: ctx, cx: 256, cy: 164, font: topFont, color: cgRGBA(0.10, 0.20, 0.23, 0.95), kern: 1.5, capCentered: true)

        ctx.setStrokeColor(cgRGBA(0.62, 0.30, 0.16, 0.65))
        ctx.setLineWidth(3.0)
        ctx.move(to: CGPoint(x: 88, y: 122))
        ctx.addLine(to: CGPoint(x: 424, y: 122))
        ctx.strokePath()

        drawCenteredText("20 L PER KURSI", in: ctx, cx: 256, cy: 78, font: botFont, color: cgRGBA(0.14, 0.34, 0.36, 0.95), kern: 2.0, capCentered: true)
        return ctx.makeImage()!
    }

    private static func paintWeatheredSignBase(
        in ctx: CGContext,
        width w: Int,
        height h: Int,
        baseRGB: (Double, Double, Double),
        trimRGB: (Double, Double, Double),
        seed: UInt64
    ) {
        if let ptr = ctx.data?.assumingMemoryBound(to: UInt8.self) {
            for y in 0..<h {
                let v = Double(y) / Double(h)
                let plankEdge = abs(v - 0.5) < 0.012 ? 0.74 : 1.0
                for x in 0..<w {
                    let u = Double(x) / Double(w)
                    let grain = fbm2D(u * 6.0, v * 28.0, seed, octaves: 3)
                    let chip = fbm2D(u * 12.0, v * 12.0, seed &+ 9, octaves: 3)
                    let borderDist = min(min(u, 1.0 - u), min(v, 1.0 - v))
                    let wear = (1.0 - smoothstep(0.0, 0.13, borderDist)) * 0.56
                    let peel = smoothstep(0.76, 0.88, chip * 0.65 + wear)

                    let r = lerp(baseRGB.0 + (grain - 0.5) * 0.08, 0.42, peel * 0.65) * plankEdge
                    let g = lerp(baseRGB.1 + (grain - 0.5) * 0.08, 0.34, peel * 0.65) * plankEdge
                    let b = lerp(baseRGB.2 + (grain - 0.5) * 0.08, 0.25, peel * 0.65) * plankEdge

                    let idx = (y * w + x) * 4
                    ptr[idx]     = toByte(clamp01(r))
                    ptr[idx + 1] = toByte(clamp01(g))
                    ptr[idx + 2] = toByte(clamp01(b))
                    ptr[idx + 3] = 255
                }
            }
        }

        // Painted coastal border frame
        ctx.setStrokeColor(cgRGBA(trimRGB.0, trimRGB.1, trimRGB.2, 0.78))
        ctx.setLineWidth(6.0)
        ctx.stroke(CGRect(x: 16, y: 16, width: w - 32, height: h - 32))

        // Four rusted corner nails
        for (nx, ny) in [(28.0, 28.0), (Double(w) - 28.0, 28.0), (28.0, Double(h) - 28.0), (Double(w) - 28.0, Double(h) - 28.0)] {
            ctx.setFillColor(cgRGBA(0.38, 0.22, 0.14, 0.45))
            ctx.fillEllipse(in: CGRect(x: CGFloat(nx) - 7, y: CGFloat(ny) - 7, width: 14, height: 14))
            ctx.setFillColor(cgRGBA(0.24, 0.18, 0.15, 0.90))
            ctx.fillEllipse(in: CGRect(x: CGFloat(nx) - 4, y: CGFloat(ny) - 4, width: 8, height: 8))
        }
    }

    static func bakeEnvelopeFront() -> CGImage {
        let w = 512, h = 320
        let ctx = makeRGBAContext(width: w, height: h)
        if let ptr = ctx.data?.assumingMemoryBound(to: UInt8.self) {
            for y in 0..<h {
                let v = Double(y) / Double(h)
                for x in 0..<w {
                    let u = Double(x) / Double(w)
                    let fiber = fbm2D(u * 26.0, v * 26.0, 1701, octaves: 3)
                    let speck = hash2D(x, y, 1702) > 0.96 ? -0.07 : 0.0
                    let vig = smoothstep(0.32, 0.78, hypot(u - 0.5, v - 0.5)) * 0.09
                    // Subtle diagonal pocket crease
                    let creaseDist = abs((u - 0.52) * 0.85 + (v - 0.48) * 0.52)
                    let crease = exp(-pow(creaseDist * 45.0, 2.0)) * 0.065

                    let r = 0.81 + (fiber - 0.5) * 0.08 + speck - vig - crease
                    let g = 0.66 + (fiber - 0.5) * 0.07 + speck - vig - crease
                    let b = 0.45 + (fiber - 0.5) * 0.05 + speck - vig * 0.8 - crease * 0.8

                    let idx = (y * w + x) * 4
                    ptr[idx]     = toByte(clamp01(r))
                    ptr[idx + 1] = toByte(clamp01(g))
                    ptr[idx + 2] = toByte(clamp01(b))
                    ptr[idx + 3] = 255
                }
            }
        }

        // Subtle envelope top flap shadow line
        ctx.setStrokeColor(cgRGBA(0.42, 0.30, 0.16, 0.28))
        ctx.setLineWidth(2.0)
        ctx.move(to: CGPoint(x: 10, y: 298))
        ctx.addLine(to: CGPoint(x: 256, y: 232))
        ctx.addLine(to: CGPoint(x: 502, y: 298))
        ctx.strokePath()

        // Handwritten dark marker text: BUKA HABIS ISI AIR
        ctx.saveGState()
        ctx.translateBy(x: 256, y: 152)
        ctx.rotate(by: -0.032)
        let markerFont = makeCTFont(name: "MarkerFelt-Wide", size: 42, fallbackWeight: .bold)
        drawCenteredText("BUKA HABIS ISI AIR", in: ctx, cx: 0, cy: 4, font: markerFont, color: cgRGBA(0.11, 0.10, 0.09, 0.93), kern: 1.2, capCentered: true)
        // Expressive marker underline
        ctx.setStrokeColor(cgRGBA(0.12, 0.11, 0.10, 0.72))
        ctx.setLineWidth(3.5)
        ctx.setLineCap(.round)
        ctx.move(to: CGPoint(x: -162, y: -26))
        ctx.addQuadCurve(to: CGPoint(x: 168, y: -22), control: CGPoint(x: 10, y: -33))
        ctx.strokePath()
        ctx.restoreGState()

        return ctx.makeImage()!
    }

    static func bakePhotoSari(path: String) -> CGImage {
        let w = 512, h = 512
        let ctx = makeRGBAContext(width: w, height: h)

        // Slightly worn warm Polaroid white paper base
        paintAgedPaperBackground(in: ctx, width: w, height: h, baseRGB: (0.955, 0.942, 0.910), seed: 1801)

        // Polaroid inset: generous classic bottom chin (y: 96..478 in CG coords)
        let photoRect = CGRect(x: 34, y: 96, width: 444, height: 382)

        ctx.saveGState()
        ctx.clip(to: photoRect)
        if let diskImg = loadDiskCGImage(path: path) {
            drawAspectFill(diskImg, in: ctx, rect: photoRect)
        } else {
            paintFallbackSariPortrait(in: ctx, rect: photoRect)
        }
        // Subtle warm coastal daylight print tone
        ctx.setFillColor(cgRGBA(0.98, 0.91, 0.80, 0.06))
        ctx.fill(photoRect)
        ctx.restoreGState()

        // Crisp Polaroid recessed photo rim shadow
        ctx.setStrokeColor(cgRGBA(0.28, 0.25, 0.21, 0.35))
        ctx.setLineWidth(2.0)
        ctx.stroke(photoRect)

        // Subtle worn corner crease at lower right of Polaroid
        ctx.setStrokeColor(cgRGBA(0.55, 0.49, 0.40, 0.22))
        ctx.setLineWidth(2.2)
        ctx.move(to: CGPoint(x: 424, y: 10))
        ctx.addLine(to: CGPoint(x: 504, y: 74))
        ctx.strokePath()

        return ctx.makeImage()!
    }

    static func bakePhotoOldShift(path: String) -> CGImage {
        let w = 512, h = 512
        let ctx = makeRGBAContext(width: w, height: h)

        // Warm vintage slightly aged photo border
        paintAgedPaperBackground(in: ctx, width: w, height: h, baseRGB: (0.935, 0.902, 0.835), seed: 1901)

        let photoRect = CGRect(x: 36, y: 52, width: 440, height: 424)
        ctx.saveGState()
        ctx.clip(to: photoRect)
        if let diskImg = loadDiskCGImage(path: path) {
            drawAspectFill(diskImg, in: ctx, rect: photoRect)
        } else {
            paintFallbackOldShift(in: ctx, rect: photoRect)
        }
        // Subtle vintage warm film wash & gentle edge vignette
        ctx.setFillColor(cgRGBA(0.94, 0.84, 0.66, 0.11))
        ctx.fill(photoRect)
        ctx.restoreGState()

        ctx.setStrokeColor(cgRGBA(0.32, 0.27, 0.20, 0.38))
        ctx.setLineWidth(2.0)
        ctx.stroke(photoRect)

        return ctx.makeImage()!
    }

    private static func drawAspectFill(_ image: CGImage, in ctx: CGContext, rect: CGRect) {
        let imgW = CGFloat(image.width)
        let imgH = CGFloat(image.height)
        guard imgW > 0 && imgH > 0 else { return }
        let scale = max(rect.width / imgW, rect.height / imgH)
        let drawW = imgW * scale
        let drawH = imgH * scale
        // Bias slightly upward so heads/faces stay well-framed
        let drawX = rect.midX - drawW * 0.5
        let drawY = rect.midY - drawH * 0.5 - (drawH - rect.height) * 0.15
        ctx.draw(image, in: CGRect(x: drawX, y: drawY, width: drawW, height: drawH))
    }

    private static func paintFallbackSariPortrait(in ctx: CGContext, rect: CGRect) {
        // Coastal turquoise kiosk + bright sky + smiling Sari silhouette fallback
        ctx.setFillColor(cgRGBA(0.58, 0.81, 0.90, 1.0))
        ctx.fill(rect)
        ctx.setFillColor(cgRGBA(0.24, 0.54, 0.53, 1.0))
        ctx.fill(CGRect(x: rect.minX, y: rect.minY, width: rect.width, height: rect.height * 0.52))
        // Indigo shirt shoulders
        ctx.setFillColor(cgRGBA(0.22, 0.33, 0.46, 1.0))
        ctx.fillEllipse(in: CGRect(x: rect.midX - 115, y: rect.minY - 50, width: 230, height: 185))
        // Warm Indonesian skin head + dark hair
        ctx.setFillColor(cgRGBA(0.11, 0.09, 0.08, 1.0))
        ctx.fillEllipse(in: CGRect(x: rect.midX - 66, y: rect.midY - 12, width: 132, height: 145))
        ctx.setFillColor(cgRGBA(0.78, 0.57, 0.43, 1.0))
        ctx.fillEllipse(in: CGRect(x: rect.midX - 48, y: rect.midY - 8, width: 96, height: 118))
    }

    private static func paintFallbackOldShift(in ctx: CGContext, rect: CGRect) {
        ctx.setFillColor(cgRGBA(0.64, 0.83, 0.88, 1.0))
        ctx.fill(rect)
        ctx.setFillColor(cgRGBA(0.92, 0.90, 0.84, 1.0))
        ctx.fill(CGRect(x: rect.minX, y: rect.minY, width: rect.width, height: rect.height * 0.35))
        ctx.setFillColor(cgRGBA(0.25, 0.55, 0.53, 1.0))
        ctx.fill(CGRect(x: rect.minX + 35, y: rect.minY + 95, width: rect.width - 70, height: 180))
        // Two young coworkers silhouettes
        ctx.setFillColor(cgRGBA(0.34, 0.47, 0.37, 1.0))
        ctx.fillEllipse(in: CGRect(x: rect.midX - 110, y: rect.minY + 25, width: 95, height: 140))
        ctx.setFillColor(cgRGBA(0.66, 0.31, 0.21, 1.0))
        ctx.fillEllipse(in: CGRect(x: rect.midX + 18, y: rect.minY + 25, width: 100, height: 150))
        ctx.setFillColor(cgRGBA(0.76, 0.55, 0.41, 1.0))
        ctx.fillEllipse(in: CGRect(x: rect.midX - 88, y: rect.minY + 148, width: 54, height: 64))
        ctx.fillEllipse(in: CGRect(x: rect.midX + 40, y: rect.minY + 156, width: 56, height: 66))
    }

    private static func paintAgedPaperBackground(
        in ctx: CGContext,
        width w: Int,
        height h: Int,
        baseRGB: (Double, Double, Double),
        seed: UInt64
    ) {
        guard let ptr = ctx.data?.assumingMemoryBound(to: UInt8.self) else { return }
        for y in 0..<h {
            let v = Double(y) / Double(h)
            for x in 0..<w {
                let u = Double(x) / Double(w)
                let grain = (fbm2D(u * 22.0, v * 22.0, seed, octaves: 2) - 0.5) * 0.045
                let edgeAge = smoothstep(0.38, 0.72, hypot(u - 0.5, v - 0.5)) * 0.055
                let idx = (y * w + x) * 4
                ptr[idx]     = toByte(clamp01(baseRGB.0 + grain - edgeAge * 0.7))
                ptr[idx + 1] = toByte(clamp01(baseRGB.1 + grain - edgeAge * 0.85))
                ptr[idx + 2] = toByte(clamp01(baseRGB.2 + grain - edgeAge * 1.05))
                ptr[idx + 3] = 255
            }
        }
    }

    static func bakeOldCard() -> CGImage {
        let w = 512, h = 320
        let ctx = makeRGBAContext(width: w, height: h)
        paintAgedPaperBackground(in: ctx, width: w, height: h, baseRGB: (0.940, 0.900, 0.805), seed: 2001)

        // Classic index card ruled lines + pale coral header line
        ctx.setStrokeColor(cgRGBA(0.78, 0.42, 0.38, 0.45))
        ctx.setLineWidth(1.8)
        ctx.move(to: CGPoint(x: 16, y: 264))
        ctx.addLine(to: CGPoint(x: 496, y: 264))
        ctx.strokePath()

        ctx.setStrokeColor(cgRGBA(0.45, 0.62, 0.76, 0.36))
        ctx.setLineWidth(1.2)
        for rowY in stride(from: 48.0, through: 228.0, by: 36.0) {
            ctx.move(to: CGPoint(x: 16, y: CGFloat(rowY)))
            ctx.addLine(to: CGPoint(x: 496, y: CGFloat(rowY)))
        }
        ctx.strokePath()

        // Vertical light sketch divider
        ctx.setStrokeColor(cgRGBA(0.32, 0.36, 0.44, 0.25))
        ctx.setLineWidth(1.4)
        ctx.setLineDash(phase: 0, lengths: [5, 5])
        ctx.move(to: CGPoint(x: 202, y: 28))
        ctx.addLine(to: CGPoint(x: 202, y: 286))
        ctx.strokePath()
        ctx.setLineDash(phase: 0, lengths: [])

        // LEFT: Charming blue-black ballpoint ink sketch of a click pen + tiny bench map
        let inkColor = cgRGBA(0.13, 0.18, 0.30, 0.88)
        ctx.saveGState()
        ctx.setStrokeColor(inkColor)
        ctx.setLineCap(.round)
        ctx.setLineJoin(.round)

        // Click pen sketched diagonally (upper left)
        ctx.saveGState()
        ctx.translateBy(x: 106, y: 214)
        ctx.rotate(by: -0.44)
        ctx.setLineWidth(2.6)
        // Barrel
        ctx.stroke(CGRect(x: -54, y: -9, width: 96, height: 18))
        // Clicker button at back
        ctx.stroke(CGRect(x: -66, y: -5, width: 12, height: 10))
        // Pocket clip
        ctx.move(to: CGPoint(x: -44, y: 9))
        ctx.addLine(to: CGPoint(x: -44, y: 16))
        ctx.addLine(to: CGPoint(x: -6, y: 16))
        ctx.addLine(to: CGPoint(x: -4, y: 11))
        ctx.strokePath()
        // Conical writing tip
        ctx.move(to: CGPoint(x: 42, y: 9))
        ctx.addLine(to: CGPoint(x: 68, y: 0))
        ctx.addLine(to: CGPoint(x: 42, y: -9))
        ctx.strokePath()
        // Tiny click motion ticks
        ctx.setLineWidth(1.8)
        ctx.move(to: CGPoint(x: -74, y: 8)); ctx.addLine(to: CGPoint(x: -82, y: 14))
        ctx.move(to: CGPoint(x: -76, y: 0)); ctx.addLine(to: CGPoint(x: -85, y: 0))
        ctx.move(to: CGPoint(x: -74, y: -8)); ctx.addLine(to: CGPoint(x: -82, y: -14))
        ctx.strokePath()
        ctx.restoreGState()

        // Tiny coastal bench map sketch (lower left)
        ctx.setLineWidth(2.2)
        // Bench slats rectangle + legs
        ctx.stroke(CGRect(x: 54, y: 92, width: 96, height: 22))
        ctx.move(to: CGPoint(x: 54, y: 103)); ctx.addLine(to: CGPoint(x: 150, y: 103))
        ctx.move(to: CGPoint(x: 64, y: 92)); ctx.addLine(to: CGPoint(x: 64, y: 78))
        ctx.move(to: CGPoint(x: 140, y: 92)); ctx.addLine(to: CGPoint(x: 140, y: 78))
        ctx.strokePath()
        // Dotted path & X mark
        ctx.setLineDash(phase: 0, lengths: [4, 4])
        ctx.move(to: CGPoint(x: 36, y: 50))
        ctx.addQuadCurve(to: CGPoint(x: 102, y: 74), control: CGPoint(x: 72, y: 48))
        ctx.strokePath()
        ctx.setLineDash(phase: 0, lengths: [])
        // Little X beside bench
        ctx.setLineWidth(2.4)
        ctx.move(to: CGPoint(x: 156, y: 118)); ctx.addLine(to: CGPoint(x: 170, y: 132))
        ctx.move(to: CGPoint(x: 170, y: 118)); ctx.addLine(to: CGPoint(x: 156, y: 132))
        ctx.strokePath()
        // Tiny coastal wave squiggles under map
        ctx.setLineWidth(1.6)
        ctx.move(to: CGPoint(x: 112, y: 48))
        ctx.addQuadCurve(to: CGPoint(x: 136, y: 48), control: CGPoint(x: 124, y: 56))
        ctx.addQuadCurve(to: CGPoint(x: 160, y: 48), control: CGPoint(x: 148, y: 40))
        ctx.addQuadCurve(to: CGPoint(x: 182, y: 48), control: CGPoint(x: 171, y: 56))
        ctx.strokePath()
        ctx.restoreGState()

        // RIGHT: Handwritten Indonesian notes
        let handFont = makeCTFont(name: "Noteworthy-Bold", size: 32, fallbackWeight: .bold)
        drawLeftText("Berkemeja biru.", in: ctx, x: 222, cy: 212, font: handFont, color: inkColor, capCentered: true)
        drawLeftText("Pinjam pulpen.", in: ctx, x: 222, cy: 152, font: handFont, color: inkColor, capCentered: true)
        drawLeftText("Ajak makan.", in: ctx, x: 222, cy: 92, font: handFont, color: inkColor, capCentered: true)

        return ctx.makeImage()!
    }

    static func bakeNewCard() -> CGImage {
        let w = 512, h = 320
        let ctx = makeRGBAContext(width: w, height: h)
        paintAgedPaperBackground(in: ctx, width: w, height: h, baseRGB: (0.985, 0.978, 0.960), seed: 2101)

        // Subtle clean card border
        ctx.setStrokeColor(cgRGBA(0.75, 0.72, 0.67, 0.45))
        ctx.setLineWidth(2.0)
        ctx.stroke(CGRect(x: 10, y: 10, width: w - 20, height: h - 20))

        // Bold neat dark marker handwriting
        let markerFont = makeCTFont(name: "MarkerFelt-Wide", size: 38, fallbackWeight: .heavy)
        let ink = cgRGBA(0.08, 0.09, 0.10, 0.96)
        drawCenteredText("HARI INI PUTAR PESAN.", in: ctx, cx: 256, cy: 192, font: markerFont, color: ink, kern: 0.8, capCentered: true)
        drawCenteredText("JANGAN TAHAN DIA.", in: ctx, cx: 256, cy: 120, font: markerFont, color: cgRGBA(0.11, 0.10, 0.10, 0.96), kern: 1.0, capCentered: true)

        // Bold marker underline beneath second line
        ctx.setStrokeColor(cgRGBA(0.68, 0.24, 0.14, 0.82))
        ctx.setLineWidth(4.5)
        ctx.setLineCap(.round)
        ctx.move(to: CGPoint(x: 82, y: 88))
        ctx.addQuadCurve(to: CGPoint(x: 432, y: 92), control: CGPoint(x: 256, y: 82))
        ctx.strokePath()

        return ctx.makeImage()!
    }

    static func bakeReceipt(name: String, aged: Bool) -> CGImage {
        let w = 256, h = 512
        let ctx = makeRGBAContext(width: w, height: h)

        let base = aged ? (0.915, 0.882, 0.775) : (0.980, 0.982, 0.972)
        paintAgedPaperBackground(in: ctx, width: w, height: h, baseRGB: base, seed: aged ? 2201 : 2251)

        // Aged horizontal pocket-fold crease bands
        if aged {
            for foldY in [146.0, 268.0, 384.0] {
                ctx.setFillColor(cgRGBA(0.55, 0.48, 0.34, 0.15))
                ctx.fill(CGRect(x: 0, y: CGFloat(foldY) - 4, width: CGFloat(w), height: 8))
                ctx.setFillColor(cgRGBA(1.0, 0.98, 0.92, 0.22))
                ctx.fill(CGRect(x: 0, y: CGFloat(foldY) + 4, width: CGFloat(w), height: 4))
            }
        }

        // Subtle serrated receipt edge shading top & bottom
        ctx.setFillColor(cgRGBA(0.75, 0.72, 0.65, aged ? 0.35 : 0.20))
        for i in stride(from: 0, to: w, by: 16) {
            let pTop = CGMutablePath()
            pTop.move(to: CGPoint(x: i, y: h))
            pTop.addLine(to: CGPoint(x: i + 8, y: h - 7))
            pTop.addLine(to: CGPoint(x: i + 16, y: h))
            pTop.closeSubpath()
            ctx.addPath(pTop)
            let pBot = CGMutablePath()
            pBot.move(to: CGPoint(x: i, y: 0))
            pBot.addLine(to: CGPoint(x: i + 8, y: 7))
            pBot.addLine(to: CGPoint(x: i + 16, y: 0))
            pBot.closeSubpath()
            ctx.addPath(pBot)
        }
        ctx.fillPath()

        let inkAlpha = aged ? 0.68 : 0.94
        let ink = aged ? cgRGBA(0.24, 0.21, 0.17, inkAlpha) : cgRGBA(0.08, 0.09, 0.10, inkAlpha)
        let dimInk = aged ? cgRGBA(0.32, 0.28, 0.23, 0.55) : cgRGBA(0.24, 0.26, 0.28, 0.80)

        let headFont = makeCTFont(name: "Menlo-Bold", size: 15, fallbackWeight: .bold, monospaced: true)
        let smallFont = makeCTFont(name: "Menlo-Regular", size: 12, fallbackWeight: .regular, monospaced: true)
        let bigFont = makeCTFont(name: "Menlo-Bold", size: 30, fallbackWeight: .heavy, monospaced: true)
        let nameFont = makeCTFont(name: "Menlo-Bold", size: 22, fallbackWeight: .bold, monospaced: true)

        drawCenteredText("LOKET AIR PULAU LAMAT", in: ctx, cx: 128, cy: 462, font: headFont, color: ink, capCentered: true)
        drawCenteredText("DERMAGA GARAM TIMUR", in: ctx, cx: 128, cy: 438, font: smallFont, color: dimInk, capCentered: true)
        drawCenteredText("------------------------", in: ctx, cx: 128, cy: 412, font: smallFont, color: dimInk, capCentered: true)

        drawLeftText(aged ? "NO: 0118" : "NO: 0417", in: ctx, x: 20, cy: 384, font: smallFont, color: dimInk, capCentered: true)
        drawRightText(aged ? "07:12" : "07:14", in: ctx, rightX: 236, cy: 384, font: smallFont, color: dimInk, capCentered: true)

        drawCenteredText("20 LITER", in: ctx, cx: 128, cy: 326, font: bigFont, color: ink, kern: 1.0, capCentered: true)
        drawCenteredText("AIR TAWAR BERSIH", in: ctx, cx: 128, cy: 292, font: smallFont, color: dimInk, capCentered: true)

        drawCenteredText("------------------------", in: ctx, cx: 128, cy: 262, font: smallFont, color: dimInk, capCentered: true)
        drawCenteredText("NAMA: \(name)", in: ctx, cx: 128, cy: 222, font: nameFont, color: ink, kern: 0.8, capCentered: true)
        drawCenteredText("TARIF: 1 INGATAN", in: ctx, cx: 128, cy: 186, font: smallFont, color: dimInk, capCentered: true)
        drawCenteredText("STATUS: SELESAI", in: ctx, cx: 128, cy: 162, font: smallFont, color: dimInk, capCentered: true)
        drawCenteredText("------------------------", in: ctx, cx: 128, cy: 136, font: smallFont, color: dimInk, capCentered: true)

        // Thermal barcode lines (faded when aged, crisp when fresh)
        var bRng = SplitMix64(seed: aged ? 0xBA2C0DE1 : (name == "SARI" ? 0xBA2C0DE2 : 0xBA2C0DE3))
        var bx: CGFloat = 30.0
        ctx.setFillColor(aged ? cgRGBA(0.28, 0.25, 0.20, 0.52) : cgRGBA(0.08, 0.09, 0.10, 0.90))
        while bx < 224.0 {
            let bw = CGFloat(bRng.nextDouble() > 0.62 ? 4.0 : 2.0)
            let gap = CGFloat(bRng.nextDouble() > 0.5 ? 3.5 : 2.0)
            if bx + bw <= 226.0 {
                ctx.fill(CGRect(x: bx, y: 54, width: bw, height: 64))
            }
            bx += bw + gap
        }

        drawCenteredText(aged ? "8991 0400 0118" : "8991 0400 0417", in: ctx, cx: 128, cy: 36, font: smallFont, color: dimInk, capCentered: true)
        return ctx.makeImage()!
    }

    static func bakeBlueTicket() -> CGImage {
        let w = 512, h = 256
        let ctx = makeRGBAContext(width: w, height: h)

        // Vintage Indonesian pale-blue printed bus ticket cardstock
        paintAgedPaperBackground(in: ctx, width: w, height: h, baseRGB: (0.715, 0.835, 0.895), seed: 2301)

        // Subtle diagonal security watermark tint lines
        ctx.setStrokeColor(cgRGBA(0.55, 0.72, 0.81, 0.36))
        ctx.setLineWidth(1.5)
        for offset in stride(from: -260, to: 600, by: 22) {
            ctx.move(to: CGPoint(x: offset, y: 0))
            ctx.addLine(to: CGPoint(x: offset + 256, y: 256))
        }
        ctx.strokePath()

        // Classic double navy border
        let navy = cgRGBA(0.09, 0.20, 0.34, 0.92)
        ctx.setStrokeColor(navy)
        ctx.setLineWidth(3.5)
        ctx.stroke(CGRect(x: 12, y: 12, width: w - 24, height: h - 24))
        ctx.setLineWidth(1.2)
        ctx.stroke(CGRect(x: 19, y: 19, width: w - 38, height: h - 38))

        // Vertical perforated tear line before right conductor stub
        ctx.setStrokeColor(cgRGBA(0.14, 0.26, 0.40, 0.65))
        ctx.setLineWidth(2.0)
        ctx.setLineDash(phase: 0, lengths: [6, 5])
        ctx.move(to: CGPoint(x: 376, y: 14))
        ctx.addLine(to: CGPoint(x: 376, y: 242))
        ctx.strokePath()
        ctx.setLineDash(phase: 0, lengths: [])

        // Ticket header band
        ctx.setFillColor(cgRGBA(0.11, 0.24, 0.39, 0.88))
        ctx.fill(CGRect(x: 24, y: 178, width: 342, height: 50))

        let headFont = makeCTFont(name: "HelveticaNeue-CondensedBold", size: 32, fallbackWeight: .heavy)
        drawCenteredText("BUS LAMAT - KOTA", in: ctx, cx: 195, cy: 203, font: headFont, color: cgRGBA(0.92, 0.96, 0.98, 0.98), kern: 1.4, capCentered: true)

        let mainFont = makeCTFont(name: "Menlo-Bold", size: 34, fallbackWeight: .bold, monospaced: true)
        drawCenteredText("17.00 • 20 L", in: ctx, cx: 195, cy: 130, font: mainFont, color: navy, kern: 0.8, capCentered: true)

        let seatFont = makeCTFont(name: "HelveticaNeue-Bold", size: 28, fallbackWeight: .bold)
        drawCenteredText("1 KURSI", in: ctx, cx: 195, cy: 76, font: seatFont, color: navy, kern: 2.2, capCentered: true)

        // Red serial number
        let serialFont = makeCTFont(name: "Menlo-Bold", size: 15, fallbackWeight: .bold, monospaced: true)
        drawLeftText("NO. 0417", in: ctx, x: 32, cy: 38, font: serialFont, color: cgRGBA(0.72, 0.16, 0.15, 0.88), capCentered: true)
        drawRightText("KELAS EKONOMI", in: ctx, rightX: 358, cy: 38, font: makeCTFont(name: "HelveticaNeue-Medium", size: 13, fallbackWeight: .medium), color: cgRGBA(0.12, 0.24, 0.38, 0.78), capCentered: true)

        // Stub text above punched hole
        let stubFont = makeCTFont(name: "Menlo-Bold", size: 13, fallbackWeight: .bold, monospaced: true)
        drawCenteredText("CEK", in: ctx, cx: 438, cy: 204, font: stubFont, color: navy, capCentered: true)
        drawCenteredText("17.00", in: ctx, cx: 438, cy: 52, font: stubFont, color: navy, capCentered: true)

        // Dark circular conductor-punched hole near right edge!
        let holeCenter = CGPoint(x: 440, y: 128)
        let holeR: CGFloat = 22.0
        // Slight raised pale torn paper rim
        ctx.setFillColor(cgRGBA(0.86, 0.92, 0.95, 0.90))
        ctx.fillEllipse(in: CGRect(x: holeCenter.x - holeR - 3, y: holeCenter.y - holeR - 3, width: (holeR + 3) * 2, height: (holeR + 3) * 2))
        // Deep dark punched hole interior
        ctx.setFillColor(cgRGBA(0.04, 0.06, 0.08, 1.0))
        ctx.fillEllipse(in: CGRect(x: holeCenter.x - holeR, y: holeCenter.y - holeR, width: holeR * 2, height: holeR * 2))
        ctx.setStrokeColor(cgRGBA(0.20, 0.28, 0.34, 0.85))
        ctx.setLineWidth(2.0)
        ctx.strokeEllipse(in: CGRect(x: holeCenter.x - holeR, y: holeCenter.y - holeR, width: holeR * 2, height: holeR * 2))

        return ctx.makeImage()!
    }

    static func bakeJobLetter() -> CGImage {
        let w = 384, h = 512
        let ctx = makeRGBAContext(width: w, height: h)
        paintAgedPaperBackground(in: ctx, width: w, height: h, baseRGB: (0.972, 0.955, 0.912), seed: 2401)

        let ink = cgRGBA(0.12, 0.14, 0.17, 0.95)
        let accent = cgRGBA(0.14, 0.30, 0.42, 0.90)

        // Small geometric port/maritime header crest
        ctx.setStrokeColor(accent)
        ctx.setLineWidth(2.2)
        ctx.strokeEllipse(in: CGRect(x: 174, y: 454, width: 36, height: 36))
        ctx.move(to: CGPoint(x: 192, y: 484)); ctx.addLine(to: CGPoint(x: 192, y: 460))
        ctx.move(to: CGPoint(x: 181, y: 470)); ctx.addLine(to: CGPoint(x: 203, y: 470))
        ctx.strokePath()

        let titleFont = makeCTFont(name: "Georgia-Bold", size: 20, fallbackWeight: .bold)
        let subFont = makeCTFont(name: "HelveticaNeue-Bold", size: 17, fallbackWeight: .bold)
        drawCenteredText("SURAT PENEMPATAN KERJA", in: ctx, cx: 192, cy: 428, font: titleFont, color: ink, kern: 0.4, capCentered: true)
        drawCenteredText("KOTA PELABUHAN", in: ctx, cx: 192, cy: 400, font: subFont, color: accent, kern: 2.0, capCentered: true)

        // Letterhead double rule
        ctx.setStrokeColor(ink)
        ctx.setLineWidth(2.4)
        ctx.move(to: CGPoint(x: 28, y: 382)); ctx.addLine(to: CGPoint(x: 356, y: 382))
        ctx.strokePath()
        ctx.setLineWidth(1.0)
        ctx.move(to: CGPoint(x: 28, y: 377)); ctx.addLine(to: CGPoint(x: 356, y: 377))
        ctx.strokePath()

        // Highlighted callout box: MULAI: SENIN
        let boxRect = CGRect(x: 56, y: 318, width: 272, height: 42)
        ctx.setFillColor(cgRGBA(0.14, 0.30, 0.42, 0.10))
        ctx.fill(boxRect)
        ctx.setStrokeColor(accent)
        ctx.setLineWidth(1.6)
        ctx.stroke(boxRect)
        let startFont = makeCTFont(name: "Menlo-Bold", size: 22, fallbackWeight: .bold, monospaced: true)
        drawCenteredText("MULAI: SENIN", in: ctx, cx: 192, cy: boxRect.midY, font: startFont, color: cgRGBA(0.10, 0.22, 0.34, 0.96), kern: 1.4, capCentered: true)

        // Neat realistic fake body text lines
        let lineLengths: [CGFloat] = [312, 298, 318, 260, 0, 310, 322, 290, 305, 198, 0, 286, 240]
        var ly: CGFloat = 288.0
        ctx.setFillColor(cgRGBA(0.24, 0.26, 0.28, 0.56))
        for len in lineLengths {
            if len > 0 {
                ctx.fill(CGRect(x: 32, y: ly, width: len, height: 4.5))
            }
            ly -= 13.0
        }

        // Signature block bottom-right
        ctx.setStrokeColor(cgRGBA(0.15, 0.18, 0.25, 0.78))
        ctx.setLineWidth(2.0)
        ctx.setLineCap(.round)
        ctx.move(to: CGPoint(x: 236, y: 66))
        ctx.addCurve(to: CGPoint(x: 330, y: 74), control1: CGPoint(x: 262, y: 92), control2: CGPoint(x: 292, y: 48))
        ctx.strokePath()
        ctx.setLineWidth(1.2)
        ctx.move(to: CGPoint(x: 228, y: 46)); ctx.addLine(to: CGPoint(x: 344, y: 46))
        ctx.strokePath()

        // Official tilted circular indigo-blue ink stamp
        ctx.saveGState()
        ctx.translateBy(x: 118, y: 78)
        ctx.rotate(by: 0.22)
        let stampCol = cgRGBA(0.14, 0.24, 0.56, 0.68)
        ctx.setStrokeColor(stampCol)
        ctx.setLineWidth(3.0)
        ctx.strokeEllipse(in: CGRect(x: -42, y: -42, width: 84, height: 84))
        ctx.setLineWidth(1.3)
        ctx.strokeEllipse(in: CGRect(x: -35, y: -35, width: 70, height: 70))
        let stampFont = makeCTFont(name: "HelveticaNeue-Bold", size: 11, fallbackWeight: .bold)
        drawCenteredText("PELABUHAN", in: ctx, cx: 0, cy: 8, font: stampFont, color: stampCol, kern: 0.8, capCentered: true)
        drawCenteredText("• RESMI •", in: ctx, cx: 0, cy: -10, font: stampFont, color: stampCol, kern: 0.8, capCentered: true)
        ctx.restoreGState()

        return ctx.makeImage()!
    }

    static func bakeMechanicFolder() -> CGImage {
        let w = 384, h = 512
        let ctx = makeRGBAContext(width: w, height: h)

        // Sturdy warm golden-brown kraft cardboard folder
        if let ptr = ctx.data?.assumingMemoryBound(to: UInt8.self) {
            for y in 0..<h {
                let v = Double(y) / Double(h)
                for x in 0..<w {
                    let u = Double(x) / Double(w)
                    let fiber = fbm2D(u * 28.0, v * 28.0, 2501, octaves: 3)
                    let fleck = hash2D(x, y, 2502) > 0.955 ? -0.08 : 0.0
                    let spineShade = smoothstep(0.0, 0.085, u)
                    // Subtle top-right folder tab notch shading
                    let tabCut = (v < 0.065 && u < 0.54) ? 0.84 : 1.0

                    let r = (0.76 + (fiber - 0.5) * 0.08 + fleck) * (0.74 + 0.26 * spineShade) * tabCut
                    let g = (0.59 + (fiber - 0.5) * 0.07 + fleck) * (0.74 + 0.26 * spineShade) * tabCut
                    let b = (0.37 + (fiber - 0.5) * 0.05 + fleck) * (0.74 + 0.26 * spineShade) * tabCut

                    let idx = (y * w + x) * 4
                    ptr[idx]     = toByte(clamp01(r))
                    ptr[idx + 1] = toByte(clamp01(g))
                    ptr[idx + 2] = toByte(clamp01(b))
                    ptr[idx + 3] = 255
                }
            }
        }

        // Subtle folder tab top edge highlight & spine fold crease
        ctx.setStrokeColor(cgRGBA(0.42, 0.29, 0.14, 0.45))
        ctx.setLineWidth(2.5)
        ctx.move(to: CGPoint(x: 24, y: 0)); ctx.addLine(to: CGPoint(x: 24, y: 478))
        ctx.strokePath()

        ctx.setStrokeColor(cgRGBA(0.92, 0.82, 0.65, 0.45))
        ctx.setLineWidth(2.0)
        ctx.move(to: CGPoint(x: 206, y: 478))
        ctx.addLine(to: CGPoint(x: 222, y: 504))
        ctx.addLine(to: CGPoint(x: 374, y: 504))
        ctx.strokePath()

        // Printed cream-bordered label panel on upper center
        let labelRect = CGRect(x: 42, y: 244, width: 312, height: 158)
        ctx.setFillColor(cgRGBA(0.92, 0.87, 0.77, 0.88))
        ctx.addPath(roundedRectPath(labelRect, radius: 6))
        ctx.fillPath()
        ctx.setStrokeColor(cgRGBA(0.14, 0.22, 0.28, 0.85))
        ctx.setLineWidth(3.0)
        ctx.addPath(roundedRectPath(labelRect, radius: 6))
        ctx.strokePath()

        // Simple clean wrench silhouette above text
        ctx.saveGState()
        ctx.setStrokeColor(cgRGBA(0.16, 0.24, 0.30, 0.80))
        ctx.setLineWidth(4.5)
        ctx.setLineCap(.round)
        ctx.move(to: CGPoint(x: 168, y: 372))
        ctx.addLine(to: CGPoint(x: 226, y: 372))
        ctx.strokePath()
        ctx.setLineWidth(3.0)
        ctx.strokeEllipse(in: CGRect(x: 154, y: 363, width: 16, height: 18))
        ctx.strokeEllipse(in: CGRect(x: 224, y: 364, width: 14, height: 16))
        ctx.restoreGState()

        let titleFont = makeCTFont(name: "HelveticaNeue-CondensedBold", size: 30, fallbackWeight: .heavy)
        let subFont = makeCTFont(name: "HelveticaNeue-Bold", size: 21, fallbackWeight: .bold)
        drawCenteredText("PELATIHAN MEKANIK", in: ctx, cx: 198, cy: 322, font: titleFont, color: cgRGBA(0.11, 0.16, 0.22, 0.96), kern: 1.0, capCentered: true)

        ctx.setStrokeColor(cgRGBA(0.65, 0.28, 0.15, 0.75))
        ctx.setLineWidth(2.4)
        ctx.move(to: CGPoint(x: 74, y: 294)); ctx.addLine(to: CGPoint(x: 322, y: 294))
        ctx.strokePath()

        drawCenteredText("KOTA PELABUHAN", in: ctx, cx: 198, cy: 268, font: subFont, color: cgRGBA(0.18, 0.28, 0.35, 0.92), kern: 1.6, capCentered: true)

        // Subtle tab caption
        let tabFont = makeCTFont(name: "Menlo-Bold", size: 12, fallbackWeight: .bold, monospaced: true)
        drawCenteredText("BERKAS BIMA", in: ctx, cx: 296, cy: 491, font: tabFont, color: cgRGBA(0.24, 0.17, 0.09, 0.85), capCentered: true)

        return ctx.makeImage()!
    }

    // MARK: - Stopwatch Static Base Dial Baker

    static func bakeStopwatchBaseDial() -> CGImage {
        let w = 512, h = 512
        let ctx = makeRGBAContext(width: w, height: h)
        let cx: CGFloat = 256.0
        let cy: CGFloat = 256.0

        // Metallic brushed steel outer rim background
        if let metalGrad = CGGradient(
            colorsSpace: sharedRGBColorSpace,
            colors: [
                cgRGBA(0.86, 0.89, 0.91, 1.0),
                cgRGBA(0.56, 0.61, 0.65, 1.0),
                cgRGBA(0.88, 0.90, 0.92, 1.0),
                cgRGBA(0.42, 0.47, 0.51, 1.0)
            ] as CFArray,
            locations: [0.0, 0.35, 0.68, 1.0]
        ) {
            ctx.drawLinearGradient(metalGrad, start: CGPoint(x: 0, y: 512), end: CGPoint(x: 512, y: 0), options: [])
        }

        // Outer metallic bezel ring shadow
        ctx.setStrokeColor(cgRGBA(0.22, 0.25, 0.28, 0.95))
        ctx.setLineWidth(10.0)
        ctx.strokeEllipse(in: CGRect(x: 16, y: 16, width: 480, height: 480))

        // Crisp off-white silver dial face
        let faceRect = CGRect(x: 28, y: 28, width: 456, height: 456)
        ctx.saveGState()
        ctx.addEllipse(in: faceRect)
        ctx.clip()
        if let dialGrad = CGGradient(
            colorsSpace: sharedRGBColorSpace,
            colors: [
                cgRGBA(0.99, 0.99, 0.98, 1.0),
                cgRGBA(0.93, 0.95, 0.96, 1.0),
                cgRGBA(0.84, 0.87, 0.89, 1.0)
            ] as CFArray,
            locations: [0.0, 0.72, 1.0]
        ) {
            ctx.drawRadialGradient(
                dialGrad,
                startCenter: CGPoint(x: cx - 32, y: cy + 40),
                startRadius: 12,
                endCenter: CGPoint(x: cx, y: cy),
                endRadius: 235,
                options: [.drawsAfterEndLocation]
            )
        }
        ctx.restoreGState()

        // Inner hairline dial chapter ring
        ctx.setStrokeColor(cgRGBA(0.24, 0.29, 0.33, 0.45))
        ctx.setLineWidth(2.0)
        ctx.strokeEllipse(in: CGRect(x: 42, y: 42, width: 428, height: 428))

        // 60 crisp metallic/obsidian tick marks
        for i in 0..<60 {
            let angle = (Double(i) / 60.0) * 2.0 * Double.pi
            let sinA = CGFloat(sin(angle))
            let cosA = CGFloat(cos(angle))
            let isMajor = (i % 5 == 0)
            let isQuarter = (i % 15 == 0)
            let rOuter: CGFloat = 214.0
            let rInner: CGFloat = isQuarter ? 182.0 : (isMajor ? 188.0 : 200.0)

            ctx.setStrokeColor(isQuarter ? cgRGBA(0.10, 0.14, 0.17, 1.0) : (isMajor ? cgRGBA(0.18, 0.22, 0.25, 0.95) : cgRGBA(0.32, 0.37, 0.40, 0.75)))
            ctx.setLineWidth(isQuarter ? 5.0 : (isMajor ? 3.5 : 1.8))
            ctx.setLineCap(.round)
            ctx.move(to: CGPoint(x: cx + sinA * rInner, y: cy + cosA * rInner))
            ctx.addLine(to: CGPoint(x: cx + sinA * rOuter, y: cy + cosA * rOuter))
            ctx.strokePath()
        }

        // Cardinal second markings: 60 / 15 / 30 / 45 (clear of central digital LCD)
        let numFont = makeCTFont(name: "HelveticaNeue-Bold", size: 19, fallbackWeight: .bold)
        let numCol = cgRGBA(0.18, 0.22, 0.25, 0.90)
        drawCenteredText("60", in: ctx, cx: cx, cy: cy + 166, font: numFont, color: numCol, capCentered: true)
        drawCenteredText("15", in: ctx, cx: cx + 167, cy: cy, font: numFont, color: numCol, capCentered: true)
        drawCenteredText("30", in: ctx, cx: cx, cy: cy - 166, font: numFont, color: numCol, capCentered: true)
        drawCenteredText("45", in: ctx, cx: cx - 167, cy: cy, font: numFont, color: numCol, capCentered: true)

        return ctx.makeImage()!
    }

    // MARK: - Procedural HDR-Feel Equirectangular Environment Maps (512x256)

    static func bakeEnvironment(tod: TimeOfDay) -> CGImage {
        let w = 512, h = 256
        let ctx = makeRGBAContext(width: w, height: h)
        guard let ptr = ctx.data?.assumingMemoryBound(to: UInt8.self) else { return ctx.makeImage()! }

        for py in 0..<h {
            // py=0 -> zenith (+pi/2), py=h/2 -> horizon (0), py=h-1 -> nadir (-pi/2)
            let v = (Double(py) + 0.5) / Double(h)
            let elev = (0.5 - v) * Double.pi
            let cosE = cos(elev)
            let sinE = sin(elev)

            for px in 0..<w {
                let u = (Double(px) + 0.5) / Double(w)
                let azim = (u - 0.5) * 2.0 * Double.pi
                let dx = cosE * sin(azim)
                let dy = sinE
                let dz = cosE * cos(azim)

                var r = 0.0, g = 0.0, b = 0.0

                switch tod {
                case .morning:
                    // Sun back-right: azimuth +55 deg, elevation +28 deg
                    let sunA = 55.0 * Double.pi / 180.0
                    let sunE = 28.0 * Double.pi / 180.0
                    let sx = cos(sunE) * sin(sunA)
                    let sy = sin(sunE)
                    let sz = cos(sunE) * cos(sunA)
                    let sunDot = max(0.0, dx * sx + dy * sy + dz * sz)

                    if dy >= 0.0 {
                        let tSky = pow(dy, 0.55)
                        // Bright crisp cerulean zenith -> luminous pale horizon haze
                        r = lerp(0.84, 0.30, tSky)
                        g = lerp(0.92, 0.65, tSky)
                        b = lerp(0.97, 0.92, tSky)

                        // Soft coastal clouds near lower sky
                        let cloud = smoothstep(0.55, 0.85, fbm2D(u * 10.0, dy * 6.0, 3101, octaves: 3)) * smoothstep(0.02, 0.25, dy) * (1.0 - smoothstep(0.32, 0.62, dy))
                        r = lerp(r, 0.99, cloud * 0.45)
                        g = lerp(g, 0.99, cloud * 0.45)
                        b = lerp(b, 0.98, cloud * 0.45)

                        // Dazzling pale morning sun hotspot + wide atmospheric glow
                        let halo = pow(sunDot, 10.0) * 0.42
                        let core = pow(sunDot, 180.0) * 1.4
                        r += halo * 1.00 + core * 1.00
                        g += halo * 0.96 + core * 0.99
                        b += halo * 0.86 + core * 0.94
                    } else {
                        // Luminous chalk-white salt-flat bounce bottom half!
                        let tGround = pow(-dy, 0.45)
                        let bounceBias = 0.07 * pow(sunDot, 3.0)
                        r = lerp(0.93, 0.80, tGround) + bounceBias
                        g = lerp(0.94, 0.84, tGround) + bounceBias
                        b = lerp(0.93, 0.86, tGround) + bounceBias * 0.8
                    }

                case .noonFlashback:
                    // High clean tropical overhead sun (+68 deg)
                    let sunA = 20.0 * Double.pi / 180.0
                    let sunE = 68.0 * Double.pi / 180.0
                    let sx = cos(sunE) * sin(sunA)
                    let sy = sin(sunE)
                    let sz = cos(sunE) * cos(sunA)
                    let sunDot = max(0.0, dx * sx + dy * sy + dz * sz)

                    if dy >= 0.0 {
                        let tSky = pow(dy, 0.58)
                        r = lerp(0.86, 0.26, tSky)
                        g = lerp(0.93, 0.60, tSky)
                        b = lerp(0.98, 0.91, tSky)
                        let halo = pow(sunDot, 12.0) * 0.36
                        let core = pow(sunDot, 160.0) * 1.35
                        r += halo + core
                        g += halo + core
                        b += halo * 0.96 + core
                    } else {
                        // Bright crisp neutral-white ground bounce
                        let tGround = pow(-dy, 0.48)
                        r = lerp(0.92, 0.82, tGround)
                        g = lerp(0.93, 0.84, tGround)
                        b = lerp(0.93, 0.86, tGround)
                    }

                case .sunset:
                    // Warm amber-peach low sun on horizon (-58 deg, +9 deg)
                    let sunA = -58.0 * Double.pi / 180.0
                    let sunE = 9.0 * Double.pi / 180.0
                    let sx = cos(sunE) * sin(sunA)
                    let sy = sin(sunE)
                    let sz = cos(sunE) * cos(sunA)
                    let sunDot = max(0.0, dx * sx + dy * sy + dz * sz)

                    if dy >= 0.0 {
                        let tMid = smoothstep(0.0, 0.28, dy)
                        let tHigh = smoothstep(0.20, 0.85, dy)
                        // Horizon amber-peach -> rose coral -> deep coastal turquoise-slate zenith
                        var sr = lerp(0.99, 0.78, tMid)
                        var sg = lerp(0.66, 0.46, tMid)
                        var sb = lerp(0.38, 0.42, tMid)
                        sr = lerp(sr, 0.13, tHigh)
                        sg = lerp(sg, 0.30, tHigh)
                        sb = lerp(sb, 0.40, tHigh)

                        let glow = pow(sunDot, 5.0) * 0.55
                        let core = pow(sunDot, 130.0) * 1.45
                        r = sr + glow * 1.00 + core * 1.00
                        g = sg + glow * 0.64 + core * 0.86
                        b = sb + glow * 0.30 + core * 0.52
                    } else {
                        // Warm golden-ivory salt bounce with specular sunset path
                        let tGround = pow(-dy, 0.50)
                        let reflDot = max(0.0, dx * sx - dy * sy + dz * sz)
                        let sheen = pow(reflDot, 14.0) * 0.45
                        r = lerp(0.86, 0.52, tGround) + sheen * 0.95
                        g = lerp(0.68, 0.44, tGround) + sheen * 0.62
                        b = lerp(0.50, 0.38, tGround) + sheen * 0.30
                    }

                case .busSunset:
                    // Cozy dark vintage teal bus interior ceiling/left + glowing golden-orange sunset window rectangle on right!
                    // Right-side window window spans azimuth +55°..+125° (dx > 0) and elevation -8°..+28°
                    let winA = abs(azim - (90.0 * Double.pi / 180.0))
                    let winE = abs(elev - (10.0 * Double.pi / 180.0))
                    let inWinX = 1.0 - smoothstep(0.50, 0.62, winA)
                    let inWinY = 1.0 - smoothstep(0.24, 0.33, winE)
                    let winMask = inWinX * inWinY

                    // Base cozy dark teal interior
                    if dy >= 0.0 {
                        // Dark teal bus ceiling
                        r = lerp(0.11, 0.07, dy)
                        g = lerp(0.24, 0.17, dy)
                        b = lerp(0.26, 0.19, dy)
                    } else {
                        // Warm dark bus floor & vinyl seats bounce
                        let tF = -dy
                        r = lerp(0.16, 0.11, tF)
                        g = lerp(0.21, 0.13, tF)
                        b = lerp(0.20, 0.12, tF)
                    }

                    // Soft warm sunset bounce projected onto opposite left wall (azim ~ -90 deg)
                    let leftWallDot = max(0.0, -dx) * (1.0 - abs(dy))
                    r += pow(leftWallDot, 2.5) * 0.30
                    g += pow(leftWallDot, 2.5) * 0.18
                    b += pow(leftWallDot, 2.5) * 0.08

                    // Glowing golden-orange sunset window on right
                    if winMask > 0.001 {
                        let winT = clamp01((elev + 0.15) / 0.52)
                        let wr = lerp(1.00, 0.98, winT)
                        let wg = lerp(0.86, 0.54, winT)
                        let wb = lerp(0.46, 0.20, winT)
                        r = lerp(r, wr * 1.15, winMask)
                        g = lerp(g, wg * 1.12, winMask)
                        b = lerp(b, wb * 1.05, winMask)
                    }
                }

                // Soft filmic tone-curve compression into [0, 1]
                let rr = r / (1.0 + max(0.0, r - 0.85) * 0.55)
                let gg = g / (1.0 + max(0.0, g - 0.85) * 0.55)
                let bb = b / (1.0 + max(0.0, b - 0.85) * 0.55)

                let idx = (py * w + px) * 4
                ptr[idx]     = toByte(clamp01(rr))
                ptr[idx + 1] = toByte(clamp01(gg))
                ptr[idx + 2] = toByte(clamp01(bb))
                ptr[idx + 3] = 255
            }
        }
        return ctx.makeImage()!
    }
}
