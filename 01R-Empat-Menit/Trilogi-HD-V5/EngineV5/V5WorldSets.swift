import Foundation
import SceneKit
import AppKit

// MARK: - Authentic Indonesian Coastal Trilogy Sets (V5 Full-HD 4x MSAA)
// Set A: Depot Air Isi Ulang Galon 19L (Aqua-style ribbed blue 19L gallons + stainless UV filling bay + coastal sea/palms outside!)
// Set B: Halte Bus Kayu Pesisir (BUS TERAKHIR 17.00 shelter, warm hanging bulb, road + arriving coastal bus headlights!)
// Set C: Interior Bus Pesisir Senja (two-seater blue vinyl seats, handrails, golden ocean sunset window!)
// All hero handheld props are parent-linkable directly to character hand sockets (ZERO floating props!)

enum WorldMoodV5 { case depotMorning, depotFlashback, halteDusk, busSunset }

final class PulauLamatWorldV5 {
    // Three distinct environmental sets
    let depotGroup = SCNNode()
    let halteGroup = SCNNode()
    let busInteriorGroup = SCNNode()

    // Depot interactive elements
    let depotWaterFillCyl = SCNNode()
    let depotPourStream = SCNNode()
    let depotBubbles: [SCNNode] = (0..<8).map { _ in SCNNode() }
    let depotGallonAtBay = SCNNode()
    let padLED1 = SCNNode()
    let padLED2 = SCNNode()
    let padFlashLight = SCNNode()
    let depotRulePlacard = SCNNode()

    // Halte interactive elements
    let busArrivalNode = SCNNode()
    let busHeadlightL = SCNNode()
    let busHeadlightR = SCNNode()

    // Bus interior parallax elements
    let busOutsideParallax = SCNNode()

    // Parent-linkable Hero Props (moved via attachProp / world placement — ZERO accidental floating!)
    let penNode = SCNNode()
    let stopwatchNode = SCNNode()
    let stopwatchDialMat = SCNMaterial()
    let phoneNode = SCNNode()
    let phoneScreenMat = SCNMaterial()
    let receipt12Node = SCNNode()
    let notebookNode = SCNNode()
    let carryGallonNode = SCNNode()

    // Lights & IBL
    let keyLightNode = SCNNode()
    let ambientLightNode = SCNNode()
    let fillLightNode = SCNNode()
    let rimLightNode = SCNNode()
    let practicalLightNode = SCNNode()

    private let iblMorning: CGImage
    private let iblDusk: CGImage
    private let iblSunset: CGImage
    private var currentIBLMood: WorldMoodV5? = nil
    private var lastStopwatchSec: Int = -99
    private var lastStopwatchRed: Bool = false

    init() {
        self.iblMorning = V5TextureBank.makeCoastalIBL(preset: .morningDepot)
        self.iblDusk = V5TextureBank.makeCoastalIBL(preset: .duskHalte)
        self.iblSunset = V5TextureBank.makeCoastalIBL(preset: .sunsetBus)
        buildDepotSet()
        buildHalteSet()
        buildBusInteriorSet()
        buildHeroProps()
        buildLights()
    }

    func bind(to scene: SCNScene) {
        scene.rootNode.addChildNode(depotGroup)
        scene.rootNode.addChildNode(halteGroup)
        scene.rootNode.addChildNode(busInteriorGroup)
        scene.rootNode.addChildNode(keyLightNode)
        scene.rootNode.addChildNode(ambientLightNode)
        scene.rootNode.addChildNode(fillLightNode)
        scene.rootNode.addChildNode(rimLightNode)
        scene.rootNode.addChildNode(practicalLightNode)
        // Hero props start hidden under root until attached to hands or placed in set
        for p in [penNode, stopwatchNode, phoneNode, receipt12Node, notebookNode, carryGallonNode] {
            p.isHidden = true
            scene.rootNode.addChildNode(p)
        }
    }

    // Helper: Build an authentic transparent ribbed blue 19L Aqua-style Indonesian Gallon!
    func makeAqua19LGallon(fillLevel: Double = 0.92, withCap: Bool = true) -> SCNNode {
        let g = SCNNode()
        let glassMat = SCNMaterial()
        glassMat.lightingModel = .physicallyBased
        glassMat.diffuse.contents = colorRGB(0.28, 0.64, 0.90, 0.44)
        glassMat.roughness.contents = NSNumber(value: 0.14)
        glassMat.metalness.contents = NSNumber(value: 0.05)
        glassMat.clearCoat.contents = NSNumber(value: 0.65)
        glassMat.isDoubleSided = true
        glassMat.transparencyMode = .aOne
        let shell = SCNNode(geometry: makeRibbedGallonShell(radius: 0.112, height: 0.335, material: glassMat))
        shell.castsShadow = true
        g.addChildNode(shell)

        // Inner clear water body
        if fillLevel > 0.02 {
            let wMat = SCNMaterial()
            wMat.lightingModel = .physicallyBased
            wMat.diffuse.contents = colorRGB(0.18, 0.56, 0.86, 0.72)
            wMat.roughness.contents = NSNumber(value: 0.08)
            let h = 0.235 * clamp01(fillLevel)
            let wCyl = SCNNode(geometry: SCNCylinder(radius: 0.098, height: CGFloat(h)))
            wCyl.geometry?.firstMaterial = wMat
            wCyl.position = v3(0, 0.015 + h * 0.5, 0)
            g.addChildNode(wCyl)
        }

        // Iconic bright cobalt blue Aqua-style band label around middle!
        let bandMat = SCNMaterial()
        bandMat.lightingModel = .physicallyBased
        bandMat.diffuse.contents = colorRGB(0.10, 0.36, 0.74)
        bandMat.roughness.contents = NSNumber(value: 0.42)
        let band = SCNNode(geometry: SCNTube(innerRadius: 0.111, outerRadius: 0.114, height: 0.048))
        band.geometry?.firstMaterial = bandMat
        band.position = v3(0, 0.145, 0)
        g.addChildNode(band)

        // Side carry handle loop
        let handleMat = SCNMaterial()
        handleMat.lightingModel = .physicallyBased
        handleMat.diffuse.contents = colorRGB(0.20, 0.50, 0.78)
        handleMat.roughness.contents = NSNumber(value: 0.35)
        let handle = SCNNode(geometry: SCNTorus(ringRadius: 0.036, pipeRadius: 0.009))
        handle.geometry?.firstMaterial = handleMat
        handle.position = v3(0.108, 0.225, 0)
        handle.eulerAngles = v3(Double.pi * 0.5, 0, 0.25)
        g.addChildNode(handle)

        if withCap {
            let capMat = SCNMaterial()
            capMat.lightingModel = .physicallyBased
            capMat.diffuse.contents = colorRGB(0.12, 0.38, 0.78)
            capMat.roughness.contents = NSNumber(value: 0.38)
            let cap = SCNNode(geometry: SCNCylinder(radius: 0.033, height: 0.026))
            cap.geometry?.firstMaterial = capMat
            cap.position = v3(0, 0.342, 0)
            g.addChildNode(cap)
        }
        return g
    }

    // MARK: - SET A: DEPOT AIR ISI ULANG GALON 19L (Coastal Street + Sea Horizon Visible!)
    private func buildDepotSet() {
        // Coastal concrete floor
        let floorMat = SCNMaterial(); floorMat.lightingModel = .physicallyBased
        floorMat.diffuse.contents = colorRGB(0.32, 0.34, 0.36); floorMat.roughness.contents = NSNumber(value: 0.88)
        let floor = SCNNode(geometry: SCNBox(width: 14, height: 0.10, length: 14, chamferRadius: 0))
        floor.geometry?.firstMaterial = floorMat; floor.position = v3(0, -0.05, 0)
        depotGroup.addChildNode(floor)

        // Exterior coastal view behind depot open window/veranda: sea, horizon, palm silhouettes!
        let seaMat = SCNMaterial(); seaMat.lightingModel = .physicallyBased
        seaMat.diffuse.contents = colorRGB(0.14, 0.38, 0.52); seaMat.roughness.contents = NSNumber(value: 0.35)
        let sea = SCNNode(geometry: SCNBox(width: 24, height: 0.08, length: 12, chamferRadius: 0))
        sea.geometry?.firstMaterial = seaMat; sea.position = v3(0, -0.04, -7.8)
        depotGroup.addChildNode(sea)

        let pierMat = SCNMaterial(); pierMat.lightingModel = .physicallyBased
        pierMat.diffuse.contents = colorRGB(0.46, 0.44, 0.40); pierMat.roughness.contents = NSNumber(value: 0.90)
        let pier = SCNNode(geometry: SCNBox(width: 18, height: 0.16, length: 2.2, chamferRadius: 0))
        pier.geometry?.firstMaterial = pierMat; pier.position = v3(0, 0.02, -3.2)
        depotGroup.addChildNode(pier)

        // Coastal palm silhouettes outside right/left
        let trunkMat = SCNMaterial(); trunkMat.lightingModel = .physicallyBased; trunkMat.diffuse.contents = colorRGB(0.30, 0.24, 0.18); trunkMat.roughness.contents = NSNumber(value: 0.92)
        let leafMat = SCNMaterial(); leafMat.lightingModel = .physicallyBased; leafMat.diffuse.contents = colorRGB(0.16, 0.32, 0.20); leafMat.roughness.contents = NSNumber(value: 0.85)
        for px in [-2.6, 2.5] {
            let pNode = SCNNode(); pNode.position = v3(px, 0, -4.6)
            let tr = SCNNode(geometry: SCNCylinder(radius: 0.08, height: 3.0))
            tr.geometry?.firstMaterial = trunkMat; tr.position = v3(0, 1.5, 0); tr.eulerAngles = v3(0, 0, px > 0 ? -0.10 : 0.10)
            pNode.addChildNode(tr)
            for k in 0..<5 {
                let lf = SCNNode(geometry: SCNBox(width: 0.95, height: 0.05, length: 0.22, chamferRadius: 0.02))
                lf.geometry?.firstMaterial = leafMat
                lf.position = v3(px > 0 ? -0.25 : 0.25, 2.95, 0)
                lf.eulerAngles = v3(0.25, Double(k) * 1.25, -0.35)
                pNode.addChildNode(lf)
            }
            depotGroup.addChildNode(pNode)
        }

        // Weathered teal-wood Depot Shop Back Framing (open center window showing sea!)
        let tealWood = SCNMaterial(); tealWood.lightingModel = .physicallyBased
        tealWood.diffuse.contents = V5TextureBank.makeWeatheredWoodTexture(baseR: 0.17, baseG: 0.38, baseB: 0.42, plankCount: 8)
        tealWood.roughness.contents = NSNumber(value: 0.86)

        for sx in [-1.55, 1.55] {
            let wall = SCNNode(geometry: SCNBox(width: 1.50, height: 2.8, length: 0.16, chamferRadius: 0.01))
            wall.geometry?.firstMaterial = tealWood; wall.position = v3(sx, 1.4, -1.35)
            depotGroup.addChildNode(wall)
        }
        // Lower wainscoting wall beneath open coastal window
        let lowWall = SCNNode(geometry: SCNBox(width: 2.0, height: 0.92, length: 0.16, chamferRadius: 0.01))
        lowWall.geometry?.firstMaterial = tealWood; lowWall.position = v3(0, 0.46, -1.35)
        depotGroup.addChildNode(lowWall)

        // Overhead Signboard: "DEPOT AIR ISI ULANG · 1 GALON 19L = 1 INGATAN" (framed cleanly below top HUD pill!)
        let signFrame = SCNNode(geometry: SCNBox(width: 1.66, height: 0.40, length: 0.08, chamferRadius: 0.02))
        signFrame.geometry?.firstMaterial = tealWood; signFrame.position = v3(0, 1.56, -1.25)
        depotGroup.addChildNode(signFrame)
        let signMat = SCNMaterial(); signMat.lightingModel = .constant
        signMat.diffuse.contents = V5TextureBank.makeDepotSignTexture()
        let signFace = SCNNode(geometry: SCNPlane(width: 1.58, height: 0.35))
        signFace.geometry?.firstMaterial = signMat; signFace.position = v3(0, 1.56, -1.20)
        depotGroup.addChildNode(signFace)

        // Wooden Counter Desk (y = 0.46 top surface)
        let darkWood = SCNMaterial(); darkWood.lightingModel = .physicallyBased
        darkWood.diffuse.contents = V5TextureBank.makeWeatheredWoodTexture(baseR: 0.36, baseG: 0.24, baseB: 0.16, plankCount: 4)
        darkWood.roughness.contents = NSNumber(value: 0.80)
        let counterBase = SCNNode(geometry: SCNBox(width: 2.20, height: 0.44, length: 0.56, chamferRadius: 0.01))
        counterBase.geometry?.firstMaterial = tealWood; counterBase.position = v3(0, 0.22, 0.34)
        depotGroup.addChildNode(counterBase)
        let counterTop = SCNNode(geometry: SCNBox(width: 2.30, height: 0.055, length: 0.64, chamferRadius: 0.012))
        counterTop.geometry?.firstMaterial = darkWood; counterTop.position = v3(0, 0.465, 0.34)
        depotGroup.addChildNode(counterTop)

        // --- AUTHENTIC STAINLESS STEEL DEPOT GALON FILLING BAY (Right side of counter, x = +0.58) ---
        let steelMat = SCNMaterial(); steelMat.lightingModel = .physicallyBased
        steelMat.diffuse.contents = colorRGB(0.68, 0.72, 0.76); steelMat.metalness.contents = NSNumber(value: 0.78); steelMat.roughness.contents = NSNumber(value: 0.26)
        let bay = SCNNode(); bay.position = v3(0.58, 0.495, 0.30)
        depotGroup.addChildNode(bay)

        let bayBack = SCNNode(geometry: SCNBox(width: 0.42, height: 0.58, length: 0.03, chamferRadius: 0.005))
        bayBack.geometry?.firstMaterial = steelMat; bayBack.position = v3(0, 0.29, -0.16); bay.addChildNode(bayBack)
        let bayRoof = SCNNode(geometry: SCNBox(width: 0.42, height: 0.04, length: 0.34, chamferRadius: 0.005))
        bayRoof.geometry?.firstMaterial = steelMat; bayRoof.position = v3(0, 0.56, 0); bay.addChildNode(bayRoof)
        let bayBase = SCNNode(geometry: SCNBox(width: 0.42, height: 0.025, length: 0.34, chamferRadius: 0.004))
        bayBase.geometry?.firstMaterial = steelMat; bayBase.position = v3(0, 0.012, 0); bay.addChildNode(bayBase)
        for sx in [-0.20, 0.20] {
            let pillar = SCNNode(geometry: SCNBox(width: 0.025, height: 0.56, length: 0.34, chamferRadius: 0.004))
            pillar.geometry?.firstMaterial = steelMat; pillar.position = v3(sx, 0.29, 0); bay.addChildNode(pillar)
        }

        // Iconic Indonesian Depot Blue UV Sterilizer Bar inside bay!
        let uvMat = SCNMaterial(); uvMat.lightingModel = .constant; uvMat.diffuse.contents = colorRGB(0.28, 0.72, 1.0)
        let uvTube = SCNNode(geometry: SCNCylinder(radius: 0.010, height: 0.34))
        uvTube.geometry?.firstMaterial = uvMat; uvTube.eulerAngles = v3(0, 0, Double.pi * 0.5); uvTube.position = v3(0, 0.525, -0.10)
        bay.addChildNode(uvTube)

        // Stainless Faucet Nozzle centered directly above gallon mouth!
        let nozzle = SCNNode(geometry: SCNCylinder(radius: 0.014, height: 0.095))
        nozzle.geometry?.firstMaterial = steelMat; nozzle.position = v3(0, 0.495, 0.0)
        bay.addChildNode(nozzle)

        // Hero Transparent Ribbed Blue 19L Gallon inside Stainless Bay (empty shell + animated rising water!)
        let emptyShell = makeAqua19LGallon(fillLevel: 0.0, withCap: false)
        depotGallonAtBay.addChildNode(emptyShell)
        depotGallonAtBay.position = v3(0, 0.025, 0.0)
        bay.addChildNode(depotGallonAtBay)

        let waterMat = SCNMaterial(); waterMat.lightingModel = .physicallyBased
        waterMat.diffuse.contents = colorRGB(0.22, 0.64, 0.94, 0.78); waterMat.roughness.contents = NSNumber(value: 0.05)
        let wGeo = SCNCylinder(radius: 0.098, height: 0.24)
        wGeo.firstMaterial = waterMat
        depotWaterFillCyl.geometry = wGeo
        depotWaterFillCyl.position = v3(0, 0.025, 0)
        depotWaterFillCyl.scale = v3(1, 0.02, 1)
        depotGallonAtBay.addChildNode(depotWaterFillCyl)

        let streamMat = SCNMaterial(); streamMat.lightingModel = .physicallyBased
        streamMat.diffuse.contents = colorRGB(0.64, 0.90, 1.0, 0.85); streamMat.roughness.contents = NSNumber(value: 0.02)
        let sGeo = SCNCylinder(radius: 0.010, height: 0.42)
        sGeo.firstMaterial = streamMat
        depotPourStream.geometry = sGeo
        depotPourStream.position = v3(0, 0.26, 0)
        depotPourStream.isHidden = true
        bay.addChildNode(depotPourStream)

        // Rising clear bubbles inside gallon during fill!
        let bubMat = SCNMaterial(); bubMat.lightingModel = .constant; bubMat.diffuse.contents = colorRGB(0.84, 0.96, 1.0, 0.88)
        for b in depotBubbles {
            b.geometry = SCNSphere(radius: 0.008)
            b.geometry?.firstMaterial = bubMat
            b.isHidden = true
            depotGallonAtBay.addChildNode(b)
        }

        // Reserve stack of relatable Blue 19L Aqua-style Gallons on left crate (instantly screams "Depot Air Isi Ulang"!)
        let crate = SCNNode(geometry: SCNBox(width: 0.68, height: 0.24, length: 0.48, chamferRadius: 0.01))
        crate.geometry?.firstMaterial = darkWood; crate.position = v3(-0.98, 0.12, -0.78)
        depotGroup.addChildNode(crate)
        for (gx, gz) in [(-1.12, -0.76), (-0.84, -0.76), (-0.98, -0.96)] {
            let rg = makeAqua19LGallon(fillLevel: 0.94, withCap: true)
            rg.position = v3(gx, 0.24, gz)
            depotGroup.addChildNode(rg)
        }
        // Extra full gallon standing next to counter right!
        let rgR = makeAqua19LGallon(fillLevel: 0.95, withCap: true)
        rgR.position = v3(1.18, 0.0, -0.62)
        depotGroup.addChildNode(rgR)

        // Copper Memory Scanner Pad on counter center (x = +0.04, z = 0.36)
        let copperMat = SCNMaterial(); copperMat.lightingModel = .physicallyBased
        copperMat.diffuse.contents = colorRGB(0.68, 0.42, 0.24); copperMat.metalness.contents = NSNumber(value: 0.72); copperMat.roughness.contents = NSNumber(value: 0.32)
        let padBase = SCNNode(geometry: SCNBox(width: 0.24, height: 0.028, length: 0.20, chamferRadius: 0.006))
        padBase.geometry?.firstMaterial = darkWood; padBase.position = v3(0.04, 0.506, 0.36)
        depotGroup.addChildNode(padBase)
        let padPlate = SCNNode(geometry: SCNBox(width: 0.19, height: 0.012, length: 0.15, chamferRadius: 0.004))
        padPlate.geometry?.firstMaterial = copperMat; padPlate.position = v3(0.04, 0.524, 0.36)
        depotGroup.addChildNode(padPlate)

        for (led, lx) in [(padLED1, -0.02), (padLED2, 0.04)] {
            led.geometry = SCNSphere(radius: 0.009)
            let lm = SCNMaterial(); lm.lightingModel = .constant; lm.diffuse.contents = colorRGB(0.24, 0.26, 0.24)
            led.geometry?.firstMaterial = lm
            led.position = v3(lx, 0.532, 0.275)
            depotGroup.addChildNode(led)
        }
        let pl = SCNLight(); pl.type = .omni; pl.color = colorRGB(0.55, 0.88, 1.0); pl.intensity = 0; pl.attenuationEndDistance = 1.6
        padFlashLight.light = pl; padFlashLight.position = v3(0.04, 0.68, 0.36)
        depotGroup.addChildNode(padFlashLight)

        // Laminated Rule Placard on counter/pillar: "BATAS 12 KALI = LUPA SELAMANYA" (.constant for crisp readability!)
        let rpBack = SCNNode(geometry: SCNBox(width: 0.32, height: 0.24, length: 0.014, chamferRadius: 0.004))
        rpBack.geometry?.firstMaterial = darkWood
        let rpMat = SCNMaterial(); rpMat.lightingModel = .constant; rpMat.diffuse.contents = V5TextureBank.makeRulePlacardTexture()
        let rpFace = SCNNode(geometry: SCNPlane(width: 0.30, height: 0.22))
        rpFace.geometry?.firstMaterial = rpMat; rpFace.position = v3(0, 0, 0.008)
        depotRulePlacard.addChildNode(rpBack); depotRulePlacard.addChildNode(rpFace)
        depotRulePlacard.position = v3(0.58, 1.24, 0.14)
        depotGroup.addChildNode(depotRulePlacard)
    }

    // MARK: - SET B: HALTE BUS KAYU PESISIR ("BUS TERAKHIR 17.00")
    private func buildHalteSet() {
        // Coastal road + concrete curb
        let roadMat = SCNMaterial(); roadMat.lightingModel = .physicallyBased
        roadMat.diffuse.contents = colorRGB(0.18, 0.20, 0.23); roadMat.roughness.contents = NSNumber(value: 0.90)
        let road = SCNNode(geometry: SCNBox(width: 18, height: 0.10, length: 14, chamferRadius: 0))
        road.geometry?.firstMaterial = roadMat; road.position = v3(0, -0.05, 1.5)
        halteGroup.addChildNode(road)

        // Distant coastal twilight sea behind shelter
        let seaMat = SCNMaterial(); seaMat.lightingModel = .physicallyBased
        seaMat.diffuse.contents = colorRGB(0.08, 0.18, 0.28); seaMat.roughness.contents = NSNumber(value: 0.32)
        let sea = SCNNode(geometry: SCNBox(width: 24, height: 0.08, length: 12, chamferRadius: 0))
        sea.geometry?.firstMaterial = seaMat; sea.position = v3(0, -0.06, -6.5)
        halteGroup.addChildNode(sea)

        let woodDark = SCNMaterial(); woodDark.lightingModel = .physicallyBased
        woodDark.diffuse.contents = V5TextureBank.makeWeatheredWoodTexture(baseR: 0.32, baseG: 0.22, baseB: 0.16, plankCount: 5)
        woodDark.roughness.contents = NSNumber(value: 0.84)

        let shelterTeal = SCNMaterial(); shelterTeal.lightingModel = .physicallyBased
        shelterTeal.diffuse.contents = V5TextureBank.makeWeatheredWoodTexture(baseR: 0.14, baseG: 0.26, baseB: 0.34, plankCount: 7)
        shelterTeal.roughness.contents = NSNumber(value: 0.88)

        // Halte Bus Shelter Posts, Half-Back Wall (leaves coastal dusk sky & arriving bus clearly visible!) & Roof
        let backWall = SCNNode(geometry: SCNBox(width: 2.30, height: 0.72, length: 0.10, chamferRadius: 0.01))
        backWall.geometry?.firstMaterial = shelterTeal; backWall.position = v3(0, 0.36, -0.45)
        halteGroup.addChildNode(backWall)

        for px in [-1.12, 1.12] {
            for pz in [-0.42, 0.42] {
                let post = SCNNode(geometry: SCNBox(width: 0.08, height: 1.90, length: 0.08, chamferRadius: 0.01))
                post.geometry?.firstMaterial = woodDark; post.position = v3(px, 0.95, pz)
                halteGroup.addChildNode(post)
            }
        }
        let roof = SCNNode(geometry: SCNBox(width: 2.65, height: 0.08, length: 1.35, chamferRadius: 0.01))
        roof.geometry?.firstMaterial = shelterTeal; roof.position = v3(0, 1.94, 0.02); roof.eulerAngles = v3(0.10, 0, 0)
        halteGroup.addChildNode(roof)

        // Hanging warm shelter bulb
        let bulbMat = SCNMaterial(); bulbMat.lightingModel = .constant; bulbMat.diffuse.contents = colorRGB(1.0, 0.86, 0.56)
        let cord = SCNNode(geometry: SCNCylinder(radius: 0.006, height: 0.24))
        cord.geometry?.firstMaterial = roadMat; cord.position = v3(0, 1.78, 0.15); halteGroup.addChildNode(cord)
        let bulb = SCNNode(geometry: SCNSphere(radius: 0.032))
        bulb.geometry?.firstMaterial = bulbMat; bulb.position = v3(0, 1.65, 0.15); halteGroup.addChildNode(bulb)

        // Iconic Halte Bus Signboard mounted visibly inside shelter frame: "HALTE PESISIR · BUS TERAKHIR 17.00"
        let pole = SCNNode(geometry: SCNCylinder(radius: 0.020, height: 1.68))
        pole.geometry?.firstMaterial = roadMat; pole.position = v3(0.64, 0.84, -0.38); halteGroup.addChildNode(pole)
        let signPlate = SCNNode(geometry: SCNBox(width: 0.62, height: 0.30, length: 0.02, chamferRadius: 0.01))
        signPlate.geometry?.firstMaterial = roadMat; signPlate.position = v3(0.64, 1.38, -0.38); halteGroup.addChildNode(signPlate)
        let hsMat = SCNMaterial(); hsMat.lightingModel = .constant; hsMat.diffuse.contents = V5TextureBank.makeHalteSignTexture()
        let hsFace = SCNNode(geometry: SCNPlane(width: 0.58, height: 0.26))
        hsFace.geometry?.firstMaterial = hsMat; hsFace.position = v3(0.64, 1.38, -0.368); halteGroup.addChildNode(hsFace)

        // Wooden Waiting Bench (seat top at y = 0.365!)
        let seat = SCNNode(geometry: SCNBox(width: 1.68, height: 0.055, length: 0.38, chamferRadius: 0.01))
        seat.geometry?.firstMaterial = woodDark; seat.position = v3(-0.10, 0.34, -0.10)
        halteGroup.addChildNode(seat)
        let backrest = SCNNode(geometry: SCNBox(width: 1.68, height: 0.28, length: 0.045, chamferRadius: 0.01))
        backrest.geometry?.firstMaterial = woodDark; backrest.position = v3(-0.10, 0.60, -0.28)
        halteGroup.addChildNode(backrest)
        for lx in [-0.78, 0.58] {
            let leg = SCNNode(geometry: SCNBox(width: 0.07, height: 0.34, length: 0.32, chamferRadius: 0.008))
            leg.geometry?.firstMaterial = woodDark; leg.position = v3(lx, 0.17, -0.10)
            halteGroup.addChildNode(leg)
        }

        // Arriving Coastal Bus Front (for E02 Climax!)
        let busMat = SCNMaterial(); busMat.lightingModel = .physicallyBased
        busMat.diffuse.contents = colorRGB(0.18, 0.36, 0.52); busMat.roughness.contents = NSNumber(value: 0.42)
        let busBody = SCNNode(geometry: SCNBox(width: 1.65, height: 1.95, length: 3.4, chamferRadius: 0.08))
        busBody.geometry?.firstMaterial = busMat; busBody.position = v3(0, 1.15, 0)
        busArrivalNode.addChildNode(busBody)

        let glassMat = SCNMaterial(); glassMat.lightingModel = .physicallyBased
        glassMat.diffuse.contents = colorRGB(0.08, 0.12, 0.18); glassMat.roughness.contents = NSNumber(value: 0.10)
        let wind = SCNNode(geometry: SCNBox(width: 1.48, height: 0.72, length: 0.04, chamferRadius: 0.02))
        wind.geometry?.firstMaterial = glassMat; wind.position = v3(0, 1.48, 1.71)
        busArrivalNode.addChildNode(wind)

        // Bus Amber LED Board: "SISA 1 KURSI · 16:58"
        let ledMat = SCNMaterial(); ledMat.lightingModel = .constant; ledMat.diffuse.contents = V5TextureBank.makeBusLEDTexture()
        let ledBoard = SCNNode(geometry: SCNPlane(width: 1.10, height: 0.24))
        ledBoard.geometry?.firstMaterial = ledMat; ledBoard.position = v3(0, 1.94, 1.715)
        busArrivalNode.addChildNode(ledBoard)

        // Glowing warm bus headlights (soft visual lamps — no harsh character blowout!)
        let hlMat = SCNMaterial(); hlMat.lightingModel = .constant; hlMat.diffuse.contents = colorRGB(1.0, 0.92, 0.68)
        for (hlNode, hx) in [(busHeadlightL, -0.56), (busHeadlightR, 0.56)] {
            let lamp = SCNNode(geometry: SCNCylinder(radius: 0.10, height: 0.04))
            lamp.geometry?.firstMaterial = hlMat; lamp.eulerAngles = v3(Double.pi * 0.5, 0, 0)
            hlNode.addChildNode(lamp)
            hlNode.position = v3(hx, 0.52, 1.72)
            busArrivalNode.addChildNode(hlNode)
        }
        busArrivalNode.position = v3(2.2, 0, -2.4)
        busArrivalNode.eulerAngles = v3(0, -0.58, 0)
        busArrivalNode.isHidden = true
        halteGroup.addChildNode(busArrivalNode)
    }

    // MARK: - SET C: INTERIOR BUS PESISIR SENJA (E03 Finale — Sebangku!)
    private func buildBusInteriorSet() {
        let floorMat = SCNMaterial(); floorMat.lightingModel = .physicallyBased
        floorMat.diffuse.contents = colorRGB(0.20, 0.22, 0.26); floorMat.roughness.contents = NSNumber(value: 0.85)
        let bFloor = SCNNode(geometry: SCNBox(width: 2.6, height: 0.08, length: 4.0, chamferRadius: 0))
        bFloor.geometry?.firstMaterial = floorMat; bFloor.position = v3(0, -0.04, 0)
        busInteriorGroup.addChildNode(bFloor)

        let wallMat = SCNMaterial(); wallMat.lightingModel = .physicallyBased
        wallMat.diffuse.contents = colorRGB(0.26, 0.30, 0.36); wallMat.roughness.contents = NSNumber(value: 0.72)
        // Lower side panel below wide coastal sunset bus window
        let lowPanel = SCNNode(geometry: SCNBox(width: 4.0, height: 0.56, length: 0.10, chamferRadius: 0))
        lowPanel.geometry?.firstMaterial = wallMat; lowPanel.position = v3(0, 0.28, -0.42)
        busInteriorGroup.addChildNode(lowPanel)
        let upperPanel = SCNNode(geometry: SCNBox(width: 4.0, height: 0.45, length: 0.10, chamferRadius: 0))
        upperPanel.geometry?.firstMaterial = wallMat; upperPanel.position = v3(0, 1.65, -0.42)
        busInteriorGroup.addChildNode(upperPanel)
        // Window vertical mullions
        for mx in [-1.05, 0.0, 1.05] {
            let mul = SCNNode(geometry: SCNBox(width: 0.07, height: 1.10, length: 0.11, chamferRadius: 0.01))
            mul.geometry?.firstMaterial = wallMat; mul.position = v3(mx, 1.02, -0.42)
            busInteriorGroup.addChildNode(mul)
        }
        // Overhead chrome handrail + hanging straps
        let chrome = SCNMaterial(); chrome.lightingModel = .physicallyBased
        chrome.diffuse.contents = colorRGB(0.76, 0.78, 0.80); chrome.metalness.contents = NSNumber(value: 0.85); chrome.roughness.contents = NSNumber(value: 0.22)
        let bar = SCNNode(geometry: SCNCylinder(radius: 0.016, height: 3.2))
        bar.geometry?.firstMaterial = chrome; bar.eulerAngles = v3(0, 0, Double.pi * 0.5); bar.position = v3(0, 1.48, 0.20)
        busInteriorGroup.addChildNode(bar)

        // Two-seater coastal blue vinyl bus seat (seat top y = 0.365!)
        let vinylMat = SCNMaterial(); vinylMat.lightingModel = .physicallyBased
        vinylMat.diffuse.contents = colorRGB(0.18, 0.36, 0.54); vinylMat.roughness.contents = NSNumber(value: 0.52)
        let seatCush = SCNNode(geometry: SCNBox(width: 1.18, height: 0.09, length: 0.42, chamferRadius: 0.03))
        seatCush.geometry?.firstMaterial = vinylMat; seatCush.position = v3(0, 0.33, -0.10)
        busInteriorGroup.addChildNode(seatCush)
        let seatBack = SCNNode(geometry: SCNBox(width: 1.18, height: 0.52, length: 0.08, chamferRadius: 0.03))
        seatBack.geometry?.firstMaterial = vinylMat; seatBack.position = v3(0, 0.62, -0.29)
        busInteriorGroup.addChildNode(seatBack)
        let seatFrame = SCNNode(geometry: SCNBox(width: 1.10, height: 0.30, length: 0.32, chamferRadius: 0.01))
        seatFrame.geometry?.firstMaterial = floorMat; seatFrame.position = v3(0, 0.15, -0.10)
        busInteriorGroup.addChildNode(seatFrame)

        // Outside Golden Coastal Sunset Backdrop + Parallax Palm Posts!
        let skyMat = SCNMaterial(); skyMat.lightingModel = .constant
        skyMat.diffuse.contents = colorRGB(0.92, 0.58, 0.32)
        let skyPlane = SCNNode(geometry: SCNPlane(width: 16, height: 5))
        skyPlane.geometry?.firstMaterial = skyMat; skyPlane.position = v3(0, 1.4, -4.5)
        busInteriorGroup.addChildNode(skyPlane)

        let sunMat = SCNMaterial(); sunMat.lightingModel = .constant; sunMat.diffuse.contents = colorRGB(1.0, 0.88, 0.58)
        let sunDisc = SCNNode(geometry: SCNSphere(radius: 0.48))
        sunDisc.geometry?.firstMaterial = sunMat; sunDisc.position = v3(0.42, 1.02, -4.2)
        busInteriorGroup.addChildNode(sunDisc)

        let seaS = SCNMaterial(); seaS.lightingModel = .constant; seaS.diffuse.contents = colorRGB(0.28, 0.34, 0.44)
        let seaPlane = SCNNode(geometry: SCNPlane(width: 16, height: 1.8))
        seaPlane.geometry?.firstMaterial = seaS; seaPlane.position = v3(0, 0.2, -4.3)
        busInteriorGroup.addChildNode(seaPlane)

        // Moving roadside palm poles outside window
        let poleMat = SCNMaterial(); poleMat.lightingModel = .constant; poleMat.diffuse.contents = colorRGB(0.18, 0.14, 0.12)
        for i in -4...4 {
            let p = SCNNode(geometry: SCNCylinder(radius: 0.055, height: 2.2))
            p.geometry?.firstMaterial = poleMat; p.position = v3(Double(i) * 1.4, 1.0, -2.2)
            busOutsideParallax.addChildNode(p)
        }
        busInteriorGroup.addChildNode(busOutsideParallax)
    }

    // MARK: - HERO HAND-LINKABLE PROPS
    private func buildHeroProps() {
        // 1. Sleek Blue Ballpoint Pen (Centered at grip point so palm holds barrel cleanly!)
        let penBlue = SCNMaterial(); penBlue.lightingModel = .physicallyBased
        penBlue.diffuse.contents = colorRGB(0.14, 0.42, 0.82); penBlue.roughness.contents = NSNumber(value: 0.32)
        let silver = SCNMaterial(); silver.lightingModel = .physicallyBased
        silver.diffuse.contents = colorRGB(0.80, 0.82, 0.86); silver.metalness.contents = NSNumber(value: 0.85); silver.roughness.contents = NSNumber(value: 0.22)

        let barrel = SCNNode(geometry: SCNCylinder(radius: 0.0085, height: 0.138))
        barrel.geometry?.firstMaterial = penBlue; barrel.castsShadow = true; penNode.addChildNode(barrel)
        let tip = SCNNode(geometry: SCNCone(topRadius: 0.001, bottomRadius: 0.0085, height: 0.026))
        tip.geometry?.firstMaterial = silver; tip.position = v3(0, 0.082, 0); penNode.addChildNode(tip)
        let clicker = SCNNode(geometry: SCNCylinder(radius: 0.006, height: 0.016))
        clicker.geometry?.firstMaterial = silver; clicker.position = v3(0, -0.074, 0); penNode.addChildNode(clicker)
        let clip = SCNNode(geometry: SCNBox(width: 0.004, height: 0.044, length: 0.006, chamferRadius: 0.001))
        clip.geometry?.firstMaterial = silver; clip.position = v3(0.010, -0.036, 0); penNode.addChildNode(clip)

        // 2. Chrome Pocket Stopwatch (Upright non-mirrored circular SCNPlane dial facing +Z!)
        let body = SCNNode(geometry: SCNCylinder(radius: 0.048, height: 0.018))
        body.geometry?.firstMaterial = silver; body.eulerAngles = v3(Double.pi * 0.5, 0, 0); stopwatchNode.addChildNode(body)
        let crown = SCNNode(geometry: SCNCylinder(radius: 0.009, height: 0.018))
        crown.geometry?.firstMaterial = silver; crown.position = v3(0, 0.056, 0); stopwatchNode.addChildNode(crown)
        stopwatchDialMat.lightingModel = .constant
        stopwatchDialMat.diffuse.contents = V5TextureBank.makeStopwatchDial(seconds: 0, alarmRed: false)
        let dial = SCNNode(geometry: SCNPlane(width: 0.084, height: 0.084))
        dial.geometry?.firstMaterial = stopwatchDialMat
        dial.position = v3(0, 0, 0.0102)
        stopwatchNode.addChildNode(dial)

        // 3. Smartphone with Live .constant Memo Waveform Screen
        let pBodyMat = SCNMaterial(); pBodyMat.lightingModel = .physicallyBased
        pBodyMat.diffuse.contents = colorRGB(0.10, 0.11, 0.14); pBodyMat.roughness.contents = NSNumber(value: 0.30)
        let pBody = SCNNode(geometry: SCNBox(width: 0.074, height: 0.142, length: 0.010, chamferRadius: 0.006))
        pBody.geometry?.firstMaterial = pBodyMat; phoneNode.addChildNode(pBody)
        phoneScreenMat.lightingModel = .constant
        phoneScreenMat.diffuse.contents = V5TextureBank.makePhoneWaveformTexture(level: 0.2, time: 0)
        let pScreen = SCNNode(geometry: SCNPlane(width: 0.066, height: 0.128))
        pScreen.geometry?.firstMaterial = phoneScreenMat; pScreen.position = v3(0, 0, 0.0056)
        phoneNode.addChildNode(pScreen)

        // 4. Thermal Receipt "TRANSAKSI 12/12 · HAPUS PERMANEN" (.constant readable!)
        let rBack = SCNNode(geometry: SCNBox(width: 0.105, height: 0.135, length: 0.003, chamferRadius: 0.001))
        let rBackMat = SCNMaterial(); rBackMat.lightingModel = .physicallyBased; rBackMat.diffuse.contents = colorRGB(0.84, 0.82, 0.76)
        rBack.geometry?.firstMaterial = rBackMat; receipt12Node.addChildNode(rBack)
        let rFaceMat = SCNMaterial(); rFaceMat.lightingModel = .constant; rFaceMat.diffuse.contents = V5TextureBank.makeReceipt12Texture()
        let rFace = SCNNode(geometry: SCNPlane(width: 0.102, height: 0.132))
        rFace.geometry?.firstMaterial = rFaceMat; rFace.position = v3(0, 0, 0.0022)
        receipt12Node.addChildNode(rFace)

        // 5. Open Pocket Notebook ("JANGAN LUPA SARI!" + blue pen sketch, .constant readable!)
        let nbCoverMat = SCNMaterial(); nbCoverMat.lightingModel = .physicallyBased; nbCoverMat.diffuse.contents = colorRGB(0.24, 0.18, 0.14); nbCoverMat.roughness.contents = NSNumber(value: 0.82)
        let nbBase = SCNNode(geometry: SCNBox(width: 0.165, height: 0.125, length: 0.010, chamferRadius: 0.002))
        nbBase.geometry?.firstMaterial = nbCoverMat; notebookNode.addChildNode(nbBase)
        let nbFaceMat = SCNMaterial(); nbFaceMat.lightingModel = .constant; nbFaceMat.diffuse.contents = V5TextureBank.makeNotebookSketchTexture()
        let nbFace = SCNNode(geometry: SCNPlane(width: 0.156, height: 0.116))
        nbFace.geometry?.firstMaterial = nbFaceMat; nbFace.position = v3(0, 0, 0.0058)
        notebookNode.addChildNode(nbFace)

        // 6. Full Carried 19L Blue Aqua-style Gallon (for Bima at Halte & on Dusk Bus!)
        carryGallonNode.addChildNode(makeAqua19LGallon(fillLevel: 0.94, withCap: true))
    }

    // MARK: - CALIBRATED STUDIO 3-POINT LIGHTING (4096×4096 Soft Shadows, Zero Blowout, Zero Crushed Black!)
    private func buildLights() {
        let key = SCNLight(); key.type = .directional; key.castsShadow = true
        key.shadowMapSize = CGSize(width: 4096, height: 4096)
        key.shadowSampleCount = 16; key.shadowRadius = 3.2; key.shadowBias = 1.8
        key.shadowColor = NSColor(calibratedWhite: 0.0, alpha: 0.42)
        key.orthographicScale = 3.2
        keyLightNode.light = key
        keyLightNode.position = v3(1.8, 2.2, 3.0); keyLightNode.look(at: v3(0, 0.72, 0))

        let amb = SCNLight(); amb.type = .ambient
        ambientLightNode.light = amb

        let fill = SCNLight(); fill.type = .directional; fill.castsShadow = false
        fillLightNode.light = fill; fillLightNode.position = v3(-2.4, 1.4, 2.4); fillLightNode.look(at: v3(0, 0.72, 0))

        let rim = SCNLight(); rim.type = .directional; rim.castsShadow = false
        rimLightNode.light = rim; rimLightNode.position = v3(-1.2, 2.0, -2.6); rimLightNode.look(at: v3(0, 0.72, 0))

        let prac = SCNLight(); prac.type = .omni; prac.attenuationStartDistance = 0.6; prac.attenuationEndDistance = 2.8; prac.attenuationFalloffExponent = 2.0
        practicalLightNode.light = prac; practicalLightNode.position = v3(0, 1.65, 0.35)
    }

    func setMood(scene: SCNScene, mood: WorldMoodV5) {
        if currentIBLMood != mood {
            currentIBLMood = mood
            switch mood {
            case .depotMorning, .depotFlashback: scene.lightingEnvironment.contents = iblMorning
            case .halteDusk:                     scene.lightingEnvironment.contents = iblDusk
            case .busSunset:                     scene.lightingEnvironment.contents = iblSunset
            }
        }
        switch mood {
        case .depotMorning:
            // Sweet-spot coastal morning daylight: rich warm tan skin, crisp indigo & terracotta, ZERO whiteout!
            scene.background.contents = colorRGB(0.42, 0.62, 0.74)
            scene.lightingEnvironment.intensity = 0.55
            ambientLightNode.light?.color = colorRGB(0.88, 0.92, 0.96); ambientLightNode.light?.intensity = 340
            keyLightNode.light?.color = colorRGB(1.0, 0.97, 0.92); keyLightNode.light?.intensity = 820
            fillLightNode.light?.color = colorRGB(0.76, 0.88, 0.98); fillLightNode.light?.intensity = 320
            rimLightNode.light?.color = colorRGB(1.0, 0.94, 0.84); rimLightNode.light?.intensity = 220
            practicalLightNode.light?.intensity = 0
        case .depotFlashback:
            // Moody cool-slate memory flashback (clear expressive face, cinematic contrast!)
            scene.background.contents = colorRGB(0.22, 0.32, 0.42)
            scene.lightingEnvironment.intensity = 0.44
            ambientLightNode.light?.color = colorRGB(0.70, 0.80, 0.92); ambientLightNode.light?.intensity = 280
            keyLightNode.light?.color = colorRGB(0.88, 0.93, 0.98); keyLightNode.light?.intensity = 680
            fillLightNode.light?.color = colorRGB(0.58, 0.74, 0.90); fillLightNode.light?.intensity = 260
            rimLightNode.light?.color = colorRGB(0.96, 0.80, 0.58); rimLightNode.light?.intensity = 240
            practicalLightNode.light?.intensity = 0
        case .halteDusk:
            // Moody coastal blue-hour twilight + warm shelter key (rich readable faces, ZERO crushed darks!)
            scene.background.contents = colorRGB(0.11, 0.19, 0.30)
            scene.lightingEnvironment.intensity = 0.44
            ambientLightNode.light?.color = colorRGB(0.60, 0.74, 0.90); ambientLightNode.light?.intensity = 290
            keyLightNode.light?.color = colorRGB(1.0, 0.88, 0.70); keyLightNode.light?.intensity = 760
            fillLightNode.light?.color = colorRGB(0.54, 0.72, 0.92); fillLightNode.light?.intensity = 300
            rimLightNode.light?.color = colorRGB(0.98, 0.78, 0.48); rimLightNode.light?.intensity = 260
            practicalLightNode.light?.intensity = 0
        case .busSunset:
            // Warm cinematic golden sunset through bus windows (glowing warm faces, amber rim!)
            scene.background.contents = colorRGB(0.84, 0.50, 0.28)
            scene.lightingEnvironment.intensity = 0.52
            ambientLightNode.light?.color = colorRGB(0.90, 0.78, 0.68); ambientLightNode.light?.intensity = 330
            keyLightNode.light?.color = colorRGB(1.0, 0.84, 0.60); keyLightNode.light?.intensity = 820
            fillLightNode.light?.color = colorRGB(0.66, 0.78, 0.92); fillLightNode.light?.intensity = 310
            rimLightNode.light?.color = colorRGB(1.0, 0.70, 0.36); rimLightNode.light?.intensity = 300
            practicalLightNode.light?.intensity = 0
        }
    }

    func setGallonFill(level: Double, pouring: Bool, time t: Double) {
        let lvl = clamp(level, 0.02, 0.98)
        depotWaterFillCyl.scale = v3(1.0, lvl, 1.0)
        depotWaterFillCyl.position = v3(0, 0.015 + 0.12 * lvl, 0)
        depotPourStream.isHidden = !pouring
        if pouring {
            let jitter = 1.0 + sin(t * 48.0) * 0.14
            depotPourStream.scale = v3(jitter, 1.0, jitter)
        }
        for (i, b) in depotBubbles.enumerated() {
            b.isHidden = !pouring
            if pouring {
                let phase = (t * 2.2 + Double(i) * 0.31).truncatingRemainder(dividingBy: 1.0)
                let ang = Double(i) * 0.9 + t * 2.0
                let rad = 0.025 + Double(i % 3) * 0.022
                b.position = v3(cos(ang) * rad, 0.02 + phase * 0.22 * lvl, sin(ang) * rad)
            }
        }
    }

    func setPadState(clicks: Int, flash: Double) {
        let green = colorRGB(0.30, 0.92, 0.56), dim = colorRGB(0.22, 0.24, 0.22)
        padLED1.geometry?.firstMaterial?.diffuse.contents = clicks >= 1 ? green : dim
        padLED2.geometry?.firstMaterial?.diffuse.contents = clicks >= 2 ? green : dim
        // Keep omni flash at 0 — crisp glowing green LEDs convey the scan cleanly with ZERO whiteout!
        padFlashLight.light?.intensity = 0
    }

    func updateStopwatchDial(seconds: Double, alarmRed: Bool) {
        let sec = max(0, Int(seconds.rounded(.down)))
        if sec != lastStopwatchSec || alarmRed != lastStopwatchRed {
            lastStopwatchSec = sec; lastStopwatchRed = alarmRed
            stopwatchDialMat.diffuse.contents = V5TextureBank.makeStopwatchDial(seconds: seconds, alarmRed: alarmRed)
        }
    }

    func updatePhoneScreen(level: Double, time t: Double, label: String = "MEMO · 15 MNT LALU") {
        phoneScreenMat.diffuse.contents = V5TextureBank.makePhoneWaveformTexture(level: level, time: t, label: label)
    }
}
