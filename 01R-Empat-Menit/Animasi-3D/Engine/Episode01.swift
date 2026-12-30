import Foundation
import SceneKit
import CoreGraphics
import Darwin

// MARK: - Episode 01 · Rekor (54.0s, 6 Scenes)

final class Episode01Director: EpisodeDirector {
    let episodeNumber: Int = 1
    let title: String = "Rekor"
    let duration: Double = 54.0

    let keyframeTimes: [(name: String, time: Double)] = [
        ("E01_S01_Rekor", 2.5),
        ("E01_S02_Loket", 14.5),
        ("E01_S03_Pelat", 19.5),
        ("E01_S04_Air", 27.8),
        ("E01_S05_Mbak", 37.5),
        ("E01_S06_PulpenJatuh", 51.8)
    ]

    // MARK: - Dialogue Lip-Sync Windows (Synced to E01/ID.srt; VO & Recording Excluded!)

    private static let sariOnScreenDialogue: [(start: Double, end: Double, energy: Double)] = [
        (0.10, 3.80, 0.78),   // "Kamu kalau lupa aku, berapa lama naksir lagi?"
        (5.50, 6.90, 0.85),   // "Itu rekor kamu."
        (10.70, 12.70, 0.65), // "Mau aku yang mulai?"
        (17.20, 20.50, 0.68), // "Kalau aku berangkat, kamu makan sama siapa?"
        (23.40, 25.10, 0.72), // "Nah, makanya."
        (37.50, 40.30, 0.78)  // "Pulpen? Nih, udah kusiapin."
        // Note: 26.30-29.60 & 30.00-34.30 are Sari VO -> lips stay closed!
    ]

    private static let bimaOnScreenDialogue: [(start: Double, end: Double, energy: Double)] = [
        (4.00, 5.40, 0.76),   // "Empat menit."
        (7.20, 10.40, 0.64),  // "Kalau hari ini aku nggak nyamperin kamu…"
        (13.00, 16.50, 0.62), // "Naik bus aja, Ri. Nggak usah nunggu aku."
        (20.80, 23.10, 0.62), // "Biasanya juga sama kamu."
        (35.20, 35.80, 0.56), // "Mbak…"
        (36.25, 37.30, 0.60), // "…Sari, ya?"
        (40.70, 44.60, 0.64), // "Saya disuruh muterin ini buat Mbak."
        // Note: 45.10-47.30 & 48.00-50.20 are Bima's morning voice memo -> lips STAY COMPLETELY CLOSED!
        (50.60, 51.20, 0.54), // "Maaf…"
        (51.65, 53.50, 0.58)  // "…kita pacaran?"
    ]

    // Deterministic emotional blink schedules (explicitly avoiding all 6 keyframe timestamps!)
    private static let sariBlinks: [Double] = [
        1.35, 5.10, 9.20, 12.60, 16.40, 21.15, 25.55, 33.10, 36.20, 41.20, 46.40, 49.05, 53.30
    ]

    private static let bimaBlinks: [Double] = [
        1.90, 6.10, 11.40, 15.80, 18.60, 22.80, 33.80, 35.90, 40.40, 44.20, 47.60, 50.35
    ]

    init() {}

    // MARK: - Main Frame Update

    func update(
        sceneTime rawT: Double,
        world: WorldSets,
        sari: CharacterRig,
        bima: CharacterRig,
        camera: SCNNode,
        textures: TextureBank,
        overlayBadge: inout String?
    ) {
        let t = clamp(rawT, 0.0, duration)
        overlayBadge = nil

        world.resetPropsForFrame()
        world.setEnvironment(
            busMode: false,
            timeOfDay: .morning,
            textures: textures,
            busScrollOffset: 0.0
        )

        // Default world mechanism states (overridden per scene below)
        world.setCopperPlatePress(0.0)
        world.setLatchAngle(t >= 8.0 ? 1.42 : 0.0)
        world.updateWater(flow: 0.0, time: t)

        var sariPose = baseSariPose(at: t)
        var bimaPose = baseBimaPose(at: t)
        var camSpec = CameraSpec(position: v3(0, 1.48, 3.95), target: v3(0, 1.42, 0.04))

        if t < 7.0 {
            choreographScene01(
                t: t, world: world, textures: textures,
                sariPose: &sariPose, bimaPose: &bimaPose, camSpec: &camSpec
            )
        } else if t < 17.0 {
            choreographScene02(
                t: t, world: world, textures: textures,
                sariPose: &sariPose, bimaPose: &bimaPose, camSpec: &camSpec
            )
        } else if t < 26.0 {
            choreographScene03(
                t: t, world: world, textures: textures,
                sariPose: &sariPose, bimaPose: &bimaPose, camSpec: &camSpec
            )
        } else if t < 35.0 {
            choreographScene04(
                t: t, world: world, textures: textures,
                sariPose: &sariPose, bimaPose: &bimaPose, camSpec: &camSpec
            )
        } else if t < 45.0 {
            choreographScene05(
                t: t, world: world, textures: textures,
                sariPose: &sariPose, bimaPose: &bimaPose, camSpec: &camSpec,
                overlayBadge: &overlayBadge
            )
        } else {
            choreographScene06(
                t: t, world: world, textures: textures,
                sariPose: &sariPose, bimaPose: &bimaPose, camSpec: &camSpec
            )
        }

        // Pass 1: apply character body & head transforms so worldEyePosition() & hand sockets are exact
        sari.apply(pose: sariPose)
        bima.apply(pose: bimaPose)

        // Pass 1.5 (Fix #1): In Scene 03A (17.0..<21.5s), lock Bima's flat right palm dead-center onto copperPlateWorldPos
        if t >= 17.0 && t < 21.5 {
            let plateHold = smoothstep(17.10, 17.70, t)
            let plateDepth = smoothstep(17.15, 17.75, t) * 0.005
            let platePos = WorldSets.copperPlateWorldPos
            let hoverY = (1.0 - plateHold) * 0.075
            let plateTarget = v3(
                Double(platePos.x) + 0.006,
                Double(platePos.y) + 0.007 - plateDepth + hoverY,
                Double(platePos.z) + 0.004
            )
            let actualHand = bima.worldRightHandPosition()
            let delta = subV3(plateTarget, actualHand)
            bimaPose.position = addV3(bimaPose.position, delta)
            bima.apply(pose: bimaPose)
        }

        // Pass 2: anchor all hand-held props to exact world hand sockets & finalize hand-anchored cameras
        anchorHandHeldPropsAndCameras(
            t: t,
            world: world,
            sari: sari,
            bima: bima,
            sariPose: sariPose,
            camSpec: &camSpec
        )

        // Pass 3: refine mutual eye-contact gaze targets using exact world eye & prop positions
        let sariEyes = sari.worldEyePosition()
        let bimaEyes = bima.worldEyePosition()
        refineEyeTargets(
            t: t,
            sariEyes: sariEyes,
            bimaEyes: bimaEyes,
            world: world,
            sariPose: &sariPose,
            bimaPose: &bimaPose
        )
        sari.apply(pose: sariPose)
        bima.apply(pose: bimaPose)

        applyCamera(camera, spec: camSpec)
    }

    // MARK: - Scene 01 (0.0..<7.0s · P01-03 · 65mm · "Rekor")

    private func choreographScene01(
        t: Double,
        world: WorldSets,
        textures: TextureBank,
        sariPose: inout CharacterPose,
        bimaPose: inout CharacterPose,
        camSpec: inout CameraSpec
    ) {
        // Yellow jerrycan with cap & braided red string resting between them on the counter
        world.setJerrycan(
            position: v3(0.14, WorldSets.counterTopY, 0.14),
            yawDeg: -16.0,
            showCap: true,
            showRedString: true,
            visible: true
        )

        // Chrome stopwatch held up clearly by Sari at 00:00 (playful crown tap at 0.45..0.72s)
        let tapClick = (t >= 0.45 && t <= 0.72)
        world.updateStopwatch(seconds: 0.0, running: false, pressed: tapClick, textures: textures)
        let watchBob = sin(t * 2.1) * 0.008 + (tapClick ? -0.006 : 0.0)
        world.stopwatchNode.isHidden = false
        world.stopwatchNode.position = v3(-0.15, 1.19 + watchBob, 0.22)
        orientFlatPropTowardCamera(world.stopwatchNode, pitchDeg: -10.0, yawDeg: 8.0, rollDeg: 4.0)

        // Loose orange thread near Sari's right shoulder patch as Bima's fingers brush it
        let brushPhase = smoothstep(0.4, 2.8, t) * (1.0 - smoothstep(3.4, 4.6, t))
        world.looseThreadNode.isHidden = false
        world.looseThreadNode.position = v3(-0.39 + brushPhase * 0.015, 1.24 + brushPhase * 0.008, 0.21)
        world.looseThreadNode.eulerAngles = v3(0.08, 0.12, -0.25 + brushPhase * 0.35)

        // Sari: mischievous teasing smile, laughing brightly on "Itu rekor kamu." (5.5..6.9s)
        let laughPeak = smoothstep(5.3, 6.1, t)
        sariPose.position = v3(-0.46, 0.0, 0.04)
        sariPose.yawDeg = 82.0
        sariPose.torsoPitchDeg = 4.2 + sin(t * 1.4) * 0.8
        sariPose.torsoRollDeg = -2.2 + laughPeak * 2.8
        sariPose.headYawDeg = -4.0 + sin(t * 1.1) * 2.2
        sariPose.headPitchDeg = 3.5 + laughPeak * 3.0
        sariPose.headRollDeg = -5.5 + laughPeak * 3.5
        sariPose.smile = lerp(0.68, 0.92, laughPeak)
        sariPose.browLift = 0.24 + laughPeak * 0.16
        sariPose.browTilt = -0.14
        sariPose.rightArm = ArmPose(
            shoulderPitch: 0.74 + watchBob * 1.4,
            shoulderRoll: 0.10,
            shoulderYaw: 0.14,
            elbowBend: 1.38,
            forearmTwist: -0.25,
            wristPitch: 0.14,
            wristYaw: 0.06,
            fingerCurl: 0.64,
            thumbCurl: tapClick ? 0.52 : 0.28
        )
        sariPose.leftArm = ArmPose(
            shoulderPitch: 0.36,
            shoulderRoll: 0.08,
            shoulderYaw: 0.0,
            elbowBend: 0.92,
            forearmTwist: 0.10,
            wristPitch: -0.12,
            wristYaw: 0.0,
            fingerCurl: 0.30,
            thumbCurl: 0.22
        )

        // Bima: proud goofy grin on "Empat menit." (4.0..5.4s), reaching to brush loose thread early
        let proudPeak = smoothstep(3.7, 4.35, t) * (1.0 - 0.25 * smoothstep(5.6, 6.8, t))
        let reachBlend = 1.0 - smoothstep(3.4, 4.4, t)
        bimaPose.position = v3(0.46, 0.0, 0.04)
        bimaPose.yawDeg = -82.0
        bimaPose.torsoPitchDeg = 5.0 * reachBlend + 1.5
        bimaPose.torsoRollDeg = 2.0 * proudPeak
        bimaPose.headYawDeg = 4.0 - proudPeak * 2.5
        bimaPose.headPitchDeg = -2.0 * reachBlend + 4.5 * proudPeak
        bimaPose.headRollDeg = 3.0 * proudPeak
        bimaPose.smile = lerp(0.46, 0.88, proudPeak)
        bimaPose.browLift = 0.12 + proudPeak * 0.28
        bimaPose.browTilt = -0.06
        bimaPose.showPocketEnvelope = true
        bimaPose.leftArm = ArmPose(
            shoulderPitch: lerp(0.32, 0.88, reachBlend),
            shoulderRoll: lerp(0.08, 0.16, reachBlend),
            shoulderYaw: lerp(0.0, -0.22, reachBlend),
            elbowBend: lerp(0.75, 0.56, reachBlend),
            forearmTwist: 0.20 * reachBlend,
            wristPitch: -0.08 * reachBlend,
            wristYaw: 0.0,
            fingerCurl: lerp(0.34, 0.20, reachBlend),
            thumbCurl: lerp(0.26, 0.42, reachBlend)
        )
        bimaPose.rightArm = ArmPose(
            shoulderPitch: 0.24,
            shoulderRoll: 0.08,
            shoulderYaw: 0.0,
            elbowBend: 0.65,
            forearmTwist: 0.0,
            wristPitch: 0.0,
            wristYaw: 0.0,
            fingerCurl: 0.28,
            thumbCurl: 0.22
        )

        // Camera (65mm): 0-4s tight portrait favoring Sari, stopwatch & jerrycan -> 4-7s widens smoothly to intimate two-shot
        let widen = smootherstep(3.75, 5.10, t)
        let drift = clamp01(t / 3.8)
        let portraitPos = v3(lerp(-0.12, -0.08, drift), lerp(1.45, 1.47, drift), lerp(3.56, 3.44, drift))
        let portraitTgt = v3(lerp(-0.19, -0.17, drift), lerp(1.38, 1.40, drift), 0.10)

        let twoShotDrift = smoothstep(5.0, 7.0, t)
        let twoShotPos = v3(lerp(0.04, 0.00, twoShotDrift), 1.52, lerp(5.88, 5.76, twoShotDrift))
        let twoShotTgt = v3(lerp(0.04, 0.00, twoShotDrift), 1.46, 0.06)

        let camPos = lerpV3(portraitPos, twoShotPos, widen)
        let camTgt = lerpV3(portraitTgt, twoShotTgt, widen)
        camSpec = CameraSpec(
            position: camPos,
            target: camTgt,
            focalLengthMM: 65.0,
            focusDistance: distV3(camPos, camTgt),
            fStop: lerp(2.2, 2.8, widen),
            rollDeg: lerp(-0.6, 0.0, widen),
            exposureOffset: 0.04,
            vignette: 0.24,
            bloom: 0.24,
            saturation: 1.07,
            contrast: 0.08
        )
    }

    // MARK: - Scene 02 (7.0..<17.0s · P04-06 · 40mm · Latch, Rules, Bus Board & Master)

    private func choreographScene02(
        t: Double,
        world: WorldSets,
        textures: TextureBank,
        sariPose: inout CharacterPose,
        bimaPose: inout CharacterPose,
        camSpec: inout CameraSpec
    ) {
        // Under-counter tarnished brass latch flicks open cleanly at 7.45..8.05s
        let latchOpen = smootherstep(7.45, 8.05, t)
        let latchBounce = (t > 8.00 && t < 8.22) ? sin((t - 8.00) / 0.22 * Double.pi) * 0.06 : 0.0
        world.setLatchAngle(latchOpen * 1.42 + latchBounce)

        // Yellow jerrycan with cap & braided red string on counter
        world.setJerrycan(
            position: v3(0.14, WorldSets.counterTopY, 0.14),
            yawDeg: -18.0,
            showCap: true,
            showRedString: true,
            visible: true
        )

        // Stopwatch rests quietly near Sari's left hand at counter height during master shot
        world.updateStopwatch(seconds: 0.0, running: false, pressed: false, textures: textures)
        if t >= 12.4 {
            world.stopwatchNode.isHidden = false
            world.stopwatchNode.position = v3(-0.20, 1.04, 0.18)
            orientFlatPropTowardCamera(world.stopwatchNode, pitchDeg: -38.0, yawDeg: 14.0, rollDeg: 0.0)
        }

        // Sari: flicks latch (7.0..8.6s), then pretends not afraid -> softens as Bima urges her to take the bus
        let flickReach = 1.0 - smootherstep(8.2, 9.2, t)
        let flickWrist = smootherstep(7.42, 8.02, t) * flickReach
        let sober = smoothstep(12.8, 15.8, t)
        sariPose.position = v3(-0.46, 0.0, 0.04)
        sariPose.yawDeg = 82.0
        sariPose.torsoPitchDeg = 6.5 * flickReach + 2.0 * (1.0 - flickReach)
        sariPose.headYawDeg = -2.0
        sariPose.headPitchDeg = -10.0 * flickReach + lerp(2.0, -1.5, sober) * (1.0 - flickReach)
        sariPose.headRollDeg = lerp(-2.5, 1.5, sober)
        sariPose.smile = lerp(0.30, 0.04, sober)
        sariPose.browLift = lerp(0.10, 0.16, sober)
        sariPose.browTilt = lerp(0.05, 0.28, sober)
        sariPose.rightArm = ArmPose(
            shoulderPitch: lerp(0.32, 0.42, flickReach),
            shoulderRoll: lerp(0.06, 0.10, flickReach),
            shoulderYaw: lerp(0.05, 0.16, flickReach),
            elbowBend: lerp(0.88, 0.56, flickReach),
            forearmTwist: lerp(-0.10, 0.25, flickReach),
            wristPitch: lerp(-0.14, -0.22 + flickWrist * 0.52, flickReach),
            wristYaw: 0.0,
            fingerCurl: lerp(0.45, 0.26 - flickWrist * 0.12, flickReach),
            thumbCurl: 0.24
        )
        sariPose.leftArm = ArmPose(
            shoulderPitch: 0.34,
            shoulderRoll: 0.06,
            shoulderYaw: 0.08,
            elbowBend: 0.92,
            forearmTwist: 0.0,
            wristPitch: -0.06,
            wristYaw: 0.0,
            fingerCurl: 0.38,
            thumbCurl: 0.26
        )

        // Bima: fingers rest lightly over the manila envelope tucked in his chest pocket
        let pocketTouch = smoothstep(11.5, 13.0, t)
        let fingerRub = sin(t * 3.4) * 0.04 * pocketTouch
        bimaPose.position = v3(0.46, 0.0, 0.04)
        bimaPose.yawDeg = -82.0
        bimaPose.torsoPitchDeg = 1.8
        bimaPose.headYawDeg = 2.0
        bimaPose.headPitchDeg = lerp(0.0, -2.0, pocketTouch)
        bimaPose.headRollDeg = -2.0 * pocketTouch
        bimaPose.smile = lerp(0.18, 0.06, pocketTouch)
        bimaPose.browLift = 0.08
        bimaPose.browTilt = lerp(0.10, 0.32, pocketTouch)
        bimaPose.showPocketEnvelope = true
        bimaPose.leftArm = ArmPose(
            shoulderPitch: lerp(0.24, 0.28, pocketTouch),
            shoulderRoll: lerp(0.06, -0.02, pocketTouch),
            shoulderYaw: lerp(0.0, -0.34, pocketTouch),
            elbowBend: lerp(0.68, 2.08, pocketTouch),
            forearmTwist: 0.28 * pocketTouch,
            wristPitch: 0.16 * pocketTouch + fingerRub,
            wristYaw: 0.0,
            fingerCurl: lerp(0.32, 0.18 + fingerRub * 0.6, pocketTouch),
            thumbCurl: 0.22
        )
        bimaPose.rightArm = ArmPose(
            shoulderPitch: 0.20,
            shoulderRoll: 0.07,
            shoulderYaw: 0.0,
            elbowBend: 0.56,
            forearmTwist: 0.0,
            wristPitch: 0.0,
            wristYaw: 0.0,
            fingerCurl: 0.30,
            thumbCurl: 0.24
        )

        // Shot 2A (7.0..10.0s): Low close insert of brass latch -> lock onto boardRulesNode (2s readable hold)
        if t < 10.0 {
            let latchPos = WorldSets.latchWorldPos
            let rulesInfo = boardCenterAndNormal(world.boardRulesNode)
            let distForBoard = clamp(rulesInfo.width / (0.3375 * 0.72), 1.10, 2.20)

            let latchCam = v3(Double(latchPos.x) + 0.04, Double(latchPos.y) - 0.14, Double(latchPos.z) + 1.04)
            let latchTgt = v3(Double(latchPos.x), Double(latchPos.y) + 0.02, Double(latchPos.z))

            let holdDrift = smoothstep(8.55, 10.0, t) * 0.04
            let rulesDist = distForBoard - holdDrift
            let rcx = Double(rulesInfo.center.x) + Double(rulesInfo.normal.x) * rulesDist
            let rcy = Double(rulesInfo.center.y) + Double(rulesInfo.normal.y) * rulesDist - 0.03
            let rcz = Double(rulesInfo.center.z) + Double(rulesInfo.normal.z) * rulesDist
            let rulesCam = v3(rcx, rcy, rcz)
            let rulesTgt = rulesInfo.center

            let tiltUp = smootherstep(8.05, 8.55, t)
            let camPos = lerpV3(latchCam, rulesCam, tiltUp)
            let camTgt = lerpV3(latchTgt, rulesTgt, tiltUp)

            camSpec = CameraSpec(
                position: camPos,
                target: camTgt,
                focalLengthMM: 40.0,
                focusDistance: distV3(camPos, camTgt),
                fStop: 2.8,
                rollDeg: 0.0,
                exposureOffset: 0.02,
                vignette: 0.26,
                bloom: 0.20,
                saturation: 1.05,
                contrast: 0.10
            )
            return
        }

        // Shot 2B (10.0..12.5s): Crisp 2.5s hold on boardBusNode with salt flats & distant bus behind
        if t < 12.5 {
            let busInfo = boardCenterAndNormal(world.boardBusNode)
            let distForBoard = clamp(busInfo.width / (0.3375 * 0.68), 1.18, 2.22)
            let u = clamp01((t - 10.0) / 2.5)
            let busDist = distForBoard - u * 0.06
            // Slight inward lateral offset so sightline grazes past board toward salt flats & distant bus
            let sideNudge = Double(busInfo.center.x) >= 0.0 ? -0.14 : 0.14
            let bcx = Double(busInfo.center.x) + Double(busInfo.normal.x) * busDist + sideNudge
            let bcy = Double(busInfo.center.y) + Double(busInfo.normal.y) * busDist - 0.03
            let bcz = Double(busInfo.center.z) + Double(busInfo.normal.z) * busDist
            let camPos = v3(bcx, bcy, bcz)
            let btx = Double(busInfo.center.x) + sideNudge * 0.22
            let camTgt = v3(btx, Double(busInfo.center.y), Double(busInfo.center.z))

            camSpec = CameraSpec(
                position: camPos,
                target: camTgt,
                focalLengthMM: 40.0,
                focusDistance: distV3(camPos, busInfo.center),
                fStop: 2.8,
                rollDeg: 0.0,
                exposureOffset: 0.04,
                vignette: 0.24,
                bloom: 0.24,
                saturation: 1.06,
                contrast: 0.09
            )
            return
        }

        // Shot 2C (12.5..17.0s, Keyframe E01_S02_Loket at 14.5s): 40mm symmetrical kiosk doorway master!
        let masterU = clamp01((t - 12.5) / 4.5)
        let camPos = v3(0.0, 1.48, lerp(4.02, 3.84, masterU))
        let camTgt = v3(0.0, 1.44, 0.04)
        camSpec = CameraSpec(
            position: camPos,
            target: camTgt,
            focalLengthMM: 40.0,
            focusDistance: distV3(camPos, camTgt),
            fStop: 3.2,
            rollDeg: 0.0,
            exposureOffset: 0.04,
            vignette: 0.26,
            bloom: 0.24,
            saturation: 1.06,
            contrast: 0.08
        )
    }

    // MARK: - Scene 03 (17.0..<26.0s · P07-09 · 85mm · Copper Plate, Eye Contact & First Drop)

    private func choreographScene03(
        t: Double,
        world: WorldSets,
        textures: TextureBank,
        sariPose: inout CharacterPose,
        bimaPose: inout CharacterPose,
        camSpec: inout CameraSpec
    ) {
        // Latch stays open; capless yellow jerrycan with braided red string now sits under the brass tap
        world.setLatchAngle(1.42)
        world.setJerrycan(
            position: WorldSets.jerrycanUnderTapPos,
            yawDeg: -22.0,
            showCap: false,
            showRedString: true,
            visible: true
        )

        // Copper plate pressure + two-click dips at 24.7s and 25.0s
        let basePress = smoothstep(17.15, 17.75, t) * 0.005
        let click1 = gaussianPulse(t, center: 24.72, width: 0.055) * 0.0065
        let click2 = gaussianPulse(t, center: 25.02, width: 0.055) * 0.0075
        let postLatch = smoothstep(25.00, 25.12, t) * 0.0045
        world.setCopperPlatePress(basePress + click1 + click2 + postLatch)

        // At 25.6s water drops from aged brass tap & Sari's thumb clicks stopwatch START
        let waterFlow = smoothstep(25.56, 25.95, t)
        world.updateWater(flow: waterFlow, time: t)

        let thumbPress = (t >= 25.62 && t <= 25.84)
        let swRunning = (t >= 25.64)
        let swSeconds = swRunning ? max(0.0, t - 25.64) : 0.0
        world.updateStopwatch(seconds: swSeconds, running: swRunning, pressed: thumbPress, textures: textures)

        if t >= 25.4 {
            world.stopwatchNode.isHidden = false
            world.stopwatchNode.position = v3(0.08, 1.13 + (thumbPress ? -0.005 : 0.0), 0.16)
            orientFlatPropTowardCamera(world.stopwatchNode, pitchDeg: -8.0, yawDeg: -6.0, rollDeg: 2.0)
        }

        // Bima presses his terracotta-sleeved right hand FLAT & DEAD-CENTER onto the 4-screw oxidized copper plate
        let isPlateClose = (t < 21.5)
        let plateHold = smoothstep(17.10, 17.70, t)
        let twoClickDip = (click1 + click2) * 2.4
        let realizeSoft = smoothstep(21.2, 23.2, t)

        bimaPose.position = isPlateClose ? v3(0.42, 0.0, 0.06) : v3(0.42, 0.0, 0.05)
        bimaPose.yawDeg = isPlateClose ? -84.0 : -82.0
        bimaPose.torsoPitchDeg = isPlateClose ? lerp(4.0, 6.0, plateHold) : 7.0
        bimaPose.torsoRollDeg = -1.0
        bimaPose.headYawDeg = isPlateClose ? 4.0 : 2.0
        bimaPose.headPitchDeg = isPlateClose ? -8.0 : lerp(0.5, -1.5, realizeSoft)
        bimaPose.smile = lerp(0.24, 0.05, realizeSoft)
        bimaPose.browLift = 0.08 + realizeSoft * 0.12
        bimaPose.browTilt = 0.16 + realizeSoft * 0.22
        bimaPose.showPocketEnvelope = true
        // Pronated horizontal flat palm (+forearmTwist = 1.56 turns inner palm straight down onto copper plate;
        // shoulderPitch + elbowBend + wristPitch - torsoPitchRad ≈ 1.57 rad keeps palm dead-parallel to counter!)
        bimaPose.rightArm = ArmPose(
            shoulderPitch: lerp(0.68, 0.88, plateHold) - twoClickDip,
            shoulderRoll: 0.05,
            shoulderYaw: 0.04,
            elbowBend: lerp(0.76, 0.68, plateHold) + twoClickDip,
            forearmTwist: lerp(0.95, 1.56, plateHold),
            wristPitch: lerp(-0.08, 0.12, plateHold),
            wristYaw: 0.0,
            fingerCurl: lerp(0.20, 0.03, plateHold),
            thumbCurl: lerp(0.18, 0.06, plateHold)
        )
        bimaPose.leftArm = ArmPose(
            shoulderPitch: isPlateClose ? 0.10 : 0.28,
            shoulderRoll: 0.05,
            shoulderYaw: 0.0,
            elbowBend: isPlateClose ? 0.42 : 0.72,
            forearmTwist: 0.0,
            wristPitch: 0.0,
            wristYaw: 0.0,
            fingerCurl: 0.28,
            thumbCurl: 0.22
        )

        // Sari: hides fear behind brave weekly smile; keeps hands clear of plate macro during 17..21.5s
        let braveSmile = smoothstep(23.1, 24.4, t)
        let isTriggerBeat = (t >= 25.4)
        sariPose.position = isPlateClose ? v3(-0.56, 0.0, 0.04) : v3(-0.44, 0.0, 0.04)
        sariPose.yawDeg = 82.0
        sariPose.torsoPitchDeg = isPlateClose ? 2.0 : 6.0
        sariPose.torsoRollDeg = -1.5
        sariPose.headYawDeg = -2.0
        sariPose.headPitchDeg = lerp(1.5, 3.0, braveSmile)
        sariPose.headRollDeg = lerp(-2.0, -4.5, braveSmile)
        sariPose.smile = lerp(0.32, 0.56, braveSmile)
        sariPose.browLift = 0.14 + braveSmile * 0.12
        sariPose.browTilt = lerp(0.22, 0.14, braveSmile)
        sariPose.rightArm = ArmPose(
            shoulderPitch: isPlateClose ? 0.12 : (isTriggerBeat ? 0.78 : 0.42),
            shoulderRoll: 0.06,
            shoulderYaw: isTriggerBeat ? 0.24 : 0.06,
            elbowBend: isPlateClose ? 0.45 : (isTriggerBeat ? 1.10 : 0.94),
            forearmTwist: -0.18,
            wristPitch: 0.10,
            wristYaw: 0.0,
            fingerCurl: 0.62,
            thumbCurl: thumbPress ? 0.55 : 0.26
        )
        sariPose.leftArm = ArmPose(
            shoulderPitch: isPlateClose ? 0.10 : 0.34,
            shoulderRoll: 0.06,
            shoulderYaw: 0.04,
            elbowBend: isPlateClose ? 0.42 : 0.86,
            forearmTwist: 0.12,
            wristPitch: -0.18,
            wristYaw: 0.0,
            fingerCurl: 0.22,
            thumbCurl: 0.18
        )

        // Shot 3A (17.0..21.5s, Keyframe E01_S03_Pelat at 19.5s): 85mm high-angle macro of Bima's flat hand on copper plate
        if t < 21.5 {
            let u = clamp01((t - 17.0) / 4.5)
            let platePos = WorldSets.copperPlateWorldPos
            let cx = Double(platePos.x) - lerp(0.06, 0.03, u)
            let cy = Double(platePos.y) + lerp(0.88, 0.80, u)
            let cz = Double(platePos.z) + lerp(1.70, 1.58, u)
            let camPos = v3(cx, cy, cz)
            let camTgt = v3(Double(platePos.x) + 0.03, Double(platePos.y) + 0.015, Double(platePos.z))
            camSpec = CameraSpec(
                position: camPos,
                target: camTgt,
                focalLengthMM: 85.0,
                focusDistance: distV3(camPos, platePos),
                fStop: 2.4,
                rollDeg: -1.0,
                exposureOffset: 0.02,
                vignette: 0.28,
                bloom: 0.22,
                saturation: 1.07,
                contrast: 0.11
            )
            return
        }

        // Shot 3B (21.5..25.4s): Intimate 85mm eye-contact hold — Sari & Bima looking straight into each other's eyes
        if t < 25.4 {
            let u = clamp01((t - 21.5) / 3.9)
            let camPos = v3(0.0, 1.56, lerp(6.72, 6.28, u))
            let camTgt = v3(0.0, 1.53, 0.06)
            camSpec = CameraSpec(
                position: camPos,
                target: camTgt,
                focalLengthMM: 85.0,
                focusDistance: distV3(camPos, camTgt),
                fStop: 2.2,
                rollDeg: 0.0,
                exposureOffset: 0.05,
                vignette: 0.28,
                bloom: 0.25,
                saturation: 1.06,
                contrast: 0.09
            )
            return
        }

        // Shot 3C (25.4..26.0s): Crisp 85mm insert catching first water drop & Sari's thumb clicking stopwatch START
        let u = clamp01((t - 25.4) / 0.6)
        let camPos = v3(0.18, lerp(1.22, 1.20, u), lerp(2.36, 2.26, u))
        let camTgt = v3(0.18, 1.16, 0.09)
        camSpec = CameraSpec(
            position: camPos,
            target: camTgt,
            focalLengthMM: 85.0,
            focusDistance: distV3(camPos, camTgt),
            fStop: 2.2,
            rollDeg: 0.0,
            exposureOffset: 0.06,
            vignette: 0.24,
            bloom: 0.30,
            saturation: 1.08,
            contrast: 0.10
        )
    }

    // MARK: - Scene 04 (26.0..<35.0s · P10 · 90mm · Water Pour, Stopwatch Jump & Bench Envelope)

    private func choreographScene04(
        t: Double,
        world: WorldSets,
        textures: TextureBank,
        sariPose: inout CharacterPose,
        bimaPose: inout CharacterPose,
        camSpec: inout CameraSpec
    ) {
        // Shot 4A (26.0..29.5s, Keyframe E01_S04_Air at 27.8s): 90mm luminous macro of water pouring into capless jerrycan
        if t < 29.5 {
            world.setLatchAngle(1.42)
            world.setJerrycan(
                position: WorldSets.jerrycanUnderTapPos,
                yawDeg: -22.0,
                showCap: false,
                showRedString: true,
                visible: true
            )
            world.updateWater(flow: 1.0, time: t)
            world.updateStopwatch(seconds: max(0.0, t - 25.64), running: true, pressed: false, textures: textures)

            // Keep characters stationed softly at kiosk out of the macro cone
            sariPose.position = v3(-0.52, 0.0, 0.04)
            sariPose.yawDeg = 78.0
            sariPose.smile = 0.28
            bimaPose.position = v3(0.56, 0.0, 0.04)
            bimaPose.yawDeg = -78.0
            bimaPose.smile = 0.08

            let u = clamp01((t - 26.0) / 3.5)
            let spout = WorldSets.faucetSpoutWorldPos
            let camPos = v3(
                Double(spout.x) - lerp(0.15, 0.11, u),
                lerp(1.20, 1.14, u),
                Double(spout.z) + lerp(2.28, 2.16, u)
            )
            let camTgt = v3(Double(spout.x) - 0.01, lerp(1.13, 1.09, u), Double(spout.z))
            camSpec = CameraSpec(
                position: camPos,
                target: camTgt,
                focalLengthMM: 90.0,
                focusDistance: distV3(camPos, v3(Double(spout.x), 1.12, Double(spout.z))),
                fStop: 2.0,
                rollDeg: 0.0,
                exposureOffset: 0.08,
                vignette: 0.24,
                bloom: 0.34,
                saturation: 1.09,
                contrast: 0.09
            )
            return
        }

        // Shot 4B (29.5..32.0s): 90mm hero insert of chrome stopwatch jumping 00:01 -> crisp cut at 30.5s to 03:58, 03:59
        if t < 32.0 {
            let afterCut = (t >= 30.5)
            let swSec: Double = afterCut
                ? (238.0 + (t - 30.5) * 0.90)      // 03:58 -> 03:59 ticking!
                : (1.0 + (t - 29.5) * 0.85)        // 00:01 right before the jump cut
            world.updateStopwatch(seconds: swSec, running: true, pressed: false, textures: textures)
            world.updateWater(flow: afterCut ? 0.0 : 0.8, time: t)
            world.setJerrycan(
                position: WorldSets.jerrycanUnderTapPos,
                yawDeg: -22.0,
                showCap: afterCut,
                showRedString: true,
                visible: !afterCut
            )

            // Hide characters from obstructing the crisp isolated stopwatch hero insert
            sariPose.visible = false
            bimaPose.visible = false

            let watchPos = v3(-0.22, 1.18, 1.24)
            world.stopwatchNode.isHidden = false
            world.stopwatchNode.position = watchPos
            orientFlatPropTowardCamera(
                world.stopwatchNode,
                pitchDeg: afterCut ? -4.0 : -10.0,
                yawDeg: afterCut ? -4.0 : 5.0,
                rollDeg: afterCut ? -2.0 : 3.0
            )

            let (sMin, sMax) = world.stopwatchNode.boundingBox
            let swDiam = max(
                0.06,
                max(Double(sMax.x - sMin.x), max(Double(sMax.y - sMin.y), Double(sMax.z - sMin.z)))
            )
            let baseDist = clamp(swDiam / (0.15 * 0.52), 0.56, 1.18)
            let dist = afterCut ? baseDist * 0.90 : baseDist
            let subU = afterCut ? clamp01((t - 30.5) / 1.5) : clamp01((t - 29.5) / 1.0)

            let camPos = v3(
                Double(watchPos.x) + (afterCut ? -0.02 : 0.03),
                Double(watchPos.y) + (afterCut ? 0.01 : 0.03),
                Double(watchPos.z) + dist - subU * 0.03
            )
            camSpec = CameraSpec(
                position: camPos,
                target: watchPos,
                focalLengthMM: 90.0,
                focusDistance: distV3(camPos, watchPos),
                fStop: 2.2,
                rollDeg: afterCut ? -1.5 : 1.0,
                exposureOffset: 0.04,
                vignette: 0.30,
                bloom: 0.26,
                saturation: 1.04,
                contrast: 0.12
            )
            return
        }

        // Shot 4C (32.0..35.0s): Bench area (z = 2.60) — Sari waiting hopefully facing slightly away;
        // behind/beside her Bima pulls out the manila envelope ("BUKA HABIS ISI AIR")!
        let u = clamp01((t - 32.0) / 3.0)
        let swSec = lerp(239.35, 240.0, u) // monotonically continues 03:59 -> crosses 04:00 at 35.0s
        world.updateStopwatch(seconds: swSec, running: true, pressed: false, textures: textures)

        // Filled 20L yellow jerrycan (capped, red string) rests on ground beside Bima's feet
        world.setJerrycan(
            position: v3(0.95, 0.0, 2.06),
            yawDeg: -28.0,
            showCap: true,
            showRedString: true,
            visible: true
        )

        // Sari seated on bench facing slightly away with click pen ready in hand (lips CLOSED during VO!)
        sariPose.position = v3(-0.34, 0.0, 2.60)
        sariPose.seated = true
        sariPose.yawDeg = -10.0
        sariPose.torsoPitchDeg = 3.0
        sariPose.headYawDeg = -8.0 + sin(t * 0.9) * 2.0
        sariPose.headPitchDeg = 2.0
        sariPose.headRollDeg = 3.0
        sariPose.smile = 0.34
        sariPose.browLift = 0.08
        sariPose.browTilt = 0.04
        sariPose.rightArm = ArmPose(
            shoulderPitch: 0.56,
            shoulderRoll: 0.08,
            shoulderYaw: 0.12,
            elbowBend: 1.10,
            forearmTwist: -0.12,
            wristPitch: 0.12,
            wristYaw: 0.0,
            fingerCurl: 0.68,
            thumbCurl: 0.42
        )
        sariPose.leftArm = ArmPose(
            shoulderPitch: 0.44,
            shoulderRoll: 0.08,
            shoulderYaw: -0.05,
            elbowBend: 1.18,
            forearmTwist: 0.10,
            wristPitch: 0.05,
            wristYaw: 0.0,
            fingerCurl: 0.58,
            thumbCurl: 0.30
        )

        world.clickPenNode.isHidden = false
        world.clickPenNode.position = v3(-0.20, 0.80, 2.84)
        orientPenHorizontal(world.clickPenNode, pitchDeg: 8.0, yawDeg: -16.0, rollDeg: -12.0)

        world.stopwatchNode.isHidden = false
        world.stopwatchNode.position = v3(-0.48, 0.74, 2.80)
        orientFlatPropTowardCamera(world.stopwatchNode, pitchDeg: -45.0, yawDeg: -8.0, rollDeg: 0.0)

        // Bima behind-right pulls the manila envelope from his pocket and inspects "BUKA HABIS ISI AIR"
        let pullOut = smootherstep(32.25, 33.45, t)
        bimaPose.position = v3(lerp(0.66, 0.72, u), 0.0, lerp(2.06, 2.15, u))
        bimaPose.yawDeg = -34.0
        bimaPose.torsoPitchDeg = 4.0 * pullOut
        bimaPose.headYawDeg = -4.0
        bimaPose.headPitchDeg = lerp(-6.0, -18.0, pullOut)
        bimaPose.smile = 0.02
        bimaPose.browLift = -0.10
        bimaPose.browTilt = 0.12
        bimaPose.showPocketEnvelope = (t < 32.55)
        bimaPose.leftArm = ArmPose(
            shoulderPitch: lerp(0.50, 0.66, pullOut),
            shoulderRoll: 0.02,
            shoulderYaw: -0.22,
            elbowBend: lerp(1.58, 1.42, pullOut),
            forearmTwist: 0.18,
            wristPitch: 0.12,
            wristYaw: 0.0,
            fingerCurl: 0.56,
            thumbCurl: 0.40
        )
        bimaPose.rightArm = ArmPose(
            shoulderPitch: lerp(0.46, 0.70, pullOut),
            shoulderRoll: 0.02,
            shoulderYaw: 0.24,
            elbowBend: lerp(1.42, 1.36, pullOut),
            forearmTwist: -0.18,
            wristPitch: 0.10,
            wristYaw: 0.0,
            fingerCurl: 0.56,
            thumbCurl: 0.42
        )

        if t >= 32.45 {
            world.envelopeNode.isHidden = false
            world.envelopeNode.position = v3(
                lerp(0.60, 0.52, pullOut),
                lerp(1.23, 1.30, pullOut),
                lerp(2.24, 2.34, pullOut)
            )
            orientFlatPropTowardCamera(world.envelopeNode, pitchDeg: -14.0, yawDeg: -26.0, rollDeg: 5.0)
        }

        // Layered 90mm bench depth shot: rack focus smoothly from Sari waiting to Bima & envelope
        let camPos = v3(lerp(-3.36, -3.28, u), 1.32, lerp(6.12, 6.04, u))
        let camTgt = v3(0.20, 1.24, 2.35)
        let rack = smootherstep(32.5, 33.6, t)
        let dSari = distV3(camPos, v3(-0.34, 1.12, 2.60))
        let dBima = distV3(camPos, v3(0.58, 1.32, 2.28))

        camSpec = CameraSpec(
            position: camPos,
            target: camTgt,
            focalLengthMM: 90.0,
            focusDistance: lerp(dSari, dBima, rack),
            fStop: 2.2,
            rollDeg: 0.0,
            exposureOffset: 0.04,
            vignette: 0.26,
            bloom: 0.22,
            saturation: 1.05,
            contrast: 0.08
        )
    }

    // MARK: - Scene 05 (35.0..<45.0s · P11 · 65mm · One Step Further, Photo, Pen & Phone)

    private func choreographScene05(
        t: Double,
        world: WorldSets,
        textures: TextureBank,
        sariPose: inout CharacterPose,
        bimaPose: inout CharacterPose,
        camSpec: inout CameraSpec,
        overlayBadge: inout String?
    ) {
        // Stopwatch crosses 04:00 (04:00..04:10 running!)
        let swSec = 240.0 + (t - 35.0)
        world.updateStopwatch(seconds: swSec, running: true, pressed: false, textures: textures)
        let swMin = Int(swSec) / 60
        let swRem = Int(swSec) % 60
        overlayBadge = String(format: "%02d:%02d", swMin, swRem)

        // Filled yellow jerrycan sits beside Bima's distant stance
        world.setJerrycan(
            position: v3(0.96, 0.0, 2.08),
            yawDeg: -28.0,
            showCap: true,
            showRedString: true,
            visible: true
        )

        // Stopwatch rests visibly in Sari's left hand on her lap
        world.stopwatchNode.isHidden = false
        world.stopwatchNode.position = v3(-0.46, 0.72, 2.82)
        orientFlatPropTowardCamera(world.stopwatchNode, pitchDeg: -42.0, yawDeg: 6.0, rollDeg: 0.0)

        // Bima stands noticeably ONE STEP FURTHER AWAY (x = +0.72, polite warm unfamiliarity)
        bimaPose.position = v3(0.72, 0.0, 2.15)
        bimaPose.yawDeg = -52.0
        bimaPose.torsoPitchDeg = 1.5
        bimaPose.showPocketEnvelope = false

        // Sari sits at bench (z = 2.60)
        sariPose.position = v3(-0.34, 0.0, 2.60)
        sariPose.seated = true

        // Sub-beat 5A (35.0..38.0s, Keyframe E01_S05_Mbak at 37.5s): Bima flips photo & asks "Mbak… Sari, ya?"
        if t < 38.0 {
            let u = clamp01((t - 35.0) / 3.0)
            let photoFlip = smootherstep(35.05, 35.85, t)
            let sariTurn = smootherstep(35.4, 37.1, t)
            let penLift = smootherstep(37.2, 38.0, t)

            // Envelope in Bima's left hand, photo card ("Foto-Sari-Amplop.png") held up in right hand
            world.envelopeNode.isHidden = false
            world.envelopeNode.position = v3(0.56, 1.21, 2.32)
            orientFlatPropTowardCamera(world.envelopeNode, pitchDeg: -16.0, yawDeg: -34.0, rollDeg: 6.0)

            world.photoCardNode.isHidden = false
            world.photoCardNode.position = v3(
                lerp(0.54, 0.45, photoFlip),
                lerp(1.24, 1.33, photoFlip),
                lerp(2.33, 2.37, photoFlip)
            )
            orientFlatPropTowardCamera(
                world.photoCardNode,
                pitchDeg: -6.0,
                yawDeg: lerp(-105.0, -32.0, photoFlip),
                rollDeg: -4.0
            )

            // Click pen in Sari's right hand beginning to rise eagerly at 37.5s
            world.clickPenNode.isHidden = false
            world.clickPenNode.position = v3(
                lerp(-0.20, -0.08, penLift),
                lerp(0.82, 0.98, penLift),
                lerp(2.82, 2.70, penLift)
            )
            orientPenHorizontal(world.clickPenNode, pitchDeg: 8.0, yawDeg: -12.0, rollDeg: -10.0)

            // Sari turns toward him with practiced bright smile
            sariPose.yawDeg = lerp(16.0, 26.0, sariTurn)
            sariPose.torsoPitchDeg = 3.5
            sariPose.headYawDeg = lerp(8.0, 32.0, sariTurn)
            sariPose.headPitchDeg = lerp(1.0, 7.5, sariTurn)
            sariPose.headRollDeg = -3.0 * sariTurn
            sariPose.smile = lerp(0.32, 0.72, sariTurn)
            sariPose.browLift = 0.16 + 0.10 * sariTurn
            sariPose.browTilt = 0.06
            sariPose.rightArm = ArmPose(
                shoulderPitch: lerp(0.56, 0.86, penLift),
                shoulderRoll: 0.08,
                shoulderYaw: lerp(0.10, 0.22, penLift),
                elbowBend: lerp(1.08, 0.56, penLift),
                forearmTwist: -0.10,
                wristPitch: 0.10,
                wristYaw: 0.0,
                fingerCurl: 0.68,
                thumbCurl: 0.42
            )
            sariPose.leftArm = ArmPose(
                shoulderPitch: 0.44,
                shoulderRoll: 0.08,
                shoulderYaw: -0.05,
                elbowBend: 1.18,
                forearmTwist: 0.10,
                wristPitch: 0.04,
                wristYaw: 0.0,
                fingerCurl: 0.58,
                thumbCurl: 0.30
            )

            // Bima compares photo politely to Sari (warm polite unfamiliarity, NOT blank stare)
            let lookUpAtSari = smootherstep(35.65, 36.25, t)
            bimaPose.headYawDeg = lerp(-4.0, -14.0, lookUpAtSari)
            bimaPose.headPitchDeg = lerp(-15.0, -6.5, lookUpAtSari)
            bimaPose.headRollDeg = 2.5 * lookUpAtSari
            bimaPose.smile = 0.14
            bimaPose.browLift = 0.20
            bimaPose.browTilt = 0.12
            bimaPose.leftArm = ArmPose(
                shoulderPitch: 0.58,
                shoulderRoll: 0.01,
                shoulderYaw: -0.22,
                elbowBend: 1.48,
                forearmTwist: 0.18,
                wristPitch: 0.10,
                wristYaw: 0.0,
                fingerCurl: 0.58,
                thumbCurl: 0.42
            )
            bimaPose.rightArm = ArmPose(
                shoulderPitch: lerp(0.62, 0.74, photoFlip),
                shoulderRoll: 0.01,
                shoulderYaw: 0.26,
                elbowBend: 1.42,
                forearmTwist: -0.24,
                wristPitch: 0.12,
                wristYaw: 0.06,
                fingerCurl: 0.56,
                thumbCurl: 0.44
            )

            // 65mm diagonal two-shot showing unmistakable empty gap between Sari (left) & distant Bima (right)
            let camPos = v3(lerp(-2.78, -2.72, u), 1.32, lerp(5.82, 5.74, u))
            let camTgt = v3(0.18, 1.26, 2.38)
            camSpec = CameraSpec(
                position: camPos,
                target: camTgt,
                focalLengthMM: 65.0,
                focusDistance: distV3(camPos, v3(0.55, 1.40, 2.26)),
                fStop: 3.2,
                rollDeg: 0.0,
                exposureOffset: 0.03,
                vignette: 0.26,
                bloom: 0.20,
                saturation: 1.03,
                contrast: 0.09
            )
            return
        }

        // Sub-beat 5B (38.0..41.0s): Sari holds out click pen with practiced bright smile ("Pulpen? Nih, udah kusiapin.")
        if t < 41.0 {
            let u = clamp01((t - 38.0) / 3.0)
            let offerExtend = smootherstep(38.0, 38.65, t)
            let phoneReach = smootherstep(39.6, 40.9, t)

            world.clickPenNode.isHidden = false
            world.clickPenNode.position = v3(
                lerp(-0.08, -0.02, offerExtend),
                lerp(0.98, 1.05, offerExtend),
                lerp(2.70, 2.66, offerExtend)
            )
            orientPenHorizontal(world.clickPenNode, pitchDeg: 6.0, yawDeg: -10.0, rollDeg: -14.0)

            world.envelopeNode.isHidden = false
            world.envelopeNode.position = v3(0.60, 1.12, 2.28)
            orientFlatPropTowardCamera(world.envelopeNode, pitchDeg: -22.0, yawDeg: -38.0, rollDeg: 8.0)

            sariPose.yawDeg = 28.0
            sariPose.torsoPitchDeg = 5.0
            sariPose.headYawDeg = 26.0
            sariPose.headPitchDeg = 8.0
            sariPose.headRollDeg = -4.0
            sariPose.smile = lerp(0.76, 0.68, u)
            sariPose.browLift = 0.24
            sariPose.browTilt = 0.04
            sariPose.rightArm = ArmPose(
                shoulderPitch: lerp(0.86, 1.02, offerExtend),
                shoulderRoll: 0.12,
                shoulderYaw: 0.26,
                elbowBend: lerp(0.56, 0.34, offerExtend),
                forearmTwist: -0.14,
                wristPitch: 0.08,
                wristYaw: 0.04,
                fingerCurl: 0.68,
                thumbCurl: 0.44
            )
            sariPose.leftArm = ArmPose(
                shoulderPitch: 0.44,
                shoulderRoll: 0.08,
                shoulderYaw: -0.05,
                elbowBend: 1.18,
                forearmTwist: 0.10,
                wristPitch: 0.04,
                wristYaw: 0.0,
                fingerCurl: 0.58,
                thumbCurl: 0.30
            )

            // Bima does not laugh back — polite quiet stillness, reaching for his smartphone
            bimaPose.headYawDeg = -14.0
            bimaPose.headPitchDeg = -6.0
            bimaPose.smile = 0.04
            bimaPose.browLift = 0.10
            bimaPose.browTilt = 0.16
            bimaPose.leftArm = ArmPose(
                shoulderPitch: 0.48,
                shoulderRoll: 0.08,
                shoulderYaw: -0.10,
                elbowBend: 1.24,
                forearmTwist: 0.14,
                wristPitch: 0.06,
                wristYaw: 0.0,
                fingerCurl: 0.54,
                thumbCurl: 0.36
            )
            bimaPose.rightArm = ArmPose(
                shoulderPitch: lerp(0.50, 0.26, phoneReach),
                shoulderRoll: 0.08,
                shoulderYaw: -0.12,
                elbowBend: lerp(1.12, 0.88, phoneReach),
                forearmTwist: 0.0,
                wristPitch: 0.0,
                wristYaw: 0.0,
                fingerCurl: 0.48,
                thumbCurl: 0.36
            )

            // 65mm portrait favoring Sari's bright smile & offered click pen
            let camPos = v3(lerp(-0.10, -0.06, u), 1.20, lerp(5.00, 4.86, u))
            let camTgt = v3(-0.20, 1.08, 2.62)
            camSpec = CameraSpec(
                position: camPos,
                target: camTgt,
                focalLengthMM: 65.0,
                focusDistance: distV3(camPos, v3(-0.28, 1.11, 2.61)),
                fStop: 2.4,
                rollDeg: 0.0,
                exposureOffset: 0.04,
                vignette: 0.26,
                bloom: 0.22,
                saturation: 1.04,
                contrast: 0.08
            )
            return
        }

        // Sub-beat 5C (41.0..45.0s): Bima does not laugh back; politely extends smartphone ("Saya disuruh muterin ini buat Mbak.")
        let u = clamp01((t - 41.0) / 4.0)
        let phoneExtend = smootherstep(41.2, 42.8, t)
        let smileFade = smoothstep(42.0, 44.8, t)

        // Phone ready on voice memo screen, starting playback right at 44.85s
        let prePlay = (t >= 44.85)
        world.updatePhone(
            title: "PESAN SUARA • TADI PAGI",
            subtitle: "00:00 / 00:05",
            progress: prePlay ? 0.02 : 0.0,
            playing: prePlay,
            time: t,
            textures: textures
        )

        world.smartphoneNode.isHidden = false
        world.smartphoneNode.position = v3(
            lerp(0.46, 0.16, phoneExtend),
            lerp(1.22, 1.12, phoneExtend),
            lerp(2.34, 2.52, phoneExtend)
        )
        orientFlatPropTowardCamera(
            world.smartphoneNode,
            pitchDeg: -6.0,
            yawDeg: lerp(-36.0, -18.0, phoneExtend),
            rollDeg: 2.0
        )

        world.envelopeNode.isHidden = false
        world.envelopeNode.position = v3(0.66, 1.02, 2.26)
        orientFlatPropTowardCamera(world.envelopeNode, pitchDeg: -28.0, yawDeg: -42.0, rollDeg: 10.0)

        // Sari's pen stays awkwardly extended as her smile freezes
        world.clickPenNode.isHidden = false
        world.clickPenNode.position = v3(-0.02, lerp(1.05, 0.99, smileFade), 2.68)
        orientPenHorizontal(world.clickPenNode, pitchDeg: 4.0, yawDeg: -10.0, rollDeg: -12.0)

        sariPose.yawDeg = 34.0
        sariPose.torsoPitchDeg = 4.5
        sariPose.headYawDeg = 22.0
        sariPose.headPitchDeg = lerp(7.0, 3.0, smileFade)
        sariPose.headRollDeg = lerp(-3.5, 0.0, smileFade)
        sariPose.smile = lerp(0.62, 0.18, smileFade)
        sariPose.browLift = lerp(0.20, 0.28, smileFade)
        sariPose.browTilt = lerp(0.06, 0.24, smileFade)
        sariPose.rightArm = ArmPose(
            shoulderPitch: lerp(1.00, 0.94, smileFade),
            shoulderRoll: 0.12,
            shoulderYaw: 0.24,
            elbowBend: 0.36,
            forearmTwist: -0.12,
            wristPitch: 0.06,
            wristYaw: 0.0,
            fingerCurl: 0.68,
            thumbCurl: 0.42
        )
        sariPose.leftArm = ArmPose(
            shoulderPitch: 0.44,
            shoulderRoll: 0.08,
            shoulderYaw: -0.05,
            elbowBend: 1.18,
            forearmTwist: 0.10,
            wristPitch: 0.04,
            wristYaw: 0.0,
            fingerCurl: 0.58,
            thumbCurl: 0.30
        )

        bimaPose.headYawDeg = -14.0
        bimaPose.headPitchDeg = -7.0
        bimaPose.smile = 0.02
        bimaPose.browLift = 0.12
        bimaPose.browTilt = 0.20
        bimaPose.rightArm = ArmPose(
            shoulderPitch: lerp(0.64, 1.02, phoneExtend),
            shoulderRoll: 0.02,
            shoulderYaw: lerp(0.18, 0.26, phoneExtend),
            elbowBend: lerp(1.18, 0.42, phoneExtend),
            forearmTwist: -0.14,
            wristPitch: 0.12,
            wristYaw: 0.0,
            fingerCurl: 0.58,
            thumbCurl: 0.42
        )
        bimaPose.leftArm = ArmPose(
            shoulderPitch: 0.36,
            shoulderRoll: 0.04,
            shoulderYaw: -0.12,
            elbowBend: 1.04,
            forearmTwist: 0.10,
            wristPitch: 0.0,
            wristYaw: 0.0,
            fingerCurl: 0.54,
            thumbCurl: 0.36
        )

        // 65mm reverse favoring Bima politely extending his smartphone toward Sari
        let camPos = v3(lerp(-1.38, -1.24, u), 1.32, lerp(5.32, 5.14, u))
        let camTgt = v3(lerp(0.42, 0.32, u), 1.28, 2.34)
        camSpec = CameraSpec(
            position: camPos,
            target: camTgt,
            focalLengthMM: 65.0,
            focusDistance: distV3(camPos, v3(0.48, 1.38, 2.28)),
            fStop: 2.6,
            rollDeg: 0.0,
            exposureOffset: 0.03,
            vignette: 0.28,
            bloom: 0.22,
            saturation: 1.02,
            contrast: 0.09
        )
    }

    // MARK: - Scene 06 (45.0..<54.0s · P12 · 75mm · Voice Memo & Gravity-Falling Click Pen)

    private func choreographScene06(
        t: Double,
        world: WorldSets,
        textures: TextureBank,
        sariPose: inout CharacterPose,
        bimaPose: inout CharacterPose,
        camSpec: inout CameraSpec
    ) {
        // Stopwatch keeps ticking quietly on Sari's lap (04:10..04:19)
        let swSec = 250.0 + (t - 45.0)
        world.updateStopwatch(seconds: swSec, running: true, pressed: false, textures: textures)
        world.stopwatchNode.isHidden = false
        world.stopwatchNode.position = v3(-0.46, 0.72, 2.82)
        orientFlatPropTowardCamera(world.stopwatchNode, pitchDeg: -42.0, yawDeg: 6.0, rollDeg: 0.0)

        // Filled yellow jerrycan still resting beside Bima's feet
        world.setJerrycan(
            position: v3(0.96, 0.0, 2.08),
            yawDeg: -28.0,
            showCap: true,
            showRedString: true,
            visible: true
        )

        // Glowing smartphone voice memo playback ("PESAN SUARA • TADI PAGI")
        let memoProgress = clamp01((t - 45.0) / 5.25)
        let memoPlaying = (t >= 45.02 && t <= 50.25)
        let shownSec = min(5, Int((memoProgress * 5.0).rounded(.down)))
        world.updatePhone(
            title: "PESAN SUARA • TADI PAGI",
            subtitle: String(format: "00:%02d / 00:05", shownSec),
            progress: memoProgress,
            playing: memoPlaying,
            time: t,
            textures: textures
        )

        let lowerPhone = smootherstep(50.35, 51.40, t)
        world.smartphoneNode.isHidden = false
        world.smartphoneNode.position = v3(
            lerp(0.06, 0.26, lowerPhone),
            lerp(1.11, 1.06, lowerPhone),
            lerp(2.58, 2.46, lowerPhone)
        )
        orientFlatPropTowardCamera(
            world.smartphoneNode,
            pitchDeg: lerp(-6.0, -14.0, lowerPhone),
            yawDeg: lerp(-14.0, -24.0, lowerPhone),
            rollDeg: 2.0
        )

        // Sari seated at bench, turned toward Bima with outstretched hand holding click pen over wooden bench plank
        let recognize = smoothstep(45.2, 46.2, t)
        let heartbreak = smoothstep(47.9, 49.4, t)

        // Finger-by-finger release choreography (50.55..52.32s)
        let pinkyRel  = smootherstep(50.55, 51.05, t)
        let ringRel   = smootherstep(51.00, 51.55, t)
        let middleRel = smootherstep(51.45, 51.95, t)
        let indexRel  = smootherstep(51.90, 52.32, t)
        let handRelax = smootherstep(52.30, 53.10, t)

        sariPose.position = v3(-0.34, 0.0, 2.60)
        sariPose.seated = true
        sariPose.yawDeg = 58.0
        sariPose.torsoPitchDeg = lerp(4.0, 1.5, heartbreak)
        sariPose.headYawDeg = lerp(8.0, 2.0, heartbreak)
        sariPose.headPitchDeg = lerp(2.0, -6.5, heartbreak)
        sariPose.headRollDeg = lerp(0.0, 2.5, heartbreak)
        sariPose.smile = lerp(0.20, -0.06, recognize) - 0.18 * heartbreak
        sariPose.browLift = lerp(0.18, 0.36, recognize) - 0.16 * heartbreak
        sariPose.browTilt = lerp(0.20, 0.42, recognize) + 0.26 * heartbreak
        sariPose.rightArm = ArmPose(
            shoulderPitch: lerp(1.12, 1.00, handRelax),
            shoulderRoll: 0.04,
            shoulderYaw: 0.10,
            elbowBend: lerp(0.44, 0.54, handRelax),
            forearmTwist: lerp(-0.34, -0.08, middleRel),
            wristPitch: lerp(0.08, -0.12, handRelax),
            wristYaw: 0.0,
            fingerCurl: lerp(0.70, 0.56, indexRel),
            thumbCurl: lerp(0.44, 0.14, indexRel),
            indexRelease: indexRel,
            middleRelease: middleRel,
            ringRelease: ringRel,
            pinkyRelease: pinkyRel
        )
        sariPose.leftArm = ArmPose(
            shoulderPitch: 0.44,
            shoulderRoll: 0.06,
            shoulderYaw: -0.08,
            elbowBend: 1.18,
            forearmTwist: 0.10,
            wristPitch: 0.04,
            wristYaw: 0.0,
            fingerCurl: 0.54,
            thumbCurl: 0.28
        )

        // Bima: LIPS COMPLETELY CLOSED during 45.0..50.3s voice memo (enforced via bimaOnScreenDialogue table),
        // then gently asks "Maaf… kita pacaran?" (50.6..53.5s)
        let puzzled = smoothstep(50.3, 51.2, t)
        bimaPose.position = v3(0.72, 0.0, 2.15)
        bimaPose.yawDeg = -52.0
        bimaPose.torsoPitchDeg = 1.5
        bimaPose.headYawDeg = -14.0
        bimaPose.headPitchDeg = lerp(-7.0, -4.5, puzzled)
        bimaPose.headRollDeg = 3.5 * puzzled
        bimaPose.smile = 0.0
        bimaPose.browLift = lerp(0.10, 0.28, puzzled)
        bimaPose.browTilt = lerp(0.18, 0.36, puzzled)
        bimaPose.showPocketEnvelope = false
        if t < 50.35 {
            // Hard guarantee: Bima's lips stay completely closed during his recorded voice memo!
            bimaPose.mouthOpen = 0.0
        }
        bimaPose.rightArm = ArmPose(
            shoulderPitch: lerp(1.02, 0.72, lowerPhone),
            shoulderRoll: 0.02,
            shoulderYaw: lerp(0.26, 0.18, lowerPhone),
            elbowBend: lerp(0.42, 0.92, lowerPhone),
            forearmTwist: -0.14,
            wristPitch: 0.10,
            wristYaw: 0.0,
            fingerCurl: 0.58,
            thumbCurl: 0.42
        )
        bimaPose.leftArm = ArmPose(
            shoulderPitch: 0.34,
            shoulderRoll: 0.04,
            shoulderYaw: -0.10,
            elbowBend: 0.98,
            forearmTwist: 0.10,
            wristPitch: 0.0,
            wristYaw: 0.0,
            fingerCurl: 0.44,
            thumbCurl: 0.28
        )

        // Note: clickPenNode exact hand anchoring & gravity drop from sari.worldRightHandPosition()
        // plus Shot 6A/6B hand-locked cameras are finalized in anchorHandHeldPropsAndCameras() after Pass 1!
        world.clickPenNode.isHidden = false
    }

    // MARK: - Pass 2 Exact Hand-Socket Prop Anchoring & Scene 06 Pen Drop Physics

    private func anchorHandHeldPropsAndCameras(
        t: Double,
        world: WorldSets,
        sari: CharacterRig,
        bima: CharacterRig,
        sariPose: CharacterPose,
        camSpec: inout CameraSpec
    ) {
        let sariRH = sari.worldRightHandPosition()
        let sariLH = sari.worldLeftHandPosition()
        let bimaRH = bima.worldRightHandPosition()
        let bimaLH = bima.worldLeftHandPosition()

        if t < 7.0 {
            // Scene 01: chrome stopwatch genuinely gripped inside Sari's raised right hand
            if !world.stopwatchNode.isHidden {
                world.stopwatchNode.position = addV3(sariRH, v3(0.0, 0.012, 0.010))
            }
            return
        }

        if t < 17.0 {
            // Scene 02C: stopwatch held in Sari's left hand at counter height
            if t >= 12.4 && !world.stopwatchNode.isHidden {
                world.stopwatchNode.position = addV3(sariLH, v3(0.0, 0.010, 0.008))
            }
            return
        }

        if t < 26.0 {
            return
        }

        if t < 35.0 {
            // Scene 04C (32.0..<35.0s): anchor pen, stopwatch & envelope directly to character hand sockets
            if t >= 32.0 {
                if !world.clickPenNode.isHidden {
                    world.clickPenNode.position = sariRH
                }
                if !world.stopwatchNode.isHidden {
                    world.stopwatchNode.position = addV3(sariLH, v3(0.0, 0.008, 0.006))
                }
                if !world.envelopeNode.isHidden {
                    world.envelopeNode.position = addV3(bimaLH, v3(0.0, 0.018, 0.014))
                }
            }
            return
        }

        if t < 45.0 {
            // Fix #2 — Scene 05 (35.0..<45.0s): anchor photoCard, envelope, clickPen, stopwatch & smartphone to hands!
            if !world.stopwatchNode.isHidden {
                world.stopwatchNode.position = addV3(sariLH, v3(0.0, 0.008, 0.006))
            }
            if !world.clickPenNode.isHidden {
                world.clickPenNode.position = sariRH
            }
            if !world.envelopeNode.isHidden {
                world.envelopeNode.position = addV3(bimaLH, v3(0.0, 0.016, 0.014))
            }
            if !world.photoCardNode.isHidden {
                world.photoCardNode.position = addV3(bimaRH, v3(0.0, 0.022, 0.014))
            }
            if !world.smartphoneNode.isHidden {
                world.smartphoneNode.position = addV3(bimaRH, v3(0.0, 0.028, 0.014))
            }
            return
        }

        // Fix #3 — Scene 06 (45.0..54.0s): anchor stopwatch, smartphone & clickPen to exact hand sockets,
        // launching the parabolic gravity drop from the exact release-moment worldRightHandPosition() at 52.30s!
        if !world.stopwatchNode.isHidden {
            world.stopwatchNode.position = addV3(sariLH, v3(0.0, 0.008, 0.006))
        }
        if !world.smartphoneNode.isHidden {
            world.smartphoneNode.position = addV3(bimaRH, v3(0.0, 0.028, 0.014))
        }

        let pinkyRel  = smootherstep(50.55, 51.05, t)
        let ringRel   = smootherstep(51.00, 51.55, t)
        let middleRel = smootherstep(51.45, 51.95, t)
        let indexRel  = smootherstep(51.90, 52.32, t)

        // Deterministic release-moment hand socket position (evaluated with handRelax = 0 when t >= 52.30)
        let dropTime = 52.30
        var anchorHand = sariRH
        if t >= dropTime {
            var releasePose = sariPose
            releasePose.rightArm.shoulderPitch = 1.12
            releasePose.rightArm.elbowBend = 0.44
            releasePose.rightArm.wristPitch = 0.08
            releasePose.rightArm.forearmTwist = -0.08
            sari.apply(pose: releasePose)
            anchorHand = sari.worldRightHandPosition()
            sari.apply(pose: sariPose)
        }

        let benchRestY = WorldSets.benchSeatY + 0.012
        let launchX = Double(anchorHand.x)
        let launchY = Double(anchorHand.y) - 0.004
        let launchZ = Double(anchorHand.z) + 0.004

        var penX = launchX
        var penY = launchY
        var penZ = launchZ
        var penPitchDeg = 4.0
        var penYawDeg = -10.0
        var penRollDeg = -8.0

        if t < dropTime {
            // Held genuinely inside Sari's opening fingers with subtle downward slip as each finger lets go
            let slip = 0.15 * pinkyRel + 0.25 * ringRel + 0.30 * middleRel + 0.30 * indexRel
            penY = launchY - slip * 0.014
            penRollDeg = -8.0 - slip * 22.0
            penPitchDeg = 4.0 + slip * 8.0
        } else {
            let dt = t - dropTime
            let g = 9.8
            let y0 = launchY - 0.014
            let fallDist = max(0.01, y0 - benchRestY)
            let tHit1 = sqrt(2.0 * fallDist / g)

            // Soft first bounce + gentle settle bounce onto wooden bench seat by ~53.2s
            let vBounce1 = 1.68
            let tBounce1Dur = 2.0 * vBounce1 / g
            let vBounce2 = 1.15
            let tBounce2Dur = 2.0 * vBounce2 / g

            if dt < tHit1 {
                // Realistic gravity freefall: y = y0 - 0.5 * 9.8 * dt^2
                penY = y0 - 0.5 * g * dt * dt
                penX = launchX + dt * 0.028
                penRollDeg = -30.0 + dt * 92.0
                penPitchDeg = 12.0 - dt * 38.0
                penYawDeg = -10.0 + dt * 26.0
            } else if dt < tHit1 + tBounce1Dur {
                let dt1 = dt - tHit1
                penY = benchRestY + vBounce1 * dt1 - 0.5 * g * dt1 * dt1
                penX = launchX + tHit1 * 0.028 + dt1 * 0.042
                penZ = launchZ - dt1 * 0.016
                let bU = clamp01(dt1 / tBounce1Dur)
                penRollDeg = lerp(-4.0, 5.5, bU)
                penPitchDeg = lerp(1.0, -2.5, bU)
                penYawDeg = lerp(-2.0, 10.0, bU)
            } else if dt < tHit1 + tBounce1Dur + tBounce2Dur {
                let dt2 = dt - (tHit1 + tBounce1Dur)
                penY = benchRestY + vBounce2 * dt2 - 0.5 * g * dt2 * dt2
                penX = launchX + tHit1 * 0.028 + tBounce1Dur * 0.042 + dt2 * 0.022
                penZ = launchZ - tBounce1Dur * 0.016 - dt2 * 0.008
                let b2U = clamp01(dt2 / tBounce2Dur)
                penRollDeg = lerp(5.5, 0.0, b2U)
                penPitchDeg = lerp(-2.5, 0.0, b2U)
                penYawDeg = lerp(10.0, 15.0, b2U)
            } else {
                let dtRest = min(0.25, dt - (tHit1 + tBounce1Dur + tBounce2Dur))
                let rollStop = smootherstep(0.0, 0.25, dtRest)
                penY = benchRestY
                penX = launchX + tHit1 * 0.028 + tBounce1Dur * 0.042 + tBounce2Dur * 0.022 + rollStop * 0.008
                penZ = launchZ - tBounce1Dur * 0.016 - tBounce2Dur * 0.008 - rollStop * 0.005
                penRollDeg = 0.0
                penPitchDeg = 0.0
                penYawDeg = 15.0 + rollStop * 2.5
            }
        }

        world.clickPenNode.isHidden = false
        world.clickPenNode.position = v3(penX, penY, penZ)
        orientPenHorizontal(
            world.clickPenNode,
            pitchDeg: penPitchDeg,
            yawDeg: penYawDeg,
            rollDeg: penRollDeg
        )

        // Shot 6A (45.0..50.3s): Tight 75mm framing Sari's stunned face beside Bima's hand-held glowing smartphone
        if t < 50.3 {
            let u = clamp01((t - 45.0) / 5.3)
            let sEyes = sari.worldEyePosition()
            let pPos = world.smartphoneNode.position
            let midX = (Double(sEyes.x) + Double(pPos.x)) * 0.5
            let midY = (Double(sEyes.y) + Double(pPos.y)) * 0.5
            let midZ = (Double(sEyes.z) + Double(pPos.z)) * 0.5
            let camDist = lerp(3.75, 3.25, u)
            let camPos = v3(midX - 0.04, midY + 0.04, midZ + camDist)
            let camTgt = v3(midX, midY, midZ)
            camSpec = CameraSpec(
                position: camPos,
                target: camTgt,
                focalLengthMM: 75.0,
                focusDistance: distV3(camPos, camTgt),
                fStop: 2.0,
                rollDeg: 0.0,
                exposureOffset: 0.02,
                vignette: 0.30,
                bloom: 0.26,
                saturation: 1.00,
                contrast: 0.10
            )
            return
        }

        // Shot 6B (50.3..54.0s, Keyframe E01_S06_PulpenJatuh at 51.8s):
        // Tight 75mm locked directly onto Sari's releasing fingers + click pen -> follows the gravity drop to the bench!
        let followFall = smootherstep(52.28, 52.90, t)
        let settleHold = smoothstep(50.3, 52.2, t)
        let hx = Double(anchorHand.x)
        let hy = Double(anchorHand.y)
        let hz = Double(anchorHand.z)

        let camX = lerp(hx - 0.02, penX + 0.03, followFall)
        let camY = lerp(hy + 0.08, benchRestY + 0.30, followFall)
        let camZ = lerp(hz + 1.92 - settleHold * 0.08, penZ + 1.84, followFall)
        let tgtX = lerp(hx - 0.03, penX, followFall)
        let tgtY = lerp(hy - 0.01, benchRestY + 0.09, followFall)
        let tgtZ = lerp(hz, penZ, followFall)

        let camPos = v3(camX, camY, camZ)
        let camTgt = v3(tgtX, tgtY, tgtZ)
        camSpec = CameraSpec(
            position: camPos,
            target: camTgt,
            focalLengthMM: 75.0,
            focusDistance: distV3(camPos, v3(penX, max(benchRestY, penY), penZ)),
            fStop: 2.0,
            rollDeg: 0.0,
            exposureOffset: 0.01,
            vignette: 0.32,
            bloom: 0.20,
            saturation: 0.98,
            contrast: 0.11
        )
    }

    // MARK: - Character Baseline & Eye-Target Refinement

    private func baseSariPose(at t: Double) -> CharacterPose {
        var pose = CharacterPose()
        pose.breathPhase = t
        pose.blink = scheduledBlink(t: t, times: Self.sariBlinks)
        pose.mouthOpen = speechMouthOpen(t: t, windows: Self.sariOnScreenDialogue, freqSeed: 1.0)
        pose.showOrangePatch = true
        pose.showGreenApron = false
        pose.visible = true
        return pose
    }

    private func baseBimaPose(at t: Double) -> CharacterPose {
        var pose = CharacterPose()
        pose.breathPhase = t + 1.35
        pose.blink = scheduledBlink(t: t, times: Self.bimaBlinks)
        pose.mouthOpen = speechMouthOpen(t: t, windows: Self.bimaOnScreenDialogue, freqSeed: 1.37)
        pose.showPocketEnvelope = true
        pose.visible = true
        return pose
    }

    private func refineEyeTargets(
        t: Double,
        sariEyes: SCNVector3,
        bimaEyes: SCNVector3,
        world: WorldSets,
        sariPose: inout CharacterPose,
        bimaPose: inout CharacterPose
    ) {
        if t < 7.0 {
            // Scene 01: playful eye contact (Bima briefly glances at the loose orange thread at 1.0..2.2s)
            sariPose.lookTarget = bimaEyes
            let glanceThread = smoothstep(0.9, 1.3, t) * (1.0 - smoothstep(2.0, 2.5, t))
            bimaPose.lookTarget = lerpV3(sariEyes, world.looseThreadNode.position, glanceThread)
        } else if t < 17.0 {
            // Scene 02: Sari glances down while flicking latch, then meets Bima's eyes
            let latchFocus = 1.0 - smoothstep(8.1, 8.9, t)
            sariPose.lookTarget = lerpV3(bimaEyes, WorldSets.latchWorldPos, latchFocus)
            bimaPose.lookTarget = sariEyes
        } else if t < 26.0 {
            // Scene 03: Bima glances at copper plate early, then UNBROKEN eye contact 21.5..25.4s!
            let plateLook = 1.0 - smoothstep(20.6, 21.4, t)
            sariPose.lookTarget = bimaEyes
            bimaPose.lookTarget = lerpV3(sariEyes, WorldSets.copperPlateWorldPos, plateLook * 0.85)
        } else if t < 35.0 {
            // Scene 04: At bench (32..35s), Sari looks peacefully out toward road; Bima reads envelope
            if t >= 32.0 {
                sariPose.lookTarget = v3(-0.65, 1.15, 5.20)
                bimaPose.lookTarget = world.envelopeNode.isHidden ? sariEyes : world.envelopeNode.position
            }
        } else if t < 45.0 {
            // Scene 05: Bima looks from photo card -> Sari's face -> phone; Sari watches Bima
            sariPose.lookTarget = (t >= 42.6) ? lerpV3(bimaEyes, world.smartphoneNode.position, smoothstep(42.6, 44.2, t)) : bimaEyes
            if t < 35.8 {
                bimaPose.lookTarget = world.photoCardNode.position
            } else if t < 41.8 {
                bimaPose.lookTarget = sariEyes
            } else {
                let phoneGlance = smoothstep(41.8, 42.6, t) * (1.0 - smoothstep(43.2, 44.2, t))
                bimaPose.lookTarget = lerpV3(sariEyes, world.smartphoneNode.position, phoneGlance)
            }
        } else {
            // Scene 06: Sari looks at glowing phone -> flicks up to Bima's silent closed mouth -> drops eyes to pen
            if t < 46.5 {
                sariPose.lookTarget = world.smartphoneNode.position
            } else if t < 47.9 {
                sariPose.lookTarget = bimaEyes
            } else if t < 50.6 {
                sariPose.lookTarget = world.smartphoneNode.position
            } else {
                sariPose.lookTarget = world.clickPenNode.position
            }
            bimaPose.lookTarget = sariEyes
        }
    }

    // MARK: - Prop Orientation & Board Framing Helpers (Bounding-Box Aware, Zero Allocation)

    /// Computes exact world-space center, +Z-facing outward normal, and width of a mounted board node.
    private func boardCenterAndNormal(_ node: SCNNode) -> (center: SCNVector3, normal: SCNVector3, width: Double) {
        let (bMin, bMax) = node.boundingBox
        let localCenter = SCNVector3(
            (bMin.x + bMax.x) * 0.5,
            (bMin.y + bMax.y) * 0.5,
            (bMin.z + bMax.z) * 0.5
        )
        let worldCenter = node.convertPosition(localCenter, to: nil)
        var n = node.convertVector(v3(0.0, 0.0, 1.0), to: nil)
        let len = sqrt(Double(n.x * n.x + n.y * n.y + n.z * n.z))
        if len > 0.001 {
            let sign: Double = (Double(n.z) >= 0.0) ? 1.0 : -1.0
            n = v3(Double(n.x) / len * sign, Double(n.y) / len * sign, Double(n.z) / len * sign)
        } else {
            n = v3(0.0, 0.0, 1.0)
        }
        let w = max(0.34, Double(bMax.x - bMin.x))
        return (worldCenter, n, w)
    }

    /// Orients a flat prop (stopwatch, smartphone, photoCard, envelope) so its primary face points toward +Z,
    /// regardless of whether WorldSets constructed its geometry upright (+Z) or lying flat (+Y).
    private func orientFlatPropTowardCamera(
        _ node: SCNNode,
        pitchDeg: Double,
        yawDeg: Double,
        rollDeg: Double
    ) {
        let (bMin, bMax) = node.boundingBox
        let sx = abs(Double(bMax.x - bMin.x))
        let sy = abs(Double(bMax.y - bMin.y))
        let sz = abs(Double(bMax.z - bMin.z))
        let isFlatY = (sy > 0.0001 && sy < sz * 0.55 && sy < sx * 0.55)
        let basePitch = isFlatY ? (Double.pi * 0.5) : 0.0

        node.eulerAngles = SCNVector3(
            CGFloat(basePitch) + deg2rad(pitchDeg),
            deg2rad(yawDeg),
            deg2rad(rollDeg)
        )
    }

    /// Orients the elongated click pen horizontally along X regardless of whether its local axis is X, Y, or Z.
    private func orientPenHorizontal(
        _ node: SCNNode,
        pitchDeg: Double,
        yawDeg: Double,
        rollDeg: Double
    ) {
        let (bMin, bMax) = node.boundingBox
        let sx = abs(Double(bMax.x - bMin.x))
        let sy = abs(Double(bMax.y - bMin.y))
        let sz = abs(Double(bMax.z - bMin.z))

        var baseYaw: Double = 0.0
        var baseRoll: Double = 0.0
        if sy > sx * 1.6 && sy > sz * 1.6 {
            baseRoll = -Double.pi * 0.5
        } else if sz > sx * 1.6 && sz > sy * 1.6 {
            baseYaw = Double.pi * 0.5
        }

        node.eulerAngles = SCNVector3(
            deg2rad(pitchDeg),
            CGFloat(baseYaw) + deg2rad(yawDeg),
            CGFloat(baseRoll) + deg2rad(rollDeg)
        )
    }

    // MARK: - Expressive Timing Helpers

    private func scheduledBlink(t: Double, times: [Double]) -> Double {
        var best = 0.0
        for center in times {
            let dt = t - center
            if dt >= -0.07 && dt <= 0.11 {
                let v: Double
                if dt < 0.0 {
                    v = smoothstep(-0.07, -0.01, dt)
                } else if dt <= 0.02 {
                    v = 1.0
                } else {
                    v = 1.0 - smoothstep(0.02, 0.11, dt)
                }
                if v > best { best = v }
            }
        }
        return best
    }

    private func speechMouthOpen(
        t: Double,
        windows: [(start: Double, end: Double, energy: Double)],
        freqSeed: Double
    ) -> Double {
        for w in windows {
            if t >= w.start && t <= w.end {
                let fadeIn = smoothstep(w.start, w.start + 0.07, t)
                let fadeOut = 1.0 - smoothstep(w.end - 0.09, w.end, t)
                let env = fadeIn * fadeOut
                // Multi-harmonic natural Indonesian syllable cadence (~4.5-6.5 Hz)
                let s1 = 0.5 + 0.5 * sin(t * 28.0 * freqSeed + 0.6)
                let s2 = 0.5 + 0.5 * sin(t * 17.5 * freqSeed + 2.1)
                let s3 = 0.5 + 0.5 * sin(t * 41.0 * freqSeed + 1.2)
                let syllable = clamp01(0.18 + 0.52 * s1 + 0.22 * s2 + 0.18 * s3)
                return clamp01(env * w.energy * syllable)
            }
        }
        return 0.0
    }

    private func gaussianPulse(_ t: Double, center: Double, width: Double) -> Double {
        let x = (t - center) / max(0.001, width)
        return exp(-x * x)
    }
}
