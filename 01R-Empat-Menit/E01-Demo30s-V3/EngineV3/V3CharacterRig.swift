import Foundation
import SceneKit
import AppKit

// MARK: - Coastal Designer-Vinyl 3D Character Rig (Sari 24 & Bima 25)
// Authentic Pop Mart / Nendoroid-Scale x Tactile Clay-Vinyl (~2.95 heads tall)
// Verified outward-normal ovoid head, sleek recessed glossy eyes (ZERO boxy eyelid bricks!),
// seamless sculpted hair & curls, soft airbrushed rosy cheeks, glistening 3D tears!

enum VinylEmotion {
    case playfulTease
    case warmFond
    case confidentWait
    case politeStranger
    case hopeFreeze
    case heartbreak
    case puzzledStranger
}

struct VinylPose {
    var position: SCNVector3 = v3(0, 0, 0)
    var yawDeg: Double = 0.0
    var seated: Bool = false
    var footSwingDeg: Double = 0.0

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
    var emotion: VinylEmotion = .warmFond
    var catchlightIntensity: Double = 1.0
    var tearLevel: Double = 0.0
    var breathPhase: Double = 0.0
    var hairSway: Double = 0.0
}

final class DesignerVinylCharacter {
    let isSari: Bool
    let rootNode = SCNNode()
    let pelvisNode = SCNNode()
    let torsoPivot = SCNNode()
    let headPivot = SCNNode()

    let leftShoulder = SCNNode()
    let leftElbow = SCNNode()
    let leftHandAnchor = SCNNode()
    let rightShoulder = SCNNode()
    let rightElbow = SCNNode()
    let rightHandAnchor = SCNNode()

    let leftHip = SCNNode()
    let rightHip = SCNNode()

    // Sleek 3D facial rigs (NO boxy eyelid bricks!)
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
    let pocketEnvelopeNode = SCNNode()

    init(isSari: Bool) {
        self.isSari = isSari
        buildCharacter()
    }

    private func makeVinylSkinMat(texturedHead: Bool = false) -> SCNMaterial {
        let m = SCNMaterial()
        m.lightingModel = .physicallyBased
        if texturedHead {
            m.diffuse.contents = V3TextureBank.makeVinylHeadTexture(isSari: isSari)
        } else {
            m.diffuse.contents = isSari ? colorRGB(0.85, 0.63, 0.48) : colorRGB(0.80, 0.57, 0.42)
        }
        m.roughness.contents = NSNumber(value: 0.48)
        m.metalness.contents = NSNumber(value: 0.0)
        m.clearCoat.contents = NSNumber(value: 0.08)
        m.clearCoatRoughness.contents = NSNumber(value: 0.42)
        return m
    }

    private func makeMatteCottonMat(r: Double, g: Double, b: Double) -> SCNMaterial {
        let m = SCNMaterial()
        m.lightingModel = .physicallyBased
        m.diffuse.contents = V3TextureBank.makeFabricTexture(r: r, g: g, b: b, weaveStrength: 0.065)
        m.roughness.contents = NSNumber(value: 0.90)
        m.metalness.contents = NSNumber(value: 0.0)
        return m
    }

    private func makeHairMat() -> SCNMaterial {
        let m = SCNMaterial()
        m.lightingModel = .physicallyBased
        m.diffuse.contents = isSari ? colorRGB(0.18, 0.13, 0.11) : colorRGB(0.17, 0.12, 0.10)
        m.roughness.contents = NSNumber(value: 0.54)
        m.metalness.contents = NSNumber(value: 0.0)
        m.clearCoat.contents = NSNumber(value: 0.12)
        m.clearCoatRoughness.contents = NSNumber(value: 0.48)
        return m
    }

    private func buildCharacter() {
        let skinMat = makeVinylSkinMat(texturedHead: false)
        let headSkinMat = makeVinylSkinMat(texturedHead: true)
        let hairMat = makeHairMat()
        let shirtMat = isSari
            ? makeMatteCottonMat(r: 0.34, g: 0.44, b: 0.58)
            : makeMatteCottonMat(r: 0.70, g: 0.35, b: 0.23)
        let pantsMat = isSari
            ? makeMatteCottonMat(r: 0.21, g: 0.25, b: 0.32)
            : makeMatteCottonMat(r: 0.40, g: 0.36, b: 0.28)
        let shoeMat = SCNMaterial()
        shoeMat.lightingModel = .physicallyBased
        shoeMat.diffuse.contents = isSari ? colorRGB(0.20, 0.22, 0.27) : colorRGB(0.34, 0.25, 0.19)
        shoeMat.roughness.contents = NSNumber(value: 0.58)

        pelvisNode.position = v3(0, 0.27, 0)
        rootNode.addChildNode(pelvisNode)

        // --- LEGS & SHOES ---
        for (isLeft, hip) in [(true, leftHip), (false, rightHip)] {
            hip.position = v3(isLeft ? -0.056 : 0.056, 0.0, 0.0)
            pelvisNode.addChildNode(hip)

            let legGeo = SCNCapsule(capRadius: 0.044, height: 0.24)
            legGeo.radialSegmentCount = 24
            legGeo.firstMaterial = pantsMat
            let legNode = SCNNode(geometry: legGeo)
            legNode.position = v3(0, -0.115, 0)
            legNode.castsShadow = true
            hip.addChildNode(legNode)

            let cuff = SCNNode(geometry: SCNCylinder(radius: 0.047, height: 0.020))
            cuff.geometry?.firstMaterial = pantsMat
            cuff.position = v3(0, -0.205, 0)
            hip.addChildNode(cuff)

            let shoe = SCNNode(geometry: SCNCapsule(capRadius: 0.041, height: 0.132))
            shoe.geometry?.firstMaterial = shoeMat
            shoe.eulerAngles = v3(Double.pi * 0.5, 0, 0)
            shoe.position = v3(0, -0.238, 0.024)
            shoe.scale = v3(1.06, 1.0, 0.78)
            shoe.castsShadow = true
            hip.addChildNode(shoe)
        }

        // --- SCULPTED TORSO & SHIRT DETAILS ---
        torsoPivot.position = v3(0, 0.02, 0)
        pelvisNode.addChildNode(torsoPivot)

        let torsoGeo = makeSculptedTorso(
            topRx: isSari ? 0.102 : 0.108,
            topRz: 0.082,
            botRx: isSari ? 0.128 : 0.126,
            botRz: 0.098,
            height: 0.275,
            material: shirtMat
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
        btnMat.diffuse.contents = isSari ? colorRGB(0.20, 0.26, 0.35) : colorRGB(0.42, 0.20, 0.14)
        btnMat.roughness.contents = NSNumber(value: 0.50)
        for bi in 0..<3 {
            let bNode = SCNNode(geometry: SCNSphere(radius: 0.0075))
            bNode.geometry?.firstMaterial = btnMat
            bNode.position = v3(0.0, 0.205 - Double(bi) * 0.050, 0.088 + Double(bi) * 0.003)
            bNode.scale = v3(1.0, 1.0, 0.40)
            torsoPivot.addChildNode(bNode)
        }

        let pocket = SCNNode(geometry: SCNBox(width: 0.052, height: 0.056, length: 0.010, chamferRadius: 0.004))
        pocket.geometry?.firstMaterial = shirtMat
        pocket.position = v3(0.048, 0.168, 0.084)
        pocket.eulerAngles = v3(-0.08, 0.26, 0.0)
        torsoPivot.addChildNode(pocket)

        if !isSari {
            let envMat = SCNMaterial()
            envMat.lightingModel = .physicallyBased
            envMat.diffuse.contents = colorRGB(0.92, 0.86, 0.72)
            envMat.roughness.contents = NSNumber(value: 0.85)
            let env = SCNNode(geometry: SCNBox(width: 0.042, height: 0.034, length: 0.005, chamferRadius: 0.001))
            env.geometry?.firstMaterial = envMat
            env.position = v3(0.048, 0.194, 0.082)
            env.eulerAngles = v3(-0.08, 0.26, -0.08)
            pocketEnvelopeNode.addChildNode(env)
            torsoPivot.addChildNode(pocketEnvelopeNode)
        } else {
            let patchMat = makeMatteCottonMat(r: 0.76, g: 0.40, b: 0.22)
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

        // --- ARMS & ANTI-CLIPPING ROUNDED MITTEN+THUMB HANDS ---
        for (isLeft, shoulder, elbow, handAnchor) in [
            (true, leftShoulder, leftElbow, leftHandAnchor),
            (false, rightShoulder, rightElbow, rightHandAnchor)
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
            thumb.position = v3(isLeft ? 0.023 : -0.023, 0.005, 0.015)
            thumb.eulerAngles = v3(0.45, 0.0, isLeft ? -0.58 : 0.58)
            handAnchor.addChildNode(thumb)
        }

        // --- VERIFIED OUTWARD-NORMAL SCULPTED ORGANIC OVOID HEAD ---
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

        // Cute small button nose blended seamlessly into ovoid face
        let nose = SCNNode(geometry: SCNSphere(radius: 0.017))
        nose.geometry?.firstMaterial = skinMat
        nose.position = v3(0.0, -0.032, 0.157)
        nose.scale = v3(1.12, 0.82, 0.72)
        headPivot.addChildNode(nose)

        // --- BIG ADORABLE POP-MART GLOSSY 3D EYES + CURVED LASHES + TEARS ---
        let scleraMat = SCNMaterial()
        scleraMat.lightingModel = .physicallyBased
        scleraMat.diffuse.contents = colorRGB(0.96, 0.95, 0.92)
        scleraMat.roughness.contents = NSNumber(value: 0.14)
        scleraMat.clearCoat.contents = NSNumber(value: 0.9)

        let irisMat = SCNMaterial()
        irisMat.lightingModel = .physicallyBased
        irisMat.diffuse.contents = colorRGB(0.24, 0.13, 0.07)
        irisMat.roughness.contents = NSNumber(value: 0.05)
        irisMat.clearCoat.contents = NSNumber(value: 1.0)

        let pupilMat = SCNMaterial()
        pupilMat.lightingModel = .constant
        pupilMat.diffuse.contents = colorRGB(0.04, 0.02, 0.02)

        let catchMat = SCNMaterial()
        catchMat.lightingModel = .constant
        catchMat.diffuse.contents = colorRGB(1.0, 0.99, 0.96)

        let lashMat = SCNMaterial()
        lashMat.lightingModel = .physicallyBased
        lashMat.diffuse.contents = colorRGB(0.10, 0.07, 0.06)
        lashMat.roughness.contents = NSNumber(value: 0.42)

        let tearMat = SCNMaterial()
        tearMat.lightingModel = .physicallyBased
        tearMat.diffuse.contents = colorRGB(0.86, 0.96, 1.0, 0.85)
        tearMat.roughness.contents = NSNumber(value: 0.02)
        tearMat.clearCoat.contents = NSNumber(value: 1.0)

        for (isLeft, eyeSocket, eyePivot, lashArc, tearNode) in [
            (true, leftEyeSocket, leftEyePivot, leftLashArc, leftTearNode),
            (false, rightEyeSocket, rightEyePivot, rightLashArc, rightTearNode)
        ] {
            let ex = isLeft ? -0.058 : 0.058
            // Positioned cleanly on front surface of ovoid face so big expressive eyes shine in every angle!
            eyeSocket.position = v3(ex, -0.008, 0.138)
            eyeSocket.eulerAngles = v3(0, isLeft ? -0.24 : 0.24, 0)
            headPivot.addChildNode(eyeSocket)
            eyeSocket.addChildNode(eyePivot)

            // Large glossy sclera dome
            let scNode = SCNNode(geometry: SCNSphere(radius: 0.035))
            scNode.geometry?.firstMaterial = scleraMat
            scNode.scale = v3(1.02, 1.08, 0.62)
            eyePivot.addChildNode(scNode)

            // Big warm chestnut Pop-Mart iris
            let irNode = SCNNode(geometry: SCNSphere(radius: 0.0275))
            irNode.geometry?.firstMaterial = irisMat
            irNode.position = v3(0, -0.001, 0.0075)
            irNode.scale = v3(1.0, 1.06, 0.60)
            eyePivot.addChildNode(irNode)

            // Deep pupil
            let puNode = SCNNode(geometry: SCNSphere(radius: 0.0165))
            puNode.geometry?.firstMaterial = pupilMat
            puNode.position = v3(0, -0.001, 0.0145)
            puNode.scale = v3(1.0, 1.04, 0.52)
            eyePivot.addChildNode(puNode)

            // Crisp Dual Specular Catchlights
            let cl1 = SCNNode(geometry: SCNSphere(radius: 0.0078))
            cl1.geometry?.firstMaterial = catchMat
            cl1.position = v3(-0.0095, 0.010, 0.0235)
            cl1.scale = v3(1.0, 1.0, 0.35)
            eyePivot.addChildNode(cl1)
            catchlightNodes.append(cl1)

            let cl2 = SCNNode(geometry: SCNSphere(radius: 0.0038))
            cl2.geometry?.firstMaterial = catchMat
            cl2.position = v3(0.0090, -0.0085, 0.0235)
            cl2.scale = v3(1.0, 1.0, 0.35)
            eyePivot.addChildNode(cl2)
            catchlightNodes.append(cl2)

            // Sleek curved upper eyelash hugging top rim of eye
            let lash = SCNNode(geometry: SCNCapsule(capRadius: isSari ? 0.0044 : 0.0034, height: 0.056))
            lash.geometry?.firstMaterial = lashMat
            lash.position = v3(0, 0.031, 0.014)
            lash.eulerAngles = v3(0.12, 0, Double.pi * 0.5 + (isLeft ? 0.08 : -0.08))
            lashArc.addChildNode(lash)
            eyeSocket.addChildNode(lashArc)

            // Delicate glistening 3D tear meniscus along lower rim
            let tBead1 = SCNNode(geometry: SCNSphere(radius: 0.0052))
            tBead1.geometry?.firstMaterial = tearMat
            tBead1.position = v3(0.0, -0.029, 0.019)
            tBead1.scale = v3(2.9, 0.72, 0.70)
            tearNode.addChildNode(tBead1)
            let drop = SCNNode(geometry: SCNSphere(radius: 0.0048))
            drop.geometry?.firstMaterial = tearMat
            drop.position = v3(isLeft ? -0.014 : 0.014, -0.036, 0.018)
            drop.scale = v3(0.85, 1.40, 0.75)
            tearNode.addChildNode(drop)
            tearNode.opacity = 0.0
            eyeSocket.addChildNode(tearNode)
        }

        // --- ARTICULATED 3D EYEBROWS (cleanly above eyes & below bangs!) ---
        for (isLeft, brow) in [(true, leftBrow), (false, rightBrow)] {
            brow.position = v3(isLeft ? -0.058 : 0.058, 0.044, 0.148)
            let bMesh = SCNNode(geometry: SCNCapsule(capRadius: isSari ? 0.0058 : 0.0076, height: 0.052))
            bMesh.geometry?.firstMaterial = hairMat
            bMesh.eulerAngles = v3(0, 0, Double.pi * 0.5)
            bMesh.scale = v3(1.0, 1.0, 0.48)
            brow.addChildNode(bMesh)
            headPivot.addChildNode(brow)
        }

        // Bima's tiny mole above left eyebrow
        if !isSari {
            let moleMat = SCNMaterial()
            moleMat.lightingModel = .physicallyBased
            moleMat.diffuse.contents = colorRGB(0.20, 0.12, 0.09)
            let mole = SCNNode(geometry: SCNSphere(radius: 0.0046))
            mole.geometry?.firstMaterial = moleMat
            mole.position = v3(0.084, 0.062, 0.136)
            headPivot.addChildNode(mole)
        }

        // --- CLEAN 3D MOUTH (SCULPTED SMILE ARC + LIP-SYNC OPEN CAVITY) ---
        let mouthLineMat = SCNMaterial()
        mouthLineMat.lightingModel = .physicallyBased
        mouthLineMat.diffuse.contents = colorRGB(0.54, 0.28, 0.23)
        mouthLineMat.roughness.contents = NSNumber(value: 0.55)

        let mouthInnerMat = SCNMaterial()
        mouthInnerMat.lightingModel = .physicallyBased
        mouthInnerMat.diffuse.contents = colorRGB(0.45, 0.16, 0.17)
        mouthInnerMat.roughness.contents = NSNumber(value: 0.45)

        mouthSmileNode.position = v3(0, -0.074, 0.143)
        let smMesh = SCNNode(geometry: SCNCapsule(capRadius: 0.0036, height: 0.042))
        smMesh.geometry?.firstMaterial = mouthLineMat
        smMesh.eulerAngles = v3(0, 0, Double.pi * 0.5)
        smMesh.scale = v3(1.0, 1.0, 0.45)
        mouthSmileNode.addChildNode(smMesh)
        headPivot.addChildNode(mouthSmileNode)

        mouthOpenNode.position = v3(0, -0.076, 0.140)
        let moMesh = SCNNode(geometry: SCNSphere(radius: 0.018))
        moMesh.geometry?.firstMaterial = mouthInnerMat
        moMesh.scale = v3(1.12, 0.72, 0.36)
        mouthOpenNode.addChildNode(moMesh)
        mouthOpenNode.isHidden = true
        headPivot.addChildNode(mouthOpenNode)

        // --- SEAMLESS SCULPTED DESIGNER-VINYL HAIR ---
        buildSculptedHair(hairMat: hairMat)
    }

    private func buildSculptedHair(hairMat: SCNMaterial) {
        // Full seamless sculpted hair cap lifted cleanly above eyebrows so face is 100% open & expressive!
        let cap = SCNNode(geometry: SCNSphere(radius: 0.172))
        cap.geometry?.firstMaterial = hairMat
        cap.position = v3(0, 0.036, -0.024)
        cap.scale = v3(1.03, 0.98, 1.02)
        cap.castsShadow = false
        headPivot.addChildNode(cap)

        if isSari {
            // Swept parted fringe sitting high above brows (matching Look-Dev!) + soft side locks + low ponytail!
            let bangR = SCNNode(geometry: SCNSphere(radius: 0.112))
            bangR.geometry?.firstMaterial = hairMat
            bangR.position = v3(0.074, 0.126, 0.056)
            bangR.scale = v3(1.04, 0.58, 0.84)
            bangR.eulerAngles = v3(0.14, 0.25, -0.34)
            headPivot.addChildNode(bangR)

            let bangL = SCNNode(geometry: SCNSphere(radius: 0.124))
            bangL.geometry?.firstMaterial = hairMat
            bangL.position = v3(-0.058, 0.128, 0.058)
            bangL.scale = v3(1.10, 0.58, 0.86)
            bangL.eulerAngles = v3(0.14, -0.22, 0.28)
            headPivot.addChildNode(bangL)

            for side in [-1.0, 1.0] {
                let lock = SCNNode(geometry: SCNCapsule(capRadius: 0.042, height: 0.175))
                lock.geometry?.firstMaterial = hairMat
                lock.position = v3(side * 0.138, 0.015, 0.020)
                lock.eulerAngles = v3(0.06, 0, side * 0.16)
                lock.scale = v3(0.80, 1.0, 0.72)
                headPivot.addChildNode(lock)
            }

            ponytailPivot.position = v3(-0.032, -0.052, -0.155)
            headPivot.addChildNode(ponytailPivot)

            let tieMat = SCNMaterial()
            tieMat.lightingModel = .physicallyBased
            tieMat.diffuse.contents = colorRGB(0.78, 0.40, 0.20)
            let tie = SCNNode(geometry: SCNTorus(ringRadius: 0.030, pipeRadius: 0.010))
            tie.geometry?.firstMaterial = tieMat
            tie.eulerAngles = v3(0.9, 0.2, 0.0)
            ponytailPivot.addChildNode(tie)

            let tail1 = SCNNode(geometry: SCNCapsule(capRadius: 0.046, height: 0.165))
            tail1.geometry?.firstMaterial = hairMat
            tail1.position = v3(-0.022, -0.072, -0.036)
            tail1.eulerAngles = v3(-0.40, 0.0, -0.22)
            tail1.castsShadow = true
            ponytailPivot.addChildNode(tail1)

            let tail2 = SCNNode(geometry: SCNCapsule(capRadius: 0.032, height: 0.110))
            tail2.geometry?.firstMaterial = hairMat
            tail2.position = v3(-0.044, -0.130, -0.048)
            tail2.eulerAngles = v3(-0.20, 0.0, -0.32)
            ponytailPivot.addChildNode(tail2)
        } else {
            // Bima: Tousled wavy crown curls cleanly above forehead/brows!
            let frontWave = SCNNode(geometry: SCNSphere(radius: 0.124))
            frontWave.geometry?.firstMaterial = hairMat
            frontWave.position = v3(0.0, 0.136, 0.048)
            frontWave.scale = v3(1.16, 0.56, 0.86)
            headPivot.addChildNode(frontWave)

            let curlSpecs: [(Double, Double, Double, Double, Double)] = [
                ( 0.00, 0.180,  0.068, 0.052, 1.25),
                (-0.068, 0.168,  0.076, 0.048, 1.18),
                ( 0.068, 0.172,  0.072, 0.050, 1.22),
                (-0.120, 0.126,  0.052, 0.044, 1.10),
                ( 0.120, 0.128,  0.050, 0.044, 1.10),
                (-0.036, 0.150,  0.106, 0.038, 1.20),
                ( 0.042, 0.154,  0.102, 0.040, 1.20),
                (-0.090, 0.136,  0.088, 0.036, 1.15),
                ( 0.094, 0.134,  0.086, 0.036, 1.15),
                ( 0.00, 0.194, -0.012, 0.054, 1.25),
                (-0.082, 0.176, -0.028, 0.050, 1.15),
                ( 0.082, 0.178, -0.030, 0.050, 1.15),
                (-0.140, 0.068,  0.008, 0.038, 0.90),
                ( 0.140, 0.068,  0.008, 0.038, 0.90),
            ]
            for (x, y, z, r, sx) in curlSpecs {
                let n = SCNNode(geometry: SCNSphere(radius: CGFloat(r)))
                n.geometry?.firstMaterial = hairMat
                n.position = v3(x, y, z)
                n.scale = v3(sx, 0.78, 0.95)
                n.castsShadow = false
                headPivot.addChildNode(n)
            }
        }
    }

    func apply(pose: VinylPose) {
        rootNode.position = pose.position
        rootNode.eulerAngles = v3(0, Double(deg2rad(pose.yawDeg)), 0)

        let breath = sin(pose.breathPhase) * 0.010
        let slumpDrop = pose.shoulderSlump * 0.022
        pelvisNode.position = v3(0, pose.seated ? 0.21 : 0.27, 0)

        if pose.seated {
            let swing = Double(deg2rad(pose.footSwingDeg))
            leftHip.eulerAngles = v3(-1.38 + swing, 0.05, 0)
            rightHip.eulerAngles = v3(-1.38 - swing * 0.85, -0.05, 0)
        } else {
            leftHip.eulerAngles = v3(0, 0, 0)
            rightHip.eulerAngles = v3(0, 0, 0)
        }

        torsoPivot.position = v3(0, 0.02 - slumpDrop, 0)
        torsoPivot.scale = v3(1.0 + breath * 0.5, 1.0 + breath, 1.0 + breath * 0.6)
        torsoPivot.eulerAngles = v3(
            Double(deg2rad(pose.torsoPitchDeg + pose.shoulderSlump * 6.5)),
            0,
            Double(deg2rad(pose.torsoRollDeg))
        )

        headPivot.position = v3(0, 0.445 - slumpDrop * 0.4, 0.008)
        headPivot.eulerAngles = v3(
            Double(deg2rad(pose.headPitchDeg)),
            Double(deg2rad(pose.headYawDeg)),
            Double(deg2rad(pose.headRollDeg))
        )

        let lRoll = max(10.0, pose.leftArmRollDeg)
        let rRoll = max(10.0, pose.rightArmRollDeg)
        leftShoulder.eulerAngles = v3(Double(deg2rad(-pose.leftArmPitchDeg)), 0, Double(deg2rad(-lRoll)))
        leftElbow.eulerAngles = v3(Double(deg2rad(-max(0.0, pose.leftForearmBendDeg))), 0, 0)
        rightShoulder.eulerAngles = v3(Double(deg2rad(-pose.rightArmPitchDeg)), 0, Double(deg2rad(rRoll)))
        rightElbow.eulerAngles = v3(Double(deg2rad(-max(0.0, pose.rightForearmBendDeg))), 0, 0)

        // Smooth natural blink via subtle vertical squash of eye socket (super clean, zero box clipping!)
        let eyeOpenY = 1.0 - clamp01(pose.blinkAmount) * 0.88
        leftEyeSocket.scale = v3(1.0, eyeOpenY, 1.0)
        rightEyeSocket.scale = v3(1.0, eyeOpenY, 1.0)

        let ey = Double(deg2rad(clamp(pose.eyeGazeYawDeg, -14, 14)))
        let ep = Double(deg2rad(clamp(pose.eyeGazePitchDeg, -10, 10)))
        leftEyePivot.eulerAngles = v3(ep, ey, 0)
        rightEyePivot.eulerAngles = v3(ep, ey, 0)

        let clScale = clamp(pose.catchlightIntensity, 0.28, 1.0)
        for cl in catchlightNodes {
            cl.opacity = CGFloat(clamp01(pose.catchlightIntensity))
            cl.scale = v3(clScale, clScale, 0.40)
        }

        leftTearNode.opacity = CGFloat(clamp01(pose.tearLevel))
        rightTearNode.opacity = CGFloat(clamp01(pose.tearLevel))

        var lBrowZ = 0.0, rBrowZ = 0.0, browY = 0.044
        var smileY = -0.074, smileScaleX = 1.0

        switch pose.emotion {
        case .playfulTease:
            lBrowZ = -0.10; rBrowZ = 0.16; browY = 0.049
            smileY = -0.072; smileScaleX = 1.15
        case .warmFond:
            lBrowZ = -0.06; rBrowZ = 0.06; browY = 0.047
            smileY = -0.073; smileScaleX = 1.08
        case .confidentWait:
            lBrowZ = -0.04; rBrowZ = 0.04; browY = 0.046
            smileY = -0.074; smileScaleX = 0.98
        case .politeStranger:
            lBrowZ = 0.0; rBrowZ = 0.0; browY = 0.045
            smileY = -0.076; smileScaleX = 0.70
        case .hopeFreeze:
            lBrowZ = 0.12; rBrowZ = -0.12; browY = 0.050
            smileY = -0.076; smileScaleX = 0.65
        case .heartbreak:
            lBrowZ = 0.30; rBrowZ = -0.30; browY = 0.047
            smileY = -0.079; smileScaleX = 0.76
        case .puzzledStranger:
            lBrowZ = 0.16; rBrowZ = -0.08; browY = 0.048
            smileY = -0.076; smileScaleX = 0.66
        }

        leftBrow.position = v3(-0.058, browY, 0.148)
        rightBrow.position = v3(0.058, browY, 0.148)
        leftBrow.eulerAngles = v3(0, -0.18, lBrowZ)
        rightBrow.eulerAngles = v3(0, 0.18, rBrowZ)

        let open = clamp01(pose.mouthOpen)
        mouthSmileNode.position = v3(0, smileY, 0.143)
        mouthSmileNode.scale = v3(smileScaleX * (1.0 - open * 0.25), 1.0, 1.0)

        if open > 0.06 {
            mouthOpenNode.isHidden = false
            mouthOpenNode.position = v3(0, smileY - 0.002, 0.140)
            mouthOpenNode.scale = v3(0.55 + open * 0.60, 0.25 + open * 0.95, 0.70)
        } else {
            mouthOpenNode.isHidden = true
        }

        if isSari {
            ponytailPivot.eulerAngles = v3(0.05, 0, pose.hairSway * 0.16 - Double(deg2rad(pose.headRollDeg)) * 0.45)
        }
    }
}
