import Foundation
import SceneKit
import CoreGraphics
import CoreText
import AppKit
import Darwin

// MARK: - Math & Cinema Utilities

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

// MARK: - High-Tessellation Sculpted Organic Meshes (Full-HD 1080p)

func makeSculptedOvoidHead(
    rx: Double = 0.165, ry: Double = 0.160, rz: Double = 0.156,
    latSegs: Int = 44, lonSegs: Int = 56, material: SCNMaterial
) -> SCNGeometry {
    var verts: [SCNVector3] = [], norms: [SCNVector3] = [], uvs: [CGPoint] = [], indices: [UInt32] = []
    verts.reserveCapacity((latSegs + 1) * (lonSegs + 1))

    func evalPoint(_ u: Double, _ v: Double) -> (Double, Double, Double) {
        let sinV = sin(v), cosV = cos(v)
        let nx = sinV * sin(u), ny = cosV, nz = sinV * cos(u)
        let cheekBand = exp(-pow((ny + 0.22) / 0.34, 2.0))
        let frontMask = max(0.0, nz)
        let cheekW = 1.0 + 0.068 * cheekBand * (0.45 + 0.55 * abs(nx))
        let cheekF = 1.0 + 0.036 * cheekBand * frontMask
        let chinMask = smoothstep(-0.46, -0.95, ny)
        let chinTaper = 1.0 - 0.11 * chinMask
        return (nx * rx * cheekW * chinTaper, ny * ry * (1.0 - 0.03 * chinMask), nz * rz * cheekF * chinTaper)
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
            if nx * p.0 + ny * p.1 + nz * p.2 < 0.0 { nx = -nx; ny = -ny; nz = -nz }
            let len = sqrt(nx*nx + ny*ny + nz*nz)
            if len > 1e-9 { nx /= len; ny /= len; nz /= len } else { nx = 0; ny = (v < Double.pi * 0.5 ? 1 : -1); nz = 0 }
            norms.append(v3(nx, ny, nz))
        }
    }

    let stride = lonSegs + 1
    for iv in 0..<latSegs {
        for iu in 0..<lonSegs {
            let a = UInt32(iv * stride + iu), b = UInt32((iv + 1) * stride + iu)
            let c = UInt32((iv + 1) * stride + (iu + 1)), d = UInt32(iv * stride + (iu + 1))
            let pa = verts[Int(a)], pb = verts[Int(b)], pd = verts[Int(d)], na = norms[Int(a)]
            let e1x = Double(pb.x - pa.x), e1y = Double(pb.y - pa.y), e1z = Double(pb.z - pa.z)
            let e2x = Double(pd.x - pa.x), e2y = Double(pd.y - pa.y), e2z = Double(pd.z - pa.z)
            let dotN = (e1y * e2z - e1z * e2y) * Double(na.x) + (e1z * e2x - e1x * e2z) * Double(na.y) + (e1x * e2y - e1y * e2x) * Double(na.z)
            if dotN >= 0.0 { indices.append(contentsOf: [a, b, d, b, c, d]) }
            else { indices.append(contentsOf: [a, d, b, b, d, c]) }
        }
    }
    let geo = SCNGeometry(
        sources: [SCNGeometrySource(vertices: verts), SCNGeometrySource(normals: norms), SCNGeometrySource(textureCoordinates: uvs)],
        elements: [SCNGeometryElement(indices: indices, primitiveType: .triangles)]
    )
    geo.firstMaterial = material
    return geo
}

func makeSculptedTorso(
    topRx: Double = 0.104, topRz: Double = 0.082, botRx: Double = 0.128, botRz: Double = 0.098,
    height: Double = 0.275, latSegs: Int = 24, lonSegs: Int = 36, material: SCNMaterial
) -> SCNGeometry {
    var verts: [SCNVector3] = [], norms: [SCNVector3] = [], uvs: [CGPoint] = [], indices: [UInt32] = []
    func eval(_ u: Double, _ t: Double) -> (Double, Double, Double) {
        let y = (t - 0.5) * height
        var rProfile = 1.0
        if t < 0.14 { let k = t / 0.14; rProfile = sqrt(max(0.02, 1.0 - pow(1.0 - k, 2.0))) }
        else if t > 0.80 { let k = (t - 0.80) / 0.20; rProfile = sqrt(max(0.02, 1.0 - pow(k, 2.0))) }
        let rx = lerp(botRx, topRx, smoothstep(0.10, 0.85, t)) * rProfile
        let rz = lerp(botRz, topRz, smoothstep(0.10, 0.85, t)) * rProfile
        return (sin(u) * rx, y, cos(u) * rz)
    }
    let eps = 1e-3
    for iv in 0...latSegs {
        let tf = Double(iv) / Double(latSegs), t = max(1e-4, min(1.0 - 1e-4, tf))
        for iu in 0...lonSegs {
            let uf = Double(iu) / Double(lonSegs), u = uf * Double.pi * 2.0
            let p = eval(u, t)
            verts.append(v3(p.0, p.1, p.2))
            uvs.append(CGPoint(x: uf, y: 1.0 - tf))
            let pu = eval(u + eps, t), pt = eval(u, min(1.0 - 1e-5, t + eps))
            let du = (pu.0 - p.0, pu.1 - p.1, pu.2 - p.2), dt = (pt.0 - p.0, pt.1 - p.1, pt.2 - p.2)
            var nx = du.1 * dt.2 - du.2 * dt.1, ny = du.2 * dt.0 - du.0 * dt.2, nz = du.0 * dt.1 - du.1 * dt.0
            if nx * p.0 + ny * p.1 + nz * p.2 < 0.0 { nx = -nx; ny = -ny; nz = -nz }
            let len = sqrt(nx*nx + ny*ny + nz*nz)
            if len > 1e-9 { nx /= len; ny /= len; nz /= len } else { nx = 0; ny = (t > 0.5 ? 1 : -1); nz = 0 }
            norms.append(v3(nx, ny, nz))
        }
    }
    let stride = lonSegs + 1
    for iv in 0..<latSegs {
        for iu in 0..<lonSegs {
            let a = UInt32(iv * stride + iu), b = UInt32((iv + 1) * stride + iu)
            let c = UInt32((iv + 1) * stride + (iu + 1)), d = UInt32(iv * stride + (iu + 1))
            let pa = verts[Int(a)], pb = verts[Int(b)], pd = verts[Int(d)], na = norms[Int(a)]
            let e1x = Double(pb.x - pa.x), e1y = Double(pb.y - pa.y), e1z = Double(pb.z - pa.z)
            let e2x = Double(pd.x - pa.x), e2y = Double(pd.y - pa.y), e2z = Double(pd.z - pa.z)
            let dotN = (e1y * e2z - e1z * e2y) * Double(na.x) + (e1z * e2x - e1x * e2z) * Double(na.y) + (e1x * e2y - e1y * e2x) * Double(na.z)
            if dotN >= 0.0 { indices.append(contentsOf: [a, b, d, b, c, d]) }
            else { indices.append(contentsOf: [a, d, b, b, d, c]) }
        }
    }
    let geo = SCNGeometry(
        sources: [SCNGeometrySource(vertices: verts), SCNGeometrySource(normals: norms), SCNGeometrySource(textureCoordinates: uvs)],
        elements: [SCNGeometryElement(indices: indices, primitiveType: .triangles)]
    )
    geo.firstMaterial = material
    return geo
}

/// Sculpted Indonesian 19L Aqua-style Ribbed Gallon Lathe Geometry (unmistakable silhouette!).
func makeRibbedGallonShell(radius: Double = 0.115, height: Double = 0.34, latSegs: Int = 36, lonSegs: Int = 36, material: SCNMaterial) -> SCNGeometry {
    var verts: [SCNVector3] = [], norms: [SCNVector3] = [], uvs: [CGPoint] = [], indices: [UInt32] = []
    func eval(_ u: Double, _ t: Double) -> (Double, Double, Double) {
        let y = t * height
        let r: Double
        if t < 0.04 {
            r = radius * (0.86 + 0.14 * (t / 0.04))
        } else if t < 0.72 {
            // Iconic Aqua-style 3 horizontal grip ribs!
            let rib = 0.045 * sin((t - 0.12) * 28.0) * smoothstep(0.14, 0.24, t) * (1.0 - smoothstep(0.58, 0.68, t))
            r = radius * (1.0 - rib)
        } else if t < 0.88 {
            // Tapered conical shoulder
            let k = smoothstep(0.72, 0.88, t)
            r = lerp(radius, radius * 0.25, k)
        } else {
            // Cylindrical neck + lip
            let lip = (t > 0.96) ? 1.12 : 1.0
            r = radius * 0.25 * lip
        }
        return (sin(u) * r, y, cos(u) * r)
    }
    let eps = 1e-3
    for iv in 0...latSegs {
        let t = max(1e-4, min(1.0 - 1e-4, Double(iv) / Double(latSegs)))
        for iu in 0...lonSegs {
            let uf = Double(iu) / Double(lonSegs), u = uf * Double.pi * 2.0
            let p = eval(u, t)
            verts.append(v3(p.0, p.1, p.2))
            uvs.append(CGPoint(x: uf, y: 1.0 - t))
            let pu = eval(u + eps, t), pt = eval(u, min(1.0 - 1e-5, t + eps))
            let du = (pu.0 - p.0, pu.1 - p.1, pu.2 - p.2), dt = (pt.0 - p.0, pt.1 - p.1, pt.2 - p.2)
            var nx = du.1 * dt.2 - du.2 * dt.1, ny = du.2 * dt.0 - du.0 * dt.2, nz = du.0 * dt.1 - du.1 * dt.0
            if nx * p.0 + nz * p.2 < 0.0 { nx = -nx; ny = -ny; nz = -nz }
            let len = sqrt(nx*nx + ny*ny + nz*nz)
            if len > 1e-9 { nx /= len; ny /= len; nz /= len } else { nx = sin(u); ny = 0; nz = cos(u) }
            norms.append(v3(nx, ny, nz))
        }
    }
    let stride = lonSegs + 1
    for iv in 0..<latSegs {
        for iu in 0..<lonSegs {
            let a = UInt32(iv * stride + iu), b = UInt32((iv + 1) * stride + iu)
            let c = UInt32((iv + 1) * stride + (iu + 1)), d = UInt32(iv * stride + (iu + 1))
            let pa = verts[Int(a)], pb = verts[Int(b)], pd = verts[Int(d)], na = norms[Int(a)]
            let e1x = Double(pb.x - pa.x), e1y = Double(pb.y - pa.y), e1z = Double(pb.z - pa.z)
            let e2x = Double(pd.x - pa.x), e2y = Double(pd.y - pa.y), e2z = Double(pd.z - pa.z)
            let dotN = (e1y * e2z - e1z * e2y) * Double(na.x) + (e1z * e2x - e1x * e2z) * Double(na.y) + (e1x * e2y - e1y * e2x) * Double(na.z)
            if dotN >= 0.0 { indices.append(contentsOf: [a, b, d, b, c, d]) }
            else { indices.append(contentsOf: [a, d, b, b, d, c]) }
        }
    }
    let geo = SCNGeometry(
        sources: [SCNGeometrySource(vertices: verts), SCNGeometrySource(normals: norms), SCNGeometrySource(textureCoordinates: uvs)],
        elements: [SCNGeometryElement(indices: indices, primitiveType: .triangles)]
    )
    geo.firstMaterial = material
    return geo
}

// MARK: - Calibrated Non-Bleached PBR & Crisp Constant Hero Prop Textures

final class V5TextureBank {
    static func drawCenteredCTLine(ctx: CGContext, attr: NSAttributedString, centerX: CGFloat, centerY: CGFloat) {
        let line = CTLineCreateWithAttributedString(attr)
        var ascent: CGFloat = 0, descent: CGFloat = 0, leading: CGFloat = 0
        let width = CGFloat(CTLineGetTypographicBounds(line, &ascent, &descent, &leading))
        ctx.textPosition = CGPoint(x: centerX - width * 0.5, y: centerY - (ascent - descent) * 0.5)
        CTLineDraw(line, ctx)
    }

    /// Rich warm-tan matte Indonesian skin (ZERO chalk-white overexposure!).
    static func makeVinylHeadTexture(isSari: Bool, size: Int = 512) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        var px = [UInt8](repeating: 255, count: size * size * 4)
        let baseR = isSari ? 0.72 : 0.65
        let baseG = isSari ? 0.50 : 0.44
        let baseB = isSari ? 0.39 : 0.33

        for y in 0..<size {
            let vf = Double(y) / Double(size)
            let topAO = 1.0 - 0.16 * (1.0 - smoothstep(0.08, 0.28, vf))
            let chinAO = 1.0 - 0.18 * smoothstep(0.75, 0.96, vf)
            let ao = topAO * chinAO
            for x in 0..<size {
                let uf = Double(x) / Double(size)
                let duR = min(abs(uf - 0.095), 1.0 - abs(uf - 0.095))
                let duL = min(abs(uf - 0.905), 1.0 - abs(uf - 0.905))
                let dv = vf - 0.575
                let bR = exp(-(duR * duR / 0.0024 + dv * dv / 0.0044))
                let bL = exp(-(duL * duL / 0.0024 + dv * dv / 0.0044))
                let blush = clamp01(max(bR, bL)) * (isSari ? 0.30 : 0.18)
                let r = lerp(baseR, 0.78, blush) * ao
                let g = lerp(baseG, 0.40, blush) * ao
                let b = lerp(baseB, 0.36, blush) * ao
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

    enum IBLPreset { case morningDepot, duskHalte, sunsetBus }

    static func makeCoastalIBL(preset: IBLPreset, width: Int = 256, height: Int = 128) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        var px = [UInt8](repeating: 255, count: width * height * 4)
        for y in 0..<height {
            let v = Double(y) / Double(height - 1)
            let skyT = smoothstep(0.0, 0.52, v)
            let gndT = smoothstep(0.48, 1.0, v)
            let r: Double; let g: Double; let b: Double
            switch preset {
            case .morningDepot:
                // Controlled coastal daylight (NEVER clipped bright white!)
                if v < 0.5 { r = lerp(0.36, 0.68, skyT); g = lerp(0.52, 0.72, skyT); b = lerp(0.68, 0.74, skyT) }
                else { r = lerp(0.56, 0.30, gndT); g = lerp(0.54, 0.28, gndT); b = lerp(0.50, 0.26, gndT) }
            case .duskHalte:
                if v < 0.5 { r = lerp(0.09, 0.22, skyT); g = lerp(0.16, 0.34, skyT); b = lerp(0.26, 0.44, skyT) }
                else { r = lerp(0.16, 0.08, gndT); g = lerp(0.22, 0.11, gndT); b = lerp(0.30, 0.16, gndT) }
            case .sunsetBus:
                if v < 0.5 { r = lerp(0.32, 0.78, skyT); g = lerp(0.28, 0.48, skyT); b = lerp(0.42, 0.30, skyT) }
                else { r = lerp(0.48, 0.22, gndT); g = lerp(0.36, 0.18, gndT); b = lerp(0.26, 0.16, gndT) }
            }
            for x in 0..<width {
                let u = Double(x) / Double(width)
                let dx = min(abs(u - 0.35), 1.0 - abs(u - 0.35))
                let dy = v - 0.32
                let sun = exp(-(dx * dx / 0.025 + dy * dy / 0.022)) * (preset == .duskHalte ? 0.10 : 0.16)
                let idx = (y * width + x) * 4
                px[idx + 0] = UInt8(clamp((r + sun) * 255.0, 0, 255))
                px[idx + 1] = UInt8(clamp((g + sun * 0.94) * 255.0, 0, 255))
                px[idx + 2] = UInt8(clamp((b + sun * 0.88) * 255.0, 0, 255))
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

    static func makeWeatheredWoodTexture(baseR: Double, baseG: Double, baseB: Double, plankCount: Int = 6, size: Int = 512) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        var px = [UInt8](repeating: 255, count: size * size * 4)
        let plankH = size / max(1, plankCount)
        for y in 0..<size {
            let pIdx = y / plankH, localY = y % plankH
            let seam = (localY < 3 || localY > plankH - 3) ? 0.50 : 1.0
            let tint = 0.92 + Double((pIdx * 37) % 13) * 0.012
            for x in 0..<size {
                let fx = Double(x) / Double(size), fy = Double(y) / Double(size)
                let grain = sin(fy * 85.0 + sin(fx * 9.0 + Double(pIdx)) * 2.4) * 0.048
                let r = (baseR * tint + grain) * seam
                let g = (baseG * tint + grain) * seam
                let b = (baseB * tint + grain) * seam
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

    static func makeDepotSignTexture(w: Int = 768, h: Int = 192) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4,
                            space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        let W = CGFloat(w), H = CGFloat(h)
        ctx.setFillColor(red: 0.09, green: 0.25, blue: 0.38, alpha: 1.0)
        ctx.fill(CGRect(x: 0, y: 0, width: W, height: H))
        ctx.setStrokeColor(red: 0.72, green: 0.88, blue: 0.96, alpha: 0.88)
        ctx.setLineWidth(6)
        ctx.stroke(CGRect(x: 10, y: 10, width: W - 20, height: H - 20))
        let f1 = CTFontCreateWithName("HelveticaNeue-CondensedBlack" as CFString, 54, nil)
        let f2 = CTFontCreateWithName("HelveticaNeue-Bold" as CFString, 32, nil)
        drawCenteredCTLine(ctx: ctx, attr: NSAttributedString(string: "DEPOT AIR ISI ULANG", attributes: [.font: f1, .foregroundColor: NSColor(calibratedRed: 0.90, green: 0.96, blue: 1.0, alpha: 1)]), centerX: W * 0.5, centerY: H * 0.64)
        drawCenteredCTLine(ctx: ctx, attr: NSAttributedString(string: "1 GALON 19L  =  1 INGATAN", attributes: [.font: f2, .foregroundColor: NSColor(calibratedRed: 0.95, green: 0.80, blue: 0.42, alpha: 1)]), centerX: W * 0.5, centerY: H * 0.27)
        return ctx.makeImage()!
    }

    static func makeRulePlacardTexture(w: Int = 512, h: Int = 384) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4,
                            space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        let W = CGFloat(w), H = CGFloat(h)
        ctx.setFillColor(red: 0.86, green: 0.83, blue: 0.76, alpha: 1.0)
        ctx.fill(CGRect(x: 0, y: 0, width: W, height: H))
        ctx.setFillColor(red: 0.68, green: 0.14, blue: 0.14, alpha: 1.0)
        ctx.fill(CGRect(x: 0, y: H * 0.72, width: W, height: H * 0.28))
        ctx.setStrokeColor(red: 0.16, green: 0.16, blue: 0.18, alpha: 1.0)
        ctx.setLineWidth(8)
        ctx.stroke(CGRect(x: 8, y: 8, width: W - 16, height: H - 16))
        let fH = CTFontCreateWithName("HelveticaNeue-CondensedBlack" as CFString, 44, nil)
        let fB = CTFontCreateWithName("HelveticaNeue-CondensedBlack" as CFString, 50, nil)
        let fS = CTFontCreateWithName("HelveticaNeue-Bold" as CFString, 30, nil)
        drawCenteredCTLine(ctx: ctx, attr: NSAttributedString(string: "ATURAN DEPOT", attributes: [.font: fH, .foregroundColor: NSColor(calibratedRed: 0.96, green: 0.94, blue: 0.90, alpha: 1)]), centerX: W * 0.5, centerY: H * 0.86)
        drawCenteredCTLine(ctx: ctx, attr: NSAttributedString(string: "BATAS 12 KALI", attributes: [.font: fB, .foregroundColor: NSColor(calibratedRed: 0.72, green: 0.12, blue: 0.12, alpha: 1)]), centerX: W * 0.5, centerY: H * 0.52)
        drawCenteredCTLine(ctx: ctx, attr: NSAttributedString(string: "KE-12 = LUPA SELAMANYA", attributes: [.font: fS, .foregroundColor: NSColor(calibratedRed: 0.14, green: 0.15, blue: 0.18, alpha: 1)]), centerX: W * 0.5, centerY: H * 0.24)
        return ctx.makeImage()!
    }

    static func makeReceipt12Texture(w: Int = 440, h: Int = 560) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4,
                            space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        let W = CGFloat(w), H = CGFloat(h)
        ctx.setFillColor(red: 0.88, green: 0.86, blue: 0.80, alpha: 1.0)
        ctx.fill(CGRect(x: 0, y: 0, width: W, height: H))
        ctx.setStrokeColor(red: 0.22, green: 0.24, blue: 0.28, alpha: 0.7)
        ctx.setLineWidth(4)
        ctx.move(to: CGPoint(x: 24, y: H * 0.76)); ctx.addLine(to: CGPoint(x: W - 24, y: H * 0.76)); ctx.strokePath()
        ctx.move(to: CGPoint(x: 24, y: H * 0.26)); ctx.addLine(to: CGPoint(x: W - 24, y: H * 0.26)); ctx.strokePath()

        let fT = CTFontCreateWithName("Menlo-Bold" as CFString, 28, nil)
        let fBig = CTFontCreateWithName("HelveticaNeue-CondensedBlack" as CFString, 92, nil)
        let fRed = CTFontCreateWithName("HelveticaNeue-CondensedBlack" as CFString, 38, nil)
        let dark = NSColor(calibratedRed: 0.12, green: 0.14, blue: 0.18, alpha: 1)
        let red = NSColor(calibratedRed: 0.74, green: 0.11, blue: 0.13, alpha: 1)

        drawCenteredCTLine(ctx: ctx, attr: NSAttributedString(string: "STRUK GALON 19L", attributes: [.font: fT, .foregroundColor: dark]), centerX: W * 0.5, centerY: H * 0.86)
        drawCenteredCTLine(ctx: ctx, attr: NSAttributedString(string: "TRANSAKSI KE", attributes: [.font: fT, .foregroundColor: dark]), centerX: W * 0.5, centerY: H * 0.66)
        drawCenteredCTLine(ctx: ctx, attr: NSAttributedString(string: "12 / 12", attributes: [.font: fBig, .foregroundColor: red]), centerX: W * 0.5, centerY: H * 0.46)

        ctx.setStrokeColor(red: 0.74, green: 0.11, blue: 0.13, alpha: 0.95)
        ctx.setLineWidth(7)
        ctx.stroke(CGRect(x: 34, y: H * 0.08, width: W - 68, height: H * 0.14))
        drawCenteredCTLine(ctx: ctx, attr: NSAttributedString(string: "HAPUS PERMANEN", attributes: [.font: fRed, .foregroundColor: red]), centerX: W * 0.5, centerY: H * 0.15)
        return ctx.makeImage()!
    }

    static func makeNotebookSketchTexture(w: Int = 512, h: Int = 384) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4,
                            space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        let W = CGFloat(w), H = CGFloat(h)
        ctx.setFillColor(red: 0.87, green: 0.84, blue: 0.76, alpha: 1.0)
        ctx.fill(CGRect(x: 0, y: 0, width: W, height: H))
        // Ruled notebook lines
        ctx.setStrokeColor(red: 0.55, green: 0.66, blue: 0.76, alpha: 0.45)
        ctx.setLineWidth(2)
        for i in 1..<9 {
            let y = CGFloat(i) * H / 9.0
            ctx.move(to: CGPoint(x: 20, y: y)); ctx.addLine(to: CGPoint(x: W - 20, y: y)); ctx.strokePath()
        }
        // Center spine crease
        ctx.setStrokeColor(red: 0.45, green: 0.38, blue: 0.30, alpha: 0.55)
        ctx.setLineWidth(5)
        ctx.move(to: CGPoint(x: W * 0.5, y: 0)); ctx.addLine(to: CGPoint(x: W * 0.5, y: H)); ctx.strokePath()

        // Left page: Blue pen doodle sketch!
        ctx.saveGState()
        ctx.translateBy(x: W * 0.25, y: H * 0.52)
        ctx.rotate(by: -0.52)
        ctx.setFillColor(red: 0.16, green: 0.42, blue: 0.76, alpha: 0.92)
        ctx.fill(CGRect(x: -16, y: -85, width: 32, height: 155))
        ctx.setFillColor(red: 0.72, green: 0.74, blue: 0.78, alpha: 1)
        ctx.move(to: CGPoint(x: -16, y: 70)); ctx.addLine(to: CGPoint(x: 16, y: 70)); ctx.addLine(to: CGPoint(x: 0, y: 108)); ctx.closePath(); ctx.fillPath()
        ctx.restoreGState()

        // Right page: Handwritten urgent note "JANGAN LUPA SARI!"
        let f1 = CTFontCreateWithName("Noteworthy-Bold" as CFString, 42, nil)
        let f2 = CTFontCreateWithName("Noteworthy-Bold" as CFString, 48, nil)
        let ink = NSColor(calibratedRed: 0.12, green: 0.24, blue: 0.54, alpha: 0.95)
        drawCenteredCTLine(ctx: ctx, attr: NSAttributedString(string: "JANGAN", attributes: [.font: f1, .foregroundColor: ink]), centerX: W * 0.75, centerY: H * 0.72)
        drawCenteredCTLine(ctx: ctx, attr: NSAttributedString(string: "LUPA", attributes: [.font: f1, .foregroundColor: ink]), centerX: W * 0.75, centerY: H * 0.50)
        drawCenteredCTLine(ctx: ctx, attr: NSAttributedString(string: "SARI!", attributes: [.font: f2, .foregroundColor: NSColor(calibratedRed: 0.72, green: 0.14, blue: 0.16, alpha: 0.96)]), centerX: W * 0.75, centerY: H * 0.26)
        return ctx.makeImage()!
    }

    static func makeHalteSignTexture(w: Int = 512, h: Int = 256) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4,
                            space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        let W = CGFloat(w), H = CGFloat(h)
        ctx.setFillColor(red: 0.11, green: 0.27, blue: 0.44, alpha: 1.0)
        ctx.fill(CGRect(x: 0, y: 0, width: W, height: H))
        ctx.setStrokeColor(red: 0.88, green: 0.90, blue: 0.92, alpha: 0.9)
        ctx.setLineWidth(8)
        ctx.stroke(CGRect(x: 10, y: 10, width: W - 20, height: H - 20))
        let f1 = CTFontCreateWithName("HelveticaNeue-CondensedBlack" as CFString, 54, nil)
        let f2 = CTFontCreateWithName("HelveticaNeue-Bold" as CFString, 38, nil)
        drawCenteredCTLine(ctx: ctx, attr: NSAttributedString(string: "HALTE PESISIR", attributes: [.font: f1, .foregroundColor: NSColor(calibratedRed: 0.92, green: 0.94, blue: 0.96, alpha: 1)]), centerX: W * 0.5, centerY: H * 0.66)
        drawCenteredCTLine(ctx: ctx, attr: NSAttributedString(string: "BUS TERAKHIR 17.00", attributes: [.font: f2, .foregroundColor: NSColor(calibratedRed: 0.96, green: 0.78, blue: 0.34, alpha: 1)]), centerX: W * 0.5, centerY: H * 0.28)
        return ctx.makeImage()!
    }

    static func makeBusLEDTexture(text: String = "SISA 1 KURSI · 16:58", w: Int = 512, h: Int = 128) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4,
                            space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        let W = CGFloat(w), H = CGFloat(h)
        ctx.setFillColor(red: 0.05, green: 0.06, blue: 0.08, alpha: 1.0)
        ctx.fill(CGRect(x: 0, y: 0, width: W, height: H))
        let f = CTFontCreateWithName("Menlo-Bold" as CFString, 38, nil)
        drawCenteredCTLine(ctx: ctx, attr: NSAttributedString(string: text, attributes: [.font: f, .foregroundColor: NSColor(calibratedRed: 0.98, green: 0.66, blue: 0.16, alpha: 1)]), centerX: W * 0.5, centerY: H * 0.5)
        return ctx.makeImage()!
    }

    static func makeStopwatchDial(seconds: Double, alarmRed: Bool, size: Int = 256) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        let ctx = CGContext(data: nil, width: size, height: size, bitsPerComponent: 8, bytesPerRow: size * 4,
                            space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        let S = CGFloat(size)
        ctx.clear(CGRect(x: 0, y: 0, width: S, height: S))
        ctx.addEllipse(in: CGRect(x: 4, y: 4, width: S - 8, height: S - 8))
        ctx.clip()
        if alarmRed { ctx.setFillColor(red: 0.90, green: 0.78, blue: 0.78, alpha: 1.0) }
        else { ctx.setFillColor(red: 0.88, green: 0.87, blue: 0.82, alpha: 1.0) }
        ctx.fill(CGRect(x: 0, y: 0, width: S, height: S))
        let cx = S * 0.5, cy = S * 0.5, rad = S * 0.43
        ctx.setStrokeColor(red: 0.20, green: 0.22, blue: 0.26, alpha: 0.85)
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
        let c = alarmRed ? NSColor(calibratedRed: 0.76, green: 0.10, blue: 0.12, alpha: 1) : NSColor(calibratedRed: 0.12, green: 0.14, blue: 0.18, alpha: 1)
        drawCenteredCTLine(ctx: ctx, attr: NSAttributedString(string: txt, attributes: [.font: font, .foregroundColor: c]), centerX: cx, centerY: cy)
        return ctx.makeImage()!
    }

    static func makePhoneWaveformTexture(level: Double, time t: Double, label: String = "MEMO · 15 MNT LALU", sizeW: Int = 256, sizeH: Int = 440) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        let ctx = CGContext(data: nil, width: sizeW, height: sizeH, bitsPerComponent: 8, bytesPerRow: sizeW * 4,
                            space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        let W = CGFloat(sizeW), H = CGFloat(sizeH)
        ctx.setFillColor(red: 0.07, green: 0.10, blue: 0.16, alpha: 1.0)
        ctx.fill(CGRect(x: 0, y: 0, width: W, height: H))
        let font = CTFontCreateWithName("HelveticaNeue-Bold" as CFString, 20, nil)
        drawCenteredCTLine(ctx: ctx, attr: NSAttributedString(string: label, attributes: [.font: font, .foregroundColor: NSColor(calibratedRed: 0.88, green: 0.94, blue: 0.98, alpha: 0.95)]), centerX: W * 0.5, centerY: H * 0.79)
        let bars = 19, barW = W * 0.028, gap = W * 0.018
        let startX = (W - (CGFloat(bars) * (barW + gap) - gap)) * 0.5, cy = H * 0.48
        for i in 0..<bars {
            let phase = sin(t * 14.0 + Double(i) * 0.72) * 0.5 + 0.5
            let cw = 1.0 - abs(Double(i) - Double(bars - 1) * 0.5) / (Double(bars) * 0.55)
            let h = CGFloat(max(8.0, (14.0 + level * 115.0 * (0.35 + 0.65 * phase)) * max(0.25, cw)))
            ctx.setFillColor(red: 0.36, green: 0.78, blue: 0.96, alpha: 0.95)
            ctx.fill(CGRect(x: startX + CGFloat(i) * (barW + gap), y: cy - h * 0.5, width: barW, height: h))
        }
        ctx.setFillColor(red: 0.84, green: 0.22, blue: 0.24, alpha: 0.95)
        ctx.fillEllipse(in: CGRect(x: W * 0.5 - 22, y: H * 0.16 - 22, width: 44, height: 44))
        return ctx.makeImage()!
    }
}

// MARK: - Unified Trilogy Timeline & LipSync Models

struct TimelineV5Line: Decodable {
    let id: String
    let speaker: String
    let start: Double
    let end: Double
    let pan: Double
    let sub: String
}

struct TimelineV5: Decodable {
    let episode: String
    let fps: Int
    let total_duration: Double
    let total_frames: Int
    let beats: [String: Double]
    let lines: [TimelineV5Line]

    static func load(path: String) -> TimelineV5 {
        let data = try! Data(contentsOf: URL(fileURLWithPath: path))
        return try! JSONDecoder().decode(TimelineV5.self, from: data)
    }

    func beat(_ key: String, default val: Double = 0.0) -> Double { beats[key] ?? val }

    func activeLine(at t: Double) -> TimelineV5Line? {
        for ln in lines {
            if t >= ln.start - 0.04 && t <= ln.end + 0.08 { return ln }
        }
        return nil
    }
}

struct LipSampleV5 { var sariMouth = 0.0; var bimaMouth = 0.0; var phoneWave = 0.0 }

struct LipSyncV5 {
    let samples: [LipSampleV5]
    static func load(csvPath: String) -> LipSyncV5 {
        guard let raw = try? String(contentsOfFile: csvPath, encoding: .utf8) else { return LipSyncV5(samples: []) }
        var out: [LipSampleV5] = []
        for (i, ln) in raw.split(separator: "\n").enumerated() where i > 0 {
            let p = ln.split(separator: ",")
            if p.count >= 5 { out.append(LipSampleV5(sariMouth: Double(p[2]) ?? 0, bimaMouth: Double(p[3]) ?? 0, phoneWave: Double(p[4]) ?? 0)) }
        }
        return LipSyncV5(samples: out)
    }
    @inline(__always) func sample(atFrame f: Int) -> LipSampleV5 {
        guard !samples.isEmpty else { return LipSampleV5() }
        return samples[max(0, min(samples.count - 1, f))]
    }
}

// MARK: - Kinetic Safe-Zone HUD & Caption Compositor (Zero End-Card Overlap!)

struct CinemaOverlayV5State {
    var topBadge: String = "EP 01 · EMPAT MENIT"
    var locationTag: String = ""
    var showStopwatchHUD: Bool = false
    var stopwatchSeconds: Double = 0.0
    var stopwatchRed: Bool = false
    var subtitle: String = ""
    var isVoiceNote: Bool = false
    var endCardAlpha: Double = 0.0
    var endTitle: String = ""
    var endSubtitle: String = ""
}

enum CinemaOverlayV5Compositor {
    static func drawRoundedPill(ctx: CGContext, rect: CGRect, radius: CGFloat, fill: CGColor, stroke: CGColor?, lw: CGFloat = 2) {
        let p = CGPath(roundedRect: rect, cornerWidth: radius, cornerHeight: radius, transform: nil)
        ctx.addPath(p); ctx.setFillColor(fill); ctx.fillPath()
        if let st = stroke { ctx.addPath(p); ctx.setStrokeColor(st); ctx.setLineWidth(lw); ctx.strokePath() }
    }

    static func composite(into bgra: inout [UInt8], width: Int, height: Int, state: CinemaOverlayV5State) {
        let cs = CGColorSpaceCreateDeviceRGB()
        let bi = CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue
        bgra.withUnsafeMutableBytes { ptr in
            guard let base = ptr.baseAddress,
                  let ctx = CGContext(data: base, width: width, height: height, bitsPerComponent: 8, bytesPerRow: width * 4, space: cs, bitmapInfo: bi)
            else { return }
            let W = CGFloat(width), H = CGFloat(height), sc = W / 1080.0

            // Top-left Episode Badge + subtle Location Tag
            let badgeText = state.locationTag.isEmpty ? state.topBadge : "\(state.topBadge)  ·  \(state.locationTag)"
            let bFont = CTFontCreateWithName("HelveticaNeue-Bold" as CFString, 25 * sc, nil)
            let bAttr = NSAttributedString(string: badgeText, attributes: [.font: bFont, .foregroundColor: NSColor(calibratedRed: 0.94, green: 0.96, blue: 0.98, alpha: 0.94)])
            let bLine = CTLineCreateWithAttributedString(bAttr)
            var a: CGFloat = 0, d: CGFloat = 0, l: CGFloat = 0
            let bw = CGFloat(CTLineGetTypographicBounds(bLine, &a, &d, &l))
            let bRect = CGRect(x: 42 * sc, y: H - 150 * sc, width: bw + 44 * sc, height: 50 * sc)
            drawRoundedPill(ctx: ctx, rect: bRect, radius: 25 * sc, fill: CGColor(red: 0.06, green: 0.09, blue: 0.14, alpha: 0.72), stroke: CGColor(red: 0.75, green: 0.85, blue: 0.94, alpha: 0.28), lw: 1.5 * sc)
            V5TextureBank.drawCenteredCTLine(ctx: ctx, attr: bAttr, centerX: bRect.midX, centerY: bRect.midY)

            // Optional Stopwatch Counter Pill
            if state.showStopwatchHUD {
                let tot = max(0, Int(state.stopwatchSeconds.rounded(.down)))
                let txt = String(format: "%02d:%02d", tot / 60, tot % 60)
                let swFont = CTFontCreateWithName("Menlo-Bold" as CFString, 42 * sc, nil)
                let col = state.stopwatchRed ? NSColor(calibratedRed: 1.0, green: 0.34, blue: 0.34, alpha: 1.0) : NSColor(calibratedRed: 0.96, green: 0.97, blue: 0.98, alpha: 1.0)
                let pill = CGRect(x: W * 0.5 - 118 * sc, y: H - 255 * sc, width: 236 * sc, height: 74 * sc)
                let bg = state.stopwatchRed ? CGColor(red: 0.38, green: 0.06, blue: 0.08, alpha: 0.88) : CGColor(red: 0.08, green: 0.12, blue: 0.18, alpha: 0.80)
                let br = state.stopwatchRed ? CGColor(red: 0.98, green: 0.34, blue: 0.34, alpha: 0.92) : CGColor(red: 0.72, green: 0.84, blue: 0.94, alpha: 0.40)
                drawRoundedPill(ctx: ctx, rect: pill, radius: 37 * sc, fill: bg, stroke: br, lw: 2.5 * sc)
                V5TextureBank.drawCenteredCTLine(ctx: ctx, attr: NSAttributedString(string: txt, attributes: [.font: swFont, .foregroundColor: col]), centerX: pill.midX, centerY: pill.midY)
            }

            // Subtitle Pill — strictly hidden when End-Card appears!
            if !state.subtitle.isEmpty && state.endCardAlpha < 0.05 {
                let rows = state.subtitle.split(separator: "\n", omittingEmptySubsequences: false).map(String.init)
                let sFont = CTFontCreateWithName("HelveticaNeue-Bold" as CFString, 40 * sc, nil)
                let boxH = CGFloat(rows.count) * 56 * sc + 38 * sc
                let boxW = W * 0.86
                let box = CGRect(x: (W - boxW) * 0.5, y: 315 * sc, width: boxW, height: boxH)
                let fillC = state.isVoiceNote ? CGColor(red: 0.05, green: 0.13, blue: 0.22, alpha: 0.86) : CGColor(red: 0.06, green: 0.08, blue: 0.12, alpha: 0.78)
                let strokeC = state.isVoiceNote ? CGColor(red: 0.40, green: 0.82, blue: 0.98, alpha: 0.55) : CGColor(red: 1, green: 1, blue: 1, alpha: 0.18)
                drawRoundedPill(ctx: ctx, rect: box, radius: 22 * sc, fill: fillC, stroke: strokeC, lw: 2.0 * sc)
                for (ri, rTxt) in rows.enumerated() {
                    let cy = box.maxY - 46 * sc - CGFloat(ri) * 56 * sc
                    let fg = state.isVoiceNote ? NSColor(calibratedRed: 0.78, green: 0.94, blue: 1.0, alpha: 1) : NSColor(calibratedRed: 0.97, green: 0.97, blue: 0.96, alpha: 1)
                    V5TextureBank.drawCenteredCTLine(ctx: ctx, attr: NSAttributedString(string: rTxt, attributes: [.font: sFont, .foregroundColor: fg]), centerX: box.midX, centerY: cy)
                }
            }

            // Clean Cinematic End-Card Pill
            if state.endCardAlpha > 0.02 {
                let al = CGFloat(clamp01(state.endCardAlpha))
                let cardW = W * 0.86, cardH = 175 * sc
                let card = CGRect(x: (W - cardW) * 0.5, y: 275 * sc, width: cardW, height: cardH)
                drawRoundedPill(ctx: ctx, rect: card, radius: 26 * sc, fill: CGColor(red: 0.06, green: 0.09, blue: 0.14, alpha: 0.86 * al), stroke: CGColor(red: 0.96, green: 0.78, blue: 0.36, alpha: 0.72 * al), lw: 2.5 * sc)
                let f1 = CTFontCreateWithName("HelveticaNeue-CondensedBlack" as CFString, 42 * sc, nil)
                let f2 = CTFontCreateWithName("HelveticaNeue-Medium" as CFString, 30 * sc, nil)
                V5TextureBank.drawCenteredCTLine(ctx: ctx, attr: NSAttributedString(string: state.endTitle, attributes: [.font: f1, .foregroundColor: NSColor(calibratedRed: 0.98, green: 0.84, blue: 0.44, alpha: al)]), centerX: card.midX, centerY: card.midY + 26 * sc)
                V5TextureBank.drawCenteredCTLine(ctx: ctx, attr: NSAttributedString(string: state.endSubtitle, attributes: [.font: f2, .foregroundColor: NSColor(calibratedRed: 0.94, green: 0.96, blue: 0.98, alpha: al)]), centerX: card.midX, centerY: card.midY - 30 * sc)
            }
        }
    }
}

struct MemoryTelemetryV5 {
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
