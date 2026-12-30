import Foundation
import Metal
import SceneKit
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers
import Darwin

// MARK: - CLI Argument Parsing

struct CLIOptions {
    var projectRoot: String = ""
    var episode: Int = 1
    var width: Int = 720
    var fps: Int = 24
    var mode: String = "stream"      // "stream" or "keyframes"
    var outDir: String = ""
    var subtitles: Bool = true
}

func parseCLI() -> CLIOptions {
    var opts = CLIOptions()
    let args = CommandLine.arguments
    var i = 1
    while i < args.count {
        let a = args[i]
        switch a {
        case "--project-root":
            if i + 1 < args.count { opts.projectRoot = args[i + 1]; i += 1 }
        case "--episode":
            if i + 1 < args.count { opts.episode = Int(args[i + 1]) ?? 1; i += 1 }
        case "--width":
            if i + 1 < args.count { opts.width = Int(args[i + 1]) ?? 720; i += 1 }
        case "--fps":
            if i + 1 < args.count { opts.fps = Int(args[i + 1]) ?? 24; i += 1 }
        case "--mode":
            if i + 1 < args.count { opts.mode = args[i + 1]; i += 1 }
        case "--out-dir":
            if i + 1 < args.count { opts.outDir = args[i + 1]; i += 1 }
        case "--no-subtitles":
            opts.subtitles = false
        default:
            break
        }
        i += 1
    }
    if opts.projectRoot.isEmpty {
        fputs("ERROR: --project-root is required\n", stderr)
        exit(2)
    }
    opts.width = max(180, min(1080, (opts.width / 18) * 18))
    opts.fps = max(12, min(60, opts.fps))
    return opts
}

func saveBGRAPNG(buffer: UnsafePointer<UInt8>, width: Int, height: Int, toPath path: String) -> Bool {
    let colorSpace = CGColorSpaceCreateDeviceRGB()
    let bitmapInfo = CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue
    guard let ctx = CGContext(
        data: UnsafeMutableRawPointer(mutating: buffer),
        width: width,
        height: height,
        bitsPerComponent: 8,
        bytesPerRow: width * 4,
        space: colorSpace,
        bitmapInfo: bitmapInfo
    ), let cgImg = ctx.makeImage() else {
        return false
    }
    let url = URL(fileURLWithPath: path) as CFURL
    guard let dest = CGImageDestinationCreateWithURL(url, UTType.png.identifier as CFString, 1, nil) else {
        return false
    }
    CGImageDestinationAddImage(dest, cgImg, nil)
    return CGImageDestinationFinalize(dest)
}

func makeDirector(episode: Int) -> EpisodeDirector {
    switch episode {
    case 1: return Episode01Director()
    case 2: return Episode02Director()
    case 3: return Episode03Director()
    default:
        fputs("ERROR: invalid episode \(episode)\n", stderr)
        exit(2)
    }
}

// MARK: - Main Zero-Leak Metal Rendering Engine

func runEngine() {
    let opts = parseCLI()
    let W = opts.width
    let H = W * 16 / 9
    let paths = RuntimePaths(projectRoot: opts.projectRoot)
    let director = makeDirector(episode: opts.episode)
    let srtCues = opts.subtitles ? parseSRT(path: paths.srtPath(episode: opts.episode)) : []
    let lipSync = LipSyncTrack.load(csvPath: paths.lipsyncCSVPath(episode: opts.episode))
    if let ls = lipSync {
        fputs("LIPSYNC_LOADED ep=\(opts.episode) frames=\(ls.samples.count)\n", stderr)
    }

    guard let device = MTLCreateSystemDefaultDevice(),
          let commandQueue = device.makeCommandQueue() else {
        fputs("ERROR: Metal GPU device unavailable\n", stderr)
        exit(3)
    }

    // 1. Static ONE-TIME texture, character, and world initialization
    let textures = TextureBank(paths: paths)
    let scene = SCNScene()
    let world = WorldSets(textures: textures)
    world.bind(scene: scene)
    scene.rootNode.addChildNode(world.rootNode)

    let sari = CharacterRig(identity: .sari, textures: textures, faceOBJPath: paths.faceOBJPath)
    let bima = CharacterRig(identity: .bima, textures: textures, faceOBJPath: paths.faceOBJPath)
    scene.rootNode.addChildNode(sari.rootNode)
    scene.rootNode.addChildNode(bima.rootNode)

    let cameraNode = SCNNode()
    cameraNode.camera = SCNCamera()
    scene.rootNode.addChildNode(cameraNode)

    let renderer = SCNRenderer(device: device, options: nil)
    renderer.scene = scene
    renderer.pointOfView = cameraNode
    renderer.autoenablesDefaultLighting = false
    renderer.isJitteringEnabled = false

    // 2. Static ONE-TIME GPU render targets + CPU pixel buffer (ZERO per-frame reallocation!)
    let colorDesc = MTLTextureDescriptor.texture2DDescriptor(
        pixelFormat: .bgra8Unorm,
        width: W,
        height: H,
        mipmapped: false
    )
    colorDesc.usage = [.renderTarget, .shaderRead]
    colorDesc.storageMode = .shared
    guard let colorTex = device.makeTexture(descriptor: colorDesc) else {
        fputs("ERROR: failed to allocate color texture\n", stderr)
        exit(4)
    }

    let depthDesc = MTLTextureDescriptor.texture2DDescriptor(
        pixelFormat: .depth32Float,
        width: W,
        height: H,
        mipmapped: false
    )
    depthDesc.usage = [.renderTarget]
    depthDesc.storageMode = .private
    guard let depthTex = device.makeTexture(descriptor: depthDesc) else {
        fputs("ERROR: failed to allocate depth texture\n", stderr)
        exit(4)
    }

    var bgraBuffer = [UInt8](repeating: 0, count: W * H * 4)
    let bytesPerRow = W * 4
    let region = MTLRegionMake2D(0, 0, W, H)
    let viewport = CGRect(x: 0, y: 0, width: W, height: H)

    func renderOneFrame(atTime t: Double) {
        autoreleasepool {
            var badge: String? = nil
            SCNTransaction.begin()
            SCNTransaction.animationDuration = 0.0
            SCNTransaction.disableActions = true
            if let ls = lipSync {
                let idx = Int((t * Double(opts.fps)).rounded())
                let sample = ls.sample(atFrame: idx)
                sari.audioMouthOverride = sample.sariLive
                bima.audioMouthOverride = sample.bimaLive
                world.audioPhoneEnergy = sample.phoneAudio
            } else {
                sari.audioMouthOverride = nil
                bima.audioMouthOverride = nil
                world.audioPhoneEnergy = nil
            }
            director.update(
                sceneTime: t,
                world: world,
                sari: sari,
                bima: bima,
                camera: cameraNode,
                textures: textures,
                overlayBadge: &badge
            )
            SCNTransaction.commit()
            SCNTransaction.flush()

            renderer.update(atTime: t)

            let rpd = MTLRenderPassDescriptor()
            rpd.colorAttachments[0].texture = colorTex
            rpd.colorAttachments[0].loadAction = .clear
            rpd.colorAttachments[0].storeAction = .store
            rpd.colorAttachments[0].clearColor = MTLClearColor(red: 0.08, green: 0.14, blue: 0.16, alpha: 1.0)
            rpd.depthAttachment.texture = depthTex
            rpd.depthAttachment.loadAction = .clear
            rpd.depthAttachment.storeAction = .dontCare
            rpd.depthAttachment.clearDepth = 1.0

            guard let cmdBuf = commandQueue.makeCommandBuffer() else { return }
            renderer.render(withViewport: viewport, commandBuffer: cmdBuf, passDescriptor: rpd)
            cmdBuf.commit()
            cmdBuf.waitUntilCompleted()

            bgraBuffer.withUnsafeMutableBytes { rawPtr in
                if let base = rawPtr.baseAddress {
                    colorTex.getBytes(base, bytesPerRow: bytesPerRow, from: region, mipmapLevel: 0)
                }
            }

            let subText = opts.subtitles ? activeSubtitle(cues: srtCues, at: t)?.text : nil
            if subText != nil || badge != nil {
                textures.compositeOverlay(
                    into: &bgraBuffer,
                    width: W,
                    height: H,
                    subtitle: subText,
                    badge: badge
                )
            }
        }
    }

    let tStart = CFAbsoluteTimeGetCurrent()

    if opts.mode == "keyframes" {
        if opts.outDir.isEmpty {
            fputs("ERROR: --out-dir required for keyframes mode\n", stderr)
            exit(2)
        }
        try? FileManager.default.createDirectory(atPath: opts.outDir, withIntermediateDirectories: true)
        for (name, kt) in director.keyframeTimes {
            renderOneFrame(atTime: kt)
            let outPath = URL(fileURLWithPath: opts.outDir).appendingPathComponent("\(name).png").path
            let ok = bgraBuffer.withUnsafeBufferPointer { ptr -> Bool in
                guard let base = ptr.baseAddress else { return false }
                return saveBGRAPNG(buffer: base, width: W, height: H, toPath: outPath)
            }
            if !ok {
                fputs("ERROR: failed writing keyframe \(outPath)\n", stderr)
                exit(5)
            }
            fputs(String(format: "KEYFRAME %@ t=%.2fs rss=%.1f MiB\n", name, kt, MemoryTelemetry.currentRSSMiB()), stderr)
        }
        let elapsed = CFAbsoluteTimeGetCurrent() - tStart
        fputs(String(format: "KEYFRAMES_DONE ep=%d count=%d elapsed=%.2fs rss=%.1f MiB peak=%.1f MiB\n",
                     opts.episode, director.keyframeTimes.count, elapsed,
                     MemoryTelemetry.currentRSSMiB(), MemoryTelemetry.peakRSSMiB()), stderr)
        return
    }

    // Stream mode: pipe raw BGRA frames directly to stdout (zero intermediate disk files!)
    let totalFrames = Int((director.duration * Double(opts.fps)).rounded())
    var warmupRSS: Double = -1.0
    var lastRSS: Double = -1.0

    for frame in 0..<totalFrames {
        let t = Double(frame) / Double(opts.fps)
        renderOneFrame(atTime: t)

        let written: Int = bgraBuffer.withUnsafeBytes { rawPtr in
            guard let base = rawPtr.baseAddress else { return 0 }
            return fwrite(base, 1, rawPtr.count, stdout)
        }
        if written != bgraBuffer.count {
            fputs("ERROR: broken stdout pipe at frame \(frame)\n", stderr)
            exit(6)
        }

        if frame == 0 || frame == 48 || frame % 96 == 0 || frame == totalFrames - 1 {
            let rss = MemoryTelemetry.currentRSSMiB()
            let peak = MemoryTelemetry.peakRSSMiB()
            let dt = CFAbsoluteTimeGetCurrent() - tStart
            if frame == 48 { warmupRSS = rss }
            lastRSS = rss
            fputs(String(format: "TELEMETRY ep=%d frame=%d/%d elapsed=%.2fs rss_mib=%.2f peak_mib=%.2f\n",
                         opts.episode, frame, totalFrames, dt, rss, peak), stderr)
            fflush(stderr)
        }
    }
    fflush(stdout)

    let totalElapsed = CFAbsoluteTimeGetCurrent() - tStart
    let drift = (warmupRSS > 0 && lastRSS > 0) ? (lastRSS - warmupRSS) : 0.0
    fputs(String(format: "STREAM_DONE ep=%d frames=%d elapsed=%.2fs fps=%.1f warmup_rss_mib=%.2f end_rss_mib=%.2f drift_mib=%+.2f peak_mib=%.2f\n",
                 opts.episode, totalFrames, totalElapsed, Double(totalFrames) / max(0.001, totalElapsed),
                 warmupRSS, lastRSS, drift, MemoryTelemetry.peakRSSMiB()), stderr)
    fflush(stderr)
}

@main
struct EmpatMenitApp {
    static func main() {
        runEngine()
    }
}
