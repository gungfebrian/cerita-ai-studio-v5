import Foundation
import SceneKit
import AppKit

// MARK: - Cozy Modern Jakarta Cafe 3D Set & Hero Props (Neutral 5400K IBL + Instant Crimson Rant Rim!)

final class JakartaCafeWorldF03 {
    let cafeGroup = SCNNode()
    let redBagNode = SCNNode()
    let receiptNode = SCNNode()
    let matchaCupNode = SCNNode()
    let teaCupNode = SCNNode()
    let sneakerHeroNode = SCNNode()
    let croffleBoxNode = SCNNode()
    let phoneAlertNode = SCNNode()

    let keyLightNode = SCNNode()
    let fillLightNode = SCNNode()
    let rimLightNode = SCNNode()

    private let dayIBL: CGImage
    private let rantIBL: CGImage
    private var currentRantIBL: Bool? = nil

    init() {
        self.dayIBL = F03TextureBank.makeCafeIBL(rantMode: false)
        self.rantIBL = F03TextureBank.makeCafeIBL(rantMode: true)
        buildLighting()
        buildCafeSet()
        buildProps()
    }

    func bind(to scene: SCNScene) {
        scene.rootNode.addChildNode(keyLightNode)
        scene.rootNode.addChildNode(fillLightNode)
        scene.rootNode.addChildNode(rimLightNode)
        scene.rootNode.addChildNode(cafeGroup)
        scene.rootNode.addChildNode(redBagNode)
        scene.rootNode.addChildNode(receiptNode)
        scene.rootNode.addChildNode(matchaCupNode)
        scene.rootNode.addChildNode(teaCupNode)
        scene.rootNode.addChildNode(sneakerHeroNode)
        scene.rootNode.addChildNode(croffleBoxNode)
        scene.rootNode.addChildNode(phoneAlertNode)
    }

    private func buildLighting() {
        let key = SCNLight()
        key.type = .directional
        key.intensity = 620
        key.castsShadow = true
        key.shadowMode = .deferred
        key.shadowMapSize = CGSize(width: 2048, height: 2048)
        key.shadowRadius = 5.0
        key.shadowSampleCount = 14
        key.shadowBias = 0.030
        key.shadowColor = colorRGB(0.22, 0.28, 0.34, 0.45)
        keyLightNode.light = key
        keyLightNode.eulerAngles = v3(-0.58, 0.50, 0)

        let fill = SCNLight()
        fill.type = .ambient
        fill.intensity = 150
        fill.color = colorRGB(0.80, 0.90, 0.98)
        fillLightNode.light = fill

        let rim = SCNLight()
        rim.type = .directional
        rim.intensity = 300
        rim.color = colorRGB(0.98, 0.97, 0.94)
        rimLightNode.light = rim
        rimLightNode.eulerAngles = v3(-0.30, -2.50, 0)
    }

    /// Smooth or instant switch between Clean Neutral Cafe Daylight (5400K) and Inner-Rant Crimson Volcano!
    func setMood(scene: SCNScene, rantAmount: Double) {
        let r = clamp01(rantAmount)
        let wantRant = r > 0.45
        if currentRantIBL != wantRant {
            currentRantIBL = wantRant
            scene.lightingEnvironment.contents = wantRant ? rantIBL : dayIBL
        }
        scene.lightingEnvironment.intensity = CGFloat(lerp(1.05, 0.48, r))

        if let key = keyLightNode.light {
            key.color = lerpColor(1.00, 0.98, 0.95, 0.84, 0.88, 0.96, r)
            key.intensity = CGFloat(lerp(660, 720, r))
            key.shadowColor = lerpColor(0.22, 0.28, 0.34, 0.16, 0.10, 0.16, r).withAlphaComponent(CGFloat(lerp(0.42, 0.68, r)))
        }
        if let fill = fillLightNode.light {
            fill.intensity = CGFloat(lerp(185, 135, r))
            fill.color = lerpColor(0.78, 0.89, 0.98, 0.36, 0.40, 0.52, r)
        }
        if let rim = rimLightNode.light {
            // Bold crimson inner-volcano rim light pops cleanly on rant beats!
            rim.color = lerpColor(0.98, 0.97, 0.94, 0.98, 0.22, 0.24, r)
            rim.intensity = CGFloat(lerp(280, 880, r))
        }
        scene.background.contents = lerpColor(0.84, 0.90, 0.94, 0.14, 0.15, 0.20, r)
    }

    private func buildCafeSet() {
        let oakMat = SCNMaterial(); oakMat.lightingModel = .physicallyBased; oakMat.diffuse.contents = colorRGB(0.64, 0.49, 0.36); oakMat.roughness.contents = NSNumber(value: 0.62)
        let sageWall = SCNMaterial(); sageWall.lightingModel = .physicallyBased; sageWall.diffuse.contents = colorRGB(0.55, 0.64, 0.59); sageWall.roughness.contents = NSNumber(value: 0.88)
        let creamWall = SCNMaterial(); creamWall.lightingModel = .physicallyBased; creamWall.diffuse.contents = colorRGB(0.92, 0.91, 0.87); creamWall.roughness.contents = NSNumber(value: 0.88)
        let frameMat = SCNMaterial(); frameMat.lightingModel = .physicallyBased; frameMat.diffuse.contents = colorRGB(0.18, 0.20, 0.23); frameMat.roughness.contents = NSNumber(value: 0.45)

        // Oak cafe table top (y = 0.50 -> characters' chests/hoodies/varsity jackets sit proudly above!)
        let table = SCNNode(geometry: SCNBox(width: 2.10, height: 0.055, length: 0.72, chamferRadius: 0.014))
        table.geometry?.firstMaterial = oakMat
        table.position = v3(0, 0.50, 0.26)
        table.castsShadow = true
        cafeGroup.addChildNode(table)

        let leg = SCNNode(geometry: SCNCylinder(radius: 0.055, height: 0.50))
        leg.geometry?.firstMaterial = frameMat
        leg.position = v3(0, 0.24, 0.26)
        cafeGroup.addChildNode(leg)

        // Back cafe wall (sage lower wainscoting + clean off-white upper wall + minimalist black window mullions)
        let lowWall = SCNNode(geometry: SCNBox(width: 6.0, height: 0.95, length: 0.10, chamferRadius: 0))
        lowWall.geometry?.firstMaterial = sageWall
        lowWall.position = v3(0, 0.45, -0.95)
        cafeGroup.addChildNode(lowWall)

        let upWall = SCNNode(geometry: SCNBox(width: 6.0, height: 2.2, length: 0.10, chamferRadius: 0))
        upWall.geometry?.firstMaterial = creamWall
        upWall.position = v3(0, 1.95, -0.98)
        cafeGroup.addChildNode(upWall)

        // Framed modern cafe window panel on right background
        let winGlass = SCNMaterial(); winGlass.lightingModel = .constant; winGlass.diffuse.contents = colorRGB(0.84, 0.92, 0.97)
        let win = SCNNode(geometry: SCNBox(width: 1.55, height: 1.35, length: 0.04, chamferRadius: 0))
        win.geometry?.firstMaterial = winGlass
        win.position = v3(0.55, 1.48, -0.92)
        cafeGroup.addChildNode(win)

        for mx in [-0.22, 0.55, 1.32] {
            let bar = SCNNode(geometry: SCNBox(width: 0.04, height: 1.40, length: 0.07, chamferRadius: 0.005))
            bar.geometry?.firstMaterial = frameMat
            bar.position = v3(mx, 1.48, -0.90)
            cafeGroup.addChildNode(bar)
        }

        // Cute green potted cafe plant in left background corner
        let potMat = SCNMaterial(); potMat.lightingModel = .physicallyBased; potMat.diffuse.contents = colorRGB(0.76, 0.56, 0.44)
        let leafMat = SCNMaterial(); leafMat.lightingModel = .physicallyBased; leafMat.diffuse.contents = colorRGB(0.24, 0.48, 0.32); leafMat.roughness.contents = NSNumber(value: 0.55)
        let pot = SCNNode(geometry: SCNCylinder(radius: 0.12, height: 0.22)); pot.geometry?.firstMaterial = potMat; pot.position = v3(-0.92, 0.85, -0.78); cafeGroup.addChildNode(pot)
        for (lx, ly, rz) in [(-0.08, 0.16, 0.45), (0.06, 0.20, -0.35), (0.0, 0.24, 0.05)] {
            let lf = SCNNode(geometry: SCNSphere(radius: 0.085)); lf.geometry?.firstMaterial = leafMat
            lf.position = v3(-0.92 + lx, 0.96 + ly, -0.76); lf.scale = v3(0.7, 1.3, 0.4); lf.eulerAngles = v3(0, 0, rz)
            cafeGroup.addChildNode(lf)
        }
    }

    private func buildProps() {
        // 1. Shiny Red Hypebeast Shopping Bag (sized cleanly beside Rafi so his face & jacket are 100% unobstructed!)
        let redMat = SCNMaterial(); redMat.lightingModel = .physicallyBased; redMat.diffuse.contents = colorRGB(0.84, 0.14, 0.16); redMat.roughness.contents = NSNumber(value: 0.28); redMat.clearCoat.contents = NSNumber(value: 0.6)
        let bagBody = SCNNode(geometry: SCNBox(width: 0.16, height: 0.17, length: 0.09, chamferRadius: 0.012)); bagBody.geometry?.firstMaterial = redMat; bagBody.castsShadow = true
        redBagNode.addChildNode(bagBody)
        let ropeMat = SCNMaterial(); ropeMat.lightingModel = .physicallyBased; ropeMat.diffuse.contents = colorRGB(0.95, 0.93, 0.90)
        let handle = SCNNode(geometry: SCNTorus(ringRadius: 0.036, pipeRadius: 0.006)); handle.geometry?.firstMaterial = ropeMat
        handle.position = v3(0, 0.092, 0); redBagNode.addChildNode(handle)
        redBagNode.position = v3(0.42, 0.612, 0.34); redBagNode.eulerAngles = v3(0, -0.36, 0)

        // 2. Cafe Receipt Bill (Rp 285.000)
        let recMat = SCNMaterial(); recMat.lightingModel = .physicallyBased; recMat.diffuse.contents = F03TextureBank.makeReceiptTexture(); recMat.roughness.contents = NSNumber(value: 0.85)
        let rec = SCNNode(geometry: SCNBox(width: 0.14, height: 0.004, length: 0.19, chamferRadius: 0.001)); rec.geometry?.firstMaterial = recMat
        receiptNode.addChildNode(rec)
        receiptNode.position = v3(0.02, 0.530, 0.34)

        // 3. Jumbo Iced Matcha Latte Cup (Rafi's flex drink!)
        let cupGlass = SCNMaterial(); cupGlass.lightingModel = .physicallyBased; cupGlass.diffuse.contents = colorRGB(0.92, 0.96, 0.93, 0.72); cupGlass.roughness.contents = NSNumber(value: 0.08); cupGlass.clearCoat.contents = NSNumber(value: 1.0)
        let matchaMat = SCNMaterial(); matchaMat.lightingModel = .physicallyBased; matchaMat.diffuse.contents = colorRGB(0.36, 0.66, 0.32); matchaMat.roughness.contents = NSNumber(value: 0.35)
        let milkMat = SCNMaterial(); milkMat.lightingModel = .physicallyBased; milkMat.diffuse.contents = colorRGB(0.94, 0.93, 0.88)
        let mBase = SCNNode(geometry: SCNCylinder(radius: 0.042, height: 0.11)); mBase.geometry?.firstMaterial = milkMat; mBase.position = v3(0, 0.055, 0); matchaCupNode.addChildNode(mBase)
        let mTop = SCNNode(geometry: SCNCylinder(radius: 0.045, height: 0.07)); mTop.geometry?.firstMaterial = matchaMat; mTop.position = v3(0, 0.145, 0); matchaCupNode.addChildNode(mTop)
        let mShell = SCNNode(geometry: SCNCylinder(radius: 0.048, height: 0.19)); mShell.geometry?.firstMaterial = cupGlass; mShell.position = v3(0, 0.095, 0); matchaCupNode.addChildNode(mShell)
        let straw = SCNNode(geometry: SCNCylinder(radius: 0.005, height: 0.25)); straw.geometry?.firstMaterial = matchaMat; straw.position = v3(0.012, 0.14, 0); straw.eulerAngles = v3(0, 0, -0.14); matchaCupNode.addChildNode(straw)
        matchaCupNode.position = v3(0.16, 0.528, 0.42)

        // 4. Dika's Humble Iced Tea Cup
        let teaMat = SCNMaterial(); teaMat.lightingModel = .physicallyBased; teaMat.diffuse.contents = colorRGB(0.58, 0.34, 0.16)
        let tBody = SCNNode(geometry: SCNCylinder(radius: 0.036, height: 0.12)); tBody.geometry?.firstMaterial = teaMat; tBody.position = v3(0, 0.06, 0); teaCupNode.addChildNode(tBody)
        teaCupNode.position = v3(-0.28, 0.528, 0.38)

        // 5. Hero Gleaming New White/Red Hypebeast Sneaker (Beat 3 Insert!)
        let whiteMat = SCNMaterial(); whiteMat.lightingModel = .physicallyBased; whiteMat.diffuse.contents = colorRGB(0.96, 0.96, 0.95); whiteMat.roughness.contents = NSNumber(value: 0.25); whiteMat.clearCoat.contents = NSNumber(value: 0.5)
        let sole = SCNNode(geometry: SCNBox(width: 0.24, height: 0.038, length: 0.10, chamferRadius: 0.015)); sole.geometry?.firstMaterial = whiteMat; sneakerHeroNode.addChildNode(sole)
        let upper = SCNNode(geometry: SCNBox(width: 0.20, height: 0.075, length: 0.088, chamferRadius: 0.028)); upper.geometry?.firstMaterial = whiteMat; upper.position = v3(-0.01, 0.045, 0); sneakerHeroNode.addChildNode(upper)
        let stripe = SCNNode(geometry: SCNBox(width: 0.12, height: 0.022, length: 0.094, chamferRadius: 0.006)); stripe.geometry?.firstMaterial = redMat; stripe.position = v3(0.01, 0.048, 0); stripe.eulerAngles = v3(0, 0, -0.15); sneakerHeroNode.addChildNode(stripe)
        sneakerHeroNode.position = v3(0.32, 0.20, 0.50)
        sneakerHeroNode.isHidden = true

        // 6. Takeout Croffle Box (Beat 6!)
        let boxMat = SCNMaterial(); boxMat.lightingModel = .physicallyBased; boxMat.diffuse.contents = colorRGB(0.84, 0.70, 0.52); boxMat.roughness.contents = NSNumber(value: 0.85)
        let cBox = SCNNode(geometry: SCNBox(width: 0.19, height: 0.085, length: 0.15, chamferRadius: 0.008)); cBox.geometry?.firstMaterial = boxMat; cBox.castsShadow = true
        croffleBoxNode.addChildNode(cBox)
        let ribbon = SCNNode(geometry: SCNBox(width: 0.195, height: 0.088, length: 0.025, chamferRadius: 0.003)); ribbon.geometry?.firstMaterial = redMat; croffleBoxNode.addChildNode(ribbon)
        croffleBoxNode.position = v3(-0.04, 0.572, 0.34)
        croffleBoxNode.isHidden = true

        // 7. Dika's Glowing PayLater Alert Smartphone (Beat 6!)
        let phMat = SCNMaterial(); phMat.lightingModel = .physicallyBased; phMat.diffuse.contents = colorRGB(0.11, 0.12, 0.15); phMat.metalness.contents = NSNumber(value: 0.6)
        let pBody = SCNNode(geometry: SCNBox(width: 0.086, height: 0.155, length: 0.012, chamferRadius: 0.008)); pBody.geometry?.firstMaterial = phMat; phoneAlertNode.addChildNode(pBody)
        let scrMat = SCNMaterial(); scrMat.lightingModel = .constant; scrMat.diffuse.contents = F03TextureBank.makePaylaterPhoneTexture()
        let scr = SCNNode(geometry: SCNPlane(width: 0.076, height: 0.140)); scr.geometry?.firstMaterial = scrMat; scr.position = v3(0, 0, 0.0066); phoneAlertNode.addChildNode(scr)
        phoneAlertNode.position = v3(-0.18, 0.62, 0.44); phoneAlertNode.eulerAngles = v3(-0.35, 0.18, 0)
        phoneAlertNode.isHidden = true
    }

    func resetFrame() {
        sneakerHeroNode.isHidden = true
        croffleBoxNode.isHidden = true
        phoneAlertNode.isHidden = true
        redBagNode.position = v3(0.42, 0.612, 0.34)
        receiptNode.position = v3(0.02, 0.530, 0.34)
        receiptNode.scale = v3(1, 1, 1)
    }
}
