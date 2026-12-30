import Foundation
import SceneKit
import CoreGraphics
import AppKit
import Darwin

// MARK: - Math, Easing & Cinema Utilities

@inline(__always) func clamp01(_ x: Double) -> Double { max(0.0, min(1.0, x)) }
@inline(__always) func clamp(_ x: Double, _ lo: Double, _ hi: Double) -> Double { max(lo, min(hi, x)) }
@inline(__always) func lerp(_ a: Double, _ b: Double, _ t: Double) -> Double { a + (b - a) * t }

@inline(__always)
func smoothstep(_ e0: Double, _ e1: Double, _ x: Double) -> Double {
    if e1 == e0 { return x < e0 ? 0.0 : 1.0 }
    let t = clamp01((x - e0) / (e1 - e0))
    return t * t * (3.0 - 2.0 * t)
}

@inline(__always) func deg2rad(_ d: Double) -> CGFloat { CGFloat(d * Double.pi / 180.0) }
@inline(__always) func v3(_ x: Double, _ y: Double, _ z: Double) -> SCNVector3 { SCNVector3(CGFloat(x), CGFloat(y), CGFloat(z)) }
@inline(__always) func lerpV3(_ a: SCNVector3, _ b: SCNVector3, _ t: Double) -> SCNVector3 {
    let f = CGFloat(t)
    return SCNVector3(a.x + (b.x - a.x) * f, a.y + (b.y - a.y) * f, a.z + (b.z - a.z) * f)
}
@inline(__always) func distV3(_ a: SCNVector3, _ b: SCNVector3) -> Double {
    let dx = Double(a.x - b.x), dy = Double(a.y - b.y), dz = Double(a.z - b.z)
    return sqrt(dx*dx + dy*dy + dz*dz)
}

func colorRGB(_ r: Double, _ g: Double, _ b: Double, _ a: Double = 1.0) -> NSColor {
    NSColor(calibratedRed: CGFloat(clamp01(r)), green: CGFloat(clamp01(g)), blue: CGFloat(clamp01(b)), alpha: CGFloat(clamp01(a)))
}

func lerpColor(_ r1: Double, _ g1: Double, _ b1: Double, _ r2: Double, _ g2: Double, _ b2: Double, _ t: Double) -> NSColor {
    colorRGB(lerp(r1, r2, t), lerp(g1, g2, t), lerp(b1, b2, t))
}

// MARK: - Verified Outward-Normal Procedural Organic Designer-Vinyl Meshes (ZERO Boxy Heads!)

/// Builds a smooth sculpted organic ovoid/pear Designer-Vinyl head (Pop Mart / Nendoroid proportion)
/// with GUARANTEED outward CCW winding and outward smooth normals!
func makeSculptedOvoidHead(
    rx: Double = 0.165,
    ry: Double = 0.160,
    rz: Double = 0.156,
    latSegs: Int = 36,
    lonSegs: Int = 48,
    material: SCNMaterial
) -> SCNGeometry {
    var verts: [SCNVector3] = []
    var norms: [SCNVector3] = []
    var uvs: [CGPoint] = []
    var indices: [UInt32] = []

    verts.reserveCapacity((latSegs + 1) * (lonSegs + 1))
    norms.reserveCapacity((latSegs + 1) * (lonSegs + 1))
    uvs.reserveCapacity((latSegs + 1) * (lonSegs + 1))

    // Standard right-handed spherical parameterization:
    // v in [0, pi] (+Y top -> -Y bottom); u in [0, 2pi] around Y:
    // nx = sinV * sinU, ny = cosV, nz = sinV * cosU (so u = 0 is +Z front face!)
    func evalPoint(_ u: Double, _ v: Double) -> (Double, Double, Double) {
        let sinV = sin(v)
        let cosV = cos(v)
        let nx = sinV * sin(u)
        let ny = cosV
        let nz = sinV * cos(u)

        // Soft Kindchenschema cheek fullness on lower front-sides
        let cheekBand = exp(-pow((ny + 0.22) / 0.34, 2.0))
        let frontMask = max(0.0, nz)
        let cheekW = 1.0 + 0.068 * cheekBand * (0.45 + 0.55 * abs(nx))
        let cheekF = 1.0 + 0.036 * cheekBand * frontMask

        // Subtle rounded chin taper
        let chinMask = smoothstep(-0.46, -0.95, ny)
        let chinTaper = 1.0 - 0.11 * chinMask

        return (
            nx * rx * cheekW * chinTaper,
            ny * ry * (1.0 - 0.03 * chinMask),
            nz * rz * cheekF * chinTaper
        )
    }

    let eps = 1e-3
    for iv in 0...latSegs {
        let vf = Double(iv) / Double(latSegs)
        let v = max(1e-4, min(Double.pi - 1e-4, vf * Double.pi))
        for iu in 0...lonSegs {
            let uf = Double(iu) / Double(lonSegs)
            let u = uf * Double.pi * 2.0
            let p = evalPoint(u, v)
            verts.append(v3(p.0, p.1, p.2))
            uvs.append(CGPoint(x: uf, y: vf))

            let pu = evalPoint(u + eps, v)
            let pv = evalPoint(u, min(Double.pi - 1e-5, v + eps))
            let du = (pu.0 - p.0, pu.1 - p.1, pu.2 - p.2)
            let dv = (pv.0 - p.0, pv.1 - p.1, pv.2 - p.2)
            var nx = dv.1 * du.2 - dv.2 * du.1
            var ny = dv.2 * du.0 - dv.0 * du.2
            var nz = dv.0 * du.1 - dv.1 * du.0
            // Guarantee outward orientation!
            if nx * p.0 + ny * p.1 + nz * p.2 < 0.0 {
                nx = -nx; ny = -ny; nz = -nz
            }
            let len = sqrt(nx*nx + ny*ny + nz*nz)
            if len > 1e-9 { nx /= len; ny /= len; nz /= len } else { nx = 0; ny = (v < Double.pi * 0.5 ? 1 : -1); nz = 0 }
            norms.append(v3(nx, ny, nz))
        }
    }

    let stride = lonSegs + 1
    for iv in 0..<latSegs {
        for iu in 0..<lonSegs {
            let a = UInt32(iv * stride + iu)
            let b = UInt32((iv + 1) * stride + iu)
            let c = UInt32((iv + 1) * stride + (iu + 1))
            let d = UInt32(iv * stride + (iu + 1))
            // Check CCW outward triangle orientation against vertex normal at `a`
            let pa = verts[Int(a)], pb = verts[Int(b)], pd = verts[Int(d)], na = norms[Int(a)]
            let e1x = Double(pb.x - pa.x), e1y = Double(pb.y - pa.y), e1z = Double(pb.z - pa.z)
            let e2x = Double(pd.x - pa.x), e2y = Double(pd.y - pa.y), e2z = Double(pd.z - pa.z)
            let cx = e1y * e2z - e1z * e2y
            let cy = e1z * e2x - e1x * e2z
            let cz = e1x * e2y - e1y * e2x
            let dotN = cx * Double(na.x) + cy * Double(na.y) + cz * Double(na.z)
            if dotN >= 0.0 {
                indices.append(contentsOf: [a, b, d, b, c, d])
            } else {
                indices.append(contentsOf: [a, d, b, b, d, c])
            }
        }
    }

    let geo = SCNGeometry(
        sources: [SCNGeometrySource(vertices: verts), SCNGeometrySource(normals: norms), SCNGeometrySource(textureCoordinates: uvs)],
        elements: [SCNGeometryElement(indices: indices, primitiveType: .triangles)]
    )
    geo.firstMaterial = material
    return geo
}

/// Smooth rounded designer-vinyl tapered shirt/torso lathe mesh with guaranteed outward normals & winding.
func makeSculptedTorso(
    topRx: Double = 0.104,
    topRz: Double = 0.082,
    botRx: Double = 0.128,
    botRz: Double = 0.098,
    height: Double = 0.270,
    latSegs: Int = 20,
    lonSegs: Int = 32,
    material: SCNMaterial
) -> SCNGeometry {
    var verts: [SCNVector3] = []
    var norms: [SCNVector3] = []
    var uvs: [CGPoint] = []
    var indices: [UInt32] = []

    func eval(_ u: Double, _ t: Double) -> (Double, Double, Double) {
        let y = (t - 0.5) * height
        var rProfile = 1.0
        if t < 0.14 {
            let k = t / 0.14
            rProfile = sqrt(max(0.02, 1.0 - pow(1.0 - k, 2.0)))
        } else if t > 0.80 {
            let k = (t - 0.80) / 0.20
            rProfile = sqrt(max(0.02, 1.0 - pow(k, 2.0)))
        }
        let rx = lerp(botRx, topRx, smoothstep(0.10, 0.85, t)) * rProfile
        let rz = lerp(botRz, topRz, smoothstep(0.10, 0.85, t)) * rProfile
        return (sin(u) * rx, y, cos(u) * rz)
    }

    let eps = 1e-3
    for iv in 0...latSegs {
        let tf = Double(iv) / Double(latSegs)
        let t = max(1e-4, min(1.0 - 1e-4, tf))
        for iu in 0...lonSegs {
            let uf = Double(iu) / Double(lonSegs)
            let u = uf * Double.pi * 2.0
            let p = eval(u, t)
            verts.append(v3(p.0, p.1, p.2))
            uvs.append(CGPoint(x: uf, y: 1.0 - tf))

            let pu = eval(u + eps, t)
            let pt = eval(u, min(1.0 - 1e-5, t + eps))
            let du = (pu.0 - p.0, pu.1 - p.1, pu.2 - p.2)
            let dt = (pt.0 - p.0, pt.1 - p.1, pt.2 - p.2)
            var nx = du.1 * dt.2 - du.2 * dt.1
            var ny = du.2 * dt.0 - du.0 * dt.2
            var nz = du.0 * dt.1 - du.1 * dt.0
            if nx * p.0 + ny * p.1 + nz * p.2 < 0.0 {
                nx = -nx; ny = -ny; nz = -nz
            }
            let len = sqrt(nx*nx + ny*ny + nz*nz)
            if len > 1e-9 { nx /= len; ny /= len; nz /= len } else { nx = 0; ny = (t > 0.5 ? 1 : -1); nz = 0 }
            norms.append(v3(nx, ny, nz))
        }
    }

    let stride = lonSegs + 1
    for iv in 0..<latSegs {
        for iu in 0..<lonSegs {
            let a = UInt32(iv * stride + iu)
            let b = UInt32((iv + 1) * stride + iu)
            let c = UInt32((iv + 1) * stride + (iu + 1))
            let d = UInt32(iv * stride + (iu + 1))
            let pa = verts[Int(a)], pb = verts[Int(b)], pd = verts[Int(d)], na = norms[Int(a)]
            let e1x = Double(pb.x - pa.x), e1y = Double(pb.y - pa.y), e1z = Double(pb.z - pa.z)
            let e2x = Double(pd.x - pa.x), e2y = Double(pd.y - pa.y), e2z = Double(pd.z - pa.z)
            let dotN = (e1y * e2z - e1z * e2y) * Double(na.x) + (e1z * e2x - e1x * e2z) * Double(na.y) + (e1x * e2y - e1y * e2x) * Double(na.z)
            if dotN >= 0.0 {
                indices.append(contentsOf: [a, b, d, b, c, d])
            } else {
                indices.append(contentsOf: [a, d, b, b, d, c])
            }
        }
    }

    let geo = SCNGeometry(
        sources: [SCNGeometrySource(vertices: verts), SCNGeometrySource(normals: norms), SCNGeometrySource(textureCoordinates: uvs)],
        elements: [SCNGeometryElement(indices: indices, primitiveType: .triangles)]
    )
    geo.firstMaterial = material
    return geo
}

// MARK: - Procedural Tactile PBR Textures (Warm Skin + Rosy Cheeks, Woven Cotton, Weathered Wood, Props)

final class V3TextureBank {
    /// Generates clean neutral-warm Indonesian coastal skin texture WITH soft rosy cheek blush
    /// AND baked soft crevice occlusion under chin & hairline (zero sickly yellow!).
    static func makeVinylHeadTexture(isSari: Bool, size: Int = 512) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        var px = [UInt8](repeating: 255, count: size * size * 4)
        // Balanced neutral-peach Indonesian skin tones (clean under neutral 5600K daylight, zero yellow cast!)
        let baseR = isSari ? 0.86 : 0.81
        let baseG = isSari ? 0.68 : 0.62
        let baseB = isSari ? 0.58 : 0.51

        for y in 0..<size {
            let vf = Double(y) / Double(size) // 0 top, 1 bottom
            // Subtle natural AO under hairline (top) and under chin (bottom)
            let topAO = 1.0 - 0.14 * (1.0 - smoothstep(0.08, 0.28, vf))
            let chinAO = 1.0 - 0.16 * smoothstep(0.76, 0.96, vf)
            let ao = topAO * chinAO
            for x in 0..<size {
                let uf = Double(x) / Double(size)
                let duR = min(abs(uf - 0.095), 1.0 - abs(uf - 0.095))
                let duL = min(abs(uf - 0.905), 1.0 - abs(uf - 0.905))
                let dv = vf - 0.575
                let bR = exp(-(duR * duR / 0.0024 + dv * dv / 0.0044))
                let bL = exp(-(duL * duL / 0.0024 + dv * dv / 0.0044))
                let blush = clamp01(max(bR, bL)) * (isSari ? 0.34 : 0.22)
                let r = lerp(baseR, 0.92, blush) * ao
                let g = lerp(baseG, 0.52, blush) * ao
                let b = lerp(baseB, 0.49, blush) * ao
                let idx = (y * size + x) * 4
                px[idx + 0] = UInt8(clamp(r * 255.0, 0, 255))
                px[idx + 1] = UInt8(clamp(g * 255.0, 0, 255))
                px[idx + 2] = UInt8(clamp(b * 255.0, 0, 255))
                px[idx + 3] = 255
            }
        }
        let ctx = CGContext(data: &px, width: size, height: size, bitsPerComponent: 8, bytesPerRow: size * 4,
                            space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        return ctx.makeImage()!
    }

    /// Procedural soft equirectangular studio-coastal IBL environment map for real PBR wrap & eye reflections!
    static func makeCoastalIBL(warmDaylight: Bool, width: Int = 256, height: Int = 128) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        var px = [UInt8](repeating: 255, count: width * height * 4)
        for y in 0..<height {
            let v = Double(y) / Double(height - 1) // 0 zenith, 0.5 horizon, 1 nadir
            let skyT = smoothstep(0.0, 0.52, v)
            let groundT = smoothstep(0.48, 1.0, v)
            let r: Double; let g: Double; let b: Double
            if warmDaylight {
                // Clean neutral coastal sky (soft azure zenith -> crisp cream-white horizon -> warm sand bounce)
                if v < 0.5 {
                    r = lerp(0.56, 0.92, skyT)
                    g = lerp(0.76, 0.94, skyT)
                    b = lerp(0.95, 0.96, skyT)
                } else {
                    r = lerp(0.84, 0.54, groundT)
                    g = lerp(0.81, 0.50, groundT)
                    b = lerp(0.76, 0.46, groundT)
                }
            } else {
                // Cool coastal blue-hour twilight (deep slate zenith -> misty cyan horizon -> cool shadow floor)
                if v < 0.5 {
                    r = lerp(0.10, 0.28, skyT)
                    g = lerp(0.20, 0.44, skyT)
                    b = lerp(0.30, 0.54, skyT)
                } else {
                    r = lerp(0.20, 0.08, groundT)
                    g = lerp(0.30, 0.14, groundT)
                    b = lerp(0.38, 0.20, groundT)
                }
            }
            for x in 0..<width {
                let u = Double(x) / Double(width)
                // Soft overhead sun/softbox key highlight for crisp vinyl wrap
                let dx = min(abs(u - 0.35), 1.0 - abs(u - 0.35))
                let dy = v - 0.28
                let softbox = exp(-(dx * dx / 0.020 + dy * dy / 0.018)) * (warmDaylight ? 0.35 : 0.18)
                let idx = (y * width + x) * 4
                px[idx + 0] = UInt8(clamp((r + softbox) * 255.0, 0, 255))
                px[idx + 1] = UInt8(clamp((g + softbox) * 255.0, 0, 255))
                px[idx + 2] = UInt8(clamp((b + softbox * 1.02) * 255.0, 0, 255))
                px[idx + 3] = 255
            }
        }
        let ctx = CGContext(data: &px, width: width, height: height, bitsPerComponent: 8, bytesPerRow: width * 4,
                            space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        return ctx.makeImage()!
    }

    static func makeFabricTexture(r: Double, g: Double, b: Double, weaveStrength: Double = 0.055, size: Int = 256) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        var px = [UInt8](repeating: 255, count: size * size * 4)
        for y in 0..<size {
            for x in 0..<size {
                let warp = sin(Double(x) * 1.45) * 0.5 + 0.5
                let weft = sin(Double(y) * 1.45) * 0.5 + 0.5
                let checker = ((x / 2 + y / 2) % 2 == 0) ? warp : weft
                let grain = sin(Double(x * 13 + y * 29) * 0.17) * 0.25
                let mod = 1.0 + (checker - 0.5) * weaveStrength * 2.0 + grain * weaveStrength * 0.5
                let idx = (y * size + x) * 4
                px[idx + 0] = UInt8(clamp(r * mod * 255.0, 0, 255))
                px[idx + 1] = UInt8(clamp(g * mod * 255.0, 0, 255))
                px[idx + 2] = UInt8(clamp(b * mod * 255.0, 0, 255))
                px[idx + 3] = 255
            }
        }
        let ctx = CGContext(data: &px, width: size, height: size, bitsPerComponent: 8, bytesPerRow: size * 4,
                            space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        return ctx.makeImage()!
    }

    static func makeWeatheredWoodTexture(baseR: Double, baseG: Double, baseB: Double, plankCount: Int = 5, size: Int = 512) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        var px = [UInt8](repeating: 255, count: size * size * 4)
        let plankH = size / max(1, plankCount)
        for y in 0..<size {
            let pIdx = y / plankH
            let localY = y % plankH
            let seam = (localY < 3 || localY > plankH - 3) ? 0.52 : 1.0
            let plankTint = 0.93 + Double((pIdx * 37) % 13) * 0.011
            for x in 0..<size {
                let fx = Double(x) / Double(size)
                let fy = Double(y) / Double(size)
                let grain = sin(fy * 85.0 + sin(fx * 9.0 + Double(pIdx)) * 2.4) * 0.055
                let saltWear = smoothstep(0.68, 0.98, sin(fx * 17.0 + Double(pIdx) * 2.1) * cos(fy * 11.0)) * 0.12
                let r = (baseR * plankTint + grain + saltWear * 0.30) * seam
                let g = (baseG * plankTint + grain + saltWear * 0.28) * seam
                let b = (baseB * plankTint + grain + saltWear * 0.25) * seam
                let idx = (y * size + x) * 4
                px[idx + 0] = UInt8(clamp(r * 255.0, 0, 255))
                px[idx + 1] = UInt8(clamp(g * 255.0, 0, 255))
                px[idx + 2] = UInt8(clamp(b * 255.0, 0, 255))
                px[idx + 3] = 255
            }
        }
        let ctx = CGContext(data: &px, width: size, height: size, bitsPerComponent: 8, bytesPerRow: size * 4,
                            space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        return ctx.makeImage()!
    }

    static func drawCenteredCTLine(ctx: CGContext, attr: NSAttributedString, centerX: CGFloat, centerY: CGFloat) {
        let line = CTLineCreateWithAttributedString(attr)
        var ascent: CGFloat = 0, descent: CGFloat = 0, leading: CGFloat = 0
        let width = CGFloat(CTLineGetTypographicBounds(line, &ascent, &descent, &leading))
        ctx.textPosition = CGPoint(x: centerX - width * 0.5, y: centerY - (ascent - descent) * 0.5)
        CTLineDraw(line, ctx)
    }

    static func makeStopwatchDial(seconds: Double, alarmRed: Bool, size: Int = 256) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        let ctx = CGContext(data: nil, width: size, height: size, bitsPerComponent: 8, bytesPerRow: size * 4,
                            space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        let S = CGFloat(size)
        if alarmRed {
            ctx.setFillColor(red: 0.96, green: 0.86, blue: 0.86, alpha: 1.0)
        } else {
            ctx.setFillColor(red: 0.95, green: 0.94, blue: 0.90, alpha: 1.0)
        }
        ctx.fill(CGRect(x: 0, y: 0, width: S, height: S))

        let cx = S * 0.5, cy = S * 0.5, rad = S * 0.43
        ctx.setStrokeColor(red: 0.22, green: 0.24, blue: 0.28, alpha: 0.85)
        for i in 0..<12 {
            let a = CGFloat(i) * (.pi / 6.0)
            ctx.setLineWidth(i % 3 == 0 ? 4.0 : 2.0)
            ctx.move(to: CGPoint(x: cx + cos(a) * rad * 0.82, y: cy + sin(a) * rad * 0.82))
            ctx.addLine(to: CGPoint(x: cx + cos(a) * rad, y: cy + sin(a) * rad))
            ctx.strokePath()
        }

        let tot = max(0, Int(seconds.rounded(.down)))
        let txt = String(format: "%02d:%02d", tot / 60, tot % 60)
        let font = CTFontCreateWithName("Menlo-Bold" as CFString, S * 0.21, nil)
        let txtColor = alarmRed
            ? NSColor(calibratedRed: 0.78, green: 0.11, blue: 0.14, alpha: 1.0)
            : NSColor(calibratedRed: 0.14, green: 0.16, blue: 0.20, alpha: 1.0)
        let attr = NSAttributedString(string: txt, attributes: [.font: font, .foregroundColor: txtColor])
        drawCenteredCTLine(ctx: ctx, attr: attr, centerX: cx, centerY: cy)
        return ctx.makeImage()!
    }

    static func makeEnvelopeClueTexture(size: Int = 512) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        let ctx = CGContext(data: nil, width: size, height: size, bitsPerComponent: 8, bytesPerRow: size * 4,
                            space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        let S = CGFloat(size)
        ctx.setFillColor(red: 0.91, green: 0.85, blue: 0.73, alpha: 1.0)
        ctx.fill(CGRect(x: 0, y: 0, width: S, height: S))

        ctx.setStrokeColor(red: 0.70, green: 0.62, blue: 0.48, alpha: 0.75)
        ctx.setLineWidth(4.0)
        ctx.move(to: CGPoint(x: 0, y: S))
        ctx.addLine(to: CGPoint(x: S * 0.5, y: S * 0.58))
        ctx.addLine(to: CGPoint(x: S, y: S))
        ctx.strokePath()

        ctx.saveGState()
        ctx.translateBy(x: S * 0.5, y: S * 0.36)
        ctx.rotate(by: -0.04)
        let box = CGRect(x: -S * 0.43, y: -S * 0.21, width: S * 0.86, height: S * 0.42)
        ctx.setStrokeColor(red: 0.74, green: 0.13, blue: 0.14, alpha: 0.92)
        ctx.setLineWidth(7.0)
        ctx.stroke(box)

        let f1 = CTFontCreateWithName("HelveticaNeue-CondensedBlack" as CFString, S * 0.11, nil)
        let f2 = CTFontCreateWithName("HelveticaNeue-CondensedBlack" as CFString, S * 0.13, nil)
        let red = NSColor(calibratedRed: 0.74, green: 0.13, blue: 0.14, alpha: 0.96)
        drawCenteredCTLine(ctx: ctx, attr: NSAttributedString(string: "JANGAN BUKA", attributes: [.font: f1, .foregroundColor: red]), centerX: 0, centerY: S * 0.085)
        drawCenteredCTLine(ctx: ctx, attr: NSAttributedString(string: "SEBELUM 17.00", attributes: [.font: f2, .foregroundColor: red]), centerX: 0, centerY: -S * 0.075)
        ctx.restoreGState()
        return ctx.makeImage()!
    }

    static func makePhoneWaveformTexture(level: Double, time t: Double, sizeW: Int = 256, sizeH: Int = 440) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        let ctx = CGContext(data: nil, width: sizeW, height: sizeH, bitsPerComponent: 8, bytesPerRow: sizeW * 4,
                            space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        let W = CGFloat(sizeW), H = CGFloat(sizeH)
        ctx.setFillColor(red: 0.07, green: 0.10, blue: 0.15, alpha: 1.0)
        ctx.fill(CGRect(x: 0, y: 0, width: W, height: H))

        let font = CTFontCreateWithName("HelveticaNeue-Bold" as CFString, 22, nil)
        let white = NSColor(calibratedRed: 0.88, green: 0.94, blue: 0.98, alpha: 0.95)
        drawCenteredCTLine(ctx: ctx, attr: NSAttributedString(string: "MEMO · PAGI", attributes: [.font: font, .foregroundColor: white]), centerX: W * 0.5, centerY: H * 0.78)

        let bars = 19
        let barW = W * 0.028
        let gap = W * 0.018
        let totalW = CGFloat(bars) * (barW + gap) - gap
        let startX = (W - totalW) * 0.5
        let cy = H * 0.48
        for i in 0..<bars {
            let phase = sin(t * 14.0 + Double(i) * 0.72) * 0.5 + 0.5
            let centerWeight = 1.0 - abs(Double(i) - Double(bars - 1) * 0.5) / (Double(bars) * 0.55)
            let h = CGFloat(max(8.0, (14.0 + level * 115.0 * (0.35 + 0.65 * phase)) * max(0.25, centerWeight)))
            ctx.setFillColor(red: 0.42, green: 0.80, blue: 0.96, alpha: 0.95)
            ctx.fill(CGRect(x: startX + CGFloat(i) * (barW + gap), y: cy - h * 0.5, width: barW, height: h))
        }

        ctx.setFillColor(red: 0.86, green: 0.24, blue: 0.26, alpha: 0.95)
        ctx.fillEllipse(in: CGRect(x: W * 0.5 - 22, y: H * 0.16 - 22, width: 44, height: 44))
        return ctx.makeImage()!
    }

    static func makeJerrycanLabelTexture(size: Int = 256) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        let ctx = CGContext(data: nil, width: size, height: size, bitsPerComponent: 8, bytesPerRow: size * 4,
                            space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        let S = CGFloat(size)
        ctx.setFillColor(red: 0.88, green: 0.70, blue: 0.17, alpha: 1.0)
        ctx.fill(CGRect(x: 0, y: 0, width: S, height: S))

        let font = CTFontCreateWithName("HelveticaNeue-CondensedBlack" as CFString, S * 0.40, nil)
        let dark = NSColor(calibratedRed: 0.16, green: 0.14, blue: 0.12, alpha: 0.86)
        drawCenteredCTLine(ctx: ctx, attr: NSAttributedString(string: "20L", attributes: [.font: font, .foregroundColor: dark]), centerX: S * 0.5, centerY: S * 0.5)
        return ctx.makeImage()!
    }
}

// MARK: - Timeline & Lip-Sync Data Models (V3)

struct TimelineV3Beats: Decodable {
    let b01_start: Double
    let b01_end: Double
    let b02_start: Double
    let b02_end: Double
    let b03_start: Double
    let plate_click1: Double
    let plate_click2: Double
    let water_surge: Double
    let bench_cut: Double
    let b03_end: Double
    let b04_start: Double
    let b04_end: Double
    let b05_start: Double
    let phone_tap: Double
    let sub_drop: Double
    let b05_end: Double
    let b06_start: Double
    let pen_drop: Double
    let rehook_start: Double
    let b06_end: Double
}

struct TimelineV3Line: Decodable {
    let id: String
    let speaker: String
    let start: Double
    let end: Double
    let duration: Double
    let sub_display: String
    let fx: String?
}

struct TimelineV3: Decodable {
    let fps: Int
    let sample_rate: Int
    let total_duration: Double
    let total_frames: Int
    let beats: TimelineV3Beats
    let lines: [TimelineV3Line]

    static func load(path: String) -> TimelineV3 {
        let data = try! Data(contentsOf: URL(fileURLWithPath: path))
        return try! JSONDecoder().decode(TimelineV3.self, from: data)
    }

    func activeLine(at t: Double) -> TimelineV3Line? {
        for ln in lines {
            if t >= ln.start - 0.04 && t <= ln.end + 0.10 { return ln }
        }
        return nil
    }
}

struct LipSampleV3 {
    var sariMouth: Double = 0.0
    var bimaMouth: Double = 0.0
    var phoneWave: Double = 0.0
}

struct LipSyncV3 {
    let samples: [LipSampleV3]

    static func load(csvPath: String) -> LipSyncV3 {
        guard let raw = try? String(contentsOfFile: csvPath, encoding: .utf8) else {
            return LipSyncV3(samples: [])
        }
        var out: [LipSampleV3] = []
        out.reserveCapacity(1200)
        for (idx, line) in raw.split(separator: "\n").enumerated() {
            if idx == 0 { continue }
            let p = line.split(separator: ",")
            if p.count >= 5 {
                out.append(LipSampleV3(
                    sariMouth: Double(p[2]) ?? 0.0,
                    bimaMouth: Double(p[3]) ?? 0.0,
                    phoneWave: Double(p[4]) ?? 0.0
                ))
            }
        }
        return LipSyncV3(samples: out)
    }

    @inline(__always)
    func sample(atFrame f: Int) -> LipSampleV3 {
        guard !samples.isEmpty else { return LipSampleV3() }
        return samples[max(0, min(samples.count - 1, f))]
    }
}

// MARK: - Memory Telemetry

struct MemoryTelemetryV3 {
    static func currentRSSMiB() -> Double {
        var info = mach_task_basic_info()
        var cnt = mach_msg_type_number_t(MemoryLayout<mach_task_basic_info>.size / MemoryLayout<natural_t>.size)
        let kr = withUnsafeMutablePointer(to: &info) { p in
            p.withMemoryRebound(to: integer_t.self, capacity: Int(cnt)) { ip in
                task_info(mach_task_self_, task_flavor_t(MACH_TASK_BASIC_INFO), ip, &cnt)
            }
        }
        return kr == KERN_SUCCESS ? Double(info.resident_size) / 1_048_576.0 : -1.0
    }

    static func peakRSSMiB() -> Double {
        var ru = rusage()
        guard getrusage(RUSAGE_SELF, &ru) == 0 else { return -1.0 }
        return Double(ru.ru_maxrss) / 1_048_576.0
    }
}
