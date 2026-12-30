import Foundation
import SceneKit
import CoreGraphics
import AppKit
import Darwin

// MARK: - Math, Easing & Spring Physics

@inline(__always) func clamp01(_ x: Double) -> Double { max(0.0, min(1.0, x)) }
@inline(__always) func clamp(_ x: Double, _ lo: Double, _ hi: Double) -> Double { max(lo, min(hi, x)) }
@inline(__always) func lerp(_ a: Double, _ b: Double, _ t: Double) -> Double { a + (b - a) * t }

@inline(__always)
func smoothstep(_ e0: Double, _ e1: Double, _ x: Double) -> Double {
    if e1 == e0 { return x < e0 ? 0.0 : 1.0 }
    let t = clamp01((x - e0) / (e1 - e0))
    return t * t * (3.0 - 2.0 * t)
}

@inline(__always)
func easeOutBack(_ u: Double, overshoot: Double = 1.7) -> Double {
    let t = clamp01(u)
    let c3 = overshoot + 1.0
    let p = t - 1.0
    return 1.0 + c3 * p * p * p + overshoot * p * p
}

/// Elastic damped pop-in scale: 0 -> ~1.22 -> 1.0 over `dur` seconds
@inline(__always)
func springPop(age: Double, dur: Double = 0.28) -> Double {
    if age <= 0.0 { return 0.0 }
    if age >= dur * 2.2 { return 1.0 }
    let u = age / max(0.05, dur)
    if u < 1.0 {
        return easeOutBack(u, overshoot: 1.9)
    }
    let d = u - 1.0
    return 1.0 + sin(d * Double.pi * 2.2) * exp(-d * 4.5) * 0.08
}

/// Damped impact bounce impulse (e.g. jump/shock/laugh)
@inline(__always)
func bounceImpulse(age: Double, decay: Double = 7.5, freq: Double = 14.0) -> Double {
    if age < 0.0 || age > 1.2 { return 0.0 }
    return sin(age * freq) * exp(-age * decay)
}

@inline(__always) func deg2rad(_ d: Double) -> CGFloat { CGFloat(d * Double.pi / 180.0) }
@inline(__always) func v3(_ x: Double, _ y: Double, _ z: Double) -> SCNVector3 { SCNVector3(CGFloat(x), CGFloat(y), CGFloat(z)) }
@inline(__always) func lerpV3(_ a: SCNVector3, _ b: SCNVector3, _ t: Double) -> SCNVector3 {
    let f = CGFloat(t)
    return SCNVector3(a.x + (b.x - a.x) * f, a.y + (b.y - a.y) * f, a.z + (b.z - a.z) * f)
}

// MARK: - Inverted-Hull Glossy Vinyl Toon Geometry Builders (Zero-Flicker Black Ink Outlines!)

final class ToonMaterials {
    static let outlineMat: SCNMaterial = {
        let m = SCNMaterial()
        m.lightingModel = .constant
        m.diffuse.contents = NSColor(calibratedRed: 0.105, green: 0.075, blue: 0.095, alpha: 1.0) // #1B1318 espresso ink
        m.cullMode = .front
        m.writesToDepthBuffer = true
        return m
    }()

    static func vinyl(_ r: Double, _ g: Double, _ b: Double, roughness: Double = 0.34, clearCoat: Double = 0.85, metalness: Double = 0.0) -> SCNMaterial {
        let m = SCNMaterial()
        m.lightingModel = .physicallyBased
        m.diffuse.contents = NSColor(calibratedRed: CGFloat(r), green: CGFloat(g), blue: CGFloat(b), alpha: 1.0)
        m.roughness.contents = NSNumber(value: roughness)
        m.metalness.contents = NSNumber(value: metalness)
        m.clearCoat.contents = NSNumber(value: clearCoat)
        m.clearCoatRoughness.contents = NSNumber(value: 0.14)
        return m
    }

    static func texturedVinyl(_ image: CGImage, roughness: Double = 0.42, clearCoat: Double = 0.45, metalness: Double = 0.0) -> SCNMaterial {
        let m = SCNMaterial()
        m.lightingModel = .physicallyBased
        m.diffuse.contents = image
        m.roughness.contents = NSNumber(value: roughness)
        m.metalness.contents = NSNumber(value: metalness)
        m.clearCoat.contents = NSNumber(value: clearCoat)
        m.clearCoatRoughness.contents = NSNumber(value: 0.18)
        return m
    }
}

/// Builds a smooth chamfered 3D vinyl block WITH an inverted-hull crisp black ink outline shell!
func makeOutlinedBox(
    w: Double, h: Double, d: Double,
    chamfer: Double,
    material: SCNMaterial,
    outline: Double = 0.0085,
    castsShadow: Bool = true
) -> SCNNode {
    let holder = SCNNode()
    let geo = SCNBox(width: CGFloat(w), height: CGFloat(h), length: CGFloat(d), chamferRadius: CGFloat(chamfer))
    geo.chamferSegmentCount = 6
    geo.firstMaterial = material
    let main = SCNNode(geometry: geo)
    main.castsShadow = castsShadow
    holder.addChildNode(main)

    if outline > 0.0 {
        let oGeo = SCNBox(
            width: CGFloat(w + outline * 2.0),
            height: CGFloat(h + outline * 2.0),
            length: CGFloat(d + outline * 2.0),
            chamferRadius: CGFloat(chamfer + outline)
        )
        oGeo.chamferSegmentCount = 5
        oGeo.firstMaterial = ToonMaterials.outlineMat
        let oNode = SCNNode(geometry: oGeo)
        oNode.castsShadow = false
        holder.addChildNode(oNode)
    }
    return holder
}

func makeOutlinedCylinder(
    radius: Double, height: Double,
    material: SCNMaterial,
    outline: Double = 0.006,
    castsShadow: Bool = true
) -> SCNNode {
    let holder = SCNNode()
    let geo = SCNCylinder(radius: CGFloat(radius), height: CGFloat(height))
    geo.radialSegmentCount = 24
    geo.firstMaterial = material
    let main = SCNNode(geometry: geo)
    main.castsShadow = castsShadow
    holder.addChildNode(main)

    if outline > 0.0 {
        let oGeo = SCNCylinder(radius: CGFloat(radius + outline), height: CGFloat(height + outline * 1.6))
        oGeo.radialSegmentCount = 20
        oGeo.firstMaterial = ToonMaterials.outlineMat
        let oNode = SCNNode(geometry: oGeo)
        oNode.castsShadow = false
        holder.addChildNode(oNode)
    }
    return holder
}

func makeOutlinedSphere(
    radius: Double,
    material: SCNMaterial,
    outline: Double = 0.006,
    castsShadow: Bool = true
) -> SCNNode {
    let holder = SCNNode()
    let geo = SCNSphere(radius: CGFloat(radius))
    geo.segmentCount = 22
    geo.firstMaterial = material
    let main = SCNNode(geometry: geo)
    main.castsShadow = castsShadow
    holder.addChildNode(main)

    if outline > 0.0 {
        let oGeo = SCNSphere(radius: CGFloat(radius + outline))
        oGeo.segmentCount = 18
        oGeo.firstMaterial = ToonMaterials.outlineMat
        let oNode = SCNNode(geometry: oGeo)
        oNode.castsShadow = false
        holder.addChildNode(oNode)
    }
    return holder
}

// MARK: - Audio-First Timeline & 30fps Lip-Sync Contracts

struct CaptionChunk: Decodable {
    let start: Double
    let end: Double
    let text: String
    let highlight: String
}

struct TimelineMarkers: Decodable {
    let hook_start: Double
    let hook_twist: Double
    let tease_start: Double
    let tease_bima: Double
    let stakes_start: Double
    let banter_start: Double
    let banter_bima: Double
    let wipe_start: Double
    let click1: Double
    let click2: Double
    let water_start: Double
    let wipe_end: Double
    let montage_start: Double
    let montage_end: Double
    let twist_slam: Double
    let mbak_start: Double
    let hope_start: Double
    let cold_phone_start: Double
    let memo_start: Double
    let breakup_start: Double
    let breakup_end: Double
    let punchline_start: Double
    let punchline_end: Double
    let pen_drop: Double
    let outro_start: Double
}

struct TimelineV2: Decodable {
    let fps: Int
    let total_frames: Int
    let duration_s: Double
    let markers: TimelineMarkers
    let captions: [CaptionChunk]

    static func load(path: String) -> TimelineV2 {
        let data = try! Data(contentsOf: URL(fileURLWithPath: path))
        return try! JSONDecoder().decode(TimelineV2.self, from: data)
    }

    func activeCaption(at t: Double) -> CaptionChunk? {
        for c in captions {
            if t >= c.start && t <= c.end + 0.04 { return c }
        }
        return nil
    }
}

struct LipSample30 {
    var sariLive: Double = 0.0
    var bimaLive: Double = 0.0
    var phoneAudio: Double = 0.0
}

struct LipSyncTrack30 {
    let samples: [LipSample30]

    static func load(csvPath: String) -> LipSyncTrack30 {
        guard let raw = try? String(contentsOfFile: csvPath, encoding: .utf8) else {
            return LipSyncTrack30(samples: [])
        }
        var out: [LipSample30] = []
        out.reserveCapacity(1200)
        for (idx, line) in raw.split(separator: "\n").enumerated() {
            if idx == 0 { continue }
            let p = line.split(separator: ",")
            if p.count >= 4 {
                out.append(LipSample30(
                    sariLive: Double(p[1]) ?? 0.0,
                    bimaLive: Double(p[2]) ?? 0.0,
                    phoneAudio: Double(p[3]) ?? 0.0
                ))
            }
        }
        return LipSyncTrack30(samples: out)
    }

    @inline(__always)
    func sample(atFrame f: Int) -> LipSample30 {
        guard !samples.isEmpty else { return LipSample30() }
        return samples[max(0, min(samples.count - 1, f))]
    }
}

// MARK: - Comic Overlay & Expression Enums

enum FaceExpression: Int, Hashable {
    case happyTease = 0
    case smugProud = 1
    case warmSoft = 2
    case hopeful = 3
    case confused = 4
    case deadpan = 5
    case shockedOO = 6
    case heartbroken = 7
}

enum ComicBadgeKind: Equatable {
    case exclamationRed
    case questionTrio
    case sweatDrop
    case heartsAndSparkles
    case sparklesGold
    case brokenHeart
}

struct ComicFXSprite: Equatable {
    var kind: ComicBadgeKind
    var normX: Double     // 0..1 screen X
    var normY: Double     // 0..1 screen Y (from top)
    var scale: Double
    var phase: Double     // continuous animation phase
}

struct OverlayState {
    var captionText: String? = nil
    var captionHighlight: String = ""
    var captionPopAge: Double = 1.0
    var speedLinesAlpha: Double = 0.0
    var whiteFlashAlpha: Double = 0.0
    var timerSeconds: Double? = nil
    var timerAlarmRed: Bool = false
    var timerScale: Double = 1.0
    var sprites: [ComicFXSprite] = []
    var outroAlpha: Double = 0.0
    var outroAge: Double = 0.0
}

// MARK: - Memory Telemetry

struct MemoryTelemetryV2 {
    static func currentRSSMiB() -> Double {
        var info = mach_task_basic_info()
        var cnt = mach_msg_type_number_t(MemoryLayout<mach_task_basic_info>.size / MemoryLayout<natural_t>.size)
        let kr = withUnsafeMutablePointer(to: &info) { p in
            p.withMemoryRebound(to: integer_t.self, capacity: Int(cnt)) { ip in
                task_info(mach_task_self_, task_flavor_t(MACH_TASK_BASIC_INFO), ip, &cnt)
            }
        }
        return kr == KERN_SUCCESS ? Double(info.resident_size) / 1_048_576.0 : -1.0
    }

    static func peakRSSMiB() -> Double {
        var ru = rusage()
        getrusage(RUSAGE_SELF, &ru)
        return Double(ru.ru_maxrss) / 1_048_576.0
    }
}
