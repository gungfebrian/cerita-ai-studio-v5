import Foundation
import SceneKit
import AppKit

// MARK: - Stylized "Lamat Soft-Block Vinyl Toon 3D" Character Rig (ZERO CLIPPING!)

struct BlockPose {
    var position: SCNVector3 = v3(0, 0, 0)
    var yawDeg: Double = 0.0
    var squashY: Double = 1.0          // >1 stretch tall, <1 squash wide (conserves volume!)
    var jumpY: Double = 0.0
    var torsoPitchDeg: Double = 0.0
    var torsoRollDeg: Double = 0.0
    var headYawDeg: Double = 0.0
    var headPitchDeg: Double = 0.0
    var headRollDeg: Double = 0.0
    var leftArmPitchDeg: Double = 0.0  // + forward/up
    var leftArmRollDeg: Double = 10.0  // + outward away from body (never clips torso!)
    var rightArmPitchDeg: Double = 0.0
    var rightArmRollDeg: Double = 10.0
    var seated: Bool = false
    var footSwingPhase: Double = 0.0   // eager bench foot swing!
    var expression: FaceExpression = .warmSoft
    var mouthOpen: Double = 0.0
    var blink: Bool = false
    var hairBounce: Double = 0.0
    var visible: Bool = true
}

final class BlockCharacterRig {
    let isSari: Bool
    let rootNode = SCNNode()
    private let squashNode = SCNNode()
    private let bodyNode = SCNNode()
    private let headPivot = SCNNode()
    private let faceMat = SCNMaterial()
    private let hairAccentPivot = SCNNode()
    private let leftArmPivot = SCNNode()
    private let rightArmPivot = SCNNode()
    private let leftLegPivot = SCNNode()
    private let rightLegPivot = SCNNode()
    let leftHandSocket = SCNNode()
    let rightHandSocket = SCNNode()

    private var lastFaceImg: CGImage?

    init(isSari: Bool, bank: V2TextureAndFXBank) {
        self.isSari = isSari
        rootNode.name = isSari ? "SariBlock" : "BimaBlock"
        rootNode.addChildNode(squashNode)
        squashNode.addChildNode(bodyNode)

        // Warm glossy vinyl coastal palette (rich honey-caramel skin matching @yan_animation3 warmth!)
        let skinMat = isSari
            ? ToonMaterials.vinyl(0.76, 0.48, 0.28, roughness: 0.32, clearCoat: 0.80)
            : ToonMaterials.vinyl(0.65, 0.40, 0.23, roughness: 0.34, clearCoat: 0.78)
        let hairMat = ToonMaterials.vinyl(0.14, 0.10, 0.09, roughness: 0.24, clearCoat: 0.90)
        let shirtMat = isSari
            ? ToonMaterials.vinyl(0.24, 0.36, 0.56, roughness: 0.42, clearCoat: 0.55)  // coastal faded indigo
            : ToonMaterials.vinyl(0.80, 0.33, 0.20, roughness: 0.42, clearCoat: 0.55)  // warm terracotta/rust
        let pantsMat = isSari
            ? ToonMaterials.vinyl(0.18, 0.22, 0.30, roughness: 0.50, clearCoat: 0.35)
            : ToonMaterials.vinyl(0.30, 0.26, 0.21, roughness: 0.50, clearCoat: 0.35)
        let shoeMat = ToonMaterials.vinyl(0.95, 0.72, 0.32, roughness: 0.30, clearCoat: 0.80)

        // Standing proportions: total height ~1.05m cute vinyl figure (feet at y = 0.0!)
        // Legs: y 0.00..0.28, Torso: y 0.26..0.58, Head: y 0.58..0.92, Hair: up to 1.05
        for side in [-1.0, 1.0] {
            let legPivot = (side < 0) ? leftLegPivot : rightLegPivot
            legPivot.position = v3(side * 0.088, 0.27, 0.0)
            bodyNode.addChildNode(legPivot)

            let legBlock = makeOutlinedBox(w: 0.115, h: 0.21, d: 0.125, chamfer: 0.030, material: pantsMat, outline: 0.007)
            legBlock.position = v3(0, -0.10, 0)
            legPivot.addChildNode(legBlock)

            let shoe = makeOutlinedBox(w: 0.125, h: 0.082, d: 0.175, chamfer: 0.028, material: shoeMat, outline: 0.007)
            shoe.position = v3(0, -0.225, 0.028)
            legPivot.addChildNode(shoe)
        }

        // Compact Rounded-Block Torso
        let torso = makeOutlinedBox(w: 0.31, h: 0.33, d: 0.22, chamfer: 0.056, material: shirtMat, outline: 0.0085)
        torso.position = v3(0, 0.425, 0)
        bodyNode.addChildNode(torso)

        // Cute white collar accent
        let collar = makeOutlinedBox(w: 0.16, h: 0.045, d: 0.16, chamfer: 0.018, material: skinMat, outline: 0.005)
        collar.position = v3(0, 0.585, 0.0)
        bodyNode.addChildNode(collar)

        if isSari {
            // Unmistakable hand-stitched BURNT-ORANGE SQUARE PATCH on Sari's chest/shoulder!
            let patchMat = ToonMaterials.texturedVinyl(bank.orangePatch, roughness: 0.55, clearCoat: 0.30)
            let patchGeo = SCNBox(width: 0.095, height: 0.095, length: 0.012, chamferRadius: 0.004)
            patchGeo.firstMaterial = patchMat
            let patchNode = SCNNode(geometry: patchGeo)
            patchNode.position = v3(-0.082, 0.475, 0.112)
            bodyNode.addChildNode(patchNode)
        } else {
            // Bima's white manila envelope peeking out of chest pocket!
            let pocket = makeOutlinedBox(w: 0.088, h: 0.088, d: 0.018, chamfer: 0.006, material: shirtMat, outline: 0.004)
            pocket.position = v3(0.072, 0.455, 0.112)
            bodyNode.addChildNode(pocket)

            let envMat = ToonMaterials.vinyl(0.96, 0.90, 0.74, roughness: 0.55, clearCoat: 0.25)
            let envPeek = makeOutlinedBox(w: 0.070, h: 0.055, d: 0.012, chamfer: 0.003, material: envMat, outline: 0.004)
            envPeek.position = v3(0.072, 0.512, 0.110)
            envPeek.eulerAngles = v3(0, 0, -0.10)
            bodyNode.addChildNode(envPeek)
        }

        // Chunky Short Arms + Cute Mitten Hands (strictly outside torso width -> 0% CLIPPING!)
        for side in [-1.0, 1.0] {
            let armPivot = (side < 0) ? leftArmPivot : rightArmPivot
            let handSock = (side < 0) ? leftHandSocket : rightHandSocket
            // Note: character faces +Z, so character's RIGHT is -X, LEFT is +X!
            armPivot.position = v3(side * 0.215, 0.525, 0.0)
            bodyNode.addChildNode(armPivot)

            let sleeve = makeOutlinedBox(w: 0.105, h: 0.19, d: 0.105, chamfer: 0.032, material: shirtMat, outline: 0.007)
            sleeve.position = v3(0, -0.082, 0)
            armPivot.addChildNode(sleeve)

            let mitten = makeOutlinedBox(w: 0.108, h: 0.108, d: 0.108, chamfer: 0.036, material: skinMat, outline: 0.007)
            mitten.position = v3(0, -0.205, 0.006)
            armPivot.addChildNode(mitten)

            handSock.position = v3(0, -0.225, 0.068)
            armPivot.addChildNode(handSock)
        }

        // Big Adorable Chamfered Vinyl Head
        headPivot.position = v3(0, 0.59, 0)
        bodyNode.addChildNode(headPivot)

        let headW = 0.42, headH = 0.35, headD = 0.33
        let headBlock = makeOutlinedBox(w: headW, h: headH, d: headD, chamfer: 0.078, material: skinMat, outline: 0.0095)
        headBlock.position = v3(0, headH * 0.5 + 0.01, 0)
        headPivot.addChildNode(headBlock)

        // Crisp 2D Anime/Chibi Expression Plane on front of 3D head block (transparent alpha so 3D vinyl sheen shines through!)
        faceMat.lightingModel = .constant
        faceMat.isDoubleSided = false
        faceMat.writesToDepthBuffer = false
        faceMat.transparencyMode = .aOne
        let facePlane = SCNPlane(width: CGFloat(headW * 0.88), height: CGFloat(headH * 0.88))
        facePlane.firstMaterial = faceMat
        let faceNode = SCNNode(geometry: facePlane)
        faceNode.position = v3(0, headH * 0.5 + 0.006, headD * 0.5 + 0.0025)
        faceNode.renderingOrder = 10
        faceNode.castsShadow = false
        headPivot.addChildNode(faceNode)

        // Distinctive Sculpted Glossy Vinyl Hair Blocks!
        hairAccentPivot.position = v3(0, headH + 0.01, 0)
        headPivot.addChildNode(hairAccentPivot)

        if isSari {
            // Sleek glossy top hair cap + cute side-swept bangs + bouncy low ponytail on back!
            let cap = makeOutlinedBox(w: headW + 0.035, h: 0.135, d: headD + 0.035, chamfer: 0.055, material: hairMat, outline: 0.009)
            cap.position = v3(0, -0.015, -0.012)
            hairAccentPivot.addChildNode(cap)

            // Side-swept cute front bangs framing forehead cleanly ABOVE brows!
            let bangL = makeOutlinedBox(w: 0.24, h: 0.09, d: 0.075, chamfer: 0.030, material: hairMat, outline: 0.007)
            bangL.position = v3(-0.08, -0.055, headD * 0.5 + 0.005)
            bangL.eulerAngles = v3(0, 0, 0.16)
            hairAccentPivot.addChildNode(bangL)

            let bangR = makeOutlinedBox(w: 0.16, h: 0.08, d: 0.07, chamfer: 0.026, material: hairMat, outline: 0.007)
            bangR.position = v3(0.125, -0.058, headD * 0.5 + 0.002)
            bangR.eulerAngles = v3(0, 0, -0.22)
            hairAccentPivot.addChildNode(bangR)

            // Back hair volume + hair tie + bouncy low ponytail block!
            let backHair = makeOutlinedBox(w: headW + 0.01, h: 0.26, d: 0.12, chamfer: 0.048, material: hairMat, outline: 0.008)
            backHair.position = v3(0, -0.17, -headD * 0.5 - 0.015)
            hairAccentPivot.addChildNode(backHair)

            let tieMat = ToonMaterials.vinyl(0.92, 0.44, 0.18, roughness: 0.40, clearCoat: 0.65)
            let tie = makeOutlinedSphere(radius: 0.045, material: tieMat, outline: 0.005)
            tie.position = v3(0, -0.26, -headD * 0.5 - 0.075)
            hairAccentPivot.addChildNode(tie)

            let pony = makeOutlinedBox(w: 0.14, h: 0.24, d: 0.13, chamfer: 0.055, material: hairMat, outline: 0.008)
            pony.position = v3(0, -0.35, -headD * 0.5 - 0.12)
            pony.eulerAngles = v3(-0.28, 0, 0)
            hairAccentPivot.addChildNode(pony)
        } else {
            // Bima's iconic bouncy glossy curly vinyl hair blocks (inspired by @yan_animation3's chunky locks!)
            let baseCap = makeOutlinedBox(w: headW + 0.032, h: 0.125, d: headD + 0.030, chamfer: 0.052, material: hairMat, outline: 0.009)
            baseCap.position = v3(0, -0.018, -0.010)
            hairAccentPivot.addChildNode(baseCap)

            let curls: [(Double, Double, Double, Double, Double, Double)] = [
                (-0.14, 0.068,  0.07, 0.14, 0.11,  0.22),
                ( 0.00, 0.088,  0.08, 0.15, 0.12, -0.08),
                ( 0.14, 0.065,  0.06, 0.14, 0.11, -0.24),
                (-0.12, 0.075, -0.07, 0.15, 0.12,  0.14),
                ( 0.04, 0.082, -0.08, 0.16, 0.12, -0.10),
                ( 0.15, 0.052, -0.05, 0.13, 0.11, -0.20),
            ]
            for (cx, cy, cz, cw, ch, rotZ) in curls {
                let cNode = makeOutlinedBox(w: cw, h: ch, d: cw * 0.92, chamfer: 0.044, material: hairMat, outline: 0.0075)
                cNode.position = v3(cx, cy, cz)
                cNode.eulerAngles = v3(0.08, 0, CGFloat(rotZ))
                hairAccentPivot.addChildNode(cNode)
            }
        }
    }

    func apply(pose: BlockPose, bank: V2TextureAndFXBank) {
        rootNode.isHidden = !pose.visible
        if !pose.visible { return }

        rootNode.position = v3(Double(pose.position.x), Double(pose.position.y) + pose.jumpY, Double(pose.position.z))
        rootNode.eulerAngles = v3(0, Double(deg2rad(pose.yawDeg)), 0)

        // Volume-preserving squash & stretch!
        let sy = clamp(pose.squashY, 0.72, 1.35)
        let sxz = 1.0 / sqrt(sy)
        squashNode.scale = v3(sxz, sy, sxz)

        bodyNode.position = v3(0, pose.seated ? -0.16 : 0.0, 0)
        bodyNode.eulerAngles = v3(Double(deg2rad(pose.torsoPitchDeg)), 0, Double(deg2rad(pose.torsoRollDeg)))

        headPivot.eulerAngles = v3(
            Double(deg2rad(pose.headPitchDeg)),
            Double(deg2rad(pose.headYawDeg)),
            Double(deg2rad(pose.headRollDeg))
        )
        hairAccentPivot.eulerAngles = v3(CGFloat(pose.hairBounce * 0.18), 0, CGFloat(pose.hairBounce * 0.08))

        // Arms (strictly clamped outward so arms NEVER clip torso!)
        // In local coords (+Z front): left arm is +X, right arm is -X
        leftArmPivot.eulerAngles = v3(Double(deg2rad(-pose.leftArmPitchDeg)), 0, Double(deg2rad(max(6.0, pose.leftArmRollDeg))))
        rightArmPivot.eulerAngles = v3(Double(deg2rad(-pose.rightArmPitchDeg)), 0, Double(deg2rad(-max(6.0, pose.rightArmRollDeg))))

        // Legs (standing vs cute swinging seated legs!)
        if pose.seated {
            let swL = sin(pose.footSwingPhase * 4.5) * 14.0
            let swR = sin(pose.footSwingPhase * 4.5 + 3.14) * 14.0
            leftLegPivot.eulerAngles = v3(Double(deg2rad(-82.0 + swL)), 0, 0.04)
            rightLegPivot.eulerAngles = v3(Double(deg2rad(-82.0 + swR)), 0, -0.04)
        } else {
            leftLegPivot.eulerAngles = v3(0, 0, 0)
            rightLegPivot.eulerAngles = v3(0, 0, 0)
        }

        // Update 2D expression texture (cached!)
        let img = bank.faceTexture(isSari: isSari, expr: pose.expression, mouthOpen: pose.mouthOpen, blink: pose.blink)
        if img !== lastFaceImg {
            faceMat.diffuse.contents = img
            lastFaceImg = img
        }
    }
}

// MARK: - Stylized Pulau Lamat Vinyl-Toon World & Chunky Outlined Props

final class BlockWorldV2 {
    static let counterTopY: Double = 0.56
    static let benchCenterZ: Double = 2.15
    static let benchTopY: Double = 0.28

    let rootNode = SCNNode()
    let copperPlateNode = SCNNode()
    let plateInnerNode = SCNNode()
    let jerrycanNode = SCNNode()
    let waterStreamNode = SCNNode()
    let stopwatchNode = SCNNode()
    let phoneNode = SCNNode()
    let clickPenNode = SCNNode()
    let envelopeNode = SCNNode()
    let photoNode = SCNNode()
    let boardRulesNode = SCNNode()
    let boardBusNode = SCNNode()

    private let stopwatchMat = SCNMaterial()
    private let phoneMat = SCNMaterial()
    private var waterDrops: [SCNNode] = []
    private let sunLight = SCNNode()
    private let fillLight = SCNNode()
    private let rimLight = SCNNode()
    private let ambLight = SCNNode()

    init(bank: V2TextureAndFXBank) {
        buildEnvironment(bank: bank)
        buildProps(bank: bank)
        buildLights()
    }

    func bind(scene: SCNScene, bank: V2TextureAndFXBank) {
        scene.rootNode.addChildNode(rootNode)
        scene.background.contents = bank.envMorning
        scene.lightingEnvironment.contents = bank.envMorning
        scene.lightingEnvironment.intensity = 1.05
        scene.fogColor = NSColor(calibratedRed: 0.88, green: 0.94, blue: 0.97, alpha: 1.0)
        scene.fogStartDistance = 12.0
        scene.fogEndDistance = 42.0
    }

    private func buildEnvironment(bank: V2TextureAndFXBank) {
        // Warm sandy-salt ground
        let groundMat = ToonMaterials.vinyl(0.95, 0.93, 0.88, roughness: 0.72, clearCoat: 0.15)
        let ground = SCNNode(geometry: SCNBox(width: 48, height: 0.2, length: 48, chamferRadius: 0))
        ground.geometry?.firstMaterial = groundMat
        ground.position = v3(0, -0.1, -6)
        rootNode.addChildNode(ground)

        // Dreamy stepped chalk-white Pulau Lamat salt terraces behind kiosk!
        let saltMat1 = ToonMaterials.vinyl(0.98, 0.97, 0.94, roughness: 0.68, clearCoat: 0.22)
        let saltMat2 = ToonMaterials.vinyl(0.92, 0.95, 0.97, roughness: 0.68, clearCoat: 0.22)
        for i in 0..<7 {
            let z = -2.8 - Double(i) * 2.2
            let h = 0.24 + Double(i) * 0.28
            let terrace = makeOutlinedBox(w: 22.0, h: h, d: 2.0, chamfer: 0.08, material: (i % 2 == 0) ? saltMat1 : saltMat2, outline: 0.012, castsShadow: false)
            terrace.position = v3(0, h * 0.5, z)
            rootNode.addChildNode(terrace)
        }

        // Cute distant teal vintage bus on the salt flat!
        let busMat = ToonMaterials.vinyl(0.18, 0.56, 0.58, roughness: 0.36, clearCoat: 0.75)
        let busBody = makeOutlinedBox(w: 2.6, h: 1.15, d: 0.95, chamfer: 0.16, material: busMat, outline: 0.025)
        busBody.position = v3(2.8, 0.82, -9.2)
        busBody.eulerAngles = v3(0, -0.22, 0)
        rootNode.addChildNode(busBody)

        // Fluffy cartoon white clouds in sky
        let cloudMat = ToonMaterials.vinyl(1.0, 1.0, 0.99, roughness: 0.8, clearCoat: 0.1)
        for (cx, cy, cz, cw) in [(-2.4, 3.6, -12.0, 1.8), (2.2, 4.1, -14.0, 2.2), (0.0, 4.8, -16.0, 1.6)] {
            let cl = makeOutlinedBox(w: cw, h: 0.45, d: 0.45, chamfer: 0.22, material: cloudMat, outline: 0.015, castsShadow: false)
            cl.position = v3(cx, cy, cz)
            rootNode.addChildNode(cl)
        }

        // Stylized Weathered Turquoise Water Kiosk (framed cleanly around characters!)
        let tealWood = ToonMaterials.vinyl(0.22, 0.62, 0.62, roughness: 0.45, clearCoat: 0.45)
        let darkWood = ToonMaterials.vinyl(0.46, 0.27, 0.16, roughness: 0.44, clearCoat: 0.52)
        let roofMat  = ToonMaterials.vinyl(0.74, 0.54, 0.30, roughness: 0.62, clearCoat: 0.25)

        // Left & right kiosk posts
        for sx in [-0.95, 0.95] {
            let post = makeOutlinedBox(w: 0.15, h: 1.75, d: 0.15, chamfer: 0.026, material: tealWood, outline: 0.009)
            post.position = v3(sx, 0.875, 0.0)
            rootNode.addChildNode(post)
        }
        // Lower front turquoise wall & warm dark counter slab (top at exact counterTopY = 0.56!)
        let frontSkirt = makeOutlinedBox(w: 1.82, h: 0.50, d: 0.44, chamfer: 0.03, material: tealWood, outline: 0.009)
        frontSkirt.position = v3(0, 0.25, 0.0)
        rootNode.addChildNode(frontSkirt)

        let counter = makeOutlinedBox(w: 2.08, h: 0.08, d: 0.58, chamfer: 0.024, material: darkWood, outline: 0.009)
        counter.position = v3(0, BlockWorldV2.counterTopY - 0.04, 0.02)
        rootNode.addChildNode(counter)

        // Slanted cozy bamboo roof beam overhang
        let roof = makeOutlinedBox(w: 2.35, h: 0.12, d: 1.05, chamfer: 0.035, material: roofMat, outline: 0.011)
        roof.position = v3(0, 1.78, 0.05)
        roof.eulerAngles = v3(0.14, 0, 0)
        rootNode.addChildNode(roof)

        // Antique brass faucet raised cleanly above yellow jerrycan neck so water gush is super visible!
        let brassMat = ToonMaterials.vinyl(0.84, 0.64, 0.24, roughness: 0.24, clearCoat: 0.85, metalness: 0.65)
        let pipeV = makeOutlinedCylinder(radius: 0.028, height: 0.46, material: brassMat, outline: 0.005)
        pipeV.position = v3(0.56, 0.80, 0.0)
        rootNode.addChildNode(pipeV)
        let pipeH = makeOutlinedBox(w: 0.24, h: 0.052, d: 0.052, chamfer: 0.018, material: brassMat, outline: 0.005)
        pipeH.position = v3(0.46, 1.01, 0.0)
        rootNode.addChildNode(pipeH)
        let spout = makeOutlinedCylinder(radius: 0.028, height: 0.08, material: brassMat, outline: 0.005)
        spout.position = v3(0.36, 0.97, 0.0)
        rootNode.addChildNode(spout)

        // Cute wooden slat bench at z = benchCenterZ (top at exact benchTopY = 0.28!)
        let benchMat = ToonMaterials.vinyl(0.66, 0.48, 0.30, roughness: 0.48, clearCoat: 0.42)
        let benchSeat = makeOutlinedBox(w: 1.75, h: 0.07, d: 0.44, chamfer: 0.022, material: benchMat, outline: 0.008)
        benchSeat.position = v3(0, BlockWorldV2.benchTopY - 0.035, BlockWorldV2.benchCenterZ)
        rootNode.addChildNode(benchSeat)
        for lx in [-0.68, 0.68] {
            let bLeg = makeOutlinedBox(w: 0.10, h: 0.24, d: 0.36, chamfer: 0.018, material: darkWood, outline: 0.007)
            bLeg.position = v3(lx, 0.12, BlockWorldV2.benchCenterZ)
            rootNode.addChildNode(bLeg)
        }
    }

    private func buildProps(bank: V2TextureAndFXBank) {
        // 1. 4-Screw Oxidized Copper Plate (counter center!)
        let copperMat = ToonMaterials.texturedVinyl(bank.copperPlate, roughness: 0.32, clearCoat: 0.70, metalness: 0.55)
        let plateBase = makeOutlinedBox(w: 0.26, h: 0.020, d: 0.17, chamfer: 0.008, material: copperMat, outline: 0.005)
        plateInnerNode.addChildNode(plateBase)
        copperPlateNode.addChildNode(plateInnerNode)
        let brassMat = ToonMaterials.vinyl(0.88, 0.68, 0.26, roughness: 0.22, clearCoat: 0.85, metalness: 0.7)
        for (sx, sz) in [(-0.105, -0.062), (0.105, -0.062), (-0.105, 0.062), (0.105, 0.062)] {
            let screw = makeOutlinedCylinder(radius: 0.012, height: 0.026, material: brassMat, outline: 0.003)
            screw.position = v3(sx, 0.004, sz)
            copperPlateNode.addChildNode(screw)
        }
        copperPlateNode.position = v3(0.0, BlockWorldV2.counterTopY + 0.01, 0.06)
        rootNode.addChildNode(copperPlateNode)

        // 2. Chunky Yellow 20L Jerrycan WITH Braided Red String!
        let yellowMat = ToonMaterials.vinyl(0.96, 0.76, 0.16, roughness: 0.34, clearCoat: 0.78)
        let redMat = ToonMaterials.vinyl(0.86, 0.18, 0.16, roughness: 0.45, clearCoat: 0.45)
        let body = makeOutlinedBox(w: 0.22, h: 0.24, d: 0.16, chamfer: 0.042, material: yellowMat, outline: 0.0075)
        body.position = v3(0, 0.12, 0)
        jerrycanNode.addChildNode(body)
        let neck = makeOutlinedCylinder(radius: 0.036, height: 0.05, material: yellowMat, outline: 0.005)
        neck.position = v3(0, 0.255, 0)
        jerrycanNode.addChildNode(neck)
        let redRing = makeOutlinedBox(w: 0.12, h: 0.032, d: 0.18, chamfer: 0.012, material: redMat, outline: 0.004)
        redRing.position = v3(0.03, 0.21, 0)
        jerrycanNode.addChildNode(redRing)
        jerrycanNode.position = v3(0.36, BlockWorldV2.counterTopY, 0.0)
        rootNode.addChildNode(jerrycanNode)

        // 3. Sparkling Cartoon Water Stream + Splash Drops!
        let waterMat = ToonMaterials.vinyl(0.56, 0.90, 1.0, roughness: 0.08, clearCoat: 1.0)
        waterMat.emission.contents = NSColor(calibratedRed: 0.35, green: 0.78, blue: 0.96, alpha: 1.0)
        waterMat.emission.intensity = 0.35
        let col = makeOutlinedCylinder(radius: 0.022, height: 0.24, material: waterMat, outline: 0.004)
        col.position = v3(0, -0.12, 0)
        waterStreamNode.addChildNode(col)
        for i in 0..<8 {
            let drop = makeOutlinedSphere(radius: 0.018, material: waterMat, outline: 0.0035)
            drop.position = v3(sin(Double(i) * 1.9) * 0.04, -0.05 - Double(i) * 0.022, cos(Double(i) * 1.9) * 0.04)
            waterStreamNode.addChildNode(drop)
            waterDrops.append(drop)
        }
        waterStreamNode.position = v3(0.36, 0.96, 0.0)
        waterStreamNode.isHidden = true
        rootNode.addChildNode(waterStreamNode)

        // 4. Chunky Chrome Stopwatch (native rounded SCNPlane dial -> razor-sharp MM:SS!)
        let chromeMat = ToonMaterials.vinyl(0.92, 0.94, 0.96, roughness: 0.16, clearCoat: 0.95, metalness: 0.82)
        let swCase = makeOutlinedCylinder(radius: 0.072, height: 0.026, material: chromeMat, outline: 0.006)
        swCase.eulerAngles = v3(Double.pi * 0.5, 0, 0)
        stopwatchNode.addChildNode(swCase)
        let swTop = makeOutlinedCylinder(radius: 0.018, height: 0.032, material: chromeMat, outline: 0.004)
        swTop.position = v3(0, 0.082, 0)
        stopwatchNode.addChildNode(swTop)
        stopwatchMat.lightingModel = .constant
        stopwatchMat.diffuse.contents = bank.stopwatchImage(seconds: 0, running: false, alarmRed: false)
        let swDial = SCNPlane(width: 0.124, height: 0.124)
        swDial.cornerRadius = 0.062
        swDial.firstMaterial = stopwatchMat
        let swDialNode = SCNNode(geometry: swDial)
        swDialNode.position = v3(0, 0, 0.0145)
        stopwatchNode.addChildNode(swDialNode)
        rootNode.addChildNode(stopwatchNode)

        // 5. Smartphone with Audio-Reactive Waveform!
        let darkPhone = ToonMaterials.vinyl(0.12, 0.14, 0.18, roughness: 0.22, clearCoat: 0.85, metalness: 0.5)
        let pBody = makeOutlinedBox(w: 0.135, h: 0.255, d: 0.020, chamfer: 0.018, material: darkPhone, outline: 0.006)
        phoneNode.addChildNode(pBody)
        phoneMat.lightingModel = .constant
        phoneMat.diffuse.contents = bank.phoneImage(playing: false, energy: 0, time: 0)
        let pScreen = SCNPlane(width: 0.118, height: 0.232)
        pScreen.cornerRadius = 0.012
        pScreen.firstMaterial = phoneMat
        let pScrNode = SCNNode(geometry: pScreen)
        pScrNode.position = v3(0, 0, 0.0115)
        phoneNode.addChildNode(pScrNode)
        rootNode.addChildNode(phoneNode)

        // 6. Chunky Blue Click Pen
        let penBlue = ToonMaterials.vinyl(0.14, 0.34, 0.76, roughness: 0.28, clearCoat: 0.85)
        let penBody = makeOutlinedCylinder(radius: 0.015, height: 0.21, material: penBlue, outline: 0.004)
        penBody.eulerAngles = v3(0, 0, Double.pi * 0.5)
        clickPenNode.addChildNode(penBody)
        let penTip = makeOutlinedCylinder(radius: 0.012, height: 0.04, material: chromeMat, outline: 0.003)
        penTip.eulerAngles = v3(0, 0, Double.pi * 0.5)
        penTip.position = v3(0.12, 0, 0)
        clickPenNode.addChildNode(penTip)
        rootNode.addChildNode(clickPenNode)

        // 7. Envelope + Polaroid Photo of Sari + Signboards
        func makeCard(w: Double, h: Double, img: CGImage) -> SCNNode {
            let n = makeOutlinedBox(w: w, h: h, d: 0.014, chamfer: 0.004, material: ToonMaterials.vinyl(0.95, 0.92, 0.84, roughness: 0.5, clearCoat: 0.2), outline: 0.006)
            let pm = SCNMaterial(); pm.lightingModel = .constant; pm.diffuse.contents = img
            let pl = SCNPlane(width: CGFloat(w * 0.96), height: CGFloat(h * 0.96))
            pl.firstMaterial = pm
            let pn = SCNNode(geometry: pl); pn.position = v3(0, 0, 0.0085)
            n.addChildNode(pn)
            return n
        }
        envelopeNode.addChildNode(makeCard(w: 0.24, h: 0.15, img: bank.envelopeFront))
        photoNode.addChildNode(makeCard(w: 0.16, h: 0.17, img: bank.photoSari))
        boardRulesNode.addChildNode(makeCard(w: 0.64, h: 0.32, img: bank.boardRules))
        boardBusNode.addChildNode(makeCard(w: 0.72, h: 0.36, img: bank.boardBus))

        rootNode.addChildNode(envelopeNode)
        rootNode.addChildNode(photoNode)
        rootNode.addChildNode(boardRulesNode)
        rootNode.addChildNode(boardBusNode)
    }

    private func buildLights() {
        // Warm bright top-left key light (creates signature @yan_animation3 glossy bevel specular highlight!)
        sunLight.light = SCNLight()
        sunLight.light?.type = .directional
        sunLight.light?.intensity = 1040
        sunLight.light?.color = NSColor(calibratedRed: 1.0, green: 0.96, blue: 0.88, alpha: 1.0)
        sunLight.light?.castsShadow = true
        sunLight.light?.shadowMapSize = CGSize(width: 2048, height: 2048)
        sunLight.light?.shadowSampleCount = 12
        sunLight.light?.shadowRadius = 2.8
        sunLight.light?.orthographicScale = 3.2
        sunLight.eulerAngles = v3(-0.62, -0.58, 0)
        rootNode.addChildNode(sunLight)

        // Soft lavender-sky bounce fill (gives charming warm-vs-cool toon shadow depth!)
        fillLight.light = SCNLight()
        fillLight.light?.type = .directional
        fillLight.light?.intensity = 520
        fillLight.light?.color = NSColor(calibratedRed: 0.84, green: 0.88, blue: 1.0, alpha: 1.0)
        fillLight.eulerAngles = v3(0.28, 0.75, 0)
        rootNode.addChildNode(fillLight)

        // Warm golden rim light separating silhouettes cleanly
        rimLight.light = SCNLight()
        rimLight.light?.type = .directional
        rimLight.light?.intensity = 460
        rimLight.light?.color = NSColor(calibratedRed: 1.0, green: 0.90, blue: 0.72, alpha: 1.0)
        rimLight.eulerAngles = v3(-0.35, 2.75, 0)
        rootNode.addChildNode(rimLight)

        ambLight.light = SCNLight()
        ambLight.light?.type = .ambient
        ambLight.light?.intensity = 340
        ambLight.light?.color = NSColor(calibratedRed: 0.92, green: 0.90, blue: 0.96, alpha: 1.0)
        rootNode.addChildNode(ambLight)
    }

    func resetProps() {
        waterStreamNode.isHidden = true
        stopwatchNode.isHidden = true
        phoneNode.isHidden = true
        clickPenNode.isHidden = true
        envelopeNode.isHidden = true
        photoNode.isHidden = true
        boardRulesNode.isHidden = false
        boardRulesNode.position = v3(-0.62, 1.38, 0.08)
        boardRulesNode.eulerAngles = v3(0, 0.10, 0)
        boardBusNode.isHidden = false
        boardBusNode.position = v3(0.62, 1.38, 0.08)
        boardBusNode.eulerAngles = v3(0, -0.10, 0)
        jerrycanNode.isHidden = false
        jerrycanNode.position = v3(0.36, BlockWorldV2.counterTopY, 0.0)
        jerrycanNode.eulerAngles = v3(0, -0.22, 0)
        plateInnerNode.position = v3(0, 0, 0)
    }

    func setPlatePress(_ depth: Double) {
        plateInnerNode.position = v3(0, -depth, 0)
    }

    func updateWater(active: Bool, time: Double) {
        waterStreamNode.isHidden = !active
        if !active { return }
        let pulse = 0.92 + 0.16 * sin(time * 28.0)
        waterStreamNode.scale = v3(pulse, 1.0, pulse)
        for (i, d) in waterDrops.enumerated() {
            let phase = (time * 3.8 + Double(i) * 0.19).truncatingRemainder(dividingBy: 1.0)
            let ang = Double(i) * 1.4 + time * 3.0
            let rad = 0.025 + phase * 0.065
            d.position = v3(cos(ang) * rad, -0.22 + sin(phase * Double.pi) * 0.075, sin(ang) * rad)
            let sc = 0.7 + 0.6 * sin(phase * Double.pi)
            d.scale = v3(sc, sc, sc)
        }
    }

    func updateStopwatch(seconds: Double, running: Bool, alarmRed: Bool, bank: V2TextureAndFXBank) {
        stopwatchMat.diffuse.contents = bank.stopwatchImage(seconds: seconds, running: running, alarmRed: alarmRed)
    }

    func updatePhone(playing: Bool, energy: Double, time: Double, bank: V2TextureAndFXBank) {
        phoneMat.diffuse.contents = bank.phoneImage(playing: playing, energy: energy, time: time)
    }

    func setMood(dramatic: Bool) {
        if dramatic {
            sunLight.light?.intensity = 720
            fillLight.light?.color = NSColor(calibratedRed: 0.68, green: 0.78, blue: 0.98, alpha: 1.0)
            ambLight.light?.intensity = 230
        } else {
            sunLight.light?.intensity = 1040
            fillLight.light?.color = NSColor(calibratedRed: 0.84, green: 0.88, blue: 1.0, alpha: 1.0)
            ambLight.light?.intensity = 300
        }
    }
}
