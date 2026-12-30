import Foundation
import SceneKit
import AppKit

// MARK: - Pulau Lamat 3D Sets, Hero Props & Blain Brown Dynamic Lighting Rig

final class PulauLamatWorldV3 {
    let kioskGroup = SCNNode()
    let benchGroup = SCNNode()

    // Hero dynamic props
    let stopwatchNode = SCNNode()
    private let stopwatchDialMat = SCNMaterial()
    private var lastDialKey: String = ""

    let copperPlateNode = SCNNode()
    let plateLedMat = SCNMaterial()
    let waterStreamNode = SCNNode()
    let jerrycanNode = SCNNode()

    let penNode = SCNNode()
    let phoneNode = SCNNode()
    private let phoneScreenMat = SCNMaterial()
    private let phoneScreenCache: [CGImage]
    private var lastPhoneBucket: Int = -1
    let clueEnvelopeNode = SCNNode()
    let dustMotes: [SCNNode] = (0..<18).map { _ in SCNNode() }

    // Pre-baked Neutral Daylight vs Cool Coastal Dusk IBL HDRIs (ZERO per-frame allocation!)
    private let dayIBL: CGImage
    private let duskIBL: CGImage
    private var currentIBLIsDay: Bool? = nil

    // Blain Brown Dynamic Lighting Rig
    let keyLightNode = SCNNode()
    let fillLightNode = SCNNode()
    let rimLightNode = SCNNode()
    let bounceLightNode = SCNNode()
    let phoneLightNode = SCNNode()

    private let skyMat = SCNMaterial()
    private let seaMat = SCNMaterial()

    init() {
        self.dayIBL = V3TextureBank.makeCoastalIBL(warmDaylight: true)
        self.duskIBL = V3TextureBank.makeCoastalIBL(warmDaylight: false)
        // Pre-bake 8 quantized phone waveform levels once at startup (ZERO per-frame CGImage churn!)
        self.phoneScreenCache = (0..<8).map { b in
            V3TextureBank.makePhoneWaveformTexture(level: Double(b) / 7.0, time: Double(b) * 0.45)
        }
        buildLighting()
        buildKioskSet()
        buildBenchSet()
        buildHeroProps()
    }

    func bind(to scene: SCNScene) {
        scene.rootNode.addChildNode(keyLightNode)
        scene.rootNode.addChildNode(fillLightNode)
        scene.rootNode.addChildNode(rimLightNode)
        scene.rootNode.addChildNode(bounceLightNode)
        scene.rootNode.addChildNode(phoneLightNode)
        scene.rootNode.addChildNode(kioskGroup)
        scene.rootNode.addChildNode(benchGroup)
        scene.rootNode.addChildNode(stopwatchNode)
        scene.rootNode.addChildNode(penNode)
        scene.rootNode.addChildNode(phoneNode)
        scene.rootNode.addChildNode(clueEnvelopeNode)
    }

    private func buildLighting() {
        let key = SCNLight()
        key.type = .directional
        key.intensity = 1250
        key.castsShadow = true
        key.shadowMode = .deferred
        key.shadowMapSize = CGSize(width: 2048, height: 2048)
        key.shadowRadius = 5.5
        key.shadowSampleCount = 16
        key.shadowBias = 0.032
        key.shadowColor = colorRGB(0.14, 0.22, 0.30, 0.58)
        keyLightNode.light = key
        keyLightNode.eulerAngles = v3(-0.62, 0.58, 0)

        let fill = SCNLight()
        fill.type = .ambient
        fill.intensity = 480
        fill.color = colorRGB(0.84, 0.90, 0.96)
        fillLightNode.light = fill

        let rim = SCNLight()
        rim.type = .directional
        rim.intensity = 720
        rim.color = colorRGB(1.0, 0.85, 0.62)
        rimLightNode.light = rim
        rimLightNode.eulerAngles = v3(-0.35, -2.45, 0)

        let bounce = SCNLight()
        bounce.type = .omni
        bounce.intensity = 220
        bounce.color = colorRGB(0.95, 0.90, 0.82)
        bounceLightNode.light = bounce
        bounceLightNode.position = v3(0.0, 0.25, 1.35)

        let phoneL = SCNLight()
        phoneL.type = .omni
        phoneL.intensity = 0
        phoneL.attenuationStartDistance = 0.06
        phoneL.attenuationEndDistance = 0.42
        phoneL.color = colorRGB(0.68, 0.88, 1.0)
        phoneLightNode.light = phoneL
    }

    /// Clean Neutral Coastal Daylight (5600K, ZERO sickly yellow cast!) -> Cool Coastal Teal Rembrandt (6500K)
    /// Plus real equirectangular IBL sky environment for rich tactile Pop-Mart vinyl reflections!
    func setLighting(scene: SCNScene, warmth: Double, keyFillRatio: Double, mysteryAmberRim: Double = 0.0, phoneGlow: Double = 0.0) {
        let w = clamp01(warmth)
        let ratio = clamp(keyFillRatio, 2.0, 8.0)

        let wantDayIBL = (w > 0.35)
        if currentIBLIsDay != wantDayIBL {
            currentIBLIsDay = wantDayIBL
            scene.lightingEnvironment.contents = wantDayIBL ? dayIBL : duskIBL
        }
        scene.lightingEnvironment.intensity = CGFloat(lerp(0.55, 1.05, w))

        if let key = keyLightNode.light {
            // Crisp neutral sunlit white in Act 1 (1.00, 0.98, 0.95 — NOT yellow!) -> Cool steel-blue in Act 2
            key.color = lerpColor(0.76, 0.89, 0.98, 1.00, 0.98, 0.94, w)
            key.intensity = CGFloat(lerp(660, 620, w))
            key.shadowColor = lerpColor(0.06, 0.14, 0.22, 0.24, 0.30, 0.36, w).withAlphaComponent(CGFloat(lerp(0.74, 0.42, w)))
        }
        keyLightNode.eulerAngles = v3(lerp(-0.46, -0.58, w), lerp(0.95, 0.50, w), 0)

        if let fill = fillLightNode.light {
            let baseFill = 340.0 / ratio
            fill.intensity = CGFloat(baseFill)
            // Cool sky-blue fill in daylight counterbalances warm skin naturally!
            fill.color = lerpColor(0.24, 0.44, 0.58, 0.78, 0.89, 0.98, w)
        }

        if let rim = rimLightNode.light {
            if mysteryAmberRim > 0.01 {
                rim.color = lerpColor(0.54, 0.80, 0.92, 0.98, 0.82, 0.54, mysteryAmberRim)
                rim.intensity = CGFloat(lerp(320, 620, mysteryAmberRim))
            } else {
                // Clean sunlit cream-white rim (NOT orange!)
                rim.color = lerpColor(0.48, 0.76, 0.88, 0.98, 0.96, 0.90, w)
                rim.intensity = CGFloat(lerp(300, 290, w))
            }
        }

        if let bounce = bounceLightNode.light {
            bounce.intensity = CGFloat(lerp(28, 52, w))
            bounce.color = lerpColor(0.28, 0.46, 0.58, 0.92, 0.92, 0.90, w)
        }

        if let pl = phoneLightNode.light {
            pl.intensity = CGFloat(phoneGlow * 18.0)
        }

        scene.background.contents = lerpColor(0.09, 0.17, 0.24, 0.72, 0.86, 0.95, w)
        skyMat.diffuse.contents = lerpColor(0.11, 0.21, 0.29, 0.80, 0.91, 0.97, w)
        seaMat.diffuse.contents = lerpColor(0.08, 0.19, 0.26, 0.22, 0.52, 0.64, w)
    }

    private func buildKioskSet() {
        let turqWoodMat = SCNMaterial()
        turqWoodMat.lightingModel = .physicallyBased
        turqWoodMat.diffuse.contents = V3TextureBank.makeWeatheredWoodTexture(baseR: 0.24, baseG: 0.49, baseB: 0.52, plankCount: 6)
        turqWoodMat.roughness.contents = NSNumber(value: 0.86)

        let rawWoodMat = SCNMaterial()
        rawWoodMat.lightingModel = .physicallyBased
        rawWoodMat.diffuse.contents = V3TextureBank.makeWeatheredWoodTexture(baseR: 0.56, baseG: 0.45, baseB: 0.34, plankCount: 4)
        rawWoodMat.roughness.contents = NSNumber(value: 0.84)

        let tinRoofMat = SCNMaterial()
        tinRoofMat.lightingModel = .physicallyBased
        tinRoofMat.diffuse.contents = colorRGB(0.46, 0.49, 0.52)
        tinRoofMat.roughness.contents = NSNumber(value: 0.55)
        tinRoofMat.metalness.contents = NSNumber(value: 0.48)

        // Ground coastal sand
        let sandMat = SCNMaterial()
        sandMat.lightingModel = .physicallyBased
        sandMat.diffuse.contents = colorRGB(0.84, 0.79, 0.68)
        sandMat.roughness.contents = NSNumber(value: 0.94)
        let floor = SCNNode(geometry: SCNBox(width: 14, height: 0.2, length: 14, chamferRadius: 0))
        floor.geometry?.firstMaterial = sandMat
        floor.position = v3(0, -0.1, 0)
        kioskGroup.addChildNode(floor)

        // Weathered wooden kiosk counter at waist height (y = 0.44) so shirts, orange patch & hands shine!
        let counterTop = SCNNode(geometry: SCNBox(width: 2.35, height: 0.055, length: 0.48, chamferRadius: 0.012))
        counterTop.geometry?.firstMaterial = rawWoodMat
        counterTop.position = v3(0, 0.44, 0.26)
        counterTop.castsShadow = true
        kioskGroup.addChildNode(counterTop)

        let counterBase = SCNNode(geometry: SCNBox(width: 2.25, height: 0.42, length: 0.42, chamferRadius: 0.008))
        counterBase.geometry?.firstMaterial = turqWoodMat
        counterBase.position = v3(0, 0.21, 0.26)
        counterBase.castsShadow = true
        kioskGroup.addChildNode(counterBase)

        // Left & Right weathered turquoise posts + upper fascia framing open salt-terrace window!
        for sx in [-1.05, 1.05] {
            let post = SCNNode(geometry: SCNBox(width: 0.14, height: 2.35, length: 0.16, chamferRadius: 0.012))
            post.geometry?.firstMaterial = turqWoodMat
            post.position = v3(sx, 1.15, 0.18)
            post.castsShadow = true
            kioskGroup.addChildNode(post)
        }
        let header = SCNNode(geometry: SCNBox(width: 2.38, height: 0.28, length: 0.22, chamferRadius: 0.01))
        header.geometry?.firstMaterial = turqWoodMat
        header.position = v3(0, 1.72, 0.18)
        kioskGroup.addChildNode(header)

        // Left side turquoise plank wall behind Sari (gives rich color depth without blocking open window!)
        let sideWallL = SCNNode(geometry: SCNBox(width: 1.15, height: 2.20, length: 0.10, chamferRadius: 0.008))
        sideWallL.geometry?.firstMaterial = turqWoodMat
        sideWallL.position = v3(-1.12, 1.10, -0.62)
        sideWallL.eulerAngles = v3(0, 0.35, 0)
        kioskGroup.addChildNode(sideWallL)

        // Corrugated tin roof overhang
        for ri in 0..<11 {
            let slat = SCNNode(geometry: SCNCylinder(radius: 0.042, height: 1.55))
            slat.geometry?.firstMaterial = tinRoofMat
            slat.eulerAngles = v3(Double.pi * 0.5 + 0.18, 0, 0)
            slat.position = v3(-1.15 + Double(ri) * 0.23, 1.94, 0.05)
            kioskGroup.addChildNode(slat)
        }

        // Sunlit white salt terraces (`bukit garam putih`) glowing behind the kiosk window!
        let saltMat = SCNMaterial()
        saltMat.lightingModel = .physicallyBased
        saltMat.diffuse.contents = colorRGB(0.97, 0.96, 0.93)
        saltMat.roughness.contents = NSNumber(value: 0.72)
        saltMat.emission.contents = colorRGB(0.08, 0.075, 0.065)

        let terraceSpecs: [(Double, Double, Double, Double, Double, Double)] = [
            (-0.40, 0.28, -3.4, 5.2, 0.56, 1.4),
            ( 0.25, 0.62, -4.4, 5.8, 0.64, 1.5),
            (-0.20, 0.98, -5.6, 6.4, 0.72, 1.6),
            ( 0.50, 1.32, -6.9, 6.8, 0.78, 1.7),
        ]
        for (x, y, z, w, h, d) in terraceSpecs {
            let st = SCNNode(geometry: SCNBox(width: CGFloat(w), height: CGFloat(h), length: CGFloat(d), chamferRadius: 0.14))
            st.geometry?.firstMaterial = saltMat
            st.position = v3(x, y, z)
            kioskGroup.addChildNode(st)
        }

        // Copper Plate with 4 corner brass screws + tiny LED mounted on kiosk counter!
        let copperMat = SCNMaterial()
        copperMat.lightingModel = .physicallyBased
        copperMat.diffuse.contents = colorRGB(0.78, 0.45, 0.24)
        copperMat.metalness.contents = NSNumber(value: 0.84)
        copperMat.roughness.contents = NSNumber(value: 0.26)

        let plateBody = SCNNode(geometry: SCNBox(width: 0.22, height: 0.022, length: 0.18, chamferRadius: 0.008))
        plateBody.geometry?.firstMaterial = copperMat
        copperPlateNode.addChildNode(plateBody)

        let screwMat = SCNMaterial()
        screwMat.lightingModel = .physicallyBased
        screwMat.diffuse.contents = colorRGB(0.55, 0.35, 0.20)
        screwMat.metalness.contents = NSNumber(value: 0.9)
        screwMat.roughness.contents = NSNumber(value: 0.3)
        for sx in [-0.085, 0.085] {
            for sz in [-0.065, 0.065] {
                let sc = SCNNode(geometry: SCNCylinder(radius: 0.009, height: 0.026))
                sc.geometry?.firstMaterial = screwMat
                sc.position = v3(sx, 0.002, sz)
                copperPlateNode.addChildNode(sc)
            }
        }
        plateLedMat.lightingModel = .constant
        plateLedMat.diffuse.contents = colorRGB(0.25, 0.85, 0.55)
        let led = SCNNode(geometry: SCNSphere(radius: 0.009))
        led.geometry?.firstMaterial = plateLedMat
        led.position = v3(0.0, 0.014, -0.065)
        copperPlateNode.addChildNode(led)

        copperPlateNode.position = v3(0.14, 0.480, 0.34)
        kioskGroup.addChildNode(copperPlateNode)

        // Yellow 20L Jerrycan + Chrome Spout & Animated Water Stream
        let jerryMat = SCNMaterial()
        jerryMat.lightingModel = .physicallyBased
        jerryMat.diffuse.contents = V3TextureBank.makeJerrycanLabelTexture()
        jerryMat.roughness.contents = NSNumber(value: 0.38)
        jerryMat.clearCoat.contents = NSNumber(value: 0.30)

        let jcBody = SCNNode(geometry: SCNBox(width: 0.20, height: 0.28, length: 0.15, chamferRadius: 0.032))
        jcBody.geometry?.firstMaterial = jerryMat
        jcBody.castsShadow = true
        jerrycanNode.addChildNode(jcBody)

        let capMat = SCNMaterial()
        capMat.lightingModel = .physicallyBased
        capMat.diffuse.contents = colorRGB(0.76, 0.18, 0.16)
        let cap = SCNNode(geometry: SCNCylinder(radius: 0.028, height: 0.038))
        cap.geometry?.firstMaterial = capMat
        cap.position = v3(-0.045, 0.155, 0)
        jerrycanNode.addChildNode(cap)

        jerrycanNode.position = v3(0.50, 0.605, 0.28)
        jerrycanNode.eulerAngles = v3(0, -0.28, 0)
        kioskGroup.addChildNode(jerrycanNode)

        // Brass faucet above jerrycan + animated water stream
        let faucet = SCNNode(geometry: SCNCylinder(radius: 0.015, height: 0.16))
        faucet.geometry?.firstMaterial = copperMat
        faucet.eulerAngles = v3(0, 0, Double.pi * 0.5)
        faucet.position = v3(0.56, 0.89, 0.28)
        kioskGroup.addChildNode(faucet)

        let waterMat = SCNMaterial()
        waterMat.lightingModel = .physicallyBased
        waterMat.diffuse.contents = colorRGB(0.84, 0.96, 1.0, 0.78)
        waterMat.roughness.contents = NSNumber(value: 0.04)
        waterMat.clearCoat.contents = NSNumber(value: 1.0)
        waterMat.emission.contents = colorRGB(0.18, 0.28, 0.34)
        let wCyl = SCNNode(geometry: SCNCylinder(radius: 0.013, height: 0.22))
        wCyl.geometry?.firstMaterial = waterMat
        waterStreamNode.addChildNode(wCyl)
        waterStreamNode.position = v3(0.48, 0.78, 0.28)
        waterStreamNode.isHidden = true
        kioskGroup.addChildNode(waterStreamNode)

        // Floating golden salt dust motes drifting softly in Act 1 sunbeam!
        let moteMat = SCNMaterial()
        moteMat.lightingModel = .constant
        moteMat.diffuse.contents = colorRGB(1.0, 0.95, 0.80, 0.65)
        for (i, m) in dustMotes.enumerated() {
            let s = SCNNode(geometry: SCNSphere(radius: CGFloat(0.0045 + Double(i % 3) * 0.0022)))
            s.geometry?.firstMaterial = moteMat
            m.addChildNode(s)
            m.position = v3(
                -0.70 + Double((i * 37) % 140) * 0.01,
                0.68 + Double((i * 23) % 85) * 0.01,
                -0.15 + Double((i * 41) % 75) * 0.01
            )
            kioskGroup.addChildNode(m)
        }
    }

    private func buildBenchSet() {
        let turqWallMat = SCNMaterial()
        turqWallMat.lightingModel = .physicallyBased
        turqWallMat.diffuse.contents = V3TextureBank.makeWeatheredWoodTexture(baseR: 0.17, baseG: 0.36, baseB: 0.40, plankCount: 8)
        turqWallMat.roughness.contents = NSNumber(value: 0.88)

        let benchWoodMat = SCNMaterial()
        benchWoodMat.lightingModel = .physicallyBased
        benchWoodMat.diffuse.contents = V3TextureBank.makeWeatheredWoodTexture(baseR: 0.36, baseG: 0.29, baseB: 0.23, plankCount: 4)
        benchWoodMat.roughness.contents = NSNumber(value: 0.86)

        let gravelMat = SCNMaterial()
        gravelMat.lightingModel = .physicallyBased
        gravelMat.diffuse.contents = colorRGB(0.32, 0.35, 0.38)
        gravelMat.roughness.contents = NSNumber(value: 0.95)

        let ground = SCNNode(geometry: SCNBox(width: 14, height: 0.2, length: 14, chamferRadius: 0))
        ground.geometry?.firstMaterial = gravelMat
        ground.position = v3(0, -0.1, 0)
        benchGroup.addChildNode(ground)

        // Weathered coastal turquoise back wall (left-center) opening to dramatic misty sea on right!
        let backWall = SCNNode(geometry: SCNBox(width: 2.30, height: 2.60, length: 0.12, chamferRadius: 0.01))
        backWall.geometry?.firstMaterial = turqWallMat
        backWall.position = v3(-0.65, 1.25, -0.78)
        benchGroup.addChildNode(backWall)

        let cornerPost = SCNNode(geometry: SCNBox(width: 0.14, height: 2.60, length: 0.16, chamferRadius: 0.012))
        cornerPost.geometry?.firstMaterial = turqWallMat
        cornerPost.position = v3(0.54, 1.25, -0.76)
        benchGroup.addChildNode(cornerPost)

        // Distant coastal sea & dusk sky backdrop behind right opening
        seaMat.lightingModel = .physicallyBased
        seaMat.roughness.contents = NSNumber(value: 0.35)
        let sea = SCNNode(geometry: SCNBox(width: 14, height: 0.1, length: 8, chamferRadius: 0))
        sea.geometry?.firstMaterial = seaMat
        sea.position = v3(2.0, -0.04, -5.2)
        benchGroup.addChildNode(sea)

        // Weathered driftwood wooden bench (positioned cleanly at z = -0.12)
        let seat = SCNNode(geometry: SCNBox(width: 1.55, height: 0.055, length: 0.38, chamferRadius: 0.012))
        seat.geometry?.firstMaterial = benchWoodMat
        seat.position = v3(-0.22, 0.34, -0.12)
        seat.castsShadow = true
        benchGroup.addChildNode(seat)

        let backPlank = SCNNode(geometry: SCNBox(width: 1.55, height: 0.14, length: 0.04, chamferRadius: 0.008))
        backPlank.geometry?.firstMaterial = benchWoodMat
        backPlank.position = v3(-0.22, 0.56, -0.32)
        benchGroup.addChildNode(backPlank)

        for lx in [-0.88, 0.44] {
            let leg = SCNNode(geometry: SCNBox(width: 0.08, height: 0.34, length: 0.34, chamferRadius: 0.008))
            leg.geometry?.firstMaterial = benchWoodMat
            leg.position = v3(lx, 0.17, -0.12)
            benchGroup.addChildNode(leg)
        }
    }

    private func buildHeroProps() {
        // 1. Chrome Pocket Stopwatch (crisp SCNPlane dial + brushed steel case + top crown ring)
        let chromeMat = SCNMaterial()
        chromeMat.lightingModel = .physicallyBased
        chromeMat.diffuse.contents = colorRGB(0.84, 0.86, 0.89)
        chromeMat.metalness.contents = NSNumber(value: 0.92)
        chromeMat.roughness.contents = NSNumber(value: 0.18)

        let swCase = SCNNode(geometry: SCNCylinder(radius: 0.068, height: 0.022))
        swCase.geometry?.firstMaterial = chromeMat
        swCase.eulerAngles = v3(Double.pi * 0.5, 0, 0)
        stopwatchNode.addChildNode(swCase)

        let swCrown = SCNNode(geometry: SCNTorus(ringRadius: 0.018, pipeRadius: 0.0045))
        swCrown.geometry?.firstMaterial = chromeMat
        swCrown.position = v3(0, 0.082, 0)
        stopwatchNode.addChildNode(swCrown)

        let dialPlane = SCNPlane(width: 0.114, height: 0.114)
        dialPlane.cornerRadius = 0.057
        stopwatchDialMat.lightingModel = .constant
        stopwatchDialMat.diffuse.contents = V3TextureBank.makeStopwatchDial(seconds: 0, alarmRed: false)
        dialPlane.firstMaterial = stopwatchDialMat
        let dialNode = SCNNode(geometry: dialPlane)
        dialNode.position = v3(0, 0, 0.0125)
        stopwatchNode.addChildNode(dialNode)
        stopwatchNode.isHidden = true

        // 2. Blue Ballpoint Pen (Sari's recurring prop + Peredaan bench drop!)
        let penBlueMat = SCNMaterial()
        penBlueMat.lightingModel = .physicallyBased
        penBlueMat.diffuse.contents = colorRGB(0.14, 0.42, 0.78)
        penBlueMat.roughness.contents = NSNumber(value: 0.25)
        penBlueMat.clearCoat.contents = NSNumber(value: 0.6)

        let penBody = SCNNode(geometry: SCNCapsule(capRadius: 0.0085, height: 0.155))
        penBody.geometry?.firstMaterial = penBlueMat
        penBody.castsShadow = true
        penNode.addChildNode(penBody)

        let penTip = SCNNode(geometry: SCNCone(topRadius: 0.001, bottomRadius: 0.008, height: 0.024))
        penTip.geometry?.firstMaterial = chromeMat
        penTip.position = v3(0, 0.086, 0)
        penNode.addChildNode(penTip)
        penNode.isHidden = true

        // 3. Dark Smartphone with live animated voice-memo waveform screen!
        let phoneMat = SCNMaterial()
        phoneMat.lightingModel = .physicallyBased
        phoneMat.diffuse.contents = colorRGB(0.12, 0.13, 0.16)
        phoneMat.roughness.contents = NSNumber(value: 0.28)
        phoneMat.metalness.contents = NSNumber(value: 0.55)

        let pBody = SCNNode(geometry: SCNBox(width: 0.082, height: 0.148, length: 0.011, chamferRadius: 0.008))
        pBody.geometry?.firstMaterial = phoneMat
        phoneNode.addChildNode(pBody)

        let screenPlane = SCNPlane(width: 0.072, height: 0.132)
        screenPlane.cornerRadius = 0.006
        phoneScreenMat.lightingModel = .constant
        phoneScreenMat.diffuse.contents = V3TextureBank.makePhoneWaveformTexture(level: 0.1, time: 0.0)
        screenPlane.firstMaterial = phoneScreenMat
        let screenNode = SCNNode(geometry: screenPlane)
        screenNode.position = v3(0, 0, 0.0062)
        phoneNode.addChildNode(screenNode)
        phoneNode.isHidden = true

        // 4. Hero Re-Hook Cream Manila Envelope ("JANGAN BUKA SEBELUM 17.00")
        let envMat = SCNMaterial()
        envMat.lightingModel = .physicallyBased
        envMat.diffuse.contents = V3TextureBank.makeEnvelopeClueTexture()
        envMat.roughness.contents = NSNumber(value: 0.82)
        let envFace = SCNNode(geometry: SCNBox(width: 0.19, height: 0.135, length: 0.008, chamferRadius: 0.002))
        envFace.geometry?.firstMaterial = envMat
        envFace.castsShadow = true
        clueEnvelopeNode.addChildNode(envFace)
        clueEnvelopeNode.isHidden = true
    }

    func updateStopwatch(seconds: Double, alarmRed: Bool) {
        let key = "\(Int(seconds.rounded(.down)))_\(alarmRed ? 1 : 0)"
        if key != lastDialKey {
            lastDialKey = key
            stopwatchDialMat.diffuse.contents = V3TextureBank.makeStopwatchDial(seconds: seconds, alarmRed: alarmRed)
        }
    }

    func updatePhoneScreen(level: Double, time t: Double) {
        let bucket = max(0, min(phoneScreenCache.count - 1, Int((clamp01(level) * 7.0).rounded())))
        if bucket != lastPhoneBucket {
            lastPhoneBucket = bucket
            phoneScreenMat.diffuse.contents = phoneScreenCache[bucket]
        }
    }

    func animateDustMotes(time t: Double, visible: Bool) {
        for (i, m) in dustMotes.enumerated() {
            m.isHidden = !visible
            if visible {
                let bx = -0.70 + Double((i * 37) % 140) * 0.01
                let by = 0.68 + Double((i * 23) % 85) * 0.01
                let bz = -0.15 + Double((i * 41) % 75) * 0.01
                m.position = v3(
                    bx + sin(t * 0.65 + Double(i)) * 0.045,
                    by + cos(t * 0.50 + Double(i) * 1.3) * 0.035,
                    bz + sin(t * 0.40 + Double(i) * 0.7) * 0.025
                )
            }
        }
    }

    func resetFrame() {
        stopwatchNode.isHidden = true
        penNode.isHidden = true
        phoneNode.isHidden = true
        clueEnvelopeNode.isHidden = true
        waterStreamNode.isHidden = true
        plateLedMat.diffuse.contents = colorRGB(0.25, 0.85, 0.55)
    }
}
