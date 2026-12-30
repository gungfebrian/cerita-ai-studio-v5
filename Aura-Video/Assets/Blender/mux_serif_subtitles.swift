import Foundation
import CoreGraphics
import CoreText
import AppKit
import ImageIO

struct AuraLine: Decodable {
    let id: String
    let speaker: String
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
let fontGold = CTFontCreateWithName("Georgia-Bold" as CFString, 64, nil)
let fontItalic = CTFontCreateWithName("Georgia-BoldItalic" as CFString, 54, nil)
let fontAsep = CTFontCreateWithName("Georgia-Bold" as CFString, 58, nil)

func drawStrokedLine(ctx: CGContext, text: String, font: CTFont, fillCol: NSColor, centerX: CGFloat, centerY: CGFloat, strokeWidth: CGFloat) {
    // 1. Thick crisp dark outline stroke
    let strokeAttr = NSAttributedString(string: text, attributes: [
        .font: font,
        .strokeColor: NSColor(calibratedRed: 0.03, green: 0.03, blue: 0.06, alpha: 0.96),
        .strokeWidth: strokeWidth
    ])
    let sLine = CTLineCreateWithAttributedString(strokeAttr)
    var a: CGFloat = 0, d: CGFloat = 0, l: CGFloat = 0
    let tw = CGFloat(CTLineGetTypographicBounds(sLine, &a, &d, &l))
    let px = centerX - tw * 0.5
    let py = centerY - (a - d) * 0.5

    // Soft drop shadow behind stroke
    ctx.saveGState()
    ctx.setShadow(offset: CGSize(width: 0, height: -4), blur: 8, color: CGColor(red: 0, green: 0, blue: 0, alpha: 0.85))
    ctx.textPosition = CGPoint(x: px, y: py)
    CTLineDraw(sLine, ctx)
    ctx.restoreGState()

    // 2. Crisp filled serif foreground
    let fillAttr = NSAttributedString(string: text, attributes: [.font: font, .foregroundColor: fillCol])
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
                if t >= ln.start - 0.03 && t <= ln.end + 0.14 { active = ln; break }
            }
            if let ln = active {
                let isBossShout = (ln.speaker == "pendekar" || ln.speaker == "raksasa") && ln.id != "A07_Pendekar_Huh" && ln.id != "A16_Raksasa_Sorry"
                let rawSub = isBossShout ? ln.sub.uppercased() : ln.sub
                let rows = rawSub.split(separator: "\n", omittingEmptySubsequences: false).map(String.init)

                let font: CTFont
                let col: NSColor
                let sw: CGFloat
                if isBossShout {
                    font = fontGold
                    col = NSColor(calibratedRed: 1.0, green: 0.85, blue: 0.36, alpha: 1.0)
                    sw = 11.0
                } else if ln.speaker == "ujang" {
                    font = fontItalic
                    col = NSColor(calibratedRed: 0.96, green: 0.97, blue: 1.0, alpha: 1.0)
                    sw = 9.0
                } else if ln.speaker == "asep" {
                    font = fontAsep
                    col = NSColor(calibratedRed: 0.90, green: 0.98, blue: 1.0, alpha: 1.0)
                    sw = 10.0
                } else {
                    font = fontDefault
                    col = NSColor(calibratedRed: 0.98, green: 0.97, blue: 0.94, alpha: 1.0)
                    sw = 9.5
                }

                // Subtle decorative gold rule on opening hook matching @idlemerchantrng!
                let baseY: CGFloat = 445.0
                let lineH: CGFloat = isBossShout ? 78.0 : 70.0
                if ln.id == "A01_Narator_Hook1" {
                    ctx.setFillColor(red: 1.0, green: 0.84, blue: 0.36, alpha: 0.90)
                    ctx.fill(CGRect(x: CGFloat(W)*0.5 - 120, y: baseY + CGFloat(rows.count)*lineH*0.5 + 26, width: 240, height: 3))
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
