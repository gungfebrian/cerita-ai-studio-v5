import Foundation
import SceneKit
import CoreGraphics
import CoreText
import AppKit
import Darwin

// MARK: - Math & Helpers

@inline(__always) func slClamp01(_ x: Double) -> Double { max(0.0, min(1.0, x)) }
@inline(__always) func slClamp(_ x: Double, _ lo: Double, _ hi: Double) -> Double { max(lo, min(hi, x)) }
@inline(__always) func slLerp(_ a: Double, _ b: Double, _ t: Double) -> Double { a + (b - a) * t }
@inline(__always) func slSmooth(_ e0: Double, _ e1: Double, _ x: Double) -> Double {
    if e1 == e0 { return x < e0 ? 0 : 1 }
    let t = slClamp01((x - e0) / (e1 - e0))
    return t * t * (3.0 - 2.0 * t)
}
@inline(__always) func slCubicOut(_ t: Double) -> Double { let u = 1.0 - slClamp01(t); return 1.0 - u*u*u }
@inline(__always) func slDeg(_ d: Double) -> CGFloat { CGFloat(d * Double.pi / 180.0) }
@inline(__always) func slV3(_ x: Double, _ y: Double, _ z: Double) -> SCNVector3 { SCNVector3(CGFloat(x), CGFloat(y), CGFloat(z)) }
@inline(__always) func slLerpV3(_ a: SCNVector3, _ b: SCNVector3, _ t: Double) -> SCNVector3 {
    let f = CGFloat(t); return SCNVector3(a.x + (b.x - a.x)*f, a.y + (b.y - a.y)*f, a.z + (b.z - a.z)*f)
}
func slRGB(_ r: Double, _ g: Double, _ b: Double, _ a: Double = 1.0) -> NSColor {
    NSColor(calibratedRed: CGFloat(slClamp01(r)), green: CGFloat(slClamp01(g)), blue: CGFloat(slClamp01(b)), alpha: CGFloat(slClamp01(a)))
}

enum ArtStyleID: String, CaseIterable {
    case styleA = "StyleA" // Pixar Subsurface Cinema (30fps smooth arcs)
    case styleB = "StyleB" // Spider-Verse Cel-Toon + Ink Outline (12fps on-twos)
    case styleC = "StyleC" // Aardman/Laika Stop-Motion Felt & Clay (15fps tactile macro)
    case styleD = "StyleD" // Editorial Neon-Rim Stylized 3D (kinetic modern ease)

    var title: String {
        switch self {
        case .styleA: return "STYLE A · PIXAR SSS CINEMA"
        case .styleB: return "STYLE B · SPIDER-VERSE CEL-TOON"
        case .styleC: return "STYLE C · STOP-MOTION FELT & CLAY"
        case .styleD: return "STYLE D · EDITORIAL NEON-RIM"
        }
    }
    var subtitle: String {
        switch self {
        case .styleA: return "Subsurface Skin · Proporsi 4.2x · Animasi 30fps Halus"
        case .styleB: return "Cel-Shader + Ink Outline + Halftone · Animasi 12fps On-Twos"
        case .styleC: return "Wool-Felt Fuzz + Clay Bump · Macro DOF · 15fps Stop-Motion"
        case .styleD: return "Dual-Rim Amber/Cyan · Siluet Editorial · Gerak Kinetic"
        }
    }
}

// MARK: - Custom Metal SCNShaderModifiers (True Per-Style Look-Dev!)

enum StyleMetalShaders {
    /// Style A: Real Subsurface Scattering (SSS) wrap illumination on skin + soft velvet rim!
    static let pixarSkinLighting = """
    float ndl = dot(_surface.normal, _light.direction);
    float wrap = clamp((ndl + 0.42) / 1.42, 0.0, 1.0);
    float sssBand = exp(-pow((ndl + 0.08) * 3.2, 2.0)) * 0.34;
    float3 sssTint = float3(0.95, 0.36, 0.24) * sssBand;
    float fresnel = pow(1.0 - clamp(dot(_surface.normal, _surface.view), 0.0, 1.0), 3.2);
    float3 rim = float3(1.0, 0.90, 0.78) * fresnel * 0.22;
    _lightingContribution.diffuse += (_light.intensity.rgb * (wrap + sssTint) + rim);
    float3 halfV = normalize(_light.direction + _surface.view);
    float spec = pow(max(dot(_surface.normal, halfV), 0.0), 28.0) * 0.14;
    _lightingContribution.specular += _light.intensity.rgb * spec;
    """

    static let pixarFabricSurface = """
    float fres = pow(1.0 - clamp(dot(_surface.normal, _surface.view), 0.0, 1.0), 2.8);
    _surface.diffuse.rgb += float3(0.10, 0.11, 0.13) * fres;
    """

    /// Style B: True 3-Band Stepped Spider-Verse Cel-Toon + Comic Shadow Halftone Dots + Crisp Rim!
    static let celToonLighting = """
    float ndl = dot(_surface.normal, _light.direction);
    float band = (ndl > 0.42) ? 1.05 : ((ndl > 0.02) ? 0.76 : 0.40);
    float2 screenDot = fract(_surface.position.xy * 42.0) - 0.5;
    float dotMask = smoothstep(0.24, 0.32, length(screenDot));
    float halftone = (ndl < 0.05) ? mix(0.84, 1.0, dotMask) : 1.0;
    float3 shadowTint = (ndl < 0.02) ? float3(0.68, 0.76, 1.08) : float3(1.0, 0.99, 0.96);
    float fres = pow(1.0 - clamp(dot(_surface.normal, _surface.view), 0.0, 1.0), 3.5);
    float rimStep = smoothstep(0.45, 0.58, fres);
    float3 rimCol = float3(0.55, 0.92, 1.0) * rimStep * 0.48;
    _lightingContribution.diffuse += _light.intensity.rgb * (band * halftone) * shadowTint + rimCol;
    """

    /// Style C: Tactile Stop-Motion Wool-Felt Fuzz Fresnel + Hand-Sculpted Clay Micro-Grain!
    static let feltClaySurface = """
    float3 wp = _surface.position.xyz * 65.0;
    float grain = sin(wp.x) * cos(wp.y * 1.3) * sin(wp.z * 0.9) * 0.045;
    float fuzz = pow(1.0 - clamp(dot(_surface.normal, _surface.view), 0.0, 1.0), 2.1);
    _surface.diffuse.rgb = clamp(_surface.diffuse.rgb * (1.0 + grain) + float3(0.18, 0.16, 0.13) * fuzz, 0.0, 1.0);
    _surface.roughness = clamp(_surface.roughness + 0.12 + grain * 0.5, 0.5, 1.0);
    """

    /// Style D: Dramatic Editorial Dual-Color Rim-Lit Stylized Shader (Warm Coral Key vs Electric Cyan Rim)!
    static let editorialNeonLighting = """
    float ndl = dot(_surface.normal, _light.direction);
    float keyTerm = smoothstep(-0.25, 0.85, ndl);
    float fres = pow(1.0 - clamp(dot(_surface.normal, _surface.view), 0.0, 1.0), 2.5);
    float rightSide = smoothstep(-0.2, 0.5, _surface.normal.x);
    float3 dualRim = mix(float3(0.18, 0.88, 0.98), float3(1.0, 0.58, 0.28), rightSide) * fres * 0.62;
    float3 coolShadow = float3(0.16, 0.24, 0.38) * (1.0 - keyTerm) * 0.45;
    _lightingContribution.diffuse += _light.intensity.rgb * (keyTerm * 0.95) + coolShadow + dualRim;
    float3 hV = normalize(_light.direction + _surface.view);
    float spec = pow(max(dot(_surface.normal, hV), 0.0), 42.0) * 0.24;
    _lightingContribution.specular += _light.intensity.rgb * spec;
    """
}

// MARK: - Distinct Sculpted Head & Torso Geometries Per Art Style (NOT One-Size-Fits-All!)

func makeStyleHeadMesh(style: ArtStyleID, material: SCNMaterial) -> SCNGeometry {
    let lat = 40, lon = 52
    var verts: [SCNVector3] = [], norms: [SCNVector3] = [], uvs: [CGPoint] = [], indices: [UInt32] = []

    func eval(_ u: Double, _ v: Double) -> (Double, Double, Double) {
        let sV = sin(v), cV = cos(v)
        let nx = sV * sin(u), ny = cV, nz = sV * cos(u)
        switch style {
        case .styleA:
            // Pixar/Disney refined sculpted human head: slender oval, subtle cheek plane, graceful jaw taper!
            let jaw = slSmooth(-0.25, -0.92, ny)
            let cheek = exp(-pow((ny + 0.14) / 0.28, 2.0)) * max(0.0, nz)
            let rx = 0.140 * (1.0 - 0.24 * jaw) * (1.0 + 0.05 * cheek)
            let ry = 0.168
            let rz = 0.146 * (1.0 - 0.14 * jaw) * (1.0 + 0.04 * cheek)
            return (nx * rx, ny * ry, nz * rz)
        case .styleB:
            // Spider-Verse / Anime stylized angular head: crisp jawline V-taper + sleek cheekbones!
            let jaw = slSmooth(-0.18, -0.95, ny)
            let sideFlat = 1.0 - 0.08 * pow(abs(nx), 2.0)
            let rx = 0.136 * sideFlat * (1.0 - 0.34 * jaw)
            let ry = 0.172
            let rz = 0.142 * (1.0 - 0.20 * jaw)
            return (nx * rx, ny * ry, nz * rz)
        case .styleC:
            // Aardman/Laika handcrafted stop-motion clay head: warm expressive pear-cheeks + soft round chin!
            let cheekBand = exp(-pow((ny + 0.22) / 0.34, 2.0))
            let rx = 0.158 * (1.0 + 0.08 * cheekBand)
            let ry = 0.156
            let rz = 0.150 * (1.0 + 0.05 * cheekBand * max(0.0, nz))
            return (nx * rx, ny * ry, nz * rz)
        case .styleD:
            // Editorial Stylized Architectural Head: clean sculpted cheekbones & graceful V-chin (zero brow clip!)
            let jaw = slSmooth(-0.22, -0.94, ny)
            let rx = 0.135 * (1.0 - 0.26 * jaw)
            let ry = 0.172
            let rz = 0.144 * (1.0 - 0.16 * jaw)
            return (nx * rx, ny * ry, nz * rz)
        }
    }

    let eps = 1e-3
    for iv in 0...lat {
        let vf = Double(iv) / Double(lat), v = max(1e-4, min(Double.pi - 1e-4, vf * Double.pi))
        for iu in 0...lon {
            let uf = Double(iu) / Double(lon), u = uf * Double.pi * 2.0
            let p = eval(u, v)
            verts.append(slV3(p.0, p.1, p.2)); uvs.append(CGPoint(x: uf, y: vf))
            let pu = eval(u + eps, v), pv = eval(u, min(Double.pi - 1e-5, v + eps))
            let du = (pu.0 - p.0, pu.1 - p.1, pu.2 - p.2), dv = (pv.0 - p.0, pv.1 - p.1, pv.2 - p.2)
            var nx = dv.1 * du.2 - dv.2 * du.1, ny = dv.2 * du.0 - dv.0 * du.2, nz = dv.0 * du.1 - dv.1 * du.0
            if nx * p.0 + ny * p.1 + nz * p.2 < 0 { nx = -nx; ny = -ny; nz = -nz }
            let len = sqrt(nx*nx + ny*ny + nz*nz)
            if len > 1e-9 { nx /= len; ny /= len; nz /= len } else { nx = 0; ny = (v < Double.pi*0.5 ? 1 : -1); nz = 0 }
            norms.append(slV3(nx, ny, nz))
        }
    }
    let st = lon + 1
    for iv in 0..<lat {
        for iu in 0..<lon {
            let a = UInt32(iv*st + iu), b = UInt32((iv+1)*st + iu)
            let c = UInt32((iv+1)*st + (iu+1)), d = UInt32(iv*st + (iu+1))
            let pa = verts[Int(a)], pb = verts[Int(b)], pd = verts[Int(d)], na = norms[Int(a)]
            let e1x = Double(pb.x - pa.x), e1y = Double(pb.y - pa.y), e1z = Double(pb.z - pa.z)
            let e2x = Double(pd.x - pa.x), e2y = Double(pd.y - pa.y), e2z = Double(pd.z - pa.z)
            let dotN = (e1y*e2z - e1z*e2y)*Double(na.x) + (e1z*e2x - e1x*e2z)*Double(na.y) + (e1x*e2y - e1y*e2x)*Double(na.z)
            if dotN >= 0 { indices.append(contentsOf: [a, b, d, b, c, d]) } else { indices.append(contentsOf: [a, d, b, b, d, c]) }
        }
    }
    let geo = SCNGeometry(sources: [SCNGeometrySource(vertices: verts), SCNGeometrySource(normals: norms), SCNGeometrySource(textureCoordinates: uvs)],
                          elements: [SCNGeometryElement(indices: indices, primitiveType: .triangles)])
    geo.firstMaterial = material
    return geo
}

func makeStyleTorsoMesh(style: ArtStyleID, isFemale: Bool, material: SCNMaterial) -> SCNGeometry {
    let lat = 22, lon = 34
    var verts: [SCNVector3] = [], norms: [SCNVector3] = [], uvs: [CGPoint] = [], indices: [UInt32] = []
    let height: Double = (style == .styleC) ? 0.30 : (style == .styleA ? 0.37 : 0.41)

    func eval(_ u: Double, _ t: Double) -> (Double, Double, Double) {
        let y = (t - 0.5) * height
        var cap = 1.0
        if t < 0.10 { let k = t/0.10; cap = sqrt(max(0.04, 1 - pow(1-k, 2))) }
        else if t > 0.86 { let k = (t-0.86)/0.14; cap = sqrt(max(0.04, 1 - pow(k, 2))) }
        // Tapered human shoulders -> defined waist -> hips (NOT stubby cone!)
        let shW = isFemale ? 0.132 : 0.156
        let waistW = isFemale ? 0.094 : 0.114
        let hipW = isFemale ? 0.124 : 0.122
        let wProfile: Double
        if t > 0.48 { wProfile = slLerp(waistW, shW, slSmooth(0.48, 0.84, t)) }
        else { wProfile = slLerp(hipW, waistW, slSmooth(0.10, 0.48, t)) }
        let dProfile = wProfile * 0.74
        return (sin(u) * wProfile * cap, y, cos(u) * dProfile * cap)
    }

    let eps = 1e-3
    for iv in 0...lat {
        let tf = Double(iv)/Double(lat), t = max(1e-4, min(1-1e-4, tf))
        for iu in 0...lon {
            let uf = Double(iu)/Double(lon), u = uf*Double.pi*2
            let p = eval(u, t); verts.append(slV3(p.0, p.1, p.2)); uvs.append(CGPoint(x: uf, y: 1-tf))
            let pu = eval(u+eps, t), pt = eval(u, min(1-1e-5, t+eps))
            let du = (pu.0-p.0, pu.1-p.1, pu.2-p.2), dt = (pt.0-p.0, pt.1-p.1, pt.2-p.2)
            var nx = du.1*dt.2 - du.2*dt.1, ny = du.2*dt.0 - du.0*dt.2, nz = du.0*dt.1 - du.1*dt.0
            if nx*p.0 + ny*p.1 + nz*p.2 < 0 { nx = -nx; ny = -ny; nz = -nz }
            let len = sqrt(nx*nx + ny*ny + nz*nz)
            if len > 1e-9 { nx /= len; ny /= len; nz /= len } else { nx = 0; ny = t>0.5 ? 1 : -1; nz = 0 }
            norms.append(slV3(nx, ny, nz))
        }
    }
    let st = lon + 1
    for iv in 0..<lat {
        for iu in 0..<lon {
            let a = UInt32(iv*st+iu), b = UInt32((iv+1)*st+iu), c = UInt32((iv+1)*st+(iu+1)), d = UInt32(iv*st+(iu+1))
            let pa = verts[Int(a)], pb = verts[Int(b)], pd = verts[Int(d)], na = norms[Int(a)]
            let e1x = Double(pb.x-pa.x), e1y = Double(pb.y-pa.y), e1z = Double(pb.z-pa.z)
            let e2x = Double(pd.x-pa.x), e2y = Double(pd.y-pa.y), e2z = Double(pd.z-pa.z)
            let dotN = (e1y*e2z-e1z*e2y)*Double(na.x) + (e1z*e2x-e1x*e2z)*Double(na.y) + (e1x*e2y-e1y*e2x)*Double(na.z)
            if dotN >= 0 { indices.append(contentsOf: [a, b, d, b, c, d]) } else { indices.append(contentsOf: [a, d, b, b, d, c]) }
        }
    }
    let geo = SCNGeometry(sources: [SCNGeometrySource(vertices: verts), SCNGeometrySource(normals: norms), SCNGeometrySource(textureCoordinates: uvs)],
                          elements: [SCNGeometryElement(indices: indices, primitiveType: .triangles)])
    geo.firstMaterial = material
    return geo
}

// MARK: - Procedural Textures (Skin, Knit Felt, Cafe/Depot Signage & CoreText HUD)

enum StyleTextures {
    static func drawCentered(ctx: CGContext, attr: NSAttributedString, cx: CGFloat, cy: CGFloat) {
        let line = CTLineCreateWithAttributedString(attr)
        var a: CGFloat = 0, d: CGFloat = 0, l: CGFloat = 0
        let w = CGFloat(CTLineGetTypographicBounds(line, &a, &d, &l))
        ctx.textPosition = CGPoint(x: cx - w * 0.5, y: cy - (a - d) * 0.5)
        CTLineDraw(line, ctx)
    }

    static func makeSkinTex(isFemale: Bool, style: ArtStyleID, size: Int = 512) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        var px = [UInt8](repeating: 255, count: size * size * 4)
        let (bR, bG, bB): (Double, Double, Double) = {
            switch style {
            case .styleA: return isFemale ? (0.82, 0.62, 0.50) : (0.74, 0.54, 0.42)
            case .styleB: return isFemale ? (0.90, 0.72, 0.60) : (0.82, 0.62, 0.48)
            case .styleC: return isFemale ? (0.78, 0.56, 0.44) : (0.70, 0.48, 0.37)
            case .styleD: return isFemale ? (0.80, 0.60, 0.50) : (0.72, 0.52, 0.42)
            }
        }()
        for y in 0..<size {
            let vf = Double(y) / Double(size)
            let ao = (1.0 - 0.14*(1.0 - slSmooth(0.08, 0.28, vf))) * (1.0 - 0.16*slSmooth(0.76, 0.96, vf))
            for x in 0..<size {
                let uf = Double(x) / Double(size)
                let duR = min(abs(uf - 0.095), 1.0 - abs(uf - 0.095))
                let duL = min(abs(uf - 0.905), 1.0 - abs(uf - 0.905))
                let dv = vf - 0.57
                let bl = slClamp01(max(exp(-(duR*duR/0.0024 + dv*dv/0.0040)), exp(-(duL*duL/0.0024 + dv*dv/0.0040)))) * (isFemale ? 0.32 : 0.16)
                let r = slLerp(bR, 0.88, bl) * ao
                let g = slLerp(bG, 0.46, bl) * ao
                let b = slLerp(bB, 0.44, bl) * ao
                let i = (y*size + x)*4
                px[i] = UInt8(slClamp(r*255, 0, 255)); px[i+1] = UInt8(slClamp(g*255, 0, 255)); px[i+2] = UInt8(slClamp(b*255, 0, 255)); px[i+3] = 255
            }
        }
        return CGContext(data: &px, width: size, height: size, bitsPerComponent: 8, bytesPerRow: size*4,
                         space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!.makeImage()!
    }

    static func makeFabricTex(r: Double, g: Double, b: Double, knitRibs: Bool, size: Int = 256) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        var px = [UInt8](repeating: 255, count: size * size * 4)
        for y in 0..<size {
            for x in 0..<size {
                let rib = knitRibs ? (sin(Double(x)*0.95)*0.11 + sin(Double(y)*1.8 + Double(x)*0.4)*0.06) : (sin(Double(x)*1.5)*sin(Double(y)*1.5)*0.045)
                let mod = 1.0 + rib
                let i = (y*size + x)*4
                px[i] = UInt8(slClamp(r*mod*255, 0, 255)); px[i+1] = UInt8(slClamp(g*mod*255, 0, 255)); px[i+2] = UInt8(slClamp(b*mod*255, 0, 255)); px[i+3] = 255
            }
        }
        return CGContext(data: &px, width: size, height: size, bitsPerComponent: 8, bytesPerRow: size*4,
                         space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!.makeImage()!
    }

    static func makeSignTex(title: String, sub: String, bg: (Double, Double, Double), accent: (Double, Double, Double), w: Int = 768, h: Int = 192) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w*4,
                            space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        let W = CGFloat(w), H = CGFloat(h)
        ctx.setFillColor(red: bg.0, green: bg.1, blue: bg.2, alpha: 1)
        ctx.fill(CGRect(x: 0, y: 0, width: W, height: H))
        ctx.setStrokeColor(red: accent.0, green: accent.1, blue: accent.2, alpha: 0.9)
        ctx.setLineWidth(6); ctx.stroke(CGRect(x: 10, y: 10, width: W-20, height: H-20))
        let f1 = CTFontCreateWithName("HelveticaNeue-CondensedBlack" as CFString, 50, nil)
        let f2 = CTFontCreateWithName("HelveticaNeue-Bold" as CFString, 30, nil)
        drawCentered(ctx: ctx, attr: NSAttributedString(string: title, attributes: [.font: f1, .foregroundColor: NSColor(calibratedRed: 0.95, green: 0.97, blue: 1, alpha: 1)]), cx: W*0.5, cy: H*0.64)
        drawCentered(ctx: ctx, attr: NSAttributedString(string: sub, attributes: [.font: f2, .foregroundColor: NSColor(calibratedRed: accent.0, green: accent.1, blue: accent.2, alpha: 1)]), cx: W*0.5, cy: H*0.26)
        return ctx.makeImage()!
    }

    static func compositeHUD(into bgra: inout [UInt8], width: Int, height: Int, style: ArtStyleID, subtitle: String) {
        let cs = CGColorSpaceCreateDeviceRGB()
        let bi = CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue
        bgra.withUnsafeMutableBytes { ptr in
            guard let base = ptr.baseAddress,
                  let ctx = CGContext(data: base, width: width, height: height, bitsPerComponent: 8, bytesPerRow: width*4, space: cs, bitmapInfo: bi)
            else { return }
            let W = CGFloat(width), H = CGFloat(height), sc = W / 1080.0

            // Top Art-Style Comparison Header Card (Crystal clear on phone!)
            let cardW = W * 0.90, cardH = 128 * sc
            let card = CGRect(x: (W - cardW)*0.5, y: H - 210*sc, width: cardW, height: cardH)
            let accent: CGColor = {
                switch style {
                case .styleA: return CGColor(red: 0.98, green: 0.72, blue: 0.34, alpha: 0.92)
                case .styleB: return CGColor(red: 0.32, green: 0.88, blue: 1.00, alpha: 0.92)
                case .styleC: return CGColor(red: 0.95, green: 0.56, blue: 0.36, alpha: 0.92)
                case .styleD: return CGColor(red: 0.84, green: 0.42, blue: 1.00, alpha: 0.92)
                }
            }()
            let p = CGPath(roundedRect: card, cornerWidth: 24*sc, cornerHeight: 24*sc, transform: nil)
            ctx.addPath(p); ctx.setFillColor(CGColor(red: 0.05, green: 0.07, blue: 0.11, alpha: 0.82)); ctx.fillPath()
            ctx.addPath(p); ctx.setStrokeColor(accent); ctx.setLineWidth(3*sc); ctx.strokePath()

            let fT = CTFontCreateWithName("HelveticaNeue-CondensedBlack" as CFString, 42*sc, nil)
            let fS = CTFontCreateWithName("HelveticaNeue-Medium" as CFString, 26*sc, nil)
            let titleCol = NSColor(cgColor: accent) ?? .white
            drawCentered(ctx: ctx, attr: NSAttributedString(string: style.title, attributes: [.font: fT, .foregroundColor: titleCol]), cx: card.midX, cy: card.midY + 22*sc)
            drawCentered(ctx: ctx, attr: NSAttributedString(string: style.subtitle, attributes: [.font: fS, .foregroundColor: NSColor(calibratedRed: 0.94, green: 0.96, blue: 0.98, alpha: 0.95)]), cx: card.midX, cy: card.midY - 26*sc)

            // Dialogue Subtitle in Lower-Third Safe Zone
            if !subtitle.isEmpty {
                let rows = subtitle.split(separator: "\n", omittingEmptySubsequences: false).map(String.init)
                let sFont = CTFontCreateWithName("HelveticaNeue-Bold" as CFString, 40*sc, nil)
                let boxH = CGFloat(rows.count)*56*sc + 36*sc, boxW = W * 0.86
                let box = CGRect(x: (W - boxW)*0.5, y: 290*sc, width: boxW, height: boxH)
                let sp = CGPath(roundedRect: box, cornerWidth: 22*sc, cornerHeight: 22*sc, transform: nil)
                ctx.addPath(sp); ctx.setFillColor(CGColor(red: 0.05, green: 0.07, blue: 0.11, alpha: 0.78)); ctx.fillPath()
                ctx.addPath(sp); ctx.setStrokeColor(CGColor(red: 1, green: 1, blue: 1, alpha: 0.20)); ctx.setLineWidth(2*sc); ctx.strokePath()
                for (ri, rt) in rows.enumerated() {
                    let cy = box.maxY - 46*sc - CGFloat(ri)*56*sc
                    drawCentered(ctx: ctx, attr: NSAttributedString(string: rt, attributes: [.font: sFont, .foregroundColor: NSColor.white]), cx: box.midX, cy: cy)
                }
            }
        }
    }
}
