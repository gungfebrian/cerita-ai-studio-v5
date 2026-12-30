import Foundation
import Metal
import SceneKit
import CoreGraphics
import CoreText
import AppKit
import ImageIO
import UniformTypeIdentifiers
import Darwin

// MARK: - Film 04 Cold-Fluorescent 6000K + 2900K Amber Desk-Lamp Thriller World & Director

final class OfficeThrillerWorld {
    let roomGroup = SCNNode()
    let invoiceNode = SCNNode()
    let receiptNode = SCNNode()
    private let receiptFrontMat = SCNMaterial()
    private let receiptVIPMat = SCNMaterial()
    private let receiptMesh: SCNNode
    let phoneNode = SCNNode()
    let mugNode = SCNNode()

    let keyLight = SCNNode(); let fillLight = SCNNode(); let amberLamp = SCNNode(); let rimLight = SCNNode()

    init() {
        let rGeo = SCNBox(width: 0.16, height: 0.004, length: 0.22, chamferRadius: 0.001)
        receiptFrontMat.lightingModel = .constant; receiptFrontMat.diffuse.contents = F04Tex.makeThermalReceiptTex(backSideVIP: false)
        receiptVIPMat.lightingModel = .constant; receiptVIPMat.diffuse.contents = F04Tex.makeThermalReceiptTex(backSideVIP: true)
        rGeo.firstMaterial = receiptFrontMat
        receiptMesh = SCNNode(geometry: rGeo)
        receiptNode.addChildNode(receiptMesh)
        build()
    }

    func bind(to scene: SCNScene) {
        scene.lightingEnvironment.contents = F04Tex.makeOfficeIBL()
        scene.lightingEnvironment.intensity = 0.85
        scene.background.contents = colorRGB(0.11, 0.16, 0.21)
        for n in [keyLight, fillLight, amberLamp, rimLight, roomGroup, invoiceNode, receiptNode, phoneNode, mugNode] { scene.rootNode.addChildNode(n) }
    }

    private func build() {
        // High-contrast 6000K cold fluorescent key + sharp 2900K amber desk lamp over proof-objects!
        let k = SCNLight(); k.type = .directional; k.intensity = 560; k.color = colorRGB(0.76, 0.88, 0.98)
        k.castsShadow = true; k.shadowMode = .deferred; k.shadowMapSize = CGSize(width: 2048, height: 2048); k.shadowRadius = 4.5; k.shadowBias = 0.028; k.shadowColor = colorRGB(0.06, 0.11, 0.16, 0.68)
        keyLight.light = k; keyLight.eulerAngles = v3(-0.68, 0.42, 0)

        let f = SCNLight(); f.type = .ambient; f.intensity = 125; f.color = colorRGB(0.36, 0.54, 0.66); fillLight.light = f

        let amb = SCNLight(); amb.type = .spot; amb.intensity = 150; amb.color = colorRGB(1.0, 0.80, 0.52)
        amb.spotInnerAngle = 26; amb.spotOuterAngle = 56; amb.attenuationStartDistance = 0.2; amb.attenuationEndDistance = 2.6
        amberLamp.light = amb; amberLamp.position = v3(0.0, 1.48, 0.34); amberLamp.eulerAngles = v3(-Double.pi*0.5, 0, 0)

        let rm = SCNLight(); rm.type = .directional; rm.intensity = 340; rm.color = colorRGB(0.62, 0.84, 0.96); rimLight.light = rm; rimLight.eulerAngles = v3(-0.35, -2.5, 0)

        // Dark walnut accounting desk & cold slate office backdrop
        let deskM = SCNMaterial(); deskM.lightingModel = .physicallyBased; deskM.diffuse.contents = colorRGB(0.24, 0.21, 0.19); deskM.roughness.contents = NSNumber(value: 0.48)
        let desk = SCNNode(geometry: SCNBox(width: 2.4, height: 0.06, length: 0.86, chamferRadius: 0.01)); desk.geometry?.firstMaterial = deskM; desk.position = v3(0, 0.50, 0.26); roomGroup.addChildNode(desk)

        let wallM = SCNMaterial(); wallM.lightingModel = .physicallyBased; wallM.diffuse.contents = colorRGB(0.18, 0.24, 0.29); wallM.roughness.contents = NSNumber(value: 0.88)
        let wall = SCNNode(geometry: SCNBox(width: 6.0, height: 3.0, length: 0.1, chamferRadius: 0)); wall.geometry?.firstMaterial = wallM; wall.position = v3(0, 1.4, -0.95); roomGroup.addChildNode(wall)

        // Venetian office blind stripes on back glass
        let bM = SCNMaterial(); bM.lightingModel = .physicallyBased; bM.diffuse.contents = colorRGB(0.28, 0.36, 0.44)
        for bi in 0..<8 {
            let slat = SCNNode(geometry: SCNBox(width: 2.2, height: 0.03, length: 0.02, chamferRadius: 0)); slat.geometry?.firstMaterial = bM
            slat.position = v3(0, 0.92 + Double(bi)*0.11, -0.88); roomGroup.addChildNode(slat)
        }

        // Proof-Object 1: Raka's Fake Invoice (Rp 18.500.000 — crisp constant readability!)
        let invM = SCNMaterial(); invM.lightingModel = .constant; invM.diffuse.contents = F04Tex.makeInvoiceTex()
        let inv = SCNNode(geometry: SCNBox(width: 0.20, height: 0.004, length: 0.25, chamferRadius: 0.001)); inv.geometry?.firstMaterial = invM
        invoiceNode.addChildNode(inv); invoiceNode.position = v3(0.12, 0.534, 0.32)

        // Proof-Object 2: Wulan's Curled Thermal Receipt (Rp 2.500.000 / 21:47 VIP)
        receiptNode.position = v3(-0.13, 0.536, 0.32)

        // Proof-Object 3: Glowing Bank Authorization Phone (PAK HENDRA BOS)
        let phM = SCNMaterial(); phM.lightingModel = .physicallyBased; phM.diffuse.contents = colorRGB(0.10, 0.12, 0.15); phM.metalness.contents = NSNumber(value: 0.65)
        let pb = SCNNode(geometry: SCNBox(width: 0.11, height: 0.19, length: 0.012, chamferRadius: 0.008)); pb.geometry?.firstMaterial = phM; phoneNode.addChildNode(pb)
        let scM = SCNMaterial(); scM.lightingModel = .constant; scM.diffuse.contents = F04Tex.makeBossPhoneTex()
        let sc = SCNNode(geometry: SCNPlane(width: 0.098, height: 0.175)); sc.geometry?.firstMaterial = scM; sc.position = v3(0,0,0.0066); phoneNode.addChildNode(sc)
        phoneNode.position = v3(0.0, 0.72, 0.42); phoneNode.isHidden = true

        // Ceramic Mug (Peredaan clink prop!)
        let mugM = SCNMaterial(); mugM.lightingModel = .physicallyBased; mugM.diffuse.contents = colorRGB(0.90, 0.90, 0.88); mugM.roughness.contents = NSNumber(value: 0.22)
        let mug = SCNNode(geometry: SCNCylinder(radius: 0.040, height: 0.095)); mug.geometry?.firstMaterial = mugM; mugNode.addChildNode(mug)
        mugNode.position = v3(-0.34, 0.578, 0.36)
    }

    func setReceiptVIP(_ vip: Bool) { receiptMesh.geometry?.firstMaterial = vip ? receiptVIPMat : receiptFrontMat }
    func reset() { phoneNode.isHidden = true; receiptNode.position = v3(-0.13, 0.536, 0.32); invoiceNode.position = v3(0.13, 0.534, 0.32); setReceiptVIP(false) }
}

final class F04Overlay {
    static func draw(into bgra: inout [UInt8], W: Int, H: Int, text: String?, alpha: Double, endCard: Double) {
        let cs = CGColorSpaceCreateDeviceRGB()
        let bi = CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue
        bgra.withUnsafeMutableBytes { raw in
            guard let base = raw.baseAddress, let ctx = CGContext(data: base, width: W, height: H, bitsPerComponent: 8, bytesPerRow: W*4, space: cs, bitmapInfo: bi) else { return }
            let fw = CGFloat(W), fh = CGFloat(H)

            let tag = CGRect(x: fw*0.065, y: fh*0.895, width: fw*0.44, height: fh*0.036)
            let tp = CGPath(roundedRect: tag, cornerWidth: tag.height*0.5, cornerHeight: tag.height*0.5, transform: nil)
            ctx.setFillColor(red: 0.06, green: 0.10, blue: 0.14, alpha: 0.72); ctx.addPath(tp); ctx.fillPath()
            F04Tex.drawLine(ctx: ctx, text: "EP 01 · STRUK TERAKHIR", fontName: "HelveticaNeue-Bold", fontSize: fw*0.028, color: NSColor(calibratedRed: 0.96, green: 0.95, blue: 0.92, alpha: 0.95), cx: tag.midX, cy: tag.midY)

            if let t = text, !t.isEmpty, alpha > 0.01, endCard < 0.05 {
                let lines = t.components(separatedBy: "\n")
                let fs = fw*0.0385, lh = fs*1.34, bh = CGFloat(lines.count)*lh + fh*0.022
                let box = CGRect(x: fw*0.065, y: fh*0.265 - bh*0.5, width: fw*0.84, height: bh)
                let bp = CGPath(roundedRect: box, cornerWidth: 16, cornerHeight: 16, transform: nil)
                ctx.setFillColor(red: 0.05, green: 0.08, blue: 0.12, alpha: CGFloat(0.76*alpha)); ctx.addPath(bp); ctx.fillPath()
                for (i, ln) in lines.enumerated() {
                    let cy = box.maxY - fh*0.014 - CGFloat(i)*lh - lh*0.5
                    F04Tex.drawLine(ctx: ctx, text: ln, fontName: "HelveticaNeue-Medium", fontSize: fs, color: NSColor(calibratedRed: 0.98, green: 0.97, blue: 0.95, alpha: CGFloat(alpha)), cx: box.midX, cy: cy)
                }
            }

            if endCard > 0.01 {
                let a = CGFloat(clamp01(endCard))
                let band = CGRect(x: fw*0.065, y: fh*0.18, width: fw*0.84, height: fh*0.10)
                let ep = CGPath(roundedRect: band, cornerWidth: 18, cornerHeight: 18, transform: nil)
                ctx.setFillColor(red: 0.06, green: 0.09, blue: 0.13, alpha: 0.88*a); ctx.addPath(ep); ctx.fillPath()
                ctx.setStrokeColor(red: 0.92, green: 0.26, blue: 0.28, alpha: 0.85*a); ctx.setLineWidth(2.2); ctx.addPath(ep); ctx.strokePath()
                F04Tex.drawLine(ctx: ctx, text: "Kirim ke grup atau kasih kesempatan?", fontName: "HelveticaNeue-Bold", fontSize: fw*0.036, color: NSColor(calibratedRed: 0.99, green: 0.96, blue: 0.92, alpha: a), cx: band.midX, cy: band.midY + fh*0.018)
                F04Tex.drawLine(ctx: ctx, text: "LANJUT EP 02 · STRUK TERAKHIR  →", fontName: "HelveticaNeue-CondensedBlack", fontSize: fw*0.034, color: NSColor(calibratedRed: 0.96, green: 0.74, blue: 0.30, alpha: a), cx: band.midX, cy: band.midY - fh*0.018)
            }
        }
    }
}

func savePNGF04(_ bytes: UnsafePointer<UInt8>, width: Int, height: Int, path: String) {
    let cs = CGColorSpaceCreateDeviceRGB(), bi = CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue
    guard let ctx = CGContext(data: UnsafeMutableRawPointer(mutating: bytes), width: width, height: height, bitsPerComponent: 8, bytesPerRow: width*4, space: cs, bitmapInfo: bi),
          let img = ctx.makeImage(), let dst = CGImageDestinationCreateWithURL(URL(fileURLWithPath: path) as CFURL, UTType.png.identifier as CFString, 1, nil) else { return }
    CGImageDestinationAddImage(dst, img, nil); CGImageDestinationFinalize(dst)
}

@main
struct StrukTerakhirApp {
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
        let tl = F04Timeline.load("\(epRoot)/Audio/timeline_f04_e01.json")
        let ls = F04LipSync.load("\(epRoot)/Audio/F04_E01_lipsync_30fps.csv")
        guard let dev = MTLCreateSystemDefaultDevice(), let q = dev.makeCommandQueue() else { exit(3) }

        let scene = SCNScene()
        let world = OfficeThrillerWorld(); world.bind(to: scene)
        let wulan = OfficeCharacterRig(isWulan: true); let raka = OfficeCharacterRig(isWulan: false)
        scene.rootNode.addChildNode(wulan.rootNode); scene.rootNode.addChildNode(raka.rootNode)
        let camNode = SCNNode(); camNode.camera = SCNCamera(); scene.rootNode.addChildNode(camNode)
        let renderer = SCNRenderer(device: dev, options: nil); renderer.scene = scene; renderer.pointOfView = camNode; renderer.autoenablesDefaultLighting = false; renderer.isJitteringEnabled = false

        let cD = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: W, height: H, mipmapped: false); cD.usage = [.renderTarget, .shaderRead]; cD.storageMode = .shared
        let cTex = dev.makeTexture(descriptor: cD)!
        let dD = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .depth32Float, width: W, height: H, mipmapped: false); dD.usage = [.renderTarget]; dD.storageMode = .private
        let dTex = dev.makeTexture(descriptor: dD)!
        var bgra = [UInt8](repeating: 0, count: W*H*4)
        let reg = MTLRegionMake2D(0,0,W,H), vp = CGRect(x: 0, y: 0, width: W, height: H)

        func blink(_ t: Double, _ o: Double) -> Double { let c = (t+o).truncatingRemainder(dividingBy: 3.4); return c < 3.18 ? 0 : (c-3.18 < 0.07 ? (c-3.18)/0.07 : max(0, 1-(c-3.25)/0.14)) }

        func renderFrame(_ f: Int) {
            autoreleasepool {
                let t = Double(f)/Double(tl.fps), b = tl.beats, lip = ls.sample(f)
                world.reset()
                var wp = OfficePose(); var rp = OfficePose()
                wp.pos = v3(-0.34, 0, 0.02); wp.yawDeg = 22; wp.mouthOpen = lip.wulan; wp.blink = blink(t, 0.6); wp.breath = t*1.5
                rp.pos = v3(0.34, 0, 0.02);  rp.yawDeg = -22; rp.mouthOpen = lip.raka; rp.blink = blink(t, 1.9); rp.breath = t*1.7

                var camPos = v3(0, 1.02, 2.22), camTgt = v3(0, 0.86, 0.06), fMM = 38.0, fStop = 2.6, endCard = 0.0

                if t < b.b01_end {
                    // B01 HOOK: Overhead macro proof-object snap (Rp 18.500.000 vs BATAL Rp 2.500.000 — razor-sharp!)
                    let u = smoothstep(0.0, b.b01_end, t)
                    world.invoiceNode.position = v3(0.11, 0.534, 0.32)
                    world.receiptNode.position = lerpV3(v3(-0.34, 0.536, 0.32), v3(-0.11, 0.536, 0.32), smoothstep(0.22, 0.62, u))
                    camPos = lerpV3(v3(0.0, 1.05, 0.62), v3(0.0, 0.96, 0.58), u); camTgt = v3(0.0, 0.535, 0.32); fMM = 38.0
                } else if t < b.b02_end {
                    // B02 SETUP: Locked interrogation two-shot; Raka smugly demanding signature
                    rp.emotion = .smugNephew; rp.rArmPitch = 52 + sin(t*6)*6; wp.emotion = .calmBlade
                    camPos = v3(0.02, 1.00, 2.20); camTgt = v3(0.0, 0.86, 0.06); fMM = 36.0
                } else if t < b.b03_end {
                    // B03 ESCALATION: Push-in on Raka leaning aggressively; Wulan pins receipt calmly
                    let u = smoothstep(b.b03_start, b.b03_end, t)
                    rp.emotion = .angryThreat; rp.torsoPitchDeg = 12; rp.rArmPitch = 64
                    wp.emotion = .calmBlade; wp.rArmPitch = 56
                    camPos = lerpV3(v3(0.24, 1.02, 1.48), v3(0.26, 1.00, 1.20), u); camTgt = v3(0.30, 0.90, 0.04); fMM = 48.0
                } else if t < b.b04_end {
                    // B04 TWIST CLIMAX: Macro flip to 21:47 VIP -> cut to Raka collapsing!
                    world.setReceiptVIP(true)
                    wp.emotion = .calmBlade; rp.emotion = .shockedCollapse
                    if t < b.vip_t + 1.8 {
                        camPos = v3(-0.12, 0.86, 0.52); camTgt = v3(-0.12, 0.536, 0.32); fMM = 46.0
                    } else {
                        let u = smoothstep(b.vip_t + 1.8, b.b04_end, t)
                        camPos = lerpV3(v3(-0.28, 1.00, 1.38), v3(-0.28, 1.00, 1.16), u); camTgt = v3(-0.32, 0.92, 0.04); fMM = 52.0
                    }
                } else if t < b.b05_end {
                    // B05 PEREDAAN: 2.55s pure silent tension! Micro push-in on Raka's frozen wide eyes!
                    let u = smoothstep(b.b05_start, b.b05_end, t)
                    world.setReceiptVIP(true); rp.emotion = .shockedCollapse; rp.headPitchDeg = 4; wp.emotion = .calmBlade
                    camPos = lerpV3(v3(0.30, 1.08, 1.28), v3(0.30, 1.06, 1.02), u); camTgt = v3(0.33, 0.92, 0.04); fMM = 60.0; fStop = 1.9
                } else {
                    // B06 RE-HOOK: Phone reveals PAK HENDRA (OM / BOS) + KIRIM KE GRUP!
                    let u = smoothstep(b.b06_start, b.b06_end, t)
                    world.phoneNode.isHidden = false
                    world.phoneNode.position = v3(-0.02, 0.78, 0.50); world.phoneNode.eulerAngles = v3(-0.08, 0.05, 0)
                    wp.emotion = .checkmate; rp.emotion = .shockedCollapse
                    camPos = lerpV3(v3(-0.02, 0.84, 1.14), v3(-0.02, 0.82, 0.94), u); camTgt = v3(-0.02, 0.78, 0.50); fMM = 50.0; fStop = 2.0
                    endCard = smoothstep(b.b06_end - 1.25, b.b06_end - 0.85, t)
                }

                wulan.apply(wp); raka.apply(rp)
                camNode.position = camPos; camNode.look(at: camTgt)
                if let c = camNode.camera {
                    c.zNear = 0.04; c.zFar = 35; c.focalLength = CGFloat(fMM); c.sensorHeight = 36
                    c.wantsHDR = true; c.wantsExposureAdaptation = false; c.exposureOffset = -0.25; c.whitePoint = 1.38
                    c.screenSpaceAmbientOcclusionIntensity = 1.50; c.screenSpaceAmbientOcclusionRadius = 0.12; c.screenSpaceAmbientOcclusionBias = 0.014
                    c.wantsDepthOfField = true; c.focusDistance = CGFloat(max(0.15, distV3(camPos, camTgt))); c.fStop = CGFloat(fStop)
                    c.vignettingIntensity = 0.28; c.saturation = 0.92; c.contrast = 0.14
                }

                SCNTransaction.begin(); SCNTransaction.animationDuration = 0; SCNTransaction.disableActions = true; SCNTransaction.commit(); SCNTransaction.flush()
                renderer.update(atTime: t)
                let rpd = MTLRenderPassDescriptor()
                rpd.colorAttachments[0].texture = cTex; rpd.colorAttachments[0].loadAction = .clear; rpd.colorAttachments[0].storeAction = .store
                rpd.colorAttachments[0].clearColor = MTLClearColor(red: 0.10, green: 0.15, blue: 0.20, alpha: 1)
                rpd.depthAttachment.texture = dTex; rpd.depthAttachment.loadAction = .clear; rpd.depthAttachment.storeAction = .dontCare; rpd.depthAttachment.clearDepth = 1
                guard let cb = q.makeCommandBuffer() else { return }
                renderer.render(withViewport: vp, commandBuffer: cb, passDescriptor: rpd); cb.commit(); cb.waitUntilCompleted()
                bgra.withUnsafeMutableBytes { if let base = $0.baseAddress { cTex.getBytes(base, bytesPerRow: W*4, from: reg, mipmapLevel: 0) } }

                let ln = tl.activeLine(at: t)
                let al = ln.map { smoothstep($0.start - 0.03, $0.start + 0.08, t) * (1 - smoothstep($0.end - 0.03, $0.end + 0.08, t)) } ?? 0
                F04Overlay.draw(into: &bgra, W: W, H: H, text: ln?.sub, alpha: al, endCard: endCard)
            }
        }

        let t0 = CFAbsoluteTimeGetCurrent()
        if mode == "keyframes" {
            let b = tl.beats
            let kfs: [(String, Double)] = [
                ("01_ProofHook", 2.0), ("02_RakaSmug", b.b02_start+1.8), ("03_RakaThreat", b.b03_start+2.0),
                ("04_VIPFlip", b.vip_t+0.8), ("05_WulanBlade", b.b04_end-1.2),
                ("06_Peredaan", b.b05_start+1.3), ("07_BossPhone", b.b06_start+1.8), ("08_Ultimatum", b.b06_end-2.2),
                ("09_EndCard", b.b06_end-0.35), ("10_InvoiceMacro", 0.5)
            ]
            try? FileManager.default.createDirectory(atPath: outDir, withIntermediateDirectories: true)
            for (nm, kt) in kfs { renderFrame(max(0, min(tl.total_frames-1, Int((kt*Double(tl.fps)).rounded())))); bgra.withUnsafeBufferPointer { savePNGF04($0.baseAddress!, width: W, height: H, path: "\(outDir)/KF_\(nm).png") } }
            fputs(String(format: "KF_DONE peak=%.1f MiB\n", MemTelF04.peak()), stderr); return
        }
        for f in 0..<tl.total_frames {
            renderFrame(f)
            if bgra.withUnsafeBytes({ fwrite($0.baseAddress!, 1, $0.count, stdout) }) != bgra.count { exit(6) }
        }
        fflush(stdout)
        fputs(String(format: "STREAM_DONE frames=%d elapsed=%.2fs peak=%.1f MiB\n", tl.total_frames, CFAbsoluteTimeGetCurrent()-t0, MemTelF04.peak()), stderr)
    }
}
