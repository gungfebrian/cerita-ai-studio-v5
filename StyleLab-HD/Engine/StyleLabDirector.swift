import Foundation
import SceneKit
import Metal
import AppKit
import ImageIO
import UniformTypeIdentifiers

// MARK: - Multi-Style Articulated 3D Character Rig (Distinct Proportions + Custom Metal Shaders + Ink Outlines!)

final class StyleCharacterRig {
    let style: ArtStyleID
    let isFemale: Bool
    let rootNode = SCNNode()
    let pelvisNode = SCNNode()
    let torsoPivot = SCNNode()
    let headPivot = SCNNode()
    let leftShoulder = SCNNode(), leftElbow = SCNNode(), leftHandSocket = SCNNode()
    let rightShoulder = SCNNode(), rightElbow = SCNNode(), rightHandSocket = SCNNode()
    private let leftEyeSocket = SCNNode(), rightEyeSocket = SCNNode()
    private let leftEyePivot = SCNNode(), rightEyePivot = SCNNode()
    private let leftBrow = SCNNode(), rightBrow = SCNNode()
    private let mouthSmile = SCNNode(), mouthOpen = SCNNode()
    private let ponytailPivot = SCNNode()

    init(style: ArtStyleID, isFemale: Bool) {
        self.style = style
        self.isFemale = isFemale
        build()
    }

    /// Adds crisp inverted-hull dark ink outline shell ONLY for Style B (Spider-Verse Cel-Toon)!
    private func addInkOutline(to parent: SCNNode, geo: SCNGeometry, thickness: Double = 1.055) {
        guard style == .styleB else { return }
        let outGeo = geo.copy() as! SCNGeometry
        let ink = SCNMaterial()
        ink.lightingModel = .constant
        ink.diffuse.contents = slRGB(0.06, 0.05, 0.10)
        ink.cullMode = .front
        outGeo.firstMaterial = ink
        let outNode = SCNNode(geometry: outGeo)
        outNode.scale = slV3(thickness, thickness, thickness)
        parent.addChildNode(outNode)
    }

    private func makeSkinMat(texturedHead: Bool) -> SCNMaterial {
        let m = SCNMaterial()
        m.lightingModel = .physicallyBased
        if texturedHead { m.diffuse.contents = StyleTextures.makeSkinTex(isFemale: isFemale, style: style) }
        else { m.diffuse.contents = isFemale ? slRGB(0.80, 0.59, 0.47) : slRGB(0.72, 0.51, 0.40) }
        m.metalness.contents = NSNumber(value: 0.0)
        switch style {
        case .styleA:
            m.roughness.contents = NSNumber(value: 0.56)
            m.shaderModifiers = [.lightingModel: StyleMetalShaders.pixarSkinLighting]
        case .styleB:
            m.roughness.contents = NSNumber(value: 0.90)
            m.shaderModifiers = [.lightingModel: StyleMetalShaders.celToonLighting]
        case .styleC:
            m.roughness.contents = NSNumber(value: 0.86)
            m.shaderModifiers = [.surface: StyleMetalShaders.feltClaySurface]
        case .styleD:
            m.roughness.contents = NSNumber(value: 0.48)
            m.shaderModifiers = [.lightingModel: StyleMetalShaders.editorialNeonLighting]
        }
        return m
    }

    private func makeClothMat(r: Double, g: Double, b: Double) -> SCNMaterial {
        let m = SCNMaterial()
        m.lightingModel = .physicallyBased
        m.diffuse.contents = StyleTextures.makeFabricTex(r: r, g: g, b: b, knitRibs: style == .styleC)
        m.roughness.contents = NSNumber(value: style == .styleD ? 0.58 : 0.88)
        m.metalness.contents = NSNumber(value: 0.0)
        switch style {
        case .styleA: m.shaderModifiers = [.surface: StyleMetalShaders.pixarFabricSurface]
        case .styleB: m.shaderModifiers = [.lightingModel: StyleMetalShaders.celToonLighting]
        case .styleC: m.shaderModifiers = [.surface: StyleMetalShaders.feltClaySurface]
        case .styleD: m.shaderModifiers = [.lightingModel: StyleMetalShaders.editorialNeonLighting]
        }
        return m
    }

    private func makeHairMat() -> SCNMaterial {
        let m = SCNMaterial()
        m.lightingModel = .physicallyBased
        m.diffuse.contents = {
            switch style {
            case .styleA: return isFemale ? slRGB(0.16, 0.11, 0.09) : slRGB(0.14, 0.10, 0.08)
            case .styleB: return isFemale ? slRGB(0.12, 0.14, 0.24) : slRGB(0.14, 0.12, 0.20)
            case .styleC: return isFemale ? slRGB(0.20, 0.14, 0.11) : slRGB(0.18, 0.12, 0.09)
            case .styleD: return isFemale ? slRGB(0.11, 0.12, 0.18) : slRGB(0.12, 0.10, 0.15)
            }
        }()
        m.roughness.contents = NSNumber(value: style == .styleA ? 0.44 : 0.82)
        m.metalness.contents = NSNumber(value: 0.0)
        switch style {
        case .styleA: m.shaderModifiers = [.surface: StyleMetalShaders.pixarFabricSurface]
        case .styleB: m.shaderModifiers = [.lightingModel: StyleMetalShaders.celToonLighting]
        case .styleC: m.shaderModifiers = [.surface: StyleMetalShaders.feltClaySurface]
        case .styleD: m.shaderModifiers = [.lightingModel: StyleMetalShaders.editorialNeonLighting]
        }
        return m
    }

    private func build() {
        let skin = makeSkinMat(texturedHead: false)
        let headSkin = makeSkinMat(texturedHead: true)
        let hair = makeHairMat()

        // Distinct style-curated wardrobe palettes!
        let shirt: SCNMaterial = {
            switch style {
            case .styleA: return isFemale ? makeClothMat(r: 0.24, g: 0.44, b: 0.66) : makeClothMat(r: 0.74, g: 0.36, b: 0.24)
            case .styleB: return isFemale ? makeClothMat(r: 0.18, g: 0.56, b: 0.78) : makeClothMat(r: 0.86, g: 0.34, b: 0.26)
            case .styleC: return isFemale ? makeClothMat(r: 0.32, g: 0.46, b: 0.54) : makeClothMat(r: 0.72, g: 0.42, b: 0.24)
            case .styleD: return isFemale ? makeClothMat(r: 0.18, g: 0.34, b: 0.52) : makeClothMat(r: 0.78, g: 0.32, b: 0.28)
            }
        }()
        let pants = isFemale ? makeClothMat(r: 0.18, g: 0.22, b: 0.28) : makeClothMat(r: 0.30, g: 0.28, b: 0.24)

        let legH = (style == .styleC) ? 0.30 : (style == .styleA ? 0.40 : 0.46)
        let torsoH = (style == .styleC) ? 0.30 : (style == .styleA ? 0.37 : 0.41)

        pelvisNode.position = slV3(0, legH, 0)
        rootNode.addChildNode(pelvisNode)

        for sx in [-0.064, 0.064] {
            let leg = SCNNode(geometry: SCNCapsule(capRadius: 0.044, height: CGFloat(legH)))
            leg.geometry?.firstMaterial = pants; leg.position = slV3(sx, -legH * 0.5, 0); leg.castsShadow = true
            pelvisNode.addChildNode(leg)
        }

        torsoPivot.position = slV3(0, 0.01, 0)
        pelvisNode.addChildNode(torsoPivot)

        let torsoGeo = makeStyleTorsoMesh(style: style, isFemale: isFemale, material: shirt)
        let torsoNode = SCNNode(geometry: torsoGeo)
        torsoNode.position = slV3(0, torsoH * 0.5, 0); torsoNode.castsShadow = true
        torsoPivot.addChildNode(torsoNode)
        addInkOutline(to: torsoNode, geo: torsoGeo, thickness: 1.055)

        // Collar / Scarf / Jacket accent
        let collarMat = makeClothMat(r: isFemale ? 0.84 : 0.22, g: isFemale ? 0.48 : 0.24, b: isFemale ? 0.26 : 0.30)
        let collar = SCNNode(geometry: SCNTorus(ringRadius: 0.064, pipeRadius: style == .styleC ? 0.022 : 0.014))
        collar.geometry?.firstMaterial = collarMat; collar.position = slV3(0, torsoH - 0.01, 0.008)
        torsoPivot.addChildNode(collar)

        // Slender articulated neck
        let neckH = (style == .styleC) ? 0.045 : 0.078
        let neck = SCNNode(geometry: SCNCylinder(radius: 0.032, height: CGFloat(neckH)))
        neck.geometry?.firstMaterial = skin; neck.position = slV3(0, torsoH + neckH * 0.42, 0.006)
        torsoPivot.addChildNode(neck)

        // Articulated Arms + Palm Prop Sockets (ZERO floating props!)
        let armX = isFemale ? 0.136 : 0.156
        let upL = (style == .styleC) ? 0.14 : 0.18
        let foL = (style == .styleC) ? 0.13 : 0.17
        for (isL, sh, el, sock) in [(true, leftShoulder, leftElbow, leftHandSocket), (false, rightShoulder, rightElbow, rightHandSocket)] {
            sh.position = slV3(isL ? -armX : armX, torsoH - 0.055, 0.006)
            torsoPivot.addChildNode(sh)
            let upGeo = SCNCapsule(capRadius: 0.036, height: CGFloat(upL))
            upGeo.firstMaterial = shirt
            let upN = SCNNode(geometry: upGeo); upN.position = slV3(0, -upL * 0.45, 0); upN.castsShadow = true
            sh.addChildNode(upN); addInkOutline(to: upN, geo: upGeo, thickness: 1.08)

            el.position = slV3(0, -upL * 0.86, 0); sh.addChildNode(el)
            let foGeo = SCNCapsule(capRadius: 0.028, height: CGFloat(foL))
            foGeo.firstMaterial = isFemale ? shirt : skin
            let foN = SCNNode(geometry: foGeo); foN.position = slV3(0, -foL * 0.46, 0); foN.castsShadow = true
            el.addChildNode(foN); addInkOutline(to: foN, geo: foGeo, thickness: 1.08)

            let palm = SCNNode(geometry: SCNSphere(radius: 0.030)); palm.geometry?.firstMaterial = skin
            palm.position = slV3(0, -foL * 0.92, 0.004); palm.scale = slV3(0.95, 1.12, 0.78); el.addChildNode(palm)
            sock.position = slV3(isL ? 0.008 : -0.008, -foL * 0.92 - 0.004, 0.022); el.addChildNode(sock)
        }

        // Sculpted Style-Specific Head
        headPivot.position = slV3(0, torsoH + neckH + 0.125, 0.010)
        torsoPivot.addChildNode(headPivot)
        let headGeo = makeStyleHeadMesh(style: style, material: headSkin)
        let headNode = SCNNode(geometry: headGeo); headNode.castsShadow = true
        headPivot.addChildNode(headNode)
        addInkOutline(to: headNode, geo: headGeo, thickness: 1.052)

        // Sculpted nose bridge (Style A/B/D have refined human nose; Style C has cute clay button nose!)
        let nose = SCNNode(geometry: SCNSphere(radius: style == .styleC ? 0.019 : 0.014))
        nose.geometry?.firstMaterial = skin
        nose.position = slV3(0, -0.022, style == .styleC ? 0.148 : 0.140)
        nose.scale = style == .styleC ? slV3(1.15, 0.88, 0.75) : slV3(0.75, 1.35, 0.85)
        headPivot.addChildNode(nose)

        // Style-Specific Expressive Eyes!
        let scMat = SCNMaterial(); scMat.lightingModel = .constant; scMat.diffuse.contents = slRGB(0.96, 0.96, 0.95)
        let irMat = SCNMaterial(); irMat.lightingModel = .physicallyBased
        irMat.diffuse.contents = style == .styleB ? slRGB(0.26, 0.42, 0.72) : (style == .styleD ? slRGB(0.22, 0.54, 0.62) : slRGB(0.24, 0.14, 0.08))
        irMat.roughness.contents = NSNumber(value: 0.08); irMat.clearCoat.contents = NSNumber(value: 0.9)
        let puMat = SCNMaterial(); puMat.lightingModel = .constant; puMat.diffuse.contents = slRGB(0.03, 0.02, 0.04)
        let clMat = SCNMaterial(); clMat.lightingModel = .constant; clMat.diffuse.contents = slRGB(1.0, 1.0, 0.98)
        let lashMat = SCNMaterial(); lashMat.lightingModel = .constant; lashMat.diffuse.contents = slRGB(0.08, 0.06, 0.08)

        let eyeScaleX = (style == .styleB) ? 1.16 : (style == .styleC ? 0.98 : 1.08)
        let eyeScaleY = (style == .styleB) ? 1.24 : (style == .styleA ? 1.10 : 1.08)
        let eyeZ = (style == .styleC) ? 0.132 : (style == .styleD ? 0.133 : 0.127)

        for (isL, es, ep) in [(true, leftEyeSocket, leftEyePivot), (false, rightEyeSocket, rightEyePivot)] {
            es.position = slV3(isL ? -0.050 : 0.050, 0.002, eyeZ)
            es.eulerAngles = slV3(0, isL ? -0.22 : 0.22, 0)
            headPivot.addChildNode(es); es.addChildNode(ep)

            let sc = SCNNode(geometry: SCNSphere(radius: 0.029)); sc.geometry?.firstMaterial = scMat
            sc.scale = slV3(eyeScaleX, eyeScaleY, 0.55); ep.addChildNode(sc)
            let ir = SCNNode(geometry: SCNSphere(radius: 0.021)); ir.geometry?.firstMaterial = irMat
            ir.position = slV3(0, -0.001, 0.008); ir.scale = slV3(eyeScaleX*0.95, eyeScaleY*0.95, 0.52); ep.addChildNode(ir)
            let pu = SCNNode(geometry: SCNSphere(radius: 0.012)); pu.geometry?.firstMaterial = puMat
            pu.position = slV3(0, -0.001, 0.014); pu.scale = slV3(1, 1, 0.45); ep.addChildNode(pu)
            let c1 = SCNNode(geometry: SCNSphere(radius: 0.0065)); c1.geometry?.firstMaterial = clMat
            c1.position = slV3(-0.008, 0.009, 0.020); c1.scale = slV3(1, 1, 0.35); ep.addChildNode(c1)

            let lash = SCNNode(geometry: SCNCapsule(capRadius: style == .styleB ? 0.0052 : 0.0036, height: 0.052))
            lash.geometry?.firstMaterial = lashMat; lash.position = slV3(0, 0.028 * eyeScaleY, 0.013)
            lash.eulerAngles = slV3(0.10, 0, Double.pi*0.5 + (isL ? 0.10 : -0.10)); es.addChildNode(lash)
        }

        for (isL, br) in [(true, leftBrow), (false, rightBrow)] {
            br.position = slV3(isL ? -0.050 : 0.050, 0.050, eyeZ + 0.012)
            let bM = SCNNode(geometry: SCNCapsule(capRadius: isFemale ? 0.0046 : 0.0068, height: 0.048))
            bM.geometry?.firstMaterial = hair; bM.eulerAngles = slV3(0, 0, Double.pi*0.5); bM.scale = slV3(1, 1, 0.45)
            br.addChildNode(bM); headPivot.addChildNode(br)
        }

        let mLineMat = SCNMaterial(); mLineMat.lightingModel = .physicallyBased; mLineMat.diffuse.contents = slRGB(0.58, 0.28, 0.25)
        let mInMat = SCNMaterial(); mInMat.lightingModel = .constant; mInMat.diffuse.contents = slRGB(0.38, 0.14, 0.16)
        mouthSmile.position = slV3(0, -0.070, eyeZ + 0.005)
        let sm = SCNNode(geometry: SCNCapsule(capRadius: 0.0035, height: 0.040)); sm.geometry?.firstMaterial = mLineMat
        sm.eulerAngles = slV3(0, 0, Double.pi*0.5); mouthSmile.addChildNode(sm); headPivot.addChildNode(mouthSmile)

        mouthOpen.position = slV3(0, -0.072, eyeZ + 0.003)
        let mo = SCNNode(geometry: SCNSphere(radius: 0.016)); mo.geometry?.firstMaterial = mInMat; mo.scale = slV3(1.1, 0.72, 0.35)
        mouthOpen.addChildNode(mo); mouthOpen.isHidden = true; headPivot.addChildNode(mouthOpen)

        // Sculpted Hair Cap + Flowing Bangs/Ponytail (with Cel Ink Outline for Style B!)
        let capGeo = SCNSphere(radius: style == .styleC ? 0.164 : 0.152)
        capGeo.firstMaterial = hair
        let cap = SCNNode(geometry: capGeo); cap.position = slV3(0, 0.044, -0.024); cap.scale = slV3(1.02, 1.06, 1.02)
        headPivot.addChildNode(cap); addInkOutline(to: cap, geo: capGeo, thickness: 1.055)

        if isFemale {
            for (bx, by, bz, rz) in [(0.068, 0.132, 0.048, -0.34), (-0.056, 0.134, 0.050, 0.28)] {
                let bGeo = SCNSphere(radius: 0.098); bGeo.firstMaterial = hair
                let bn = SCNNode(geometry: bGeo); bn.position = slV3(bx, by, bz); bn.scale = slV3(1.06, 0.56, 0.84); bn.eulerAngles = slV3(0.14, 0, rz)
                headPivot.addChildNode(bn); addInkOutline(to: bn, geo: bGeo, thickness: 1.06)
            }
            for sx in [-1.0, 1.0] {
                let lGeo = SCNCapsule(capRadius: 0.036, height: 0.175); lGeo.firstMaterial = hair
                let lk = SCNNode(geometry: lGeo); lk.position = slV3(sx*0.124, 0.012, 0.015); lk.eulerAngles = slV3(0.06, 0, sx*0.14); lk.scale = slV3(0.75, 1, 0.72)
                headPivot.addChildNode(lk)
            }
            ponytailPivot.position = slV3(-0.026, -0.042, -0.145); headPivot.addChildNode(ponytailPivot)
            let tGeo = SCNCapsule(capRadius: 0.042, height: 0.175); tGeo.firstMaterial = hair
            let t1 = SCNNode(geometry: tGeo); t1.position = slV3(-0.018, -0.075, -0.035); t1.eulerAngles = slV3(-0.38, 0, -0.20)
            ponytailPivot.addChildNode(t1); addInkOutline(to: t1, geo: tGeo, thickness: 1.065)
        } else {
            let tufts: [(Double, Double, Double, Double)] = [
                (0, 0.184, 0.055, 0.052), (-0.065, 0.172, 0.064, 0.048), (0.065, 0.174, 0.062, 0.048),
                (-0.110, 0.128, 0.045, 0.042), (0.110, 0.128, 0.045, 0.042), (0, 0.194, -0.018, 0.054)
            ]
            for (x, y, z, r) in tufts {
                let g = SCNSphere(radius: CGFloat(r)); g.firstMaterial = hair
                let n = SCNNode(geometry: g); n.position = slV3(x, y, z); n.scale = slV3(1.20, 0.80, 0.96)
                headPivot.addChildNode(n); addInkOutline(to: n, geo: g, thickness: 1.065)
            }
        }
    }

    func attachProp(_ node: SCNNode, toRight: Bool, localPos: SCNVector3 = slV3(0, 0, 0), localEuler: SCNVector3 = slV3(0, 0, 0)) {
        let sock = toRight ? rightHandSocket : leftHandSocket
        if node.parent !== sock { node.removeFromParentNode(); sock.addChildNode(node) }
        node.position = localPos; node.eulerAngles = localEuler; node.isHidden = false
    }

    func apply(pos: SCNVector3, yaw: Double, headYaw: Double, headPitch: Double, headRoll: Double,
               torsoPitch: Double, lArm: (Double, Double, Double), rArm: (Double, Double, Double),
               mouth: Double, blink: Double, breath: Double, happy: Bool, clayJitter: Double = 0.0) {
        rootNode.position = slV3(Double(pos.x) + clayJitter * 0.002, Double(pos.y), Double(pos.z))
        rootNode.eulerAngles = slV3(0, Double(slDeg(yaw)), 0)
        torsoPivot.scale = slV3(1 + breath*0.008, 1 + breath*0.014, 1 + breath*0.008)
        torsoPivot.eulerAngles = slV3(Double(slDeg(torsoPitch)), 0, clayJitter * 0.012)
        headPivot.eulerAngles = slV3(Double(slDeg(headPitch)), Double(slDeg(headYaw)), Double(slDeg(headRoll)))

        leftShoulder.eulerAngles = slV3(Double(slDeg(-lArm.0)), 0, Double(slDeg(-max(10, lArm.1))))
        leftElbow.eulerAngles = slV3(Double(slDeg(-max(0, lArm.2))), 0, 0)
        rightShoulder.eulerAngles = slV3(Double(slDeg(-rArm.0)), 0, Double(slDeg(max(10, rArm.1))))
        rightElbow.eulerAngles = slV3(Double(slDeg(-max(0, rArm.2))), 0, 0)

        let ey = 1.0 - slClamp01(blink) * 0.88
        leftEyeSocket.scale = slV3(1, ey, 1); rightEyeSocket.scale = slV3(1, ey, 1)
        leftBrow.eulerAngles = slV3(0, -0.15, happy ? -0.08 : 0.24)
        rightBrow.eulerAngles = slV3(0, 0.15, happy ? 0.08 : -0.24)

        let m = slClamp01(mouth)
        mouthSmile.scale = slV3(happy ? 1.15 : 0.75, 1, 1)
        if m > 0.06 { mouthOpen.isHidden = false; mouthOpen.scale = slV3(0.6 + m*0.55, 0.25 + m*0.90, 0.7) }
        else { mouthOpen.isHidden = true }
        if isFemale { ponytailPivot.eulerAngles = slV3(0.05, 0, sin(breath*1.1)*0.12) }
    }
}

// MARK: - StyleLab Full-HD 4x Metal MSAA Entrypoint

func saveSLPNG(_ bytes: UnsafePointer<UInt8>, width: Int, height: Int, path: String) -> Bool {
    let cs = CGColorSpaceCreateDeviceRGB()
    let bi = CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue
    guard let ctx = CGContext(data: UnsafeMutableRawPointer(mutating: bytes), width: width, height: height,
                              bitsPerComponent: 8, bytesPerRow: width*4, space: cs, bitmapInfo: bi),
          let img = ctx.makeImage(),
          let dest = CGImageDestinationCreateWithURL(URL(fileURLWithPath: path) as CFURL, UTType.png.identifier as CFString, 1, nil)
    else { return false }
    CGImageDestinationAddImage(dest, img, nil)
    return CGImageDestinationFinalize(dest)
}

@main
struct StyleLabHDApp {
    static func main() {
        let args = CommandLine.arguments
        var styleStr = "StyleA", mode = "stream", outDir = ""
        var width = 1080
        var i = 1
        while i < args.count {
            switch args[i] {
            case "--style":   if i+1 < args.count { styleStr = args[i+1]; i += 1 }
            case "--mode":    if i+1 < args.count { mode = args[i+1]; i += 1 }
            case "--width":   if i+1 < args.count { width = Int(args[i+1]) ?? 1080; i += 1 }
            case "--out-dir": if i+1 < args.count { outDir = args[i+1]; i += 1 }
            default: break
            }
            i += 1
        }
        let style = ArtStyleID(rawValue: styleStr) ?? .styleA
        let W = max(360, min(1080, (width / 18) * 18)), H = W * 16 / 9
        let fps = 30, totalDur = 10.5, totalFrames = Int(totalDur * Double(fps))

        guard let dev = MTLCreateSystemDefaultDevice(), let queue = dev.makeCommandQueue() else { exit(3) }
        let scene = SCNScene()

        // --- Build Style-Tailored Showcase Environment ---
        let bgCol: NSColor = {
            switch style {
            case .styleA: return slRGB(0.28, 0.44, 0.56)
            case .styleB: return slRGB(0.14, 0.18, 0.34)
            case .styleC: return slRGB(0.24, 0.20, 0.18)
            case .styleD: return slRGB(0.08, 0.10, 0.18)
            }
        }()
        scene.background.contents = bgCol

        let wallMat = SCNMaterial(); wallMat.lightingModel = .physicallyBased
        wallMat.diffuse.contents = StyleTextures.makeFabricTex(
            r: style == .styleA ? 0.18 : (style == .styleB ? 0.18 : (style == .styleC ? 0.32 : 0.10)),
            g: style == .styleA ? 0.36 : (style == .styleB ? 0.24 : (style == .styleC ? 0.26 : 0.14)),
            b: style == .styleA ? 0.42 : (style == .styleB ? 0.42 : (style == .styleC ? 0.22 : 0.24)),
            knitRibs: style == .styleC
        )
        wallMat.roughness.contents = NSNumber(value: 0.85)
        let backWall = SCNNode(geometry: SCNBox(width: 6.0, height: 3.4, length: 0.14, chamferRadius: 0))
        backWall.geometry?.firstMaterial = wallMat; backWall.position = slV3(0, 1.4, -1.25)
        scene.rootNode.addChildNode(backWall)

        // Counter desk (height tailored to puppet scale so knit sweater & torso always show cleanly!)
        let deskH = (style == .styleC) ? 0.44 : 0.56
        let deskMat = SCNMaterial(); deskMat.lightingModel = .physicallyBased
        deskMat.diffuse.contents = style == .styleD ? slRGB(0.14, 0.18, 0.24) : slRGB(0.36, 0.24, 0.16)
        deskMat.roughness.contents = NSNumber(value: 0.72)
        let desk = SCNNode(geometry: SCNBox(width: 2.6, height: CGFloat(deskH), length: 0.58, chamferRadius: 0.02))
        desk.geometry?.firstMaterial = deskMat; desk.position = slV3(0, deskH * 0.5, 0.38)
        scene.rootNode.addChildNode(desk)

        // Style-specific background glowing sign (positioned cleanly below top HUD card!)
        let signAcc: (Double, Double, Double) = {
            switch style {
            case .styleA: return (0.98, 0.80, 0.44)
            case .styleB: return (0.36, 0.90, 1.00)
            case .styleC: return (0.98, 0.68, 0.42)
            case .styleD: return (0.96, 0.44, 0.88)
            }
        }()
        let signY = (style == .styleC) ? 1.22 : 1.48
        let signMat = SCNMaterial(); signMat.lightingModel = .constant
        signMat.diffuse.contents = StyleTextures.makeSignTex(title: "DEPOT GALON PESISIR", sub: "1 GALON 19L = 1 INGATAN",
                                                             bg: (0.08, 0.14, 0.22), accent: signAcc)
        let signPlane = SCNNode(geometry: SCNPlane(width: 1.42, height: 0.32))
        signPlane.geometry?.firstMaterial = signMat; signPlane.position = slV3(0, signY, -1.16)
        scene.rootNode.addChildNode(signPlane)

        // Glowing neon accent bar for Style D & Style B
        if style == .styleD || style == .styleB {
            let nMat = SCNMaterial(); nMat.lightingModel = .constant
            nMat.diffuse.contents = style == .styleD ? slRGB(0.22, 0.92, 1.0) : slRGB(1.0, 0.42, 0.58)
            let bar = SCNNode(geometry: SCNCylinder(radius: 0.014, height: 2.2))
            bar.geometry?.firstMaterial = nMat; bar.eulerAngles = slV3(0, 0, Double.pi*0.5); bar.position = slV3(0, signY - 0.24, -1.14)
            scene.rootNode.addChildNode(bar)
        }

        // Translucent Blue 19L Water Gallon on counter right!
        let galMat = SCNMaterial(); galMat.lightingModel = .physicallyBased
        galMat.diffuse.contents = slRGB(0.24, 0.62, 0.92, 0.52); galMat.roughness.contents = NSNumber(value: 0.14); galMat.clearCoat.contents = NSNumber(value: 0.7)
        let gal = SCNNode(geometry: SCNCylinder(radius: 0.095, height: 0.26)); gal.geometry?.firstMaterial = galMat
        gal.position = slV3(0.46, deskH + 0.13, 0.36); scene.rootNode.addChildNode(gal)
        let galCap = SCNNode(geometry: SCNCylinder(radius: 0.028, height: 0.04))
        galCap.geometry?.firstMaterial = SCNMaterial(); galCap.geometry?.firstMaterial?.diffuse.contents = slRGB(0.10, 0.36, 0.76)
        galCap.position = slV3(0.46, deskH + 0.28, 0.36); scene.rootNode.addChildNode(galCap)

        // Two Characters (Sari left, Bima right) in THIS style's distinct proportions & custom Metal shaders!
        let charA = StyleCharacterRig(style: style, isFemale: true)
        let charB = StyleCharacterRig(style: style, isFemale: false)
        scene.rootNode.addChildNode(charA.rootNode)
        scene.rootNode.addChildNode(charB.rootNode)

        // Hand-linked Blue Pen prop (ZERO floating!)
        let pen = SCNNode()
        let pBar = SCNNode(geometry: SCNCylinder(radius: 0.008, height: 0.14))
        pBar.geometry?.firstMaterial = SCNMaterial(); pBar.geometry?.firstMaterial?.diffuse.contents = slRGB(0.16, 0.46, 0.88)
        pen.addChildNode(pBar)
        charA.attachProp(pen, toRight: true, localPos: slV3(0, 0, 0.012), localEuler: slV3(0.32, 0.15, 0.32))

        // Calibrated 3-Point Style Lighting
        let keyN = SCNNode(); let key = SCNLight(); key.type = .directional; key.castsShadow = true
        key.shadowMapSize = CGSize(width: 4096, height: 4096); key.shadowRadius = 3.0; key.shadowSampleCount = 16
        key.color = style == .styleD ? slRGB(1.0, 0.78, 0.56) : (style == .styleC ? slRGB(1.0, 0.90, 0.74) : slRGB(1.0, 0.96, 0.90))
        key.intensity = style == .styleB ? 720 : 820
        keyN.light = key; keyN.position = slV3(1.8, 2.2, 2.8); keyN.look(at: slV3(0, 0.95, 0))
        scene.rootNode.addChildNode(keyN)

        let ambN = SCNNode(); let amb = SCNLight(); amb.type = .ambient
        amb.color = style == .styleD ? slRGB(0.32, 0.54, 0.74) : slRGB(0.76, 0.84, 0.94)
        amb.intensity = style == .styleD ? 220 : 300
        ambN.light = amb; scene.rootNode.addChildNode(ambN)

        let rimN = SCNNode(); let rim = SCNLight(); rim.type = .directional
        rim.color = style == .styleD ? slRGB(0.24, 0.90, 1.0) : slRGB(1.0, 0.86, 0.68)
        rim.intensity = style == .styleD ? 380 : 240
        rimN.light = rim; rimN.position = slV3(-1.8, 1.8, -2.4); rimN.look(at: slV3(0, 0.95, 0))
        scene.rootNode.addChildNode(rimN)

        let camNode = SCNNode(); let cam = SCNCamera()
        cam.zNear = 0.04; cam.zFar = 30.0; cam.sensorHeight = 36.0
        cam.wantsHDR = true; cam.wantsExposureAdaptation = false
        cam.exposureOffset = style == .styleB ? 0.10 : (style == .styleC ? 0.55 : 0.28)
        cam.whitePoint = 1.45
        cam.screenSpaceAmbientOcclusionIntensity = style == .styleB ? 0.45 : 1.30
        cam.screenSpaceAmbientOcclusionRadius = 0.11
        cam.wantsDepthOfField = true
        cam.fStop = style == .styleC ? 1.8 : 2.8
        cam.bloomIntensity = style == .styleD ? 0.14 : 0.04
        cam.saturation = style == .styleB ? 1.06 : 0.96
        camNode.camera = cam
        scene.rootNode.addChildNode(camNode)

        let renderer = SCNRenderer(device: dev, options: nil)
        renderer.scene = scene; renderer.pointOfView = camNode; renderer.autoenablesDefaultLighting = false

        let useMSAA = dev.supportsTextureSampleCount(4)
        let cDesc = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: W, height: H, mipmapped: false)
        cDesc.usage = [.renderTarget, .shaderRead]; cDesc.storageMode = .shared
        let resolveTex = dev.makeTexture(descriptor: cDesc)!
        let mDesc = MTLTextureDescriptor(); mDesc.textureType = useMSAA ? .type2DMultisample : .type2D
        mDesc.pixelFormat = .bgra8Unorm; mDesc.width = W; mDesc.height = H; mDesc.sampleCount = useMSAA ? 4 : 1
        mDesc.usage = .renderTarget; mDesc.storageMode = .private
        let msaaTex = useMSAA ? dev.makeTexture(descriptor: mDesc)! : resolveTex
        let dDesc = MTLTextureDescriptor(); dDesc.textureType = useMSAA ? .type2DMultisample : .type2D
        dDesc.pixelFormat = .depth32Float; dDesc.width = W; dDesc.height = H; dDesc.sampleCount = useMSAA ? 4 : 1
        dDesc.usage = .renderTarget; dDesc.storageMode = .private
        let depthTex = dev.makeTexture(descriptor: dDesc)!

        var bgra = [UInt8](repeating: 0, count: W * H * 4)
        let region = MTLRegionMake2D(0, 0, W, H), viewport = CGRect(x: 0, y: 0, width: W, height: H)
        let headY = (style == .styleC) ? 0.86 : (style == .styleA ? 1.02 : 1.12)

        func renderFrame(_ f: Int) {
            autoreleasepool {
                let t = Double(f) / Double(fps)
                // Distinct Per-Style Animation Timing!
                // Style A: silky 30fps Pixar smooth | Style B: 12fps Spider-Verse stepped | Style C: 15fps stop-motion + clay micro-jitter | Style D: kinetic cubic-out!
                let animT: Double = {
                    switch style {
                    case .styleA: return t
                    case .styleB: return floor(t * 12.0) / 12.0
                    case .styleC: return floor(t * 15.0) / 15.0
                    case .styleD:
                        let seg = floor(t / 1.5), loc = (t - seg * 1.5) / 1.5
                        return seg * 1.5 + slCubicOut(loc) * 1.5
                    }
                }()
                let jitter = (style == .styleC) ? sin(animT * 73.1) : 0.0

                // 3-Beat Acting Showcase (0..3.5s Warm banter -> 3.5..7.0s Pen gesture -> 7.0..10.5s Close-up Emotional Turn!)
                let turn = slSmooth(6.6, 7.6, animT)
                let talkA = (t > 0.4 && t < 5.6) ? (0.45 + 0.45 * abs(sin(animT * 11.0))) : 0.0
                let talkB = (t > 6.0 && t < 9.2) ? (0.45 + 0.45 * abs(sin(animT * 9.5))) : 0.0
                let blinkA = (abs((t.truncatingRemainder(dividingBy: 3.4)) - 3.25) < 0.09) ? 1.0 : 0.0
                let blinkB = (abs(((t + 1.4).truncatingRemainder(dividingBy: 3.8)) - 3.65) < 0.09) ? 1.0 : 0.0

                let sub: String = {
                    if t < 5.7 { return "Habis lupa, modusnya selalu sama:\npinjem pulpen buat struk galon." }
                    if t < 9.6 { return "\"Rekornya nggak pernah lewat\nempat menit, kan?\"" }
                    return "Pilih Art Style & Animasi favoritmu!"
                }()

                SCNTransaction.begin(); SCNTransaction.animationDuration = 0; SCNTransaction.disableActions = true
                charA.apply(
                    pos: slV3(-0.30, 0, -0.06), yaw: 20,
                    headYaw: slLerp(14, 22, turn) + sin(animT * 2.2) * 3.5,
                    headPitch: slLerp(-2, 4, turn), headRoll: slLerp(-4, 3, turn),
                    torsoPitch: sin(animT * 1.6) * 2.0,
                    lArm: (30, 16, 34), rArm: (70 + sin(animT * 2.8) * 10, 12, 44),
                    mouth: talkA, blink: blinkA, breath: animT * 2.0, happy: t < 7.2, clayJitter: jitter
                )
                charB.apply(
                    pos: slV3(0.30, 0, -0.06), yaw: -20,
                    headYaw: slLerp(-16, -24, turn) + cos(animT * 1.9) * 3.0,
                    headPitch: sin(animT * 1.5) * 2.5, headRoll: 3.0,
                    torsoPitch: -sin(animT * 1.5) * 1.8,
                    lArm: (44 + sin(animT * 2.5) * 8, 16, 44), rArm: (26, 16, 28),
                    mouth: talkB, blink: blinkB, breath: animT * 1.8 + 1.0, happy: true, clayJitter: -jitter
                )

                // Dynamic Cinema Camera Move (Silky 30fps even when Style B characters animate on 12fps!)
                let camPos: SCNVector3; let camTgt: SCNVector3; let fl: Double
                if t < 5.8 {
                    let u = slSmooth(0.0, 5.8, t)
                    camPos = slLerpV3(slV3(-0.04, headY + 0.10, 1.82), slV3(0.02, headY + 0.04, 1.46), u)
                    camTgt = slV3(0.0, headY - 0.06, -0.04)
                    fl = slLerp(40.0, 48.0, u)
                } else {
                    // Dramatic intimate close-up showcase of facial shader & eye detail!
                    let u = slSmooth(5.8, 10.5, t)
                    camPos = slLerpV3(slV3(-0.14, headY + 0.06, 1.18), slV3(-0.18, headY + 0.04, 0.96), u)
                    camTgt = slV3(-0.24, headY - 0.02, -0.04)
                    fl = 54.0
                }
                camNode.position = camPos; camNode.look(at: camTgt)
                cam.focalLength = CGFloat(fl)
                cam.focusDistance = CGFloat(sqrt(pow(Double(camPos.x - camTgt.x), 2) + pow(Double(camPos.y - camTgt.y), 2) + pow(Double(camPos.z - camTgt.z), 2)))
                SCNTransaction.commit(); SCNTransaction.flush()
                renderer.update(atTime: t)

                let rpd = MTLRenderPassDescriptor()
                if useMSAA {
                    rpd.colorAttachments[0].texture = msaaTex; rpd.colorAttachments[0].resolveTexture = resolveTex
                    rpd.colorAttachments[0].storeAction = .multisampleResolve
                } else {
                    rpd.colorAttachments[0].texture = resolveTex; rpd.colorAttachments[0].storeAction = .store
                }
                rpd.colorAttachments[0].loadAction = .clear
                rpd.colorAttachments[0].clearColor = MTLClearColor(red: 0.1, green: 0.14, blue: 0.2, alpha: 1)
                rpd.depthAttachment.texture = depthTex; rpd.depthAttachment.loadAction = .clear
                rpd.depthAttachment.storeAction = .dontCare; rpd.depthAttachment.clearDepth = 1.0
                guard let cb = queue.makeCommandBuffer() else { return }
                renderer.render(withViewport: viewport, commandBuffer: cb, passDescriptor: rpd)
                cb.commit(); cb.waitUntilCompleted()
                bgra.withUnsafeMutableBytes { p in if let b = p.baseAddress { resolveTex.getBytes(b, bytesPerRow: W*4, from: region, mipmapLevel: 0) } }
                StyleTextures.compositeHUD(into: &bgra, width: W, height: H, style: style, subtitle: sub)
            }
        }

        if mode == "keyframes" {
            try? FileManager.default.createDirectory(atPath: outDir, withIntermediateDirectories: true)
            for (tag, ft) in [("Wide", 1.8), ("CloseUp", 7.8)] {
                renderFrame(Int(ft * Double(fps)))
                let p = "\(outDir)/KF_\(style.rawValue)_\(tag).png"
                _ = bgra.withUnsafeBufferPointer { saveSLPNG($0.baseAddress!, width: W, height: H, path: p) }
                fputs("KF \(style.rawValue)_\(tag) ok\n", stderr)
            }
            return
        }

        for f in 0..<totalFrames {
            renderFrame(f)
            let wrote = bgra.withUnsafeBytes { fwrite($0.baseAddress!, 1, $0.count, stdout) }
            if wrote != bgra.count { exit(6) }
        }
        fflush(stdout)
    }
}
