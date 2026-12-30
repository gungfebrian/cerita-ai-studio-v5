import Foundation
import SceneKit
import AppKit

// MARK: - V5 Matte Clay-Vinyl Character Rig (Sari 24 & Bima 25)
// - Rich balanced matte skin & matte sculpted hair (ZERO chalk-white / plastic glare!)
// - Articulated Hip -> Thigh -> Knee -> Shin -> Shoe (ZERO detached shoes when seated!)
// - Dedicated rightHandPropSocket / leftHandPropSocket inside palm+thumb (ZERO floating props!)

enum VinylEmotionV5 {
    case playfulTease
    case warmFond
    case confidentWait
    case politeStranger
    case hopeFreeze
    case heartbreak
    case puzzledStranger
    case braveResolve
}

enum HandSideV5 { case left, right }

struct VinylPoseV5 {
    var position: SCNVector3 = v3(0, 0, 0)
    var yawDeg: Double = 0.0
    var seated: Bool = false
    var footSwingDeg: Double = 0.0
    var walkPhase: Double = 0.0

    var torsoPitchDeg: Double = 0.0
    var torsoRollDeg: Double = 0.0
    var shoulderSlump: Double = 0.0

    var headYawDeg: Double = 0.0
    var headPitchDeg: Double = 0.0
    var headRollDeg: Double = 0.0

    var leftArmPitchDeg: Double = 10.0
    var leftArmRollDeg: Double = 14.0
    var leftForearmBendDeg: Double = 16.0

    var rightArmPitchDeg: Double = 10.0
    var rightArmRollDeg: Double = 14.0
    var rightForearmBendDeg: Double = 16.0

    var eyeGazeYawDeg: Double = 0.0
    var eyeGazePitchDeg: Double = 0.0
    var blinkAmount: Double = 0.0
    var mouthOpen: Double = 0.0
    var emotion: VinylEmotionV5 = .warmFond
    var catchlightIntensity: Double = 1.0
    var tearLevel: Double = 0.0
    var breathPhase: Double = 0.0
    var hairSway: Double = 0.0
}

final class DesignerVinylCharacterV5 {
    let isSari: Bool
    let rootNode = SCNNode()
    let pelvisNode = SCNNode()
    let torsoPivot = SCNNode()
    let headPivot = SCNNode()

    let leftShoulder = SCNNode()
    let leftElbow = SCNNode()
    let leftHandAnchor = SCNNode()
    let leftHandPropSocket = SCNNode()

    let rightShoulder = SCNNode()
    let rightElbow = SCNNode()
    let rightHandAnchor = SCNNode()
    let rightHandPropSocket = SCNNode()

    let chestPocketSocket = SCNNode()

    let leftHip = SCNNode()
    let leftKnee = SCNNode()
    let rightHip = SCNNode()
    let rightKnee = SCNNode()

    private let leftEyeSocket = SCNNode()
    private let rightEyeSocket = SCNNode()
    private let leftEyePivot = SCNNode()
    private let rightEyePivot = SCNNode()
    private let leftLashArc = SCNNode()
    private let rightLashArc = SCNNode()
    private let leftBrow = SCNNode()
    private let rightBrow = SCNNode()
    private let mouthSmileNode = SCNNode()
    private let mouthOpenNode = SCNNode()
    private let leftTearNode = SCNNode()
    private let rightTearNode = SCNNode()
    private var catchlightNodes: [SCNNode] = []
    private let ponytailPivot = SCNNode()

    init(isSari: Bool) {
        self.isSari = isSari
        buildCharacter()
    }

    /// Parent-links any handheld prop directly inside the palm+thumb grip so floating is 100% impossible!
    func attachProp(_ node: SCNNode, to hand: HandSideV5, localPos: SCNVector3 = v3(0, 0, 0), localEuler: SCNVector3 = v3(0, 0, 0)) {
        let socket = (hand == .left) ? leftHandPropSocket : rightHandPropSocket
        if node.parent !== socket {
            node.removeFromParentNode()
            socket.addChildNode(node)
        }
        node.position = localPos
        node.eulerAngles = localEuler
        node.isHidden = false
    }

    private func makeMatteSkinMat(texturedHead: Bool = false) -> SCNMaterial {
        let m = SCNMaterial()
        m.lightingModel = .physicallyBased
        if texturedHead {
            m.diffuse.contents = V5TextureBank.makeVinylHeadTexture(isSari: isSari)
        } else {
            m.diffuse.contents = isSari ? colorRGB(0.72, 0.50, 0.39) : colorRGB(0.65, 0.44, 0.33)
        }
        m.roughness.contents = NSNumber(value: 0.76)
        m.metalness.contents = NSNumber(value: 0.0)
        m.clearCoat.contents = NSNumber(value: 0.0)
        return m
    }

    private func makeMatteCottonMat(r: Double, g: Double, b: Double) -> SCNMaterial {
        let m = SCNMaterial()
        m.lightingModel = .physicallyBased
        m.diffuse.contents = V5TextureBank.makeFabricTexture(r: r, g: g, b: b, weaveStrength: 0.065)
        m.roughness.contents = NSNumber(value: 0.92)
        m.metalness.contents = NSNumber(value: 0.0)
        return m
    }

    private func makeMatteHairMat() -> SCNMaterial {
        let m = SCNMaterial()
        m.lightingModel = .physicallyBased
        m.diffuse.contents = isSari ? colorRGB(0.13, 0.09, 0.08) : colorRGB(0.12, 0.08, 0.07)
        m.roughness.contents = NSNumber(value: 0.82)
        m.metalness.contents = NSNumber(value: 0.0)
        m.clearCoat.contents = NSNumber(value: 0.0)
        return m
    }

    private func buildCharacter() {
        let skinMat = makeMatteSkinMat(texturedHead: false)
        let headSkinMat = makeMatteSkinMat(texturedHead: true)
        let hairMat = makeMatteHairMat()
        let shirtMat = isSari
            ? makeMatteCottonMat(r: 0.30, g: 0.40, b: 0.56)
            : makeMatteCottonMat(r: 0.66, g: 0.32, b: 0.21)
        let pantsMat = isSari
            ? makeMatteCottonMat(r: 0.19, g: 0.23, b: 0.30)
            : makeMatteCottonMat(r: 0.36, g: 0.32, b: 0.25)
        let shoeMat = SCNMaterial()
        shoeMat.lightingModel = .physicallyBased
        shoeMat.diffuse.contents = isSari ? colorRGB(0.18, 0.20, 0.25) : colorRGB(0.30, 0.22, 0.17)
        shoeMat.roughness.contents = NSNumber(value: 0.68)

        pelvisNode.position = v3(0, 0.27, 0)
        rootNode.addChildNode(pelvisNode)

        // Hip pelvis bridge so thighs NEVER look detached from torso when seated!
        let hipBridge = SCNNode(geometry: SCNSphere(radius: 0.098))
        hipBridge.geometry?.firstMaterial = pantsMat
        hipBridge.scale = v3(1.15, 0.72, 0.92)
        hipBridge.position = v3(0, -0.01, 0)
        pelvisNode.addChildNode(hipBridge)

        // --- ARTICULATED LEGS (Hip -> Thigh -> Knee -> Shin -> Shoe) ---
        for (isLeft, hip, knee) in [(true, leftHip, leftKnee), (false, rightHip, rightKnee)] {
            hip.position = v3(isLeft ? -0.056 : 0.056, -0.01, 0.0)
            pelvisNode.addChildNode(hip)

            let thighGeo = SCNCapsule(capRadius: 0.044, height: 0.145)
            thighGeo.radialSegmentCount = 24
            thighGeo.firstMaterial = pantsMat
            let thighNode = SCNNode(geometry: thighGeo)
            thighNode.position = v3(0, -0.062, 0)
            thighNode.castsShadow = true
            hip.addChildNode(thighNode)

            knee.position = v3(0, -0.125, 0)
            hip.addChildNode(knee)

            let shinGeo = SCNCapsule(capRadius: 0.041, height: 0.138)
            shinGeo.radialSegmentCount = 24
            shinGeo.firstMaterial = pantsMat
            let shinNode = SCNNode(geometry: shinGeo)
            shinNode.position = v3(0, -0.062, 0)
            shinNode.castsShadow = true
            knee.addChildNode(shinNode)

            let shoe = SCNNode(geometry: SCNCapsule(capRadius: 0.040, height: 0.130))
            shoe.geometry?.firstMaterial = shoeMat
            shoe.eulerAngles = v3(Double.pi * 0.5, 0, 0)
            shoe.position = v3(0, -0.132, 0.024)
            shoe.scale = v3(1.06, 1.0, 0.78)
            shoe.castsShadow = true
            knee.addChildNode(shoe)
        }

        // --- SCULPTED TORSO ---
        torsoPivot.position = v3(0, 0.02, 0)
        pelvisNode.addChildNode(torsoPivot)

        let torsoGeo = makeSculptedTorso(
            topRx: isSari ? 0.102 : 0.108, topRz: 0.082,
            botRx: isSari ? 0.128 : 0.126, botRz: 0.098,
            height: 0.275, material: shirtMat
        )
        let torsoMesh = SCNNode(geometry: torsoGeo)
        torsoMesh.position = v3(0, 0.135, 0)
        torsoMesh.castsShadow = true
        torsoPivot.addChildNode(torsoMesh)

        for side in [-1.0, 1.0] {
            let flap = SCNNode(geometry: SCNBox(width: 0.052, height: 0.032, length: 0.012, chamferRadius: 0.005))
            flap.geometry?.firstMaterial = shirtMat
            flap.position = v3(side * 0.032, 0.254, 0.058)
            flap.eulerAngles = v3(0.32, -side * 0.30, side * 0.24)
            torsoPivot.addChildNode(flap)
        }

        let btnMat = SCNMaterial()
        btnMat.lightingModel = .physicallyBased
        btnMat.diffuse.contents = isSari ? colorRGB(0.18, 0.24, 0.34) : colorRGB(0.38, 0.18, 0.12)
        btnMat.roughness.contents = NSNumber(value: 0.55)
        for bi in 0..<3 {
            let bNode = SCNNode(geometry: SCNSphere(radius: 0.0075))
            bNode.geometry?.firstMaterial = btnMat
            bNode.position = v3(0.0, 0.205 - Double(bi) * 0.050, 0.088 + Double(bi) * 0.003)
            bNode.scale = v3(1.0, 1.0, 0.40)
            torsoPivot.addChildNode(bNode)
        }

        let pocket = SCNNode(geometry: SCNBox(width: 0.054, height: 0.058, length: 0.010, chamferRadius: 0.004))
        pocket.geometry?.firstMaterial = shirtMat
        pocket.position = v3(0.048, 0.168, 0.084)
        pocket.eulerAngles = v3(-0.08, 0.26, 0.0)
        torsoPivot.addChildNode(pocket)

        chestPocketSocket.position = v3(0.050, 0.198, 0.090)
        chestPocketSocket.eulerAngles = v3(-0.06, 0.24, 0.0)
        torsoPivot.addChildNode(chestPocketSocket)

        if isSari {
            let patchMat = makeMatteCottonMat(r: 0.76, g: 0.40, b: 0.20)
            let patch = SCNNode(geometry: SCNBox(width: 0.050, height: 0.042, length: 0.014, chamferRadius: 0.005))
            patch.geometry?.firstMaterial = patchMat
            patch.position = v3(-0.095, 0.220, 0.030)
            patch.eulerAngles = v3(0.18, -0.58, 0.35)
            torsoPivot.addChildNode(patch)
        }

        // --- NECK ---
        let neck = SCNNode(geometry: SCNCylinder(radius: 0.034, height: 0.055))
        neck.geometry?.firstMaterial = skinMat
        neck.position = v3(0, 0.278, 0.005)
        torsoPivot.addChildNode(neck)

        // --- ARMS & PARENT-LINKABLE PALM+THUMB PROP SOCKETS ---
        for (isLeft, shoulder, elbow, handAnchor, propSocket) in [
            (true, leftShoulder, leftElbow, leftHandAnchor, leftHandPropSocket),
            (false, rightShoulder, rightElbow, rightHandAnchor, rightHandPropSocket)
        ] {
            shoulder.position = v3(isLeft ? -0.122 : 0.122, 0.228, 0.006)
            torsoPivot.addChildNode(shoulder)

            let upNode = SCNNode(geometry: SCNCapsule(capRadius: 0.038, height: 0.128))
            upNode.geometry?.firstMaterial = shirtMat
            upNode.position = v3(0, -0.052, 0)
            upNode.castsShadow = true
            shoulder.addChildNode(upNode)

            let cuff = SCNNode(geometry: SCNTorus(ringRadius: 0.034, pipeRadius: 0.010))
            cuff.geometry?.firstMaterial = shirtMat
            cuff.position = v3(0, -0.104, 0)
            shoulder.addChildNode(cuff)

            elbow.position = v3(0, -0.106, 0)
            shoulder.addChildNode(elbow)

            let foreNode = SCNNode(geometry: SCNCapsule(capRadius: 0.029, height: 0.116))
            foreNode.geometry?.firstMaterial = isSari ? shirtMat : skinMat
            foreNode.position = v3(0, -0.050, 0)
            foreNode.castsShadow = true
            elbow.addChildNode(foreNode)

            handAnchor.position = v3(0, -0.110, 0.004)
            elbow.addChildNode(handAnchor)

            let palm = SCNNode(geometry: SCNSphere(radius: 0.032))
            palm.geometry?.firstMaterial = skinMat
            palm.scale = v3(0.95, 1.10, 0.78)
            palm.castsShadow = true
            handAnchor.addChildNode(palm)

            let thumb = SCNNode(geometry: SCNCapsule(capRadius: 0.0125, height: 0.042))
            thumb.geometry?.firstMaterial = skinMat
            thumb.position = v3(isLeft ? 0.022 : -0.022, 0.002, 0.016)
            thumb.eulerAngles = v3(0.45, 0.0, isLeft ? -0.58 : 0.58)
            handAnchor.addChildNode(thumb)

            // Prop socket nestled right inside the palm + thumb pinch!
            propSocket.position = v3(isLeft ? 0.010 : -0.010, -0.006, 0.020)
            handAnchor.addChildNode(propSocket)
        }

        // --- SCULPTED ORGANIC OVOID HEAD ---
        headPivot.position = v3(0, 0.445, 0.008)
        torsoPivot.addChildNode(headPivot)

        let headGeo = makeSculptedOvoidHead(rx: 0.165, ry: 0.160, rz: 0.156, material: headSkinMat)
        let headMesh = SCNNode(geometry: headGeo)
        headMesh.castsShadow = true
        headPivot.addChildNode(headMesh)

        for side in [-1.0, 1.0] {
            let ear = SCNNode(geometry: SCNSphere(radius: 0.034))
            ear.geometry?.firstMaterial = skinMat
            ear.position = v3(side * 0.158, -0.016, -0.008)
            ear.scale = v3(0.62, 1.04, 0.85)
            headPivot.addChildNode(ear)
        }

        let nose = SCNNode(geometry: SCNSphere(radius: 0.017))
        nose.geometry?.firstMaterial = skinMat
        nose.position = v3(0.0, -0.032, 0.157)
        nose.scale = v3(1.12, 0.82, 0.72)
        headPivot.addChildNode(nose)

        // --- EXPRESSIVE GLOSSY EYES (only eyes have glossy coat!) ---
        let scleraMat = SCNMaterial()
        scleraMat.lightingModel = .physicallyBased
        scleraMat.diffuse.contents = colorRGB(0.92, 0.91, 0.88)
        scleraMat.roughness.contents = NSNumber(value: 0.16)
        scleraMat.clearCoat.contents = NSNumber(value: 0.85)

        let irisMat = SCNMaterial()
        irisMat.lightingModel = .physicallyBased
        irisMat.diffuse.contents = colorRGB(0.22, 0.12, 0.06)
        irisMat.roughness.contents = NSNumber(value: 0.06)
        irisMat.clearCoat.contents = NSNumber(value: 1.0)

        let pupilMat = SCNMaterial()
        pupilMat.lightingModel = .constant
        pupilMat.diffuse.contents = colorRGB(0.03, 0.02, 0.02)

        let catchMat = SCNMaterial()
        catchMat.lightingModel = .constant
        catchMat.diffuse.contents = colorRGB(0.98, 0.98, 0.95)

        let lashMat = SCNMaterial()
        lashMat.lightingModel = .physicallyBased
        lashMat.diffuse.contents = colorRGB(0.09, 0.06, 0.05)
        lashMat.roughness.contents = NSNumber(value: 0.55)

        let tearMat = SCNMaterial()
        tearMat.lightingModel = .physicallyBased
        tearMat.diffuse.contents = colorRGB(0.84, 0.94, 1.0, 0.86)
        tearMat.roughness.contents = NSNumber(value: 0.03)
        tearMat.clearCoat.contents = NSNumber(value: 1.0)

        for (isLeft, eyeSocket, eyePivot, lashArc, tearNode) in [
            (true, leftEyeSocket, leftEyePivot, leftLashArc, leftTearNode),
            (false, rightEyeSocket, rightEyePivot, rightLashArc, rightTearNode)
        ] {
            eyeSocket.position = v3(isLeft ? -0.058 : 0.058, -0.008, 0.138)
            eyeSocket.eulerAngles = v3(0, isLeft ? -0.24 : 0.24, 0)
            headPivot.addChildNode(eyeSocket)
            eyeSocket.addChildNode(eyePivot)

            let scNode = SCNNode(geometry: SCNSphere(radius: 0.035))
            scNode.geometry?.firstMaterial = scleraMat; scNode.scale = v3(1.02, 1.08, 0.62)
            eyePivot.addChildNode(scNode)

            let irNode = SCNNode(geometry: SCNSphere(radius: 0.0275))
            irNode.geometry?.firstMaterial = irisMat; irNode.position = v3(0, -0.001, 0.0075); irNode.scale = v3(1.0, 1.06, 0.60)
            eyePivot.addChildNode(irNode)

            let puNode = SCNNode(geometry: SCNSphere(radius: 0.0165))
            puNode.geometry?.firstMaterial = pupilMat; puNode.position = v3(0, -0.001, 0.0145); puNode.scale = v3(1.0, 1.04, 0.52)
            eyePivot.addChildNode(puNode)

            let cl1 = SCNNode(geometry: SCNSphere(radius: 0.0078))
            cl1.geometry?.firstMaterial = catchMat; cl1.position = v3(-0.0095, 0.010, 0.0235); cl1.scale = v3(1, 1, 0.35)
            eyePivot.addChildNode(cl1); catchlightNodes.append(cl1)

            let cl2 = SCNNode(geometry: SCNSphere(radius: 0.0038))
            cl2.geometry?.firstMaterial = catchMat; cl2.position = v3(0.0090, -0.0085, 0.0235); cl2.scale = v3(1, 1, 0.35)
            eyePivot.addChildNode(cl2); catchlightNodes.append(cl2)

            let lash = SCNNode(geometry: SCNCapsule(capRadius: isSari ? 0.0044 : 0.0034, height: 0.056))
            lash.geometry?.firstMaterial = lashMat
            lash.position = v3(0, 0.031, 0.014)
            lash.eulerAngles = v3(0.12, 0, Double.pi * 0.5 + (isLeft ? 0.08 : -0.08))
            lashArc.addChildNode(lash); eyeSocket.addChildNode(lashArc)

            let tBead = SCNNode(geometry: SCNSphere(radius: 0.0052))
            tBead.geometry?.firstMaterial = tearMat; tBead.position = v3(0, -0.029, 0.019); tBead.scale = v3(2.9, 0.72, 0.70)
            tearNode.addChildNode(tBead)
            let drop = SCNNode(geometry: SCNSphere(radius: 0.0048))
            drop.geometry?.firstMaterial = tearMat; drop.position = v3(isLeft ? -0.014 : 0.014, -0.036, 0.018); drop.scale = v3(0.85, 1.40, 0.75)
            tearNode.addChildNode(drop)
            tearNode.opacity = 0.0
            eyeSocket.addChildNode(tearNode)
        }

        for (isLeft, brow) in [(true, leftBrow), (false, rightBrow)] {
            brow.position = v3(isLeft ? -0.058 : 0.058, 0.044, 0.148)
            let bMesh = SCNNode(geometry: SCNCapsule(capRadius: isSari ? 0.0058 : 0.0076, height: 0.052))
            bMesh.geometry?.firstMaterial = hairMat
            bMesh.eulerAngles = v3(0, 0, Double.pi * 0.5); bMesh.scale = v3(1, 1, 0.48)
            brow.addChildNode(bMesh); headPivot.addChildNode(brow)
        }

        if !isSari {
            let moleMat = SCNMaterial(); moleMat.lightingModel = .physicallyBased; moleMat.diffuse.contents = colorRGB(0.18, 0.11, 0.08)
            let mole = SCNNode(geometry: SCNSphere(radius: 0.0046)); mole.geometry?.firstMaterial = moleMat
            mole.position = v3(0.084, 0.062, 0.136); headPivot.addChildNode(mole)
        }

        let mouthLineMat = SCNMaterial(); mouthLineMat.lightingModel = .physicallyBased; mouthLineMat.diffuse.contents = colorRGB(0.48, 0.24, 0.20); mouthLineMat.roughness.contents = NSNumber(value: 0.65)
        let mouthInnerMat = SCNMaterial(); mouthInnerMat.lightingModel = .physicallyBased; mouthInnerMat.diffuse.contents = colorRGB(0.40, 0.14, 0.15); mouthInnerMat.roughness.contents = NSNumber(value: 0.55)

        mouthSmileNode.position = v3(0, -0.074, 0.143)
        let smMesh = SCNNode(geometry: SCNCapsule(capRadius: 0.0036, height: 0.042))
        smMesh.geometry?.firstMaterial = mouthLineMat; smMesh.eulerAngles = v3(0, 0, Double.pi * 0.5); smMesh.scale = v3(1, 1, 0.45)
        mouthSmileNode.addChildNode(smMesh); headPivot.addChildNode(mouthSmileNode)

        mouthOpenNode.position = v3(0, -0.076, 0.140)
        let moMesh = SCNNode(geometry: SCNSphere(radius: 0.018))
        moMesh.geometry?.firstMaterial = mouthInnerMat; moMesh.scale = v3(1.12, 0.72, 0.36)
        mouthOpenNode.addChildNode(moMesh); mouthOpenNode.isHidden = true; headPivot.addChildNode(mouthOpenNode)

        buildSculptedHair(hairMat: hairMat)
    }

    private func buildSculptedHair(hairMat: SCNMaterial) {
        let cap = SCNNode(geometry: SCNSphere(radius: 0.172))
        cap.geometry?.firstMaterial = hairMat; cap.position = v3(0, 0.036, -0.024); cap.scale = v3(1.03, 0.98, 1.02)
        headPivot.addChildNode(cap)

        if isSari {
            let bangR = SCNNode(geometry: SCNSphere(radius: 0.112)); bangR.geometry?.firstMaterial = hairMat
            bangR.position = v3(0.074, 0.126, 0.056); bangR.scale = v3(1.04, 0.58, 0.84); bangR.eulerAngles = v3(0.14, 0.25, -0.34)
            headPivot.addChildNode(bangR)

            let bangL = SCNNode(geometry: SCNSphere(radius: 0.124)); bangL.geometry?.firstMaterial = hairMat
            bangL.position = v3(-0.058, 0.128, 0.058); bangL.scale = v3(1.10, 0.58, 0.86); bangL.eulerAngles = v3(0.14, -0.22, 0.28)
            headPivot.addChildNode(bangL)

            for side in [-1.0, 1.0] {
                let lock = SCNNode(geometry: SCNCapsule(capRadius: 0.042, height: 0.175)); lock.geometry?.firstMaterial = hairMat
                lock.position = v3(side * 0.138, 0.015, 0.020); lock.eulerAngles = v3(0.06, 0, side * 0.16); lock.scale = v3(0.80, 1, 0.72)
                headPivot.addChildNode(lock)
            }

            ponytailPivot.position = v3(-0.032, -0.052, -0.155); headPivot.addChildNode(ponytailPivot)
            let tieMat = SCNMaterial(); tieMat.lightingModel = .physicallyBased; tieMat.diffuse.contents = colorRGB(0.76, 0.38, 0.18); tieMat.roughness.contents = NSNumber(value: 0.75)
            let tie = SCNNode(geometry: SCNTorus(ringRadius: 0.030, pipeRadius: 0.010)); tie.geometry?.firstMaterial = tieMat; tie.eulerAngles = v3(0.9, 0.2, 0)
            ponytailPivot.addChildNode(tie)

            let t1 = SCNNode(geometry: SCNCapsule(capRadius: 0.046, height: 0.165)); t1.geometry?.firstMaterial = hairMat
            t1.position = v3(-0.022, -0.072, -0.036); t1.eulerAngles = v3(-0.40, 0, -0.22); t1.castsShadow = true; ponytailPivot.addChildNode(t1)
            let t2 = SCNNode(geometry: SCNCapsule(capRadius: 0.032, height: 0.110)); t2.geometry?.firstMaterial = hairMat
            t2.position = v3(-0.044, -0.130, -0.048); t2.eulerAngles = v3(-0.20, 0, -0.32); ponytailPivot.addChildNode(t2)
        } else {
            let fw = SCNNode(geometry: SCNSphere(radius: 0.124)); fw.geometry?.firstMaterial = hairMat
            fw.position = v3(0, 0.136, 0.048); fw.scale = v3(1.16, 0.56, 0.86); headPivot.addChildNode(fw)
            let curls: [(Double, Double, Double, Double, Double)] = [
                (0, 0.180, 0.068, 0.052, 1.25), (-0.068, 0.168, 0.076, 0.048, 1.18), (0.068, 0.172, 0.072, 0.050, 1.22),
                (-0.120, 0.126, 0.052, 0.044, 1.10), (0.120, 0.128, 0.050, 0.044, 1.10), (-0.036, 0.150, 0.106, 0.038, 1.20),
                (0.042, 0.154, 0.102, 0.040, 1.20), (-0.090, 0.136, 0.088, 0.036, 1.15), (0.094, 0.134, 0.086, 0.036, 1.15),
                (0, 0.194, -0.012, 0.054, 1.25), (-0.082, 0.176, -0.028, 0.050, 1.15), (0.082, 0.178, -0.030, 0.050, 1.15),
                (-0.140, 0.068, 0.008, 0.038, 0.90), (0.140, 0.068, 0.008, 0.038, 0.90)
            ]
            for (x, y, z, r, sx) in curls {
                let n = SCNNode(geometry: SCNSphere(radius: CGFloat(r))); n.geometry?.firstMaterial = hairMat
                n.position = v3(x, y, z); n.scale = v3(sx, 0.78, 0.95); headPivot.addChildNode(n)
            }
        }
    }

    func apply(pose: VinylPoseV5) {
        rootNode.position = pose.position
        rootNode.eulerAngles = v3(0, Double(deg2rad(pose.yawDeg)), 0)

        let breath = sin(pose.breathPhase) * 0.010
        let slumpDrop = pose.shoulderSlump * 0.022
        pelvisNode.position = v3(0, pose.seated ? 0.24 : 0.27, 0)

        if pose.seated {
            // Properly articulated seated legs: thigh forward (-84°), shin down (+82°) — ZERO floating shoes!
            let swing = Double(deg2rad(pose.footSwingDeg))
            leftHip.eulerAngles = v3(-1.46, 0.05, 0)
            leftKnee.eulerAngles = v3(1.42 + swing, 0, 0)
            rightHip.eulerAngles = v3(-1.46, -0.05, 0)
            rightKnee.eulerAngles = v3(1.42 - swing * 0.8, 0, 0)
        } else {
            let ws = sin(pose.walkPhase) * 0.34
            leftHip.eulerAngles = v3(ws, 0, 0)
            leftKnee.eulerAngles = v3(max(0.0, -ws * 0.6), 0, 0)
            rightHip.eulerAngles = v3(-ws, 0, 0)
            rightKnee.eulerAngles = v3(max(0.0, ws * 0.6), 0, 0)
        }

        torsoPivot.position = v3(0, 0.02 - slumpDrop, 0)
        torsoPivot.scale = v3(1.0 + breath * 0.5, 1.0 + breath, 1.0 + breath * 0.6)
        torsoPivot.eulerAngles = v3(Double(deg2rad(pose.torsoPitchDeg + pose.shoulderSlump * 6.5)), 0, Double(deg2rad(pose.torsoRollDeg)))

        headPivot.position = v3(0, 0.445 - slumpDrop * 0.4, 0.008)
        headPivot.eulerAngles = v3(Double(deg2rad(pose.headPitchDeg)), Double(deg2rad(pose.headYawDeg)), Double(deg2rad(pose.headRollDeg)))

        let lRoll = max(10.0, pose.leftArmRollDeg), rRoll = max(10.0, pose.rightArmRollDeg)
        leftShoulder.eulerAngles = v3(Double(deg2rad(-pose.leftArmPitchDeg)), 0, Double(deg2rad(-lRoll)))
        leftElbow.eulerAngles = v3(Double(deg2rad(-max(0.0, pose.leftForearmBendDeg))), 0, 0)
        rightShoulder.eulerAngles = v3(Double(deg2rad(-pose.rightArmPitchDeg)), 0, Double(deg2rad(rRoll)))
        rightElbow.eulerAngles = v3(Double(deg2rad(-max(0.0, pose.rightForearmBendDeg))), 0, 0)

        let eyeOpenY = 1.0 - clamp01(pose.blinkAmount) * 0.88
        leftEyeSocket.scale = v3(1.0, eyeOpenY, 1.0); rightEyeSocket.scale = v3(1.0, eyeOpenY, 1.0)

        let ey = Double(deg2rad(clamp(pose.eyeGazeYawDeg, -14, 14)))
        let ep = Double(deg2rad(clamp(pose.eyeGazePitchDeg, -10, 10)))
        leftEyePivot.eulerAngles = v3(ep, ey, 0); rightEyePivot.eulerAngles = v3(ep, ey, 0)

        let clScale = clamp(pose.catchlightIntensity, 0.28, 1.0)
        for cl in catchlightNodes { cl.opacity = CGFloat(clamp01(pose.catchlightIntensity)); cl.scale = v3(clScale, clScale, 0.40) }
        leftTearNode.opacity = CGFloat(clamp01(pose.tearLevel)); rightTearNode.opacity = CGFloat(clamp01(pose.tearLevel))

        var lBrowZ = 0.0, rBrowZ = 0.0, browY = 0.044, smileY = -0.074, smileScaleX = 1.0
        switch pose.emotion {
        case .playfulTease:    lBrowZ = -0.10; rBrowZ = 0.16; browY = 0.049; smileY = -0.072; smileScaleX = 1.15
        case .warmFond:        lBrowZ = -0.06; rBrowZ = 0.06; browY = 0.047; smileY = -0.073; smileScaleX = 1.08
        case .confidentWait:   lBrowZ = -0.04; rBrowZ = 0.04; browY = 0.046; smileY = -0.074; smileScaleX = 0.98
        case .politeStranger:  lBrowZ = 0.00; rBrowZ = 0.00; browY = 0.045; smileY = -0.076; smileScaleX = 0.70
        case .hopeFreeze:      lBrowZ = 0.12; rBrowZ = -0.12; browY = 0.050; smileY = -0.076; smileScaleX = 0.65
        case .heartbreak:      lBrowZ = 0.30; rBrowZ = -0.30; browY = 0.047; smileY = -0.079; smileScaleX = 0.76
        case .puzzledStranger: lBrowZ = 0.16; rBrowZ = -0.08; browY = 0.048; smileY = -0.076; smileScaleX = 0.66
        case .braveResolve:    lBrowZ = -0.14; rBrowZ = 0.14; browY = 0.043; smileY = -0.075; smileScaleX = 0.85
        }
        leftBrow.position = v3(-0.058, browY, 0.148); rightBrow.position = v3(0.058, browY, 0.148)
        leftBrow.eulerAngles = v3(0, -0.18, lBrowZ); rightBrow.eulerAngles = v3(0, 0.18, rBrowZ)

        let open = clamp01(pose.mouthOpen)
        mouthSmileNode.position = v3(0, smileY, 0.143); mouthSmileNode.scale = v3(smileScaleX * (1.0 - open * 0.25), 1, 1)
        if open > 0.06 {
            mouthOpenNode.isHidden = false; mouthOpenNode.position = v3(0, smileY - 0.002, 0.140)
            mouthOpenNode.scale = v3(0.55 + open * 0.60, 0.25 + open * 0.95, 0.70)
        } else { mouthOpenNode.isHidden = true }

        if isSari { ponytailPivot.eulerAngles = v3(0.05, 0, pose.hairSway * 0.16 - Double(deg2rad(pose.headRollDeg)) * 0.45) }
    }
}
