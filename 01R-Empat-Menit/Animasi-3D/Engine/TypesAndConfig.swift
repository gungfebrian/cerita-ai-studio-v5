import Foundation
import SceneKit
import CoreGraphics
import AppKit
import Darwin

// MARK: - Math & Interpolation Helpers

@inline(__always)
func clamp01(_ x: Double) -> Double {
    return max(0.0, min(1.0, x))
}

@inline(__always)
func clamp(_ x: Double, _ lo: Double, _ hi: Double) -> Double {
    return max(lo, min(hi, x))
}

@inline(__always)
func lerp(_ a: Double, _ b: Double, _ t: Double) -> Double {
    return a + (b - a) * t
}

@inline(__always)
func smoothstep(_ edge0: Double, _ edge1: Double, _ x: Double) -> Double {
    if edge1 == edge0 { return x < edge0 ? 0.0 : 1.0 }
    let t = clamp01((x - edge0) / (edge1 - edge0))
    return t * t * (3.0 - 2.0 * t)
}

@inline(__always)
func smootherstep(_ edge0: Double, _ edge1: Double, _ x: Double) -> Double {
    if edge1 == edge0 { return x < edge0 ? 0.0 : 1.0 }
    let t = clamp01((x - edge0) / (edge1 - edge0))
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)
}

@inline(__always)
func deg2rad(_ d: Double) -> CGFloat {
    return CGFloat(d * Double.pi / 180.0)
}

@inline(__always)
func v3(_ x: Double, _ y: Double, _ z: Double) -> SCNVector3 {
    return SCNVector3(CGFloat(x), CGFloat(y), CGFloat(z))
}

@inline(__always)
func lerpV3(_ a: SCNVector3, _ b: SCNVector3, _ t: Double) -> SCNVector3 {
    let f = CGFloat(t)
    return SCNVector3(
        a.x + (b.x - a.x) * f,
        a.y + (b.y - a.y) * f,
        a.z + (b.z - a.z) * f
    )
}

@inline(__always)
func addV3(_ a: SCNVector3, _ b: SCNVector3) -> SCNVector3 {
    return SCNVector3(a.x + b.x, a.y + b.y, a.z + b.z)
}

@inline(__always)
func subV3(_ a: SCNVector3, _ b: SCNVector3) -> SCNVector3 {
    return SCNVector3(a.x - b.x, a.y - b.y, a.z - b.z)
}

@inline(__always)
func distV3(_ a: SCNVector3, _ b: SCNVector3) -> Double {
    let dx = Double(a.x - b.x)
    let dy = Double(a.y - b.y)
    let dz = Double(a.z - b.z)
    return sqrt(dx * dx + dy * dy + dz * dz)
}

// MARK: - Scene Lighting & Mood

enum TimeOfDay: Equatable {
    case morning         // E01 & E02: crisp coastal morning sun back-right, white salt bounce
    case noonFlashback   // E03 12 weeks ago: bright neutral high midday sun, clean natural clarity
    case sunset          // E03 16:48 kiosk: warm low golden-amber late afternoon sun
    case busSunset       // E03 17:00 inside vintage teal bus: rich golden sunset shaft through right window
}

// MARK: - Camera Specification

struct CameraSpec {
    var position: SCNVector3
    var target: SCNVector3
    var focalLengthMM: Double = 50.0
    var focusDistance: Double = 2.0
    var fStop: Double = 2.4
    var rollDeg: Double = 0.0
    var exposureOffset: Double = 0.0
    var vignette: Double = 0.28
    var bloom: Double = 0.22
    var saturation: Double = 1.06
    var contrast: Double = 0.08
}

func applyCamera(_ camNode: SCNNode, spec: CameraSpec) {
    guard let cam = camNode.camera else { return }
    camNode.position = spec.position
    camNode.look(at: spec.target, up: v3(0, 1, 0), localFront: v3(0, 0, -1))
    if abs(spec.rollDeg) > 0.001 {
        camNode.localRotate(by: SCNQuaternion(0, 0, sin(deg2rad(spec.rollDeg) * 0.5), cos(deg2rad(spec.rollDeg) * 0.5)))
    }
    cam.sensorHeight = 24.0
    cam.focalLength = CGFloat(spec.focalLengthMM)
    cam.zNear = 0.04
    cam.zFar = 160.0
    cam.wantsHDR = true
    cam.wantsExposureAdaptation = false
    cam.exposureOffset = CGFloat(spec.exposureOffset)
    cam.minimumExposure = -2.0
    cam.maximumExposure = 2.0
    cam.wantsDepthOfField = true
    cam.focusDistance = CGFloat(max(0.08, spec.focusDistance))
    cam.fStop = CGFloat(max(1.2, spec.fStop))
    cam.apertureBladeCount = 7
    cam.bloomIntensity = CGFloat(spec.bloom)
    cam.bloomThreshold = 0.92
    cam.bloomBlurRadius = 10.0
    cam.vignettingIntensity = CGFloat(spec.vignette)
    cam.vignettingPower = 1.35
    cam.saturation = CGFloat(spec.saturation)
    cam.contrast = CGFloat(spec.contrast)
}

// MARK: - Subtitles (SRT)

struct SubtitleCue {
    let index: Int
    let start: Double
    let end: Double
    let text: String
}

func parseSRTTimestamp(_ s: String) -> Double {
    let cleaned = s.trimmingCharacters(in: .whitespacesAndNewlines).replacingOccurrences(of: ",", with: ".")
    let parts = cleaned.split(separator: ":")
    guard parts.count == 3,
          let h = Double(parts[0]),
          let m = Double(parts[1]),
          let sec = Double(parts[2]) else { return 0.0 }
    return h * 3600.0 + m * 60.0 + sec
}

func parseSRT(path: String) -> [SubtitleCue] {
    guard let raw = try? String(contentsOfFile: path, encoding: .utf8) else { return [] }
    let blocks = raw.replacingOccurrences(of: "\r\n", with: "\n").components(separatedBy: "\n\n")
    var out: [SubtitleCue] = []
    for block in blocks {
        let lines = block.split(separator: "\n", omittingEmptySubsequences: true).map { String($0) }
        guard lines.count >= 3 else { continue }
        let idx = Int(lines[0].trimmingCharacters(in: .whitespaces)) ?? (out.count + 1)
        let arrow = lines[1].components(separatedBy: "-->")
        guard arrow.count == 2 else { continue }
        let st = parseSRTTimestamp(arrow[0])
        let en = parseSRTTimestamp(arrow[1])
        let text = lines[2...].joined(separator: "\n")
        out.append(SubtitleCue(index: idx, start: st, end: en, text: text))
    }
    return out
}

func activeSubtitle(cues: [SubtitleCue], at t: Double) -> SubtitleCue? {
    for c in cues {
        if t >= c.start && t <= c.end { return c }
    }
    return nil
}

// MARK: - Audio-Driven 24fps Lip-Sync Track (Loaded ONCE at Startup)

struct LipSyncSample {
    var sariLive: Double = 0.0
    var bimaLive: Double = 0.0
    var phoneAudio: Double = 0.0
}

struct LipSyncTrack {
    let samples: [LipSyncSample]

    static func load(csvPath: String) -> LipSyncTrack? {
        guard let raw = try? String(contentsOfFile: csvPath, encoding: .utf8) else {
            return nil
        }
        var rows: [LipSyncSample] = []
        rows.reserveCapacity(1700)
        let lines = raw.replacingOccurrences(of: "\r\n", with: "\n")
            .split(separator: "\n", omittingEmptySubsequences: true)
        for line in lines {
            let trimmed = line.trimmingCharacters(in: .whitespaces)
            if trimmed.isEmpty { continue }
            let parts = trimmed.split(separator: ",")
            guard parts.count >= 4 else { continue }
            // Automatically skips CSV header ("frame,sari_live,bima_live,phone_audio")
            guard let frameIdx = Int(parts[0].trimmingCharacters(in: .whitespaces)),
                  let sariVal = Double(parts[1].trimmingCharacters(in: .whitespaces)),
                  let bimaVal = Double(parts[2].trimmingCharacters(in: .whitespaces)),
                  let phoneVal = Double(parts[3].trimmingCharacters(in: .whitespaces)) else {
                continue
            }
            guard frameIdx >= 0 else { continue }
            let sample = LipSyncSample(
                sariLive: clamp01(sariVal),
                bimaLive: clamp01(bimaVal),
                phoneAudio: clamp01(phoneVal)
            )
            if frameIdx == rows.count {
                rows.append(sample)
            } else if frameIdx < rows.count {
                rows[frameIdx] = sample
            } else {
                while rows.count < frameIdx {
                    rows.append(LipSyncSample())
                }
                rows.append(sample)
            }
        }
        guard !rows.isEmpty else { return nil }
        return LipSyncTrack(samples: rows)
    }

    @inline(__always)
    func sample(atFrame frame: Int) -> LipSyncSample {
        if samples.isEmpty { return LipSyncSample() }
        if frame <= 0 { return samples[0] }
        if frame >= samples.count { return samples[samples.count - 1] }
        return samples[frame]
    }
}

// MARK: - Character Pose Contract

struct ArmPose {
    var shoulderPitch: Double = 0.0   // radians: + forward/up, - back
    var shoulderRoll: Double = 0.0    // radians: + away from body
    var shoulderYaw: Double = 0.0
    var elbowBend: Double = 0.35      // radians: + bend inward
    var forearmTwist: Double = 0.0
    var wristPitch: Double = 0.0
    var wristYaw: Double = 0.0
    var fingerCurl: Double = 0.25     // 0 = flat open palm, 1 = closed grip
    var thumbCurl: Double = 0.20
    var indexRelease: Double = 0.0    // extra per-finger open offset (for pen release)
    var middleRelease: Double = 0.0
    var ringRelease: Double = 0.0
    var pinkyRelease: Double = 0.0
}

struct CharacterPose {
    var position: SCNVector3 = v3(0, 0, 0)
    var yawDeg: Double = 0.0          // Y-axis facing in degrees (0 = +Z, +90 = +X, -90 = -X)
    var torsoPitchDeg: Double = 0.0   // lean forward/back
    var torsoRollDeg: Double = 0.0    // subtle side sway
    var headYawDeg: Double = 0.0
    var headPitchDeg: Double = 0.0
    var headRollDeg: Double = 0.0
    var lookTarget: SCNVector3? = nil // optional world-space gaze target for eyes
    var blink: Double = 0.0           // 0 = open, 1 = closed
    var smile: Double = 0.15          // -0.4 sad/tense to +1.0 warm laugh
    var mouthOpen: Double = 0.0       // 0..1 speech articulation
    var browLift: Double = 0.0        // -1 furrowed, +1 surprised/soft raised
    var browTilt: Double = 0.0        // +1 worried inner-up, -1 determined/teasing
    var breathPhase: Double = 0.0     // continuous time in seconds for gentle chest rise
    var seated: Bool = false          // adjusts lower torso / hips for bench or bus seat
    var showOrangePatch: Bool = true  // Sari only: false during 12-weeks-ago flashback
    var showGreenApron: Bool = false  // Sari only: true during 12-weeks-ago flashback
    var showPocketEnvelope: Bool = true // Bima only
    var leftArm: ArmPose = ArmPose()
    var rightArm: ArmPose = ArmPose()
    var visible: Bool = true
}

// MARK: - Runtime Paths

struct RuntimePaths {
    let projectRoot: String       // .../Cerita-AI/01R-Empat-Menit
    let studioRoot: String        // .../Cerita-AI
    let faceOBJPath: String       // .../Cerita-AI/Studio/Alat/Wajah/canonical_face_model.obj
    let visualDir: String         // .../01R-Empat-Menit/Visual

    init(projectRoot: String) {
        self.projectRoot = projectRoot
        let url = URL(fileURLWithPath: projectRoot)
        self.studioRoot = url.deletingLastPathComponent().path
        self.faceOBJPath = url.deletingLastPathComponent()
            .appendingPathComponent("Studio/Alat/Wajah/canonical_face_model.obj").path
        self.visualDir = url.appendingPathComponent("Visual").path
    }

    func srtPath(episode: Int) -> String {
        return URL(fileURLWithPath: projectRoot)
            .appendingPathComponent(String(format: "E%02d/ID.srt", episode)).path
    }

    func lipsyncCSVPath(episode: Int) -> String {
        return URL(fileURLWithPath: projectRoot)
            .appendingPathComponent(String(format: "Audio/Voice/E%02d_lipsync.csv", episode)).path
    }

    func visualFile(_ name: String) -> String {
        return URL(fileURLWithPath: visualDir).appendingPathComponent(name).path
    }
}

// MARK: - Memory Telemetry (Zero-Leak Verification)

struct MemoryTelemetry {
    static func currentRSSMiB() -> Double {
        var info = mach_task_basic_info()
        var count = mach_msg_type_number_t(MemoryLayout<mach_task_basic_info>.size / MemoryLayout<natural_t>.size)
        let kr = withUnsafeMutablePointer(to: &info) { ptr in
            ptr.withMemoryRebound(to: integer_t.self, capacity: Int(count)) { intPtr in
                task_info(mach_task_self_, task_flavor_t(MACH_TASK_BASIC_INFO), intPtr, &count)
            }
        }
        if kr == KERN_SUCCESS {
            return Double(info.resident_size) / 1_048_576.0
        }
        return -1.0
    }

    static func peakRSSMiB() -> Double {
        var ru = rusage()
        getrusage(RUSAGE_SELF, &ru)
        return Double(ru.ru_maxrss) / 1_048_576.0
    }
}

// MARK: - Episode Director Protocol

protocol EpisodeDirector {
    var episodeNumber: Int { get }
    var title: String { get }
    var duration: Double { get }
    var keyframeTimes: [(name: String, time: Double)] { get }
    func update(
        sceneTime t: Double,
        world: WorldSets,
        sari: CharacterRig,
        bima: CharacterRig,
        camera: SCNNode,
        textures: TextureBank,
        overlayBadge: inout String?
    )
}
