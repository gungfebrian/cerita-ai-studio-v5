#!/usr/bin/env python3
"""
Generates high-craft textures & Editorial Serif Subtitle burner for AURA VIDEO ("JANGAN BANGUNIN ASEP").
Uses macOS CoreGraphics/CoreText (via Swift tiny helper or Pillow/FFmpeg) for razor-sharp serif typography.
"""
import subprocess
from pathlib import Path

TEX_DIR = Path("/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Aura-Video/Assets/Textures")
TEX_DIR.mkdir(parents=True, exist_ok=True)
SIGN_PNG = TEX_DIR / "sign_jangan_bangunin.png"

SWIFT_SIGN = r'''
import Foundation
import CoreGraphics
import CoreText
import AppKit
import ImageIO
import UniformTypeIdentifiers

let W = 1024, H = 560
let cs = CGColorSpaceCreateDeviceRGB()
let ctx = CGContext(data: nil, width: W, height: H, bitsPerComponent: 8, bytesPerRow: W*4,
                    space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
// Weathered warm rustic timber planks
ctx.setFillColor(red: 0.30, green: 0.18, blue: 0.09, alpha: 1.0)
ctx.fill(CGRect(x: 0, y: 0, width: W, height: H))
for i in 0..<4 {
    let y = CGFloat(i) * CGFloat(H) / 4.0
    ctx.setFillColor(red: 0.12, green: 0.07, blue: 0.03, alpha: 0.75)
    ctx.fill(CGRect(x: 0, y: y, width: CGFloat(W), height: 7))
}
// Subtle wood grain lines
ctx.setStrokeColor(red: 0.22, green: 0.12, blue: 0.06, alpha: 0.45)
ctx.setLineWidth(3)
for g in 0..<28 {
    let y = CGFloat(g) * 20.0 + 8.0
    ctx.move(to: CGPoint(x: 0, y: y)); ctx.addLine(to: CGPoint(x: CGFloat(W), y: y + sin(CGFloat(g))*6)); ctx.strokePath()
}
// Rusty corner nails
ctx.setFillColor(red: 0.12, green: 0.11, blue: 0.12, alpha: 0.9)
for (nx, ny) in [(48.0, 48.0), (976.0, 48.0), (48.0, 512.0), (976.0, 512.0)] {
    ctx.fillEllipse(in: CGRect(x: nx-12, y: ny-12, width: 24, height: 24))
}
func drawText(_ s: String, size: CGFloat, y: CGFloat, col: NSColor) {
    let font = CTFontCreateWithName("ChalkboardSE-Bold" as CFString, size, nil)
    let attr = NSAttributedString(string: s, attributes: [.font: font, .foregroundColor: col])
    let line = CTLineCreateWithAttributedString(attr)
    var a: CGFloat = 0, d: CGFloat = 0, l: CGFloat = 0
    let tw = CGFloat(CTLineGetTypographicBounds(line, &a, &d, &l))
    ctx.textPosition = CGPoint(x: (CGFloat(W) - tw) * 0.5, y: y - (a - d) * 0.5)
    CTLineDraw(line, ctx)
}
let cream = NSColor(calibratedRed: 0.96, green: 0.93, blue: 0.84, alpha: 0.96)
let gold = NSColor(calibratedRed: 1.0, green: 0.84, blue: 0.36, alpha: 0.98)
drawText("JANGAN", size: 112, y: 405, col: cream)
drawText("BANGUNIN", size: 108, y: 270, col: cream)
drawText("ASEP!", size: 122, y: 128, col: gold)

let img = ctx.makeImage()!
let out = CommandLine.arguments[1]
let dest = CGImageDestinationCreateWithURL(URL(fileURLWithPath: out) as CFURL, UTType.png.identifier as CFString, 1, nil)!
CGImageDestinationAddImage(dest, img, nil)
CGImageDestinationFinalize(dest)
print("SAVED_SIGN:", out)
'''

if __name__ == "__main__":
    tmp = TEX_DIR / "_make_sign.swift"
    tmp.write_text(SWIFT_SIGN)
    subprocess.run(["swift", str(tmp), str(SIGN_PNG)], check=True)
    tmp.unlink(missing_ok=True)
