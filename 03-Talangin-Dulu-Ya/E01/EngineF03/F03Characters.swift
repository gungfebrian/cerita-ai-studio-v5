import Foundation
import SceneKit
import AppKit

// MARK: - Brand-New Designer-Vinyl Characters: DIKA (26M) & RAFI (27M)

enum CafeEmotion {
    case fakePoliteSmile
    case innerVolcanoRage
    case smugBreezy
    case panicFakeSweet
    case deadInside
    case coldMenace
}

struct CafePose {
    var position: SCNVector3 = v3(0, 0, 0)
    var yawDeg: Double = 0.0
    var torsoPitchDeg: Double = 0.0
    var headYawDeg: Double = 0.0
    var headPitchDeg: Double = 0.0
    var headRollDeg: Double = 0.0
    var leftArmPitchDeg: Double = 22.0
    var leftArmRollDeg: Double = 14.0
    var leftForearmDeg: Double = 30.0
    var rightArmPitchDeg: Double = 22.0
    var rightArmRollDeg: Double = 14.0
    var rightForearmDeg: Double = 30.0
    var eyeGazeYawDeg: Double = 0.0
    var eyeGazePitchDeg: Double = 0.0
    var blinkAmount: Double = 0.0
    var mouthOpen: Double = 0.0
    var emotion: CafeEmotion = .fakePoliteSmile
    var browTwitch: Double = 0.0
    var breathPhase: Double = 0.0
}

final class CafeCharacterRig {
    let isDika: Bool
    let rootNode = SCNNode()
    let torsoPivot = SCNNode()
    let headPivot = SCNNode()
    let leftShoulder = SCNNode(); let leftElbow = SCNNode()
    let rightShoulder = SCNNode(); let rightElbow = SCNNode()

    private let leftEyeSocket = SCNNode(); private let rightEyeSocket = SCNNode()
    private let leftEyePivot = SCNNode(); private let rightEyePivot = SCNNode()
    private let leftBrow = SCNNode(); private let rightBrow = SCNNode()
    private let mouthSmileNode = SCNNode(); private let mouthOpenNode = SCNNode()

    init(isDika: Bool) {
        self.isDika = isDika
        build()
    }

    private func build() {
        let skinMat = SCNMaterial()
        skinMat.lightingModel = .physicallyBased
        skinMat.diffuse.contents = isDika ? colorRGB(0.84, 0.67, 0.58) : colorRGB(0.80, 0.61, 0.50)
        skinMat.roughness.contents = NSNumber(value: 0.48)
        skinMat.clearCoat.contents = NSNumber(value: 0.08)

        let headSkinMat = SCNMaterial()
        headSkinMat.lightingModel = .physicallyBased
        headSkinMat.diffuse.contents = F03TextureBank.makeSkinTexture(isDika: isDika)
        headSkinMat.roughness.contents = NSNumber(value: 0.48)
        headSkinMat.clearCoat.contents = NSNumber(value: 0.08)

        let hairMat = SCNMaterial()
        hairMat.lightingModel = .physicallyBased
        hairMat.diffuse.contents = isDika ? colorRGB(0.16, 0.14, 0.14) : colorRGB(0.10, 0.09, 0.10)
        hairMat.roughness.contents = NSNumber(value: isDika ? 0.56 : 0.28)
        hairMat.clearCoat.contents = NSNumber(value: isDika ? 0.10 : 0.55)

        let bodyMat = SCNMaterial()
        bodyMat.lightingModel = .physicallyBased
        bodyMat.diffuse.contents = isDika
            ? F03TextureBank.makeFabricTexture(r: 0.20, g: 0.24, b: 0.30)  // Slate-charcoal oversized hoodie
            : F03TextureBank.makeFabricTexture(r: 0.79, g: 0.58, b: 0.17)  // Mustard-ochre varsity jacket!
        bodyMat.roughness.contents = NSNumber(value: 0.88)

        let sleeveMat = SCNMaterial()
        sleeveMat.lightingModel = .physicallyBased
        sleeveMat.diffuse.contents = isDika
            ? F03TextureBank.makeFabricTexture(r: 0.20, g: 0.24, b: 0.30)
            : F03TextureBank.makeFabricTexture(r: 0.92, g: 0.89, b: 0.82)  // Rafi cream varsity sleeves!
        sleeveMat.roughness.contents = NSNumber(value: 0.86)

        // Seated cafe height (chests, hoodie strings & varsity jacket sit proudly above y=0.50 cafe table!)
        torsoPivot.position = v3(0, isDika ? 0.46 : 0.48, 0)
        rootNode.addChildNode(torsoPivot)

        let torso = SCNNode(geometry: makeSculptedTorso(
            topRx: isDika ? 0.112 : 0.118, topRz: 0.088,
            botRx: isDika ? 0.138 : 0.132, botRz: 0.105,
            height: 0.285, material: bodyMat
        ))
        torso.position = v3(0, 0.14, 0)
        torso.castsShadow = true
        torsoPivot.addChildNode(torso)

        if isDika {
            // Hoodie hood rim + 2 crisp white hoodie drawstrings!
            let hoodRim = SCNNode(geometry: SCNTorus(ringRadius: 0.072, pipeRadius: 0.022))
            hoodRim.geometry?.firstMaterial = bodyMat
            hoodRim.position = v3(0, 0.268, -0.008)
            hoodRim.eulerAngles = v3(0.18, 0, 0)
            torsoPivot.addChildNode(hoodRim)

            let cordMat = SCNMaterial()
            cordMat.lightingModel = .physicallyBased
            cordMat.diffuse.contents = colorRGB(0.90, 0.91, 0.92)
            for side in [-1.0, 1.0] {
                let c = SCNNode(geometry: SCNCapsule(capRadius: 0.0045, height: 0.095))
                c.geometry?.firstMaterial = cordMat
                c.position = v3(side * 0.026, 0.202, 0.090)
                c.eulerAngles = v3(-0.08, 0, side * 0.06)
                torsoPivot.addChildNode(c)
            }
        } else {
            // Rafi: Varsity white striped collar + crisp white chest letter badge + silver watch!
            let trimMat = SCNMaterial()
            trimMat.lightingModel = .physicallyBased
            trimMat.diffuse.contents = colorRGB(0.94, 0.92, 0.88)
            let collar = SCNNode(geometry: SCNTorus(ringRadius: 0.060, pipeRadius: 0.015))
            collar.geometry?.firstMaterial = trimMat
            collar.position = v3(0, 0.268, 0.004)
            torsoPivot.addChildNode(collar)

            let badgeMat = SCNMaterial()
            badgeMat.lightingModel = .physicallyBased
            badgeMat.diffuse.contents = colorRGB(0.84, 0.18, 0.18)
            let badge = SCNNode(geometry: SCNBox(width: 0.044, height: 0.044, length: 0.010, chamferRadius: 0.006))
            badge.geometry?.firstMaterial = badgeMat
            badge.position = v3(0.052, 0.175, 0.092)
            badge.eulerAngles = v3(-0.06, 0.28, 0)
            torsoPivot.addChildNode(badge)
        }

        // Neck
        let neck = SCNNode(geometry: SCNCylinder(radius: 0.035, height: 0.055))
        neck.geometry?.firstMaterial = skinMat
        neck.position = v3(0, 0.286, 0.005)
        torsoPivot.addChildNode(neck)

        // Arms & Mitten+Thumb hands
        for (isLeft, sh, el) in [(true, leftShoulder, leftElbow), (false, rightShoulder, rightElbow)] {
            sh.position = v3(isLeft ? -0.130 : 0.130, 0.232, 0.006)
            torsoPivot.addChildNode(sh)
            let up = SCNNode(geometry: SCNCapsule(capRadius: 0.040, height: 0.130))
            up.geometry?.firstMaterial = sleeveMat
            up.position = v3(0, -0.054, 0)
            up.castsShadow = true
            sh.addChildNode(up)

            el.position = v3(0, -0.108, 0)
            sh.addChildNode(el)
            let fore = SCNNode(geometry: SCNCapsule(capRadius: 0.032, height: 0.120))
            fore.geometry?.firstMaterial = sleeveMat
            fore.position = v3(0, -0.052, 0)
            fore.castsShadow = true
            el.addChildNode(fore)

            // Rafi's chunky silver watch on left wrist!
            if !isDika && isLeft {
                let wMat = SCNMaterial()
                wMat.lightingModel = .physicallyBased
                wMat.diffuse.contents = colorRGB(0.86, 0.88, 0.92)
                wMat.metalness.contents = NSNumber(value: 0.92)
                wMat.roughness.contents = NSNumber(value: 0.18)
                let watch = SCNNode(geometry: SCNTorus(ringRadius: 0.034, pipeRadius: 0.009))
                watch.geometry?.firstMaterial = wMat
                watch.position = v3(0, -0.095, 0)
                el.addChildNode(watch)
            }

            let palm = SCNNode(geometry: SCNSphere(radius: 0.033))
            palm.geometry?.firstMaterial = skinMat
            palm.position = v3(0, -0.114, 0.004)
            palm.scale = v3(0.95, 1.10, 0.78)
            el.addChildNode(palm)
        }

        // --- ORGANIC OVOID HEAD ---
        headPivot.position = v3(0, 0.455, 0.008)
        torsoPivot.addChildNode(headPivot)
        let headMesh = SCNNode(geometry: makeSculptedOvoidHead(material: headSkinMat))
        headMesh.castsShadow = true
        headPivot.addChildNode(headMesh)

        for s in [-1.0, 1.0] {
            let ear = SCNNode(geometry: SCNSphere(radius: 0.034))
            ear.geometry?.firstMaterial = skinMat
            ear.position = v3(s * 0.158, -0.016, -0.008)
            ear.scale = v3(0.62, 1.04, 0.85)
            headPivot.addChildNode(ear)
        }
        let nose = SCNNode(geometry: SCNSphere(radius: 0.017))
        nose.geometry?.firstMaterial = skinMat
        nose.position = v3(0, -0.030, 0.156)
        nose.scale = v3(1.12, 0.84, 0.74)
        headPivot.addChildNode(nose)

        // --- BIG EXPRESSIVE 3D EYES ---
        let scMat = SCNMaterial(); scMat.lightingModel = .physicallyBased; scMat.diffuse.contents = colorRGB(0.97, 0.96, 0.94); scMat.roughness.contents = NSNumber(value: 0.12); scMat.clearCoat.contents = NSNumber(value: 0.9)
        let irMat = SCNMaterial(); irMat.lightingModel = .physicallyBased; irMat.diffuse.contents = colorRGB(0.20, 0.12, 0.08); irMat.roughness.contents = NSNumber(value: 0.05); irMat.clearCoat.contents = NSNumber(value: 1.0)
        let puMat = SCNMaterial(); puMat.lightingModel = .constant; puMat.diffuse.contents = colorRGB(0.04, 0.02, 0.02)
        let clMat = SCNMaterial(); clMat.lightingModel = .constant; clMat.diffuse.contents = colorRGB(1.0, 0.99, 0.96)
        let lashMat = SCNMaterial(); lashMat.lightingModel = .physicallyBased; lashMat.diffuse.contents = colorRGB(0.10, 0.08, 0.08)

        for (isLeft, sock, piv) in [(true, leftEyeSocket, leftEyePivot), (false, rightEyeSocket, rightEyePivot)] {
            sock.position = v3(isLeft ? -0.058 : 0.058, -0.006, 0.137)
            sock.eulerAngles = v3(0, isLeft ? -0.24 : 0.24, 0)
            headPivot.addChildNode(sock); sock.addChildNode(piv)

            let sc = SCNNode(geometry: SCNSphere(radius: 0.034)); sc.geometry?.firstMaterial = scMat; sc.scale = v3(1.02, 1.06, 0.60); piv.addChildNode(sc)
            let ir = SCNNode(geometry: SCNSphere(radius: 0.026)); ir.geometry?.firstMaterial = irMat; ir.position = v3(0, 0, 0.008); ir.scale = v3(1.0, 1.04, 0.58); piv.addChildNode(ir)
            let pu = SCNNode(geometry: SCNSphere(radius: 0.0155)); pu.geometry?.firstMaterial = puMat; pu.position = v3(0, 0, 0.015); pu.scale = v3(1.0, 1.02, 0.50); piv.addChildNode(pu)
            let c1 = SCNNode(geometry: SCNSphere(radius: 0.0072)); c1.geometry?.firstMaterial = clMat; c1.position = v3(-0.009, 0.009, 0.023); c1.scale = v3(1, 1, 0.35); piv.addChildNode(c1)
            let c2 = SCNNode(geometry: SCNSphere(radius: 0.0034)); c2.geometry?.firstMaterial = clMat; c2.position = v3(0.008, -0.008, 0.023); c2.scale = v3(1, 1, 0.35); piv.addChildNode(c2)
            let lash = SCNNode(geometry: SCNCapsule(capRadius: 0.0034, height: 0.054)); lash.geometry?.firstMaterial = lashMat
            lash.position = v3(0, 0.030, 0.014); lash.eulerAngles = v3(0.12, 0, Double.pi * 0.5); sock.addChildNode(lash)
        }

        // Articulated 3D Eyebrows
        for (isLeft, br) in [(true, leftBrow), (false, rightBrow)] {
            br.position = v3(isLeft ? -0.058 : 0.058, 0.046, 0.148)
            let bm = SCNNode(geometry: SCNCapsule(capRadius: 0.0078, height: 0.054)); bm.geometry?.firstMaterial = hairMat
            bm.eulerAngles = v3(0, 0, Double.pi * 0.5); bm.scale = v3(1, 1, 0.48)
            br.addChildNode(bm); headPivot.addChildNode(br)
        }

        // Mouth
        let mlMat = SCNMaterial(); mlMat.lightingModel = .physicallyBased; mlMat.diffuse.contents = colorRGB(0.50, 0.26, 0.22)
        let miMat = SCNMaterial(); miMat.lightingModel = .physicallyBased; miMat.diffuse.contents = colorRGB(0.42, 0.14, 0.15)
        mouthSmileNode.position = v3(0, -0.074, 0.143)
        let sm = SCNNode(geometry: SCNCapsule(capRadius: 0.0038, height: 0.044)); sm.geometry?.firstMaterial = mlMat
        sm.eulerAngles = v3(0, 0, Double.pi * 0.5); sm.scale = v3(1, 1, 0.45)
        mouthSmileNode.addChildNode(sm); headPivot.addChildNode(mouthSmileNode)

        mouthOpenNode.position = v3(0, -0.076, 0.140)
        let mo = SCNNode(geometry: SCNSphere(radius: 0.019)); mo.geometry?.firstMaterial = miMat; mo.scale = v3(1.15, 0.72, 0.36)
        mouthOpenNode.addChildNode(mo); mouthOpenNode.isHidden = true; headPivot.addChildNode(mouthOpenNode)

        // --- DISTINCT HAIR SILHOUETTES ---
        let cap = SCNNode(geometry: SCNSphere(radius: 0.172))
        cap.geometry?.firstMaterial = hairMat
        cap.position = v3(0, 0.036, -0.026)
        cap.scale = v3(1.03, 0.98, 1.02)
        headPivot.addChildNode(cap)

        if isDika {
            // Dika: Messy soft side-swept freelancer hair tufts!
            let tufts: [(Double, Double, Double, Double, Double, Double)] = [
                (-0.060, 0.138, 0.068, 0.056, 0.150, 0.45),
                ( 0.015, 0.148, 0.076, 0.052, 0.142, -0.25),
                ( 0.078, 0.132, 0.062, 0.048, 0.135, -0.58),
                (-0.118, 0.105, 0.040, 0.044, 0.140, 0.25),
                ( 0.118, 0.105, 0.040, 0.044, 0.140, -0.25),
            ]
            for (x, y, z, r, h, rz) in tufts {
                let n = SCNNode(geometry: SCNCapsule(capRadius: CGFloat(r), height: CGFloat(h)))
                n.geometry?.firstMaterial = hairMat
                n.position = v3(x, y, z); n.eulerAngles = v3(0.28, 0, rz); n.scale = v3(1.0, 1.0, 0.62)
                headPivot.addChildNode(n)
            }
        } else {
            // Rafi: Glossy swept-back pompadour + chunky dark sunglasses perched on forehead!
            let pomp = SCNNode(geometry: SCNCapsule(capRadius: 0.095, height: 0.22))
            pomp.geometry?.firstMaterial = hairMat
            pomp.position = v3(0.01, 0.168, 0.042)
            pomp.eulerAngles = v3(0.22, 0.0, 1.48)
            pomp.scale = v3(0.86, 1.0, 0.88)
            headPivot.addChildNode(pomp)

            let sgMat = SCNMaterial(); sgMat.lightingModel = .physicallyBased; sgMat.diffuse.contents = colorRGB(0.08, 0.08, 0.10); sgMat.roughness.contents = NSNumber(value: 0.12); sgMat.clearCoat.contents = NSNumber(value: 1.0)
            for sx in [-0.058, 0.058] {
                let lens = SCNNode(geometry: SCNBox(width: 0.068, height: 0.040, length: 0.014, chamferRadius: 0.008))
                lens.geometry?.firstMaterial = sgMat
                lens.position = v3(sx, 0.124, 0.132)
                lens.eulerAngles = v3(-0.38, sx < 0 ? -0.18 : 0.18, 0)
                headPivot.addChildNode(lens)
            }
            let bridge = SCNNode(geometry: SCNBox(width: 0.040, height: 0.010, length: 0.012, chamferRadius: 0.004))
            bridge.geometry?.firstMaterial = sgMat
            bridge.position = v3(0, 0.130, 0.136); bridge.eulerAngles = v3(-0.38, 0, 0)
            headPivot.addChildNode(bridge)
        }
    }

    func apply(pose: CafePose) {
        rootNode.position = pose.position
        rootNode.eulerAngles = v3(0, Double(deg2rad(pose.yawDeg)), 0)

        let br = sin(pose.breathPhase) * 0.010
        torsoPivot.scale = v3(1.0 + br * 0.5, 1.0 + br, 1.0 + br * 0.5)
        torsoPivot.eulerAngles = v3(Double(deg2rad(pose.torsoPitchDeg)), 0, 0)
        headPivot.eulerAngles = v3(Double(deg2rad(pose.headPitchDeg)), Double(deg2rad(pose.headYawDeg)), Double(deg2rad(pose.headRollDeg)))

        leftShoulder.eulerAngles = v3(Double(deg2rad(-pose.leftArmPitchDeg)), 0, Double(deg2rad(-max(10.0, pose.leftArmRollDeg))))
        leftElbow.eulerAngles = v3(Double(deg2rad(-max(0.0, pose.leftForearmDeg))), 0, 0)
        rightShoulder.eulerAngles = v3(Double(deg2rad(-pose.rightArmPitchDeg)), 0, Double(deg2rad(max(10.0, pose.rightArmRollDeg))))
        rightElbow.eulerAngles = v3(Double(deg2rad(-max(0.0, pose.rightForearmDeg))), 0, 0)

        var eyeScaleY = 1.0 - clamp01(pose.blinkAmount) * 0.88
        var lBrowZ = 0.0, rBrowZ = 0.0, browY = 0.046, smileScaleX = 1.0

        switch pose.emotion {
        case .fakePoliteSmile:
            lBrowZ = -0.06; rBrowZ = 0.06; browY = 0.049; smileScaleX = 1.18
        case .innerVolcanoRage:
            // Frozen awkward smile on outside, sharp V-brows & intense narrowed eyes!
            lBrowZ = -0.34; rBrowZ = 0.34; browY = 0.040; eyeScaleY *= 0.72; smileScaleX = 1.15
        case .smugBreezy:
            lBrowZ = -0.10; rBrowZ = 0.16; browY = 0.050; smileScaleX = 1.16
        case .panicFakeSweet:
            lBrowZ = 0.20; rBrowZ = -0.20; browY = 0.054; smileScaleX = 1.24
        case .deadInside:
            lBrowZ = 0.0; rBrowZ = 0.0; browY = 0.043; eyeScaleY *= 0.62; smileScaleX = 0.72
        case .coldMenace:
            lBrowZ = -0.24; rBrowZ = 0.24; browY = 0.041; eyeScaleY *= 0.78; smileScaleX = 0.70
        }

        leftEyeSocket.scale = v3(1.0, eyeScaleY, 1.0)
        rightEyeSocket.scale = v3(1.0, eyeScaleY, 1.0)
        leftEyePivot.eulerAngles = v3(Double(deg2rad(pose.eyeGazePitchDeg)), Double(deg2rad(pose.eyeGazeYawDeg)), 0)
        rightEyePivot.eulerAngles = v3(Double(deg2rad(pose.eyeGazePitchDeg)), Double(deg2rad(pose.eyeGazeYawDeg)), 0)

        leftBrow.position = v3(-0.058, browY, 0.148)
        rightBrow.position = v3(0.058, browY + pose.browTwitch * 0.008, 0.148)
        leftBrow.eulerAngles = v3(0, -0.18, lBrowZ)
        rightBrow.eulerAngles = v3(0, 0.18, rBrowZ + pose.browTwitch * 0.18)

        let open = clamp01(pose.mouthOpen)
        mouthSmileNode.scale = v3(smileScaleX * (1.0 - open * 0.25), 1.0, 1.0)
        if open > 0.06 {
            mouthOpenNode.isHidden = false
            mouthOpenNode.scale = v3(0.55 + open * 0.62, 0.25 + open * 0.95, 0.70)
        } else {
            mouthOpenNode.isHidden = true
        }
    }
}
