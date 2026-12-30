import Foundation
import SceneKit
import CoreGraphics
import CoreText
import AppKit
import Darwin

// MARK: - Film 04 Core: Verified Outward-Normal Vinyl Meshes + High-Contrast Office Proof Textures

@inline(__always) func clamp01(_ x: Double) -> Double { max(0.0, min(1.0, x)) }
@inline(__always) func clamp(_ x: Double, _ lo: Double, _ hi: Double) -> Double { max(lo, min(hi, x)) }
@inline(__always) func lerp(_ a: Double, _ b: Double, _ t: Double) -> Double { a + (b - a) * t }
@inline(__always) func smoothstep(_ e0: Double, _ e1: Double, _ x: Double) -> Double {
    if e1 == e0 { return x < e0 ? 0.0 : 1.0 }
    let t = clamp01((x - e0) / (e1 - e0)); return t * t * (3.0 - 2.0 * t)
}
@inline(__always) func deg2rad(_ d: Double) -> CGFloat { CGFloat(d * Double.pi / 180.0) }
@inline(__always) func v3(_ x: Double, _ y: Double, _ z: Double) -> SCNVector3 { SCNVector3(CGFloat(x), CGFloat(y), CGFloat(z)) }
@inline(__always) func lerpV3(_ a: SCNVector3, _ b: SCNVector3, _ t: Double) -> SCNVector3 {
    let f = CGFloat(t); return SCNVector3(a.x + (b.x - a.x)*f, a.y + (b.y - a.y)*f, a.z + (b.z - a.z)*f)
}
@inline(__always) func distV3(_ a: SCNVector3, _ b: SCNVector3) -> Double {
    let dx = Double(a.x-b.x), dy = Double(a.y-b.y), dz = Double(a.z-b.z); return sqrt(dx*dx+dy*dy+dz*dz)
}
func colorRGB(_ r: Double, _ g: Double, _ b: Double, _ a: Double = 1.0) -> NSColor {
    NSColor(calibratedRed: CGFloat(clamp01(r)), green: CGFloat(clamp01(g)), blue: CGFloat(clamp01(b)), alpha: CGFloat(clamp01(a)))
}

func makeSculptedOvoidHead(rx: Double = 0.162, ry: Double = 0.160, rz: Double = 0.154, material: SCNMaterial) -> SCNGeometry {
    let lat = 34, lon = 46
    var verts: [SCNVector3] = [], norms: [SCNVector3] = [], uvs: [CGPoint] = [], idx: [UInt32] = []
    func ev(_ u: Double, _ v: Double) -> (Double, Double, Double) {
        let sV = sin(v), cV = cos(v), nx = sV*sin(u), ny = cV, nz = sV*cos(u)
        let cb = exp(-pow((ny+0.22)/0.34, 2.0))
        let ct = 1.0 - 0.11 * smoothstep(-0.46, -0.95, ny)
        return (nx*rx*(1+0.058*cb*(0.45+0.55*abs(nx)))*ct, ny*ry*(1-0.03*smoothstep(-0.46,-0.95,ny)), nz*rz*(1+0.03*cb*max(0,nz))*ct)
    }
    let eps = 1e-3
    for iv in 0...lat {
        let vf = Double(iv)/Double(lat), v = max(1e-4, min(Double.pi-1e-4, vf*Double.pi))
        for iu in 0...lon {
            let uf = Double(iu)/Double(lon), u = uf*Double.pi*2
            let p = ev(u, v); verts.append(v3(p.0,p.1,p.2)); uvs.append(CGPoint(x: uf, y: vf))
            let pu = ev(u+eps, v), pv = ev(u, min(Double.pi-1e-5, v+eps))
            let du = (pu.0-p.0, pu.1-p.1, pu.2-p.2), dv = (pv.0-p.0, pv.1-p.1, pv.2-p.2)
            var nx = dv.1*du.2-dv.2*du.1, ny = dv.2*du.0-dv.0*du.2, nz = dv.0*du.1-dv.1*du.0
            if nx*p.0+ny*p.1+nz*p.2 < 0 { nx = -nx; ny = -ny; nz = -nz }
            let l = sqrt(nx*nx+ny*ny+nz*nz); norms.append(l > 1e-9 ? v3(nx/l,ny/l,nz/l) : v3(0,1,0))
        }
    }
    let st = lon + 1
    for iv in 0..<lat {
        for iu in 0..<lon {
            let a = UInt32(iv*st+iu), b = UInt32((iv+1)*st+iu), c = UInt32((iv+1)*st+iu+1), d = UInt32(iv*st+iu+1)
            let pa = verts[Int(a)], pb = verts[Int(b)], pd = verts[Int(d)], na = norms[Int(a)]
            let e1 = (Double(pb.x-pa.x), Double(pb.y-pa.y), Double(pb.z-pa.z)), e2 = (Double(pd.x-pa.x), Double(pd.y-pa.y), Double(pd.z-pa.z))
            let dotN = (e1.1*e2.2-e1.2*e2.1)*Double(na.x) + (e1.2*e2.0-e1.0*e2.2)*Double(na.y) + (e1.0*e2.1-e1.1*e2.0)*Double(na.z)
            idx.append(contentsOf: dotN >= 0 ? [a,b,d,b,c,d] : [a,d,b,b,d,c])
        }
    }
    let g = SCNGeometry(sources: [SCNGeometrySource(vertices: verts), SCNGeometrySource(normals: norms), SCNGeometrySource(textureCoordinates: uvs)], elements: [SCNGeometryElement(indices: idx, primitiveType: .triangles)])
    g.firstMaterial = material; return g
}

func makeSculptedTorso(topRx: Double, topRz: Double, botRx: Double, botRz: Double, height: Double, material: SCNMaterial) -> SCNGeometry {
    let lat = 20, lon = 32
    var verts: [SCNVector3] = [], norms: [SCNVector3] = [], uvs: [CGPoint] = [], idx: [UInt32] = []
    func ev(_ u: Double, _ t: Double) -> (Double, Double, Double) {
        let y = (t - 0.5) * height
        var rp = 1.0
        if t < 0.14 { rp = sqrt(max(0.02, 1.0 - pow(1.0 - t/0.14, 2.0))) }
        else if t > 0.80 { rp = sqrt(max(0.02, 1.0 - pow((t-0.80)/0.20, 2.0))) }
        return (sin(u)*lerp(botRx,topRx,smoothstep(0.10,0.85,t))*rp, y, cos(u)*lerp(botRz,topRz,smoothstep(0.10,0.85,t))*rp)
    }
    let eps = 1e-3
    for iv in 0...lat {
        let tf = Double(iv)/Double(lat), t = max(1e-4, min(1-1e-4, tf))
        for iu in 0...lon {
            let uf = Double(iu)/Double(lon), u = uf*Double.pi*2
            let p = ev(u, t); verts.append(v3(p.0,p.1,p.2)); uvs.append(CGPoint(x: uf, y: 1-tf))
            let pu = ev(u+eps, t), pt = ev(u, min(1-1e-5, t+eps))
            let du = (pu.0-p.0, pu.1-p.1, pu.2-p.2), dt = (pt.0-p.0, pt.1-p.1, pt.2-p.2)
            var nx = du.1*dt.2-du.2*dt.1, ny = du.2*dt.0-du.0*dt.2, nz = du.0*dt.1-du.1*dt.0
            if nx*p.0+ny*p.1+nz*p.2 < 0 { nx = -nx; ny = -ny; nz = -nz }
            let l = sqrt(nx*nx+ny*ny+nz*nz); norms.append(l > 1e-9 ? v3(nx/l,ny/l,nz/l) : v3(0,1,0))
        }
    }
    let st = lon + 1
    for iv in 0..<lat {
        for iu in 0..<lon {
            let a = UInt32(iv*st+iu), b = UInt32((iv+1)*st+iu), c = UInt32((iv+1)*st+iu+1), d = UInt32(iv*st+iu+1)
            let pa = verts[Int(a)], pb = verts[Int(b)], pd = verts[Int(d)], na = norms[Int(a)]
            let e1 = (Double(pb.x-pa.x), Double(pb.y-pa.y), Double(pb.z-pa.z)), e2 = (Double(pd.x-pa.x), Double(pd.y-pa.y), Double(pd.z-pa.z))
            let dotN = (e1.1*e2.2-e1.2*e2.1)*Double(na.x) + (e1.2*e2.0-e1.0*e2.2)*Double(na.y) + (e1.0*e2.1-e1.1*e2.0)*Double(na.z)
            idx.append(contentsOf: dotN >= 0 ? [a,b,d,b,c,d] : [a,d,b,b,d,c])
        }
    }
    let g = SCNGeometry(sources: [SCNGeometrySource(vertices: verts), SCNGeometrySource(normals: norms), SCNGeometrySource(textureCoordinates: uvs)], elements: [SCNGeometryElement(indices: idx, primitiveType: .triangles)])
    g.firstMaterial = material; return g
}

final class F04Tex {
    static func drawLine(ctx: CGContext, text: String, fontName: String, fontSize: CGFloat, color: NSColor, cx: CGFloat, cy: CGFloat) {
        let font = CTFontCreateWithName(fontName as CFString, fontSize, nil)
        let line = CTLineCreateWithAttributedString(NSAttributedString(string: text, attributes: [.font: font, .foregroundColor: color]))
        var a: CGFloat = 0, d: CGFloat = 0, l: CGFloat = 0
        let w = CGFloat(CTLineGetTypographicBounds(line, &a, &d, &l))
        ctx.textPosition = CGPoint(x: cx - w*0.5, y: cy - (a - d)*0.5)
        CTLineDraw(line, ctx)
    }

    static func makeOfficeIBL(width: Int = 256, height: Int = 128) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        var px = [UInt8](repeating: 255, count: width*height*4)
        for y in 0..<height {
            let v = Double(y)/Double(height-1)
            // Crisp cold fluorescent 6000K cyan-slate ceiling + warm desk reflection below!
            let r = v < 0.5 ? lerp(0.32, 0.56, v*2) : lerp(0.46, 0.14, (v-0.5)*2)
            let g = v < 0.5 ? lerp(0.48, 0.70, v*2) : lerp(0.44, 0.18, (v-0.5)*2)
            let b = v < 0.5 ? lerp(0.62, 0.80, v*2) : lerp(0.42, 0.24, (v-0.5)*2)
            for x in 0..<width {
                let u = Double(x)/Double(width)
                let fluor = exp(-pow(v - 0.18, 2)/0.008) * 0.28
                let lamp = exp(-(pow(min(abs(u-0.5), 1-abs(u-0.5)), 2)/0.02 + pow(v-0.44, 2)/0.015)) * 0.22
                let i = (y*width+x)*4
                px[i] = UInt8(clamp((r + fluor*0.9 + lamp*1.1)*255, 0, 255))
                px[i+1] = UInt8(clamp((g + fluor*0.98 + lamp*0.82)*255, 0, 255))
                px[i+2] = UInt8(clamp((b + fluor*1.05 + lamp*0.42)*255, 0, 255))
                px[i+3] = 255
            }
        }
        return CGContext(data: &px, width: width, height: height, bitsPerComponent: 8, bytesPerRow: width*4, space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!.makeImage()!
    }

    static func makeSkin(isWulan: Bool, size: Int = 512) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        var px = [UInt8](repeating: 255, count: size*size*4)
        let br = isWulan ? 0.85 : 0.81, bg = isWulan ? 0.68 : 0.63, bb = isWulan ? 0.59 : 0.53
        for y in 0..<size {
            let vf = Double(y)/Double(size)
            let ao = (1.0 - 0.13*(1.0 - smoothstep(0.08, 0.28, vf))) * (1.0 - 0.16*smoothstep(0.76, 0.96, vf))
            for x in 0..<size {
                let uf = Double(x)/Double(size)
                let duR = min(abs(uf-0.095), 1-abs(uf-0.095)), duL = min(abs(uf-0.905), 1-abs(uf-0.905)), dv = vf - 0.58
                let bl = max(exp(-(duR*duR/0.0022+dv*dv/0.0040)), exp(-(duL*duL/0.0022+dv*dv/0.0040))) * (isWulan ? 0.24 : 0.16)
                let i = (y*size+x)*4
                px[i] = UInt8(clamp(lerp(br, 0.90, bl)*ao*255, 0, 255))
                px[i+1] = UInt8(clamp(lerp(bg, 0.52, bl)*ao*255, 0, 255))
                px[i+2] = UInt8(clamp(lerp(bb, 0.50, bl)*ao*255, 0, 255))
                px[i+3] = 255
            }
        }
        return CGContext(data: &px, width: size, height: size, bitsPerComponent: 8, bytesPerRow: size*4, space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!.makeImage()!
    }

    static func makeInvoiceTex(size: Int = 512) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        let ctx = CGContext(data: nil, width: size, height: size, bitsPerComponent: 8, bytesPerRow: size*4, space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        let S = CGFloat(size)
        ctx.setFillColor(red: 0.97, green: 0.97, blue: 0.96, alpha: 1.0); ctx.fill(CGRect(x: 0, y: 0, width: S, height: S))
        let ink = NSColor(calibratedRed: 0.10, green: 0.13, blue: 0.18, alpha: 1.0)
        let grn = NSColor(calibratedRed: 0.12, green: 0.62, blue: 0.34, alpha: 1.0)
        drawLine(ctx: ctx, text: "FAKTUR REIMBURSE", fontName: "HelveticaNeue-Bold", fontSize: 34, color: ink, cx: S*0.5, cy: S*0.82)
        drawLine(ctx: ctx, text: "VENDOR KLIEN", fontName: "HelveticaNeue-Medium", fontSize: 30, color: grn, cx: S*0.5, cy: S*0.66)
        drawLine(ctx: ctx, text: "Rp 18.500.000", fontName: "HelveticaNeue-CondensedBlack", fontSize: 64, color: ink, cx: S*0.5, cy: S*0.44)
        drawLine(ctx: ctx, text: "ACC: KEPONAKAN BOS ✓", fontName: "Menlo-Bold", fontSize: 26, color: grn, cx: S*0.5, cy: S*0.20)
        return ctx.makeImage()!
    }

    static func makeThermalReceiptTex(backSideVIP: Bool, size: Int = 512) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        let ctx = CGContext(data: nil, width: size, height: size, bitsPerComponent: 8, bytesPerRow: size*4, space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        let S = CGFloat(size)
        ctx.setFillColor(red: 0.95, green: 0.93, blue: 0.87, alpha: 1.0); ctx.fill(CGRect(x: 0, y: 0, width: S, height: S))
        let ink = NSColor(calibratedRed: 0.12, green: 0.13, blue: 0.16, alpha: 1.0)
        let red = NSColor(calibratedRed: 0.84, green: 0.14, blue: 0.16, alpha: 1.0)
        if !backSideVIP {
            drawLine(ctx: ctx, text: "STRUK ASLI", fontName: "Menlo-Bold", fontSize: 36, color: ink, cx: S*0.5, cy: S*0.82)
            drawLine(ctx: ctx, text: "BATAL / REFUND", fontName: "HelveticaNeue-CondensedBlack", fontSize: 44, color: red, cx: S*0.5, cy: S*0.60)
            drawLine(ctx: ctx, text: "Rp 2.500.000", fontName: "HelveticaNeue-CondensedBlack", fontSize: 60, color: ink, cx: S*0.5, cy: S*0.36)
            drawLine(ctx: ctx, text: "21:47 WIB", fontName: "Menlo-Bold", fontSize: 34, color: red, cx: S*0.5, cy: S*0.16)
        } else {
            drawLine(ctx: ctx, text: "KARTU KANTOR", fontName: "Menlo-Bold", fontSize: 34, color: ink, cx: S*0.5, cy: S*0.82)
            drawLine(ctx: ctx, text: "KARAOKE · RUANG VIP", fontName: "HelveticaNeue-CondensedBlack", fontSize: 44, color: red, cx: S*0.5, cy: S*0.58)
            drawLine(ctx: ctx, text: "JAM 21:47 WIB", fontName: "HelveticaNeue-CondensedBlack", fontSize: 52, color: ink, cx: S*0.5, cy: S*0.36)
            drawLine(ctx: ctx, text: "REFUND -> REK PRIBADI", fontName: "Menlo-Bold", fontSize: 28, color: red, cx: S*0.5, cy: S*0.16)
        }
        return ctx.makeImage()!
    }

    static func makeBossPhoneTex(w: Int = 256, h: Int = 440) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w*4, space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        let W = CGFloat(w), H = CGFloat(h)
        ctx.setFillColor(red: 0.06, green: 0.09, blue: 0.13, alpha: 1.0); ctx.fill(CGRect(x: 0, y: 0, width: W, height: H))
        let wh = NSColor(calibratedRed: 0.98, green: 0.98, blue: 0.97, alpha: 1.0)
        let am = NSColor(calibratedRed: 0.98, green: 0.78, blue: 0.30, alpha: 1.0)
        let rd = NSColor(calibratedRed: 0.94, green: 0.28, blue: 0.30, alpha: 1.0)
        drawLine(ctx: ctx, text: "OTORISASI BANK", fontName: "HelveticaNeue-Bold", fontSize: 20, color: am, cx: W*0.5, cy: H*0.82)
        drawLine(ctx: ctx, text: "PAK HENDRA", fontName: "HelveticaNeue-CondensedBlack", fontSize: 34, color: wh, cx: W*0.5, cy: H*0.66)
        drawLine(ctx: ctx, text: "(OM / BOS)", fontName: "HelveticaNeue-Bold", fontSize: 24, color: rd, cx: W*0.5, cy: H*0.54)
        // Green SEND button
        let btn = CGRect(x: 24, y: H*0.18, width: W-48, height: 64)
        let p = CGPath(roundedRect: btn, cornerWidth: 16, cornerHeight: 16, transform: nil)
        ctx.setFillColor(red: 0.14, green: 0.68, blue: 0.36, alpha: 1.0); ctx.addPath(p); ctx.fillPath()
        drawLine(ctx: ctx, text: "KIRIM KE GRUP", fontName: "HelveticaNeue-Bold", fontSize: 22, color: wh, cx: W*0.5, cy: btn.midY)
        return ctx.makeImage()!
    }
}

struct F04Beats: Decodable {
    let b01_start: Double; let b01_end: Double; let b02_start: Double; let b02_end: Double
    let b03_start: Double; let b03_end: Double; let b04_start: Double; let vip_t: Double; let b04_end: Double
    let b05_start: Double; let clink_t: Double; let b05_end: Double
    let b06_start: Double; let sub_t: Double; let b06_end: Double
}
struct F04Line: Decodable { let id: String; let speaker: String; let start: Double; let end: Double; let sub: String }
struct F04Timeline: Decodable {
    let fps: Int; let total_duration: Double; let total_frames: Int; let beats: F04Beats; let lines: [F04Line]
    static func load(_ p: String) -> F04Timeline { try! JSONDecoder().decode(F04Timeline.self, from: Data(contentsOf: URL(fileURLWithPath: p))) }
    func activeLine(at t: Double) -> F04Line? { lines.first { t >= $0.start - 0.03 && t <= $0.end + 0.08 } }
}
struct F04Lip { var wulan: Double = 0; var raka: Double = 0 }
struct F04LipSync {
    let samples: [F04Lip]
    static func load(_ p: String) -> F04LipSync {
        guard let raw = try? String(contentsOfFile: p, encoding: .utf8) else { return F04LipSync(samples: []) }
        var out: [F04Lip] = []
        for (i, l) in raw.split(separator: "\n").enumerated() where i > 0 {
            let c = l.split(separator: ",")
            if c.count >= 4 { out.append(F04Lip(wulan: Double(c[2]) ?? 0, raka: Double(c[3]) ?? 0)) }
        }
        return F04LipSync(samples: out)
    }
    func sample(_ f: Int) -> F04Lip { samples.isEmpty ? F04Lip() : samples[max(0, min(samples.count-1, f))] }
}
struct MemTelF04 {
    static func peak() -> Double { var r = rusage(); return getrusage(RUSAGE_SELF, &r) == 0 ? Double(r.ru_maxrss)/1_048_576.0 : -1 }
}
