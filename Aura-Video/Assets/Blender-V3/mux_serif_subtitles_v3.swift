import Foundation
import CoreGraphics
import CoreText
import AppKit
import ImageIO

struct AuraLine: Decodable {
    let id: String
    let speaker: String
    let subtitle_style_key: String
    let start: Double
    let end: Double
    let sub: String
}
struct AuraTimeline: Decodable {
    let fps: Int
    let total_frames_24fps: Int
    let lines: [AuraLine]
}

let args = CommandLine.arguments
let framesDir = args[1]
let tlPath = args[2]

let tl = try! JSONDecoder().decode(AuraTimeline.self, from: Data(contentsOf: URL(fileURLWithPath: tlPath)))
let W = 1080, H = 1920
let cs = CGColorSpaceCreateDeviceRGB()
let bi = CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue
var buf = [UInt8](repeating: 0, count: W * H * 4)

let fontDefault = CTFontCreateWithName("Georgia-Bold" as CFString, 56, nil)
let fontGold = CTFontCreateWithName("Georgia-Bold" as CFString, 62, nil)
let fontItalic = CTFontCreateWithName("Georgia-BoldItalic" as CFString, 54, nil)
let fontAsep = CTFontCreateWithName("Georgia-Bold" as CFString, 58, nil)

func drawStrokedLine(ctx: CGContext, text: String, font: CTFont, fillCol: NSColor, centerX: CGFloat, centerY: CGFloat, strokeWidth: CGFloat) {
    let maxW: CGFloat = 900.0
    var useFont = font
    var useSW = strokeWidth
    let probeAttr = NSAttributedString(string: text, attributes: [.font: useFont])
    let probeLine = CTLineCreateWithAttributedString(probeAttr)
    let rawW = CGFloat(CTLineGetTypographicBounds(probeLine, nil, nil, nil))
    if rawW > maxW {
        let ratio = maxW / rawW
        useFont = CTFontCreateCopyWithAttributes(font, CTFontGetSize(font) * ratio, nil, nil)
        useSW = max(6.5, strokeWidth * ratio)
    }

    let strokeAttr = NSAttributedString(string: text, attributes: [
        .font: useFont,
        .strokeColor: NSColor(calibratedRed: 0.02, green: 0.02, blue: 0.05, alpha: 0.96),
        .strokeWidth: useSW
    ])
    let sLine = CTLineCreateWithAttributedString(strokeAttr)
    var a: CGFloat = 0, d: CGFloat = 0, l: CGFloat = 0
    let tw = CGFloat(CTLineGetTypographicBounds(sLine, &a, &d, &l))
    let px = centerX - tw * 0.5
    let py = centerY - (a - d) * 0.5

    ctx.saveGState()
    ctx.setShadow(offset: CGSize(width: 0, height: -4), blur: 10, color: CGColor(red: 0, green: 0, blue: 0, alpha: 0.88))
    ctx.textPosition = CGPoint(x: px, y: py)
    CTLineDraw(sLine, ctx)
    ctx.restoreGState()

    let fillAttr = NSAttributedString(string: text, attributes: [.font: useFont, .foregroundColor: fillCol])
    let fLine = CTLineCreateWithAttributedString(fillAttr)
    ctx.textPosition = CGPoint(x: px, y: py)
    CTLineDraw(fLine, ctx)
}

for fr in 0..<tl.total_frames_24fps {
    autoreleasepool {
        let p = String(format: "%@/f_%05d.png", framesDir, fr)
        guard let src = CGImageSourceCreateWithURL(URL(fileURLWithPath: p) as CFURL, nil),
              let cg = CGImageSourceCreateImageAtIndex(src, 0, nil)
        else { fputs("ERROR missing frame \(p)\n", stderr); exit(4) }

        buf.withUnsafeMutableBytes { ptr in
            let ctx = CGContext(data: ptr.baseAddress, width: W, height: H, bitsPerComponent: 8, bytesPerRow: W * 4, space: cs, bitmapInfo: bi)!
            ctx.draw(cg, in: CGRect(x: 0, y: 0, width: W, height: H))

            let t = Double(fr) / Double(tl.fps)
            var active: AuraLine? = nil
            for ln in tl.lines {
                if t >= ln.start - 0.03 && t <= ln.end + 0.12 { active = ln; break }
            }
            if let ln = active {
                let rows = ln.sub.split(separator: "\n", omittingEmptySubsequences: false).map(String.init)
                let font: CTFont
                let col: NSColor
                let sw: CGFloat
                switch ln.subtitle_style_key {
                case "boss_gold":
                    font = fontGold
                    col = NSColor(calibratedRed: 1.0, green: 0.85, blue: 0.36, alpha: 1.0)
                    sw = 11.0
                case "asep_jomok":
                    font = fontAsep
                    col = NSColor(calibratedRed: 1.0, green: 0.88, blue: 0.94, alpha: 1.0) // #FFE0F0 soft blush diva ivory
                    sw = 10.0
                case "dedi_italic":
                    font = fontItalic
                    col = NSColor(calibratedRed: 0.96, green: 0.97, blue: 1.0, alpha: 1.0)
                    sw = 9.0
                case "alien_radio":
                    font = fontItalic
                    col = NSColor(calibratedRed: 0.61, green: 1.0, blue: 0.75, alpha: 1.0) // #9CFFBE phosphor emerald
                    sw = 9.5
                case "alien_normal":
                    font = fontDefault
                    col = NSColor(calibratedRed: 0.78, green: 1.0, blue: 0.88, alpha: 1.0)
                    sw = 9.5
                default:
                    font = fontDefault
                    col = NSColor(calibratedRed: 0.98, green: 0.97, blue: 0.94, alpha: 1.0)
                    sw = 9.5
                }

                let baseY: CGFloat = 445.0
                let lineH: CGFloat = (ln.subtitle_style_key == "boss_gold") ? 76.0 : 70.0
                if ln.subtitle_style_key == "hook_gold_bar" {
                    ctx.setFillColor(red: 1.0, green: 0.84, blue: 0.36, alpha: 0.92)
                    ctx.fill(CGRect(x: CGFloat(W)*0.5 - 125, y: baseY + CGFloat(rows.count)*lineH*0.5 + 26, width: 250, height: 3))
                }
                for (ri, rTxt) in rows.enumerated() {
                    let cy = baseY + CGFloat(rows.count - 1 - ri) * lineH - CGFloat(rows.count - 1) * lineH * 0.5
                    drawStrokedLine(ctx: ctx, text: rTxt, font: font, fillCol: col, centerX: CGFloat(W)*0.5, centerY: cy, strokeWidth: sw)
                }
            }
        }
        let wrote = buf.withUnsafeBytes { fwrite($0.baseAddress!, 1, $0.count, stdout) }
        if wrote != buf.count { fputs("ERROR broken pipe\n", stderr); exit(5) }
    }
}
fflush(stdout)
