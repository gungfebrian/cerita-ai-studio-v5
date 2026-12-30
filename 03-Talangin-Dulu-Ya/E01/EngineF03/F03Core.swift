import Foundation
import SceneKit
import CoreGraphics
import CoreText
import AppKit
import Darwin

// MARK: - Math & Utilities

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

// MARK: - Verified Outward-Normal Designer-Vinyl Meshes (ZERO Boxy Heads!)

func makeSculptedOvoidHead(rx: Double = 0.164, ry: Double = 0.160, rz: Double = 0.155, material: SCNMaterial) -> SCNGeometry {
    let latSegs = 34, lonSegs = 46
    var verts: [SCNVector3] = [], norms: [SCNVector3] = [], uvs: [CGPoint] = [], indices: [UInt32] = []
    func evalPoint(_ u: Double, _ v: Double) -> (Double, Double, Double) {
        let sinV = sin(v), cosV = cos(v)
        let nx = sinV * sin(u), ny = cosV, nz = sinV * cos(u)
        let cheekBand = exp(-pow((ny + 0.22) / 0.34, 2.0))
        let cheekW = 1.0 + 0.062 * cheekBand * (0.45 + 0.55 * abs(nx))
        let cheekF = 1.0 + 0.032 * cheekBand * max(0.0, nz)
        let chinTaper = 1.0 - 0.10 * smoothstep(-0.46, -0.95, ny)
        return (nx * rx * cheekW * chinTaper, ny * ry * (1.0 - 0.03 * smoothstep(-0.46, -0.95, ny)), nz * rz * cheekF * chinTaper)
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
            let pu = evalPoint(u + eps, v), pv = evalPoint(u, min(Double.pi - 1e-5, v + eps))
            let du = (pu.0 - p.0, pu.1 - p.1, pu.2 - p.2), dv = (pv.0 - p.0, pv.1 - p.1, pv.2 - p.2)
            var nx = dv.1 * du.2 - dv.2 * du.1, ny = dv.2 * du.0 - dv.0 * du.2, nz = dv.0 * du.1 - dv.1 * du.0
            if nx * p.0 + ny * p.1 + nz * p.2 < 0 { nx = -nx; ny = -ny; nz = -nz }
            let l = sqrt(nx*nx + ny*ny + nz*nz)
            norms.append(l > 1e-9 ? v3(nx/l, ny/l, nz/l) : v3(0, v < Double.pi * 0.5 ? 1 : -1, 0))
        }
    }
    let st = lonSegs + 1
    for iv in 0..<latSegs {
        for iu in 0..<lonSegs {
            let a = UInt32(iv*st+iu), b = UInt32((iv+1)*st+iu), c = UInt32((iv+1)*st+iu+1), d = UInt32(iv*st+iu+1)
            let pa = verts[Int(a)], pb = verts[Int(b)], pd = verts[Int(d)], na = norms[Int(a)]
            let e1x = Double(pb.x-pa.x), e1y = Double(pb.y-pa.y), e1z = Double(pb.z-pa.z)
            let e2x = Double(pd.x-pa.x), e2y = Double(pd.y-pa.y), e2z = Double(pd.z-pa.z)
            let dotN = (e1y*e2z-e1z*e2y)*Double(na.x) + (e1z*e2x-e1x*e2z)*Double(na.y) + (e1x*e2y-e1y*e2x)*Double(na.z)
            indices.append(contentsOf: dotN >= 0 ? [a, b, d, b, c, d] : [a, d, b, b, d, c])
        }
    }
    let geo = SCNGeometry(sources: [SCNGeometrySource(vertices: verts), SCNGeometrySource(normals: norms), SCNGeometrySource(textureCoordinates: uvs)], elements: [SCNGeometryElement(indices: indices, primitiveType: .triangles)])
    geo.firstMaterial = material
    return geo
}

func makeSculptedTorso(topRx: Double, topRz: Double, botRx: Double, botRz: Double, height: Double, material: SCNMaterial) -> SCNGeometry {
    let latSegs = 20, lonSegs = 32
    var verts: [SCNVector3] = [], norms: [SCNVector3] = [], uvs: [CGPoint] = [], indices: [UInt32] = []
    func eval(_ u: Double, _ t: Double) -> (Double, Double, Double) {
        let y = (t - 0.5) * height
        var rp = 1.0
        if t < 0.14 { rp = sqrt(max(0.02, 1.0 - pow(1.0 - t / 0.14, 2.0))) }
        else if t > 0.80 { rp = sqrt(max(0.02, 1.0 - pow((t - 0.80) / 0.20, 2.0))) }
        return (sin(u) * lerp(botRx, topRx, smoothstep(0.10, 0.85, t)) * rp, y, cos(u) * lerp(botRz, topRz, smoothstep(0.10, 0.85, t)) * rp)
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
            if nx * p.0 + ny * p.1 + nz * p.2 < 0 { nx = -nx; ny = -ny; nz = -nz }
            let l = sqrt(nx*nx + ny*ny + nz*nz)
            norms.append(l > 1e-9 ? v3(nx/l, ny/l, nz/l) : v3(0, t > 0.5 ? 1 : -1, 0))
        }
    }
    let st = lonSegs + 1
    for iv in 0..<latSegs {
        for iu in 0..<lonSegs {
            let a = UInt32(iv*st+iu), b = UInt32((iv+1)*st+iu), c = UInt32((iv+1)*st+iu+1), d = UInt32(iv*st+iu+1)
            let pa = verts[Int(a)], pb = verts[Int(b)], pd = verts[Int(d)], na = norms[Int(a)]
            let e1x = Double(pb.x-pa.x), e1y = Double(pb.y-pa.y), e1z = Double(pb.z-pa.z)
            let e2x = Double(pd.x-pa.x), e2y = Double(pd.y-pa.y), e2z = Double(pd.z-pa.z)
            let dotN = (e1y*e2z-e1z*e2y)*Double(na.x) + (e1z*e2x-e1x*e2z)*Double(na.y) + (e1x*e2y-e1y*e2x)*Double(na.z)
            indices.append(contentsOf: dotN >= 0 ? [a, b, d, b, c, d] : [a, d, b, b, d, c])
        }
    }
    let geo = SCNGeometry(sources: [SCNGeometrySource(vertices: verts), SCNGeometrySource(normals: norms), SCNGeometrySource(textureCoordinates: uvs)], elements: [SCNGeometryElement(indices: indices, primitiveType: .triangles)])
    geo.firstMaterial = material
    return geo
}

// MARK: - Procedural Textures (Neutral Cafe IBL, Skin+AO, Fabric, Props)

final class F03TextureBank {
    static func drawCenteredLine(ctx: CGContext, text: String, fontName: String, fontSize: CGFloat, color: NSColor, cx: CGFloat, cy: CGFloat) {
        let font = CTFontCreateWithName(fontName as CFString, fontSize, nil)
        let line = CTLineCreateWithAttributedString(NSAttributedString(string: text, attributes: [.font: font, .foregroundColor: color]))
        var a: CGFloat = 0, d: CGFloat = 0, l: CGFloat = 0
        let w = CGFloat(CTLineGetTypographicBounds(line, &a, &d, &l))
        ctx.textPosition = CGPoint(x: cx - w * 0.5, y: cy - (a - d) * 0.5)
        CTLineDraw(line, ctx)
    }

    static func makeSkinTexture(isDika: Bool, size: Int = 512) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        var px = [UInt8](repeating: 255, count: size * size * 4)
        let baseR = isDika ? 0.84 : 0.80
        let baseG = isDika ? 0.67 : 0.61
        let baseB = isDika ? 0.58 : 0.50
        for y in 0..<size {
            let vf = Double(y) / Double(size)
            let ao = (1.0 - 0.13 * (1.0 - smoothstep(0.08, 0.28, vf))) * (1.0 - 0.16 * smoothstep(0.76, 0.96, vf))
            for x in 0..<size {
                let uf = Double(x) / Double(size)
                let duR = min(abs(uf - 0.095), 1.0 - abs(uf - 0.095))
                let duL = min(abs(uf - 0.905), 1.0 - abs(uf - 0.905))
                // Dika has subtle tired freelancer under-eye tint!
                let bagV = vf - 0.545
                let bag = isDika ? max(exp(-(duR*duR/0.0011 + bagV*bagV/0.0005)), exp(-(duL*duL/0.0011 + bagV*bagV/0.0005))) * 0.16 : 0.0
                let chV = vf - 0.585
                let blush = max(exp(-(duR*duR/0.0022 + chV*chV/0.0040)), exp(-(duL*duL/0.0022 + chV*chV/0.0040))) * 0.18
                var r = lerp(baseR, 0.90, blush) * ao
                var g = lerp(baseG, 0.53, blush) * ao
                var b = lerp(baseB, 0.49, blush) * ao
                r = lerp(r, 0.48, bag); g = lerp(g, 0.43, bag); b = lerp(b, 0.50, bag)
                let idx = (y * size + x) * 4
                px[idx] = UInt8(clamp(r*255, 0, 255)); px[idx+1] = UInt8(clamp(g*255, 0, 255)); px[idx+2] = UInt8(clamp(b*255, 0, 255)); px[idx+3] = 255
            }
        }
        return CGContext(data: &px, width: size, height: size, bitsPerComponent: 8, bytesPerRow: size*4, space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!.makeImage()!
    }

    static func makeFabricTexture(r: Double, g: Double, b: Double, size: Int = 256) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        var px = [UInt8](repeating: 255, count: size * size * 4)
        for y in 0..<size {
            for x in 0..<size {
                let w = ((x/2 + y/2) % 2 == 0) ? sin(Double(x)*1.4)*0.5+0.5 : sin(Double(y)*1.4)*0.5+0.5
                let m = 1.0 + (w - 0.5) * 0.11
                let idx = (y*size+x)*4
                px[idx] = UInt8(clamp(r*m*255, 0, 255)); px[idx+1] = UInt8(clamp(g*m*255, 0, 255)); px[idx+2] = UInt8(clamp(b*m*255, 0, 255)); px[idx+3] = 255
            }
        }
        return CGContext(data: &px, width: size, height: size, bitsPerComponent: 8, bytesPerRow: size*4, space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!.makeImage()!
    }

    static func makeCafeIBL(rantMode: Bool, width: Int = 256, height: Int = 128) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        var px = [UInt8](repeating: 255, count: width * height * 4)
        for y in 0..<height {
            let v = Double(y) / Double(height - 1)
            let r: Double; let g: Double; let b: Double
            if !rantMode {
                // Crisp modern Jakarta cafe neutral daylight (5400K white-sky window + soft oak floor)
                r = v < 0.5 ? lerp(0.72, 0.94, v*2) : lerp(0.74, 0.42, (v-0.5)*2)
                g = v < 0.5 ? lerp(0.82, 0.95, v*2) : lerp(0.70, 0.38, (v-0.5)*2)
                b = v < 0.5 ? lerp(0.94, 0.97, v*2) : lerp(0.65, 0.35, (v-0.5)*2)
            } else {
                // Desaturated cool dark inner-mind space + subtle crimson horizon rim
                r = v < 0.5 ? lerp(0.14, 0.34, v*2) : lerp(0.20, 0.08, (v-0.5)*2)
                g = v < 0.5 ? lerp(0.16, 0.20, v*2) : lerp(0.15, 0.09, (v-0.5)*2)
                b = v < 0.5 ? lerp(0.24, 0.28, v*2) : lerp(0.22, 0.14, (v-0.5)*2)
            }
            for x in 0..<width {
                let u = Double(x) / Double(width)
                let dx = min(abs(u - 0.32), 1.0 - abs(u - 0.32)), dy = v - 0.26
                let softbox = exp(-(dx*dx/0.022 + dy*dy/0.020)) * (rantMode ? 0.16 : 0.32)
                let idx = (y*width+x)*4
                px[idx] = UInt8(clamp((r+softbox)*255, 0, 255)); px[idx+1] = UInt8(clamp((g+softbox)*255, 0, 255)); px[idx+2] = UInt8(clamp((b+softbox)*255, 0, 255)); px[idx+3] = 255
            }
        }
        return CGContext(data: &px, width: width, height: height, bitsPerComponent: 8, bytesPerRow: width*4, space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!.makeImage()!
    }

    static func makeReceiptTexture(size: Int = 512) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        let ctx = CGContext(data: nil, width: size, height: size, bitsPerComponent: 8, bytesPerRow: size*4, space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        let S = CGFloat(size)
        ctx.setFillColor(red: 0.96, green: 0.95, blue: 0.93, alpha: 1.0)
        ctx.fill(CGRect(x: 0, y: 0, width: S, height: S))
        let ink = NSColor(calibratedRed: 0.14, green: 0.15, blue: 0.18, alpha: 0.94)
        let red = NSColor(calibratedRed: 0.78, green: 0.14, blue: 0.15, alpha: 0.95)
        drawCenteredLine(ctx: ctx, text: "KOPI JAKSEL", fontName: "Menlo-Bold", fontSize: 38, color: ink, cx: S*0.5, cy: S*0.84)
        drawCenteredLine(ctx: ctx, text: "Matcha Jumbo   75.000", fontName: "Menlo-Regular", fontSize: 28, color: ink, cx: S*0.5, cy: S*0.64)
        drawCenteredLine(ctx: ctx, text: "Croffle x2     90.000", fontName: "Menlo-Regular", fontSize: 28, color: ink, cx: S*0.5, cy: S*0.52)
        drawCenteredLine(ctx: ctx, text: "Pasta & Kopi  120.000", fontName: "Menlo-Regular", fontSize: 28, color: ink, cx: S*0.5, cy: S*0.40)
        drawCenteredLine(ctx: ctx, text: "TOTAL: Rp 285.000", fontName: "Menlo-Bold", fontSize: 36, color: red, cx: S*0.5, cy: S*0.20)
        return ctx.makeImage()!
    }

    static func makePaylaterPhoneTexture(sizeW: Int = 256, sizeH: Int = 440) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        let ctx = CGContext(data: nil, width: sizeW, height: sizeH, bitsPerComponent: 8, bytesPerRow: sizeW*4, space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        let W = CGFloat(sizeW), H = CGFloat(sizeH)
        ctx.setFillColor(red: 0.08, green: 0.10, blue: 0.14, alpha: 1.0)
        ctx.fill(CGRect(x: 0, y: 0, width: W, height: H))
        // Red urgent notification card
        let card = CGRect(x: 16, y: H*0.42, width: W-32, height: H*0.34)
        let p = CGPath(roundedRect: card, cornerWidth: 18, cornerHeight: 18, transform: nil)
        ctx.setFillColor(red: 0.78, green: 0.14, blue: 0.16, alpha: 0.96)
        ctx.addPath(p); ctx.fillPath()
        let white = NSColor(calibratedRed: 0.99, green: 0.98, blue: 0.96, alpha: 1.0)
        let yellow = NSColor(calibratedRed: 1.0, green: 0.88, blue: 0.42, alpha: 1.0)
        drawCenteredLine(ctx: ctx, text: "PAYLATER ALERT", fontName: "HelveticaNeue-CondensedBlack", fontSize: 24, color: yellow, cx: W*0.5, cy: card.maxY - 34)
        drawCenteredLine(ctx: ctx, text: "JATUH TEMPO", fontName: "HelveticaNeue-Bold", fontSize: 26, color: white, cx: W*0.5, cy: card.midY - 2)
        drawCenteredLine(ctx: ctx, text: "HARI INI", fontName: "HelveticaNeue-Bold", fontSize: 24, color: white, cx: W*0.5, cy: card.minY + 32)
        return ctx.makeImage()!
    }
}

// MARK: - Timeline & LipSync Models (Film 03 Ep 01)

struct F03Beats: Decodable {
    let b01_start: Double; let b01_end: Double
    let b02_start: Double; let b02_end: Double
    let b03_start: Double; let items_t: Double; let bangsat_t: Double; let anjing_t: Double; let b03_end: Double
    let b04_start: Double; let slip_snap: Double; let b04_end: Double
    let b05_start: Double; let clink_t: Double; let b05_end: Double
    let b06_start: Double; let buzz_t: Double; let menace_t: Double; let b06_end: Double
}

struct F03Line: Decodable {
    let id: String; let speaker: String; let start: Double; let end: Double
    let sub_raw: String; let sub_bleep: String
}

struct F03Timeline: Decodable {
    let fps: Int; let total_duration: Double; let total_frames: Int
    let beats: F03Beats; let lines: [F03Line]

    static func load(path: String) -> F03Timeline {
        try! JSONDecoder().decode(F03Timeline.self, from: Data(contentsOf: URL(fileURLWithPath: path)))
    }
    func activeLine(at t: Double) -> F03Line? {
        for l in lines { if t >= l.start - 0.03 && t <= l.end + 0.08 { return l } }
        return nil
    }
}

struct F03LipSample { var dikaMouth: Double = 0; var rafiMouth: Double = 0; var voEnergy: Double = 0 }

struct F03LipSync {
    let samples: [F03LipSample]
    static func load(csvPath: String) -> F03LipSync {
        guard let raw = try? String(contentsOfFile: csvPath, encoding: .utf8) else { return F03LipSync(samples: []) }
        var out: [F03LipSample] = []
        for (i, ln) in raw.split(separator: "\n").enumerated() where i > 0 {
            let p = ln.split(separator: ",")
            if p.count >= 5 { out.append(F03LipSample(dikaMouth: Double(p[2]) ?? 0, rafiMouth: Double(p[3]) ?? 0, voEnergy: Double(p[4]) ?? 0)) }
        }
        return F03LipSync(samples: out)
    }
    func sample(atFrame f: Int) -> F03LipSample {
        samples.isEmpty ? F03LipSample() : samples[max(0, min(samples.count - 1, f))]
    }
}

struct MemoryTelemetryF03 {
    static func currentRSSMiB() -> Double {
        var info = mach_task_basic_info()
        var cnt = mach_msg_type_number_t(MemoryLayout<mach_task_basic_info>.size / MemoryLayout<natural_t>.size)
        let kr = withUnsafeMutablePointer(to: &info) { $0.withMemoryRebound(to: integer_t.self, capacity: Int(cnt)) { task_info(mach_task_self_, task_flavor_t(MACH_TASK_BASIC_INFO), $0, &cnt) } }
        return kr == KERN_SUCCESS ? Double(info.resident_size) / 1_048_576.0 : -1.0
    }
    static func peakRSSMiB() -> Double {
        var ru = rusage(); return getrusage(RUSAGE_SELF, &ru) == 0 ? Double(ru.ru_maxrss) / 1_048_576.0 : -1.0
    }
}
