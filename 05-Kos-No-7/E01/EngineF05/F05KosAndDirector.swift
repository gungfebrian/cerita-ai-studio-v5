import Foundation
import Metal
import SceneKit
import CoreGraphics
import CoreText
import AppKit
import ImageIO
import UniformTypeIdentifiers
import Darwin

// MARK: - Film 05 · Kos No. 7: Aturan Jam Dua (Coraline / Luigi's Mansion Designer-Vinyl 3D Engine!)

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

func makeOvoidHead(rx: Double = 0.162, ry: Double = 0.160, rz: Double = 0.154, mat: SCNMaterial) -> SCNGeometry {
    let lat = 32, lon = 44
    var verts: [SCNVector3] = [], norms: [SCNVector3] = [], uvs: [CGPoint] = [], idx: [UInt32] = []
    func ev(_ u: Double, _ v: Double) -> (Double, Double, Double) {
        let sV = sin(v), cV = cos(v), nx = sV*sin(u), ny = cV, nz = sV*cos(u)
        let cb = exp(-pow((ny+0.22)/0.34, 2.0)), ct = 1.0 - 0.10*smoothstep(-0.46, -0.95, ny)
        return (nx*rx*(1+0.06*cb*(0.45+0.55*abs(nx)))*ct, ny*ry*(1-0.03*smoothstep(-0.46,-0.95,ny)), nz*rz*(1+0.03*cb*max(0,nz))*ct)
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
    g.firstMaterial = mat; return g
}

func makeTorso(topRx: Double, botRx: Double, h: Double, mat: SCNMaterial) -> SCNGeometry {
    let lat = 18, lon = 30
    var verts: [SCNVector3] = [], norms: [SCNVector3] = [], uvs: [CGPoint] = [], idx: [UInt32] = []
    func ev(_ u: Double, _ t: Double) -> (Double, Double, Double) {
        let y = (t - 0.5) * h
        var rp = 1.0
        if t < 0.14 { rp = sqrt(max(0.02, 1.0 - pow(1.0 - t/0.14, 2.0))) }
        else if t > 0.80 { rp = sqrt(max(0.02, 1.0 - pow((t-0.80)/0.20, 2.0))) }
        let rx = lerp(botRx, topRx, smoothstep(0.10, 0.85, t))*rp
        return (sin(u)*rx, y, cos(u)*rx*0.78)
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
    g.firstMaterial = mat; return g
}

final class F05Tex {
    static func drawLine(ctx: CGContext, text: String, fontName: String, fontSize: CGFloat, color: NSColor, cx: CGFloat, cy: CGFloat) {
        let font = CTFontCreateWithName(fontName as CFString, fontSize, nil)
        let line = CTLineCreateWithAttributedString(NSAttributedString(string: text, attributes: [.font: font, .foregroundColor: color]))
        var a: CGFloat = 0, d: CGFloat = 0, l: CGFloat = 0
        let w = CGFloat(CTLineGetTypographicBounds(line, &a, &d, &l))
        ctx.textPosition = CGPoint(x: cx - w*0.5, y: cy - (a - d)*0.5)
        CTLineDraw(line, ctx)
    }

    static func makeNightKosIBL(w: Int = 256, h: Int = 128) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        var px = [UInt8](repeating: 255, count: w*h*4)
        for y in 0..<h {
            let v = Double(y)/Double(h-1)
            // Eerie moonlit emerald-indigo night hallway + warm sodium amber glow!
            let r = v < 0.5 ? lerp(0.08, 0.24, v*2) : lerp(0.18, 0.06, (v-0.5)*2)
            let g = v < 0.5 ? lerp(0.15, 0.30, v*2) : lerp(0.22, 0.09, (v-0.5)*2)
            let b = v < 0.5 ? lerp(0.22, 0.36, v*2) : lerp(0.26, 0.14, (v-0.5)*2)
            for x in 0..<w {
                let u = Double(x)/Double(w)
                let sod = exp(-(pow(min(abs(u-0.25), 1-abs(u-0.25)), 2)/0.02 + pow(v-0.25, 2)/0.015)) * 0.38
                let i = (y*w+x)*4
                px[i] = UInt8(clamp((r + sod*1.05)*255, 0, 255))
                px[i+1] = UInt8(clamp((g + sod*0.74)*255, 0, 255))
                px[i+2] = UInt8(clamp((b + sod*0.28)*255, 0, 255))
                px[i+3] = 255
            }
        }
        return CGContext(data: &px, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w*4, space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!.makeImage()!
    }

    static func makeRuleNoteTex(size: Int = 512) -> CGImage {
        let cs = CGColorSpaceCreateDeviceRGB()
        let ctx = CGContext(data: nil, width: size, height: size, bitsPerComponent: 8, bytesPerRow: size*4, space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        let S = CGFloat(size)
        ctx.setFillColor(red: 0.94, green: 0.91, blue: 0.80, alpha: 1); ctx.fill(CGRect(x: 0, y: 0, width: S, height: S))
        let ink = NSColor(calibratedRed: 0.12, green: 0.12, blue: 0.14, alpha: 1)
        let red = NSColor(calibratedRed: 0.78, green: 0.12, blue: 0.14, alpha: 1)
        drawLine(ctx: ctx, text: "KOS NO. 7", fontName: "HelveticaNeue-CondensedBlack", fontSize: 52, color: ink, cx: S*0.5, cy: S*0.84)
        drawLine(ctx: ctx, text: "ATURAN NO. 1", fontName: "HelveticaNeue-CondensedBlack", fontSize: 48, color: red, cx: S*0.5, cy: S*0.66)
        drawLine(ctx: ctx, text: "LEWAT JAM 02.00", fontName: "Menlo-Bold", fontSize: 34, color: ink, cx: S*0.5, cy: S*0.48)
        drawLine(ctx: ctx, text: "HITUNG ULANG BOTOL", fontName: "HelveticaNeue-Bold", fontSize: 34, color: red, cx: S*0.5, cy: S*0.32)
        drawLine(ctx: ctx, text: "SEBELUM TUTUP KULKAS!", fontName: "HelveticaNeue-Bold", fontSize: 30, color: ink, cx: S*0.5, cy: S*0.18)
        return ctx.makeImage()!
    }
}

final class KosCharacterRig {
    let isBagas: Bool
    let rootNode = SCNNode(); let torsoPivot = SCNNode(); let headPivot = SCNNode()
    let leftSh = SCNNode(); let rightSh = SCNNode()
    private let lEye = SCNNode(); private let rEye = SCNNode()
    private let lBrow = SCNNode(); private let rBrow = SCNNode()
    private let mouthSmile = SCNNode(); private let mouthOpen = SCNNode()

    init(isBagas: Bool) { self.isBagas = isBagas; build() }

    private func build() {
        let skin = SCNMaterial(); skin.lightingModel = .physicallyBased
        skin.diffuse.contents = isBagas ? colorRGB(0.84, 0.67, 0.57) : colorRGB(0.79, 0.63, 0.54); skin.roughness.contents = NSNumber(value: 0.48)
        let hair = SCNMaterial(); hair.lightingModel = .physicallyBased
        hair.diffuse.contents = isBagas ? colorRGB(0.14, 0.13, 0.13) : colorRGB(0.24, 0.23, 0.25); hair.roughness.contents = NSNumber(value: 0.52)
        let cloth = SCNMaterial(); cloth.lightingModel = .physicallyBased
        cloth.diffuse.contents = isBagas ? colorRGB(0.24, 0.42, 0.45) : colorRGB(0.36, 0.22, 0.30) // Dusty teal hoodie vs Plum daster!
        cloth.roughness.contents = NSNumber(value: 0.88)

        torsoPivot.position = v3(0, 0.29, 0); rootNode.addChildNode(torsoPivot)
        // Legs & blue sandal jepit for Bagas / long daster skirt for Bu Dar!
        if isBagas {
            let pant = SCNMaterial(); pant.lightingModel = .physicallyBased; pant.diffuse.contents = colorRGB(0.20, 0.22, 0.28)
            let sandal = SCNMaterial(); sandal.lightingModel = .physicallyBased; sandal.diffuse.contents = colorRGB(0.18, 0.52, 0.82)
            for sx in [-0.056, 0.056] {
                let leg = SCNNode(geometry: SCNCapsule(capRadius: 0.042, height: 0.25)); leg.geometry?.firstMaterial = pant; leg.position = v3(sx, 0.15, 0); rootNode.addChildNode(leg)
                let sh = SCNNode(geometry: SCNBox(width: 0.075, height: 0.022, length: 0.14, chamferRadius: 0.008)); sh.geometry?.firstMaterial = sandal; sh.position = v3(sx, 0.015, 0.025); rootNode.addChildNode(sh)
            }
        } else {
            let skirt = SCNNode(geometry: SCNCone(topRadius: 0.115, bottomRadius: 0.155, height: 0.32)); skirt.geometry?.firstMaterial = cloth; skirt.position = v3(0, 0.16, 0); rootNode.addChildNode(skirt)
        }

        let torso = SCNNode(geometry: makeTorso(topRx: 0.108, botRx: 0.130, h: 0.28, mat: cloth))
        torso.position = v3(0, 0.14, 0); torso.castsShadow = true; torsoPivot.addChildNode(torso)

        if isBagas {
            // Signature mustard-tan sarung draped over left shoulder!
            let sarM = SCNMaterial(); sarM.lightingModel = .physicallyBased; sarM.diffuse.contents = colorRGB(0.76, 0.58, 0.24); sarM.roughness.contents = NSNumber(value: 0.88)
            let sar = SCNNode(geometry: SCNCapsule(capRadius: 0.036, height: 0.24)); sar.geometry?.firstMaterial = sarM
            sar.position = v3(-0.088, 0.18, 0.045); sar.eulerAngles = v3(0.18, 0, -0.22); torsoPivot.addChildNode(sar)
        } else {
            // Bu Dar's stainless thermos held calmly in right hand!
            let thM = SCNMaterial(); thM.lightingModel = .physicallyBased; thM.diffuse.contents = colorRGB(0.76, 0.78, 0.82); thM.metalness.contents = NSNumber(value: 0.85); thM.roughness.contents = NSNumber(value: 0.24)
            let th = SCNNode(geometry: SCNCylinder(radius: 0.034, height: 0.18)); th.geometry?.firstMaterial = thM
            th.position = v3(0.15, 0.12, 0.11); torsoPivot.addChildNode(th)
        }

        let neck = SCNNode(geometry: SCNCylinder(radius: 0.033, height: 0.055)); neck.geometry?.firstMaterial = skin; neck.position = v3(0, 0.285, 0.005); torsoPivot.addChildNode(neck)
        for (isL, sh) in [(true, leftSh), (false, rightSh)] {
            sh.position = v3(isL ? -0.124 : 0.124, 0.23, 0.005); torsoPivot.addChildNode(sh)
            let arm = SCNNode(geometry: SCNCapsule(capRadius: 0.036, height: 0.22)); arm.geometry?.firstMaterial = cloth; arm.position = v3(0, -0.095, 0); sh.addChildNode(arm)
            let hd = SCNNode(geometry: SCNSphere(radius: 0.031)); hd.geometry?.firstMaterial = skin; hd.position = v3(0, -0.21, 0.005); sh.addChildNode(hd)
        }

        headPivot.position = v3(0, 0.450, 0.008); torsoPivot.addChildNode(headPivot)
        let hm = SCNNode(geometry: makeOvoidHead(mat: skin)); hm.castsShadow = true; headPivot.addChildNode(hm)
        for s in [-1.0, 1.0] {
            let ear = SCNNode(geometry: SCNSphere(radius: 0.032)); ear.geometry?.firstMaterial = skin; ear.position = v3(s*0.156, -0.015, -0.008); ear.scale = v3(0.6,1,0.8); headPivot.addChildNode(ear)
        }
        let nose = SCNNode(geometry: SCNSphere(radius: 0.016)); nose.geometry?.firstMaterial = skin; nose.position = v3(0, -0.028, 0.154); nose.scale = v3(1.1,0.84,0.74); headPivot.addChildNode(nose)

        let scM = SCNMaterial(); scM.lightingModel = .physicallyBased; scM.diffuse.contents = colorRGB(0.95, 0.95, 0.93); scM.roughness.contents = NSNumber(value: 0.12); scM.clearCoat.contents = NSNumber(value: 0.9)
        let irM = SCNMaterial(); irM.lightingModel = .physicallyBased; irM.diffuse.contents = colorRGB(0.16, 0.10, 0.08); irM.roughness.contents = NSNumber(value: 0.05); irM.clearCoat.contents = NSNumber(value: 1.0)
        let puM = SCNMaterial(); puM.lightingModel = .constant; puM.diffuse.contents = colorRGB(0.03, 0.02, 0.02)
        let clM = SCNMaterial(); clM.lightingModel = .constant; clM.diffuse.contents = colorRGB(0.96, 0.99, 1.0)
        for (isL, sock) in [(true, lEye), (false, rEye)] {
            sock.position = v3(isL ? -0.056 : 0.056, -0.006, 0.136); sock.eulerAngles = v3(0, isL ? -0.22 : 0.22, 0); headPivot.addChildNode(sock)
            let sc = SCNNode(geometry: SCNSphere(radius: 0.032)); sc.geometry?.firstMaterial = scM; sc.scale = v3(1,1.06,0.6); sock.addChildNode(sc)
            let ir = SCNNode(geometry: SCNSphere(radius: 0.024)); ir.geometry?.firstMaterial = irM; ir.position = v3(0,0,0.008); ir.scale = v3(1,1.04,0.58); sock.addChildNode(ir)
            let pu = SCNNode(geometry: SCNSphere(radius: 0.014)); pu.geometry?.firstMaterial = puM; pu.position = v3(0,0,0.014); pu.scale = v3(1,1.02,0.5); sock.addChildNode(pu)
            let c1 = SCNNode(geometry: SCNSphere(radius: 0.0065)); c1.geometry?.firstMaterial = clM; c1.position = v3(-0.008,0.008,0.022); c1.scale = v3(1,1,0.35); sock.addChildNode(c1)
        }

        // Bagas crooked wire glasses / Bu Dar half-moon reading glasses
        let gM = SCNMaterial(); gM.lightingModel = .physicallyBased; gM.diffuse.contents = colorRGB(0.75, 0.72, 0.65); gM.metalness.contents = NSNumber(value: 0.85)
        for sx in [-0.056, 0.056] {
            let rim = SCNNode(geometry: SCNTorus(ringRadius: 0.042, pipeRadius: 0.0032)); rim.geometry?.firstMaterial = gM
            rim.position = v3(sx, isBagas ? -0.004 : -0.014, 0.164); rim.eulerAngles = v3(Double.pi*0.5, 0, isBagas ? 0.06 : 0); headPivot.addChildNode(rim)
        }

        for (isL, br) in [(true, lBrow), (false, rBrow)] {
            br.position = v3(isL ? -0.056 : 0.056, 0.046, 0.146)
            let bm = SCNNode(geometry: SCNCapsule(capRadius: 0.0068, height: 0.050)); bm.geometry?.firstMaterial = hair; bm.eulerAngles = v3(0,0,Double.pi*0.5); bm.scale = v3(1,1,0.48)
            br.addChildNode(bm); headPivot.addChildNode(br)
        }

        let mlM = SCNMaterial(); mlM.lightingModel = .physicallyBased; mlM.diffuse.contents = colorRGB(0.48, 0.26, 0.24)
        let miM = SCNMaterial(); miM.lightingModel = .physicallyBased; miM.diffuse.contents = colorRGB(0.40, 0.14, 0.16)
        mouthSmile.position = v3(0, -0.072, 0.142)
        let sm = SCNNode(geometry: SCNCapsule(capRadius: 0.0036, height: 0.040)); sm.geometry?.firstMaterial = mlM; sm.eulerAngles = v3(0,0,Double.pi*0.5); sm.scale = v3(1,1,0.45); mouthSmile.addChildNode(sm); headPivot.addChildNode(mouthSmile)
        mouthOpen.position = v3(0, -0.074, 0.139)
        let mo = SCNNode(geometry: SCNSphere(radius: 0.018)); mo.geometry?.firstMaterial = miM; mo.scale = v3(1.1,0.72,0.36); mouthOpen.addChildNode(mo); mouthOpen.isHidden = true; headPivot.addChildNode(mouthOpen)

        let cap = SCNNode(geometry: SCNSphere(radius: 0.170)); cap.geometry?.firstMaterial = hair; cap.position = v3(0, 0.036, -0.024); cap.scale = v3(1.03,0.98,1.02); headPivot.addChildNode(cap)
        if !isBagas {
            // Bu Dar neat bun + pearl hairpin!
            let bun = SCNNode(geometry: SCNSphere(radius: 0.068)); bun.geometry?.firstMaterial = hair; bun.position = v3(0, 0.02, -0.175); headPivot.addChildNode(bun)
            let prM = SCNMaterial(); prM.lightingModel = .physicallyBased; prM.diffuse.contents = colorRGB(0.95, 0.94, 0.90); prM.clearCoat.contents = NSNumber(value: 1.0)
            let pr = SCNNode(geometry: SCNSphere(radius: 0.014)); pr.geometry?.firstMaterial = prM; pr.position = v3(0.055, 0.04, -0.165); headPivot.addChildNode(pr)
        }
    }

    func apply(pos: SCNVector3, yaw: Double, headYaw: Double = 0, headPitch: Double = 0, lArm: Double = 14, rArm: Double = 14,
               terrified: Bool = false, sereneEerie: Bool = false, mouth: Double = 0, blink: Double = 0) {
        rootNode.position = pos; rootNode.eulerAngles = v3(0, Double(deg2rad(yaw)), 0)
        headPivot.eulerAngles = v3(Double(deg2rad(headPitch)), Double(deg2rad(headYaw)), 0)
        leftSh.eulerAngles = v3(Double(deg2rad(-lArm)), 0, Double(deg2rad(-14)))
        rightSh.eulerAngles = v3(Double(deg2rad(-rArm)), 0, Double(deg2rad(14)))
        let ey = (terrified ? 1.18 : 1.0) * (1.0 - clamp01(blink)*0.88)
        lEye.scale = v3(1, ey, 1); rEye.scale = v3(1, ey, 1)
        lBrow.eulerAngles = v3(0, -0.18, terrified ? 0.24 : (sereneEerie ? -0.04 : 0.0))
        rBrow.eulerAngles = v3(0,  0.18, terrified ? -0.24 : (sereneEerie ? 0.04 : 0.0))
        mouthSmile.scale = v3(sereneEerie ? 1.18 : (terrified ? 0.55 : 0.85), 1, 1)
        mouthOpen.isHidden = mouth <= 0.06
        if mouth > 0.06 { mouthOpen.scale = v3(0.55+mouth*0.6, 0.25+mouth*0.95, 0.7) }
    }
}

struct F05Beats: Decodable {
    let b01_start: Double; let b01_end: Double; let b02_start: Double; let b02_end: Double
    let b03_start: Double; let galon_t: Double; let b03_end: Double; let b04_start: Double; let b04_end: Double
    let b05_start: Double; let b05_end: Double; let b06_start: Double; let b06_end: Double
}
struct F05Line: Decodable { let id: String; let speaker: String; let start: Double; let end: Double; let sub: String }
struct F05Timeline: Decodable {
    let fps: Int; let total_duration: Double; let total_frames: Int; let beats: F05Beats; let lines: [F05Line]
    static func load(_ p: String) -> F05Timeline { try! JSONDecoder().decode(F05Timeline.self, from: Data(contentsOf: URL(fileURLWithPath: p))) }
    func activeLine(at t: Double) -> F05Line? { lines.first { t >= $0.start - 0.03 && t <= $0.end + 0.08 } }
}
struct F05Lip { var bagas: Double = 0; var budar: Double = 0 }
struct F05LipSync {
    let samples: [F05Lip]
    static func load(_ p: String) -> F05LipSync {
        guard let raw = try? String(contentsOfFile: p, encoding: .utf8) else { return F05LipSync(samples: []) }
        var out: [F05Lip] = []
        for (i, l) in raw.split(separator: "\n").enumerated() where i > 0 {
            let c = l.split(separator: ",")
            if c.count >= 4 { out.append(F05Lip(bagas: Double(c[2]) ?? 0, budar: Double(c[3]) ?? 0)) }
        }
        return F05LipSync(samples: out)
    }
    func sample(_ f: Int) -> F05Lip { samples.isEmpty ? F05Lip() : samples[max(0, min(samples.count-1, f))] }
}
func savePNGF05(_ bytes: UnsafePointer<UInt8>, width: Int, height: Int, path: String) {
    let cs = CGColorSpaceCreateDeviceRGB(), bi = CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue
    guard let ctx = CGContext(data: UnsafeMutableRawPointer(mutating: bytes), width: width, height: height, bitsPerComponent: 8, bytesPerRow: width*4, space: cs, bitmapInfo: bi),
          let img = ctx.makeImage(), let dst = CGImageDestinationCreateWithURL(URL(fileURLWithPath: path) as CFURL, UTType.png.identifier as CFString, 1, nil) else { return }
    CGImageDestinationAddImage(dst, img, nil); CGImageDestinationFinalize(dst)
}

@main
struct KosNo7App {
    static func main() {
        let args = CommandLine.arguments
        var epRoot = "", mode = "stream", outDir = ""; var width = 720
        var i = 1
        while i < args.count {
            switch args[i] {
            case "--ep-root": if i+1 < args.count { epRoot = args[i+1]; i += 1 }
            case "--mode":    if i+1 < args.count { mode = args[i+1]; i += 1 }
            case "--width":   if i+1 < args.count { width = Int(args[i+1]) ?? 720; i += 1 }
            case "--out-dir": if i+1 < args.count { outDir = args[i+1]; i += 1 }
            default: break
            }; i += 1
        }
        let W = max(180, min(1080, (width/18)*18)), H = W*16/9
        let tl = F05Timeline.load("\(epRoot)/Audio/timeline_f05_e01.json")
        let ls = F05LipSync.load("\(epRoot)/Audio/F05_E01_lipsync_30fps.csv")
        guard let dev = MTLCreateSystemDefaultDevice(), let q = dev.makeCommandQueue() else { exit(3) }

        let scene = SCNScene()
        scene.lightingEnvironment.contents = F05Tex.makeNightKosIBL()
        scene.lightingEnvironment.intensity = 0.72
        scene.background.contents = colorRGB(0.06, 0.11, 0.15)

        // Lights: Sodium-amber hallway key + moonlit emerald-indigo fill + cold cyan fridge spill!
        let keyN = SCNNode(); let k = SCNLight(); k.type = .directional; k.intensity = 520; k.color = colorRGB(0.95, 0.72, 0.42)
        k.castsShadow = true; k.shadowMode = .deferred; k.shadowMapSize = CGSize(width: 2048, height: 2048); k.shadowRadius = 5; k.shadowBias = 0.028; k.shadowColor = colorRGB(0.04, 0.10, 0.14, 0.76)
        keyN.light = k; keyN.eulerAngles = v3(-0.62, 0.48, 0); scene.rootNode.addChildNode(keyN)

        let fillN = SCNNode(); let fl = SCNLight(); fl.type = .ambient; fl.intensity = 110; fl.color = colorRGB(0.18, 0.38, 0.46); fillN.light = fl; scene.rootNode.addChildNode(fillN)
        let fridgeL = SCNNode(); let frL = SCNLight(); frL.type = .omni; frL.intensity = 140; frL.color = colorRGB(0.70, 0.92, 1.0); frL.attenuationStartDistance = 0.1; frL.attenuationEndDistance = 1.6; fridgeL.light = frL; fridgeL.position = v3(-0.42, 0.85, 0.25); scene.rootNode.addChildNode(fridgeL)

        // Kos No. 7 Hallway Set: ceramic tiles, dim walls, frosted fridge with laminated rule note, blue dispenser galon, row of shoes + tiny upside-down red sandal, hidden pale-jade glowing eyes!
        let tileM = SCNMaterial(); tileM.lightingModel = .physicallyBased; tileM.diffuse.contents = colorRGB(0.24, 0.28, 0.30); tileM.roughness.contents = NSNumber(value: 0.42)
        let wallM = SCNMaterial(); wallM.lightingModel = .physicallyBased; wallM.diffuse.contents = colorRGB(0.16, 0.24, 0.26); wallM.roughness.contents = NSNumber(value: 0.90)
        let flr = SCNNode(geometry: SCNBox(width: 6, height: 0.1, length: 8, chamferRadius: 0)); flr.geometry?.firstMaterial = tileM; flr.position = v3(0, -0.05, 0); scene.rootNode.addChildNode(flr)
        let bw = SCNNode(geometry: SCNBox(width: 6, height: 3, length: 0.12, chamferRadius: 0)); bw.geometry?.firstMaterial = wallM; bw.position = v3(0, 1.4, -1.25); scene.rootNode.addChildNode(bw)

        // Shared Hallway Fridge + Opening Door + Laminated Rule Note!
        let frM = SCNMaterial(); frM.lightingModel = .physicallyBased; frM.diffuse.contents = colorRGB(0.84, 0.87, 0.89); frM.roughness.contents = NSNumber(value: 0.28)
        let fridge = SCNNode(geometry: SCNBox(width: 0.62, height: 1.48, length: 0.54, chamferRadius: 0.03)); fridge.geometry?.firstMaterial = frM; fridge.position = v3(-0.62, 0.74, -0.20); scene.rootNode.addChildNode(fridge)
        let noteM = SCNMaterial(); noteM.lightingModel = .constant; noteM.diffuse.contents = F05Tex.makeRuleNoteTex()
        let note = SCNNode(geometry: SCNBox(width: 0.24, height: 0.30, length: 0.008, chamferRadius: 0.002)); note.geometry?.firstMaterial = noteM
        note.position = v3(-0.60, 0.96, 0.08); scene.rootNode.addChildNode(note)

        // Blue Dispenser Galon in deeper right corner + HIDDEN PALE-JADE EYES behind it!
        let dispM = SCNMaterial(); dispM.lightingModel = .physicallyBased; dispM.diffuse.contents = colorRGB(0.82, 0.84, 0.86)
        let galM = SCNMaterial(); galM.lightingModel = .physicallyBased; galM.diffuse.contents = colorRGB(0.24, 0.56, 0.84, 0.78); galM.roughness.contents = NSNumber(value: 0.12); galM.clearCoat.contents = NSNumber(value: 1.0)
        let disp = SCNNode(geometry: SCNBox(width: 0.32, height: 0.78, length: 0.32, chamferRadius: 0.02)); disp.geometry?.firstMaterial = dispM; disp.position = v3(0.68, 0.39, -0.78); scene.rootNode.addChildNode(disp)
        let galon = SCNNode(geometry: SCNCylinder(radius: 0.13, height: 0.38)); galon.geometry?.firstMaterial = galM; galon.position = v3(0.68, 0.96, -0.78); scene.rootNode.addChildNode(galon)

        let jadeM = SCNMaterial(); jadeM.lightingModel = .constant; jadeM.diffuse.contents = colorRGB(0.49, 0.92, 0.78)
        let ghostEyes = SCNNode(); ghostEyes.position = v3(0.46, 0.92, -1.04)
        for ex in [-0.032, 0.032] {
            let e = SCNNode(geometry: SCNSphere(radius: 0.015)); e.geometry?.firstMaterial = jadeM; e.position = v3(ex, 0, 0); ghostEyes.addChildNode(e)
        }
        scene.rootNode.addChildNode(ghostEyes)

        // Row of shoes outside Room 7 + 1 tiny upside-down RED sandal facing the wall (Re-Hook Clue!)
        let shoeM = SCNMaterial(); shoeM.lightingModel = .physicallyBased; shoeM.diffuse.contents = colorRGB(0.22, 0.24, 0.28)
        for si in 0..<3 {
            let pair = SCNNode(geometry: SCNBox(width: 0.16, height: 0.05, length: 0.18, chamferRadius: 0.01)); pair.geometry?.firstMaterial = shoeM
            pair.position = v3(-0.32 + Double(si)*0.24, 0.028, -0.92); scene.rootNode.addChildNode(pair)
        }
        let redSandM = SCNMaterial(); redSandM.lightingModel = .physicallyBased; redSandM.diffuse.contents = colorRGB(0.84, 0.16, 0.18)
        let redSandal = SCNNode(geometry: SCNBox(width: 0.068, height: 0.024, length: 0.12, chamferRadius: 0.008)); redSandal.geometry?.firstMaterial = redSandM
        redSandal.position = v3(0.38, 0.018, -0.96); redSandal.eulerAngles = v3(0.15, 0.25, Double.pi); scene.rootNode.addChildNode(redSandal)

        let bagas = KosCharacterRig(isBagas: true); let budar = KosCharacterRig(isBagas: false)
        scene.rootNode.addChildNode(bagas.rootNode); scene.rootNode.addChildNode(budar.rootNode)
        let camNode = SCNNode(); camNode.camera = SCNCamera(); scene.rootNode.addChildNode(camNode)
        let renderer = SCNRenderer(device: dev, options: nil); renderer.scene = scene; renderer.pointOfView = camNode; renderer.autoenablesDefaultLighting = false; renderer.isJitteringEnabled = false

        let cD = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: W, height: H, mipmapped: false); cD.usage = [.renderTarget, .shaderRead]; cD.storageMode = .shared
        let cTex = dev.makeTexture(descriptor: cD)!
        let dD = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .depth32Float, width: W, height: H, mipmapped: false); dD.usage = [.renderTarget]; dD.storageMode = .private
        let dTex = dev.makeTexture(descriptor: dD)!
        var bgra = [UInt8](repeating: 0, count: W*H*4)
        let reg = MTLRegionMake2D(0,0,W,H), vp = CGRect(x: 0, y: 0, width: W, height: H)

        func renderFrame(_ f: Int) {
            autoreleasepool {
                let t = Double(f)/Double(tl.fps), b = tl.beats, lip = ls.sample(f)
                var camPos = v3(0, 0.92, 2.0), camTgt = v3(0, 0.72, -0.2), fMM = 42.0, endCard = 0.0
                // Hallway sodium lamp subtle flicker during Beat 3 escalation!
                let flick = (t >= b.b03_start && t < b.b04_start && sin(t*42) > 0.78) ? 0.35 : 1.0
                k.intensity = CGFloat(520.0 * flick)
                frL.intensity = (t >= b.b02_start && t < b.b04_start) ? 18 : 6

                if t < b.b01_end {
                    // B01 HOOK: ECU laminated rule note on fridge + subtle pull-back showing blinking pale-jade dots!
                    let u = smoothstep(0, b.b01_end, t)
                    bagas.apply(pos: v3(-3,0,0), yaw: 0); budar.apply(pos: v3(3,0,0), yaw: 0)
                    ghostEyes.opacity = (t > 2.2 && t < 3.4) ? 0.55 : 0.18
                    camPos = lerpV3(v3(-0.60, 0.96, 0.86), v3(-0.18, 0.94, 1.48), u); camTgt = lerpV3(v3(-0.60, 0.96, 0.08), v3(-0.22, 0.90, -0.35), u); fMM = 42
                } else if t < b.b02_end {
                    // B02 DEADPAN COMEDY: Bagas by glowing cyan fridge muttering about Rp 4.000 balance!
                    ghostEyes.opacity = 0.12
                    bagas.apply(pos: v3(-0.08, 0, -0.05), yaw: -24, headYaw: 16, rArm: 48, mouth: lip.bagas)
                    budar.apply(pos: v3(3, 0, 0), yaw: 0)
                    camPos = v3(0.10, 0.92, 1.82); camTgt = v3(-0.18, 0.72, -0.15); fMM = 38
                } else if t < b.b03_end {
                    // B03 ESCALATION: Counting 1..2..3 -> Galon bubbles by itself behind him!
                    let turned = t >= b.galon_t
                    ghostEyes.opacity = turned ? 0.35 : 0.12
                    bagas.apply(pos: v3(-0.08, 0, -0.05), yaw: turned ? 42 : -24, headYaw: turned ? 24 : 0, rArm: 56, terrified: turned, mouth: lip.bagas)
                    budar.apply(pos: v3(3, 0, 0), yaw: 0)
                    galon.position = v3(0.68, 0.96 + (turned ? sin(t*28)*0.008 : 0), -0.78)
                    camPos = turned ? v3(0.18, 0.92, 1.56) : v3(0.12, 0.92, 1.62); camTgt = turned ? v3(0.32, 0.82, -0.45) : v3(-0.14, 0.74, -0.15); fMM = 44
                } else if t < b.b04_end {
                    // B04 CHILL TWIST: Bu Dar steps calmly into amber rim behind Bagas!
                    let u = smoothstep(b.b04_start, b.b04_end, t)
                    ghostEyes.opacity = 0.25
                    bagas.apply(pos: v3(-0.28, 0, 0.12), yaw: 62, terrified: true)
                    budar.apply(pos: lerpV3(v3(0.56, 0, -0.48), v3(0.34, 0, -0.22), smoothstep(0, 0.35, u)), yaw: -42, sereneEerie: true, mouth: lip.budar)
                    camPos = lerpV3(v3(0.06, 0.96, 1.68), v3(0.14, 0.94, 1.38), u); camTgt = v3(0.16, 0.78, -0.18); fMM = 48
                } else if t < b.b05_end {
                    // B05 PEREDAAN: Frozen terrified deadpan Bagas ("Oke, tidur. Besok pindah.")
                    let u = smoothstep(b.b05_start, b.b05_end, t)
                    ghostEyes.opacity = 0.20
                    bagas.apply(pos: v3(-0.26, 0, 0.14), yaw: 18, terrified: true, mouth: lip.bagas)
                    budar.apply(pos: v3(0.34, 0, -0.22), yaw: -42, sereneEerie: true)
                    camPos = lerpV3(v3(-0.20, 0.92, 1.24), v3(-0.22, 0.90, 1.02), u); camTgt = v3(-0.26, 0.76, 0.14); fMM = 56
                } else {
                    // B06 RISING RE-HOOK: Slow creepy push-in -> Upside-down red sandal + glowing pale-jade eyes behind galon!
                    let u = smoothstep(b.b06_start, b.b06_end, t)
                    bagas.apply(pos: v3(-3,0,0), yaw: 0); budar.apply(pos: v3(3,0,0), yaw: 0)
                    ghostEyes.opacity = CGFloat(lerp(0.25, 1.0, smoothstep(0.25, 0.75, u)))
                    camPos = lerpV3(v3(0.18, 0.56, 0.45), v3(0.34, 0.78, -0.10), u)
                    camTgt = lerpV3(v3(0.22, 0.18, -0.94), v3(0.46, 0.88, -1.04), smoothstep(0.25, 0.85, u))
                    fMM = 50
                    endCard = smoothstep(b.b06_start + 1.1, b.b06_start + 1.6, t)
                }

                camNode.position = camPos; camNode.look(at: camTgt)
                if let c = camNode.camera {
                    c.zNear = 0.04; c.zFar = 35; c.focalLength = CGFloat(fMM); c.sensorHeight = 36
                    c.wantsHDR = true; c.wantsExposureAdaptation = false; c.exposureOffset = -0.12; c.whitePoint = 1.35
                    c.screenSpaceAmbientOcclusionIntensity = 1.50; c.screenSpaceAmbientOcclusionRadius = 0.12; c.screenSpaceAmbientOcclusionBias = 0.014
                    c.wantsDepthOfField = true; c.focusDistance = CGFloat(max(0.15, distV3(camPos, camTgt))); c.fStop = 2.4
                    c.vignettingIntensity = 0.36; c.saturation = 0.88; c.contrast = 0.14
                }

                SCNTransaction.begin(); SCNTransaction.animationDuration = 0; SCNTransaction.disableActions = true; SCNTransaction.commit(); SCNTransaction.flush()
                renderer.update(atTime: t)
                let rpd = MTLRenderPassDescriptor()
                rpd.colorAttachments[0].texture = cTex; rpd.colorAttachments[0].loadAction = .clear; rpd.colorAttachments[0].storeAction = .store
                rpd.colorAttachments[0].clearColor = MTLClearColor(red: 0.05, green: 0.10, blue: 0.14, alpha: 1)
                rpd.depthAttachment.texture = dTex; rpd.depthAttachment.loadAction = .clear; rpd.depthAttachment.storeAction = .dontCare; rpd.depthAttachment.clearDepth = 1
                guard let cb = q.makeCommandBuffer() else { return }
                renderer.render(withViewport: vp, commandBuffer: cb, passDescriptor: rpd); cb.commit(); cb.waitUntilCompleted()
                bgra.withUnsafeMutableBytes { if let base = $0.baseAddress { cTex.getBytes(base, bytesPerRow: W*4, from: reg, mipmapLevel: 0) } }

                // Clean Safe-Zone Captions + Episode Tag + Re-Hook Aturan No. 2 Card
                let cs = CGColorSpaceCreateDeviceRGB(), bi = CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue
                bgra.withUnsafeMutableBytes { raw in
                    guard let base = raw.baseAddress, let ctx = CGContext(data: base, width: W, height: H, bitsPerComponent: 8, bytesPerRow: W*4, space: cs, bitmapInfo: bi) else { return }
                    let fw = CGFloat(W), fh = CGFloat(H)
                    let tag = CGRect(x: fw*0.065, y: fh*0.895, width: fw*0.44, height: fh*0.036)
                    let tp = CGPath(roundedRect: tag, cornerWidth: tag.height*0.5, cornerHeight: tag.height*0.5, transform: nil)
                    ctx.setFillColor(red: 0.05, green: 0.10, blue: 0.13, alpha: 0.75); ctx.addPath(tp); ctx.fillPath()
                    F05Tex.drawLine(ctx: ctx, text: "EP 01 · KOS NO. 7", fontName: "HelveticaNeue-Bold", fontSize: fw*0.028, color: NSColor(calibratedRed: 0.72, green: 0.96, blue: 0.86, alpha: 0.95), cx: tag.midX, cy: tag.midY)

                    if let ln = tl.activeLine(at: t), endCard < 0.05 {
                        let al = smoothstep(ln.start-0.03, ln.start+0.08, t) * (1 - smoothstep(ln.end-0.03, ln.end+0.08, t))
                        let lines = ln.sub.components(separatedBy: "\n")
                        let fs = fw*0.0385, lh = fs*1.34, bh = CGFloat(lines.count)*lh + fh*0.022
                        let box = CGRect(x: fw*0.065, y: fh*0.265 - bh*0.5, width: fw*0.84, height: bh)
                        let bp = CGPath(roundedRect: box, cornerWidth: 16, cornerHeight: 16, transform: nil)
                        ctx.setFillColor(red: 0.04, green: 0.09, blue: 0.12, alpha: CGFloat(0.76*al)); ctx.addPath(bp); ctx.fillPath()
                        for (idx, l) in lines.enumerated() {
                            F05Tex.drawLine(ctx: ctx, text: l, fontName: "HelveticaNeue-Medium", fontSize: fs, color: NSColor(calibratedRed: 0.95, green: 0.98, blue: 0.96, alpha: CGFloat(al)), cx: box.midX, cy: box.maxY - fh*0.014 - CGFloat(idx)*lh - lh*0.5)
                        }
                    }

                    if endCard > 0.01 {
                        let a = CGFloat(clamp01(endCard))
                        let band = CGRect(x: fw*0.065, y: fh*0.18, width: fw*0.84, height: fh*0.105)
                        let ep = CGPath(roundedRect: band, cornerWidth: 18, cornerHeight: 18, transform: nil)
                        ctx.setFillColor(red: 0.04, green: 0.09, blue: 0.12, alpha: 0.88*a); ctx.addPath(ep); ctx.fillPath()
                        ctx.setStrokeColor(red: 0.49, green: 0.92, blue: 0.78, alpha: 0.85*a); ctx.setLineWidth(2.2); ctx.addPath(ep); ctx.strokePath()
                        F05Tex.drawLine(ctx: ctx, text: "ATURAN NO. 2: Jangan hitung sandal di luar kamar.", fontName: "HelveticaNeue-Bold", fontSize: fw*0.031, color: NSColor(calibratedRed: 0.95, green: 0.98, blue: 0.96, alpha: a), cx: band.midX, cy: band.midY + fh*0.018)
                        F05Tex.drawLine(ctx: ctx, text: "LANJUT EP 02 · KOS NO. 7  →", fontName: "HelveticaNeue-CondensedBlack", fontSize: fw*0.034, color: NSColor(calibratedRed: 0.49, green: 0.92, blue: 0.78, alpha: a), cx: band.midX, cy: band.midY - fh*0.018)
                    }
                }
            }
        }

        let t0 = CFAbsoluteTimeGetCurrent()
        if mode == "keyframes" {
            let b = tl.beats
            let kfs: [(String, Double)] = [
                ("01_RuleNote", 0.5), ("02_DarkHall", 3.2), ("03_BagasFridge", b.b02_start+1.8),
                ("04_Count", b.b03_start+0.8), ("05_GalonTurn", b.galon_t+0.6),
                ("06_BuDarReveal", b.b04_start+1.2), ("07_BuDarFour", b.b04_end-0.8), ("08_Peredaan", b.b05_end-0.6),
                ("09_RedSandal", b.b06_start+0.8), ("10_JadeEyes", b.b06_end-0.4)
            ]
            try? FileManager.default.createDirectory(atPath: outDir, withIntermediateDirectories: true)
            for (nm, kt) in kfs { renderFrame(max(0, min(tl.total_frames-1, Int((kt*Double(tl.fps)).rounded())))); bgra.withUnsafeBufferPointer { savePNGF05($0.baseAddress!, width: W, height: H, path: "\(outDir)/KF_\(nm).png") } }
            return
        }
        for f in 0..<tl.total_frames {
            renderFrame(f)
            if bgra.withUnsafeBytes({ fwrite($0.baseAddress!, 1, $0.count, stdout) }) != bgra.count { exit(6) }
        }
        fflush(stdout)
        fputs(String(format: "STREAM_DONE frames=%d elapsed=%.2fs\n", tl.total_frames, CFAbsoluteTimeGetCurrent()-t0), stderr)
    }
}
