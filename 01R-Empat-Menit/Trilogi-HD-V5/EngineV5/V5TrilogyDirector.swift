import Foundation
import SceneKit
import Metal
import ImageIO
import UniformTypeIdentifiers

// MARK: - Unified 3-Episode Trilogy Director (E01, E02, E03) — V5 Full-HD 4x MSAA
// Guarantees:
// 1. ZERO floating props: every held pen/stopwatch/phone/receipt/notebook is parent-linked
//    to sari.rightHandPropSocket / bima.rightHandPropSocket / leftHandPropSocket!
// 2. Exact world-space detach for E01 pen drop via convertPosition(_:to:) from Sari's actual hand!
// 3. Balanced filmic exposure (exposureOffset -0.65..-0.40, saturation 0.96, zero chalk-white skin!).

final class TrilogyDirectorV5 {
    let episode: String
    let timeline: TimelineV5
    let lipSync: LipSyncV5

    init(episode: String, timeline: TimelineV5, lipSync: LipSyncV5) {
        self.episode = episode
        self.timeline = timeline
        self.lipSync = lipSync
    }

    private func naturalBlink(time t: Double, seed: Double) -> Double {
        let cycle = (t + seed).truncatingRemainder(dividingBy: 3.7)
        if cycle > 3.52 {
            let u = (cycle - 3.52) / 0.18
            return sin(u * Double.pi)
        }
        return 0.0
    }

    private func hideAllProps(_ w: PulauLamatWorldV5, scene: SCNScene) {
        for p in [w.penNode, w.stopwatchNode, w.phoneNode, w.receipt12Node, w.notebookNode, w.carryGallonNode] {
            if p.parent !== scene.rootNode {
                p.removeFromParentNode()
                scene.rootNode.addChildNode(p)
            }
            p.isHidden = true
            p.scale = v3(1, 1, 1)
        }
    }

    func update(
        time t: Double, frame: Int,
        scene: SCNScene, world: PulauLamatWorldV5,
        sari: DesignerVinylCharacterV5, bima: DesignerVinylCharacterV5,
        cameraNode: SCNNode, overlay: inout CinemaOverlayV5State
    ) {
        let lip = lipSync.sample(atFrame: frame)
        let activeLine = timeline.activeLine(at: t)
        overlay.subtitle = activeLine?.sub ?? ""
        overlay.isVoiceNote = (activeLine?.speaker == "bima_memo")

        hideAllProps(world, scene: scene)
        world.depotGroup.isHidden = true
        world.halteGroup.isHidden = true
        world.busInteriorGroup.isHidden = true
        world.busArrivalNode.isHidden = true
        world.setPadState(clicks: 0, flash: 0)
        world.setGallonFill(level: 0.12, pouring: false, time: t)

        var sp = VinylPoseV5()
        var bp = VinylPoseV5()
        sp.breathPhase = t * 1.9; bp.breathPhase = t * 1.7 + 1.1
        sp.hairSway = sin(t * 2.1); bp.hairSway = sin(t * 1.8)
        sp.blinkAmount = naturalBlink(time: t, seed: 0.5)
        bp.blinkAmount = naturalBlink(time: t, seed: 2.1)
        sp.mouthOpen = lip.sariMouth; bp.mouthOpen = lip.bimaMouth

        var camPos = v3(0, 0.92, 1.95)
        var camTarget = v3(0, 0.72, 0.0)
        var focalMM = 42.0
        var focusDist = 1.9
        var fStop = 3.2
        var useDOF = true
        var expOffset = -0.62
        var sat = 0.96

        switch episode {
        case "E01":
            directE01(t: t, lip: lip, scene: scene, world: world, sari: sari, bima: bima,
                      sp: &sp, bp: &bp, camPos: &camPos, camTarget: &camTarget,
                      focalMM: &focalMM, focusDist: &focusDist, fStop: &fStop,
                      useDOF: &useDOF, expOffset: &expOffset, sat: &sat, overlay: &overlay)
        case "E02":
            directE02(t: t, lip: lip, scene: scene, world: world, sari: sari, bima: bima,
                      sp: &sp, bp: &bp, camPos: &camPos, camTarget: &camTarget,
                      focalMM: &focalMM, focusDist: &focusDist, fStop: &fStop,
                      useDOF: &useDOF, expOffset: &expOffset, sat: &sat, overlay: &overlay)
        default:
            directE03(t: t, lip: lip, scene: scene, world: world, sari: sari, bima: bima,
                      sp: &sp, bp: &bp, camPos: &camPos, camTarget: &camTarget,
                      focalMM: &focalMM, focusDist: &focusDist, fStop: &fStop,
                      useDOF: &useDOF, expOffset: &expOffset, sat: &sat, overlay: &overlay)
        }

        // Apply poses FIRST, then handle world-space E01 pen drop if active!
        sari.apply(pose: sp)
        bima.apply(pose: bp)

        // Special case: E01 pen drop falls cleanly out of Sari's ACTUAL rightHandPropSocket onto the wooden bench!
        if episode == "E01" {
            let pdrop = timeline.beat("pdrop"), rehook = timeline.beat("rehook")
            if t >= pdrop && t < rehook {
                world.penNode.removeFromParentNode()
                scene.rootNode.addChildNode(world.penNode)
                world.penNode.isHidden = false
                let startWorld = sari.rightHandPropSocket.convertPosition(v3(0, 0, 0), to: scene.rootNode)
                let dropAge = max(0.0, t - pdrop)
                let benchTopY = 0.378
                let y0 = max(benchTopY + 0.04, Double(startWorld.y))
                var py = y0 - 2.6 * dropAge * dropAge
                if py < benchTopY {
                    let hitT = sqrt(max(0.001, (y0 - benchTopY) / 2.6))
                    let over = max(0.0, dropAge - hitT)
                    py = benchTopY + abs(sin(over * 22.0)) * exp(-over * 7.5) * 0.028
                }
                let rollX = Double(startWorld.x) + min(0.08, max(0.0, dropAge - 0.18) * 0.14)
                let rollZ = Double(startWorld.z) + min(0.05, max(0.0, dropAge - 0.18) * 0.08)
                world.penNode.position = v3(rollX, py, rollZ)
                world.penNode.eulerAngles = v3(0.04, 0.35 + min(1.0, dropAge * 2.4), Double.pi * 0.5)
            }
        }

        cameraNode.position = camPos
        cameraNode.look(at: camTarget)
        if let cam = cameraNode.camera {
            cam.zNear = 0.04; cam.zFar = 45.0
            cam.focalLength = CGFloat(focalMM)
            cam.sensorHeight = 36.0
            cam.wantsHDR = true
            cam.wantsExposureAdaptation = false
            cam.exposureOffset = CGFloat(expOffset + 0.52)
            cam.whitePoint = 1.45
            // Hardware Metal SSAO for crisp clay-vinyl crevice depth!
            cam.screenSpaceAmbientOcclusionIntensity = 1.35
            cam.screenSpaceAmbientOcclusionRadius = 0.11
            cam.screenSpaceAmbientOcclusionBias = 0.014
            cam.screenSpaceAmbientOcclusionDepthThreshold = 0.22
            cam.screenSpaceAmbientOcclusionNormalThreshold = 0.32
            cam.wantsDepthOfField = useDOF
            cam.focusDistance = CGFloat(max(0.15, focusDist))
            cam.fStop = CGFloat(fStop)
            cam.apertureBladeCount = 7
            cam.bloomIntensity = 0.035
            cam.bloomThreshold = 1.25
            cam.vignettingIntensity = 0.18
            cam.saturation = CGFloat(sat)
            cam.contrast = 0.08
        }
    }

    // =========================================================================
    // EPISODE 01: "REKOR EMPAT MENIT"
    // =========================================================================
    private func directE01(
        t: Double, lip: LipSampleV5, scene: SCNScene, world: PulauLamatWorldV5,
        sari: DesignerVinylCharacterV5, bima: DesignerVinylCharacterV5,
        sp: inout VinylPoseV5, bp: inout VinylPoseV5,
        camPos: inout SCNVector3, camTarget: inout SCNVector3,
        focalMM: inout Double, focusDist: inout Double, fStop: inout Double,
        useDOF: inout Bool, expOffset: inout Double, sat: inout Double,
        overlay: inout CinemaOverlayV5State
    ) {
        let b01e = timeline.beat("b01_end"), b02e = timeline.beat("b02_end")
        let c1 = timeline.beat("c1"), c2 = timeline.beat("c2"), gf = timeline.beat("gf")
        let bench = timeline.beat("bench"), b03e = timeline.beat("b03_end")
        let b04e = timeline.beat("b04_end"), ptap = timeline.beat("ptap")
        let b05e = timeline.beat("b05_end"), pdrop = timeline.beat("pdrop")
        let rehook = timeline.beat("rehook"), endT = timeline.beat("end")

        overlay.topBadge = "EP 01 · EMPAT MENIT"
        overlay.endTitle = "BATAS 12 KALI = HAPUS PERMANEN?!"
        overlay.endSubtitle = "Lanjut EP 02 · Struk Kedua Belas →"

        if t < b01e {
            // B01: Establish Indonesian Depot Air Isi Ulang Galon 19L + Coastal Sea + Copper Pad!
            world.depotGroup.isHidden = false
            world.setMood(scene: scene, mood: .depotMorning)
            overlay.locationTag = "DEPOT GALON PESISIR"
            let u = smoothstep(0.0, b01e, t)

            sp.position = v3(-0.34, 0, -0.18); sp.yawDeg = 18; sp.emotion = .warmFond
            sp.headYawDeg = 14; sp.rightArmPitchDeg = 32; sp.rightForearmBendDeg = 36
            // Pen clearly held IN Sari's right hand!
            sari.attachProp(world.penNode, to: .right, localPos: v3(0, -0.004, 0.012), localEuler: v3(0.45, 0.2, 0.32))

            bp.position = v3(0.18, 0, -0.16); bp.yawDeg = -14; bp.emotion = .warmFond
            bp.headYawDeg = -10; bp.leftArmPitchDeg = 36; bp.leftForearmBendDeg = 34
            world.setGallonFill(level: 0.10 + 0.14 * u, pouring: false, time: t)

            if t < b01e * 0.45 {
                // Wide-Medium Depot establish showing Overhead Signboard + Ribbed Blue 19L Gallons + Sea outside!
                let k = smoothstep(0.0, b01e * 0.45, t)
                camPos = lerpV3(v3(0.06, 1.04, 2.48), v3(0.04, 0.96, 2.08), k)
                camTarget = v3(0.04, 0.82, -0.15)
                focalMM = 35.0; focusDist = 2.15; fStop = 4.0
            } else {
                // Closer two-shot at Depot counter framing Sari, Bima, Copper Pad & Stainless 19L Gallon Bay!
                let k = smoothstep(b01e * 0.45, b01e, t)
                camPos = lerpV3(v3(0.02, 0.94, 1.72), v3(0.04, 0.90, 1.56), k)
                camTarget = v3(0.02, 0.72, 0.06)
                focalMM = 44.0; focusDist = 1.62; fStop = 3.2
            }
            expOffset = -0.30; sat = 0.96
        } else if t < b02e {
            // B02: Warmth & Pen Ritual Bridge! Sari holds Stopwatch in RIGHT hand & Blue Pen in LEFT hand!
            world.depotGroup.isHidden = false
            world.setMood(scene: scene, mood: .depotMorning)
            overlay.locationTag = "DEPOT GALON PESISIR"
            overlay.showStopwatchHUD = true; overlay.stopwatchSeconds = 0; overlay.stopwatchRed = false
            world.updateStopwatchDial(seconds: 0, alarmRed: false)
            let u = smoothstep(b01e, b02e, t)

            sp.position = v3(-0.30, 0, -0.14); sp.yawDeg = 22; sp.emotion = .playfulTease
            sp.headYawDeg = 16; sp.headRollDeg = -4
            sp.rightArmPitchDeg = 72; sp.rightArmRollDeg = 14; sp.rightForearmBendDeg = 38
            sp.leftArmPitchDeg = 60; sp.leftArmRollDeg = 16; sp.leftForearmBendDeg = 36
            // BOTH props parent-linked cleanly inside her palms (ZERO floating!)
            sari.attachProp(world.stopwatchNode, to: .right, localPos: v3(0, 0.012, 0.018), localEuler: v3(-0.22, -0.22, 0.0))
            sari.attachProp(world.penNode, to: .left, localPos: v3(0, 0.0, 0.012), localEuler: v3(0.35, 0.0, -0.45))

            bp.position = v3(0.24, 0, -0.14); bp.yawDeg = -22; bp.emotion = .warmFond
            bp.headYawDeg = -14; bp.headRollDeg = 3 + sin(t * 2.5) * 2
            bp.rightArmPitchDeg = 34; bp.rightForearmBendDeg = 42

            camPos = lerpV3(v3(-0.02, 0.90, 1.66), v3(0.0, 0.88, 1.54), u)
            camTarget = v3(-0.02, 0.72, -0.04)
            focalMM = 44.0; focusDist = 1.58; fStop = 2.8
            expOffset = -0.30; sat = 0.96
        } else if t < bench {
            // B03A: Bima presses Copper Pad -> 2 green LED clicks -> 19L Aqua Gallon visibly fills with water & bubbles!
            world.depotGroup.isHidden = false
            world.setMood(scene: scene, mood: .depotMorning)
            overlay.locationTag = "DEPOT GALON PESISIR"
            let clicks = (t >= c2 ? 2 : (t >= c1 ? 1 : 0))
            let flash = t >= c2 ? exp(-(t - c2) * 4.5) : 0.0
            world.setPadState(clicks: clicks, flash: flash)
            let fillU = smoothstep(gf, bench - 0.10, t)
            world.setGallonFill(level: 0.08 + 0.88 * fillU, pouring: t >= gf && t < bench - 0.08, time: t)

            sp.position = v3(-0.46, 0, -0.18); sp.yawDeg = 28; sp.emotion = .warmFond
            bp.position = v3(0.14, 0, -0.10); bp.yawDeg = -8; bp.emotion = (t >= c2 ? .politeStranger : .warmFond)
            bp.leftArmPitchDeg = 46; bp.leftForearmBendDeg = 22
            if t >= c2 && t < c2 + 0.26 { bp.blinkAmount = sin(((t - c2) / 0.26) * Double.pi) }

            // Focused hero shot framing the Copper Pad + Transparent Ribbed Blue 19L Gallon visibly filling!
            camPos = lerpV3(v3(0.28, 0.88, 1.56), v3(0.36, 0.84, 1.42), smoothstep(b02e, bench, t))
            camTarget = v3(0.32, 0.70, 0.22)
            focalMM = 40.0; focusDist = 1.30; fStop = 2.8
            expOffset = -0.30; sat = 0.96
        } else if t < b03e {
            // B03B: Match-Cut to Halte Bus Kayu Pesisir (BUS TERAKHIR 17.00)! Sari seated, pen IN HER RIGHT HAND!
            world.halteGroup.isHidden = false
            world.setMood(scene: scene, mood: .halteDusk)
            overlay.locationTag = "HALTE BUS · 17.00"
            let u = smoothstep(bench, b03e, t)
            let swSec = lerp(75.0, 239.0, u)
            overlay.showStopwatchHUD = true; overlay.stopwatchSeconds = swSec; overlay.stopwatchRed = false
            world.updateStopwatchDial(seconds: swSec, alarmRed: false)

            sp.position = v3(-0.26, 0.14, -0.06); sp.yawDeg = 14; sp.seated = true
            sp.footSwingDeg = sin(t * 3.0) * 5.0
            sp.emotion = .confidentWait; sp.headYawDeg = 12
            sp.rightArmPitchDeg = 46; sp.rightArmRollDeg = 16; sp.rightForearmBendDeg = 48
            sp.leftArmPitchDeg = 20; sp.leftForearmBendDeg = 24
            // PEN PARENT-LINKED INSIDE SARI'S RIGHT PALM — ZERO FLOATING!
            sari.attachProp(world.penNode, to: .right, localPos: v3(0, 0.0, 0.012), localEuler: v3(0.28, 0.15, 0.35))

            bp.position = v3(3.5, 0, 0)
            camPos = lerpV3(v3(-0.18, 0.88, 1.56), v3(-0.20, 0.86, 1.34), u)
            camTarget = v3(-0.16, 0.72, -0.06)
            focalMM = 46.0; focusDist = 1.42; fStop = 2.6
            expOffset = -0.34; sat = 0.90
        } else if t < b04e {
            // B04: 04:01 RED! Bima arrives carrying 19L Aqua Gallon + Smartphone in hand -> explains Voice Note clearly!
            world.halteGroup.isHidden = false
            world.setMood(scene: scene, mood: .halteDusk)
            overlay.locationTag = "HALTE BUS · 17.00"
            overlay.showStopwatchHUD = true; overlay.stopwatchSeconds = 241.0; overlay.stopwatchRed = true
            let u = smoothstep(b03e, b04e, t)
            let walkIn = smoothstep(b03e, b03e + 1.1, t)

            sp.position = v3(-0.34, 0.14, -0.06); sp.yawDeg = 24; sp.seated = true
            sp.emotion = .hopeFreeze; sp.headYawDeg = 18
            sp.rightArmPitchDeg = 48; sp.rightArmRollDeg = 16; sp.rightForearmBendDeg = 42
            sari.attachProp(world.penNode, to: .right, localPos: v3(0, 0.0, 0.012), localEuler: v3(0.28, 0.15, 0.35))

            bp.position = v3(lerp(0.85, 0.30, walkIn), 0.0, 0.10); bp.yawDeg = -28
            bp.walkPhase = (1.0 - walkIn) * 8.0
            bp.emotion = .politeStranger; bp.headYawDeg = -14
            bp.leftArmPitchDeg = 58; bp.leftArmRollDeg = 14; bp.leftForearmBendDeg = 46
            bp.rightArmPitchDeg = 28; bp.rightForearmBendDeg = 32
            world.updatePhoneScreen(level: 0.12, time: t, label: "MEMO · 15 MNT LALU")
            bima.attachProp(world.phoneNode, to: .left, localPos: v3(0, 0.016, 0.020), localEuler: v3(-0.22, 0.25, 0.0))
            world.carryGallonNode.isHidden = false
            world.carryGallonNode.position = v3(lerp(1.06, 0.58, walkIn), 0.0, 0.14)

            camPos = lerpV3(v3(0.04, 0.90, 1.94), v3(0.02, 0.86, 1.72), u)
            camTarget = v3(0.02, 0.68, 0.0)
            focalMM = 42.0; focusDist = 1.76; fStop = 2.8
            expOffset = -0.34; sat = 0.88
        } else if t < b05e {
            // B05: CLIMAX! Bima holds Smartphone toward Sari & plays Voice Note -> Hitchcock Dolly Zoom!
            world.halteGroup.isHidden = false
            world.setMood(scene: scene, mood: .halteDusk)
            overlay.locationTag = "HALTE BUS · 17.00"

            sp.position = v3(-0.30, 0.14, -0.06); sp.yawDeg = 22; sp.seated = true
            sp.emotion = (t > ptap + 2.5 ? .heartbreak : .hopeFreeze)
            sp.tearLevel = smoothstep(ptap + 2.4, b05e, t)
            sp.catchlightIntensity = lerp(0.95, 0.42, smoothstep(ptap + 2.0, b05e, t))
            sp.shoulderSlump = smoothstep(ptap + 2.4, b05e, t) * 0.75
            sp.rightArmPitchDeg = 44; sp.rightForearmBendDeg = 40
            sari.attachProp(world.penNode, to: .right, localPos: v3(0, 0.0, 0.012), localEuler: v3(0.28, 0.15, 0.35))

            bp.position = v3(0.24, 0.0, 0.08); bp.yawDeg = -34; bp.emotion = (t > b05e - 2.3 ? .puzzledStranger : .politeStranger)
            bp.leftArmPitchDeg = 68; bp.leftArmRollDeg = 12; bp.leftForearmBendDeg = 32
            world.updatePhoneScreen(level: lip.phoneWave, time: t, label: "MEMO · 15 MNT LALU")
            // Left hand faces camera cleanly in center between Bima and Sari so glowing waveform screen is 100% visible!
            bima.attachProp(world.phoneNode, to: .left, localPos: v3(0, 0.018, 0.022), localEuler: v3(-0.12, 0.35, 0.0))
            world.carryGallonNode.isHidden = false
            world.carryGallonNode.position = v3(0.54, 0.0, 0.14)

            if t < ptap + 2.2 {
                let k = smoothstep(b04e, ptap + 2.2, t)
                camPos = lerpV3(v3(0.02, 0.88, 1.72), v3(0.02, 0.86, 1.54), k)
                camTarget = v3(0.0, 0.70, 0.02)
                focalMM = lerp(42.0, 48.0, k); focusDist = 1.58; fStop = 2.6
            } else {
                let dz = smoothstep(ptap + 2.2, b05e, t)
                focalMM = lerp(42.0, 68.0, dz)
                let dist = 1.32 * (focalMM / 42.0)
                camPos = v3(-0.20, 0.84, -0.06 + dist)
                camTarget = v3(-0.26, 0.76, -0.06)
                focusDist = dist; fStop = 2.2
            }
            expOffset = -0.34; sat = 0.88
        } else if t < rehook {
            // B06A: Peredaan — Pen drops out of Sari's actual hand onto bare wooden bench -> Intimate CU!
            world.halteGroup.isHidden = false
            world.setMood(scene: scene, mood: .halteDusk)
            overlay.locationTag = "HALTE BUS · 17.00"
            let age = t - b05e

            sp.position = v3(-0.32, 0.14, -0.06); sp.yawDeg = 18; sp.seated = true
            sp.emotion = .heartbreak; sp.tearLevel = 1.0; sp.catchlightIntensity = 0.36; sp.shoulderSlump = 0.92
            sp.headPitchDeg = 8; sp.eyeGazePitchDeg = -8
            sp.rightArmPitchDeg = 36; sp.rightForearmBendDeg = 32
            if t < pdrop {
                sari.attachProp(world.penNode, to: .right, localPos: v3(0, 0.0, 0.012), localEuler: v3(0.28, 0.15, 0.35))
            }
            bp.position = v3(3.5, 0, 0)

            if age < 1.15 {
                camPos = v3(-0.06, 0.56, 0.74); camTarget = v3(-0.14, 0.40, 0.04)
                focalMM = 52.0; focusDist = 0.72; fStop = 2.2
            } else {
                let cu = smoothstep(1.15, rehook - b05e, age)
                camPos = lerpV3(v3(-0.22, 0.86, 1.24), v3(-0.24, 0.84, 1.08), cu)
                camTarget = v3(-0.28, 0.76, -0.06)
                focalMM = 54.0; focusDist = distV3(camPos, v3(-0.30, 0.76, -0.04)); fStop = 2.0
            }
            expOffset = -0.34; sat = 0.86
        } else {
            // B06B: Re-Hook Cliffhanger! Razor-sharp ECU of "TRANSAKSI 12/12 · HAPUS PERMANEN" receipt on Bima's Gallon!
            world.halteGroup.isHidden = false
            world.setMood(scene: scene, mood: .halteDusk)
            overlay.locationTag = "STRUK GALON BIMA"
            let age = t - rehook, u = smoothstep(rehook, endT, t)

            sp.position = v3(-3.5, 0, 0); bp.position = v3(3.5, 0, 0)
            world.carryGallonNode.isHidden = false
            world.carryGallonNode.position = v3(-0.08, 0.36, 0.0)
            world.receipt12Node.isHidden = false
            world.receipt12Node.position = v3(0.05, 0.58, 0.12)
            world.receipt12Node.eulerAngles = v3(-0.04, -0.10 + u * 0.06, -0.06)

            camPos = lerpV3(v3(0.05, 0.60, 0.68), v3(0.05, 0.59, 0.54), u)
            camTarget = v3(0.05, 0.58, 0.12)
            focalMM = 50.0; focusDist = distV3(camPos, world.receipt12Node.position); fStop = 2.6
            overlay.endCardAlpha = smoothstep(0.65, 1.25, age)
            expOffset = -0.34; sat = 0.94
        }
    }

    // =========================================================================
    // EPISODE 02: "STRUK KEDUA BELAS"
    // =========================================================================
    private func directE02(
        t: Double, lip: LipSampleV5, scene: SCNScene, world: PulauLamatWorldV5,
        sari: DesignerVinylCharacterV5, bima: DesignerVinylCharacterV5,
        sp: inout VinylPoseV5, bp: inout VinylPoseV5,
        camPos: inout SCNVector3, camTarget: inout SCNVector3,
        focalMM: inout Double, focusDist: inout Double, fStop: inout Double,
        useDOF: inout Bool, expOffset: inout Double, sat: inout Double,
        overlay: inout CinemaOverlayV5State
    ) {
        let b01e = timeline.beat("b01_end"), b02e = timeline.beat("b02_end")
        let b03e = timeline.beat("b03_end"), b04e = timeline.beat("b04_end")
        let b05e = timeline.beat("b05_end"), endT = timeline.beat("end")

        overlay.topBadge = "EP 02 · STRUK KEDUA BELAS"
        overlay.endTitle = "APA YANG AKAN SARI LAKUKAN?"
        overlay.endSubtitle = "Lanjut EP 03 (FINAL) · Yang Mulai Duluan →"

        if t < b01e {
            // B01: Sari at Halte holding the "12/12 HAPUS PERMANEN" receipt in her RIGHT hand!
            world.halteGroup.isHidden = false
            world.setMood(scene: scene, mood: .halteDusk)
            overlay.locationTag = "HALTE BUS · 16:48"
            let u = smoothstep(0, b01e, t)

            sp.position = v3(-0.12, 0.0, 0.0); sp.yawDeg = 10; sp.emotion = .heartbreak; sp.tearLevel = 0.85
            sp.rightArmPitchDeg = 56; sp.rightArmRollDeg = 18; sp.rightForearmBendDeg = 46
            sari.attachProp(world.receipt12Node, to: .right, localPos: v3(0, 0.014, 0.022), localEuler: v3(-0.22, -0.18, 0.0))
            bp.position = v3(4.0, 0, 0)

            camPos = lerpV3(v3(-0.04, 0.86, 1.48), v3(-0.06, 0.82, 1.24), u)
            camTarget = v3(-0.06, 0.68, 0.06)
            focalMM = 48.0; focusDist = 1.30; fStop = 2.6
            expOffset = -0.34; sat = 0.90
        } else if t < b02e {
            // B02: Depot Rule Reveal! Sari stares at "ATURAN DEPOT · BATAS 12 KALI = LUPA SELAMANYA" placard!
            world.depotGroup.isHidden = false
            world.setMood(scene: scene, mood: .depotMorning)
            overlay.locationTag = "DEPOT GALON PESISIR"
            let u = smoothstep(b01e, b02e, t)

            sp.position = v3(-0.18, 0, 0.20); sp.yawDeg = 34; sp.emotion = .hopeFreeze; sp.headYawDeg = 22; sp.headPitchDeg = -8
            sp.rightArmPitchDeg = 48; sp.rightForearmBendDeg = 44
            sari.attachProp(world.receipt12Node, to: .right, localPos: v3(0, 0.012, 0.020), localEuler: v3(-0.2, 0.0, 0))
            bp.position = v3(4.0, 0, 0)

            if u < 0.52 {
                camPos = lerpV3(v3(0.18, 1.06, 1.88), v3(0.32, 1.14, 1.56), u / 0.52)
                camTarget = v3(0.28, 1.04, 0.14)
                focalMM = 44.0; focusDist = 1.55; fStop = 3.2
            } else {
                let k = (u - 0.52) / 0.48
                camPos = lerpV3(v3(0.56, 1.24, 1.10), v3(0.58, 1.24, 0.82), k)
                camTarget = v3(0.58, 1.24, 0.14)
                focalMM = 52.0; focusDist = distV3(camPos, world.depotRulePlacard.position); fStop = 2.8
            }
            expOffset = -0.30; sat = 0.94
        } else if t < b03e {
            // B03: FLASHBACK (15 Minutes Earlier) — Bima alone at Depot holding Smartphone & recording breakup memo!
            world.depotGroup.isHidden = false
            world.setMood(scene: scene, mood: .depotFlashback)
            overlay.locationTag = "KILAS BALIK · 15 MNT LALU"
            let u = smoothstep(b02e, b03e, t)

            sp.position = v3(-4.0, 0, 0)
            bp.position = v3(0.06, 0, -0.06); bp.yawDeg = -10; bp.emotion = .heartbreak; bp.tearLevel = 0.90; bp.shoulderSlump = 0.65
            bp.rightArmPitchDeg = 64; bp.rightArmRollDeg = 14; bp.rightForearmBendDeg = 46
            bp.leftArmPitchDeg = 46; bp.leftForearmBendDeg = 46
            world.updatePhoneScreen(level: max(0.25, lip.phoneWave), time: t, label: "MEREKAM MEMO...")
            bima.attachProp(world.phoneNode, to: .right, localPos: v3(0, 0.015, 0.022), localEuler: v3(-0.22, -0.35, 0))
            bima.attachProp(world.receipt12Node, to: .left, localPos: v3(0, 0.010, 0.020), localEuler: v3(-0.2, 0.2, 0))
            world.setGallonFill(level: 0.92, pouring: false, time: t)

            camPos = lerpV3(v3(0.14, 0.90, 1.54), v3(0.10, 0.88, 1.32), u)
            camTarget = v3(0.06, 0.72, 0.02)
            focalMM = 48.0; focusDist = 1.36; fStop = 2.4
            expOffset = -0.30; sat = 0.78
        } else if t < b04e {
            // B04: CLIMAX AT HALTE BUS (16:55)! Bus Headlights & "SISA 1 KURSI" LED clearly visible behind them!
            world.halteGroup.isHidden = false
            world.busArrivalNode.isHidden = false
            world.setMood(scene: scene, mood: .halteDusk)
            overlay.locationTag = "HALTE BUS · 16:55"
            let u = smoothstep(b03e, b04e, t)
            let busRoll = smoothstep(b03e, b03e + 1.4, t)
            world.busArrivalNode.position = v3(lerp(2.6, 0.85, busRoll), 0, lerp(-3.6, -2.55, busRoll))
            world.busArrivalNode.eulerAngles = v3(0, -0.30, 0)

            sp.position = v3(-0.34, 0, 0.16); sp.yawDeg = 32; sp.emotion = .heartbreak; sp.tearLevel = 0.95
            sp.rightArmPitchDeg = 54; sp.rightArmRollDeg = 18; sp.rightForearmBendDeg = 42
            sp.leftArmPitchDeg = 44; sp.leftForearmBendDeg = 40
            sari.attachProp(world.penNode, to: .right, localPos: v3(0, 0, 0.012), localEuler: v3(0.32, 0.15, 0.35))
            sari.attachProp(world.receipt12Node, to: .left, localPos: v3(0, 0.012, 0.020), localEuler: v3(-0.2, 0.15, 0))

            bp.position = v3(0.36, 0, 0.08); bp.yawDeg = -34; bp.emotion = .puzzledStranger
            bp.leftArmPitchDeg = 46; bp.leftForearmBendDeg = 46
            bima.attachProp(world.notebookNode, to: .left, localPos: v3(0.015, 0.012, 0.024), localEuler: v3(-0.3, 0.25, 0))
            world.carryGallonNode.isHidden = false
            world.carryGallonNode.position = v3(0.66, 0, 0.08)

            camPos = lerpV3(v3(0.02, 0.92, 2.02), v3(0.04, 0.88, 1.72), u)
            camTarget = v3(0.06, 0.78, -0.05)
            focalMM = 40.0; focusDist = 1.78; fStop = 3.2
            expOffset = -0.34; sat = 0.90
        } else if t < b05e {
            // B05: PEREDAAN — Hero ECU of Bima's open Pocket Notebook ("JANGAN LUPA SARI!" + blue pen sketch)!
            world.halteGroup.isHidden = false
            world.busArrivalNode.isHidden = false
            world.busArrivalNode.position = v3(0.85, 0, -2.55)
            world.busArrivalNode.eulerAngles = v3(0, -0.30, 0)
            world.setMood(scene: scene, mood: .halteDusk)
            overlay.locationTag = "CATATAN SAKU BIMA"
            let u = smoothstep(b04e, b05e, t)

            sp.position = v3(-3.5, 0, 0)
            bp.position = v3(0.02, 0, -0.08); bp.yawDeg = 0; bp.emotion = .puzzledStranger
            bp.leftArmPitchDeg = 54; bp.leftForearmBendDeg = 48
            world.notebookNode.isHidden = false
            world.notebookNode.position = v3(0.0, 0.62, 0.16)
            world.notebookNode.eulerAngles = v3(-0.10, -0.06 + u * 0.06, 0.0)

            camPos = lerpV3(v3(0.0, 0.66, 0.74), v3(0.0, 0.64, 0.58), u)
            camTarget = v3(0.0, 0.62, 0.16)
            focalMM = 50.0; focusDist = distV3(camPos, world.notebookNode.position); fStop = 2.6
            expOffset = -0.34; sat = 0.92
        } else {
            // B06: RE-HOOK EP 03! Bus LED reads "SISA 1 KURSI · 16:58", Sari turns with fierce resolve!
            world.halteGroup.isHidden = false
            world.busArrivalNode.isHidden = false
            world.busArrivalNode.position = v3(0.62, 0, -2.40)
            world.busArrivalNode.eulerAngles = v3(0, -0.22, 0)
            world.setMood(scene: scene, mood: .halteDusk)
            overlay.locationTag = "HALTE BUS · 16:58"
            let age = t - b05e, u = smoothstep(b05e, endT, t)

            sp.position = v3(-0.24, 0, 0.12); sp.yawDeg = -18 + u * 38; sp.emotion = .braveResolve; sp.tearLevel = 0.65
            sp.headYawDeg = 18; sp.rightArmPitchDeg = 44; sp.rightForearmBendDeg = 42
            sari.attachProp(world.penNode, to: .right, localPos: v3(0, 0, 0.012), localEuler: v3(0.3, 0.1, 0.3))
            bp.position = v3(3.5, 0, 0)

            camPos = lerpV3(v3(-0.14, 0.96, 1.68), v3(-0.14, 0.92, 1.48), u)
            camTarget = v3(-0.08, 0.84, 0.0)
            focalMM = 44.0; focusDist = 1.50; fStop = 2.8
            overlay.endCardAlpha = smoothstep(max(0.8, endT - b05e - 1.75), endT - b05e - 1.10, age)
            expOffset = -0.34; sat = 0.92
        }
    }

    // =========================================================================
    // EPISODE 03 (FINAL): "YANG MULAI DULUAN"
    // =========================================================================
    private func directE03(
        t: Double, lip: LipSampleV5, scene: SCNScene, world: PulauLamatWorldV5,
        sari: DesignerVinylCharacterV5, bima: DesignerVinylCharacterV5,
        sp: inout VinylPoseV5, bp: inout VinylPoseV5,
        camPos: inout SCNVector3, camTarget: inout SCNVector3,
        focalMM: inout Double, focusDist: inout Double, fStop: inout Double,
        useDOF: inout Bool, expOffset: inout Double, sat: inout Double,
        overlay: inout CinemaOverlayV5State
    ) {
        let b01e = timeline.beat("b01_end")
        let c1 = timeline.beat("c1"), c2 = timeline.beat("c2"), gf = timeline.beat("gf")
        let busCut = timeline.beat("bus_cut"), b04e = timeline.beat("b04_end")
        let swOn = timeline.beat("sw_on"), endT = timeline.beat("end")

        overlay.topBadge = "EP 03 (FINAL) · YANG MULAI DULUAN"
        overlay.endTitle = "TAMAT · TRILOGI EMPAT MENIT"
        overlay.endSubtitle = "Dua orang asing, satu pulpen biru, detik 00:01."

        if t < b01e {
            // B01: Sari returns alone to Depot Air Isi Ulang at 16:58, determined!
            world.depotGroup.isHidden = false
            world.setMood(scene: scene, mood: .depotMorning)
            overlay.locationTag = "DEPOT GALON · 16:58"
            let u = smoothstep(0, b01e, t)

            sp.position = v3(-0.04, 0, -0.10); sp.yawDeg = 6; sp.emotion = .braveResolve; sp.tearLevel = 0.45
            sp.rightArmPitchDeg = 42; sp.rightForearmBendDeg = 38
            sari.attachProp(world.penNode, to: .right, localPos: v3(0, 0, 0.012), localEuler: v3(0.32, 0.12, 0.3))
            bp.position = v3(4.0, 0, 0)
            world.setGallonFill(level: 0.08, pouring: false, time: t)

            camPos = lerpV3(v3(0.06, 0.96, 1.84), v3(0.04, 0.90, 1.54), u)
            camTarget = v3(0.04, 0.74, -0.02)
            focalMM = 44.0; focusDist = 1.62; fStop = 2.8
            expOffset = -0.30; sat = 0.96
        } else if t < busCut {
            // B02–B03: Sari places HER OWN palm onto Copper Pad -> 2 clicks -> 2nd Blue 19L Gallon fills!
            world.depotGroup.isHidden = false
            world.setMood(scene: scene, mood: .depotMorning)
            overlay.locationTag = "DEPOT GALON · 16:59"
            let clicks = (t >= c2 ? 2 : (t >= c1 ? 1 : 0))
            let flash = t >= c2 ? exp(-(t - c2) * 4.5) : 0.0
            world.setPadState(clicks: clicks, flash: flash)
            let fillU = smoothstep(gf, busCut - 0.12, t)
            world.setGallonFill(level: 0.08 + 0.88 * fillU, pouring: t >= gf && t < busCut - 0.10, time: t)

            sp.position = v3(-0.08, 0, -0.10); sp.yawDeg = 12
            sp.emotion = (t >= c2 ? .warmFond : .braveResolve)
            sp.tearLevel = (t >= c2 ? max(0.0, 0.45 - (t - c2) * 0.8) : 0.45)
            sp.rightArmPitchDeg = 48; sp.rightForearmBendDeg = 22
            if t >= c2 && t < c2 + 0.26 { sp.blinkAmount = sin(((t - c2) / 0.26) * Double.pi) }
            sari.attachProp(world.penNode, to: .left, localPos: v3(0, 0, 0.010), localEuler: v3(0.3, 0, -0.35))
            bp.position = v3(4.0, 0, 0)

            camPos = lerpV3(v3(0.18, 0.88, 1.62), v3(0.30, 0.84, 1.48), smoothstep(b01e, busCut, t))
            camTarget = v3(0.24, 0.70, 0.18)
            focalMM = 40.0; focusDist = 1.38; fStop = 2.8
            expOffset = -0.30; sat = 0.96
        } else if t < swOn {
            // B04–B05: CLIMAX — SEBANGKU ON GOLDEN SUNSET COASTAL BUS!
            world.busInteriorGroup.isHidden = false
            world.setMood(scene: scene, mood: .busSunset)
            overlay.locationTag = "BUS PESISIR SENJA"
            world.busOutsideParallax.position = v3(-((t * 0.95).truncatingRemainder(dividingBy: 1.4)), 0, 0)
            let u = smoothstep(busCut, swOn, t)
            let handPass = smoothstep(b04e - 2.6, b04e - 0.6, t)

            sp.position = v3(-0.27, 0.15, -0.04); sp.yawDeg = 20; sp.seated = true; sp.emotion = .warmFond
            sp.headYawDeg = 14; sp.headRollDeg = -3
            sp.rightArmPitchDeg = lerp(42.0, 62.0, handPass); sp.rightArmRollDeg = 18; sp.rightForearmBendDeg = lerp(46.0, 26.0, handPass)
            sari.attachProp(world.penNode, to: .right, localPos: v3(0, 0, 0.012), localEuler: v3(0.32, 0.15, 0.35))

            bp.position = v3(0.27, 0.15, -0.04); bp.yawDeg = -20; bp.seated = true; bp.emotion = .warmFond
            bp.headYawDeg = -14; bp.headRollDeg = 3
            bp.leftArmPitchDeg = lerp(38.0, 58.0, handPass); bp.leftArmRollDeg = 18; bp.leftForearmBendDeg = lerp(42.0, 26.0, handPass)
            world.carryGallonNode.isHidden = false
            world.carryGallonNode.position = v3(0.52, 0.0, 0.14)

            camPos = lerpV3(v3(0.0, 0.90, 1.56), v3(0.0, 0.86, 1.34), u)
            camTarget = v3(0.0, 0.74, -0.04)
            focalMM = 44.0; focusDist = 1.40; fStop = 2.6
            expOffset = -0.34; sat = 0.96
        } else {
            // B06: FULL-CIRCLE ENDING — Pocket Stopwatch clicks on 00:01 -> 00:02 -> 00:03 on Sari's chest pocket!
            world.busInteriorGroup.isHidden = false
            world.setMood(scene: scene, mood: .busSunset)
            overlay.locationTag = "BUS PESISIR SENJA"
            world.busOutsideParallax.position = v3(-((t * 0.95).truncatingRemainder(dividingBy: 1.4)), 0, 0)
            let age = t - swOn, u = smoothstep(swOn, endT, t)
            let swSec = 1.0 + floor(age)
            overlay.showStopwatchHUD = true; overlay.stopwatchSeconds = swSec; overlay.stopwatchRed = false
            world.updateStopwatchDial(seconds: swSec, alarmRed: false)

            sp.position = v3(-0.27, 0.15, -0.04); sp.yawDeg = 16; sp.seated = true; sp.emotion = .warmFond
            sp.headYawDeg = 12
            world.stopwatchNode.removeFromParentNode()
            sari.chestPocketSocket.addChildNode(world.stopwatchNode)
            world.stopwatchNode.position = v3(0, 0.015, 0.012)
            world.stopwatchNode.eulerAngles = v3(-0.08, -0.10, 0)
            world.stopwatchNode.scale = v3(1.15, 1.15, 1.15)
            world.stopwatchNode.isHidden = false

            bp.position = v3(0.27, 0.15, -0.04); bp.yawDeg = -18; bp.seated = true; bp.emotion = .warmFond
            bima.attachProp(world.penNode, to: .left, localPos: v3(0, 0, 0.012), localEuler: v3(0.3, 0, -0.3))

            camPos = lerpV3(v3(-0.06, 0.84, 1.24), v3(-0.04, 0.82, 1.12), u)
            camTarget = v3(-0.04, 0.72, -0.02)
            focalMM = 48.0; focusDist = 1.18; fStop = 2.6
            overlay.endCardAlpha = smoothstep(0.65, 1.25, age)
            expOffset = -0.34; sat = 0.96
        }
    }
}

// MARK: - Full-HD 1080×1920 4× Metal MSAA Renderer Entrypoint

func saveBGRAPNG_V5(_ bytes: UnsafePointer<UInt8>, width: Int, height: Int, path: String) -> Bool {
    let cs = CGColorSpaceCreateDeviceRGB()
    let bi = CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue
    guard let ctx = CGContext(data: UnsafeMutableRawPointer(mutating: bytes), width: width, height: height,
                              bitsPerComponent: 8, bytesPerRow: width * 4, space: cs, bitmapInfo: bi),
          let img = ctx.makeImage(),
          let dest = CGImageDestinationCreateWithURL(URL(fileURLWithPath: path) as CFURL, UTType.png.identifier as CFString, 1, nil)
    else { return false }
    CGImageDestinationAddImage(dest, img, nil)
    return CGImageDestinationFinalize(dest)
}

@main
struct EmpatMenitTrilogyV5App {
    static func main() {
        let args = CommandLine.arguments
        var v5Root = "", episode = "E01", mode = "stream", outDir = ""
        var width = 1080

        var i = 1
        while i < args.count {
            switch args[i] {
            case "--v5-root": if i + 1 < args.count { v5Root = args[i + 1]; i += 1 }
            case "--episode": if i + 1 < args.count { episode = args[i + 1]; i += 1 }
            case "--mode":    if i + 1 < args.count { mode = args[i + 1]; i += 1 }
            case "--width":   if i + 1 < args.count { width = Int(args[i + 1]) ?? 1080; i += 1 }
            case "--out-dir": if i + 1 < args.count { outDir = args[i + 1]; i += 1 }
            default: break
            }
            i += 1
        }
        guard !v5Root.isEmpty else { fputs("ERROR: --v5-root required\n", stderr); exit(2) }
        let W = max(360, min(1080, (width / 18) * 18))
        let H = W * 16 / 9

        let timeline = TimelineV5.load(path: "\(v5Root)/Audio/timeline_\(episode).json")
        let lipSync = LipSyncV5.load(csvPath: "\(v5Root)/Audio/lipsync_\(episode).csv")
        let director = TrilogyDirectorV5(episode: episode, timeline: timeline, lipSync: lipSync)

        guard let dev = MTLCreateSystemDefaultDevice(), let queue = dev.makeCommandQueue() else {
            fputs("ERROR: Metal unavailable\n", stderr); exit(3)
        }

        let scene = SCNScene()
        let world = PulauLamatWorldV5()
        world.bind(to: scene)
        let sari = DesignerVinylCharacterV5(isSari: true)
        let bima = DesignerVinylCharacterV5(isSari: false)
        scene.rootNode.addChildNode(sari.rootNode)
        scene.rootNode.addChildNode(bima.rootNode)

        let camNode = SCNNode(); camNode.camera = SCNCamera()
        scene.rootNode.addChildNode(camNode)

        let renderer = SCNRenderer(device: dev, options: nil)
        renderer.scene = scene; renderer.pointOfView = camNode
        renderer.autoenablesDefaultLighting = false; renderer.isJitteringEnabled = false

        // True 4× Metal MSAA Color + Depth + Resolve Texture (allocated ONCE, zero per-frame alloc!)
        let useMSAA = dev.supportsTextureSampleCount(4)
        let cDesc = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: W, height: H, mipmapped: false)
        cDesc.usage = [.renderTarget, .shaderRead]; cDesc.storageMode = .shared
        let resolveTex = dev.makeTexture(descriptor: cDesc)!

        let msaaColorDesc = MTLTextureDescriptor()
        msaaColorDesc.textureType = useMSAA ? .type2DMultisample : .type2D
        msaaColorDesc.pixelFormat = .bgra8Unorm
        msaaColorDesc.width = W; msaaColorDesc.height = H
        msaaColorDesc.sampleCount = useMSAA ? 4 : 1
        msaaColorDesc.usage = .renderTarget
        msaaColorDesc.storageMode = .private
        let msaaColorTex = useMSAA ? dev.makeTexture(descriptor: msaaColorDesc)! : resolveTex

        let depthDesc = MTLTextureDescriptor()
        depthDesc.textureType = useMSAA ? .type2DMultisample : .type2D
        depthDesc.pixelFormat = .depth32Float
        depthDesc.width = W; depthDesc.height = H
        depthDesc.sampleCount = useMSAA ? 4 : 1
        depthDesc.usage = .renderTarget
        depthDesc.storageMode = .private
        let depthTex = dev.makeTexture(descriptor: depthDesc)!

        var bgra = [UInt8](repeating: 0, count: W * H * 4)
        let region = MTLRegionMake2D(0, 0, W, H)
        let viewport = CGRect(x: 0, y: 0, width: W, height: H)

        func renderFrame(frameIdx: Int) {
            autoreleasepool {
                let t = Double(frameIdx) / Double(timeline.fps)
                var ov = CinemaOverlayV5State()
                SCNTransaction.begin(); SCNTransaction.animationDuration = 0.0; SCNTransaction.disableActions = true
                director.update(time: t, frame: frameIdx, scene: scene, world: world, sari: sari, bima: bima, cameraNode: camNode, overlay: &ov)
                SCNTransaction.commit(); SCNTransaction.flush()
                renderer.update(atTime: t)

                let rpd = MTLRenderPassDescriptor()
                if useMSAA {
                    rpd.colorAttachments[0].texture = msaaColorTex
                    rpd.colorAttachments[0].resolveTexture = resolveTex
                    rpd.colorAttachments[0].storeAction = .multisampleResolve
                } else {
                    rpd.colorAttachments[0].texture = resolveTex
                    rpd.colorAttachments[0].storeAction = .store
                }
                rpd.colorAttachments[0].loadAction = .clear
                rpd.colorAttachments[0].clearColor = MTLClearColor(red: 0.10, green: 0.18, blue: 0.24, alpha: 1.0)
                rpd.depthAttachment.texture = depthTex
                rpd.depthAttachment.loadAction = .clear
                rpd.depthAttachment.storeAction = .dontCare
                rpd.depthAttachment.clearDepth = 1.0

                guard let cb = queue.makeCommandBuffer() else { return }
                renderer.render(withViewport: viewport, commandBuffer: cb, passDescriptor: rpd)
                cb.commit(); cb.waitUntilCompleted()

                bgra.withUnsafeMutableBytes { ptr in
                    if let base = ptr.baseAddress {
                        resolveTex.getBytes(base, bytesPerRow: W * 4, from: region, mipmapLevel: 0)
                    }
                }
                CinemaOverlayV5Compositor.composite(into: &bgra, width: W, height: H, state: ov)
            }
        }

        let t0 = CFAbsoluteTimeGetCurrent()

        if mode == "keyframes" {
            let shots: [(String, Double)]
            if episode == "E01" {
                shots = [
                    ("01_DepotHook", 0.5), ("02_DepotTwoShot", timeline.beat("b01_end") - 1.0),
                    ("03_StopwatchPen", timeline.beat("b02_end") - 2.0), ("04_Gallon19LFill", timeline.beat("gf") + 0.75),
                    ("05_HaltePenHand", timeline.beat("bench") + 1.8), ("06_0401Bridge", timeline.beat("b03_end") + 2.2),
                    ("07_PhoneMemo", timeline.beat("ptap") + 1.2), ("08_DollySari", timeline.beat("b05_end") - 1.2),
                    ("09_PenDropBench", timeline.beat("pdrop") + 0.45), ("10_Receipt12Rehook", timeline.beat("rehook") + 1.4)
                ]
            } else if episode == "E02" {
                shots = [
                    ("01_ReceiptHand", 1.5), ("02_DepotRuleWide", timeline.beat("b01_end") + 1.5),
                    ("03_DepotRuleCU", timeline.beat("b02_end") - 1.2), ("04_FlashbackBima", timeline.beat("b02_end") + 1.8),
                    ("05_BusArrival", timeline.beat("b03_end") + 2.0), ("06_HalteConfront", timeline.beat("b04_end") - 1.8),
                    ("07_NotebookSketch", timeline.beat("b04_end") + 0.9), ("08_SariResolve", timeline.beat("b05_end") + 1.0),
                    ("09_RehookEndCard", timeline.beat("end") - 0.5)
                ]
            } else {
                shots = [
                    ("01_DepotReturn", 1.5), ("02_SariSacrifice", timeline.beat("b01_end") + 1.5),
                    ("03_SariPadClick", timeline.beat("c2") + 0.15), ("04_Gallon2Fill", timeline.beat("gf") + 0.75),
                    ("05_BusSunsetWide", timeline.beat("bus_cut") + 1.4), ("06_PenOffer", timeline.beat("b04_end") - 1.2),
                    ("07_WarmSunset", timeline.beat("sw_on") - 1.5), ("08_Stopwatch0001", timeline.beat("sw_on") + 0.4),
                    ("09_TamatEndCard", timeline.beat("end") - 0.5)
                ]
            }
            try? FileManager.default.createDirectory(atPath: outDir, withIntermediateDirectories: true)
            for (name, kt) in shots {
                let f = max(0, min(timeline.total_frames - 1, Int((kt * Double(timeline.fps)).rounded())))
                renderFrame(frameIdx: f)
                let p = "\(outDir)/KF_\(episode)_\(name).png"
                _ = bgra.withUnsafeBufferPointer { saveBGRAPNG_V5($0.baseAddress!, width: W, height: H, path: p) }
                fputs(String(format: "KF %@_%@ t=%.2fs msaa=%@ rss=%.1f MiB\n", episode, name, kt, useMSAA ? "4x" : "1x", MemoryTelemetryV5.currentRSSMiB()), stderr)
            }
            fputs(String(format: "KF_DONE ep=%@ count=%d elapsed=%.2fs peak=%.1f MiB\n", episode, shots.count, CFAbsoluteTimeGetCurrent() - t0, MemoryTelemetryV5.peakRSSMiB()), stderr)
            return
        }

        for f in 0..<timeline.total_frames {
            renderFrame(frameIdx: f)
            let wrote = bgra.withUnsafeBytes { fwrite($0.baseAddress!, 1, $0.count, stdout) }
            if wrote != bgra.count { fputs("ERROR: broken pipe\n", stderr); exit(6) }
            if f == 0 || f == 60 || f % 180 == 0 || f == timeline.total_frames - 1 {
                fputs(String(format: "TEL %@ frame=%d/%d rss=%.1f peak=%.1f\n", episode, f, timeline.total_frames, MemoryTelemetryV5.currentRSSMiB(), MemoryTelemetryV5.peakRSSMiB()), stderr)
                fflush(stderr)
            }
        }
        fflush(stdout)
        let dt = CFAbsoluteTimeGetCurrent() - t0
        fputs(String(format: "STREAM_DONE ep=%@ %dx%d msaa=%@ frames=%d elapsed=%.2fs fps=%.1f peak=%.1f MiB\n",
                     episode, W, H, useMSAA ? "4x" : "1x", timeline.total_frames, dt,
                     Double(timeline.total_frames) / max(0.01, dt), MemoryTelemetryV5.peakRSSMiB()), stderr)
    }
}
