import Foundation
import SceneKit
import AppKit

// MARK: - Film 04 Brand-New Characters: BU WULAN (39F) & RAKA (26M)

enum OfficeEmotion { case calmBlade, smugNephew, angryThreat, shockedCollapse, checkmate }

struct OfficePose {
    var pos: SCNVector3 = v3(0, 0, 0)
    var yawDeg: Double = 0
    var torsoPitchDeg: Double = 0
    var headYawDeg: Double = 0
    var headPitchDeg: Double = 0
    var headRollDeg: Double = 0
    var lArmPitch: Double = 22; var rArmPitch: Double = 22
    var emotion: OfficeEmotion = .calmBlade
    var mouthOpen: Double = 0
    var blink: Double = 0
    var breath: Double = 0
}

final class OfficeCharacterRig {
    let isWulan: Bool
    let rootNode = SCNNode()
    let torsoPivot = SCNNode()
    let headPivot = SCNNode()
    let leftSh = SCNNode(); let rightSh = SCNNode()
    private let lEye = SCNNode(); private let rEye = SCNNode()
    private let lBrow = SCNNode(); private let rBrow = SCNNode()
    private let mouthSmile = SCNNode(); private let mouthOpen = SCNNode()

    init(isWulan: Bool) { self.isWulan = isWulan; build() }

    private func build() {
        let skin = SCNMaterial(); skin.lightingModel = .physicallyBased; skin.diffuse.contents = isWulan ? colorRGB(0.85, 0.68, 0.59) : colorRGB(0.81, 0.63, 0.53); skin.roughness.contents = NSNumber(value: 0.48)
        let hSkin = SCNMaterial(); hSkin.lightingModel = .physicallyBased; hSkin.diffuse.contents = F04Tex.makeSkin(isWulan: isWulan); hSkin.roughness.contents = NSNumber(value: 0.48)
        let hair = SCNMaterial(); hair.lightingModel = .physicallyBased; hair.diffuse.contents = isWulan ? colorRGB(0.14, 0.13, 0.14) : colorRGB(0.09, 0.09, 0.10); hair.roughness.contents = NSNumber(value: isWulan ? 0.45 : 0.25); hair.clearCoat.contents = NSNumber(value: 0.4)
        let outfit = SCNMaterial(); outfit.lightingModel = .physicallyBased
        outfit.diffuse.contents = isWulan ? colorRGB(0.17, 0.24, 0.31) : colorRGB(0.78, 0.55, 0.13) // Slate-navy blazer vs Ochre polo!
        outfit.roughness.contents = NSNumber(value: 0.86)

        torsoPivot.position = v3(0, isWulan ? 0.47 : 0.46, 0)
        rootNode.addChildNode(torsoPivot)
        let torso = SCNNode(geometry: makeSculptedTorso(topRx: isWulan ? 0.102 : 0.118, topRz: 0.082, botRx: isWulan ? 0.122 : 0.132, botRz: 0.096, height: 0.285, material: outfit))
        torso.position = v3(0, 0.14, 0); torso.castsShadow = true; torsoPivot.addChildNode(torso)

        if isWulan {
            // Ivory high-neck blouse insert + blazer lapels
            let iv = SCNMaterial(); iv.lightingModel = .physicallyBased; iv.diffuse.contents = colorRGB(0.94, 0.93, 0.89)
            let bl = SCNNode(geometry: SCNBox(width: 0.056, height: 0.12, length: 0.014, chamferRadius: 0.005)); bl.geometry?.firstMaterial = iv
            bl.position = v3(0, 0.215, 0.084); torsoPivot.addChildNode(bl)
        } else {
            // Raka's loose office lanyard + silver ID badge
            let lan = SCNMaterial(); lan.lightingModel = .physicallyBased; lan.diffuse.contents = colorRGB(0.16, 0.36, 0.62)
            let strap = SCNNode(geometry: SCNTorus(ringRadius: 0.072, pipeRadius: 0.006)); strap.geometry?.firstMaterial = lan
            strap.position = v3(0, 0.20, 0.048); strap.eulerAngles = v3(1.1, 0, 0); torsoPivot.addChildNode(strap)
        }

        let neck = SCNNode(geometry: SCNCylinder(radius: 0.033, height: 0.055)); neck.geometry?.firstMaterial = skin; neck.position = v3(0, 0.286, 0.005); torsoPivot.addChildNode(neck)

        for (isL, sh) in [(true, leftSh), (false, rightSh)] {
            sh.position = v3(isL ? -0.126 : 0.126, 0.230, 0.006); torsoPivot.addChildNode(sh)
            let arm = SCNNode(geometry: SCNCapsule(capRadius: 0.036, height: 0.22)); arm.geometry?.firstMaterial = outfit; arm.position = v3(0, -0.095, 0); arm.castsShadow = true; sh.addChildNode(arm)
            let hand = SCNNode(geometry: SCNSphere(radius: 0.032)); hand.geometry?.firstMaterial = skin; hand.position = v3(0, -0.21, 0.006); sh.addChildNode(hand)
        }

        headPivot.position = v3(0, 0.452, 0.008); torsoPivot.addChildNode(headPivot)
        let hMesh = SCNNode(geometry: makeSculptedOvoidHead(material: hSkin)); hMesh.castsShadow = true; headPivot.addChildNode(hMesh)
        for s in [-1.0, 1.0] {
            let ear = SCNNode(geometry: SCNSphere(radius: 0.032)); ear.geometry?.firstMaterial = skin; ear.position = v3(s*0.156, -0.016, -0.008); ear.scale = v3(0.6, 1.0, 0.8); headPivot.addChildNode(ear)
        }
        let nose = SCNNode(geometry: SCNSphere(radius: 0.016)); nose.geometry?.firstMaterial = skin; nose.position = v3(0, -0.028, 0.154); nose.scale = v3(1.1, 0.84, 0.74); headPivot.addChildNode(nose)

        // Glossy 3D eyes
        let scM = SCNMaterial(); scM.lightingModel = .physicallyBased; scM.diffuse.contents = colorRGB(0.96, 0.96, 0.94); scM.roughness.contents = NSNumber(value: 0.12); scM.clearCoat.contents = NSNumber(value: 0.9)
        let irM = SCNMaterial(); irM.lightingModel = .physicallyBased; irM.diffuse.contents = colorRGB(0.18, 0.11, 0.08); irM.roughness.contents = NSNumber(value: 0.05); irM.clearCoat.contents = NSNumber(value: 1.0)
        let puM = SCNMaterial(); puM.lightingModel = .constant; puM.diffuse.contents = colorRGB(0.03, 0.02, 0.02)
        let clM = SCNMaterial(); clM.lightingModel = .constant; clM.diffuse.contents = colorRGB(1, 0.99, 0.97)
        for (isL, sock) in [(true, lEye), (false, rEye)] {
            sock.position = v3(isL ? -0.056 : 0.056, -0.006, 0.136); sock.eulerAngles = v3(0, isL ? -0.22 : 0.22, 0); headPivot.addChildNode(sock)
            let sc = SCNNode(geometry: SCNSphere(radius: 0.032)); sc.geometry?.firstMaterial = scM; sc.scale = v3(1.0, 1.05, 0.60); sock.addChildNode(sc)
            let ir = SCNNode(geometry: SCNSphere(radius: 0.024)); ir.geometry?.firstMaterial = irM; ir.position = v3(0, 0, 0.008); ir.scale = v3(1.0, 1.04, 0.58); sock.addChildNode(ir)
            let pu = SCNNode(geometry: SCNSphere(radius: 0.014)); pu.geometry?.firstMaterial = puM; pu.position = v3(0, 0, 0.014); pu.scale = v3(1.0, 1.02, 0.50); sock.addChildNode(pu)
            let c1 = SCNNode(geometry: SCNSphere(radius: 0.0068)); c1.geometry?.firstMaterial = clM; c1.position = v3(-0.008, 0.009, 0.022); c1.scale = v3(1,1,0.35); sock.addChildNode(c1)
        }

        // Bu Wulan's signature teal-rimmed geometric glasses!
        if isWulan {
            let glM = SCNMaterial(); glM.lightingModel = .physicallyBased; glM.diffuse.contents = colorRGB(0.12, 0.44, 0.48); glM.metalness.contents = NSNumber(value: 0.65); glM.roughness.contents = NSNumber(value: 0.25)
            for sx in [-0.058, 0.058] {
                let rim = SCNNode(geometry: SCNTorus(ringRadius: 0.044, pipeRadius: 0.0042)); rim.geometry?.firstMaterial = glM
                rim.position = v3(sx, -0.004, 0.164); rim.eulerAngles = v3(Double.pi*0.5, sx < 0 ? -0.15 : 0.15, 0); headPivot.addChildNode(rim)
            }
            let br = SCNNode(geometry: SCNCapsule(capRadius: 0.0038, height: 0.032)); br.geometry?.firstMaterial = glM
            br.position = v3(0, 0.002, 0.168); br.eulerAngles = v3(0, 0, Double.pi*0.5); headPivot.addChildNode(br)
        }

        for (isL, br) in [(true, lBrow), (false, rBrow)] {
            br.position = v3(isL ? -0.056 : 0.056, 0.046, 0.146)
            let bm = SCNNode(geometry: SCNCapsule(capRadius: isWulan ? 0.0056 : 0.0076, height: 0.050)); bm.geometry?.firstMaterial = hair; bm.eulerAngles = v3(0,0,Double.pi*0.5); bm.scale = v3(1,1,0.48)
            br.addChildNode(bm); headPivot.addChildNode(br)
        }

        let mlM = SCNMaterial(); mlM.lightingModel = .physicallyBased; mlM.diffuse.contents = isWulan ? colorRGB(0.62, 0.24, 0.26) : colorRGB(0.50, 0.28, 0.24)
        let miM = SCNMaterial(); miM.lightingModel = .physicallyBased; miM.diffuse.contents = colorRGB(0.42, 0.14, 0.16)
        mouthSmile.position = v3(0, -0.072, 0.142)
        let sm = SCNNode(geometry: SCNCapsule(capRadius: 0.0038, height: 0.042)); sm.geometry?.firstMaterial = mlM; sm.eulerAngles = v3(0,0,Double.pi*0.5); sm.scale = v3(1,1,0.45); mouthSmile.addChildNode(sm); headPivot.addChildNode(mouthSmile)
        mouthOpen.position = v3(0, -0.074, 0.139)
        let mo = SCNNode(geometry: SCNSphere(radius: 0.018)); mo.geometry?.firstMaterial = miM; mo.scale = v3(1.12, 0.72, 0.36); mouthOpen.addChildNode(mo); mouthOpen.isHidden = true; headPivot.addChildNode(mouthOpen)

        // Hair: Wulan neat low bun + silver strand vs Raka slicked swept-up gloss hair
        let cap = SCNNode(geometry: SCNSphere(radius: 0.170)); cap.geometry?.firstMaterial = hair; cap.position = v3(0, 0.036, -0.024); cap.scale = v3(1.03, 0.98, 1.02); headPivot.addChildNode(cap)
        if isWulan {
            let bun = SCNNode(geometry: SCNSphere(radius: 0.068)); bun.geometry?.firstMaterial = hair; bun.position = v3(0, -0.02, -0.178); headPivot.addChildNode(bun)
            let silM = SCNMaterial(); silM.lightingModel = .physicallyBased; silM.diffuse.contents = colorRGB(0.76, 0.78, 0.82)
            let strand = SCNNode(geometry: SCNCapsule(capRadius: 0.012, height: 0.13)); strand.geometry?.firstMaterial = silM; strand.position = v3(0.088, 0.118, 0.088); strand.eulerAngles = v3(0.25, 0.2, -0.55); headPivot.addChildNode(strand)
        } else {
            let sweep = SCNNode(geometry: SCNCapsule(capRadius: 0.088, height: 0.21)); sweep.geometry?.firstMaterial = hair; sweep.position = v3(-0.01, 0.158, 0.046); sweep.eulerAngles = v3(0.22, 0, 1.44); headPivot.addChildNode(sweep)
        }
    }

    func apply(_ p: OfficePose) {
        rootNode.position = p.pos; rootNode.eulerAngles = v3(0, Double(deg2rad(p.yawDeg)), 0)
        let br = sin(p.breath)*0.008; torsoPivot.scale = v3(1+br*0.4, 1+br, 1+br*0.4)
        torsoPivot.eulerAngles = v3(Double(deg2rad(p.torsoPitchDeg)), 0, 0)
        headPivot.eulerAngles = v3(Double(deg2rad(p.headPitchDeg)), Double(deg2rad(p.headYawDeg)), Double(deg2rad(p.headRollDeg)))
        leftSh.eulerAngles = v3(Double(deg2rad(-p.lArmPitch)), 0, Double(deg2rad(-14)))
        rightSh.eulerAngles = v3(Double(deg2rad(-p.rArmPitch)), 0, Double(deg2rad(14)))

        var ey = 1.0 - clamp01(p.blink)*0.88, lb = 0.0, rb = 0.0, sx = 1.0
        switch p.emotion {
        case .calmBlade:       lb = -0.04; rb = 0.04; sx = 0.82
        case .smugNephew:      lb = -0.08; rb = 0.16; sx = 1.15
        case .angryThreat:     lb = -0.26; rb = 0.26; ey *= 0.85; sx = 0.78
        case .shockedCollapse: lb = 0.24;  rb = -0.24; ey *= 1.14; sx = 0.58
        case .checkmate:       lb = -0.10; rb = 0.10; sx = 0.96
        }
        lEye.scale = v3(1, ey, 1); rEye.scale = v3(1, ey, 1)
        lBrow.eulerAngles = v3(0, -0.18, lb); rBrow.eulerAngles = v3(0, 0.18, rb)
        let o = clamp01(p.mouthOpen)
        mouthSmile.scale = v3(sx*(1-o*0.25), 1, 1)
        mouthOpen.isHidden = o <= 0.06
        if o > 0.06 { mouthOpen.scale = v3(0.55+o*0.6, 0.25+o*0.95, 0.7) }
    }
}
