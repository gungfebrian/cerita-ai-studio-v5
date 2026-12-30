import Foundation
import SceneKit
import CoreGraphics

// MARK: - Episode 02 Director ("E02 · Pulpen", 56.0s, 6 Scenes)

final class Episode02Director: EpisodeDirector {
    let episodeNumber: Int = 2
    let title: String = "E02 · Pulpen"
    let duration: Double = 56.0

    let keyframeTimes: [(name: String, time: Double)] = [
        ("E02_S01_Struk", 3.5),
        ("E02_S02_DuaBelas", 12.0),
        ("E02_S03_KartuTelur", 22.5),
        ("E02_S04_KarcisBiru", 32.0),
        ("E02_S05_Pengingat", 42.5),
        ("E02_S06_FotoSurat", 49.0)
    ]

    // Dialogue spans synchronized with E02/ID.srt (static zero-allocation tables).
    // Note: Lines 13..15 (41.8..52.7s) are Sari's recorded voice memo on the phone,
    // so live Sari's mouth stays closed while listening until her live confession at 53.0s.
    private static let bimaSpeechSpans: [(Double, Double)] = [
        (0.10, 3.10),   // "Jadi saya mutusin Mbak..."
        (3.30, 6.60),   // "padahal nama Mbak aja saya baca dari foto ini?"
        (10.00, 12.60), // "Saya mutusin Mbak dua belas kali?"
        (17.20, 20.40), // "Cari cewek berkacamata..."
        (23.50, 27.60), // "Berkemeja biru. Pinjam pulpen. Ajak makan."
        (32.10, 35.70), // "Kayaknya saya takut Mbak keburu pulang."
        (36.20, 39.70)  // "Ini ada satu lagi. Namanya sama kayak Mbak."
    ]

    private static let sariSpeechSpans: [(Double, Double)] = [
        (7.20, 9.60),   // "Dua belas kali, Bim."
        (12.90, 16.60), // "Lupanya. Mutusin aku baru sekali ini."
        (20.70, 23.20), // "Berkemeja, Bim. Tulisanmu jelek banget."
        (28.20, 31.90), // "Jadi yang empat menit itu... kamu nyontek?"
        (40.00, 41.40), // "Putar."
        (53.00, 55.60)  // "Aku nggak nyangka dia beneran mau."
    ]

    // MARK: - Main Frame Update

    func update(
        sceneTime t: Double,
        world: WorldSets,
        sari: CharacterRig,
        bima: CharacterRig,
        camera: SCNNode,
        textures: TextureBank,
        overlayBadge: inout String?
    ) {
        let time = clamp(t, 0.0, duration)

        // Reset all prop transforms & visibility cleanly each frame.
        world.resetPropsForFrame()

        // Warm morning coastal lighting across all 6 bench scenes.
        world.setEnvironment(
            busMode: false,
            timeOfDay: .morning,
            textures: textures,
            busScrollOffset: 0.0
        )

        // Red-string jerrycan was already traded for the 1st bus ticket before E02.
        world.setJerrycan(
            position: v3(0.0, -10.0, 0.0),
            yawDeg: 0.0,
            showCap: true,
            showRedString: true,
            visible: false
        )

        // Only ONE single blue punched bus ticket exists in E02.
        world.blueTicket2Node.isHidden = true

        // Subtle opening episode title badge, cleared well before keyframe 1 (3.5s).
        overlayBadge = (time < 2.2) ? title : nil

        let seatY = Double(WorldSets.benchSeatY)
        let benchX = Double(WorldSets.benchCenterPos.x)
        let benchZ = Double(WorldSets.benchCenterPos.z)

        if time < 7.0 {
            updateScene01(
                t: time, seatY: seatY, benchX: benchX, benchZ: benchZ,
                world: world, sari: sari, bima: bima, camera: camera, textures: textures
            )
        } else if time < 17.0 {
            updateScene02(
                t: time, seatY: seatY, benchX: benchX, benchZ: benchZ,
                world: world, sari: sari, bima: bima, camera: camera, textures: textures
            )
        } else if time < 28.0 {
            updateScene03(
                t: time, seatY: seatY, benchX: benchX, benchZ: benchZ,
                world: world, sari: sari, bima: bima, camera: camera, textures: textures
            )
        } else if time < 36.0 {
            updateScene04(
                t: time, seatY: seatY, benchX: benchX, benchZ: benchZ,
                world: world, sari: sari, bima: bima, camera: camera, textures: textures
            )
        } else if time < 46.0 {
            updateScene05(
                t: time, seatY: seatY, benchX: benchX, benchZ: benchZ,
                world: world, sari: sari, bima: bima, camera: camera, textures: textures
            )
        } else {
            updateScene06(
                t: time, seatY: seatY, benchX: benchX, benchZ: benchZ,
                world: world, sari: sari, bima: bima, camera: camera, textures: textures
            )
        }
    }

    // MARK: - Scene 01 (0.0..<7.0, P13-14, 50mm)
    // Bima holds the fanned stack of 11 worn receipts + small Sari photo directly in his hands,
    // thumb smoothing an old fold; glances between photo and Sari.

    private func updateScene01(
        t: Double,
        seatY: Double,
        benchX: Double,
        benchZ: Double,
        world: WorldSets,
        sari: CharacterRig,
        bima: CharacterRig,
        camera: SCNNode,
        textures: TextureBank
    ) {
        let u = clamp01(t / 7.0)
        let breath = sin(t * 1.45)

        // --- Base Seated Poses ---
        var sariPose = baseSariPose(t: t, x: benchX - 0.34, z: benchZ)
        sariPose.yawDeg = 16.0 + 2.0 * smoothstep(3.5, 6.2, t)
        sariPose.torsoPitchDeg = 2.5 + 0.7 * breath
        sariPose.headYawDeg = lerp(18.0, 24.0, smoothstep(3.2, 5.5, t))
        sariPose.headPitchDeg = lerp(6.0, 1.5, smoothstep(4.0, 5.8, t))
        sariPose.headRollDeg = -2.5
        sariPose.smile = lerp(-0.14, -0.10, smoothstep(4.5, 6.8, t))
        sariPose.browLift = -0.05
        sariPose.browTilt = 0.34
        sariPose.leftArm = restingLapArm(isLeftArm: true, curl: 0.36)
        sariPose.rightArm = restingLapArm(isLeftArm: false, curl: 0.32)

        // Bima glances photo -> Sari -> photo -> Sari
        let lookUp1 = smoothstep(1.6, 2.2, t) * (1.0 - smoothstep(2.8, 3.3, t))
        let lookUp2 = smoothstep(4.6, 5.4, t)
        let bimaAtSari = clamp01(lookUp1 + lookUp2)

        var bimaPose = baseBimaPose(t: t, x: benchX + 0.34, z: benchZ)
        bimaPose.yawDeg = -18.0
        bimaPose.torsoPitchDeg = 5.5 + 0.8 * breath
        bimaPose.headYawDeg = lerp(-8.0, -28.0, bimaAtSari)
        bimaPose.headPitchDeg = lerp(15.0, 2.0, bimaAtSari)
        bimaPose.headRollDeg = lerp(2.0, -2.5, bimaAtSari)
        bimaPose.smile = lerp(-0.06, 0.04, smoothstep(3.3, 6.4, t))
        bimaPose.browLift = lerp(0.18, 0.32, bimaAtSari)
        bimaPose.browTilt = 0.32

        // Both of Bima's hands meet cleanly in front of chest/lap to cradle the 11 receipts + small photo.
        // Note: In CharacterRig, -shoulderYaw swings a forward arm toward -X (character's right / center-left).
        let thumbSmooth = 0.5 + 0.5 * sin(t * 2.4)
        var bimaRight = ArmPose() // inner arm (-X side), holding photo & receipt fan
        bimaRight.shoulderPitch = 0.58 + 0.02 * breath
        bimaRight.shoulderRoll = -0.02
        bimaRight.shoulderYaw = -0.10
        bimaRight.elbowBend = 1.44
        bimaRight.forearmTwist = -0.22
        bimaRight.wristPitch = 0.16
        bimaRight.wristYaw = 0.08
        bimaRight.fingerCurl = 0.56
        bimaRight.thumbCurl = 0.34 + 0.18 * thumbSmooth

        var bimaLeft = ArmPose() // outer terracotta forearm swinging inward (-shoulderYaw) to steady receipts
        bimaLeft.shoulderPitch = 0.52 + 0.02 * breath
        bimaLeft.shoulderRoll = 0.02
        bimaLeft.shoulderYaw = -0.28
        bimaLeft.elbowBend = 1.42
        bimaLeft.forearmTwist = -0.20
        bimaLeft.wristPitch = 0.14
        bimaLeft.wristYaw = -0.08
        bimaLeft.fingerCurl = 0.54
        bimaLeft.thumbCurl = 0.40

        bimaPose.rightArm = bimaRight
        bimaPose.leftArm = bimaLeft

        // First pose pass to read exact world eye & hand socket positions.
        sari.apply(pose: sariPose)
        bima.apply(pose: bimaPose)
        let sariEye = sari.worldEyePosition()
        let bimaEye = bima.worldEyePosition()
        let bimaRHand = bima.worldRightHandPosition()
        let bimaLHand = bima.worldLeftHandPosition()

        // --- Hand-Anchored Props (zero floating gap!) ---
        // Receipt stack cradled directly between Bima's right & left fingertips.
        let receiptAnchor = lerpV3(bimaRHand, bimaLHand, 0.42)
        let receiptPos = addV3(receiptAnchor, v3(0.008, 0.014, 0.024))
        // Small Sari photo tucked cleanly right at Bima's right thumb/fingertips.
        let photoPos = addV3(bimaRHand, v3(-0.022, 0.024, 0.036))

        world.receiptStackNode.isHidden = false
        world.receiptStackNode.position = receiptPos
        world.receiptStackNode.eulerAngles = eulerDeg(-18.0 + 1.5 * thumbSmooth, -16.0, 6.0)

        world.photoCardNode.isHidden = false
        world.photoCardNode.position = photoPos
        world.photoCardNode.eulerAngles = eulerDeg(-14.0, -10.0, -7.0)

        // Envelope rests flat on the wooden bench slats (front +Z laid flat up +Y via rx = -90°).
        world.envelopeNode.isHidden = false
        world.envelopeNode.position = v3(benchX + 0.04, seatY + 0.005, benchZ - 0.04)
        world.envelopeNode.eulerAngles = eulerDeg(-90.0, 14.0, 0.0)

        // Chrome stopwatch rests flat beside Sari, still ticking toward 06:43 stop in S02.
        world.stopwatchNode.isHidden = false
        world.stopwatchNode.position = v3(benchX - 0.13, seatY + 0.009, benchZ + 0.08)
        world.stopwatchNode.eulerAngles = eulerDeg(-78.0, 12.0, 0.0)
        world.updateStopwatch(seconds: 392.0 + t, running: true, pressed: false, textures: textures)

        // Finalize accurate mutual eye gaze.
        let sariGaze = lerpV3(receiptPos, bimaEye, smoothstep(3.8, 5.4, t))
        let bimaGaze = lerpV3(photoPos, sariEye, bimaAtSari)
        sariPose.lookTarget = sariGaze
        bimaPose.lookTarget = bimaGaze
        sari.apply(pose: sariPose)
        bima.apply(pose: bimaPose)

        // --- Camera: 50mm tight two-shot favoring Bima's terracotta forearm, 11 receipts fan & Sari left ---
        let midEyeY = 0.5 * (Double(sariEye.y) + Double(bimaEye.y))
        let camPos = lerpV3(
            v3(benchX + 0.36, midEyeY - 0.08, benchZ + 3.42),
            v3(benchX + 0.26, midEyeY - 0.10, benchZ + 3.18),
            smootherstep(0.0, 1.0, u)
        )
        let camTarget = v3(benchX + 0.01, midEyeY - 0.21, benchZ + 0.08)
        let focusPt = lerpV3(receiptPos, lerpV3(bimaEye, sariEye, 0.35), smoothstep(4.4, 6.2, t))

        let camSpec = CameraSpec(
            position: camPos,
            target: camTarget,
            focalLengthMM: 50.0,
            focusDistance: max(0.4, distV3(camPos, focusPt)),
            fStop: 2.5,
            rollDeg: 0.0,
            exposureOffset: 0.06,
            vignette: 0.26,
            bloom: 0.20,
            saturation: 1.06,
            contrast: 0.08
        )
        applyCamera(camera, spec: camSpec)
    }

    // MARK: - Scene 02 (7.0..<17.0, P15-17, 55mm)
    // Sari lays the 12th crisp fresh white receipt flat onto the 11 worn receipts on the bench (y=0.465),
    // Bima shifts slightly along bench in surprise, Sari stops chrome stopwatch at 06:43 (403.0s).

    private func updateScene02(
        t: Double,
        seatY: Double,
        benchX: Double,
        benchZ: Double,
        world: WorldSets,
        sari: CharacterRig,
        bima: CharacterRig,
        camera: SCNNode,
        textures: TextureBank
    ) {
        let local = t - 7.0
        let u = clamp01(local / 10.0)
        let breath = sin(t * 1.4)

        // Key motion envelopes
        let layReceiptT = smootherstep(7.25, 9.05, t)
        let reachWatchT = smootherstep(9.55, 10.95, t) * (1.0 - smootherstep(11.65, 13.4, t))
        let pressMoment = (t >= 10.95 && t <= 11.35)
        let watchStopped = (t >= 11.00)
        let bimaShiftT = smootherstep(10.00, 11.35, t)
        let bimaReactT = smoothstep(9.9, 10.7, t) * (1.0 - smoothstep(12.6, 14.4, t))

        // --- Sari Pose (Left) ---
        var sariPose = baseSariPose(t: t, x: benchX - 0.34, z: benchZ)
        sariPose.yawDeg = 16.0 + 4.0 * reachWatchT
        sariPose.torsoPitchDeg = 3.5 + 4.5 * (1.0 - layReceiptT) * smoothstep(7.0, 7.6, t) + 3.5 * reachWatchT
        sariPose.headYawDeg = lerp(16.0, 26.0, smoothstep(8.8, 12.2, t))
        sariPose.headPitchDeg = lerp(12.0, 2.0, smoothstep(11.4, 13.4, t))
        sariPose.headRollDeg = -2.0 + 2.5 * smoothstep(12.8, 15.6, t)

        // Small unfinished wry/sad smile on "Lupanya. Mutusin aku baru sekali ini."
        let wryLaugh = smoothstep(12.8, 13.6, t) * (1.0 - smoothstep(14.3, 15.8, t))
        sariPose.smile = -0.12 + 0.22 * wryLaugh - 0.06 * smoothstep(14.8, 16.6, t)
        sariPose.browLift = 0.05
        sariPose.browTilt = 0.30 + 0.14 * smoothstep(14.0, 16.5, t)

        // Sari's inner arm (leftArm) swings toward bench center (+shoulderYaw) to lay 12th receipt & click stopwatch.
        let layReach = smoothstep(7.0, 7.8, t) * (1.0 - smoothstep(8.9, 9.6, t))
        let activeReach = max(layReach, reachWatchT)
        var sariLeft = restingLapArm(isLeftArm: true, curl: 0.30)
        sariLeft.shoulderPitch = lerp(0.30, 0.66, activeReach)
        sariLeft.shoulderRoll = lerp(0.05, 0.02, activeReach)
        sariLeft.shoulderYaw = lerp(0.06, 0.22, layReach) + 0.12 * reachWatchT
        sariLeft.elbowBend = lerp(0.88, 0.70, activeReach)
        sariLeft.forearmTwist = lerp(0.14, 0.28, activeReach)
        sariLeft.wristPitch = pressMoment ? -0.22 : (layReach > 0.1 ? -0.10 : 0.04)
        sariLeft.fingerCurl = pressMoment ? 0.62 : lerp(0.32, 0.24, layReach)
        sariLeft.thumbCurl = pressMoment ? 0.58 : 0.24
        sariLeft.indexRelease = pressMoment ? 0.55 : 0.15 * layReach

        sariPose.leftArm = sariLeft
        sariPose.rightArm = restingLapArm(isLeftArm: false, curl: 0.34)

        // --- Bima Pose (Right, shifts slightly further right along bench in surprise) ---
        let bimaX = benchX + 0.34 + 0.055 * bimaShiftT
        var bimaPose = baseBimaPose(t: t, x: bimaX, z: benchZ)
        bimaPose.yawDeg = lerp(-16.0, -24.0, smoothstep(9.8, 13.0, t))
        bimaPose.torsoPitchDeg = lerp(4.0, -3.0, bimaReactT) + 2.5 * smoothstep(13.5, 16.5, t)
        bimaPose.torsoRollDeg = -2.5 * bimaReactT
        bimaPose.headYawDeg = lerp(-14.0, -26.0, smoothstep(9.6, 12.6, t))
        bimaPose.headPitchDeg = lerp(12.0, 1.0, smoothstep(9.8, 11.4, t))
        bimaPose.headRollDeg = 3.0 * bimaReactT
        bimaPose.smile = lerp(-0.04, 0.22, bimaReactT) - 0.12 * smoothstep(13.8, 16.4, t)
        bimaPose.browLift = lerp(0.10, 0.62, bimaReactT)
        bimaPose.browTilt = lerp(0.20, 0.42, smoothstep(13.5, 16.4, t))

        var bimaRight = restingLapArm(isLeftArm: false, curl: 0.32)
        bimaRight.shoulderPitch = 0.28 + 0.12 * bimaReactT
        bimaRight.elbowBend = 0.85 + 0.18 * bimaReactT
        bimaPose.rightArm = bimaRight
        bimaPose.leftArm = restingLapArm(isLeftArm: true, curl: 0.35)

        sari.apply(pose: sariPose)
        bima.apply(pose: bimaPose)
        let sariEye = sari.worldEyePosition()
        let bimaEye = bima.worldEyePosition()
        let sariLHand = sari.worldLeftHandPosition()

        // --- Props Laid Cleanly FLAT on Wooden Bench (y = 0.46, rx = -90°) ---
        let stackPos = v3(benchX + 0.02, seatY + 0.011, benchZ + 0.06)
        world.receiptStackNode.isHidden = false
        world.receiptStackNode.position = stackPos
        world.receiptStackNode.eulerAngles = eulerDeg(-90.0, 8.0, 0.0)

        // 12th crisp fresh white receipt glides directly from Sari's left fingertips onto the 11 worn receipts!
        world.setFreshReceipt(isBima: false, textures: textures)
        world.freshReceiptNode.isHidden = false
        let receiptStart = addV3(sariLHand, v3(0.010, -0.010, 0.018))
        let receiptRest = v3(benchX + 0.024, seatY + 0.024, benchZ + 0.068)
        let arcLift = 0.028 * sin(layReceiptT * Double.pi)
        var freshPos = lerpV3(receiptStart, receiptRest, layReceiptT)
        freshPos.y += CGFloat(arcLift)
        world.freshReceiptNode.position = freshPos
        world.freshReceiptNode.eulerAngles = eulerDeg(
            lerp(-42.0, -90.0, layReceiptT),
            lerp(18.0, -6.0, layReceiptT),
            0.0
        )

        // Chrome stopwatch resting on bench: stops cleanly at 06:43 (403.0s) when Sari presses it!
        let watchPos = v3(benchX - 0.10, seatY + 0.011, benchZ + 0.12)
        world.stopwatchNode.isHidden = false
        world.stopwatchNode.position = watchPos
        world.stopwatchNode.eulerAngles = eulerDeg(-72.0, 10.0, 0.0)
        let swSeconds = watchStopped ? 403.0 : (399.0 + local)
        world.updateStopwatch(seconds: swSeconds, running: !watchStopped, pressed: pressMoment, textures: textures)

        // Envelope & photo flat beside receipts for continuity.
        world.envelopeNode.isHidden = false
        world.envelopeNode.position = v3(benchX + 0.13, seatY + 0.005, benchZ - 0.06)
        world.envelopeNode.eulerAngles = eulerDeg(-90.0, -16.0, 0.0)

        world.photoCardNode.isHidden = false
        world.photoCardNode.position = v3(benchX + 0.12, seatY + 0.004, benchZ + 0.12)
        world.photoCardNode.eulerAngles = eulerDeg(-90.0, 18.0, 0.0)

        // Eye gaze refinement
        let sariFocusPt = (t < 9.3) ? freshPos : (t < 11.5 ? watchPos : bimaEye)
        let bimaFocusPt = (t < 9.6) ? freshPos : sariEye
        sariPose.lookTarget = lerpV3(freshPos, sariFocusPt, smoothstep(8.6, 12.0, t))
        bimaPose.lookTarget = lerpV3(freshPos, bimaFocusPt, smoothstep(9.2, 10.8, t))
        sari.apply(pose: sariPose)
        bima.apply(pose: bimaPose)

        // --- Camera: 55mm slightly elevated two-shot showing both characters + flat 12th receipt + 06:43 stopwatch ---
        let midEyeY = 0.5 * (Double(sariEye.y) + Double(bimaEye.y))
        let camPos = lerpV3(
            v3(benchX - 0.04, midEyeY + 0.28, benchZ + 3.92),
            v3(benchX + 0.03, midEyeY + 0.22 + 0.01 * breath, benchZ + 3.74),
            smootherstep(0.0, 1.0, u)
        )
        let camTarget = v3(benchX + 0.02, seatY + 0.42, benchZ + 0.04)
        let focusPt = lerpV3(freshPos, lerpV3(sariEye, bimaEye, 0.5), smoothstep(9.3, 11.4, t))

        let camSpec = CameraSpec(
            position: camPos,
            target: camTarget,
            focalLengthMM: 55.0,
            focusDistance: max(0.5, distV3(camPos, focusPt)),
            fStop: 2.8,
            rollDeg: 0.0,
            exposureOffset: 0.05,
            vignette: 0.26,
            bloom: 0.20,
            saturation: 1.06,
            contrast: 0.08
        )
        applyCamera(camera, spec: camSpec)
    }

    // MARK: - Scene 03 (17.0..<28.0, P18-20, 65mm)
    // Banana leaf meal with ONE split salted egg sits clearly visible on the bench between them!
    // Bima holds old instruction card + envelope directly in his hands; Sari leans slightly behind
    // his shoulder (polite respectful distance, never hugging) teasing his handwriting; Bima turns in warm surprise.

    private func updateScene03(
        t: Double,
        seatY: Double,
        benchX: Double,
        benchZ: Double,
        world: WorldSets,
        sari: CharacterRig,
        bima: CharacterRig,
        camera: SCNNode,
        textures: TextureBank
    ) {
        let local = t - 17.0
        let u = clamp01(local / 11.0)
        let breath = sin(t * 1.4)

        let eggSplitT = smootherstep(17.25, 19.45, t)
        let cardLiftT = smootherstep(17.8, 19.6, t)
        let sariLeanT = smootherstep(19.6, 21.3, t) * (1.0 - 0.35 * smoothstep(25.2, 27.6, t))
        let bimaTurnT = smootherstep(21.1, 22.25, t) * (1.0 - smoothstep(23.7, 25.0, t))

        // --- Sari Pose (Left, leans slightly inward keeping polite respectful gap — never hugging) ---
        let sariX = benchX - 0.34 + 0.03 * sariLeanT
        let sariZ = benchZ - 0.03 * sariLeanT
        var sariPose = baseSariPose(t: t, x: sariX, z: sariZ)
        sariPose.yawDeg = lerp(18.0, 29.0, sariLeanT)
        sariPose.torsoPitchDeg = lerp(4.0, 10.5, sariLeanT) + 0.6 * breath
        sariPose.torsoRollDeg = lerp(-1.5, -5.5, sariLeanT)
        sariPose.headYawDeg = lerp(18.0, 28.0, sariLeanT)
        sariPose.headPitchDeg = lerp(11.0, 5.0, bimaTurnT)
        sariPose.headRollDeg = lerp(-2.0, -5.0, sariLeanT)
        sariPose.smile = lerp(0.16, 0.58, smoothstep(20.4, 21.8, t)) - 0.22 * smoothstep(24.5, 27.5, t)
        sariPose.browLift = 0.14 * smoothstep(20.5, 22.5, t)
        sariPose.browTilt = lerp(0.05, -0.26, smoothstep(20.6, 22.8, t))

        // Sari's arms stay politely resting on her lap/side so bench center stays wide open for the banana leaf meal.
        var sariLeft = restingLapArm(isLeftArm: true, curl: 0.30)
        sariLeft.shoulderPitch = 0.24
        sariLeft.shoulderRoll = 0.02
        sariLeft.shoulderYaw = -0.10 // tucked politely toward her own lap, not blocking meal
        sariLeft.elbowBend = 1.02
        sariPose.leftArm = sariLeft
        sariPose.rightArm = restingLapArm(isLeftArm: false, curl: 0.32)

        // --- Bima Pose (Right, splits egg then holds old instruction card directly in hands) ---
        var bimaPose = baseBimaPose(t: t, x: benchX + 0.34, z: benchZ + 0.01)
        bimaPose.yawDeg = -18.0
        bimaPose.torsoPitchDeg = lerp(7.0, 4.0, cardLiftT) + 0.6 * breath
        bimaPose.headYawDeg = lerp(-10.0, -35.0, bimaTurnT)
        bimaPose.headPitchDeg = lerp(16.0, 3.0, bimaTurnT)
        bimaPose.headRollDeg = lerp(2.0, -3.5, bimaTurnT)
        bimaPose.smile = lerp(0.02, 0.40, smoothstep(21.4, 22.6, t)) - 0.08 * smoothstep(25.0, 27.6, t)
        bimaPose.browLift = lerp(-0.20, 0.38, bimaTurnT)
        bimaPose.browTilt = 0.0

        // Both hands hold old instruction card & envelope cleanly at chest height, leaving bench meal clear below!
        var bimaRight = ArmPose() // inner arm (-X side)
        bimaRight.shoulderPitch = lerp(0.66, 0.60, cardLiftT)
        bimaRight.shoulderRoll = -0.02
        bimaRight.shoulderYaw = -0.12
        bimaRight.elbowBend = lerp(0.95, 1.44, cardLiftT)
        bimaRight.forearmTwist = -0.22
        bimaRight.wristPitch = 0.14
        bimaRight.fingerCurl = 0.54
        bimaRight.thumbCurl = 0.42

        var bimaLeft = ArmPose() // outer terracotta arm swinging inward (-shoulderYaw) to steady card/envelope
        bimaLeft.shoulderPitch = lerp(0.42, 0.54, cardLiftT)
        bimaLeft.shoulderRoll = 0.02
        bimaLeft.shoulderYaw = -0.26
        bimaLeft.elbowBend = lerp(1.00, 1.40, cardLiftT)
        bimaLeft.forearmTwist = -0.18
        bimaLeft.wristPitch = 0.12
        bimaLeft.fingerCurl = 0.50
        bimaLeft.thumbCurl = 0.38

        bimaPose.rightArm = bimaRight
        bimaPose.leftArm = bimaLeft

        sari.apply(pose: sariPose)
        bima.apply(pose: bimaPose)
        let sariEye = sari.worldEyePosition()
        let bimaEye = bima.worldEyePosition()
        let bimaRHand = bima.worldRightHandPosition()
        let bimaLHand = bima.worldLeftHandPosition()

        // --- Props ---
        // Banana leaf meal with ONE salted egg cleanly split into two golden-yolk halves,
        // prominently positioned right on the open front-center bench between their thighs!
        let mealPos = v3(benchX - 0.01, seatY + 0.012, benchZ + 0.14)
        world.bananaLeafMealNode.isHidden = false
        world.bananaLeafMealNode.position = mealPos
        world.bananaLeafMealNode.eulerAngles = eulerDeg(14.0, 8.0, 0.0)
        world.setEggSplit(eggSplitT)

        // Old instruction card ("Berkemeja biru. Pinjam pulpen. Ajak makan.") anchored DIRECTLY in Bima's fingertips!
        let cardBenchPos = v3(benchX + 0.14, seatY + 0.012, benchZ - 0.04)
        let cardHandAnchor = addV3(lerpV3(bimaRHand, bimaLHand, 0.42), v3(0.004, 0.020, 0.024))
        let cardPos = lerpV3(cardBenchPos, cardHandAnchor, cardLiftT)

        world.oldCardNode.isHidden = false
        world.oldCardNode.position = cardPos
        world.oldCardNode.eulerAngles = eulerDeg(
            lerp(-90.0, -16.0, cardLiftT),
            lerp(-14.0, -14.0, cardLiftT),
            lerp(0.0, 4.0, cardLiftT)
        )

        world.envelopeNode.isHidden = false
        world.envelopeNode.position = addV3(cardPos, v3(0.024, -0.012, -0.014))
        world.envelopeNode.eulerAngles = eulerDeg(
            lerp(-90.0, -16.0, cardLiftT),
            -18.0,
            lerp(0.0, -5.0, cardLiftT)
        )

        // Receipts & stopped 06:43 stopwatch resting flat near Sari's side of the bench.
        world.receiptStackNode.isHidden = false
        world.receiptStackNode.position = v3(benchX - 0.20, seatY + 0.011, benchZ - 0.05)
        world.receiptStackNode.eulerAngles = eulerDeg(-90.0, 14.0, 0.0)

        world.setFreshReceipt(isBima: false, textures: textures)
        world.freshReceiptNode.isHidden = false
        world.freshReceiptNode.position = v3(benchX - 0.196, seatY + 0.024, benchZ - 0.044)
        world.freshReceiptNode.eulerAngles = eulerDeg(-90.0, 4.0, 0.0)

        world.stopwatchNode.isHidden = false
        world.stopwatchNode.position = v3(benchX - 0.20, seatY + 0.011, benchZ + 0.12)
        world.stopwatchNode.eulerAngles = eulerDeg(-74.0, 16.0, 0.0)
        world.updateStopwatch(seconds: 403.0, running: false, pressed: false, textures: textures)

        // Gaze refinement: Sari looks at card then catches Bima's warm surprised gaze; Bima turns to Sari!
        let sariLookPt = lerpV3(cardPos, bimaEye, smoothstep(22.1, 22.9, t) * (1.0 - smoothstep(24.0, 25.0, t)))
        let bimaLookPt = lerpV3(lerpV3(mealPos, cardPos, cardLiftT), sariEye, bimaTurnT)
        sariPose.lookTarget = sariLookPt
        bimaPose.lookTarget = bimaLookPt
        sari.apply(pose: sariPose)
        bima.apply(pose: bimaPose)

        // --- Camera: 65mm slightly elevated warm two-shot giving a crystal-clear sightline to the split salted egg,
        // old instruction card in Bima's hands, and both expressive faces! ---
        let midEyeY = 0.5 * (Double(sariEye.y) + Double(bimaEye.y))
        let camPos = lerpV3(
            v3(benchX + 0.22, midEyeY + 0.28, benchZ + 3.92),
            v3(benchX + 0.14, midEyeY + 0.22, benchZ + 3.72),
            smootherstep(0.0, 1.0, u)
        )
        let camTarget = v3(benchX + 0.00, seatY + 0.39, benchZ + 0.09)
        let focusPt = lerpV3(
            lerpV3(mealPos, cardPos, cardLiftT),
            lerpV3(sariEye, bimaEye, 0.5),
            smoothstep(20.6, 22.2, t) * (1.0 - 0.45 * smoothstep(24.2, 26.2, t))
        )

        let camSpec = CameraSpec(
            position: camPos,
            target: camTarget,
            focalLengthMM: 65.0,
            focusDistance: max(0.5, distV3(camPos, focusPt)),
            fStop: 2.6,
            rollDeg: 0.0,
            exposureOffset: 0.06,
            vignette: 0.28,
            bloom: 0.22,
            saturation: 1.07,
            contrast: 0.08
        )
        applyCamera(camera, spec: camSpec)
    }

    // MARK: - Scene 04 (28.0..<36.0, P21-22, 85mm)
    // Unobstructed shallow-DOF 85mm macro insert on the wooden bench!
    // Characters' arms rest clear out at their sides so ZERO forearms occlude the hero props.
    // Beneath newCardNode ("HARI INI PUTAR PESAN. JANGAN TAHAN DIA.") peeks ONE single blue
    // punched bus ticket (blueTicket1Node; blueTicket2Node.isHidden = true).
    // Smooth optical rack-focus shifts from card (28-30.6s) to single blue ticket (31.9-36.0s),
    // while clickPenNode glides smoothly leftward toward Sari's lap.

    private func updateScene04(
        t: Double,
        seatY: Double,
        benchX: Double,
        benchZ: Double,
        world: WorldSets,
        sari: CharacterRig,
        bima: CharacterRig,
        camera: SCNNode,
        textures: TextureBank
    ) {
        let local = t - 28.0
        let u = clamp01(local / 8.0)

        // Gentle pen draw-back along the wooden bench toward Sari's lap (29.0..34.4s)
        let penDrawT = smootherstep(29.0, 34.4, t)

        // --- Characters Seated Slightly Wider with Arms Pulled Cleanly Out of Hero Macro Frame ---
        var sariPose = baseSariPose(t: t, x: benchX - 0.50, z: benchZ - 0.04)
        sariPose.yawDeg = 16.0
        sariPose.torsoPitchDeg = 3.0
        sariPose.headYawDeg = 20.0
        sariPose.headPitchDeg = 18.0
        sariPose.smile = lerp(0.12, 0.30, smoothstep(30.2, 31.8, t))
        sariPose.browLift = 0.08
        sariPose.browTilt = 0.10
        sariPose.leftArm = outOfWayArm(isLeftArm: true)
        sariPose.rightArm = outOfWayArm(isLeftArm: false)

        var bimaPose = baseBimaPose(t: t, x: benchX + 0.50, z: benchZ - 0.04)
        bimaPose.yawDeg = -16.0
        bimaPose.torsoPitchDeg = 3.0
        bimaPose.headYawDeg = -20.0
        bimaPose.headPitchDeg = 16.0
        bimaPose.smile = lerp(0.18, 0.38, smoothstep(32.0, 34.8, t))
        bimaPose.browLift = 0.12
        bimaPose.rightArm = outOfWayArm(isLeftArm: false)
        bimaPose.leftArm = outOfWayArm(isLeftArm: true)

        sari.apply(pose: sariPose)
        bima.apply(pose: bimaPose)

        // --- 100% Unobstructed Hero Macro Props Laid Flat on Wooden Bench (rx = -90°, +Y up) ---
        // Depth-staggered along Z so the 85mm f/1.55 camera executes a crisp optical rack-focus!
        let envelopePos = v3(benchX - 0.022, seatY + 0.004, benchZ - 0.082)
        let cardPos = v3(benchX - 0.005, seatY + 0.011, benchZ - 0.048)
        let ticketPos = v3(benchX + 0.022, seatY + 0.006, benchZ + 0.048)

        world.envelopeNode.isHidden = false
        world.envelopeNode.position = envelopePos
        world.envelopeNode.eulerAngles = eulerDeg(-90.0, -10.0, 0.0)

        world.newCardNode.isHidden = false
        world.newCardNode.position = cardPos
        world.newCardNode.eulerAngles = eulerDeg(-90.0, -5.0, 0.0)

        // ONE single blue punched bus ticket peeking cleanly out from beneath newCardNode.
        world.blueTicket1Node.isHidden = false
        world.blueTicket1Node.position = ticketPos
        world.blueTicket1Node.eulerAngles = eulerDeg(-90.0, 12.0, 0.0)
        world.blueTicket2Node.isHidden = true

        // Click pen (local Y axis -> flat in XZ via rx = -90°) slides gently leftward toward Sari's lap.
        let penStart = v3(benchX - 0.052, seatY + 0.007, benchZ + 0.090)
        let penEnd = v3(benchX - 0.140, seatY + 0.007, benchZ + 0.108)
        let penPos = lerpV3(penStart, penEnd, penDrawT)
        world.clickPenNode.isHidden = false
        world.clickPenNode.position = penPos
        world.clickPenNode.eulerAngles = eulerDeg(-90.0, lerp(62.0, 80.0, penDrawT), 0.0)

        // Continuity props tucked gracefully out of the hero center in creamy bokeh.
        world.bananaLeafMealNode.isHidden = false
        world.bananaLeafMealNode.position = v3(benchX + 0.25, seatY + 0.006, benchZ - 0.08)
        world.bananaLeafMealNode.eulerAngles = eulerDeg(0.0, 12.0, 0.0)
        world.setEggSplit(1.0)

        world.stopwatchNode.isHidden = false
        world.stopwatchNode.position = v3(benchX - 0.22, seatY + 0.009, benchZ + 0.01)
        world.stopwatchNode.eulerAngles = eulerDeg(-84.0, 14.0, 0.0)
        world.updateStopwatch(seconds: 403.0, running: false, pressed: false, textures: textures)

        sariPose.lookTarget = lerpV3(cardPos, ticketPos, smoothstep(30.5, 32.5, t))
        bimaPose.lookTarget = ticketPos
        sari.apply(pose: sariPose)
        bima.apply(pose: bimaPose)

        // --- Camera: 85mm elevated macro looking cleanly down at bench props (ZERO forearm occlusion!) ---
        let camPos = lerpV3(
            v3(benchX + 0.020, seatY + 1.14, benchZ + 0.90),
            v3(benchX - 0.005, seatY + 1.09, benchZ + 0.84),
            smootherstep(0.0, 1.0, u)
        )
        let camTarget = v3(benchX + 0.00, seatY + 0.01, benchZ + 0.03)

        // Rack-focus: crisp on newCardNode (28.0..30.6s), smoothly glides (30.6..31.9s),
        // locks razor-sharp on blueTicket1Node (31.9..36.0s, including keyframe 32.0s!).
        let rackT = smootherstep(30.6, 31.9, t)
        let dCard = distV3(camPos, cardPos)
        let dTicket = distV3(camPos, ticketPos)
        let focusDist = lerp(dCard, dTicket, rackT)

        let camSpec = CameraSpec(
            position: camPos,
            target: camTarget,
            focalLengthMM: 85.0,
            focusDistance: max(0.3, focusDist),
            fStop: 1.55,
            rollDeg: 0.0,
            exposureOffset: 0.05,
            vignette: 0.28,
            bloom: 0.18,
            saturation: 1.07,
            contrast: 0.10
        )
        applyCamera(camera, spec: camSpec)
    }

    // MARK: - Scene 05 (36.0..<46.0, P23, 50mm)
    // Bima hands blueTicket1Node gently into Sari's hand and taps play on smartphone
    // ("PENGINGAT DARI SARI" / "Tadi malam • 00:18") anchored directly in his fingertips.
    // Smooth emotional rack-focus from Bima's gentle attentive face to Sari's trembling recognition.

    private func updateScene05(
        t: Double,
        seatY: Double,
        benchX: Double,
        benchZ: Double,
        world: WorldSets,
        sari: CharacterRig,
        bima: CharacterRig,
        camera: SCNNode,
        textures: TextureBank
    ) {
        let local = t - 36.0
        let u = clamp01(local / 10.0)
        let breath = sin(t * 1.35)

        let handOverT = smootherstep(36.3, 38.7, t)
        let settleBackT = smootherstep(38.8, 40.8, t)
        let tapPhoneT = smootherstep(40.7, 41.35, t) * (1.0 - smootherstep(41.55, 42.3, t))
        let memoPlaying = (t >= 41.45)
        let memoProgress = memoPlaying ? clamp01((t - 41.45) / 11.4) : 0.0
        let recognitionT = smootherstep(41.6, 43.2, t)

        // Subtle 10 cm Z-stagger creates ~0.43 m optical depth separation along 3/4 camera axis for real rack-focus.
        var sariPose = baseSariPose(t: t, x: benchX - 0.33, z: benchZ - 0.04)
        sariPose.yawDeg = 24.0
        sariPose.torsoPitchDeg = 3.5 + 1.5 * recognitionT + 0.6 * breath
        sariPose.headYawDeg = lerp(22.0, 26.0, smoothstep(38.0, 41.2, t))
        // Subtle resigned nod on "Putar." (40.0..41.2s)
        let nod = sin(clamp01((t - 40.0) / 1.1) * Double.pi) * (t >= 40.0 && t <= 41.1 ? 1.0 : 0.0)
        sariPose.headPitchDeg = 4.0 + 5.0 * nod + 2.5 * recognitionT
        sariPose.headRollDeg = lerp(-1.5, 3.0, recognitionT) + 0.8 * sin(t * 2.2) * recognitionT
        sariPose.smile = lerp(0.04, -0.14, smoothstep(38.5, 40.8, t)) - 0.10 * recognitionT
        sariPose.browLift = lerp(0.05, 0.22, recognitionT)
        sariPose.browTilt = lerp(0.20, 0.58, recognitionT)

        // Sari's left arm reaches politely to receive blueTicket1Node, then settles cleanly near her chest (clear of phone!).
        var sariLeft = ArmPose()
        sariLeft.shoulderPitch = lerp(0.54, 0.42, settleBackT) + 0.015 * breath
        sariLeft.shoulderRoll = -0.02
        sariLeft.shoulderYaw = lerp(0.18, -0.02, settleBackT)
        sariLeft.elbowBend = lerp(1.06, 1.48, settleBackT)
        sariLeft.forearmTwist = -0.16
        sariLeft.wristPitch = 0.10
        sariLeft.fingerCurl = lerp(0.24, 0.54, handOverT)
        sariLeft.thumbCurl = lerp(0.20, 0.46, handOverT)
        sariPose.leftArm = sariLeft
        sariPose.rightArm = restingLapArm(isLeftArm: false, curl: 0.36)

        // --- Bima Pose (Foreground-right on 3/4 axis, gentle attentive presence) ---
        var bimaPose = baseBimaPose(t: t, x: benchX + 0.33, z: benchZ + 0.06)
        bimaPose.yawDeg = -28.0
        bimaPose.torsoPitchDeg = 4.5 + 0.6 * breath
        bimaPose.headYawDeg = -26.0
        bimaPose.headPitchDeg = lerp(5.0, 2.5, smoothstep(38.8, 41.6, t))
        bimaPose.headRollDeg = -2.0
        bimaPose.smile = lerp(0.10, -0.02, recognitionT)
        bimaPose.browLift = 0.16
        bimaPose.browTilt = lerp(0.14, 0.34, recognitionT)

        // Bima's right arm (inner) hands blue ticket to Sari, then taps play on his smartphone, then rests softly.
        var bimaRight = ArmPose()
        let handingPhase = 1.0 - smoothstep(38.6, 39.8, t)
        bimaRight.shoulderPitch = lerp(0.36, 0.62, max(handingPhase, tapPhoneT))
        bimaRight.shoulderRoll = -0.02
        bimaRight.shoulderYaw = lerp(-0.08, -0.22, handingPhase) + 0.10 * tapPhoneT
        bimaRight.elbowBend = lerp(1.12, 1.00, handingPhase) + 0.34 * tapPhoneT
        bimaRight.forearmTwist = 0.14
        bimaRight.wristPitch = -0.08 * tapPhoneT
        bimaRight.fingerCurl = lerp(0.46, 0.28, handOverT)
        bimaRight.thumbCurl = 0.34
        bimaRight.indexRelease = 0.58 * tapPhoneT

        // Bima's left arm (outer, swinging inward via -shoulderYaw) holds smartphone steadily in view!
        var bimaLeft = ArmPose()
        bimaLeft.shoulderPitch = 0.56 + 0.015 * breath
        bimaLeft.shoulderRoll = 0.02
        bimaLeft.shoulderYaw = -0.24
        bimaLeft.elbowBend = 1.44
        bimaLeft.forearmTwist = -0.24
        bimaLeft.wristPitch = 0.14
        bimaLeft.fingerCurl = 0.58
        bimaLeft.thumbCurl = 0.44

        bimaPose.rightArm = bimaRight
        bimaPose.leftArm = bimaLeft

        sari.apply(pose: sariPose)
        bima.apply(pose: bimaPose)
        let sariEye = sari.worldEyePosition()
        let bimaEye = bima.worldEyePosition()
        let sariLHand = sari.worldLeftHandPosition()
        let bimaRHand = bima.worldRightHandPosition()
        let bimaLHand = bima.worldLeftHandPosition()

        // --- Hand-Anchored Props (zero floating gap!) ---
        // Single blue bus ticket transfers cleanly from Bima's right fingertips directly into Sari's left fingertips.
        let ticketFrom = addV3(bimaRHand, v3(-0.012, 0.010, 0.020))
        let ticketTo = addV3(sariLHand, v3(0.010, 0.016, 0.024))
        var ticketPos = lerpV3(ticketFrom, ticketTo, handOverT)
        ticketPos.y += CGFloat(0.022 * sin(handOverT * Double.pi))

        world.blueTicket1Node.isHidden = false
        world.blueTicket1Node.position = ticketPos
        world.blueTicket1Node.eulerAngles = eulerDeg(
            lerp(-18.0, -14.0, handOverT),
            lerp(-16.0, 22.0, handOverT),
            lerp(-5.0, 6.0, handOverT)
        )
        world.blueTicket2Node.isHidden = true

        // Smartphone anchored DIRECTLY in Bima's left hand fingertips showing "PENGINGAT DARI SARI".
        let phonePos = addV3(bimaLHand, v3(-0.014, 0.028, 0.022))
        world.smartphoneNode.isHidden = false
        world.smartphoneNode.position = phonePos
        world.smartphoneNode.eulerAngles = eulerDeg(-14.0, 22.0, -4.0)
        world.updatePhone(
            title: "PENGINGAT DARI SARI",
            subtitle: "Tadi malam • 00:18",
            progress: memoProgress,
            playing: memoPlaying,
            time: t,
            textures: textures
        )

        // Quiet bench continuity props laid flat on wooden slats.
        world.newCardNode.isHidden = false
        world.newCardNode.position = v3(benchX - 0.02, seatY + 0.005, benchZ + 0.02)
        world.newCardNode.eulerAngles = eulerDeg(-90.0, -8.0, 0.0)

        world.stopwatchNode.isHidden = false
        world.stopwatchNode.position = v3(benchX - 0.18, seatY + 0.010, benchZ + 0.08)
        world.stopwatchNode.eulerAngles = eulerDeg(-78.0, 14.0, 0.0)
        world.updateStopwatch(seconds: 403.0, running: false, pressed: false, textures: textures)

        // Gaze refinement: Sari looks at phone when her voice starts, then trembles with recognition.
        let sariLookPt = lerpV3(bimaEye, phonePos, smoothstep(40.8, 42.2, t))
        sariPose.lookTarget = sariLookPt
        bimaPose.lookTarget = lerpV3(phonePos, sariEye, smoothstep(41.2, 42.4, t))
        sari.apply(pose: sariPose)
        bima.apply(pose: bimaPose)

        // --- Camera: 50mm oblique 3/4 two-shot with emotional rack-focus (Bima -> Sari) ---
        let midEyeY = 0.5 * (Double(sariEye.y) + Double(bimaEye.y))
        let camPos = lerpV3(
            v3(benchX + 1.72, midEyeY - 0.06, benchZ + 2.86),
            v3(benchX + 1.60, midEyeY - 0.08, benchZ + 2.70),
            smootherstep(0.0, 1.0, u)
        )
        let camTarget = v3(benchX + 0.00, midEyeY - 0.18, benchZ + 0.01)

        // Smooth emotional rack-focus from Bima's gentle attentive face (36..39.6s)
        // across to Sari's trembling recognition (39.6..42.0s, razor-sharp on Sari at keyframe 42.5s!).
        let rackT = smootherstep(39.6, 42.0, t)
        let dBima = distV3(camPos, bimaEye)
        let dSari = distV3(camPos, sariEye)
        let focusDist = lerp(dBima, dSari, rackT)

        let camSpec = CameraSpec(
            position: camPos,
            target: camTarget,
            focalLengthMM: 50.0,
            focusDistance: max(0.5, focusDist),
            fStop: 1.65,
            rollDeg: 0.0,
            exposureOffset: 0.04,
            vignette: 0.30,
            bloom: 0.22,
            saturation: 1.04,
            contrast: 0.09
        )
        applyCamera(camera, spec: camSpec)
    }

    // MARK: - Scene 06 (46.0..<56.0, P24, 65mm)
    // 46.0..51.5s: 100% unobstructed 65mm macro insert showing old kiosk shift photo (sage-green apron,
    //   no orange patch) lying flat beside her city job placement letter (SURAT PENEMPATAN KERJA • SENIN).
    // 51.5..56.0s: Cut gently back to Sari's close portrait & hands — stopwatch anchored in her hand
    //   already stopped at 06:43, thumb hovering millimeters above the stop plunger without pressing it.

    private func updateScene06(
        t: Double,
        seatY: Double,
        benchX: Double,
        benchZ: Double,
        world: WorldSets,
        sari: CharacterRig,
        bima: CharacterRig,
        camera: SCNNode,
        textures: TextureBank
    ) {
        let memoPlaying = (t < 52.85)
        let memoProgress = clamp01((t - 41.45) / 11.4)

        if t < 51.5 {
            // --- Shot 6A (46.0..<51.5): Unobstructed 65mm Macro Insert of Old Shift Photo & Job Letter ---
            let u = clamp01((t - 46.0) / 5.5)

            // Characters seated cleanly wider with arms tucked clear at outer sides (ZERO forearm occlusion!).
            var sariPose = baseSariPose(t: t, x: benchX - 0.54, z: benchZ - 0.04)
            sariPose.yawDeg = 16.0
            sariPose.smile = -0.18
            sariPose.browTilt = 0.45
            sariPose.leftArm = outOfWayArm(isLeftArm: true)
            sariPose.rightArm = outOfWayArm(isLeftArm: false)

            var bimaPose = baseBimaPose(t: t, x: benchX + 0.54, z: benchZ - 0.04)
            bimaPose.yawDeg = -18.0
            bimaPose.smile = -0.04
            bimaPose.browTilt = 0.30
            bimaPose.rightArm = outOfWayArm(isLeftArm: false)
            bimaPose.leftArm = outOfWayArm(isLeftArm: true)

            sari.apply(pose: sariPose)
            bima.apply(pose: bimaPose)

            // Hero tabletop props laid 100% FLAT on the wooden bench slats (rx = -90°, +Y up)
            // cleanly framed above the subtitle bar for a crisp 9:16 editorial composition.
            let letterPos = v3(benchX + 0.052, seatY + 0.005, benchZ - 0.062)
            let photoPos = v3(benchX - 0.072, seatY + 0.013, benchZ + 0.045)

            world.jobLetterNode.isHidden = false
            world.jobLetterNode.position = letterPos
            world.jobLetterNode.eulerAngles = eulerDeg(-90.0, -4.0, 0.0)

            world.oldShiftPhotoNode.isHidden = false
            world.oldShiftPhotoNode.position = photoPos
            world.oldShiftPhotoNode.eulerAngles = eulerDeg(-90.0, 7.0, 0.0)

            // Single blue punched bus ticket resting flat at lower-right (well above subtitle).
            world.blueTicket1Node.isHidden = false
            world.blueTicket1Node.position = v3(benchX + 0.070, seatY + 0.011, benchZ + 0.098)
            world.blueTicket1Node.eulerAngles = eulerDeg(-90.0, -14.0, 0.0)
            world.blueTicket2Node.isHidden = true

            // Smartphone resting flat at upper-left corner continuing the recorded voice memo.
            world.smartphoneNode.isHidden = false
            world.smartphoneNode.position = v3(benchX - 0.105, seatY + 0.009, benchZ - 0.125)
            world.smartphoneNode.eulerAngles = eulerDeg(-90.0, 10.0, 0.0)
            world.updatePhone(
                title: "PENGINGAT DARI SARI",
                subtitle: "Tadi malam • 00:18",
                progress: memoProgress,
                playing: memoPlaying,
                time: t,
                textures: textures
            )

            // Stopped 06:43 stopwatch resting softly near far-left edge.
            world.stopwatchNode.isHidden = false
            world.stopwatchNode.position = v3(benchX - 0.165, seatY + 0.010, benchZ + 0.105)
            world.stopwatchNode.eulerAngles = eulerDeg(-82.0, 14.0, 0.0)
            world.updateStopwatch(seconds: 403.0, running: false, pressed: false, textures: textures)

            // 65mm steep elevated macro: both oldShiftPhotoNode & jobLetterNode 100% unobstructed & sharp at 49.0s!
            let camPos = lerpV3(
                v3(benchX - 0.015, seatY + 1.44, benchZ + 0.82),
                v3(benchX + 0.010, seatY + 1.38, benchZ + 0.76),
                smootherstep(0.0, 1.0, u)
            )
            let camTarget = v3(benchX + 0.00, seatY + 0.01, benchZ + 0.02)
            let focusPt = lerpV3(photoPos, lerpV3(photoPos, letterPos, 0.45), smoothstep(46.8, 48.8, t))

            let camSpec = CameraSpec(
                position: camPos,
                target: camTarget,
                focalLengthMM: 65.0,
                focusDistance: max(0.35, distV3(camPos, focusPt)),
                fStop: 2.8,
                rollDeg: 0.0,
                exposureOffset: 0.06,
                vignette: 0.26,
                bloom: 0.20,
                saturation: 1.05,
                contrast: 0.09
            )
            applyCamera(camera, spec: camSpec)
        } else {
            // --- Shot 6B (51.5..<56.0): Sari's Close Portrait & Hand Hovering Above Stopped 06:43 Stopwatch ---
            let u = clamp01((t - 51.5) / 4.5)
            let breath = sin(t * 1.25)
            let speakRise = smootherstep(52.7, 54.0, t)

            var sariPose = baseSariPose(t: t, x: benchX - 0.34, z: benchZ)
            sariPose.yawDeg = 16.0
            sariPose.torsoPitchDeg = 3.0 + 0.6 * breath
            sariPose.headYawDeg = lerp(8.0, 18.0, speakRise)
            sariPose.headPitchDeg = lerp(12.0, 2.5, speakRise)
            sariPose.headRollDeg = lerp(-3.0, -1.5, speakRise)
            // Quiet bittersweet acceptance: "Aku nggak nyangka dia beneran mau."
            sariPose.smile = lerp(-0.16, 0.07, smootherstep(53.0, 55.4, t))
            sariPose.browLift = lerp(0.14, 0.24, speakRise)
            sariPose.browTilt = lerp(0.50, 0.40, speakRise)

            // Left hand cradles stopped 06:43 stopwatch cleanly in lower portrait third.
            var sariCradle = ArmPose()
            sariCradle.shoulderPitch = 0.56 + 0.015 * breath
            sariCradle.shoulderRoll = -0.02
            sariCradle.shoulderYaw = -0.14
            sariCradle.elbowBend = 1.44
            sariCradle.forearmTwist = -0.28
            sariCradle.wristPitch = 0.14
            sariCradle.fingerCurl = 0.52
            sariCradle.thumbCurl = 0.36

            // Right hand swings inward (+shoulderYaw) hovering millimeters above the stop plunger WITHOUT pressing it!
            let hoverTremor = 0.018 * sin(t * 2.6)
            var sariHover = ArmPose()
            sariHover.shoulderPitch = 0.62 + hoverTremor
            sariHover.shoulderRoll = 0.02
            sariHover.shoulderYaw = 0.26
            sariHover.elbowBend = 1.48
            sariHover.forearmTwist = 0.16
            sariHover.wristPitch = -0.06 + hoverTremor
            sariHover.fingerCurl = 0.44
            sariHover.thumbCurl = 0.14 // poised open millimeters above plunger, never pressing
            sariHover.indexRelease = 0.22

            sariPose.leftArm = sariCradle
            sariPose.rightArm = sariHover

            var bimaPose = baseBimaPose(t: t, x: benchX + 0.34, z: benchZ)
            bimaPose.yawDeg = -22.0
            bimaPose.headYawDeg = -24.0
            bimaPose.smile = -0.02
            bimaPose.browTilt = 0.30
            bimaPose.rightArm = restingLapArm(isLeftArm: false, curl: 0.32)
            bimaPose.leftArm = restingLapArm(isLeftArm: true, curl: 0.32)

            sari.apply(pose: sariPose)
            bima.apply(pose: bimaPose)
            let sariEye = sari.worldEyePosition()
            let bimaEye = bima.worldEyePosition()
            let sariLHand = sari.worldLeftHandPosition()

            // Chrome stopwatch anchored DIRECTLY in Sari's left hand, already stopped at 06:43 (pressed: false!).
            let watchPos = addV3(sariLHand, v3(0.008, 0.020, 0.024))
            world.stopwatchNode.isHidden = false
            world.stopwatchNode.position = watchPos
            world.stopwatchNode.eulerAngles = eulerDeg(-18.0, 14.0, 0.0)
            world.updateStopwatch(seconds: 403.0, running: false, pressed: false, textures: textures)

            // Photo, job letter, and smartphone rest flat on the bench beside her.
            world.oldShiftPhotoNode.isHidden = false
            world.oldShiftPhotoNode.position = v3(benchX - 0.06, seatY + 0.010, benchZ + 0.08)
            world.oldShiftPhotoNode.eulerAngles = eulerDeg(-90.0, 10.0, 0.0)

            world.jobLetterNode.isHidden = false
            world.jobLetterNode.position = v3(benchX + 0.06, seatY + 0.005, benchZ - 0.02)
            world.jobLetterNode.eulerAngles = eulerDeg(-90.0, -6.0, 0.0)

            world.smartphoneNode.isHidden = false
            world.smartphoneNode.position = v3(benchX + 0.14, seatY + 0.009, benchZ + 0.10)
            world.smartphoneNode.eulerAngles = eulerDeg(-90.0, -14.0, 0.0)
            world.updatePhone(
                title: "PENGINGAT DARI SARI",
                subtitle: "Tadi malam • 00:18",
                progress: memoProgress,
                playing: memoPlaying,
                time: t,
                textures: textures
            )

            // Sari glances from stopped stopwatch gently up toward Bima as she confesses.
            sariPose.lookTarget = lerpV3(watchPos, bimaEye, speakRise)
            bimaPose.lookTarget = sariEye
            sari.apply(pose: sariPose)
            bima.apply(pose: bimaPose)

            // 65mm intimate portrait: Sari's glistening face in upper third + 06:43 stopwatch & hovering thumb below.
            let eyeY = Double(sariEye.y)
            let camPos = lerpV3(
                v3(benchX - 0.18, eyeY - 0.10, benchZ + 2.18),
                v3(benchX - 0.20, eyeY - 0.11, benchZ + 2.02),
                smootherstep(0.0, 1.0, u)
            )
            let camTarget = v3(benchX - 0.29, eyeY - 0.17, benchZ + 0.10)
            let focusPt = lerpV3(watchPos, sariEye, smootherstep(51.7, 52.6, t))

            let camSpec = CameraSpec(
                position: camPos,
                target: camTarget,
                focalLengthMM: 65.0,
                focusDistance: max(0.35, distV3(camPos, focusPt)),
                fStop: 1.9,
                rollDeg: 0.0,
                exposureOffset: 0.04,
                vignette: 0.32,
                bloom: 0.22,
                saturation: 1.03,
                contrast: 0.09
            )
            applyCamera(camera, spec: camSpec)
        }
    }

    // MARK: - Character Pose & Procedural Acting Helpers

    private func baseSariPose(t: Double, x: Double, z: Double) -> CharacterPose {
        var p = CharacterPose()
        p.position = v3(x, 0.0, z)
        p.seated = true
        p.visible = true
        p.showOrangePatch = true
        p.showGreenApron = false
        p.showPocketEnvelope = false
        p.breathPhase = t
        p.blink = naturalBlink(at: t, period: 3.7, phase: 0.6)
        p.mouthOpen = speechMouth(at: t, spans: Self.sariSpeechSpans, seed: 1.3)
        return p
    }

    private func baseBimaPose(t: Double, x: Double, z: Double) -> CharacterPose {
        var p = CharacterPose()
        p.position = v3(x, 0.0, z)
        p.seated = true
        p.visible = true
        p.showOrangePatch = false
        p.showGreenApron = false
        p.showPocketEnvelope = false // envelope is out on the bench/hand throughout E02
        p.breathPhase = t + 0.7
        p.blink = naturalBlink(at: t, period: 4.1, phase: 1.9)
        p.mouthOpen = speechMouth(at: t, spans: Self.bimaSpeechSpans, seed: 2.7)
        return p
    }

    private func restingLapArm(isLeftArm: Bool, curl: Double) -> ArmPose {
        var a = ArmPose()
        a.shoulderPitch = 0.26
        a.shoulderRoll = 0.06
        a.shoulderYaw = isLeftArm ? -0.06 : 0.06
        a.elbowBend = 0.90
        a.forearmTwist = 0.14
        a.wristPitch = 0.04
        a.fingerCurl = curl
        a.thumbCurl = curl * 0.8
        return a
    }

    /// Arms relaxed cleanly outward/back at the character's outer sides during macro tabletop inserts
    /// so forearms & hands never block hero bench props.
    private func outOfWayArm(isLeftArm: Bool) -> ArmPose {
        var a = ArmPose()
        a.shoulderPitch = -0.08
        a.shoulderRoll = 0.28
        a.shoulderYaw = isLeftArm ? 0.18 : -0.18
        a.elbowBend = 0.24
        a.forearmTwist = 0.08
        a.wristPitch = 0.0
        a.fingerCurl = 0.28
        a.thumbCurl = 0.22
        return a
    }

    /// Natural eye blink curve (~0.18s duration); guaranteed open on all 6 E02 keyframes.
    private func naturalBlink(at t: Double, period: Double, phase: Double) -> Double {
        let local = (t + phase).truncatingRemainder(dividingBy: period)
        if local < 0.07 {
            return smoothstep(0.0, 0.07, local)
        } else if local < 0.18 {
            return 1.0 - smoothstep(0.07, 0.18, local)
        }
        return 0.0
    }

    /// Natural syllable-cadence mouth articulation strictly locked to SRT speech spans.
    private func speechMouth(at t: Double, spans: [(Double, Double)], seed: Double) -> Double {
        for span in spans {
            let start = span.0
            let end = span.1
            if t >= start && t <= end {
                let envIn = smoothstep(start, start + 0.12, t)
                let envOut = 1.0 - smoothstep(end - 0.14, end, t)
                let env = envIn * envOut
                let wave1 = 0.5 + 0.5 * sin(t * 14.5 + seed)
                let wave2 = 0.5 + 0.5 * sin(t * 23.0 + seed * 1.9)
                let phraseDip = 0.72 + 0.28 * sin(t * 4.8 + seed * 0.7)
                let open = (0.14 + 0.44 * (0.62 * wave1 + 0.38 * wave2)) * phraseDip
                return clamp01(open * env)
            }
        }
        return 0.0
    }

    @inline(__always)
    private func eulerDeg(_ rx: Double, _ ry: Double, _ rz: Double) -> SCNVector3 {
        return SCNVector3(deg2rad(rx), deg2rad(ry), deg2rad(rz))
    }
}
