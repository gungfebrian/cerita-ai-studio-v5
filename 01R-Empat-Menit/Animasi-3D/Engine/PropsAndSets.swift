import Foundation
import SceneKit
import CoreGraphics
import AppKit
import Darwin

// MARK: - Local Geometry & Material Utilities (Private to PropsAndSets)

@inline(__always)
private func eul(_ rxDeg: Double, _ ryDeg: Double, _ rzDeg: Double) -> SCNVector3 {
    return SCNVector3(deg2rad(rxDeg), deg2rad(ryDeg), deg2rad(rzDeg))
}

@inline(__always)
private func rgb(_ r: Double, _ g: Double, _ b: Double, _ a: Double = 1.0) -> NSColor {
    return NSColor(red: CGFloat(r), green: CGFloat(g), blue: CGFloat(b), alpha: CGFloat(a))
}

private func normalizeV3(_ v: SCNVector3) -> SCNVector3 {
    let x = Double(v.x), y = Double(v.y), z = Double(v.z)
    let len = sqrt(x * x + y * y + z * z)
    if len < 1e-8 { return v3(0, 1, 0) }
    return v3(x / len, y / len, z / len)
}

private func crossV3(_ a: SCNVector3, _ b: SCNVector3) -> SCNVector3 {
    let ax = Double(a.x), ay = Double(a.y), az = Double(a.z)
    let bx = Double(b.x), by = Double(b.y), bz = Double(b.z)
    return v3(ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx)
}

private func makePBRMat(
    color: NSColor,
    roughness: Double = 0.75,
    metalness: Double = 0.0,
    doubleSided: Bool = false
) -> SCNMaterial {
    let m = SCNMaterial()
    m.lightingModel = .physicallyBased
    m.diffuse.contents = color
    m.roughness.contents = NSNumber(value: roughness)
    m.metalness.contents = NSNumber(value: metalness)
    m.isDoubleSided = doubleSided
    return m
}

private func makeTexMat(
    contents: Any,
    roughness: Double = 0.78,
    metalness: Double = 0.0,
    wrapRepeat: (Double, Double)? = nil,
    doubleSided: Bool = false
) -> SCNMaterial {
    let m = SCNMaterial()
    m.lightingModel = .physicallyBased
    m.diffuse.contents = contents
    m.roughness.contents = NSNumber(value: roughness)
    m.metalness.contents = NSNumber(value: metalness)
    m.isDoubleSided = doubleSided
    if let (su, sv) = wrapRepeat {
        m.diffuse.wrapS = .repeat
        m.diffuse.wrapT = .repeat
        m.diffuse.contentsTransform = SCNMatrix4MakeScale(CGFloat(su), CGFloat(sv), 1.0)
    }
    return m
}

/// Box where `+Z` face (index 0) displays `frontMat`, `-Z` (index 2) displays `backMat`, and edges display `edgeMat`.
private func makeCardNode(
    width: Double,
    height: Double,
    thickness: Double,
    chamfer: Double = 0.0,
    frontMat: SCNMaterial,
    backMat: SCNMaterial,
    edgeMat: SCNMaterial
) -> SCNNode {
    let box = SCNBox(
        width: CGFloat(width),
        height: CGFloat(height),
        length: CGFloat(thickness),
        chamferRadius: CGFloat(chamfer)
    )
    box.materials = [frontMat, edgeMat, backMat, edgeMat, edgeMat, edgeMat]
    return SCNNode(geometry: box)
}

/// Custom circular disc facing `+Z` with exact upright UVs (12 o'clock at `+Y`, 3 o'clock at `+X`).
private func makeDiscGeometry(radius: Double, segments: Int = 36) -> SCNGeometry {
    var verts: [SCNVector3] = [v3(0, 0, 0)]
    var norms: [SCNVector3] = [v3(0, 0, 1)]
    var uvs: [CGPoint] = [CGPoint(x: 0.5, y: 0.5)]
    var indices: [UInt32] = []

    for i in 0...segments {
        let ang = (Double(i) / Double(segments)) * 2.0 * Double.pi
        let cx = cos(ang)
        let sy = sin(ang)
        verts.append(v3(cx * radius, sy * radius, 0.0))
        norms.append(v3(0, 0, 1))
        // SceneKit standard CGImage UV: v=0 top (+Y), v=1 bottom (-Y)
        uvs.append(CGPoint(x: 0.5 + 0.5 * cx, y: 0.5 - 0.5 * sy))
    }
    for i in 1...segments {
        indices.append(0)
        indices.append(UInt32(i))
        indices.append(UInt32(i + 1))
    }

    let vSrc = SCNGeometrySource(vertices: verts)
    let nSrc = SCNGeometrySource(normals: norms)
    let tSrc = SCNGeometrySource(textureCoordinates: uvs)
    let elem = SCNGeometryElement(indices: indices, primitiveType: .triangles)
    return SCNGeometry(sources: [vSrc, nSrc, tSrc], elements: [elem])
}

/// Sculpted smooth open wooden canoe hull for Pulau Lamat's stranded *Perahu Cadik* (aligned along X).
private func makeCanoeHullGeometry(length: Double, beam: Double, depth: Double) -> SCNGeometry {
    let uSteps = 20
    let vSteps = 10
    var verts: [SCNVector3] = []
    var norms: [SCNVector3] = []
    var uvs: [CGPoint] = []
    var indices: [UInt32] = []

    verts.reserveCapacity((uSteps + 1) * (vSteps + 1))
    norms.reserveCapacity((uSteps + 1) * (vSteps + 1))
    uvs.reserveCapacity((uSteps + 1) * (vSteps + 1))

    for iu in 0...uSteps {
        let u = Double(iu) / Double(uSteps)       // 0..1 stern to prow
        let s = (u - 0.5) * 2.0                   // -1..+1
        let x = s * (length * 0.5)
        // Tapered canoe profile: full amidships, sharp bow & stern, slight classic sheer lift at ends
        let taper = pow(max(0.0, 1.0 - s * s), 0.58)
        let sheer = 0.14 * s * s
        let rocker = 0.09 * pow(abs(s), 2.4)
        let halfW = (beam * 0.5) * taper

        for iv in 0...vSteps {
            let v = Double(iv) / Double(vSteps)   // 0..1 port gunwale -> keel -> starboard gunwale
            let ang = (v - 0.5) * Double.pi       // -pi/2 .. +pi/2
            let z = sin(ang) * halfW
            let y = rocker + (1.0 - cos(ang)) * depth * (0.45 + 0.55 * taper) + sheer * (1.0 - cos(ang))
            verts.append(v3(x, y, z))

            let nx = s * 0.25 * (1.0 - taper)
            let ny = -cos(ang)
            let nz = sin(ang)
            norms.append(normalizeV3(v3(nx, ny, nz)))
            uvs.append(CGPoint(x: u, y: v))
        }
    }

    let stride = vSteps + 1
    for iu in 0..<uSteps {
        for iv in 0..<vSteps {
            let a = UInt32(iu * stride + iv)
            let b = UInt32((iu + 1) * stride + iv)
            let c = UInt32((iu + 1) * stride + (iv + 1))
            let d = UInt32(iu * stride + (iv + 1))
            indices.append(contentsOf: [a, b, c, a, c, d])
        }
    }

    let vSrc = SCNGeometrySource(vertices: verts)
    let nSrc = SCNGeometrySource(normals: norms)
    let tSrc = SCNGeometrySource(textureCoordinates: uvs)
    let elem = SCNGeometryElement(indices: indices, primitiveType: .triangles)
    return SCNGeometry(sources: [vSrc, nSrc, tSrc], elements: [elem])
}

/// Sculpted curved banana leaf boat/mat geometry (width along X, depth along Z, base near y = 0).
private func makeBananaLeafGeometry(width: Double, depth: Double) -> SCNGeometry {
    let uSteps = 16
    let vSteps = 10
    var verts: [SCNVector3] = []
    var norms: [SCNVector3] = []
    var uvs: [CGPoint] = []
    var indices: [UInt32] = []

    for iu in 0...uSteps {
        let u = Double(iu) / Double(uSteps)
        let sx = (u - 0.5) * 2.0                  // -1..+1 along X
        let x = sx * (width * 0.5)
        // Organic rounded-oval leaf taper
        let leafEnv = pow(max(0.05, 1.0 - 0.72 * sx * sx), 0.55)
        for iv in 0...vSteps {
            let v = Double(iv) / Double(vSteps)
            let sz = (v - 0.5) * 2.0              // -1..+1 along Z
            let z = sz * (depth * 0.5) * leafEnv
            // Gently upturned cup edges + subtle midrib groove + natural coastal ripple
            let cup = 0.018 * (sz * sz) + 0.011 * (sx * sx)
            let ripple = 0.0022 * sin(sx * 5.2) * (sz * sz)
            let midrib = 0.0025 * exp(-sz * sz * 28.0)
            let y = 0.002 + cup + ripple + midrib
            verts.append(v3(x, y, z))
            norms.append(normalizeV3(v3(-0.08 * sx, 1.0, -0.18 * sz)))
            uvs.append(CGPoint(x: u, y: v))
        }
    }

    let stride = vSteps + 1
    for iu in 0..<uSteps {
        for iv in 0..<vSteps {
            let a = UInt32(iu * stride + iv)
            let b = UInt32((iu + 1) * stride + iv)
            let c = UInt32((iu + 1) * stride + (iv + 1))
            let d = UInt32(iu * stride + (iv + 1))
            indices.append(contentsOf: [a, d, c, a, c, b])
        }
    }

    let vSrc = SCNGeometrySource(vertices: verts)
    let nSrc = SCNGeometrySource(normals: norms)
    let tSrc = SCNGeometrySource(textureCoordinates: uvs)
    let elem = SCNGeometryElement(indices: indices, primitiveType: .triangles)
    return SCNGeometry(sources: [vSrc, nSrc, tSrc], elements: [elem])
}

/// Sculpted true half-ovoid egg geometry split along the YZ plane (`x = 0`).
/// When `sideSign == -1`, shell bulges toward `-X` and flat cut face lies on `x = 0` facing `+X`.
/// When `sideSign == +1`, shell bulges toward `+X` and flat cut face lies on `x = 0` facing `-X`.
private func makeHalfEggGeometry(rx: Double, ry: Double, rz: Double, sideSign: Double) -> SCNGeometry {
    let rings = 10
    let segs = 20
    var verts: [SCNVector3] = []
    var norms: [SCNVector3] = []
    var indices: [UInt32] = []

    // Outer domed shell: theta in [0, pi/2], where theta=0 is apex along sideSign*X, theta=pi/2 is cut rim at x=0
    for r in 0...rings {
        let theta = (Double(r) / Double(rings)) * (Double.pi * 0.5)
        let cosT = cos(theta)
        let sinT = sin(theta)
        let x = sideSign * rx * cosT
        for s in 0...segs {
            let phi = (Double(s) / Double(segs)) * 2.0 * Double.pi
            let y = ry * sinT * sin(phi)
            let z = rz * sinT * cos(phi)
            verts.append(v3(x, y, z))
            norms.append(normalizeV3(v3(sideSign * cosT / max(0.001, rx), sinT * sin(phi) / max(0.001, ry), sinT * cos(phi) / max(0.001, rz))))
        }
    }
    let stride = segs + 1
    for r in 0..<rings {
        for s in 0..<segs {
            let a = UInt32(r * stride + s)
            let b = UInt32((r + 1) * stride + s)
            let c = UInt32((r + 1) * stride + (s + 1))
            let d = UInt32(r * stride + (s + 1))
            if sideSign > 0 {
                indices.append(contentsOf: [a, b, c, a, c, d])
            } else {
                indices.append(contentsOf: [a, c, b, a, d, c])
            }
        }
    }

    // Flat cut interior face on x = 0 facing inward (-sideSign, 0, 0)
    let centerIdx = UInt32(verts.count)
    let cutNormal = v3(-sideSign, 0, 0)
    verts.append(v3(0, 0, 0))
    norms.append(cutNormal)

    let rimStart = UInt32(verts.count)
    for s in 0...segs {
        let phi = (Double(s) / Double(segs)) * 2.0 * Double.pi
        verts.append(v3(0, ry * sin(phi), rz * cos(phi)))
        norms.append(cutNormal)
    }
    for s in 0..<segs {
        let p1 = rimStart + UInt32(s)
        let p2 = rimStart + UInt32(s + 1)
        if sideSign > 0 {
            indices.append(contentsOf: [centerIdx, p2, p1])
        } else {
            indices.append(contentsOf: [centerIdx, p1, p2])
        }
    }

    let vSrc = SCNGeometrySource(vertices: verts)
    let nSrc = SCNGeometrySource(normals: norms)
    let elem = SCNGeometryElement(indices: indices, primitiveType: .triangles)
    return SCNGeometry(sources: [vSrc, nSrc], elements: [elem])
}

// MARK: - Parallax Bus Exterior Chunk Record

private struct ParallaxChunk {
    let node: SCNNode
    let baseZ: Double
    let speed: Double
    let span: Double
    let minZ: Double
}

// MARK: - WorldSets

final class WorldSets {
    static let counterTopY: Double = 0.95
    static let copperPlateWorldPos: SCNVector3 = v3(0.02, 0.955, 0.12)
    static let latchWorldPos: SCNVector3 = v3(-0.24, 0.87, 0.25)
    static let faucetSpoutWorldPos: SCNVector3 = v3(0.30, 1.22, 0.04)
    static let jerrycanUnderTapPos: SCNVector3 = v3(0.30, 0.95, 0.04)
    static let benchCenterPos: SCNVector3 = v3(0.0, 0.0, 2.60)
    static let benchSeatY: Double = 0.46
    static let busSeatY: Double = 0.46
    static let busSariPos: SCNVector3 = v3(-0.26, 0.0, 0.0)
    static let busBimaPos: SCNVector3 = v3(0.32, 0.0, 0.0)

    let rootNode: SCNNode
    let kioskRoot: SCNNode
    let busRoot: SCNNode

    // Hero interactive prop nodes (direct children of rootNode so world transforms never clash)
    let copperPlateNode: SCNNode
    let latchNode: SCNNode
    let faucetNode: SCNNode
    let waterStreamNode: SCNNode
    let jerrycanNode: SCNNode
    let boardRulesNode: SCNNode
    let boardBusNode: SCNNode
    let stopwatchNode: SCNNode
    let envelopeNode: SCNNode
    let photoCardNode: SCNNode
    let oldShiftPhotoNode: SCNNode
    let oldCardNode: SCNNode
    let newCardNode: SCNNode
    let clickPenNode: SCNNode
    let smartphoneNode: SCNNode
    let receiptStackNode: SCNNode
    let freshReceiptNode: SCNNode
    let bananaLeafMealNode: SCNNode
    let blueTicket1Node: SCNNode
    let blueTicket2Node: SCNNode
    let jobLetterNode: SCNNode
    let mechanicFolderNode: SCNNode
    let travelBagNode: SCNNode
    let looseThreadNode: SCNNode

    // Scene binding & persistent 4-light cinema rig
    private weak var boundScene: SCNScene?
    private let sunLightNode: SCNNode
    private let bounceLightNode: SCNNode
    private let rimLightNode: SCNNode
    private let ambientLightNode: SCNNode
    private let sunLight: SCNLight
    private let bounceLight: SCNLight
    private let rimLight: SCNLight
    private let ambientLight: SCNLight

    // Sub-node handles for animated hero props (all pre-allocated once)
    private let copperPlateInnerNode: SCNNode
    private let latchHookPivot: SCNNode
    private let waterCoreNode: SCNNode
    private let waterSheenA: SCNNode
    private let waterSheenB: SCNNode
    private let waterSplashRingTop: SCNNode
    private let waterSplashRingDeep: SCNNode
    private var waterDropNodes: [SCNNode] = []
    private let jerrycanCapNode: SCNNode
    private let jerrycanRedStringNode: SCNNode
    private let stopwatchPlungerNode: SCNNode
    private let stopwatchFaceMat: SCNMaterial
    private let phoneScreenMat: SCNMaterial
    private let freshReceiptFrontMat: SCNMaterial
    private let eggLeftHalfNode: SCNNode
    private let eggRightHalfNode: SCNNode
    private let distantBusHeadlightMat: SCNMaterial
    private var busSunShaftNodes: [SCNNode] = []
    private var busParallaxChunks: [ParallaxChunk] = []

    // Pre-allocated mood color constants (zero per-frame NSColor allocations)
    private static let cMorningSun     = rgb(1.00, 0.96, 0.89)
    private static let cMorningBounce  = rgb(0.98, 0.97, 0.94)
    private static let cMorningRim     = rgb(1.00, 0.95, 0.84)
    private static let cMorningAmbient = rgb(0.66, 0.80, 0.86)
    private static let cMorningFog     = rgb(0.93, 0.95, 0.96)
    private static let cMorningShadow  = rgb(0.14, 0.24, 0.30, 0.54)

    private static let cNoonSun        = rgb(1.00, 0.99, 0.96)
    private static let cNoonBounce     = rgb(0.98, 0.98, 0.96)
    private static let cNoonRim        = rgb(1.00, 0.99, 0.95)
    private static let cNoonAmbient    = rgb(0.76, 0.85, 0.92)
    private static let cNoonFog        = rgb(0.91, 0.94, 0.96)
    private static let cNoonShadow     = rgb(0.18, 0.25, 0.32, 0.48)

    private static let cSunsetSun      = rgb(1.00, 0.75, 0.46)
    private static let cSunsetBounce   = rgb(1.00, 0.89, 0.74)
    private static let cSunsetRim      = rgb(1.00, 0.70, 0.35)
    private static let cSunsetAmbient  = rgb(0.48, 0.58, 0.68)
    private static let cSunsetFog      = rgb(0.94, 0.78, 0.60)
    private static let cSunsetShadow   = rgb(0.16, 0.19, 0.28, 0.54)

    private static let cBusSun         = rgb(1.00, 0.74, 0.43)
    private static let cBusBounce      = rgb(1.00, 0.86, 0.66)
    private static let cBusRim         = rgb(1.00, 0.72, 0.38)
    private static let cBusAmbient     = rgb(0.42, 0.56, 0.60)
    private static let cBusFog         = rgb(0.96, 0.79, 0.58)
    private static let cBusShadow      = rgb(0.10, 0.17, 0.22, 0.56)

    private static let cHeadlightOn    = rgb(1.00, 0.86, 0.56)
    private static let cHeadlightOff   = rgb(0.12, 0.13, 0.14)

    // Audio-reactive smartphone waveform energy (driven at 24fps from LipSyncTrack when loaded)
    var audioPhoneEnergy: Double? = nil

    private struct PhoneRenderKey: Equatable {
        let title: String
        let subtitle: String
        let progressStep: Int
        let playing: Bool
        let timeTick: Int
        let energyBucket: Int
    }

    // Dirty-flag state caches (strict zero wasted GPU uploads)
    private var isBusMode: Bool = false
    private var lastEnvTimeOfDay: TimeOfDay? = nil
    private var lastEnvBusMode: Bool? = nil
    private var lastStopwatchCentis: Int = -1
    private var lastStopwatchRunning: Bool? = nil
    private var lastPhoneKey: PhoneRenderKey? = nil
    private var lastFreshReceiptIsBima: Bool? = nil
    private var lastCopperDepth: Double = -1.0
    private var lastEggProgress: Double = -1.0

    // MARK: - Init (Static ONE-TIME Geometry & Material Baking)

    init(textures: TextureBank) {
        self.rootNode = SCNNode()
        self.rootNode.name = "WorldRoot"

        self.kioskRoot = SCNNode()
        self.kioskRoot.name = "KioskRoot"
        self.rootNode.addChildNode(self.kioskRoot)

        self.busRoot = SCNNode()
        self.busRoot.name = "BusRoot"
        self.busRoot.isHidden = true
        self.rootNode.addChildNode(self.busRoot)

        // 4 Persistent Cinema Lights
        let sun = SCNLight()
        sun.type = .directional
        sun.castsShadow = true
        sun.shadowMode = .forward
        sun.shadowMapSize = CGSize(width: 2048, height: 2048)
        sun.shadowSampleCount = 16
        sun.shadowRadius = 3.2
        sun.shadowBias = 0.004
        sun.automaticallyAdjustsShadowProjection = false
        sun.orthographicScale = 4.6
        sun.zNear = 0.5
        sun.zFar = 32.0
        sun.shadowColor = WorldSets.cMorningShadow
        self.sunLight = sun
        let sunNode = SCNNode()
        sunNode.name = "SunLight"
        sunNode.light = sun
        self.sunLightNode = sunNode
        self.rootNode.addChildNode(sunNode)

        let bounce = SCNLight()
        bounce.type = .directional
        bounce.castsShadow = false
        self.bounceLight = bounce
        let bounceNode = SCNNode()
        bounceNode.name = "SaltBounceLight"
        bounceNode.light = bounce
        self.bounceLightNode = bounceNode
        self.rootNode.addChildNode(bounceNode)

        let rim = SCNLight()
        rim.type = .directional
        rim.castsShadow = false
        self.rimLight = rim
        let rimNode = SCNNode()
        rimNode.name = "RimLight"
        rimNode.light = rim
        self.rimLightNode = rimNode
        self.rootNode.addChildNode(rimNode)

        let amb = SCNLight()
        amb.type = .ambient
        self.ambientLight = amb
        let ambNode = SCNNode()
        ambNode.name = "AmbientFillLight"
        ambNode.light = amb
        self.ambientLightNode = ambNode
        self.rootNode.addChildNode(ambNode)

        // Distant bus headlight material (shared with distant bus in kioskRoot)
        let hlMat = makePBRMat(color: rgb(0.90, 0.88, 0.80), roughness: 0.15, metalness: 0.20)
        hlMat.emission.contents = WorldSets.cHeadlightOff
        hlMat.emission.intensity = 0.0
        self.distantBusHeadlightMat = hlMat

        // Dynamic materials (updated cleanly via dirty-flag cache)
        let initWatchImg = textures.stopwatchImage(seconds: 0.0, running: false)
        self.stopwatchFaceMat = makeTexMat(
            contents: initWatchImg,
            roughness: 0.85,
            metalness: 0.0
        )
        self.stopwatchFaceMat.diffuse.intensity = 0.88
        self.stopwatchFaceMat.emission.contents = initWatchImg
        self.stopwatchFaceMat.emission.intensity = 0.14
        let phoneMat = makePBRMat(color: rgb(0.06, 0.08, 0.10), roughness: 0.12, metalness: 0.05)
        phoneMat.emission.contents = rgb(0.04, 0.06, 0.08)
        phoneMat.emission.intensity = 0.85
        self.phoneScreenMat = phoneMat

        self.freshReceiptFrontMat = makeTexMat(contents: textures.receiptFreshSari, roughness: 0.82, metalness: 0.0)

        // Build all 24 Hero Interactive Prop Nodes (direct children of rootNode)
        let (cpNode, cpInner) = WorldSets.buildCopperPlate(textures: textures)
        self.copperPlateNode = cpNode
        self.copperPlateInnerNode = cpInner

        let (ltNode, ltPivot) = WorldSets.buildLatch(textures: textures)
        self.latchNode = ltNode
        self.latchHookPivot = ltPivot

        self.faucetNode = WorldSets.buildFaucet(textures: textures)

        let waterBuilt = WorldSets.buildWaterStream()
        self.waterStreamNode = waterBuilt.root
        self.waterCoreNode = waterBuilt.core
        self.waterSheenA = waterBuilt.sheenA
        self.waterSheenB = waterBuilt.sheenB
        self.waterSplashRingTop = waterBuilt.splashTop
        self.waterSplashRingDeep = waterBuilt.splashDeep
        self.waterDropNodes = waterBuilt.drops

        let jcBuilt = WorldSets.buildJerrycan(textures: textures)
        self.jerrycanNode = jcBuilt.root
        self.jerrycanCapNode = jcBuilt.cap
        self.jerrycanRedStringNode = jcBuilt.redString

        self.boardRulesNode = WorldSets.buildSignboard(
            name: "BoardRules",
            width: 0.46,
            height: 0.30,
            image: textures.boardRules
        )
        self.boardBusNode = WorldSets.buildSignboard(
            name: "BoardBus",
            width: 0.48,
            height: 0.32,
            image: textures.boardBus
        )

        let swBuilt = WorldSets.buildStopwatch(faceMat: self.stopwatchFaceMat)
        self.stopwatchNode = swBuilt.root
        self.stopwatchPlungerNode = swBuilt.plunger

        self.envelopeNode = WorldSets.buildEnvelope(textures: textures)
        self.photoCardNode = WorldSets.buildPhotoCard(
            name: "PhotoCardSari",
            width: 0.085,
            height: 0.095,
            thickness: 0.002,
            image: textures.photoSari,
            roughness: 0.28
        )
        self.oldShiftPhotoNode = WorldSets.buildPhotoCard(
            name: "OldShiftPhoto",
            width: 0.10,
            height: 0.105,
            thickness: 0.002,
            image: textures.photoOldShift,
            roughness: 0.34
        )
        self.oldCardNode = WorldSets.buildInstructionCard(name: "OldCard", image: textures.oldCard)
        self.newCardNode = WorldSets.buildInstructionCard(name: "NewCard", image: textures.newCard)
        self.clickPenNode = WorldSets.buildClickPen()
        self.smartphoneNode = WorldSets.buildSmartphone(screenMat: self.phoneScreenMat)
        self.receiptStackNode = WorldSets.buildReceiptStack(textures: textures)
        self.freshReceiptNode = WorldSets.buildFreshReceipt(frontMat: self.freshReceiptFrontMat)

        let mealBuilt = WorldSets.buildBananaLeafMeal(textures: textures)
        self.bananaLeafMealNode = mealBuilt.root
        self.eggLeftHalfNode = mealBuilt.leftEgg
        self.eggRightHalfNode = mealBuilt.rightEgg

        self.blueTicket1Node = WorldSets.buildBlueTicket(name: "BlueTicket1", textures: textures)
        self.blueTicket2Node = WorldSets.buildBlueTicket(name: "BlueTicket2", textures: textures)
        self.jobLetterNode = WorldSets.buildJobLetter(textures: textures)
        self.mechanicFolderNode = WorldSets.buildMechanicFolder(textures: textures)
        self.travelBagNode = WorldSets.buildTravelBag()
        self.looseThreadNode = WorldSets.buildLooseThread()

        // Attach all 24 hero props directly to rootNode so world transforms never clash
        let heroProps: [SCNNode] = [
            copperPlateNode, latchNode, faucetNode, waterStreamNode, jerrycanNode,
            boardRulesNode, boardBusNode, stopwatchNode, envelopeNode, photoCardNode,
            oldShiftPhotoNode, oldCardNode, newCardNode, clickPenNode, smartphoneNode,
            receiptStackNode, freshReceiptNode, bananaLeafMealNode, blueTicket1Node,
            blueTicket2Node, jobLetterNode, mechanicFolderNode, travelBagNode, looseThreadNode
        ]
        for prop in heroProps {
            self.rootNode.addChildNode(prop)
        }

        // Build complete Pulau Lamat Kiosk + Salt Basin + Outrigger Boat + Bench + Distant Bus
        buildKioskEnvironment(textures: textures)

        // Build complete Vintage Teal Intercity Bus Interior + Parallax Exterior
        buildBusEnvironment(textures: textures)

        // Initialize default frame state
        resetPropsForFrame()
        setEggSplit(0.0)
        setCopperPlatePress(0.0)
        setLatchAngle(0.0)
    }

    // MARK: - Scene Binding

    func bind(scene: SCNScene) {
        self.boundScene = scene
        self.lastEnvTimeOfDay = nil
        self.lastEnvBusMode = nil
    }

    // MARK: - Per-Frame Reset & Environment Control

    func resetPropsForFrame() {
        // Kiosk-mounted fixtures reset to canonical world coordinates (hidden automatically if currently in busMode)
        copperPlateNode.position = WorldSets.copperPlateWorldPos
        copperPlateNode.eulerAngles = v3(0, 0, 0)
        copperPlateNode.scale = v3(1, 1, 1)
        copperPlateNode.isHidden = isBusMode
        setCopperPlatePress(0.0)

        latchNode.position = WorldSets.latchWorldPos
        latchNode.eulerAngles = v3(0, 0, 0)
        latchNode.scale = v3(1, 1, 1)
        latchNode.isHidden = isBusMode
        setLatchAngle(0.0)

        faucetNode.position = WorldSets.faucetSpoutWorldPos
        faucetNode.eulerAngles = v3(0, 0, 0)
        faucetNode.scale = v3(1, 1, 1)
        faucetNode.isHidden = isBusMode

        waterStreamNode.position = WorldSets.faucetSpoutWorldPos
        waterStreamNode.eulerAngles = v3(0, 0, 0)
        waterStreamNode.scale = v3(1, 1, 1)
        waterStreamNode.isHidden = true

        boardRulesNode.position = v3(-1.14, 1.56, 0.09)
        boardRulesNode.eulerAngles = v3(0, 0, 0)
        boardRulesNode.scale = v3(1, 1, 1)
        boardRulesNode.isHidden = isBusMode

        boardBusNode.position = v3(1.26, 1.48, 0.24)
        boardBusNode.eulerAngles = eul(0, -10.0, 0)
        boardBusNode.scale = v3(1, 1, 1)
        boardBusNode.isHidden = isBusMode

        setJerrycan(
            position: WorldSets.jerrycanUnderTapPos,
            yawDeg: -14.0,
            showCap: true,
            showRedString: true,
            visible: !isBusMode
        )

        // Reset & hide all episode-specific handheld / narrative props
        let narrativeProps: [SCNNode] = [
            stopwatchNode, envelopeNode, photoCardNode, oldShiftPhotoNode,
            oldCardNode, newCardNode, clickPenNode, smartphoneNode,
            receiptStackNode, freshReceiptNode, bananaLeafMealNode,
            blueTicket1Node, blueTicket2Node, jobLetterNode,
            mechanicFolderNode, travelBagNode, looseThreadNode
        ]
        for node in narrativeProps {
            node.position = v3(0, 0, 0)
            node.eulerAngles = v3(0, 0, 0)
            node.scale = v3(1, 1, 1)
            node.isHidden = true
        }
        setEggSplit(0.0)
    }

    func setEnvironment(busMode: Bool, timeOfDay: TimeOfDay, textures: TextureBank, busScrollOffset: Double) {
        self.isBusMode = busMode
        kioskRoot.isHidden = busMode
        busRoot.isHidden = !busMode

        // In bus interior mode, ensure kiosk-fixed hardware stays hidden
        if busMode {
            copperPlateNode.isHidden = true
            latchNode.isHidden = true
            faucetNode.isHidden = true
            waterStreamNode.isHidden = true
            jerrycanNode.isHidden = true
            boardRulesNode.isHidden = true
            boardBusNode.isHidden = true
        }

        // Update animated parallax salt-flat exterior whenever busMode is active
        if busMode {
            for chunk in busParallaxChunks {
                let raw = chunk.baseZ - busScrollOffset * chunk.speed
                var wrapped = (raw - chunk.minZ).truncatingRemainder(dividingBy: chunk.span)
                if wrapped < 0.0 { wrapped += chunk.span }
                chunk.node.position.z = CGFloat(chunk.minZ + wrapped)
            }
        }

        // Re-apply scene IBL, sky background, fog, and 4-light cinema rig ONLY when mood or mode changes
        let needsMoodUpdate = (lastEnvTimeOfDay != timeOfDay) || (lastEnvBusMode != busMode)
        if !needsMoodUpdate { return }
        lastEnvTimeOfDay = timeOfDay
        lastEnvBusMode = busMode

        if let scene = boundScene {
            let envTex = textures.environment(for: timeOfDay)
            scene.lightingEnvironment.contents = envTex
            scene.background.contents = envTex

            switch timeOfDay {
            case .morning:
                scene.lightingEnvironment.intensity = 1.15
                scene.fogColor = WorldSets.cMorningFog
                scene.fogStartDistance = 20.0
                scene.fogEndDistance = 88.0
                scene.fogDensityExponent = 1.15

            case .noonFlashback:
                scene.lightingEnvironment.intensity = 1.25
                scene.fogColor = WorldSets.cNoonFog
                scene.fogStartDistance = 28.0
                scene.fogEndDistance = 112.0
                scene.fogDensityExponent = 1.0

            case .sunset:
                scene.lightingEnvironment.intensity = 1.15
                scene.fogColor = WorldSets.cSunsetFog
                scene.fogStartDistance = 16.0
                scene.fogEndDistance = 74.0
                scene.fogDensityExponent = 1.25

            case .busSunset:
                scene.lightingEnvironment.intensity = 1.12
                scene.fogColor = WorldSets.cBusFog
                scene.fogStartDistance = 12.0
                scene.fogEndDistance = 64.0
                scene.fogDensityExponent = 1.10
            }
        }

        // Distant vintage bus headlights glow softly at 16:48 sunset
        if timeOfDay == .sunset {
            distantBusHeadlightMat.emission.contents = WorldSets.cHeadlightOn
            distantBusHeadlightMat.emission.intensity = 2.4
        } else {
            distantBusHeadlightMat.emission.contents = WorldSets.cHeadlightOff
            distantBusHeadlightMat.emission.intensity = 0.0
        }

        // Volumetric sunset light shafts visible only inside the sunset bus
        let showShafts = busMode && (timeOfDay == .busSunset || timeOfDay == .sunset)
        for shaft in busSunShaftNodes {
            shaft.isHidden = !showShafts
        }

        // Configure 4 persistent directional/ambient lights for each cinematic mood
        switch timeOfDay {
        case .morning:
            sunLight.color = WorldSets.cMorningSun
            sunLight.intensity = 1280.0
            sunLight.orthographicScale = 4.8
            sunLight.shadowColor = WorldSets.cMorningShadow
            sunLightNode.position = v3(6.2, 8.6, -5.2)
            sunLightNode.look(at: v3(0.0, 1.0, 0.8), up: v3(0, 1, 0), localFront: v3(0, 0, -1))

            // Warm luminous salt-flat bounce lifting faces shaded under the bamboo roof overhang (+25% boost)
            bounceLight.color = WorldSets.cMorningBounce
            bounceLight.intensity = 540.0
            bounceLightNode.position = v3(-0.8, -1.2, 5.6)
            bounceLightNode.look(at: v3(0.0, 1.22, 0.5), up: v3(0, 1, 0), localFront: v3(0, 0, -1))

            rimLight.color = WorldSets.cMorningRim
            rimLight.intensity = 640.0
            rimLightNode.position = v3(4.6, 3.2, -5.5)
            rimLightNode.look(at: v3(0.0, 1.1, 1.0), up: v3(0, 1, 0), localFront: v3(0, 0, -1))

            ambientLight.color = WorldSets.cMorningAmbient
            ambientLight.intensity = 275.0

        case .noonFlashback:
            sunLight.color = WorldSets.cNoonSun
            sunLight.intensity = 1400.0
            sunLight.orthographicScale = 5.0
            sunLight.shadowColor = WorldSets.cNoonShadow
            sunLightNode.position = v3(2.4, 11.8, 1.8)
            sunLightNode.look(at: v3(0.0, 1.0, 1.1), up: v3(0, 1, 0), localFront: v3(0, 0, -1))

            bounceLight.color = WorldSets.cNoonBounce
            bounceLight.intensity = 510.0
            bounceLightNode.position = v3(0.0, -2.4, 5.0)
            bounceLightNode.look(at: v3(0.0, 1.15, 0.8), up: v3(0, 1, 0), localFront: v3(0, 0, -1))

            rimLight.color = WorldSets.cNoonRim
            rimLight.intensity = 420.0
            rimLightNode.position = v3(3.5, 4.5, -5.0)
            rimLightNode.look(at: v3(0.0, 1.0, 1.0), up: v3(0, 1, 0), localFront: v3(0, 0, -1))

            ambientLight.color = WorldSets.cNoonAmbient
            ambientLight.intensity = 310.0

        case .sunset:
            sunLight.color = WorldSets.cSunsetSun
            sunLight.intensity = 1420.0
            sunLight.orthographicScale = 4.8
            sunLight.shadowColor = WorldSets.cSunsetShadow
            sunLightNode.position = v3(8.5, 3.6, -2.8)
            sunLightNode.look(at: v3(0.0, 1.0, 0.8), up: v3(0, 1, 0), localFront: v3(0, 0, -1))

            // Luminous warm ivory-gold salt bounce from front-below so 16:48 faces & eye catchlights read warmly
            bounceLight.color = WorldSets.cSunsetBounce
            bounceLight.intensity = 680.0
            bounceLightNode.position = v3(-0.6, 0.15, 5.2)
            bounceLightNode.look(at: v3(0.0, 1.18, 0.8), up: v3(0, 1, 0), localFront: v3(0, 0, -1))

            rimLight.color = WorldSets.cSunsetRim
            rimLight.intensity = 880.0
            rimLightNode.position = v3(6.6, 2.2, -3.6)
            rimLightNode.look(at: v3(0.0, 1.1, 1.0), up: v3(0, 1, 0), localFront: v3(0, 0, -1))

            ambientLight.color = WorldSets.cSunsetAmbient
            ambientLight.intensity = 235.0

        case .busSunset:
            sunLight.color = WorldSets.cBusSun
            sunLight.intensity = 1480.0
            sunLight.orthographicScale = 2.6
            sunLight.shadowColor = WorldSets.cBusShadow
            sunLightNode.position = v3(7.4, 2.15, 0.85)
            sunLightNode.look(at: v3(-0.2, 0.92, 0.0), up: v3(0, 1, 0), localFront: v3(0, 0, -1))

            // Warm golden-amber interior bounce from front-right (+X, +Z) lighting faces, patch, watch & pen like Sebangku-3D
            bounceLight.color = WorldSets.cBusBounce
            bounceLight.intensity = 860.0
            bounceLightNode.position = v3(2.8, 1.35, 3.6)
            bounceLightNode.look(at: v3(-0.05, 0.98, 0.0), up: v3(0, 1, 0), localFront: v3(0, 0, -1))

            rimLight.color = WorldSets.cBusRim
            rimLight.intensity = 780.0
            rimLightNode.position = v3(5.2, 1.55, -2.4)
            rimLightNode.look(at: v3(0.0, 1.0, 0.0), up: v3(0, 1, 0), localFront: v3(0, 0, -1))

            ambientLight.color = WorldSets.cBusAmbient
            ambientLight.intensity = 270.0
        }
    }

    // MARK: - Interactive Hero Prop Controllers

    func setCopperPlatePress(_ depth: Double) {
        let meters = clamp(depth, 0.0, 0.006)
        if abs(meters - lastCopperDepth) < 1e-6 { return }
        lastCopperDepth = meters
        // Depress inner beveled copper plate by `depth` meters (up to 0.006m) while outer bezel + 4 brass screws remain fixed
        copperPlateInnerNode.position.y = CGFloat(0.004 - meters)
    }

    func setLatchAngle(_ rad: Double) {
        latchHookPivot.eulerAngles = SCNVector3(0, 0, CGFloat(rad))
    }

    func updateWater(flow: Double, time: Double) {
        let f = clamp01(flow)
        if f <= 0.01 || isBusMode {
            waterStreamNode.isHidden = true
            return
        }
        waterStreamNode.isHidden = false

        // Lively fluid pressure pulsation on main glossy refractive stream core
        let pulse = 1.0 + 0.08 * sin(time * 28.0) + 0.04 * cos(time * 43.0)
        let radScale = (0.48 + 0.52 * sqrt(f)) * pulse
        waterCoreNode.scale = v3(radScale, 1.0, radScale)
        waterCoreNode.opacity = CGFloat(0.76 + 0.24 * f)

        // Two shimmering glossy water-ripple sleeves rushing visibly down the exposed spout-to-neck pour (0.0 .. -0.058)
        let cycleA = (time * 4.2).truncatingRemainder(dividingBy: 1.0)
        let cycleB = (time * 4.2 + 0.5).truncatingRemainder(dividingBy: 1.0)
        waterSheenA.position.y = CGFloat(-0.005 - cycleA * 0.056)
        waterSheenA.scale = v3(radScale * (1.16 - 0.14 * cycleA), 1.0, radScale * (1.16 - 0.14 * cycleA))
        waterSheenA.opacity = CGFloat((0.35 + 0.65 * sin(cycleA * Double.pi)) * 0.88 * f)

        waterSheenB.position.y = CGFloat(-0.005 - cycleB * 0.056)
        waterSheenB.scale = v3(radScale * (1.14 - 0.14 * cycleB), 1.0, radScale * (1.14 - 0.14 * cycleB))
        waterSheenB.opacity = CGFloat((0.35 + 0.65 * sin(cycleB * Double.pi)) * 0.84 * f)

        // 12 animated glistening water droplets: 6 rapid falling stream beads + 6 foamy splash drops above open neck (local y = -0.052)
        for (i, drop) in waterDropNodes.enumerated() {
            let phase = (time * (3.1 + Double(i % 3) * 0.65) + Double(i) * 0.173).truncatingRemainder(dividingBy: 1.0)
            if i < 6 {
                let y = -0.003 - (phase * phase) * 0.064
                let ang = Double(i) * 1.45 + time * 5.2
                let r = (0.007 + 0.006 * phase) * radScale
                drop.position = v3(cos(ang) * r, y, sin(ang) * r)
                let s = (0.80 + 0.45 * sin(phase * Double.pi)) * (0.60 + 0.40 * f)
                drop.scale = v3(s, s * 1.55, s)
                drop.opacity = CGFloat(0.92 * f)
            } else {
                // Bright sparkling splash droplets arcing cleanly upward & outward from the open jerrycan neck rim (world y = 1.168)
                let k = Double(i - 6)
                let ang = k * (Double.pi / 3.0) + time * 2.2
                let radial = (0.010 + phase * 0.026) * f
                let arcY = -0.050 + (0.044 * phase - 0.054 * phase * phase)
                drop.position = v3(cos(ang) * radial, arcY, sin(ang) * radial)
                let s = (1.0 - phase * 0.75) * 1.05 * f
                drop.scale = v3(s, s, s)
                drop.opacity = CGFloat((1.0 - phase * 0.7) * 0.92 * f)
            }
        }

        // Bright frothy foamy splash crown right inside/at the open jerrycan neck rim (local y = -0.052 = world y 1.168)
        let splashPulse = 1.0 + 0.14 * sin(time * 24.0)
        let topScale = (0.55 + 0.55 * f) * splashPulse
        waterSplashRingTop.scale = v3(topScale, 1.0, topScale)
        waterSplashRingTop.opacity = CGFloat(0.90 * f)

        let deepPulse = 1.0 + 0.16 * cos(time * 19.0)
        let deepScale = (0.48 + 0.55 * f) * deepPulse
        waterSplashRingDeep.scale = v3(deepScale, 1.0, deepScale)
        waterSplashRingDeep.opacity = CGFloat(0.75 * f)
    }

    func setJerrycan(position: SCNVector3, yawDeg: Double, showCap: Bool, showRedString: Bool, visible: Bool) {
        jerrycanNode.position = position
        jerrycanNode.eulerAngles = eul(0.0, yawDeg, 0.0)
        jerrycanCapNode.isHidden = !showCap
        jerrycanRedStringNode.isHidden = !showRedString
        jerrycanNode.isHidden = !visible
    }

    func updateStopwatch(seconds: Double, running: Bool, pressed: Bool, textures: TextureBank) {
        // Mechanical plunger depression
        stopwatchPlungerNode.position.y = CGFloat(pressed ? 0.0445 : 0.0485)

        // Dirty-flag cached dial texture update (quantized to centiseconds)
        let centis = Int((max(0.0, seconds) * 100.0).rounded())
        if centis != lastStopwatchCentis || lastStopwatchRunning != running {
            lastStopwatchCentis = centis
            lastStopwatchRunning = running
            let dialImg = textures.stopwatchImage(seconds: Double(centis) / 100.0, running: running)
            stopwatchFaceMat.diffuse.contents = dialImg
            stopwatchFaceMat.emission.contents = dialImg
        }
    }

    func updatePhone(title: String, subtitle: String, progress: Double, playing: Bool, time: Double, textures: TextureBank) {
        let pStep = Int((clamp01(progress) * 200.0).rounded())
        let energy = audioPhoneEnergy.map { clamp01($0) }
        let effectivePlaying = playing || ((energy ?? 0.0) > 0.04)
        let tTick = effectivePlaying ? Int((time * 24.0).rounded()) : 0
        let eBucket = energy.map { Int(($0 * 20.0).rounded()) } ?? -1
        let key = PhoneRenderKey(
            title: title,
            subtitle: subtitle,
            progressStep: pStep,
            playing: effectivePlaying,
            timeTick: tTick,
            energyBucket: eBucket
        )
        if key == lastPhoneKey { return }
        lastPhoneKey = key

        let img = textures.phoneWaveformImage(
            title: title,
            subtitle: subtitle,
            progress: clamp01(progress),
            playing: effectivePlaying,
            time: time,
            audioEnergy: energy
        )
        phoneScreenMat.diffuse.contents = img
        phoneScreenMat.emission.contents = img
        if let e = energy, effectivePlaying {
            phoneScreenMat.emission.intensity = CGFloat(0.82 + pow(e, 0.78) * 0.26)
        } else {
            phoneScreenMat.emission.intensity = 0.85
        }
    }

    func setFreshReceipt(isBima: Bool, textures: TextureBank) {
        if lastFreshReceiptIsBima == isBima { return }
        lastFreshReceiptIsBima = isBima
        freshReceiptFrontMat.diffuse.contents = isBima ? textures.receiptFreshBima : textures.receiptFreshSari
    }

    func setEggSplit(_ progress: Double) {
        let p = clamp01(progress)
        if abs(p - lastEggProgress) < 1e-5 { return }
        lastEggProgress = p

        // Gently separate the two salted-egg halves on top of the steamed rice mound
        let halfSep = lerp(0.0015, 0.028, p)
        let rollDeg = lerp(4.0, 26.0, p)
        let dropY = lerp(0.052, 0.047, p)

        eggLeftHalfNode.position = v3(-halfSep, dropY, 0.004)
        eggLeftHalfNode.eulerAngles = eul(6.0, -8.0 * p, rollDeg)

        eggRightHalfNode.position = v3(halfSep, dropY, -0.003)
        eggRightHalfNode.eulerAngles = eul(-5.0, 10.0 * p, -rollDeg)
    }

    // MARK: - 1. Pulau Lamat Kiosk, Salt Terraces, Outrigger Boat, Bench & Distant Bus

    private func buildKioskEnvironment(textures: TextureBank) {
        // Broad sun-baked matte chalk-white coastal salt ground plane (no glossy blue sky banding)
        let groundMat = makePBRMat(color: rgb(0.945, 0.935, 0.905), roughness: 0.85, metalness: 0.0)
        groundMat.multiply.contents = textures.saltCrystal
        groundMat.multiply.intensity = 0.20
        groundMat.multiply.wrapS = .repeat
        groundMat.multiply.wrapT = .repeat
        groundMat.multiply.contentsTransform = SCNMatrix4MakeScale(14.0, 14.0, 1.0)
        let groundGeo = SCNBox(width: 170.0, height: 0.06, length: 170.0, chamferRadius: 0.0)
        groundGeo.materials = [groundMat]
        let groundNode = SCNNode(geometry: groundGeo)
        groundNode.position = v3(0.0, -0.03, -30.0)
        kioskRoot.addChildNode(groundNode)

        // Subtle compacted sandy-salt coastal apron under kiosk & bench
        let apronMat = makePBRMat(color: rgb(0.84, 0.81, 0.75), roughness: 0.86, metalness: 0.0)
        let apronGeo = SCNBox(width: 12.5, height: 0.012, length: 7.4, chamferRadius: 0.005)
        apronGeo.materials = [apronMat]
        let apronNode = SCNNode(geometry: apronGeo)
        apronNode.position = v3(0.0, 0.001, 1.45)
        kioskRoot.addChildNode(apronNode)

        // 14 Multi-tiered stepped chalk-white sculpted salt terraces (z = -2.2 to -38.0)
        buildSaltTerraces(textures: textures)

        // Stranded Outrigger Boat (Perahu Cadik) resting obliquely on salt flat at (0.15, 0.15, -11.5)
        buildOutriggerBoat(textures: textures)

        // Distant Vintage Teal Bus parked on right salt shelf at (6.5, 0.0, -18.0)
        buildDistantBus()

        // Weathered Turquoise Water Kiosk + Counter + Bamboo Roof + Ambiance Props
        buildWaterKioskStructure(textures: textures)

        // Wooden Slat Bench at benchCenterPos (0, 0, 2.60), top surface EXACTLY at y = 0.46
        buildWoodenBench(textures: textures)
    }

    private func buildSaltTerraces(textures: TextureBank) {
        // Sun-baked matte chalk-white Pulau Lamat salt terraces (roughness 0.82..0.88, metalness 0.0 -> zero blue Fresnel striping!)
        func makeChalkSaltMat(tone: NSColor, roughness: Double, tileU: Double, tileV: Double) -> SCNMaterial {
            let m = makePBRMat(color: tone, roughness: roughness, metalness: 0.0)
            m.multiply.contents = textures.saltCrystal
            m.multiply.intensity = 0.22
            m.multiply.wrapS = .repeat
            m.multiply.wrapT = .repeat
            m.multiply.contentsTransform = SCNMatrix4MakeScale(CGFloat(tileU), CGFloat(tileV), 1.0)
            return m
        }

        let saltTopA = makeChalkSaltMat(tone: rgb(0.960, 0.950, 0.922), roughness: 0.82, tileU: 3.0, tileV: 1.4)
        let saltTopB = makeChalkSaltMat(tone: rgb(0.945, 0.936, 0.908), roughness: 0.85, tileU: 3.5, tileV: 1.6)
        let saltTopC = makeChalkSaltMat(tone: rgb(0.932, 0.924, 0.896), roughness: 0.88, tileU: 4.0, tileV: 1.8)
        let saltRiser = makePBRMat(color: rgb(0.865, 0.858, 0.836), roughness: 0.88, metalness: 0.0)
        let saltTops = [saltTopA, saltTopB, saltTopC]

        let dikeMat = makePBRMat(color: rgb(0.975, 0.968, 0.946), roughness: 0.82, metalness: 0.0)

        struct TerraceSpec {
            let x: Double
            let z: Double
            let width: Double
            let depth: Double
            let topY: Double
            let yawDeg: Double
            let chamfer: Double
        }

        // 14 terraces receding from z = -2.4 to z = -38.0; Tiers 5..8 offset slightly left so parked bus at (6.5, 0, -18) rests cleanly on flat salt ground
        let specs: [TerraceSpec] = [
            TerraceSpec(x:  0.0, z:  -2.4, width: 22.0, depth: 1.9, topY: 0.06, yawDeg:  1.2, chamfer: 0.04),
            TerraceSpec(x: -0.4, z:  -4.2, width: 26.0, depth: 2.0, topY: 0.13, yawDeg: -1.0, chamfer: 0.05),
            TerraceSpec(x:  0.5, z:  -6.3, width: 30.0, depth: 2.3, topY: 0.19, yawDeg:  0.8, chamfer: 0.05),
            TerraceSpec(x: -0.3, z:  -8.8, width: 34.0, depth: 2.9, topY: 0.17, yawDeg: -0.6, chamfer: 0.05),
            TerraceSpec(x:  0.2, z: -11.7, width: 38.0, depth: 3.4, topY: 0.15, yawDeg:  0.5, chamfer: 0.05), // Cradles Perahu Cadik
            TerraceSpec(x: -4.2, z: -14.4, width: 16.5, depth: 2.4, topY: 0.36, yawDeg:  2.2, chamfer: 0.07),
            TerraceSpec(x: -4.8, z: -16.7, width: 17.0, depth: 2.5, topY: 0.60, yawDeg: -1.8, chamfer: 0.08),
            TerraceSpec(x: -5.2, z: -19.0, width: 17.5, depth: 2.6, topY: 0.88, yawDeg:  1.6, chamfer: 0.09),
            TerraceSpec(x: -4.4, z: -21.4, width: 21.0, depth: 2.8, topY: 1.18, yawDeg: -1.2, chamfer: 0.10),
            TerraceSpec(x:  1.5, z: -24.0, width: 54.0, depth: 3.3, topY: 1.54, yawDeg:  2.0, chamfer: 0.12),
            TerraceSpec(x: -1.8, z: -27.0, width: 64.0, depth: 3.5, topY: 1.96, yawDeg: -1.6, chamfer: 0.14),
            TerraceSpec(x:  2.0, z: -30.3, width: 74.0, depth: 3.9, topY: 2.46, yawDeg:  1.4, chamfer: 0.16),
            TerraceSpec(x: -2.2, z: -34.0, width: 84.0, depth: 4.3, topY: 3.04, yawDeg: -1.1, chamfer: 0.18),
            TerraceSpec(x:  0.0, z: -38.0, width: 98.0, depth: 5.2, topY: 3.78, yawDeg:  0.8, chamfer: 0.22),
        ]

        for (i, sp) in specs.enumerated() {
            let h = max(0.08, sp.topY + 0.06)
            let slab = SCNBox(
                width: CGFloat(sp.width),
                height: CGFloat(h),
                length: CGFloat(sp.depth),
                chamferRadius: CGFloat(min(sp.chamfer, h * 0.42))
            )
            // Front/side risers slightly warmer-shaded chalk vs bright sun-baked white top pan (exact Loket-3D.png stepped contrast)
            let topMat = saltTops[i % saltTops.count]
            slab.materials = [saltRiser, saltRiser, saltRiser, saltRiser, topMat, saltRiser]
            let slabNode = SCNNode(geometry: slab)
            slabNode.position = v3(sp.x, sp.topY - h * 0.5, sp.z)
            slabNode.eulerAngles = eul(0.0, sp.yawDeg, 0.0)
            kioskRoot.addChildNode(slabNode)

            // Crisp sunlit chalk-white crust bund rim along front lip of each terrace
            let rimGeo = SCNBox(
                width: CGFloat(sp.width * 0.985),
                height: 0.085,
                length: 0.24,
                chamferRadius: 0.036
            )
            rimGeo.materials = [dikeMat]
            let rimNode = SCNNode(geometry: rimGeo)
            rimNode.position = v3(0.0, h * 0.5 + 0.018, sp.depth * 0.5 - 0.15)
            slabNode.addChildNode(rimNode)
        }

        // Distant sun-baked chalk-white salt hills rising gently along the far horizon (matching Loket-3D.png)
        let hillMatA = makePBRMat(color: rgb(0.952, 0.944, 0.916), roughness: 0.86, metalness: 0.0)
        let hillMatB = makePBRMat(color: rgb(0.935, 0.928, 0.902), roughness: 0.88, metalness: 0.0)
        let hills: [(Double, Double, Double, Double, Double)] = [
            (-26.0, -49.0, 42.0, 4.6,  3.0),
            ( 22.0, -52.0, 48.0, 5.2, -2.5),
            ( -2.0, -58.0, 68.0, 5.0,  1.2),
        ]
        for (idx, (rx, rz, rw, rh, ryaw)) in hills.enumerated() {
            let rGeo = SCNBox(width: CGFloat(rw), height: CGFloat(rh), length: 10.0, chamferRadius: 2.0)
            rGeo.materials = [idx % 2 == 0 ? hillMatA : hillMatB]
            let rNode = SCNNode(geometry: rGeo)
            rNode.position = v3(rx, rh * 0.36, rz)
            rNode.eulerAngles = eul(0.0, ryaw, 0.0)
            kioskRoot.addChildNode(rNode)
        }
    }

    private func buildOutriggerBoat(textures: TextureBank) {
        let boatRoot = SCNNode()
        boatRoot.name = "StrandedPerahuCadik"
        boatRoot.position = v3(0.15, 0.15, -11.5)
        boatRoot.eulerAngles = eul(1.2, 23.0, 6.5)

        let hullWoodMat = makePBRMat(color: rgb(0.56, 0.61, 0.62), roughness: 0.84, metalness: 0.0, doubleSided: true)
        let gunwaleMat = makePBRMat(color: rgb(0.46, 0.38, 0.30), roughness: 0.88, metalness: 0.0)
        let bambooMat = makeTexMat(contents: textures.bambooRoof, roughness: 0.78, metalness: 0.0)
        let lashMat = makePBRMat(color: rgb(0.20, 0.16, 0.13), roughness: 0.92, metalness: 0.0)

        // Sculpted smooth canoe hull
        let hullGeo = makeCanoeHullGeometry(length: 3.35, beam: 0.66, depth: 0.40)
        hullGeo.materials = [hullWoodMat]
        let hullNode = SCNNode(geometry: hullGeo)
        boatRoot.addChildNode(hullNode)

        // Prow & stern weathered wooden stems
        for side in [-1.0, 1.0] {
            let stemGeo = SCNCone(topRadius: 0.015, bottomRadius: 0.055, height: 0.38)
            stemGeo.materials = [gunwaleMat]
            let stemNode = SCNNode(geometry: stemGeo)
            stemNode.position = v3(side * 1.66, 0.32, 0.0)
            stemNode.eulerAngles = eul(0.0, 0.0, -side * 34.0)
            boatRoot.addChildNode(stemNode)
        }

        // 3 Internal weathered timber thwart benches
        for tx in [-0.72, 0.0, 0.72] {
            let twW = tx == 0.0 ? 0.58 : 0.44
            let twGeo = SCNBox(width: 0.16, height: 0.028, length: CGFloat(twW), chamferRadius: 0.005)
            twGeo.materials = [gunwaleMat]
            let twNode = SCNNode(geometry: twGeo)
            twNode.position = v3(tx, 0.28, 0.0)
            boatRoot.addChildNode(twNode)
        }

        // 2 Curved bamboo outrigger booms (cadik cross-arms) + lashed joints
        for bx in [-0.56, 0.56] {
            let boomGeo = SCNCylinder(radius: 0.024, height: 2.38)
            boomGeo.materials = [bambooMat]
            let boomNode = SCNNode(geometry: boomGeo)
            boomNode.position = v3(bx, 0.36, 0.0)
            boomNode.eulerAngles = eul(90.0, 0.0, 0.0)
            boatRoot.addChildNode(boomNode)

            // Down-curved bamboo connector struts from boom ends to outrigger floats
            for side in [-1.0, 1.0] {
                let strutGeo = SCNCylinder(radius: 0.018, height: 0.34)
                strutGeo.materials = [bambooMat]
                let strut = SCNNode(geometry: strutGeo)
                strut.position = v3(bx, 0.22, side * 1.16)
                strut.eulerAngles = eul(side * 16.0, 0.0, 0.0)
                boatRoot.addChildNode(strut)

                let lashGeo = SCNTorus(ringRadius: 0.026, pipeRadius: 0.009)
                lashGeo.materials = [lashMat]
                let lash = SCNNode(geometry: lashGeo)
                lash.position = v3(bx, 0.35, side * 1.12)
                boatRoot.addChildNode(lash)
            }
        }

        // 2 Slender tapered bamboo outrigger floats (katir) parallel to hull
        for side in [-1.0, 1.0] {
            let floatGeo = SCNCapsule(capRadius: 0.042, height: 2.55)
            floatGeo.materials = [bambooMat]
            let floatNode = SCNNode(geometry: floatGeo)
            floatNode.position = v3(0.0, 0.08, side * 1.21)
            floatNode.eulerAngles = eul(0.0, 0.0, 90.0)
            boatRoot.addChildNode(floatNode)
        }

        kioskRoot.addChildNode(boatRoot)
    }

    private func buildDistantBus() {
        let bus = SCNNode()
        bus.name = "DistantVintageBus"
        bus.position = v3(6.5, 0.0, -18.0)
        bus.eulerAngles = eul(0.0, -26.0, 0.0)

        let tealMat = makePBRMat(color: rgb(0.16, 0.35, 0.38), roughness: 0.62, metalness: 0.18)
        let creamMat = makePBRMat(color: rgb(0.84, 0.80, 0.72), roughness: 0.68, metalness: 0.08)
        let darkGlassMat = makePBRMat(color: rgb(0.10, 0.14, 0.17), roughness: 0.12, metalness: 0.25)
        let tireMat = makePBRMat(color: rgb(0.11, 0.11, 0.12), roughness: 0.86, metalness: 0.0)
        let chromeMat = makePBRMat(color: rgb(0.76, 0.78, 0.80), roughness: 0.22, metalness: 0.88)

        // Lower teal bus hull
        let lowerGeo = SCNBox(width: 2.25, height: 1.08, length: 6.9, chamferRadius: 0.08)
        lowerGeo.materials = [tealMat]
        let lower = SCNNode(geometry: lowerGeo)
        lower.position = v3(0.0, 0.96, 0.0)
        bus.addChildNode(lower)

        // Upper cream window belt & curved roof
        let upperGeo = SCNBox(width: 2.18, height: 0.95, length: 6.75, chamferRadius: 0.12)
        upperGeo.materials = [creamMat]
        let upper = SCNNode(geometry: upperGeo)
        upper.position = v3(0.0, 1.94, 0.0)
        bus.addChildNode(upper)

        // Dark recessed side & front window strips
        let sideWinGeo = SCNBox(width: 2.22, height: 0.64, length: 6.1, chamferRadius: 0.02)
        sideWinGeo.materials = [darkGlassMat]
        let sideWin = SCNNode(geometry: sideWinGeo)
        sideWin.position = v3(0.0, 1.88, 0.0)
        bus.addChildNode(sideWin)

        let windGeo = SCNBox(width: 1.96, height: 0.66, length: 6.80, chamferRadius: 0.02)
        windGeo.materials = [darkGlassMat]
        let wind = SCNNode(geometry: windGeo)
        wind.position = v3(0.0, 1.88, 0.0)
        bus.addChildNode(wind)

        // Chrome front & rear bumpers + grille
        for bz in [-3.48, 3.48] {
            let bumpGeo = SCNBox(width: 2.30, height: 0.16, length: 0.12, chamferRadius: 0.03)
            bumpGeo.materials = [chromeMat]
            let bump = SCNNode(geometry: bumpGeo)
            bump.position = v3(0.0, 0.54, bz)
            bus.addChildNode(bump)
        }

        // 2 Round headlights on front (+Z face toward kiosk/salt flats) glowing softly at sunset
        for hx in [-0.74, 0.74] {
            let hlGeo = SCNCylinder(radius: 0.12, height: 0.06)
            hlGeo.materials = [distantBusHeadlightMat]
            let hl = SCNNode(geometry: hlGeo)
            hl.position = v3(hx, 0.92, 3.46)
            hl.eulerAngles = eul(90.0, 0.0, 0.0)
            bus.addChildNode(hl)
        }

        // 4 Rubber wheels resting cleanly at y = 0.0
        for wx in [-1.02, 1.02] {
            for wz in [-2.15, 2.05] {
                let wheelGeo = SCNCylinder(radius: 0.44, height: 0.26)
                wheelGeo.materials = [tireMat]
                let wheel = SCNNode(geometry: wheelGeo)
                wheel.position = v3(wx, 0.44, wz)
                wheel.eulerAngles = eul(0.0, 0.0, 90.0)
                bus.addChildNode(wheel)

                let hubGeo = SCNCylinder(radius: 0.21, height: 0.28)
                hubGeo.materials = [chromeMat]
                let hub = SCNNode(geometry: hubGeo)
                wheel.addChildNode(hub)
            }
        }

        kioskRoot.addChildNode(bus)
    }

    private func buildWaterKioskStructure(textures: TextureBank) {
        let tealWoodMat = makeTexMat(contents: textures.woodTealKiosk, roughness: 0.84, metalness: 0.0)
        let tealWoodTallMat = makeTexMat(contents: textures.woodTealKiosk, roughness: 0.86, metalness: 0.0, wrapRepeat: (1.0, 2.0))
        let counterMat = makeTexMat(contents: textures.woodCounter, roughness: 0.78, metalness: 0.0)
        let darkBeamMat = makePBRMat(color: rgb(0.28, 0.21, 0.15), roughness: 0.88, metalness: 0.0)
        let bambooRoofMat = makeTexMat(contents: textures.bambooRoof, roughness: 0.90, metalness: 0.0, wrapRepeat: (2.2, 1.6), doubleSided: true)
        let ironMat = makePBRMat(color: rgb(0.22, 0.18, 0.16), roughness: 0.68, metalness: 0.65)

        // Left & right main weathered doorway posts (x = ±0.92, height = 2.35m)
        for sx in [-0.92, 0.92] {
            let postGeo = SCNBox(width: 0.12, height: 2.35, length: 0.14, chamferRadius: 0.006)
            postGeo.materials = [tealWoodTallMat]
            let post = SCNNode(geometry: postGeo)
            post.position = v3(sx, 1.175, 0.0)
            kioskRoot.addChildNode(post)
        }

        // Left & right weathered turquoise plank wing walls (individual timber planks for tactile relief)
        for side in [-1.0, 1.0] {
            for k in 0..<5 {
                let px = side * (1.06 + Double(k) * 0.175)
                let zJitter = (k % 2 == 0) ? -0.004 : 0.004
                let plankGeo = SCNBox(width: 0.166, height: 2.35, length: 0.048, chamferRadius: 0.004)
                plankGeo.materials = [tealWoodTallMat]
                let plank = SCNNode(geometry: plankGeo)
                plank.position = v3(px, 1.175, zJitter)
                kioskRoot.addChildNode(plank)
            }
            // Corner outer timber posts
            let outerGeo = SCNBox(width: 0.11, height: 2.42, length: 0.12, chamferRadius: 0.005)
            outerGeo.materials = [darkBeamMat]
            let outer = SCNNode(geometry: outerGeo)
            outer.position = v3(side * 1.88, 1.21, 0.0)
            kioskRoot.addChildNode(outer)

            // Rear pavilion support posts (wide enough so central doorway to salt flats stays 100% open)
            let rearPostGeo = SCNBox(width: 0.11, height: 2.68, length: 0.11, chamferRadius: 0.005)
            rearPostGeo.materials = [darkBeamMat]
            let rearPost = SCNNode(geometry: rearPostGeo)
            rearPost.position = v3(side * 1.84, 1.34, -1.55)
            kioskRoot.addChildNode(rearPost)

            // Side tie beam connecting front & rear posts under roof
            let tieGeo = SCNBox(width: 0.08, height: 0.11, length: 1.75, chamferRadius: 0.004)
            tieGeo.materials = [darkBeamMat]
            let tie = SCNNode(geometry: tieGeo)
            tie.position = v3(side * 1.84, 2.38, -0.78)
            kioskRoot.addChildNode(tie)
        }

        // Left open hinged turquoise wooden shutter door (iconic detail from Loket-3D.png)
        let shutterPivot = SCNNode()
        shutterPivot.position = v3(-0.98, 1.56, 0.07)
        shutterPivot.eulerAngles = eul(0.0, -112.0, 0.0)
        for p in 0..<4 {
            let spGeo = SCNBox(width: 0.155, height: 1.22, length: 0.032, chamferRadius: 0.003)
            spGeo.materials = [tealWoodMat]
            let sp = SCNNode(geometry: spGeo)
            sp.position = v3(0.09 + Double(p) * 0.162, 0.0, 0.0)
            shutterPivot.addChildNode(sp)
        }
        for by in [-0.42, 0.42] {
            let battenGeo = SCNBox(width: 0.64, height: 0.075, length: 0.024, chamferRadius: 0.003)
            battenGeo.materials = [tealWoodMat]
            let batten = SCNNode(geometry: battenGeo)
            batten.position = v3(0.33, by, 0.022)
            shutterPivot.addChildNode(batten)

            let hingeGeo = SCNBox(width: 0.24, height: 0.032, length: 0.008, chamferRadius: 0.002)
            hingeGeo.materials = [ironMat]
            let hinge = SCNNode(geometry: hingeGeo)
            hinge.position = v3(0.12, by, 0.036)
            shutterPivot.addChildNode(hinge)
        }
        kioskRoot.addChildNode(shutterPivot)

        // Heavy top timber lintel beam (y = 2.22) + weathered vertical turquoise transom above
        let lintelGeo = SCNBox(width: 3.92, height: 0.12, length: 0.16, chamferRadius: 0.006)
        lintelGeo.materials = [darkBeamMat]
        let lintel = SCNNode(geometry: lintelGeo)
        lintel.position = v3(0.0, 2.22, 0.0)
        kioskRoot.addChildNode(lintel)

        for k in 0..<22 {
            let tx = -1.80 + Double(k) * 0.171
            let trGeo = SCNBox(width: 0.162, height: 0.40, length: 0.044, chamferRadius: 0.003)
            trGeo.materials = [tealWoodMat]
            let tr = SCNNode(geometry: trGeo)
            tr.position = v3(tx, 2.46, (k % 2 == 0) ? -0.003 : 0.003)
            kioskRoot.addChildNode(tr)
        }

        // Dark scratched thick wooden counter plank — TOP SURFACE EXACTLY AT y = 0.95
        let counterGeo = SCNBox(width: 1.92, height: 0.06, length: 0.64, chamferRadius: 0.007)
        counterGeo.materials = [counterMat]
        let counterNode = SCNNode(geometry: counterGeo)
        counterNode.position = v3(0.0, WorldSets.counterTopY - 0.03, 0.0) // center y = 0.92 -> top = 0.95
        kioskRoot.addChildNode(counterNode)

        // Under-counter corbel brackets
        for cx in [-0.80, 0.80] {
            let corbelGeo = SCNBox(width: 0.06, height: 0.18, length: 0.24, chamferRadius: 0.004)
            corbelGeo.materials = [darkBeamMat]
            let corbel = SCNNode(geometry: corbelGeo)
            corbel.position = v3(cx, 0.80, 0.10)
            kioskRoot.addChildNode(corbel)
        }

        // Front lower weathered turquoise timber skirt (y: 0..0.90, z = +0.21, just behind latch at z = 0.25)
        for k in 0..<12 {
            let sx = -0.88 + Double(k) * 0.16
            let skGeo = SCNBox(width: 0.152, height: 0.90, length: 0.042, chamferRadius: 0.004)
            skGeo.materials = [tealWoodMat]
            let sk = SCNNode(geometry: skGeo)
            sk.position = v3(sx, 0.45, 0.215 + ((k % 2 == 0) ? -0.002 : 0.002))
            kioskRoot.addChildNode(sk)
        }
        // Horizontal wooden apron rail right behind latchWorldPos (-0.24, 0.87, 0.25)
        let apronRailGeo = SCNBox(width: 1.90, height: 0.055, length: 0.026, chamferRadius: 0.003)
        apronRailGeo.materials = [darkBeamMat]
        let apronRail = SCNNode(geometry: apronRailGeo)
        apronRail.position = v3(0.0, 0.865, 0.236)
        kioskRoot.addChildNode(apronRail)

        let baseTrimGeo = SCNBox(width: 1.92, height: 0.075, length: 0.052, chamferRadius: 0.004)
        baseTrimGeo.materials = [darkBeamMat]
        let baseTrim = SCNNode(geometry: baseTrimGeo)
        baseTrim.position = v3(0.0, 0.038, 0.218)
        kioskRoot.addChildNode(baseTrim)

        // Slanted roof rafters + woven dried bamboo overhang casting warm architectural shade
        let roofGroup = SCNNode()
        roofGroup.position = v3(0.0, 2.58, -0.45)
        roofGroup.eulerAngles = eul(8.5, 0.0, 0.0) // slopes gently down toward front (+Z) overhang

        for r in 0..<8 {
            let rx = -1.96 + Double(r) * 0.56
            let rafterGeo = SCNBox(width: 0.07, height: 0.105, length: 2.95, chamferRadius: 0.005)
            rafterGeo.materials = [darkBeamMat]
            let rafter = SCNNode(geometry: rafterGeo)
            rafter.position = v3(rx, 0.0, 0.0)
            roofGroup.addChildNode(rafter)
        }
        for pz in [-1.25, 0.0, 1.25] {
            let purlinGeo = SCNCylinder(radius: 0.032, height: 4.35)
            purlinGeo.materials = [darkBeamMat]
            let purlin = SCNNode(geometry: purlinGeo)
            purlin.position = v3(0.0, 0.068, pz)
            purlin.eulerAngles = eul(0.0, 0.0, 90.0)
            roofGroup.addChildNode(purlin)
        }
        let roofDeckGeo = SCNBox(width: 4.40, height: 0.048, length: 3.05, chamferRadius: 0.008)
        roofDeckGeo.materials = [bambooRoofMat]
        let roofDeck = SCNNode(geometry: roofDeckGeo)
        roofDeck.position = v3(0.0, 0.108, 0.0)
        roofGroup.addChildNode(roofDeck)

        // Front woven bamboo eaves lip pole
        let eavesPoleGeo = SCNCylinder(radius: 0.036, height: 4.44)
        eavesPoleGeo.materials = [bambooRoofMat]
        let eavesPole = SCNNode(geometry: eavesPoleGeo)
        eavesPole.position = v3(0.0, 0.095, 1.50)
        eavesPole.eulerAngles = eul(0.0, 0.0, 90.0)
        roofGroup.addChildNode(eavesPole)
        kioskRoot.addChildNode(roofGroup)

        // Wooden post stand right of kiosk for boardBusNode
        let standPostGeo = SCNBox(width: 0.068, height: 1.58, length: 0.068, chamferRadius: 0.004)
        standPostGeo.materials = [darkBeamMat]
        let standPost = SCNNode(geometry: standPostGeo)
        standPost.position = v3(1.26, 0.79, 0.21)
        standPost.eulerAngles = eul(0.0, -10.0, 0.0)
        kioskRoot.addChildNode(standPost)

        let standBaseGeo = SCNBox(width: 0.36, height: 0.045, length: 0.28, chamferRadius: 0.006)
        standBaseGeo.materials = [darkBeamMat]
        let standBase = SCNNode(geometry: standBaseGeo)
        standBase.position = v3(1.26, 0.022, 0.21)
        standBase.eulerAngles = eul(0.0, -10.0, 0.0)
        kioskRoot.addChildNode(standBase)

        // Counter Ambiance Props (Static children of kioskRoot)
        buildCounterAmbianceProps(textures: textures)
    }

    private func buildCounterAmbianceProps(textures: TextureBank) {
        // 1. Rustic woven rattan bowl filled with sparkling crystal salt mounds at (-0.68, 0.95, 0.14)
        let bowlRoot = SCNNode()
        bowlRoot.position = v3(-0.68, WorldSets.counterTopY, 0.14)

        let rattanMatA = makePBRMat(color: rgb(0.56, 0.41, 0.25), roughness: 0.86, metalness: 0.0)
        let rattanMatB = makePBRMat(color: rgb(0.47, 0.34, 0.20), roughness: 0.88, metalness: 0.0)
        let saltHeapMat = makeTexMat(contents: textures.saltCrystal, roughness: 0.36, metalness: 0.02)

        // Flat woven bottom disc
        let baseGeo = SCNCylinder(radius: 0.064, height: 0.008)
        baseGeo.materials = [rattanMatB]
        let baseNode = SCNNode(geometry: baseGeo)
        baseNode.position = v3(0.0, 0.004, 0.0)
        bowlRoot.addChildNode(baseNode)

        // 7 Stacked tapered braided rattan reed coils forming authentic flared basket bowl
        for ring in 0..<7 {
            let t = Double(ring) / 6.0
            let r = lerp(0.064, 0.106, pow(t, 0.78))
            let y = 0.008 + t * 0.054
            let coilGeo = SCNTorus(ringRadius: CGFloat(r), pipeRadius: CGFloat(ring == 6 ? 0.0075 : 0.0055))
            coilGeo.materials = [ring % 2 == 0 ? rattanMatA : rattanMatB]
            let coil = SCNNode(geometry: coilGeo)
            coil.position = v3(0.0, y, 0.0)
            bowlRoot.addChildNode(coil)
        }

        // Sculpted mound of sparkling coarse white salt crystals inside bowl
        let saltMoundGeo = SCNSphere(radius: 0.098)
        saltMoundGeo.materials = [saltHeapMat]
        let saltMound = SCNNode(geometry: saltMoundGeo)
        saltMound.position = v3(0.0, 0.044, 0.0)
        saltMound.scale = v3(0.98, 0.34, 0.98)
        bowlRoot.addChildNode(saltMound)

        // Coarse crystal grains crowning the salt mound + scattered on counter next to bowl
        let crystalGeo = SCNBox(width: 0.0055, height: 0.0045, length: 0.0055, chamferRadius: 0.001)
        crystalGeo.materials = [saltHeapMat]
        for i in 0..<18 {
            let fi = Double(i)
            let ang = fi * 2.39996 // golden angle spiral
            let rad = 0.012 + sqrt(fi / 18.0) * 0.072
            let h = 0.062 + (1.0 - rad / 0.09) * 0.014
            let c = SCNNode(geometry: crystalGeo)
            c.position = v3(cos(ang) * rad, h, sin(ang) * rad)
            c.eulerAngles = eul(fi * 29.0, fi * 43.0, fi * 17.0)
            bowlRoot.addChildNode(c)
        }
        // Scattered stray salt granules on wooden counter right beside the bowl (matching Loket-3D.png!)
        let spillOffsets: [(Double, Double)] = [
            (0.115, 0.045), (0.128, 0.032), (0.140, 0.052), (0.105, 0.075),
            (0.132, 0.068), (0.152, 0.040), (0.098, 0.092), (0.118, 0.088),
            (0.160, 0.060), (0.145, 0.020)
        ]
        for (idx, (sx, sz)) in spillOffsets.enumerated() {
            let grain = SCNNode(geometry: crystalGeo)
            grain.position = v3(sx, 0.0022, sz)
            grain.scale = v3(0.65, 0.55, 0.65)
            grain.eulerAngles = eul(0.0, Double(idx) * 37.0, 0.0)
            bowlRoot.addChildNode(grain)
        }
        kioskRoot.addChildNode(bowlRoot)

        // 2. Chipped cream enamel mug beside the bowl at (-0.52, 0.95, 0.22)
        let mugRoot = SCNNode()
        mugRoot.position = v3(-0.52, WorldSets.counterTopY, 0.22)
        mugRoot.eulerAngles = eul(0.0, 28.0, 0.0)

        let creamEnamelMat = makePBRMat(color: rgb(0.93, 0.90, 0.82), roughness: 0.24, metalness: 0.05)
        let navyRimMat = makePBRMat(color: rgb(0.12, 0.22, 0.29), roughness: 0.28, metalness: 0.12)
        let chipIronMat = makePBRMat(color: rgb(0.16, 0.13, 0.12), roughness: 0.72, metalness: 0.55)

        let mugBodyGeo = SCNCylinder(radius: 0.037, height: 0.078)
        mugBodyGeo.materials = [creamEnamelMat]
        let mugBody = SCNNode(geometry: mugBodyGeo)
        mugBody.position = v3(0.0, 0.039, 0.0)
        mugRoot.addChildNode(mugBody)

        let mugRimGeo = SCNTorus(ringRadius: 0.0365, pipeRadius: 0.0038)
        mugRimGeo.materials = [navyRimMat]
        let mugRim = SCNNode(geometry: mugRimGeo)
        mugRim.position = v3(0.0, 0.077, 0.0)
        mugRoot.addChildNode(mugRim)

        let mugHollowGeo = SCNCylinder(radius: 0.032, height: 0.004)
        mugHollowGeo.materials = [makePBRMat(color: rgb(0.24, 0.19, 0.15), roughness: 0.18, metalness: 0.0)]
        let mugHollow = SCNNode(geometry: mugHollowGeo)
        mugHollow.position = v3(0.0, 0.076, 0.0)
        mugRoot.addChildNode(mugHollow)

        let mugHandleGeo = SCNTorus(ringRadius: 0.022, pipeRadius: 0.0045)
        mugHandleGeo.materials = [creamEnamelMat]
        let mugHandle = SCNNode(geometry: mugHandleGeo)
        mugHandle.position = v3(-0.038, 0.042, 0.0)
        mugHandle.eulerAngles = eul(90.0, 0.0, 0.0)
        mugRoot.addChildNode(mugHandle)

        // Authentic tiny dark enamel chip fleck on the rim
        let chipGeo = SCNBox(width: 0.009, height: 0.007, length: 0.004, chamferRadius: 0.001)
        chipGeo.materials = [chipIronMat]
        let chip = SCNNode(geometry: chipGeo)
        chip.position = v3(0.016, 0.071, 0.034)
        chip.eulerAngles = eul(0.0, 24.0, 8.0)
        mugRoot.addChildNode(chip)
        kioskRoot.addChildNode(mugRoot)

        // 3. Right-side small weathered galvanized metal basin near faucet at (0.72, 0.95, -0.14)
        let basinRoot = SCNNode()
        basinRoot.position = v3(0.72, WorldSets.counterTopY, -0.14)

        let zincMat = makePBRMat(color: rgb(0.62, 0.65, 0.67), roughness: 0.42, metalness: 0.72)
        let basinWallGeo = SCNCone(topRadius: 0.105, bottomRadius: 0.078, height: 0.048)
        basinWallGeo.materials = [zincMat]
        let basinWall = SCNNode(geometry: basinWallGeo)
        basinWall.position = v3(0.0, 0.024, 0.0)
        basinRoot.addChildNode(basinWall)

        let basinRimGeo = SCNTorus(ringRadius: 0.105, pipeRadius: 0.0045)
        basinRimGeo.materials = [zincMat]
        let basinRim = SCNNode(geometry: basinRimGeo)
        basinRim.position = v3(0.0, 0.048, 0.0)
        basinRoot.addChildNode(basinRim)

        let basinInnerGeo = SCNCylinder(radius: 0.092, height: 0.003)
        basinInnerGeo.materials = [makePBRMat(color: rgb(0.38, 0.42, 0.45), roughness: 0.22, metalness: 0.60)]
        let basinInner = SCNNode(geometry: basinInnerGeo)
        basinInner.position = v3(0.0, 0.045, 0.0)
        basinRoot.addChildNode(basinInner)
        kioskRoot.addChildNode(basinRoot)

        // 4. Folded faded indigo-and-cream striped cloth near faucet at (0.64, 0.95, 0.18)
        let clothRoot = SCNNode()
        clothRoot.position = v3(0.64, WorldSets.counterTopY, 0.18)
        clothRoot.eulerAngles = eul(0.0, -18.0, 0.0)
        let clothCreamMat = makePBRMat(color: rgb(0.84, 0.80, 0.72), roughness: 0.90, metalness: 0.0)
        let clothIndigoMat = makePBRMat(color: rgb(0.24, 0.34, 0.46), roughness: 0.90, metalness: 0.0)

        for layer in 0..<2 {
            let foldGeo = SCNBox(width: 0.145, height: 0.011, length: 0.105, chamferRadius: 0.004)
            foldGeo.materials = [clothCreamMat]
            let fold = SCNNode(geometry: foldGeo)
            fold.position = v3(Double(layer) * 0.004, 0.0055 + Double(layer) * 0.010, Double(layer) * -0.003)
            fold.eulerAngles = eul(0.0, Double(layer) * 4.5, 0.0)
            clothRoot.addChildNode(fold)

            for s in [-0.042, 0.0, 0.042] {
                let stripeGeo = SCNBox(width: 0.016, height: 0.0118, length: 0.104, chamferRadius: 0.002)
                stripeGeo.materials = [clothIndigoMat]
                let stripe = SCNNode(geometry: stripeGeo)
                stripe.position = v3(s, 0.0, 0.0)
                fold.addChildNode(stripe)
            }
        }
        kioskRoot.addChildNode(clothRoot)
    }

    private func buildWoodenBench(textures: TextureBank) {
        let bench = SCNNode()
        bench.name = "CoastalWoodenBench"
        bench.position = WorldSets.benchCenterPos // (0, 0, 2.60)

        let plankMat = makeTexMat(contents: textures.woodBench, roughness: 0.84, metalness: 0.0)
        let legMat = makeTexMat(contents: textures.woodBench, roughness: 0.88, metalness: 0.0)
        let boltMat = makePBRMat(color: rgb(0.24, 0.21, 0.19), roughness: 0.60, metalness: 0.72)

        // 4 Horizontal coastal wooden slats — TOP SURFACE EXACTLY AT y = 0.46
        let slatThickness = 0.038
        let slatCenterY = WorldSets.benchSeatY - slatThickness * 0.5 // 0.441 -> top = 0.460
        let slatZs = [-0.195, -0.065, 0.065, 0.195]
        for sz in slatZs {
            let slatGeo = SCNBox(width: 2.10, height: CGFloat(slatThickness), length: 0.112, chamferRadius: 0.005)
            slatGeo.materials = [plankMat]
            let slat = SCNNode(geometry: slatGeo)
            slat.position = v3(0.0, slatCenterY, sz)
            bench.addChildNode(slat)

            // Rusted iron carriage bolt heads above the legs
            for bx in [-0.84, 0.84] {
                let boltGeo = SCNCylinder(radius: 0.007, height: 0.004)
                boltGeo.materials = [boltMat]
                let bolt = SCNNode(geometry: boltGeo)
                bolt.position = v3(bx, slatThickness * 0.5 + 0.001, 0.0)
                slat.addChildNode(bolt)
            }
        }

        // 3 Under-slat cross cleats
        for cx in [-0.84, 0.0, 0.84] {
            let cleatGeo = SCNBox(width: 0.065, height: 0.045, length: 0.46, chamferRadius: 0.004)
            cleatGeo.materials = [legMat]
            let cleat = SCNNode(geometry: cleatGeo)
            cleat.position = v3(cx, WorldSets.benchSeatY - slatThickness - 0.022, 0.0)
            bench.addChildNode(cleat)
        }

        // 4 Sturdy bench legs resting cleanly at y = 0.0
        let legH = WorldSets.benchSeatY - slatThickness
        for lx in [-0.84, 0.84] {
            for lz in [-0.175, 0.175] {
                let legGeo = SCNBox(width: 0.072, height: CGFloat(legH), length: 0.072, chamferRadius: 0.005)
                legGeo.materials = [legMat]
                let leg = SCNNode(geometry: legGeo)
                leg.position = v3(lx, legH * 0.5, lz)
                bench.addChildNode(leg)
            }
            // Side leg cross-brace
            let braceGeo = SCNBox(width: 0.052, height: 0.055, length: 0.36, chamferRadius: 0.004)
            braceGeo.materials = [legMat]
            let brace = SCNNode(geometry: braceGeo)
            brace.position = v3(lx, 0.16, 0.0)
            bench.addChildNode(brace)
        }

        // Longitudinal lower stretcher beam
        let stretcherGeo = SCNBox(width: 1.72, height: 0.058, length: 0.052, chamferRadius: 0.004)
        stretcherGeo.materials = [legMat]
        let stretcher = SCNNode(geometry: stretcherGeo)
        stretcher.position = v3(0.0, 0.16, 0.0)
        bench.addChildNode(stretcher)

        kioskRoot.addChildNode(bench)
    }

    // MARK: - 2. Vintage Teal Intercity Bus Interior & Parallax Sunset Salt Exterior

    private func buildBusEnvironment(textures: TextureBank) {
        let vinylMat = makeTexMat(contents: textures.busVinylTeal, roughness: 0.34, metalness: 0.04)
        let vinylBackMat = makeTexMat(contents: textures.busVinylTeal, roughness: 0.44, metalness: 0.02)
        let chromeMat = makePBRMat(color: rgb(0.84, 0.86, 0.88), roughness: 0.18, metalness: 0.90)
        let darkSteelMat = makePBRMat(color: rgb(0.22, 0.25, 0.27), roughness: 0.48, metalness: 0.72)
        let floorMat = makePBRMat(color: rgb(0.14, 0.17, 0.18), roughness: 0.82, metalness: 0.08)
        let wallLowerMat = makePBRMat(color: rgb(0.56, 0.54, 0.47), roughness: 0.74, metalness: 0.12)
        let ceilingMat = makePBRMat(color: rgb(0.76, 0.73, 0.64), roughness: 0.72, metalness: 0.08, doubleSided: true)
        let mullionMat = makePBRMat(color: rgb(0.62, 0.61, 0.56), roughness: 0.40, metalness: 0.62)
        let windowGlassMat = makePBRMat(color: rgb(0.95, 0.90, 0.80), roughness: 0.06, metalness: 0.12)
        windowGlassMat.transparency = 0.09
        windowGlassMat.writesToDepthBuffer = false

        // Cabin dimensions: x in [-1.08 .. +0.92] (width 2.0m), y in [0.0 .. 2.15], z in [-3.7 .. +3.3] (length 7.0m)
        let cabinCenterX = -0.08

        // Scuffed dark ribbed floor (top at y = 0.0)
        let floorGeo = SCNBox(width: 2.06, height: 0.06, length: 7.2, chamferRadius: 0.0)
        floorGeo.materials = [floorMat]
        let floorNode = SCNNode(geometry: floorGeo)
        floorNode.position = v3(cabinCenterX, -0.03, -0.2)
        busRoot.addChildNode(floorNode)

        // Subtle aluminum aisle tread strips
        for tx in [-0.88, -0.68] {
            let stripGeo = SCNBox(width: 0.025, height: 0.004, length: 6.8, chamferRadius: 0.0)
            stripGeo.materials = [mullionMat]
            let strip = SCNNode(geometry: stripGeo)
            strip.position = v3(tx, 0.002, -0.2)
            busRoot.addChildNode(strip)
        }

        // Right Bus Window Wall at x = +0.92 (y = 0.85..1.62 windows with metallic mullions & sliding frames)
        let rightWallLowerGeo = SCNBox(width: 0.07, height: 0.85, length: 7.2, chamferRadius: 0.005)
        rightWallLowerGeo.materials = [wallLowerMat]
        let rightWallLower = SCNNode(geometry: rightWallLowerGeo)
        rightWallLower.position = v3(0.955, 0.425, -0.2)
        busRoot.addChildNode(rightWallLower)

        let rightSillGeo = SCNBox(width: 0.10, height: 0.04, length: 7.2, chamferRadius: 0.008)
        rightSillGeo.materials = [mullionMat]
        let rightSill = SCNNode(geometry: rightSillGeo)
        rightSill.position = v3(0.93, 0.85, -0.2)
        busRoot.addChildNode(rightSill)

        let rightHeaderGeo = SCNBox(width: 0.09, height: 0.28, length: 7.2, chamferRadius: 0.006)
        rightHeaderGeo.materials = [ceilingMat]
        let rightHeader = SCNNode(geometry: rightHeaderGeo)
        rightHeader.position = v3(0.94, 1.76, -0.2)
        busRoot.addChildNode(rightHeader)

        // Sliding window horizontal mid-transom bar along right windows
        let midBarGeo = SCNBox(width: 0.036, height: 0.034, length: 7.1, chamferRadius: 0.004)
        midBarGeo.materials = [mullionMat]
        let midBar = SCNNode(geometry: midBarGeo)
        midBar.position = v3(0.925, 1.26, -0.2)
        busRoot.addChildNode(midBar)

        // Vertical brushed metallic mullions framing tall vintage bus windows along right wall
        let mullionZs = [-3.55, -2.55, -1.55, -0.55, 0.45, 1.45, 2.45]
        for mz in mullionZs {
            let mulGeo = SCNBox(width: 0.072, height: 0.80, length: 0.078, chamferRadius: 0.006)
            mulGeo.materials = [mullionMat]
            let mul = SCNNode(geometry: mulGeo)
            mul.position = v3(0.935, 1.24, mz)
            busRoot.addChildNode(mul)

            // Subtle chrome window latch catch on sill
            let catchGeo = SCNBox(width: 0.022, height: 0.016, length: 0.045, chamferRadius: 0.003)
            catchGeo.materials = [chromeMat]
            let wCatch = SCNNode(geometry: catchGeo)
            wCatch.position = v3(0.905, 1.26, mz + 0.48)
            busRoot.addChildNode(wCatch)
        }

        // Subtle reflective glass strip on right windows (castsShadow = false so sunset rays stream straight through)
        let glassGeo = SCNPlane(width: 7.0, height: 0.76)
        glassGeo.materials = [windowGlassMat]
        let glassNode = SCNNode(geometry: glassGeo)
        glassNode.position = v3(0.94, 1.24, -0.2)
        glassNode.eulerAngles = eul(0.0, -90.0, 0.0)
        glassNode.castsShadow = false
        busRoot.addChildNode(glassNode)

        // Left Bus Wall at x = -1.08
        let leftWallLowerGeo = SCNBox(width: 0.07, height: 0.86, length: 7.2, chamferRadius: 0.005)
        leftWallLowerGeo.materials = [wallLowerMat]
        let leftWallLower = SCNNode(geometry: leftWallLowerGeo)
        leftWallLower.position = v3(-1.115, 0.43, -0.2)
        busRoot.addChildNode(leftWallLower)

        let leftHeaderGeo = SCNBox(width: 0.09, height: 0.28, length: 7.2, chamferRadius: 0.006)
        leftHeaderGeo.materials = [ceilingMat]
        let leftHeader = SCNNode(geometry: leftHeaderGeo)
        leftHeader.position = v3(-1.10, 1.76, -0.2)
        busRoot.addChildNode(leftHeader)

        for mz in mullionZs {
            let mulGeo = SCNBox(width: 0.072, height: 0.80, length: 0.082, chamferRadius: 0.006)
            mulGeo.materials = [mullionMat]
            let mul = SCNNode(geometry: mulGeo)
            mul.position = v3(-1.095, 1.24, mz)
            busRoot.addChildNode(mul)
        }

        // Curved Vaulted Ceiling (y = 1.90 .. 2.15) with overlapping panels (zero sky-slit gaps) & overhead chrome grab rail
        let vaultSegs = 7
        for i in 0..<vaultSegs {
            let a0 = -Double.pi * 0.44 + (Double(i) / Double(vaultSegs)) * (Double.pi * 0.88)
            let a1 = -Double.pi * 0.44 + (Double(i + 1) / Double(vaultSegs)) * (Double.pi * 0.88)
            let am = 0.5 * (a0 + a1)
            let px = cabinCenterX + sin(am) * 1.06
            let py = 1.78 + cos(am) * 0.36
            let panelGeo = SCNBox(width: 0.48, height: 0.045, length: 7.3, chamferRadius: 0.0)
            panelGeo.materials = [ceilingMat]
            let panel = SCNNode(geometry: panelGeo)
            panel.position = v3(px, py, -0.2)
            panel.eulerAngles = SCNVector3(0, 0, CGFloat(-am * 0.38))
            busRoot.addChildNode(panel)
        }

        // Curved interior ceiling metal ribs
        for rz in [-3.4, -2.4, -1.4, -0.4, 0.6, 1.6, 2.6] {
            let ribGeo = SCNBox(width: 1.92, height: 0.045, length: 0.048, chamferRadius: 0.01)
            ribGeo.materials = [mullionMat]
            let rib = SCNNode(geometry: ribGeo)
            rib.position = v3(cabinCenterX, 2.09, rz)
            busRoot.addChildNode(rib)
        }

        // Overhead brushed chrome grab rail + stanchion hangers (signature Sebangku-3D.png ceiling detail!)
        let grabRailGeo = SCNCylinder(radius: 0.015, height: 6.4)
        grabRailGeo.materials = [chromeMat]
        let grabRail = SCNNode(geometry: grabRailGeo)
        grabRail.position = v3(-0.22, 1.88, -0.2)
        grabRail.eulerAngles = eul(90.0, 0.0, 0.0)
        busRoot.addChildNode(grabRail)

        for hz in [-2.8, -1.4, 0.0, 1.4] {
            let hangerGeo = SCNCylinder(radius: 0.011, height: 0.24)
            hangerGeo.materials = [chromeMat]
            let hanger = SCNNode(geometry: hangerGeo)
            hanger.position = v3(-0.22, 2.00, hz)
            busRoot.addChildNode(hanger)
        }

        // Overhead luggage rail above right windows
        for lx in [0.52, 0.72] {
            let lugGeo = SCNCylinder(radius: 0.011, height: 6.4)
            lugGeo.materials = [chromeMat]
            let lug = SCNNode(geometry: lugGeo)
            lug.position = v3(lx, 1.76, -0.2)
            lug.eulerAngles = eul(90.0, 0.0, 0.0)
            busRoot.addChildNode(lug)
        }

        // Recessed ceiling dome lamp fixture
        let lampFrameGeo = SCNBox(width: 0.14, height: 0.032, length: 0.26, chamferRadius: 0.008)
        lampFrameGeo.materials = [mullionMat]
        let lampFrame = SCNNode(geometry: lampFrameGeo)
        lampFrame.position = v3(-0.46, 2.11, -1.25)
        busRoot.addChildNode(lampFrame)

        // Rear bus bulkhead wall at z = -3.72 with wide rear sunset window opening
        let rearLowerGeo = SCNBox(width: 2.12, height: 0.92, length: 0.10, chamferRadius: 0.0)
        rearLowerGeo.materials = [wallLowerMat]
        let rearLower = SCNNode(geometry: rearLowerGeo)
        rearLower.position = v3(cabinCenterX, 0.46, -3.72)
        busRoot.addChildNode(rearLower)

        let rearUpperGeo = SCNBox(width: 2.12, height: 0.46, length: 0.10, chamferRadius: 0.0)
        rearUpperGeo.materials = [ceilingMat]
        let rearUpper = SCNNode(geometry: rearUpperGeo)
        rearUpper.position = v3(cabinCenterX, 1.92, -3.72)
        busRoot.addChildNode(rearUpper)

        for rx in [-1.06, -0.08, 0.90] {
            let rmGeo = SCNBox(width: 0.08, height: 0.80, length: 0.09, chamferRadius: 0.005)
            rmGeo.materials = [mullionMat]
            let rm = SCNNode(geometry: rmGeo)
            rm.position = v3(rx, 1.31, -3.72)
            busRoot.addChildNode(rm)
        }

        // Rows of Weathered Teal Vinyl Bench Seats (Hero row at z = 0.0 + 3 background rows at -0.95, -1.90, -2.85)
        let rowZs = [0.0, -0.95, -1.90, -2.85]
        for (idx, rz) in rowZs.enumerated() {
            let rowNode = buildBusBenchSeat(
                width: 1.26,
                vinylMat: vinylMat,
                backMat: vinylBackMat,
                chromeMat: chromeMat,
                steelMat: darkSteelMat,
                hasCenterSeam: true
            )
            // Centered at x = +0.06 -> spans -0.57 .. +0.69 (Sari at -0.26 left, Bima at +0.32 right!)
            rowNode.position = v3(0.06, 0.0, rz)
            busRoot.addChildNode(rowNode)

            // Add background aisle-left single seats on rows behind hero row for rich depth
            if idx > 0 {
                let leftSeat = buildBusBenchSeat(
                    width: 0.48,
                    vinylMat: vinylMat,
                    backMat: vinylBackMat,
                    chromeMat: chromeMat,
                    steelMat: darkSteelMat,
                    hasCenterSeam: false
                )
                leftSeat.position = v3(-0.84, 0.0, rz)
                busRoot.addChildNode(leftSeat)
            }
        }

        // Soft volumetric-feel golden sunset light shafts slanting through right bus windows
        let shaftMat = SCNMaterial()
        shaftMat.lightingModel = .constant
        shaftMat.diffuse.contents = rgb(1.0, 0.78, 0.42, 0.085)
        shaftMat.blendMode = .add
        shaftMat.writesToDepthBuffer = false
        shaftMat.isDoubleSided = true
        for sz in [-2.0, -1.0, 0.0, 0.95] {
            let sGeo = SCNPlane(width: 0.76, height: 1.55)
            sGeo.materials = [shaftMat]
            let shaft = SCNNode(geometry: sGeo)
            shaft.position = v3(0.38, 1.12, sz)
            shaft.eulerAngles = eul(0.0, 82.0, 62.0)
            shaft.castsShadow = false
            busRoot.addChildNode(shaft)
            busSunShaftNodes.append(shaft)
        }

        // Animated Parallax Salt-Flat Exterior outside right windows (x = +2.5 .. +36.0)
        buildBusParallaxExterior(textures: textures)
    }

    private func buildBusBenchSeat(
        width: Double,
        vinylMat: SCNMaterial,
        backMat: SCNMaterial,
        chromeMat: SCNMaterial,
        steelMat: SCNMaterial,
        hasCenterSeam: Bool
    ) -> SCNNode {
        let seat = SCNNode()

        // Seat bottom cushion — TOP SURFACE EXACTLY AT y = 0.46 (WorldSets.busSeatY)
        let cushionH = 0.12
        let cushionGeo = SCNBox(width: CGFloat(width), height: CGFloat(cushionH), length: 0.48, chamferRadius: 0.036)
        cushionGeo.materials = [vinylMat]
        let cushion = SCNNode(geometry: cushionGeo)
        cushion.position = v3(0.0, WorldSets.busSeatY - cushionH * 0.5, 0.04) // center y = 0.40 -> top = 0.46
        seat.addChildNode(cushion)

        // Subtle center stitched vinyl crease separating left & right passenger cushions
        if hasCenterSeam {
            let seamGeo = SCNBox(width: 0.012, height: 0.008, length: 0.45, chamferRadius: 0.003)
            seamGeo.materials = [steelMat]
            let seam = SCNNode(geometry: seamGeo)
            seam.position = v3(-0.02, WorldSets.busSeatY - 0.002, 0.04)
            seat.addChildNode(seam)
        }

        // Padded slightly reclined backrest
        let backPivot = SCNNode()
        backPivot.position = v3(0.0, WorldSets.busSeatY, -0.18)
        backPivot.eulerAngles = eul(-9.0, 0.0, 0.0)

        let backGeo = SCNBox(width: CGFloat(width), height: 0.56, length: 0.11, chamferRadius: 0.034)
        backGeo.materials = [vinylMat, vinylMat, backMat, vinylMat, vinylMat, vinylMat]
        let backPad = SCNNode(geometry: backGeo)
        backPad.position = v3(0.0, 0.28, -0.02)
        backPivot.addChildNode(backPad)

        // Classic brushed chrome tubular top grab rail framing the seat back (signature Sebangku-3D.png silhouette)
        let topBarGeo = SCNCylinder(radius: 0.014, height: CGFloat(width - 0.04))
        topBarGeo.materials = [chromeMat]
        let topBar = SCNNode(geometry: topBarGeo)
        topBar.position = v3(0.0, 0.60, -0.02)
        topBar.eulerAngles = eul(0.0, 0.0, 90.0)
        backPivot.addChildNode(topBar)

        for sx in [-width * 0.5 + 0.02, width * 0.5 - 0.02] {
            let sideBarGeo = SCNCylinder(radius: 0.014, height: 0.58)
            sideBarGeo.materials = [chromeMat]
            let sideBar = SCNNode(geometry: sideBarGeo)
            sideBar.position = v3(sx, 0.30, -0.02)
            backPivot.addChildNode(sideBar)

            let elbowGeo = SCNSphere(radius: 0.0155)
            elbowGeo.materials = [chromeMat]
            let elbow = SCNNode(geometry: elbowGeo)
            elbow.position = v3(sx, 0.60, -0.02)
            backPivot.addChildNode(elbow)
        }
        seat.addChildNode(backPivot)

        // Tubular steel floor pedestal frame (y = 0..0.35)
        for lx in [-width * 0.42, width * 0.42] {
            for lz in [-0.14, 0.18] {
                let legGeo = SCNCylinder(radius: 0.016, height: 0.36)
                legGeo.materials = [steelMat]
                let leg = SCNNode(geometry: legGeo)
                leg.position = v3(lx, 0.18, lz)
                seat.addChildNode(leg)
            }
        }

        return seat
    }

    private func buildBusParallaxExterior(textures: TextureBank) {
        let saltFlatMat = makePBRMat(color: rgb(0.95, 0.93, 0.89), roughness: 0.84, metalness: 0.0)
        saltFlatMat.multiply.contents = textures.saltCrystal
        saltFlatMat.multiply.intensity = 0.22
        saltFlatMat.multiply.wrapS = .repeat
        saltFlatMat.multiply.wrapT = .repeat
        saltFlatMat.multiply.contentsTransform = SCNMatrix4MakeScale(8.0, 18.0, 1.0)
        let terraceMat = makePBRMat(color: rgb(0.95, 0.94, 0.90), roughness: 0.86, metalness: 0.0)
        let ridgeMat = makePBRMat(color: rgb(0.93, 0.87, 0.79), roughness: 0.86, metalness: 0.0)
        let postMat = makePBRMat(color: rgb(0.36, 0.28, 0.21), roughness: 0.88, metalness: 0.0)
        let waterSheenMat = makePBRMat(color: rgb(0.95, 0.84, 0.69), roughness: 0.35, metalness: 0.06)

        // Broad static salt-flat coastal ground bed stretching outside right window
        let bedGeo = SCNBox(width: 54.0, height: 0.10, length: 120.0, chamferRadius: 0.0)
        bedGeo.materials = [saltFlatMat]
        let bed = SCNNode(geometry: bedGeo)
        bed.position = v3(29.0, -0.22, -4.0)
        busRoot.addChildNode(bed)

        // Layer 1 (Near: x = 4.0..9.5, speed = 1.0): repeating salt-pan bunds, wooden markers & sunset brine sheen
        let nearSpan = 48.0
        let nearMinZ = -28.0
        for i in 0..<8 {
            let bz = nearMinZ + Double(i) * (nearSpan / 8.0)
            let chunk = SCNNode()
            chunk.position = v3(0.0, 0.0, bz)

            let dikeGeo = SCNBox(width: 5.8, height: 0.26, length: 0.45, chamferRadius: 0.08)
            dikeGeo.materials = [terraceMat]
            let dike = SCNNode(geometry: dikeGeo)
            dike.position = v3(6.2, 0.0, 0.0)
            chunk.addChildNode(dike)

            let brineGeo = SCNBox(width: 4.8, height: 0.04, length: 4.4, chamferRadius: 0.01)
            brineGeo.materials = [waterSheenMat]
            let brine = SCNNode(geometry: brineGeo)
            brine.position = v3(6.4, -0.10, 2.5)
            chunk.addChildNode(brine)

            // Weathered wooden coastal marker stake for unmistakable parallax motion speed
            let stakeGeo = SCNCylinder(radius: 0.045, height: 1.25)
            stakeGeo.materials = [postMat]
            let stake = SCNNode(geometry: stakeGeo)
            stake.position = v3(3.8 + Double(i % 2) * 0.9, 0.45, 0.6)
            stake.eulerAngles = eul(0.0, 0.0, Double((i % 3) - 1) * 4.0)
            chunk.addChildNode(stake)

            busRoot.addChildNode(chunk)
            busParallaxChunks.append(ParallaxChunk(node: chunk, baseZ: bz, speed: 1.0, span: nearSpan, minZ: nearMinZ))
        }

        // Layer 2 (Mid: x = 13..24, speed = 0.55): stepped luminous white salt terraces
        let midSpan = 64.0
        let midMinZ = -36.0
        for i in 0..<6 {
            let bz = midMinZ + Double(i) * (midSpan / 6.0)
            let chunk = SCNNode()
            chunk.position = v3(0.0, 0.0, bz)

            let stepH = 0.65 + Double(i % 3) * 0.35
            let stepGeo = SCNBox(width: 10.5, height: CGFloat(stepH), length: 8.6, chamferRadius: 0.16)
            stepGeo.materials = [terraceMat]
            let step = SCNNode(geometry: stepGeo)
            step.position = v3(17.5 + Double(i % 2) * 2.2, stepH * 0.4, 0.0)
            chunk.addChildNode(step)

            busRoot.addChildNode(chunk)
            busParallaxChunks.append(ParallaxChunk(node: chunk, baseZ: bz, speed: 0.55, span: midSpan, minZ: midMinZ))
        }

        // Layer 3 (Far: x = 32..42, speed = 0.22): low golden-lit horizon salt ridges
        let farSpan = 88.0
        let farMinZ = -48.0
        for i in 0..<4 {
            let bz = farMinZ + Double(i) * (farSpan / 4.0)
            let chunk = SCNNode()
            chunk.position = v3(0.0, 0.0, bz)

            let rh = 2.2 + Double(i % 2) * 1.1
            let rGeo = SCNBox(width: 8.0, height: CGFloat(rh), length: 19.0, chamferRadius: 1.2)
            rGeo.materials = [ridgeMat]
            let ridge = SCNNode(geometry: rGeo)
            ridge.position = v3(35.0, rh * 0.32, 0.0)
            chunk.addChildNode(ridge)

            busRoot.addChildNode(chunk)
            busParallaxChunks.append(ParallaxChunk(node: chunk, baseZ: bz, speed: 0.22, span: farSpan, minZ: farMinZ))
        }
    }

    // MARK: - 3. Hero Kiosk Mechanism Prop Builders

    private static func buildCopperPlate(textures: TextureBank) -> (SCNNode, SCNNode) {
        let root = SCNNode()
        root.name = "CopperPlate"

        let bezelMat = makePBRMat(color: rgb(0.24, 0.17, 0.13), roughness: 0.52, metalness: 0.68)
        let plateMat = makeTexMat(contents: textures.copperPlate, roughness: 0.42, metalness: 0.72)
        let brassScrewMat = makeTexMat(contents: textures.brassMetal, roughness: 0.28, metalness: 0.86)
        let slotMat = makePBRMat(color: rgb(0.14, 0.10, 0.07), roughness: 0.75, metalness: 0.30)

        // Outer fixed recessed bronze bezel frame (sits flush on counter top)
        let bezelGeo = SCNBox(width: 0.236, height: 0.008, length: 0.156, chamferRadius: 0.002)
        bezelGeo.materials = [bezelMat]
        let bezel = SCNNode(geometry: bezelGeo)
        bezel.position = v3(0.0, -0.001, 0.0)
        root.addChildNode(bezel)

        // Inner depressible beveled oxidized copper plate (0.22 x 0.012 x 0.14)
        let innerGeo = SCNBox(width: 0.22, height: 0.012, length: 0.14, chamferRadius: 0.0028)
        innerGeo.materials = [plateMat]
        let inner = SCNNode(geometry: innerGeo)
        inner.position = v3(0.0, 0.004, 0.0)
        root.addChildNode(inner)

        // 4 Distinct countersunk slotted brass screws fixed cleanly at the 4 corners (stay fixed when plate depresses!)
        let corners: [(Double, Double, Double)] = [
            (-0.095, -0.056,  18.0),
            ( 0.095, -0.056, -34.0),
            (-0.095,  0.056,  62.0),
            ( 0.095,  0.056, -12.0),
        ]
        for (cx, cz, slotYaw) in corners {
            let headGeo = SCNCylinder(radius: 0.0068, height: 0.005)
            headGeo.materials = [brassScrewMat]
            let head = SCNNode(geometry: headGeo)
            head.position = v3(cx, 0.0095, cz)
            head.eulerAngles = eul(0.0, slotYaw, 0.0)

            let slotGeo = SCNBox(width: 0.0115, height: 0.0018, length: 0.0018, chamferRadius: 0.0)
            slotGeo.materials = [slotMat]
            let slot = SCNNode(geometry: slotGeo)
            slot.position = v3(0.0, 0.0022, 0.0)
            head.addChildNode(slot)

            root.addChildNode(head)
        }

        return (root, inner)
    }

    private static func buildLatch(textures: TextureBank) -> (SCNNode, SCNNode) {
        let root = SCNNode()
        root.name = "BrassLatch"

        let brassMat = makeTexMat(contents: textures.brassMetal, roughness: 0.34, metalness: 0.84)
        let darkBrassMat = makePBRMat(color: rgb(0.42, 0.32, 0.17), roughness: 0.48, metalness: 0.78)

        // Mounting backplate flush against under-counter front apron
        let plateGeo = SCNBox(width: 0.064, height: 0.032, length: 0.006, chamferRadius: 0.0015)
        plateGeo.materials = [darkBrassMat]
        let plate = SCNNode(geometry: plateGeo)
        root.addChildNode(plate)

        // Left brass catch eye-staple
        let eyeGeo = SCNTorus(ringRadius: 0.009, pipeRadius: 0.0026)
        eyeGeo.materials = [brassMat]
        let eye = SCNNode(geometry: eyeGeo)
        eye.position = v3(-0.026, 0.0, 0.008)
        eye.eulerAngles = eul(90.0, 0.0, 0.0)
        root.addChildNode(eye)

        // Right brass pivot rivet stud
        let rivetGeo = SCNCylinder(radius: 0.006, height: 0.012)
        rivetGeo.materials = [brassMat]
        let rivet = SCNNode(geometry: rivetGeo)
        rivet.position = v3(0.018, 0.0, 0.006)
        rivet.eulerAngles = eul(90.0, 0.0, 0.0)
        root.addChildNode(rivet)

        // Rotating brass hook pivot
        let pivot = SCNNode()
        pivot.position = v3(0.018, 0.0, 0.010)

        let shankGeo = SCNCapsule(capRadius: 0.0032, height: 0.048)
        shankGeo.materials = [brassMat]
        let shank = SCNNode(geometry: shankGeo)
        shank.position = v3(-0.022, 0.0, 0.0)
        shank.eulerAngles = eul(0.0, 0.0, 90.0)
        pivot.addChildNode(shank)

        let hookTipGeo = SCNCapsule(capRadius: 0.0030, height: 0.016)
        hookTipGeo.materials = [brassMat]
        let hookTip = SCNNode(geometry: hookTipGeo)
        hookTip.position = v3(-0.044, -0.006, 0.0)
        hookTip.eulerAngles = eul(0.0, 0.0, 14.0)
        pivot.addChildNode(hookTip)

        root.addChildNode(pivot)
        return (root, pivot)
    }

    private static func buildFaucet(textures: TextureBank) -> SCNNode {
        // Local (0, 0, 0) is the EXACT downward spout nozzle tip = WorldSets.faucetSpoutWorldPos (0.30, 1.22, 0.04)
        // Positioned dead-center directly above jerrycanNode's open threaded neck!
        let root = SCNNode()
        root.name = "AntiqueBrassFaucet"

        let brassMat = makeTexMat(contents: textures.brassMetal, roughness: 0.34, metalness: 0.82)
        let patinaMat = makePBRMat(color: rgb(0.36, 0.46, 0.38), roughness: 0.56, metalness: 0.48)
        let darkBoreMat = makePBRMat(color: rgb(0.05, 0.05, 0.05), roughness: 0.90, metalness: 0.10)

        // Spout nozzle tip lip at exact local (0, 0, 0)
        let lipGeo = SCNTorus(ringRadius: 0.0115, pipeRadius: 0.0028)
        lipGeo.materials = [brassMat]
        let lip = SCNNode(geometry: lipGeo)
        lip.position = v3(0.0, 0.003, 0.0)
        root.addChildNode(lip)

        let boreGeo = SCNCylinder(radius: 0.0092, height: 0.004)
        boreGeo.materials = [darkBoreMat]
        let bore = SCNNode(geometry: boreGeo)
        bore.position = v3(0.0, 0.001, 0.0)
        root.addChildNode(bore)

        // Vertical spout stem rising cleanly from nozzle (y = 0.003 .. 0.064)
        let dropGeo = SCNCylinder(radius: 0.0108, height: 0.062)
        dropGeo.materials = [brassMat]
        let drop = SCNNode(geometry: dropGeo)
        drop.position = v3(0.0, 0.034, 0.0)
        root.addChildNode(drop)

        // Seamless smooth cast-brass 90° gooseneck bend (R = 0.040, from (0, 0.064) smoothly to (0.040, 0.104))
        let bendR = 0.040
        let bendSteps = 16
        let elbowSegGeo = SCNSphere(radius: 0.0112)
        elbowSegGeo.materials = [brassMat]
        for i in 0...bendSteps {
            let t = Double(i) / Double(bendSteps)
            let ang = t * (Double.pi * 0.5)
            let bx = bendR * (1.0 - cos(ang))
            let by = 0.064 + bendR * sin(ang)
            let seg = SCNNode(geometry: elbowSegGeo)
            seg.position = v3(bx, by, 0.0)
            root.addChildNode(seg)
        }

        // Seamless horizontal cast-brass bridge tube connecting gooseneck directly into valve body (zero gap!)
        let bridgeGeo = SCNCylinder(radius: 0.0112, height: 0.066)
        bridgeGeo.materials = [brassMat]
        let bridge = SCNNode(geometry: bridgeGeo)
        bridge.position = v3(0.071, 0.104, 0.0)
        bridge.eulerAngles = eul(0.0, 0.0, 90.0)
        root.addChildNode(bridge)

        // Chunky vintage brass valve body + oxidized patina collar at (0.104, 0.104, 0)
        let bodyGeo = SCNCylinder(radius: 0.020, height: 0.050)
        bodyGeo.materials = [brassMat]
        let body = SCNNode(geometry: bodyGeo)
        body.position = v3(0.104, 0.104, 0.0)
        body.eulerAngles = eul(0.0, 0.0, 90.0)
        root.addChildNode(body)

        let patinaCollarGeo = SCNTorus(ringRadius: 0.0175, pipeRadius: 0.0046)
        patinaCollarGeo.materials = [patinaMat]
        let patinaCollar = SCNNode(geometry: patinaCollarGeo)
        patinaCollar.position = v3(0.130, 0.104, 0.0)
        patinaCollar.eulerAngles = eul(0.0, 0.0, 90.0)
        root.addChildNode(patinaCollar)

        // Vertical valve bonnet + classic T/cross brass valve handle (matching Loket-3D.png!)
        let bonnetGeo = SCNCylinder(radius: 0.013, height: 0.048)
        bonnetGeo.materials = [brassMat]
        let bonnet = SCNNode(geometry: bonnetGeo)
        bonnet.position = v3(0.104, 0.135, 0.0)
        root.addChildNode(bonnet)

        let stemGeo = SCNCylinder(radius: 0.0068, height: 0.026)
        stemGeo.materials = [patinaMat]
        let stem = SCNNode(geometry: stemGeo)
        stem.position = v3(0.104, 0.167, 0.0)
        root.addChildNode(stem)

        // 4-spoke cross valve handle with rounded finials
        let hubGeo = SCNSphere(radius: 0.0108)
        hubGeo.materials = [brassMat]
        let hub = SCNNode(geometry: hubGeo)
        hub.position = v3(0.104, 0.179, 0.0)
        root.addChildNode(hub)

        for rotY in [0.0, 90.0] {
            let barGeo = SCNCapsule(capRadius: 0.0054, height: 0.090)
            barGeo.materials = [brassMat]
            let bar = SCNNode(geometry: barGeo)
            bar.position = v3(0.104, 0.179, 0.0)
            bar.eulerAngles = eul(0.0, rotY, 90.0)
            root.addChildNode(bar)

            for endSign in [-1.0, 1.0] {
                let knobGeo = SCNSphere(radius: 0.0076)
                knobGeo.materials = [brassMat]
                let knob = SCNNode(geometry: knobGeo)
                if rotY == 0.0 {
                    knob.position = v3(0.104 + endSign * 0.045, 0.179, 0.0)
                } else {
                    knob.position = v3(0.104, 0.179, endSign * 0.045)
                }
                root.addChildNode(knob)
            }
        }

        // Horizontal brass supply pipe extending cleanly to inner face of right kiosk post (x = +0.56 local -> world x = 0.86)
        let supplyGeo = SCNCylinder(radius: 0.0125, height: 0.45)
        supplyGeo.materials = [brassMat]
        let supply = SCNNode(geometry: supplyGeo)
        supply.position = v3(0.335, 0.104, 0.0)
        supply.eulerAngles = eul(0.0, 0.0, 90.0)
        root.addChildNode(supply)

        // Decorative circular bronze wall escutcheon flange flush against right doorway post
        let flangeGeo = SCNCylinder(radius: 0.036, height: 0.014)
        flangeGeo.materials = [patinaMat]
        let flange = SCNNode(geometry: flangeGeo)
        flange.position = v3(0.555, 0.104, 0.0)
        flange.eulerAngles = eul(0.0, 0.0, 90.0)
        root.addChildNode(flange)

        return root
    }

    private struct WaterStreamBuilt {
        let root: SCNNode
        let core: SCNNode
        let sheenA: SCNNode
        let sheenB: SCNNode
        let splashTop: SCNNode
        let splashDeep: SCNNode
        let drops: [SCNNode]
    }

    private static func buildWaterStream() -> WaterStreamBuilt {
        // Luminous refractive glossy water stream from local y = 0.0 (world 1.22) cleanly down into open jerrycan neck (world 1.168 -> 1.05)
        let root = SCNNode()
        root.name = "WaterStream"
        root.isHidden = true

        let waterMat = makePBRMat(color: rgb(0.76, 0.94, 1.0), roughness: 0.04, metalness: 0.10)
        waterMat.emission.contents = rgb(0.82, 0.96, 1.0)
        waterMat.emission.intensity = 0.24
        waterMat.transparency = 0.80
        waterMat.writesToDepthBuffer = false

        let causticMat = makePBRMat(color: rgb(0.96, 0.99, 1.0), roughness: 0.02, metalness: 0.08)
        causticMat.emission.contents = rgb(0.94, 0.99, 1.0)
        causticMat.emission.intensity = 0.34
        causticMat.transparency = 0.86
        causticMat.writesToDepthBuffer = false

        let sheenMat = makePBRMat(color: rgb(0.92, 0.98, 1.0), roughness: 0.03, metalness: 0.12)
        sheenMat.emission.contents = rgb(0.90, 0.98, 1.0)
        sheenMat.emission.intensity = 0.28
        sheenMat.transparency = 0.78
        sheenMat.writesToDepthBuffer = false

        let foamMat = makePBRMat(color: rgb(0.96, 0.99, 1.0), roughness: 0.08, metalness: 0.04)
        foamMat.emission.contents = rgb(0.95, 0.99, 1.0)
        foamMat.emission.intensity = 0.30
        foamMat.transparency = 0.86
        foamMat.writesToDepthBuffer = false

        // Outer glossy refractive core column (~0.0115m radius, clearly readable in 90mm macro!) + bright inner caustic filament
        let coreRoot = SCNNode()
        let outerGeo = SCNCone(topRadius: 0.0115, bottomRadius: 0.0088, height: 0.172)
        outerGeo.materials = [waterMat]
        let outerNode = SCNNode(geometry: outerGeo)
        outerNode.position = v3(0.0, -0.086, 0.0)
        outerNode.castsShadow = false
        outerNode.renderingOrder = 20
        coreRoot.addChildNode(outerNode)

        let innerGeo = SCNCylinder(radius: 0.0056, height: 0.168)
        innerGeo.materials = [causticMat]
        let innerNode = SCNNode(geometry: innerGeo)
        innerNode.position = v3(0.0, -0.084, 0.0)
        innerNode.castsShadow = false
        innerNode.renderingOrder = 21
        coreRoot.addChildNode(innerNode)
        root.addChildNode(coreRoot)

        // Two shimmering ribbed water-ripple rings rushing downward along the exposed pour column
        let sheenGeo = SCNTorus(ringRadius: 0.0118, pipeRadius: 0.0042)
        sheenGeo.materials = [sheenMat]
        let sheenA = SCNNode(geometry: sheenGeo)
        sheenA.castsShadow = false
        sheenA.renderingOrder = 22
        root.addChildNode(sheenA)

        let sheenB = SCNNode(geometry: sheenGeo)
        sheenB.castsShadow = false
        sheenB.renderingOrder = 22
        root.addChildNode(sheenB)

        // Bright foamy splash crown right at open jerrycan neck rim (world y = 1.168 -> local y = -0.052)
        let topRingGeo = SCNTorus(ringRadius: 0.0165, pipeRadius: 0.0052)
        topRingGeo.materials = [foamMat]
        let splashTop = SCNNode(geometry: topRingGeo)
        splashTop.position = v3(0.0, -0.052, 0.0)
        splashTop.castsShadow = false
        splashTop.renderingOrder = 23
        root.addChildNode(splashTop)

        // Secondary deeper foam shimmer ring at local y = -0.166 (world y = 1.054)
        let deepRingGeo = SCNTorus(ringRadius: 0.0185, pipeRadius: 0.0040)
        deepRingGeo.materials = [foamMat]
        let splashDeep = SCNNode(geometry: deepRingGeo)
        splashDeep.position = v3(0.0, -0.166, 0.0)
        splashDeep.castsShadow = false
        splashDeep.renderingOrder = 23
        root.addChildNode(splashDeep)

        // 12 Glistening white-cyan water droplets
        let dropGeo = SCNSphere(radius: 0.0045)
        dropGeo.materials = [causticMat]
        var drops: [SCNNode] = []
        drops.reserveCapacity(12)
        for _ in 0..<12 {
            let d = SCNNode(geometry: dropGeo)
            d.castsShadow = false
            d.renderingOrder = 24
            root.addChildNode(d)
            drops.append(d)
        }

        return WaterStreamBuilt(
            root: root,
            core: coreRoot,
            sheenA: sheenA,
            sheenB: sheenB,
            splashTop: splashTop,
            splashDeep: splashDeep,
            drops: drops
        )
    }

    private struct JerrycanBuilt {
        let root: SCNNode
        let cap: SCNNode
        let redString: SCNNode
    }

    private static func buildJerrycan(textures: TextureBank) -> JerrycanBuilt {
        // Sculpted weathered 20L yellow plastic jerrycan (base at local y = 0.0)
        // Open threaded neck sits DEAD-CENTER at local (0.0, 0.218, 0.0) -> world (0.30, 1.168, 0.04),
        // leaving a crisp 5.2cm pouring gap directly underneath faucetSpoutWorldPos (0.30, 1.22, 0.04)!
        let root = SCNNode()
        root.name = "YellowJerrycan"

        let yellowMat = makeTexMat(contents: textures.jerrycanYellow, roughness: 0.48, metalness: 0.02)
        let yellowRecessMat = makePBRMat(color: rgb(0.76, 0.60, 0.14), roughness: 0.56, metalness: 0.02)
        let capBlackMat = makePBRMat(color: rgb(0.12, 0.13, 0.14), roughness: 0.44, metalness: 0.04)
        let boreMat = makePBRMat(color: rgb(0.04, 0.05, 0.06), roughness: 0.90, metalness: 0.0)
        let redCordMat = makePBRMat(color: rgb(0.58, 0.12, 0.14), roughness: 0.86, metalness: 0.0)

        // Main body shifted slightly (+0.046 in X) so open neck stays centered at local (0, y, 0) regardless of yawDeg!
        let bx = 0.046
        let bodyH = 0.194
        let bodyGeo = SCNBox(width: 0.248, height: CGFloat(bodyH), length: 0.156, chamferRadius: 0.020)
        bodyGeo.materials = [yellowMat]
        let body = SCNNode(geometry: bodyGeo)
        body.position = v3(bx, bodyH * 0.5, 0.0)
        root.addChildNode(body)

        // Molded recessed X-rib structural panels on front (+Z) and back (-Z) faces (matching Loket-3D.png!)
        for zSign in [-1.0, 1.0] {
            let recessGeo = SCNBox(width: 0.172, height: 0.128, length: 0.008, chamferRadius: 0.003)
            recessGeo.materials = [yellowRecessMat]
            let recess = SCNNode(geometry: recessGeo)
            recess.position = v3(bx, bodyH * 0.48, zSign * 0.076)
            root.addChildNode(recess)

            for diag in [-35.0, 35.0] {
                let ribGeo = SCNBox(width: 0.156, height: 0.016, length: 0.013, chamferRadius: 0.005)
                ribGeo.materials = [yellowMat]
                let rib = SCNNode(geometry: ribGeo)
                rib.position = v3(bx, bodyH * 0.48, zSign * 0.079)
                rib.eulerAngles = eul(0.0, 0.0, diag)
                root.addChildNode(rib)
            }
        }

        // Integrated raised carry handle arch on +X shoulder (crest at y = 0.264 = world 1.214, clearing faucet pipe cleanly)
        let shoulderRGeo = SCNBox(width: 0.138, height: 0.032, length: 0.138, chamferRadius: 0.014)
        shoulderRGeo.materials = [yellowMat]
        let shoulderR = SCNNode(geometry: shoulderRGeo)
        shoulderR.position = v3(bx + 0.048, 0.198, 0.0)
        root.addChildNode(shoulderR)

        for sx in [bx + 0.002, bx + 0.100] {
            let pillarGeo = SCNBox(width: 0.026, height: 0.056, length: 0.042, chamferRadius: 0.009)
            pillarGeo.materials = [yellowMat]
            let pillar = SCNNode(geometry: pillarGeo)
            pillar.position = v3(sx, 0.228, 0.0)
            root.addChildNode(pillar)
        }
        let gripBarGeo = SCNCapsule(capRadius: 0.017, height: 0.128)
        gripBarGeo.materials = [yellowMat]
        let gripBar = SCNNode(geometry: gripBarGeo)
        gripBar.position = v3(bx + 0.051, 0.250, 0.0)
        gripBar.eulerAngles = eul(0.0, 0.0, 90.0)
        root.addChildNode(gripBar)

        // Proudly raised threaded open pouring neck DEAD-CENTER at local (0.0, 0.190..0.218, 0.0) (world lip = 1.168!)
        let neckGeo = SCNCylinder(radius: 0.025, height: 0.034)
        neckGeo.materials = [yellowMat]
        let neck = SCNNode(geometry: neckGeo)
        neck.position = v3(0.0, 0.201, 0.0)
        root.addChildNode(neck)

        for ty in [0.198, 0.206, 0.214] {
            let thrGeo = SCNTorus(ringRadius: 0.0255, pipeRadius: 0.0024)
            thrGeo.materials = [yellowMat]
            let thr = SCNNode(geometry: thrGeo)
            thr.position = v3(0.0, ty, 0.0)
            root.addChildNode(thr)
        }

        // Open dark hollow mouth rim at top of neck (clearly visible under pouring water!)
        let throatGeo = SCNCylinder(radius: 0.0195, height: 0.008)
        throatGeo.materials = [boreMat]
        let throat = SCNNode(geometry: throatGeo)
        throat.position = v3(0.0, 0.216, 0.0)
        root.addChildNode(throat)

        // Removable ribbed black plastic screw cap
        let capRoot = SCNNode()
        capRoot.position = v3(0.0, 0.218, 0.0)
        let capCylGeo = SCNCylinder(radius: 0.028, height: 0.024)
        capCylGeo.materials = [capBlackMat]
        let capCyl = SCNNode(geometry: capCylGeo)
        capCyl.position = v3(0.0, 0.012, 0.0)
        capRoot.addChildNode(capCyl)

        for r in 0..<10 {
            let ang = Double(r) * (2.0 * Double.pi / 10.0)
            let ribGeo = SCNBox(width: 0.0032, height: 0.021, length: 0.0032, chamferRadius: 0.0008)
            ribGeo.materials = [capBlackMat]
            let rib = SCNNode(geometry: ribGeo)
            rib.position = v3(cos(ang) * 0.028, 0.012, sin(ang) * 0.028)
            capRoot.addChildNode(rib)
        }
        root.addChildNode(capRoot)

        // Sculpted multi-loop braided dark-red cord tied around handle with continuous unbroken front tails (E01 TRUE, E03 P37 FALSE)
        let stringRoot = SCNNode()
        for loopIdx in 0..<3 {
            let lx = bx + 0.036 + Double(loopIdx) * 0.0095
            let loopGeo = SCNTorus(ringRadius: 0.0215, pipeRadius: 0.0038)
            loopGeo.materials = [redCordMat]
            let loop = SCNNode(geometry: loopGeo)
            loop.position = v3(lx, 0.250, 0.0)
            loop.eulerAngles = eul(0.0, Double(loopIdx - 1) * 8.0, 90.0)
            stringRoot.addChildNode(loop)
        }
        // Tied knot sitting cleanly on front of handle
        let knotGeo = SCNSphere(radius: 0.0095)
        knotGeo.materials = [redCordMat]
        let knot = SCNNode(geometry: knotGeo)
        knot.position = v3(bx + 0.046, 0.238, 0.022)
        knot.scale = v3(1.15, 0.85, 0.90)
        stringRoot.addChildNode(knot)

        // Helper to build continuous unbroken 3D cord tail along control points (cleanly outside front face z > 0.085)
        let cordSphereGeo = SCNSphere(radius: 0.0038)
        cordSphereGeo.materials = [redCordMat]
        func addCordTail(points: [SCNVector3]) {
            guard points.count >= 2 else { return }
            for i in 0..<(points.count - 1) {
                let a = points[i]
                let b = points[i + 1]
                let steps = 5
                for s in 0...steps {
                    let u = Double(s) / Double(steps)
                    let p = lerpV3(a, b, u)
                    let bead = SCNNode(geometry: cordSphereGeo)
                    bead.position = p
                    stringRoot.addChildNode(bead)
                }
            }
        }

        // Two continuous braided red cord tails draping cleanly over the front shoulder & down outside the X-rib
        addCordTail(points: [
            v3(bx + 0.046, 0.238, 0.022),
            v3(bx + 0.048, 0.222, 0.056),
            v3(bx + 0.052, 0.202, 0.084),
            v3(bx + 0.056, 0.168, 0.088),
            v3(bx + 0.050, 0.132, 0.088),
            v3(bx + 0.054, 0.104, 0.087)
        ])
        addCordTail(points: [
            v3(bx + 0.044, 0.236, 0.022),
            v3(bx + 0.038, 0.218, 0.058),
            v3(bx + 0.032, 0.196, 0.085),
            v3(bx + 0.026, 0.164, 0.088),
            v3(bx + 0.030, 0.134, 0.087)
        ])

        root.addChildNode(stringRoot)

        return JerrycanBuilt(root: root, cap: capRoot, redString: stringRoot)
    }

    private static func buildSignboard(name: String, width: Double, height: Double, image: Any) -> SCNNode {
        let root = SCNNode()
        root.name = name

        let frameMat = makePBRMat(color: rgb(0.32, 0.23, 0.16), roughness: 0.86, metalness: 0.0)
        let frontMat = makeTexMat(contents: image, roughness: 0.78, metalness: 0.0)
        let backMat = makePBRMat(color: rgb(0.28, 0.21, 0.15), roughness: 0.88, metalness: 0.0)
        let nailMat = makePBRMat(color: rgb(0.24, 0.20, 0.18), roughness: 0.62, metalness: 0.70)

        let board = makeCardNode(
            width: width,
            height: height,
            thickness: 0.018,
            chamfer: 0.002,
            frontMat: frontMat,
            backMat: backMat,
            edgeMat: frameMat
        )
        root.addChildNode(board)

        // Raised weathered timber border strips
        let borderW = 0.022
        let borderD = 0.024
        for sy in [-height * 0.5, height * 0.5] {
            let hBar = SCNNode(geometry: SCNBox(width: CGFloat(width + borderW), height: CGFloat(borderW), length: CGFloat(borderD), chamferRadius: 0.002))
            hBar.geometry?.materials = [frameMat]
            hBar.position = v3(0.0, sy, 0.002)
            root.addChildNode(hBar)
        }
        for sx in [-width * 0.5, width * 0.5] {
            let vBar = SCNNode(geometry: SCNBox(width: CGFloat(borderW), height: CGFloat(height), length: CGFloat(borderD), chamferRadius: 0.002))
            vBar.geometry?.materials = [frameMat]
            vBar.position = v3(sx, 0.0, 0.002)
            root.addChildNode(vBar)
        }

        // 4 Corner iron nail heads
        for sx in [-width * 0.45, width * 0.45] {
            for sy in [-height * 0.44, height * 0.44] {
                let nail = SCNNode(geometry: SCNCylinder(radius: 0.0045, height: 0.005))
                nail.geometry?.materials = [nailMat]
                nail.position = v3(sx, sy, 0.013)
                nail.eulerAngles = eul(90.0, 0.0, 0.0)
                root.addChildNode(nail)
            }
        }
        return root
    }

    // MARK: - 4. Hero Romantic & Narrative Prop Builders

    private static func buildStopwatch(faceMat: SCNMaterial) -> (root: SCNNode, plunger: SCNNode) {
        // Classic shiny chrome pocket stopwatch (radius 0.036, thickness 0.014, metalness 0.92, roughness 0.14)
        let root = SCNNode()
        root.name = "ChromeStopwatch"

        let chromeMat = makePBRMat(color: rgb(0.90, 0.92, 0.94), roughness: 0.14, metalness: 0.92)
        let brushedBackMat = makePBRMat(color: rgb(0.78, 0.80, 0.82), roughness: 0.24, metalness: 0.88)
        let glassMat = makePBRMat(color: rgb(0.92, 0.95, 0.98), roughness: 0.28, metalness: 0.0)
        glassMat.transparency = 0.025
        glassMat.writesToDepthBuffer = false

        // Main chrome cylindrical case (face pointing +Z)
        let caseGeo = SCNCylinder(radius: 0.036, height: 0.0135)
        caseGeo.materials = [chromeMat, chromeMat, brushedBackMat]
        let caseNode = SCNNode(geometry: caseGeo)
        caseNode.eulerAngles = eul(90.0, 0.0, 0.0)
        root.addChildNode(caseNode)

        // Sculpted beveled front & rear chrome bezels
        for bz in [-0.0062, 0.0062] {
            let bezelGeo = SCNTorus(ringRadius: 0.0338, pipeRadius: 0.0032)
            bezelGeo.materials = [chromeMat]
            let bezel = SCNNode(geometry: bezelGeo)
            bezel.position = v3(0.0, 0.0, bz)
            bezel.eulerAngles = eul(90.0, 0.0, 0.0)
            root.addChildNode(bezel)
        }

        // Crisp circular watch dial using native SceneKit rounded SCNPlane (exact upright [0..1] UVs!)
        let dialPlane = SCNPlane(width: 0.063, height: 0.063)
        dialPlane.cornerRadius = 0.0315
        dialPlane.cornerSegmentCount = 24
        dialPlane.materials = [faceMat]
        let dial = SCNNode(geometry: dialPlane)
        dial.position = v3(0.0, 0.0, 0.0078)
        root.addChildNode(dial)

        // Top stem collar + animated plunger crown + hanging bow ring
        let collarGeo = SCNCylinder(radius: 0.0055, height: 0.011)
        collarGeo.materials = [chromeMat]
        let collar = SCNNode(geometry: collarGeo)
        collar.position = v3(0.0, 0.0405, 0.0)
        root.addChildNode(collar)

        let plunger = SCNNode()
        let plungerStemGeo = SCNCylinder(radius: 0.0042, height: 0.009)
        plungerStemGeo.materials = [chromeMat]
        plunger.addChildNode(SCNNode(geometry: plungerStemGeo))
        let plungerCapGeo = SCNCylinder(radius: 0.0072, height: 0.0045)
        plungerCapGeo.materials = [chromeMat]
        let plungerCap = SCNNode(geometry: plungerCapGeo)
        plungerCap.position = v3(0.0, 0.0045, 0.0)
        plunger.addChildNode(plungerCap)
        plunger.position = v3(0.0, 0.0485, 0.0)
        root.addChildNode(plunger)

        let bowGeo = SCNTorus(ringRadius: 0.0105, pipeRadius: 0.0018)
        bowGeo.materials = [chromeMat]
        let bow = SCNNode(geometry: bowGeo)
        bow.position = v3(0.0, 0.052, 0.0)
        bow.eulerAngles = eul(90.0, 0.0, 0.0)
        root.addChildNode(bow)

        // Secondary side reset pusher button at +35°
        let sidePushGeo = SCNCylinder(radius: 0.0038, height: 0.008)
        sidePushGeo.materials = [chromeMat]
        let sidePush = SCNNode(geometry: sidePushGeo)
        sidePush.position = v3(0.023, 0.032, 0.0)
        sidePush.eulerAngles = eul(0.0, 0.0, -35.0)
        root.addChildNode(sidePush)

        return (root, plunger)
    }

    private static func buildEnvelope(textures: TextureBank) -> SCNNode {
        let frontMat = makeTexMat(contents: textures.envelopeFront, roughness: 0.86, metalness: 0.0)
        let kraftBackMat = makePBRMat(color: rgb(0.76, 0.65, 0.48), roughness: 0.88, metalness: 0.0)
        let kraftEdgeMat = makePBRMat(color: rgb(0.70, 0.59, 0.42), roughness: 0.90, metalness: 0.0)

        let root = makeCardNode(
            width: 0.16,
            height: 0.11,
            thickness: 0.006,
            chamfer: 0.0012,
            frontMat: frontMat,
            backMat: kraftBackMat,
            edgeMat: kraftEdgeMat
        )
        root.name = "KraftEnvelope"

        // Subtle folded paper flap crease on back face (-Z)
        let flapGeo = SCNBox(width: 0.154, height: 0.042, length: 0.0014, chamferRadius: 0.0005)
        flapGeo.materials = [kraftEdgeMat]
        let flap = SCNNode(geometry: flapGeo)
        flap.position = v3(0.0, 0.028, -0.0034)
        root.addChildNode(flap)

        return root
    }

    private static func buildPhotoCard(
        name: String,
        width: Double,
        height: Double,
        thickness: Double,
        image: Any,
        roughness: Double
    ) -> SCNNode {
        // TexturesAndUI already paints the authentic Polaroid white frame border & corner wear into the image
        let edgeMat = makePBRMat(color: rgb(0.95, 0.94, 0.90), roughness: 0.62, metalness: 0.0)
        let backMat = makePBRMat(color: rgb(0.90, 0.88, 0.83), roughness: 0.84, metalness: 0.0)
        let photoMat = makeTexMat(contents: image, roughness: roughness, metalness: 0.0)

        let card = makeCardNode(
            width: width,
            height: height,
            thickness: thickness,
            chamfer: 0.0004,
            frontMat: photoMat,
            backMat: backMat,
            edgeMat: edgeMat
        )
        card.name = name
        return card
    }

    private static func buildInstructionCard(name: String, image: Any) -> SCNNode {
        let frontMat = makeTexMat(contents: image, roughness: 0.85, metalness: 0.0)
        let backMat = makePBRMat(color: rgb(0.91, 0.88, 0.80), roughness: 0.88, metalness: 0.0)
        let edgeMat = makePBRMat(color: rgb(0.86, 0.82, 0.74), roughness: 0.90, metalness: 0.0)

        let card = makeCardNode(
            width: 0.13,
            height: 0.085,
            thickness: 0.002,
            chamfer: 0.0004,
            frontMat: frontMat,
            backMat: backMat,
            edgeMat: edgeMat
        )
        card.name = name
        return card
    }

    private static func buildClickPen() -> SCNNode {
        // Detailed click pen (length 0.145, radius 0.0055, aligned along local Y: tip at -Y, clicker at +Y)
        let root = SCNNode()
        root.name = "ClickPen"

        let navyMat = makePBRMat(color: rgb(0.11, 0.21, 0.36), roughness: 0.34, metalness: 0.08)
        let gripMat = makePBRMat(color: rgb(0.08, 0.13, 0.22), roughness: 0.72, metalness: 0.02)
        let silverMat = makePBRMat(color: rgb(0.86, 0.88, 0.91), roughness: 0.16, metalness: 0.92)

        // Upper navy barrel
        let upperGeo = SCNCylinder(radius: 0.0055, height: 0.072)
        upperGeo.materials = [navyMat]
        let upper = SCNNode(geometry: upperGeo)
        upper.position = v3(0.0, 0.026, 0.0)
        root.addChildNode(upper)

        // Rubberized comfort grip lower barrel
        let gripGeo = SCNCylinder(radius: 0.0058, height: 0.040)
        gripGeo.materials = [gripMat]
        let grip = SCNNode(geometry: gripGeo)
        grip.position = v3(0.0, -0.031, 0.0)
        root.addChildNode(grip)

        // Silver center trim ring
        let ringGeo = SCNCylinder(radius: 0.0060, height: 0.004)
        ringGeo.materials = [silverMat]
        let ring = SCNNode(geometry: ringGeo)
        ring.position = v3(0.0, -0.010, 0.0)
        root.addChildNode(ring)

        // Tapered silver metallic nose cone + fine ballpoint nib tip
        let coneGeo = SCNCone(topRadius: 0.0054, bottomRadius: 0.0014, height: 0.020)
        coneGeo.materials = [silverMat]
        let cone = SCNNode(geometry: coneGeo)
        cone.position = v3(0.0, -0.061, 0.0)
        root.addChildNode(cone)

        let nibGeo = SCNSphere(radius: 0.0012)
        nibGeo.materials = [silverMat]
        let nib = SCNNode(geometry: nibGeo)
        nib.position = v3(0.0, -0.072, 0.0)
        root.addChildNode(nib)

        // Top silver click collar + retractable plunger button
        let collarGeo = SCNCylinder(radius: 0.0052, height: 0.006)
        collarGeo.materials = [silverMat]
        let collar = SCNNode(geometry: collarGeo)
        collar.position = v3(0.0, 0.064, 0.0)
        root.addChildNode(collar)

        let clickGeo = SCNCapsule(capRadius: 0.0036, height: 0.011)
        clickGeo.materials = [silverMat]
        let click = SCNNode(geometry: clickGeo)
        click.position = v3(0.0, 0.069, 0.0)
        root.addChildNode(click)

        // Metallic pocket clip along +Z side
        let clipTopGeo = SCNBox(width: 0.0036, height: 0.003, length: 0.007, chamferRadius: 0.0006)
        clipTopGeo.materials = [silverMat]
        let clipTop = SCNNode(geometry: clipTopGeo)
        clipTop.position = v3(0.0, 0.059, 0.0065)
        root.addChildNode(clipTop)

        let clipArmGeo = SCNBox(width: 0.0034, height: 0.046, length: 0.0018, chamferRadius: 0.0006)
        clipArmGeo.materials = [silverMat]
        let clipArm = SCNNode(geometry: clipArmGeo)
        clipArm.position = v3(0.0, 0.036, 0.0092)
        root.addChildNode(clipArm)

        return root
    }

    private static func buildSmartphone(screenMat: SCNMaterial) -> SCNNode {
        // Slim graphite-black smartphone (0.075 x 0.155 x 0.009)
        let root = SCNNode()
        root.name = "Smartphone"

        let frameMat = makePBRMat(color: rgb(0.13, 0.14, 0.16), roughness: 0.28, metalness: 0.80)
        let rearGlassMat = makePBRMat(color: rgb(0.10, 0.11, 0.13), roughness: 0.22, metalness: 0.25)
        let bezelBlackMat = makePBRMat(color: rgb(0.04, 0.04, 0.05), roughness: 0.12, metalness: 0.05)
        let lensMat = makePBRMat(color: rgb(0.03, 0.05, 0.08), roughness: 0.05, metalness: 0.45)

        let bodyGeo = SCNBox(width: 0.075, height: 0.155, length: 0.0085, chamferRadius: 0.0038)
        bodyGeo.materials = [bezelBlackMat, frameMat, rearGlassMat, frameMat, frameMat, frameMat]
        let body = SCNNode(geometry: bodyGeo)
        root.addChildNode(body)

        // Emissive screen plane on front (+Z)
        let screenGeo = SCNPlane(width: 0.068, height: 0.144)
        screenGeo.materials = [screenMat]
        let screen = SCNNode(geometry: screenGeo)
        screen.position = v3(0.0, 0.0, 0.0045)
        root.addChildNode(screen)

        // Rear camera bump island + 2 lenses on back (-Z)
        let bumpGeo = SCNBox(width: 0.026, height: 0.030, length: 0.0028, chamferRadius: 0.005)
        bumpGeo.materials = [frameMat]
        let bump = SCNNode(geometry: bumpGeo)
        bump.position = v3(0.019, 0.054, -0.0052)
        root.addChildNode(bump)

        for ly in [0.0065, -0.0065] {
            let lensGeo = SCNCylinder(radius: 0.0052, height: 0.0022)
            lensGeo.materials = [lensMat]
            let lens = SCNNode(geometry: lensGeo)
            lens.position = v3(-0.004, ly, -0.0014)
            lens.eulerAngles = eul(90.0, 0.0, 0.0)
            bump.addChildNode(lens)
        }

        // Side power button
        let btnGeo = SCNBox(width: 0.002, height: 0.018, length: 0.003, chamferRadius: 0.0006)
        btnGeo.materials = [frameMat]
        let btn = SCNNode(geometry: btnGeo)
        btn.position = v3(0.038, 0.022, 0.0)
        root.addChildNode(btn)

        return root
    }

    private static func buildReceiptStack(textures: TextureBank) -> SCNNode {
        // Fanned stack of 11 distinct slightly angled overlapping aged paper receipts
        let root = SCNNode()
        root.name = "ReceiptStack11"

        let frontMat = makeTexMat(contents: textures.receiptOld, roughness: 0.88, metalness: 0.0)
        let backMat = makePBRMat(color: rgb(0.86, 0.82, 0.72), roughness: 0.90, metalness: 0.0)
        let edgeMat = makePBRMat(color: rgb(0.80, 0.75, 0.65), roughness: 0.92, metalness: 0.0)

        let sheetGeo = SCNBox(width: 0.068, height: 0.11, length: 0.0012, chamferRadius: 0.0002)
        sheetGeo.materials = [frontMat, edgeMat, backMat, edgeMat, edgeMat, edgeMat]

        // 11 visible fanned aged receipts
        for i in 0..<11 {
            let t = Double(i) / 10.0 // 0 = bottom (oldest) -> 1 = top
            let sheet = SCNNode(geometry: sheetGeo)
            let fanAngleDeg = lerp(-9.5, 10.5, t) + sin(Double(i) * 1.9) * 2.4
            let dx = lerp(-0.006, 0.007, t) + cos(Double(i) * 2.3) * 0.0025
            let dy = sin(Double(i) * 1.4) * 0.0032
            let dz = (Double(i) - 5.0) * 0.0018
            sheet.position = v3(dx, dy, dz)
            sheet.eulerAngles = eul(0.0, 0.0, fanAngleDeg)
            root.addChildNode(sheet)
        }
        return root
    }

    private static func buildFreshReceipt(frontMat: SCNMaterial) -> SCNNode {
        let backMat = makePBRMat(color: rgb(0.96, 0.96, 0.94), roughness: 0.84, metalness: 0.0)
        let edgeMat = makePBRMat(color: rgb(0.93, 0.93, 0.91), roughness: 0.86, metalness: 0.0)
        let node = makeCardNode(
            width: 0.068,
            height: 0.11,
            thickness: 0.0015,
            chamfer: 0.0002,
            frontMat: frontMat,
            backMat: backMat,
            edgeMat: edgeMat
        )
        node.name = "FreshReceipt"
        return node
    }

    private struct BananaLeafMealBuilt {
        let root: SCNNode
        let leftEgg: SCNNode
        let rightEgg: SCNNode
    }

    private static func buildBananaLeafMeal(textures: TextureBank) -> BananaLeafMealBuilt {
        let root = SCNNode()
        root.name = "BananaLeafMeal"

        // Curved vibrant green banana leaf
        let leafMat = makeTexMat(contents: textures.bananaLeaf, roughness: 0.40, metalness: 0.0, doubleSided: true)
        let leafGeo = makeBananaLeafGeometry(width: 0.26, depth: 0.18)
        leafGeo.materials = [leafMat]
        let leaf = SCNNode(geometry: leafGeo)
        root.addChildNode(leaf)

        // Sculpted mound of textured white steamed rice
        let riceMat = makePBRMat(color: rgb(0.96, 0.95, 0.91), roughness: 0.62, metalness: 0.0)
        let riceMainGeo = SCNSphere(radius: 0.072)
        riceMainGeo.materials = [riceMat]
        let riceMain = SCNNode(geometry: riceMainGeo)
        riceMain.position = v3(0.0, 0.022, 0.0)
        riceMain.scale = v3(1.12, 0.44, 0.92)
        root.addChildNode(riceMain)

        // Overlapping organic rice lobes + micro rice-grain bumps for tactile Pixar close-up texture
        let riceLobeGeo = SCNSphere(radius: 0.036)
        riceLobeGeo.materials = [riceMat]
        for (lx, ly, lz) in [(-0.036, 0.020, 0.012), (0.038, 0.019, -0.010), (0.006, 0.024, 0.028), (-0.012, 0.023, -0.026)] {
            let lobe = SCNNode(geometry: riceLobeGeo)
            lobe.position = v3(lx, ly, lz)
            lobe.scale = v3(1.15, 0.55, 1.0)
            root.addChildNode(lobe)
        }

        let grainGeo = SCNCapsule(capRadius: 0.0022, height: 0.0075)
        grainGeo.materials = [riceMat]
        for i in 0..<38 {
            let fi = Double(i)
            let ang = fi * 2.39996
            let r = 0.014 + sqrt(fi / 38.0) * 0.056
            let gx = cos(ang) * r * 1.1
            let gz = sin(ang) * r * 0.88
            let gy = 0.022 + 0.028 * max(0.0, 1.0 - (r / 0.072) * (r / 0.072))
            let g = SCNNode(geometry: grainGeo)
            g.position = v3(gx, gy, gz)
            g.eulerAngles = eul(68.0 + sin(fi) * 18.0, fi * 53.0, cos(fi) * 25.0)
            root.addChildNode(g)
        }

        // ONE salted egg cut cleanly into TWO separate half-egg nodes (smooth off-white albumen + rich glossy amber-orange yolk!)
        let eggWhiteMat = makePBRMat(color: rgb(0.95, 0.93, 0.88), roughness: 0.30, metalness: 0.0)
        let yolkMat = makePBRMat(color: rgb(0.88, 0.44, 0.08), roughness: 0.20, metalness: 0.04)

        func makeHalfEgg(sideSign: Double, name: String) -> SCNNode {
            let half = SCNNode()
            half.name = name

            let whiteGeo = makeHalfEggGeometry(rx: 0.024, ry: 0.0195, rz: 0.0195, sideSign: sideSign)
            whiteGeo.materials = [eggWhiteMat]
            let whiteNode = SCNNode(geometry: whiteGeo)
            half.addChildNode(whiteNode)

            // Rich glossy amber-orange salted egg yolk half-dome nested right on the flat cut plane
            let yolkGeo = SCNSphere(radius: 0.0108)
            yolkGeo.materials = [yolkMat]
            let yolkNode = SCNNode(geometry: yolkGeo)
            yolkNode.position = v3(sideSign * 0.0018, -0.001, 0.0)
            yolkNode.scale = v3(0.42, 1.0, 1.0)
            half.addChildNode(yolkNode)

            return half
        }

        let leftEgg = makeHalfEgg(sideSign: -1.0, name: "SaltedEggLeftHalf")
        let rightEgg = makeHalfEgg(sideSign: 1.0, name: "SaltedEggRightHalf")
        root.addChildNode(leftEgg)
        root.addChildNode(rightEgg)

        return BananaLeafMealBuilt(root: root, leftEgg: leftEgg, rightEgg: rightEgg)
    }

    private static func buildBlueTicket(name: String, textures: TextureBank) -> SCNNode {
        let frontMat = makeTexMat(contents: textures.blueTicket, roughness: 0.84, metalness: 0.0)
        let backMat = makePBRMat(color: rgb(0.62, 0.76, 0.87), roughness: 0.86, metalness: 0.0)
        let edgeMat = makePBRMat(color: rgb(0.55, 0.70, 0.82), roughness: 0.88, metalness: 0.0)
        let punchMat = makePBRMat(color: rgb(0.10, 0.14, 0.18), roughness: 0.92, metalness: 0.0)

        let root = makeCardNode(
            width: 0.09,
            height: 0.048,
            thickness: 0.0015,
            chamfer: 0.0002,
            frontMat: frontMat,
            backMat: backMat,
            edgeMat: edgeMat
        )
        root.name = name

        // Crisp conductor-punched hole detail on right end of ticket
        let punchGeo = SCNCylinder(radius: 0.0036, height: 0.0018)
        punchGeo.materials = [punchMat]
        let punch = SCNNode(geometry: punchGeo)
        punch.position = v3(0.032, 0.0, 0.0)
        punch.eulerAngles = eul(90.0, 0.0, 0.0)
        root.addChildNode(punch)

        return root
    }

    private static func buildJobLetter(textures: TextureBank) -> SCNNode {
        let frontMat = makeTexMat(contents: textures.jobLetter, roughness: 0.86, metalness: 0.0)
        let backMat = makePBRMat(color: rgb(0.95, 0.94, 0.90), roughness: 0.88, metalness: 0.0)
        let edgeMat = makePBRMat(color: rgb(0.90, 0.89, 0.85), roughness: 0.90, metalness: 0.0)

        let node = makeCardNode(
            width: 0.19,
            height: 0.26,
            thickness: 0.003,
            chamfer: 0.0005,
            frontMat: frontMat,
            backMat: backMat,
            edgeMat: edgeMat
        )
        node.name = "JobLetter"
        return node
    }

    private static func buildMechanicFolder(textures: TextureBank) -> SCNNode {
        let root = SCNNode()
        root.name = "MechanicFolder"

        let frontMat = makeTexMat(contents: textures.mechanicFolder, roughness: 0.86, metalness: 0.0)
        let kraftMat = makePBRMat(color: rgb(0.72, 0.59, 0.40), roughness: 0.88, metalness: 0.0)
        let pageMat = makePBRMat(color: rgb(0.95, 0.93, 0.88), roughness: 0.86, metalness: 0.0)

        let body = makeCardNode(
            width: 0.22,
            height: 0.29,
            thickness: 0.008,
            chamfer: 0.0012,
            frontMat: frontMat,
            backMat: kraftMat,
            edgeMat: kraftMat
        )
        root.addChildNode(body)

        // Protruding top-right folder file tab
        let tabGeo = SCNBox(width: 0.075, height: 0.016, length: 0.004, chamferRadius: 0.0015)
        tabGeo.materials = [kraftMat]
        let tab = SCNNode(geometry: tabGeo)
        tab.position = v3(0.055, 0.151, -0.0018)
        root.addChildNode(tab)

        // Peeking white training papers along right open edge
        let papersGeo = SCNBox(width: 0.006, height: 0.274, length: 0.0046, chamferRadius: 0.0004)
        papersGeo.materials = [pageMat]
        let papers = SCNNode(geometry: papersGeo)
        papers.position = v3(0.109, 0.0, 0.0)
        root.addChildNode(papers)

        return root
    }

    private static func buildTravelBag() -> SCNNode {
        // Worn olive-brown canvas shoulder bag (0.34 x 0.26 x 0.16, base at local y = 0.0)
        let root = SCNNode()
        root.name = "TravelBag"

        let canvasMat = makePBRMat(color: rgb(0.34, 0.33, 0.24), roughness: 0.88, metalness: 0.0)
        let canvasDarkMat = makePBRMat(color: rgb(0.26, 0.25, 0.19), roughness: 0.90, metalness: 0.0)
        let leatherMat = makePBRMat(color: rgb(0.42, 0.26, 0.16), roughness: 0.56, metalness: 0.04)
        let brassMat = makePBRMat(color: rgb(0.68, 0.52, 0.26), roughness: 0.34, metalness: 0.82)

        // Main rounded canvas satchel body
        let bodyGeo = SCNBox(width: 0.34, height: 0.26, length: 0.16, chamferRadius: 0.032)
        bodyGeo.materials = [canvasMat]
        let body = SCNNode(geometry: bodyGeo)
        body.position = v3(0.0, 0.13, 0.0)
        root.addChildNode(body)

        // Reinforced dark canvas bottom scuff base
        let bottomGeo = SCNBox(width: 0.335, height: 0.036, length: 0.158, chamferRadius: 0.015)
        bottomGeo.materials = [canvasDarkMat]
        let bottom = SCNNode(geometry: bottomGeo)
        bottom.position = v3(0.0, 0.020, 0.0)
        root.addChildNode(bottom)

        // Overhanging worn leather top flap
        let flapTopGeo = SCNBox(width: 0.346, height: 0.026, length: 0.166, chamferRadius: 0.012)
        flapTopGeo.materials = [leatherMat]
        let flapTop = SCNNode(geometry: flapTopGeo)
        flapTop.position = v3(0.0, 0.254, 0.004)
        root.addChildNode(flapTop)

        let flapFrontGeo = SCNBox(width: 0.338, height: 0.145, length: 0.022, chamferRadius: 0.010)
        flapFrontGeo.materials = [leatherMat]
        let flapFront = SCNNode(geometry: flapFrontGeo)
        flapFront.position = v3(0.0, 0.186, 0.078)
        flapFront.eulerAngles = eul(-4.0, 0.0, 0.0)
        root.addChildNode(flapFront)

        // 2 Vertical leather buckle straps + antique brass buckles on front
        for sx in [-0.095, 0.095] {
            let strapGeo = SCNBox(width: 0.024, height: 0.185, length: 0.010, chamferRadius: 0.002)
            strapGeo.materials = [leatherMat]
            let strap = SCNNode(geometry: strapGeo)
            strap.position = v3(sx, 0.158, 0.088)
            root.addChildNode(strap)

            let buckleGeo = SCNBox(width: 0.030, height: 0.024, length: 0.012, chamferRadius: 0.003)
            buckleGeo.materials = [brassMat]
            let buckle = SCNNode(geometry: buckleGeo)
            buckle.position = v3(sx, 0.112, 0.091)
            root.addChildNode(buckle)
        }

        // Side brass D-rings + arched shoulder strap
        for sx in [-0.172, 0.172] {
            let ringGeo = SCNTorus(ringRadius: 0.016, pipeRadius: 0.0035)
            ringGeo.materials = [brassMat]
            let ring = SCNNode(geometry: ringGeo)
            ring.position = v3(sx, 0.22, 0.0)
            ring.eulerAngles = eul(0.0, 0.0, 90.0)
            root.addChildNode(ring)
        }

        // Draped canvas shoulder strap curving gracefully over the side & front
        for s in 0..<9 {
            let u = Double(s) / 8.0 // 0..1 left to right
            let ang = (u - 0.5) * Double.pi
            let px = sin(ang) * 0.182
            let py = 0.22 + cos(ang) * 0.085
            let pz = -0.02 - cos(ang) * 0.055
            let segGeo = SCNBox(width: 0.056, height: 0.009, length: 0.034, chamferRadius: 0.003)
            segGeo.materials = [canvasDarkMat]
            let seg = SCNNode(geometry: segGeo)
            seg.position = v3(px, py, pz)
            seg.eulerAngles = eul(-20.0, 0.0, -ang * 57.3 * 0.72)
            root.addChildNode(seg)
        }

        return root
    }

    private static func buildLooseThread() -> SCNNode {
        // Fine curved burnt-orange cotton thread strand (length ~0.04m) for E01 Scene 01
        let root = SCNNode()
        root.name = "LooseOrangeThread"

        let threadMat = makePBRMat(color: rgb(0.80, 0.37, 0.16), roughness: 0.90, metalness: 0.0)
        let segs = 6
        for i in 0..<segs {
            let t = Double(i) / Double(segs - 1) // 0..1
            let x = (t - 0.5) * 0.038
            let y = sin(t * Double.pi * 1.65) * 0.0045
            let z = cos(t * Double.pi * 1.2) * 0.0022
            let slopeDeg = cos(t * Double.pi * 1.65) * 28.0
            let segGeo = SCNCapsule(capRadius: 0.00085, height: 0.0095)
            segGeo.materials = [threadMat]
            let seg = SCNNode(geometry: segGeo)
            seg.position = v3(x, y, z)
            seg.eulerAngles = eul(0.0, 0.0, 90.0 - slopeDeg)
            root.addChildNode(seg)
        }
        return root
    }
}
