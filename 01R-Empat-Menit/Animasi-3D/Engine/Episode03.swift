import Foundation
import SceneKit
import CoreGraphics
import Darwin

// MARK: - Episode 03 Director · Yang Mulai Duluan (66.0s · 6 Scenes · P25–P42)

final class Episode03Director: EpisodeDirector {
    let episodeNumber: Int = 3
    let title: String = "E03 · Yang Mulai Duluan"
    let duration: Double = 66.0

    let keyframeTimes: [(name: String, time: Double)] = [
        ("E03_S01_Ditolak", 2.2),
        ("E03_S02_KilasBalik", 14.5),
        ("E03_S03_AmplopSore", 25.5),
        ("E03_S04_PelatSari", 36.5),
        ("E03_S05_DuaKarcis", 47.0),
        ("E03_S06_BusEnamDetik", 63.0)
    ]

    // Static dialogue timing windows aligned with E03/ID.srt & E03/Dubbing.md (zero per-frame allocation)
    private static let bimaSpeechWindows: [(Double, Double, Double)] = [
        (0.10, 1.55, 0.72),   // "Saya udah coba."
        (1.75, 3.40, 0.78),   // "Tangan saya ditolak."
        (5.90, 8.70, 0.74),   // "Kok sekarang saya dipanggil Mas juga?"
        (12.50, 13.75, 0.80), // "Aku tulis aja."
        (13.95, 16.20, 0.84), // "Pacarmu namanya Sari."
        (34.00, 36.70, 0.72), // "Kalau Mbak lupa, saya harus bilang apa?"
        (41.50, 44.40, 0.74), // "Mbak, ini surat kerjanya. Tadi dititipin."
        (47.00, 50.20, 0.72), // "Sama ini. Karcis Mbak."
        (54.00, 56.90, 0.78), // "Baru enam detik."
        (59.50, 62.30, 0.76)  // "Dulu saya butuh empat menit."
    ]

    private static let sariSpeechWindows: [(Double, Double, Double)] = [
        (3.60, 5.60, 0.68),   // "Sehari sekali, Mas."
        (9.30, 12.30, 0.76),  // "Besok kalau kamu lupa, gimana?"
        (16.40, 19.80, 0.78), // "Terus aku tiap minggu tinggal nagih jadi pacar?"
        (20.20, 22.80, 0.68), // "Makanya aku cuma boleh nunggu."
        (23.00, 25.85, 0.74), // "Tapi tiap kamu nanya namaku lagi..." (breath hold 25.85..26.50)
        (26.50, 30.50, 0.76), // "aku masih ingat rasanya jadi pacarmu dua tahun."
        (31.20, 33.70, 0.72), // "Aku mau beli satu kursi lagi."
        (37.00, 38.70, 0.72), // "Jangan bilang kita pacaran."
        (38.90, 40.60, 0.72), // "Kenalan aja, kalau mau."
        (44.80, 46.50, 0.72), // "Oh, makasih, Mas."
        (51.20, 53.60, 0.74), // "Mas, boleh pinjem pulpen?"
        (57.20, 59.20, 0.76), // "Hah? Saya balikin, kok."
        (62.60, 65.60, 0.85)  // "Buat minjem pulpen doang?"
    ]

    init() {}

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
        let clampedT = clamp(t, 0.0, duration)
        world.resetPropsForFrame()
        overlayBadge = nil

        if clampedT < 9.0 {
            updateScene01(t: clampedT, world: world, sari: sari, bima: bima, camera: camera, textures: textures, overlayBadge: &overlayBadge)
        } else if clampedT < 20.0 {
            updateScene02(t: clampedT, world: world, sari: sari, bima: bima, camera: camera, textures: textures, overlayBadge: &overlayBadge)
        } else if clampedT < 31.0 {
            updateScene03(t: clampedT, world: world, sari: sari, bima: bima, camera: camera, textures: textures, overlayBadge: &overlayBadge)
        } else if clampedT < 41.0 {
            updateScene04(t: clampedT, world: world, sari: sari, bima: bima, camera: camera, textures: textures, overlayBadge: &overlayBadge)
        } else if clampedT < 51.0 {
            updateScene05(t: clampedT, world: world, sari: sari, bima: bima, camera: camera, textures: textures, overlayBadge: &overlayBadge)
        } else {
            updateScene06(t: clampedT, world: world, sari: sari, bima: bima, camera: camera, textures: textures, overlayBadge: &overlayBadge)
        }
    }

    // MARK: - Scene 01 (0.0..<9.0) · P25–27 · 70mm · Sunset · Badge "16.48"

    private func updateScene01(
        t: Double,
        world: WorldSets,
        sari: CharacterRig,
        bima: CharacterRig,
        camera: SCNNode,
        textures: TextureBank,
        overlayBadge: inout String?
    ) {
        world.setEnvironment(busMode: false, timeOfDay: .sunset, textures: textures, busScrollOffset: 0.0)
        overlayBadge = "16.48"

        let sariMouth = speechMouth(at: t, windows: Self.sariSpeechWindows)
        let bimaMouth = speechMouth(at: t, windows: Self.bimaSpeechWindows)
        let sariBlink = naturalBlink(at: t, seed: 1.3)
        let bimaBlink = naturalBlink(at: t, seed: 2.7)

        let platePos = WorldSets.copperPlateWorldPos
        let benchPos = WorldSets.benchCenterPos
        let benchY = Double(WorldSets.benchSeatY)

        if t < 4.2 {
            // Shot 1A (0.0–4.2s, P25): Bima's terracotta-sleeved right hand enters from FRAME RIGHT
            // and presses flat DEAD-CENTER onto the exact 4-screw oxidized copper plate;
            // single dull shallow bump, ZERO water flows, hand lifts calmly back without shaking machine.
            // Keyframe "E03_S01_Ditolak" at t = 2.2s.
            let reachIn = smootherstep(0.10, 0.85, t)
            let withdraw = smootherstep(2.65, 3.95, t)
            let handOnPlate = clamp01(reachIn * (1.0 - withdraw))

            // Single dull shallow bump around t = 1.18s — rejected, no double click
            let dullBump = pulse(t, center: 1.18, halfWidth: 0.16) * 0.0022
            let platePress = handOnPlate * 0.0042 + dullBump
            world.setCopperPlatePress(platePress)
            world.updateWater(flow: 0.0, time: t)

            // Dry uncapped second jerrycan (no red string) waiting empty beneath dry brass tap
            world.setJerrycan(
                position: WorldSets.jerrycanUnderTapPos,
                yawDeg: -12.0,
                showCap: false,
                showRedString: false,
                visible: true
            )

            // Bima turned left (-84°) so his terracotta-sleeved right arm enters cleanly from FRAME RIGHT (+X -> 0.02)
            var bimaPose = CharacterPose()
            bimaPose.position = v3(0.46, 0.0, -0.10)
            bimaPose.yawDeg = -84.0
            bimaPose.torsoPitchDeg = lerp(6.0, 12.0, handOnPlate)
            bimaPose.torsoRollDeg = -1.5 * handOnPlate + sin(t * 0.85) * 0.35
            bimaPose.headYawDeg = 4.0
            bimaPose.headPitchDeg = lerp(8.0, 18.0, handOnPlate)
            bimaPose.blink = bimaBlink
            bimaPose.smile = lerp(-0.06, -0.14, smoothstep(1.2, 2.5, t))
            bimaPose.mouthOpen = bimaMouth
            bimaPose.browLift = -0.12
            bimaPose.browTilt = 0.36
            bimaPose.breathPhase = t
            bimaPose.showPocketEnvelope = true

            // Right arm flat palm-down (+forearmTwist = 1.45 turns palm straight down -Y onto copper plate!)
            var bimaRight = ArmPose()
            bimaRight.shoulderPitch = lerp(0.64, 0.86, handOnPlate)
            bimaRight.shoulderRoll = 0.04
            bimaRight.shoulderYaw = -0.06
            bimaRight.elbowBend = lerp(0.62, 0.40, handOnPlate)
            bimaRight.forearmTwist = lerp(0.85, 1.45, handOnPlate)
            bimaRight.wristPitch = 0.0
            bimaRight.wristYaw = lerp(-0.08, -0.22, handOnPlate)
            bimaRight.fingerCurl = lerp(0.30, 0.03, handOnPlate)
            bimaRight.thumbCurl = lerp(0.24, 0.06, handOnPlate)
            bimaPose.rightArm = bimaRight

            var bimaLeft = ArmPose()
            bimaLeft.shoulderPitch = 0.24
            bimaLeft.shoulderRoll = 0.08
            bimaLeft.elbowBend = 0.56
            bimaLeft.fingerCurl = 0.34
            bimaPose.leftArm = bimaLeft

            // Exact 2-pass alignment: locks Bima's right palm DEAD-CENTER onto copperPlateWorldPos!
            // Enters smoothly from right (+X) and lifts calmly back right/up on withdrawal.
            let slideRight = lerp(0.16, 0.0, reachIn) + withdraw * 0.14
            let liftY = lerp(0.075, 0.0, reachIn) + withdraw * 0.075
            let desiredBimaPalm = v3(
                Double(platePos.x) + slideRight,
                Double(platePos.y) + 0.015 - platePress + liftY,
                Double(platePos.z) - 0.004
            )
            bimaPose.lookTarget = platePos
            alignRightHand(of: bima, pose: &bimaPose, to: desiredBimaPalm)

            // Sari stands quietly further back-left behind counter
            var sariPose = CharacterPose()
            sariPose.position = v3(-0.62, 0.0, -0.46)
            sariPose.yawDeg = 46.0
            sariPose.torsoPitchDeg = 2.0
            sariPose.headYawDeg = 8.0
            sariPose.headPitchDeg = 10.0
            sariPose.blink = sariBlink
            sariPose.smile = 0.04
            sariPose.mouthOpen = sariMouth
            sariPose.browTilt = 0.20
            sariPose.breathPhase = t
            sariPose.showOrangePatch = true
            sariPose.showGreenApron = false
            sariPose.leftArm = relaxedStandingArm(side: 1.0)
            sariPose.rightArm = relaxedStandingArm(side: -1.0)
            sariPose.lookTarget = platePos
            sari.apply(pose: sariPose)

            // P25 camera (70mm, matching E01 P07 / E03 P35 high-angle copper-plate framing, warm sunset exposure)
            let p = smootherstep(0.0, 4.2, t)
            let camPos = v3(lerp(-0.04, -0.01, p), lerp(1.76, 1.70, p), lerp(1.88, 1.78, p))
            let camTarget = v3(0.05, 0.97, 0.12)
            applyCamera(camera, spec: CameraSpec(
                position: camPos,
                target: camTarget,
                focalLengthMM: 70.0,
                focusDistance: distV3(camPos, platePos),
                fStop: 2.2,
                rollDeg: -1.0,
                exposureOffset: 0.22,
                vignette: 0.26,
                bloom: 0.24,
                saturation: 1.08,
                contrast: 0.08
            ))
        } else {
            // Shot 1B (4.2–9.0s, P26–27): Cut to wooden bench — ONE single blue bus ticket rests flat alone on plank
            world.setCopperPlatePress(0.0)
            world.updateWater(flow: 0.0, time: t)
            world.setJerrycan(position: WorldSets.jerrycanUnderTapPos, yawDeg: -10.0, showCap: true, showRedString: false, visible: false)

            let localP = smootherstep(4.2, 9.0, t)
            let bimaHurt = smoothstep(5.6, 6.8, t)

            // ONE single blue ticket lying FLAT FACE-UP alone on wooden bench plank (blueTicket2Node stays hidden)
            world.blueTicket1Node.isHidden = false
            world.blueTicket1Node.position = v3(-0.02, benchY + 0.002, Double(benchPos.z) + 0.07)
            world.blueTicket1Node.eulerAngles = v3(-Double.pi * 0.5, 0.16, 0.0)

            var sariPose = CharacterPose()
            sariPose.position = v3(-0.35, 0.0, Double(benchPos.z))
            sariPose.yawDeg = 16.0
            sariPose.seated = true
            sariPose.torsoPitchDeg = 3.0
            sariPose.torsoRollDeg = -1.2 + sin(t * 0.8) * 0.4
            sariPose.headYawDeg = lerp(6.0, 20.0, smoothstep(6.2, 7.8, t))
            sariPose.headPitchDeg = lerp(10.0, -2.0, smoothstep(6.4, 8.0, t))
            sariPose.blink = sariBlink
            sariPose.smile = 0.06
            sariPose.mouthOpen = sariMouth
            sariPose.browLift = -0.05
            sariPose.browTilt = 0.18
            sariPose.breathPhase = t
            sariPose.showOrangePatch = true
            sariPose.showGreenApron = false
            sariPose.leftArm = seatedLapArm(inward: 0.12)
            sariPose.rightArm = seatedLapArm(inward: -0.10)

            var bimaPose = CharacterPose()
            bimaPose.position = v3(0.35, 0.0, Double(benchPos.z))
            bimaPose.yawDeg = -28.0
            bimaPose.seated = true
            bimaPose.torsoPitchDeg = 3.5 + bimaHurt * 2.0
            bimaPose.torsoRollDeg = 1.0 + sin(t * 0.75) * 0.4
            bimaPose.headYawDeg = -16.0
            bimaPose.headPitchDeg = lerp(2.0, -3.0, bimaHurt) + sin(t * 3.2) * bimaMouth * 2.0
            bimaPose.blink = bimaBlink
            bimaPose.smile = lerp(0.05, -0.10, bimaHurt)
            bimaPose.mouthOpen = bimaMouth
            bimaPose.browLift = lerp(0.0, 0.18, bimaHurt)
            bimaPose.browTilt = lerp(0.18, 0.46, bimaHurt)
            bimaPose.breathPhase = t
            bimaPose.showPocketEnvelope = true
            bimaPose.leftArm = seatedLapArm(inward: 0.14)
            bimaPose.rightArm = seatedLapArm(inward: -0.14)

            let (sariEye, bimaEye) = applyPosesAndFetchEyes(sari: sari, sariPose: &sariPose, bima: bima, bimaPose: &bimaPose)
            let ticketPos = world.blueTicket1Node.position
            let sariLookBlend = smoothstep(6.2, 7.6, t)
            sariPose.lookTarget = lerpV3(ticketPos, bimaEye, sariLookBlend)
            bimaPose.lookTarget = lerpV3(ticketPos, sariEye, smoothstep(4.8, 5.9, t))
            sari.apply(pose: sariPose)
            bima.apply(pose: bimaPose)

            let avgEyeY = clamp(0.5 * (Double(sariEye.y) + Double(bimaEye.y)), 0.96, 1.32)
            let camPos = v3(lerp(-0.04, 0.08, localP), avgEyeY + 0.04, Double(benchPos.z) + lerp(5.00, 4.62, localP))
            let camTarget = v3(lerp(-0.02, 0.05, localP), avgEyeY - 0.24, Double(benchPos.z) + 0.05)
            applyCamera(camera, spec: CameraSpec(
                position: camPos,
                target: camTarget,
                focalLengthMM: 70.0,
                focusDistance: distV3(camPos, camTarget),
                fStop: 2.4,
                exposureOffset: 0.20,
                vignette: 0.26,
                bloom: 0.22,
                saturation: 1.07,
                contrast: 0.08
            ))
        }
    }

    // MARK: - Scene 02 (9.0..<20.0) · P28–32 · 40mm · Midday Flashback · Badge "12 MINGGU LALU"

    private func updateScene02(
        t: Double,
        world: WorldSets,
        sari: CharacterRig,
        bima: CharacterRig,
        camera: SCNNode,
        textures: TextureBank,
        overlayBadge: inout String?
    ) {
        // Bright neutral midday coastal sunlight — crisp natural clarity, NO sepia/nostalgia filter!
        world.setEnvironment(busMode: false, timeOfDay: .noonFlashback, textures: textures, busScrollOffset: 0.0)
        overlayBadge = "12 MINGGU LALU"
        world.setCopperPlatePress(0.0)
        world.updateWater(flow: 0.0, time: t)

        let benchPos = WorldSets.benchCenterPos
        let benchY = Double(WorldSets.benchSeatY)
        let benchZ = Double(benchPos.z)

        let sariMouth = speechMouth(at: t, windows: Self.sariSpeechWindows)
        let bimaMouth = speechMouth(at: t, windows: Self.bimaSpeechWindows)
        let sariBlink = naturalBlink(at: t, seed: 3.1)
        let bimaBlink = naturalBlink(at: t, seed: 4.5)

        // Banana leaf meal with ONE salted egg splitting cleanly between them on the wooden bench
        world.bananaLeafMealNode.isHidden = false
        world.bananaLeafMealNode.position = v3(-0.03, benchY + 0.012, benchZ + 0.16)
        world.bananaLeafMealNode.eulerAngles = v3(0.0, 0.14, 0.0)
        world.setEggSplit(smootherstep(9.1, 11.4, t))

        let showCardLift = smoothstep(12.3, 13.6, t) * (1.0 - 0.35 * smoothstep(17.5, 19.6, t))
        let sketchActive = smoothstep(11.3, 12.2, t) * (1.0 - smoothstep(15.7, 16.5, t))
        let strokeX = sin(t * 7.8) * 0.015 * sketchActive
        let strokeY = cos(t * 11.2) * 0.010 * sketchActive

        // CRITICAL COSTUME RULE: Sari has NO orange patch and WEARS the sage-green kiosk apron!
        let sariTease = smoothstep(16.0, 17.5, t)
        let chewMotion = (t >= 9.0 && t < 10.6) ? abs(sin(t * 6.5)) * 0.14 : 0.0

        var sariPose = CharacterPose()
        sariPose.position = v3(-0.25, 0.0, benchZ)
        sariPose.yawDeg = 28.0
        sariPose.seated = true
        sariPose.torsoPitchDeg = 4.5 + smoothstep(12.8, 14.5, t) * 2.5
        sariPose.torsoRollDeg = 4.0 + sin(t * 0.9) * 0.7
        sariPose.headYawDeg = lerp(10.0, 18.0, smoothstep(12.2, 14.0, t))
        sariPose.headPitchDeg = lerp(8.0, 0.0, smoothstep(11.5, 13.5, t)) + sin(t * 3.4) * sariMouth * 2.0
        sariPose.headRollDeg = lerp(4.0, -5.0, sariTease)
        sariPose.blink = sariBlink
        sariPose.smile = lerp(0.46, 0.64, smoothstep(12.5, 14.5, t)) - sariTease * 0.26
        sariPose.mouthOpen = max(sariMouth, chewMotion)
        sariPose.browLift = lerp(0.12, 0.24, sariTease)
        sariPose.browTilt = lerp(-0.08, 0.22, sariTease)
        sariPose.breathPhase = t
        sariPose.showOrangePatch = false // CRITICAL: shirt NOT patched 12 weeks ago
        sariPose.showGreenApron = true   // CRITICAL: wearing sage-green kiosk apron

        // Sari's arms relaxed cleanly near her lap & banana leaf meal (not crossing over Bima's card)
        let eggHandReach = 1.0 - smoothstep(11.5, 13.0, t)
        var sariRight = ArmPose()
        sariRight.shoulderPitch = lerp(0.40, 0.56, eggHandReach)
        sariRight.shoulderRoll = -0.04
        sariRight.elbowBend = lerp(1.06, 0.86, eggHandReach)
        sariRight.fingerCurl = lerp(0.28, 0.44, eggHandReach)
        sariPose.rightArm = sariRight

        var sariLeft = ArmPose()
        sariLeft.shoulderPitch = 0.44
        sariLeft.shoulderRoll = -0.04
        sariLeft.elbowBend = 1.12
        sariLeft.fingerCurl = 0.28
        sariPose.leftArm = sariLeft

        // Bima: carefree 2-year boyfriend holding oldCardNode in LEFT hand & sketching with clickPenNode in RIGHT hand
        var bimaPose = CharacterPose()
        bimaPose.position = v3(0.26, 0.0, benchZ)
        bimaPose.yawDeg = -26.0
        bimaPose.seated = true
        bimaPose.torsoPitchDeg = 6.5 + sketchActive * 2.5
        bimaPose.torsoRollDeg = -3.0 + sin(t * 0.85) * 0.6
        bimaPose.headYawDeg = lerp(-12.0, -20.0, smoothstep(15.2, 17.2, t))
        bimaPose.headPitchDeg = lerp(8.0, 0.0, smoothstep(15.5, 17.2, t)) + sin(t * 3.6) * bimaMouth * 2.0
        bimaPose.headRollDeg = -3.0 + showCardLift * 4.0
        bimaPose.blink = bimaBlink
        bimaPose.smile = lerp(0.56, 0.76, smoothstep(12.4, 14.5, t)) - smoothstep(16.8, 19.0, t) * 0.16
        bimaPose.mouthOpen = bimaMouth
        bimaPose.browLift = 0.16
        bimaPose.browTilt = -0.12
        bimaPose.breathPhase = t
        bimaPose.showPocketEnvelope = false

        // Left hand holds oldCardNode up cleanly in front of chest; right hand brings clickPenNode right onto card!
        var bimaLeft = ArmPose()
        bimaLeft.shoulderPitch = 0.66 + showCardLift * 0.14
        bimaLeft.shoulderRoll = -0.12
        bimaLeft.shoulderYaw = -0.16
        bimaLeft.elbowBend = 1.24 - showCardLift * 0.10
        bimaLeft.forearmTwist = -0.26
        bimaLeft.fingerCurl = 0.68
        bimaLeft.thumbCurl = 0.60
        bimaPose.leftArm = bimaLeft

        var bimaRight = ArmPose()
        bimaRight.shoulderPitch = 0.72 + showCardLift * 0.14 + strokeY * 1.4
        bimaRight.shoulderRoll = -0.16 + strokeX * 1.2
        bimaRight.shoulderYaw = 0.22
        bimaRight.elbowBend = 1.26 - showCardLift * 0.10
        bimaRight.forearmTwist = 0.18
        bimaRight.wristPitch = -0.12 + strokeY * 2.0
        bimaRight.fingerCurl = 0.80
        bimaRight.thumbCurl = 0.76
        bimaPose.rightArm = bimaRight

        let (sariEye, bimaEye) = applyPosesAndFetchEyes(sari: sari, sariPose: &sariPose, bima: bima, bimaPose: &bimaPose)

        // Anchor oldCardNode directly to Bima's LEFT hand socket & clickPenNode directly to Bima's RIGHT hand socket!
        let bimaLeftHand = bima.worldLeftHandPosition()
        let bimaRightHand = bima.worldRightHandPosition()

        let cardPos = addV3(bimaLeftHand, v3(-0.012, 0.022, 0.018))
        world.oldCardNode.isHidden = false
        world.oldCardNode.position = cardPos
        world.oldCardNode.eulerAngles = v3(-0.22 + showCardLift * 0.08, -0.18, 0.05)

        // Pen held directly in Bima's right fingers (nib angled neatly onto card)
        let penBase = lerpV3(bimaRightHand, addV3(cardPos, v3(0.024, 0.016, 0.020)), 0.30 * sketchActive)
        world.clickPenNode.isHidden = false
        world.clickPenNode.position = addV3(penBase, v3(strokeX, 0.014 + strokeY, 0.010))
        world.clickPenNode.eulerAngles = v3(0.24, -0.22, -0.56 + strokeX * 4.0)

        if t < 11.4 {
            sariPose.lookTarget = lerpV3(world.bananaLeafMealNode.position, bimaEye, smoothstep(9.8, 11.0, t))
            bimaPose.lookTarget = sariEye
        } else if t < 16.0 {
            sariPose.lookTarget = lerpV3(cardPos, bimaEye, smoothstep(14.8, 15.8, t))
            bimaPose.lookTarget = lerpV3(cardPos, sariEye, smoothstep(14.6, 15.8, t))
        } else {
            sariPose.lookTarget = bimaEye
            bimaPose.lookTarget = sariEye
        }
        sari.apply(pose: sariPose)
        bima.apply(pose: bimaPose)

        // 40mm crisp midday camera gliding smoothly: Sari -> Bima sketching (14.5s keyframe!) -> Sari wry tease
        let avgEyeY = clamp(0.5 * (Double(sariEye.y) + Double(bimaEye.y)), 0.96, 1.32)
        let pMid = smootherstep(9.0, 14.5, t)
        let pEnd = smootherstep(15.5, 20.0, t)
        let camX = lerp(-0.14, 0.08, pMid) - pEnd * 0.14
        let camZ = benchZ + lerp(3.15, 2.86, pMid) + pEnd * 0.10
        let camPos = v3(camX, avgEyeY + 0.03, camZ)
        let camTarget = v3(camX * 0.35, avgEyeY - 0.20, benchZ + 0.06)

        applyCamera(camera, spec: CameraSpec(
            position: camPos,
            target: camTarget,
            focalLengthMM: 40.0,
            focusDistance: distV3(camPos, camTarget),
            fStop: 2.8,
            exposureOffset: 0.10,
            vignette: 0.18,
            bloom: 0.14,
            saturation: 1.04,
            contrast: 0.07
        ))
    }

    // MARK: - Scene 03 (20.0..<31.0) · P33–34 · 80mm · Sunset · Badge nil

    private func updateScene03(
        t: Double,
        world: WorldSets,
        sari: CharacterRig,
        bima: CharacterRig,
        camera: SCNNode,
        textures: TextureBank,
        overlayBadge: inout String?
    ) {
        world.setEnvironment(busMode: false, timeOfDay: .sunset, textures: textures, busScrollOffset: 0.0)
        overlayBadge = nil
        world.setCopperPlatePress(0.0)
        world.updateWater(flow: 0.0, time: t)

        let benchPos = WorldSets.benchCenterPos
        let benchY = Double(WorldSets.benchSeatY)
        let benchZ = Double(benchPos.z)

        let sariMouth = speechMouth(at: t, windows: Self.sariSpeechWindows)
        // Tender breath-hold blink right after "namaku lagi..."
        let holdBlink = pulse(t, center: 26.05, halfWidth: 0.16)
        let sariBlink = max(naturalBlink(at: t, seed: 5.2), holdBlink)
        let bimaBlink = naturalBlink(at: t, seed: 6.8)

        let tuckProgress = smootherstep(20.1, 23.0, t)
        let lookUpToBima = smootherstep(22.4, 23.6, t)
        let turnToPlate = smootherstep(28.6, 30.8, t)
        let tenderCatch = pulse(t, center: 29.2, halfWidth: 1.4)

        // Sari holds envelope with both hands; gaze lifts to Bima then slowly turns toward copper plate!
        var sariPose = CharacterPose()
        sariPose.position = v3(-0.32, 0.0, benchZ)
        sariPose.yawDeg = lerp(24.0, 12.0, turnToPlate)
        sariPose.seated = true
        sariPose.torsoPitchDeg = lerp(5.0, 2.5, lookUpToBima)
        sariPose.torsoRollDeg = sin(t * 0.7) * 0.5
        sariPose.headYawDeg = lerp(4.0, 18.0, lookUpToBima) - turnToPlate * 44.0
        sariPose.headPitchDeg = lerp(12.0, -3.5, lookUpToBima) + turnToPlate * 4.0 + sin(t * 2.9) * sariMouth * 1.6
        sariPose.headRollDeg = lerp(0.0, 3.0, lookUpToBima) * (1.0 - turnToPlate)
        sariPose.blink = sariBlink
        sariPose.smile = lerp(0.08, 0.24, lookUpToBima) - tenderCatch * 0.14
        sariPose.mouthOpen = sariMouth
        sariPose.browLift = 0.08 + tenderCatch * 0.12
        sariPose.browTilt = 0.18 + tenderCatch * 0.18
        sariPose.breathPhase = t
        sariPose.showOrangePatch = true
        sariPose.showGreenApron = false

        var sariLeft = ArmPose()
        sariLeft.shoulderPitch = 0.52
        sariLeft.shoulderRoll = -0.10
        sariLeft.elbowBend = 1.16
        sariLeft.fingerCurl = 0.58
        sariPose.leftArm = sariLeft

        var sariRight = ArmPose()
        sariRight.shoulderPitch = lerp(0.60, 0.52, tuckProgress)
        sariRight.shoulderRoll = -0.14
        sariRight.elbowBend = lerp(1.06, 1.18, tuckProgress)
        sariRight.fingerCurl = lerp(0.48, 0.60, tuckProgress)
        sariPose.rightArm = sariRight

        // Bima listens silently, mechanic folder resting clearly on his lap
        var bimaPose = CharacterPose()
        bimaPose.position = v3(0.34, 0.0, benchZ)
        bimaPose.yawDeg = -30.0
        bimaPose.seated = true
        bimaPose.torsoPitchDeg = 4.0
        bimaPose.torsoRollDeg = -1.5 + sin(t * 0.65) * 0.4
        bimaPose.headYawDeg = -16.0
        bimaPose.headPitchDeg = -3.0
        bimaPose.blink = bimaBlink
        bimaPose.smile = 0.08
        bimaPose.mouthOpen = 0.0
        bimaPose.browLift = 0.06
        bimaPose.browTilt = 0.24
        bimaPose.breathPhase = t
        bimaPose.showPocketEnvelope = false
        bimaPose.leftArm = seatedLapArm(inward: 0.12)
        bimaPose.rightArm = seatedLapArm(inward: -0.14)

        let (sariEye, bimaEye) = applyPosesAndFetchEyes(sari: sari, sariPose: &sariPose, bima: bima, bimaPose: &bimaPose)

        // Anchor envelopeNode directly between Sari's actual left & right hand sockets!
        let sariLeftHand = sari.worldLeftHandPosition()
        let sariRightHand = sari.worldRightHandPosition()
        let envPos = addV3(lerpV3(sariLeftHand, sariRightHand, 0.5), v3(0.0, 0.016, 0.016))
        world.envelopeNode.isHidden = false
        world.envelopeNode.position = envPos
        world.envelopeNode.eulerAngles = v3(-0.28, 0.20, 0.04)

        // 12 receipts & old card tuck smoothly down into the envelope mouth during 20.0..23.08s
        if t < 23.08 {
            world.receiptStackNode.isHidden = false
            world.receiptStackNode.position = addV3(envPos, v3(0.010, lerp(0.068, 0.005, tuckProgress), 0.010))
            world.receiptStackNode.eulerAngles = v3(-0.28, 0.18, 0.05)

            world.oldCardNode.isHidden = false
            world.oldCardNode.position = addV3(envPos, v3(-0.014, lerp(0.056, 0.004, tuckProgress), 0.015))
            world.oldCardNode.eulerAngles = v3(-0.28, 0.22, -0.04)
        }

        // Bima's mechanic training folder ("PELATIHAN MEKANIK • KOTA PELABUHAN") resting on his lap near his hands
        let bimaLapCenter = lerpV3(bima.worldLeftHandPosition(), bima.worldRightHandPosition(), 0.5)
        world.mechanicFolderNode.isHidden = false
        world.mechanicFolderNode.position = v3(Double(bimaLapCenter.x), benchY + 0.14, benchZ + 0.23)
        world.mechanicFolderNode.eulerAngles = v3(-1.02, -0.18, 0.04)

        // Lone blue ticket remains flat face-up on the wooden plank between them
        world.blueTicket1Node.isHidden = false
        world.blueTicket1Node.position = v3(0.02, benchY + 0.002, benchZ + 0.07)
        world.blueTicket1Node.eulerAngles = v3(-Double.pi * 0.5, 0.14, 0.0)

        // Gaze tracking: envelope -> Bima's eyes -> copper plate in kiosk!
        let sariGaze1 = lerpV3(envPos, bimaEye, lookUpToBima)
        sariPose.lookTarget = lerpV3(sariGaze1, WorldSets.copperPlateWorldPos, turnToPlate)
        bimaPose.lookTarget = lerpV3(envPos, sariEye, smoothstep(21.8, 23.0, t))
        sari.apply(pose: sariPose)
        bima.apply(pose: bimaPose)

        // 80mm warm sunset telephoto push-in with +0.22 golden face exposure
        let avgEyeY = clamp(0.5 * (Double(sariEye.y) + Double(bimaEye.y)), 0.96, 1.32)
        let pPush = smootherstep(20.0, 30.8, t)
        let camPos = v3(lerp(0.02, -0.08, pPush), avgEyeY + 0.02, benchZ + lerp(5.45, 4.60, pPush))
        let camTarget = v3(lerp(0.01, -0.07, pPush), avgEyeY - 0.19, benchZ + 0.06)

        applyCamera(camera, spec: CameraSpec(
            position: camPos,
            target: camTarget,
            focalLengthMM: 80.0,
            focusDistance: distV3(camPos, sariEye),
            fStop: 2.0,
            exposureOffset: 0.22,
            vignette: 0.26,
            bloom: 0.26,
            saturation: 1.09,
            contrast: 0.08
        ))
    }

    // MARK: - Scene 04 (31.0..<41.0) · P35–36 · 85mm · Sunset · Badge nil

    private func updateScene04(
        t: Double,
        world: WorldSets,
        sari: CharacterRig,
        bima: CharacterRig,
        camera: SCNNode,
        textures: TextureBank,
        overlayBadge: inout String?
    ) {
        world.setEnvironment(busMode: false, timeOfDay: .sunset, textures: textures, busScrollOffset: 0.0)
        overlayBadge = nil

        let platePos = WorldSets.copperPlateWorldPos
        let sariMouth = speechMouth(at: t, windows: Self.sariSpeechWindows)
        let bimaMouth = speechMouth(at: t, windows: Self.bimaSpeechWindows)
        let sariBlink = naturalBlink(at: t, seed: 7.4)
        let bimaBlink = naturalBlink(at: t, seed: 8.9)

        // Second yellow jerrycan WITHOUT red string sits ready beneath brass tap
        world.setJerrycan(
            position: WorldSets.jerrycanUnderTapPos,
            yawDeg: -14.0,
            showCap: false,
            showRedString: false,
            visible: true
        )

        // CRITICAL TIMING: Two subtle copper-plate clicks at 39.8s & 40.0s; shimmering water begins falling at 40.8s!
        let palmDown = smootherstep(34.1, 35.3, t)
        let click1 = pulse(t, center: 39.80, halfWidth: 0.08) * 0.0055
        let click2 = pulse(t, center: 40.00, halfWidth: 0.09) * 0.0080
        let postClickSeat = smoothstep(39.95, 40.15, t) * 0.0045
        let platePress = palmDown * 0.0060 + click1 + click2 + postClickSeat
        world.setCopperPlatePress(platePress)

        let waterFlow = (t >= 40.80) ? smoothstep(40.80, 40.98, t) : 0.0
        world.updateWater(flow: waterFlow, time: t)

        if t < 34.0 {
            // Beat 4A (31.0–34.0s): 85mm warm golden counter two-shot — Sari hands envelope across to Bima
            let handOverP = smootherstep(31.2, 33.4, t)

            var sariPose = CharacterPose()
            sariPose.position = v3(-0.34, 0.0, -0.34)
            sariPose.yawDeg = 52.0
            sariPose.torsoPitchDeg = 5.0
            sariPose.torsoRollDeg = sin(t * 0.8) * 0.4
            sariPose.headYawDeg = 10.0
            sariPose.headPitchDeg = -2.0 + sin(t * 2.8) * sariMouth * 1.4
            sariPose.blink = sariBlink
            sariPose.smile = 0.18
            sariPose.mouthOpen = sariMouth
            sariPose.browLift = 0.06
            sariPose.browTilt = 0.14
            sariPose.breathPhase = t
            sariPose.showOrangePatch = true
            sariPose.showGreenApron = false

            var sariLeft = ArmPose()
            sariLeft.shoulderPitch = 0.78
            sariLeft.shoulderRoll = -0.06
            sariLeft.elbowBend = 0.62
            sariLeft.fingerCurl = 0.56
            sariPose.leftArm = sariLeft
            sariPose.rightArm = relaxedStandingArm(side: -1.0)

            var bimaPose = CharacterPose()
            bimaPose.position = v3(0.34, 0.0, -0.35)
            bimaPose.yawDeg = -52.0
            bimaPose.torsoPitchDeg = 6.0
            bimaPose.torsoRollDeg = sin(t * 0.7) * 0.4
            bimaPose.headYawDeg = -10.0
            bimaPose.headPitchDeg = -2.0 + sin(t * 3.1) * bimaMouth * 1.5
            bimaPose.blink = bimaBlink
            bimaPose.smile = -0.04
            bimaPose.mouthOpen = bimaMouth
            bimaPose.browLift = 0.08
            bimaPose.browTilt = 0.28
            bimaPose.breathPhase = t
            bimaPose.showPocketEnvelope = false

            var bimaLeft = ArmPose()
            bimaLeft.shoulderPitch = 0.74
            bimaLeft.shoulderRoll = 0.04
            bimaLeft.elbowBend = 0.66
            bimaLeft.fingerCurl = 0.64
            bimaPose.leftArm = bimaLeft

            var bimaRight = ArmPose()
            bimaRight.shoulderPitch = 0.52
            bimaRight.shoulderRoll = 0.06
            bimaRight.elbowBend = 0.86
            bimaRight.fingerCurl = 0.80
            bimaRight.thumbCurl = 0.76
            bimaPose.rightArm = bimaRight

            let (sariEye, bimaEye) = applyPosesAndFetchEyes(sari: sari, sariPose: &sariPose, bima: bima, bimaPose: &bimaPose)
            sariPose.lookTarget = lerpV3(bimaEye, platePos, smoothstep(32.8, 33.9, t))
            bimaPose.lookTarget = sariEye
            sari.apply(pose: sariPose)
            bima.apply(pose: bimaPose)

            // Anchor envelope smoothly from Sari's left hand socket to Bima's left hand socket; pen anchored to Bima's right hand!
            world.envelopeNode.isHidden = false
            world.envelopeNode.position = addV3(
                lerpV3(sari.worldLeftHandPosition(), bima.worldLeftHandPosition(), handOverP),
                v3(0.0, 0.015, 0.012)
            )
            world.envelopeNode.eulerAngles = v3(-0.24, lerp(0.24, -0.24, handOverP), 0.04)

            world.clickPenNode.isHidden = false
            world.clickPenNode.position = addV3(bima.worldRightHandPosition(), v3(0.0, 0.008, 0.006))
            world.clickPenNode.eulerAngles = v3(0.16, -0.26, -0.45)

            let pA = smootherstep(31.0, 34.0, t)
            let avgEyeY = clamp(0.5 * (Double(sariEye.y) + Double(bimaEye.y)), 1.38, 1.66)
            let camPos = v3(0.0, avgEyeY - 0.10, lerp(4.95, 4.78, pA))
            let camTarget = v3(0.0, avgEyeY - 0.24, -0.15)
            applyCamera(camera, spec: CameraSpec(
                position: camPos,
                target: camTarget,
                focalLengthMM: 85.0,
                focusDistance: distV3(camPos, camTarget),
                fStop: 2.0,
                exposureOffset: 0.22,
                vignette: 0.26,
                bloom: 0.24,
                saturation: 1.08,
                contrast: 0.08
            ))
        } else {
            // Beat 4B & 4C (34.0–41.0s, CRITICAL SHOT P35–36, Keyframe "E03_S04_PelatSari" at 36.5s!):
            // EXACT 2-pass hand alignment:
            //  - FRAME LEFT: Sari's faded INDIGO-sleeved right arm enters clearly from left and presses flat
            //    DEAD-CENTER onto the 4-screw oxidized copper plate (matching P07/P25 camera angle!)
            //  - FRAME RIGHT: Bima's restrained terracotta right hand tightly clenches clickPenNode
            //    anchored directly to bima.worldRightHandPosition() (ZERO floating pen!)
            let restraintTension = smoothstep(34.0, 36.2, t)
            let microTremor = sin(t * 10.5) * 0.0012 * restraintTension

            var sariPose = CharacterPose()
            sariPose.position = v3(-0.46, 0.0, -0.10)
            sariPose.yawDeg = 84.0
            sariPose.torsoPitchDeg = lerp(6.0, 12.0, palmDown)
            sariPose.torsoRollDeg = 1.5 * palmDown + sin(t * 0.8) * 0.35
            sariPose.headYawDeg = -4.0
            sariPose.headPitchDeg = lerp(8.0, 14.0, palmDown) + sin(t * 2.8) * sariMouth * 1.4
            sariPose.blink = sariBlink
            sariPose.smile = lerp(0.18, 0.28, smoothstep(37.0, 39.5, t))
            sariPose.mouthOpen = sariMouth
            sariPose.browLift = 0.06
            sariPose.browTilt = lerp(0.14, 0.06, smoothstep(37.0, 39.5, t))
            sariPose.breathPhase = t
            sariPose.showOrangePatch = true
            sariPose.showGreenApron = false
            sariPose.leftArm = relaxedStandingArm(side: 1.0)

            // Sari's faded INDIGO-sleeved right arm flat palm-down (+forearmTwist = 1.45) onto copper plate!
            var sariRight = ArmPose()
            sariRight.shoulderPitch = lerp(0.62, 0.86, palmDown)
            sariRight.shoulderRoll = 0.04
            sariRight.shoulderYaw = 0.06
            sariRight.elbowBend = lerp(0.60, 0.38, palmDown)
            sariRight.forearmTwist = lerp(0.85, 1.45, palmDown)
            sariRight.wristPitch = 0.0
            sariRight.wristYaw = lerp(-0.08, -0.22, palmDown)
            sariRight.fingerCurl = lerp(0.30, 0.02, palmDown)
            sariRight.thumbCurl = lerp(0.24, 0.05, palmDown)
            sariPose.rightArm = sariRight

            let slideLeft = lerp(-0.18, 0.0, palmDown)
            let liftY = lerp(0.08, 0.0, palmDown)
            let desiredSariPalm = v3(
                Double(platePos.x) + slideLeft,
                Double(platePos.y) + 0.014 - platePress + liftY,
                Double(platePos.z) - 0.004
            )
            sariPose.lookTarget = platePos
            alignRightHand(of: sari, pose: &sariPose, to: desiredSariPalm)

            // Bima restrained on right edge: 2-pass aligns his clenched right hand inside frame right,
            // and anchors clickPenNode directly to bima.worldRightHandPosition()!
            var bimaPose = CharacterPose()
            bimaPose.position = v3(0.56, 0.0, -0.10)
            bimaPose.yawDeg = -82.0
            bimaPose.torsoPitchDeg = 7.0
            bimaPose.torsoRollDeg = sin(t * 0.7) * 0.35
            bimaPose.headYawDeg = 4.0
            bimaPose.headPitchDeg = 14.0 + sin(t * 3.1) * bimaMouth * 1.4
            bimaPose.blink = bimaBlink
            bimaPose.smile = -0.06
            bimaPose.mouthOpen = bimaMouth
            bimaPose.browLift = 0.08
            bimaPose.browTilt = lerp(0.28, 0.46, restraintTension)
            bimaPose.breathPhase = t
            bimaPose.showPocketEnvelope = false

            var bimaLeft = ArmPose()
            bimaLeft.shoulderPitch = 0.34
            bimaLeft.shoulderRoll = 0.06
            bimaLeft.elbowBend = 0.96
            bimaLeft.fingerCurl = 0.68
            bimaPose.leftArm = bimaLeft

            var bimaRight = ArmPose()
            bimaRight.shoulderPitch = 0.62
            bimaRight.shoulderRoll = 0.06
            bimaRight.shoulderYaw = -0.08
            bimaRight.elbowBend = 0.82
            bimaRight.forearmTwist = 0.68
            bimaRight.wristPitch = 0.0
            bimaRight.wristYaw = -0.10
            bimaRight.fingerCurl = lerp(0.80, 0.94, restraintTension)
            bimaRight.thumbCurl = lerp(0.76, 0.90, restraintTension)
            bimaPose.rightArm = bimaRight

            let desiredBimaHand = v3(
                Double(platePos.x) + 0.145 + microTremor,
                Double(platePos.y) + 0.044,
                Double(platePos.z) + 0.015
            )
            bimaPose.lookTarget = platePos
            alignRightHand(of: bima, pose: &bimaPose, to: desiredBimaHand)

            // Anchor clickPenNode directly to Bima's clenched right hand socket & envelope to his left hand socket
            let actualBimaRight = bima.worldRightHandPosition()
            world.clickPenNode.isHidden = false
            world.clickPenNode.position = addV3(actualBimaRight, v3(-0.004, 0.006, 0.006))
            world.clickPenNode.eulerAngles = v3(0.20, -0.25, -0.52)

            world.envelopeNode.isHidden = false
            world.envelopeNode.position = addV3(bima.worldLeftHandPosition(), v3(0.0, 0.012, 0.010))
            world.envelopeNode.eulerAngles = v3(-0.28, -0.35, 0.05)

            // Matching P07/P25 high-angle 85mm camera framing BOTH Sari's indigo palm dead-center on plate
            // AND Bima's restrained pen-clenching hand on the right edge!
            let pShift = smootherstep(39.4, 40.9, t)
            let pDrift = smootherstep(34.0, 39.4, t)
            let camPos = v3(lerp(0.04, 0.10, pShift), lerp(1.76, 1.70, pDrift), lerp(1.98, 1.88, pDrift))
            let camTarget = v3(lerp(0.07, 0.15, pShift), lerp(0.97, 1.04, pShift), 0.12)
            applyCamera(camera, spec: CameraSpec(
                position: camPos,
                target: camTarget,
                focalLengthMM: 85.0,
                focusDistance: distV3(camPos, platePos),
                fStop: 2.0,
                rollDeg: -1.0,
                exposureOffset: 0.22,
                vignette: 0.26,
                bloom: 0.26,
                saturation: 1.08,
                contrast: 0.08
            ))
        }
    }

    // MARK: - Scene 05 (41.0..<51.0) · P37–39 · 90mm · Sunset · Badge nil

    private func updateScene05(
        t: Double,
        world: WorldSets,
        sari: CharacterRig,
        bima: CharacterRig,
        camera: SCNNode,
        textures: TextureBank,
        overlayBadge: inout String?
    ) {
        world.setEnvironment(busMode: false, timeOfDay: .sunset, textures: textures, busScrollOffset: 0.0)
        overlayBadge = nil

        let counterY = Double(WorldSets.counterTopY)
        let sariMouth = speechMouth(at: t, windows: Self.sariSpeechWindows)
        let bimaMouth = speechMouth(at: t, windows: Self.bimaSpeechWindows)
        let sariBlink = naturalBlink(at: t, seed: 9.2)
        let bimaBlink = naturalBlink(at: t, seed: 10.6)

        if t < 44.2 {
            // Shot 5A (41.0–44.2s, P37): 90mm macro of SECOND yellow jerrycan WITHOUT red string
            // filling with golden-lit clear water under brass faucet + crisp white receipt printed "BIMA"!
            let fillTaper = 1.0 - 0.85 * smoothstep(43.5, 44.2, t)
            world.setCopperPlatePress(lerp(0.008, 0.0, smoothstep(41.0, 41.8, t)))
            world.updateWater(flow: fillTaper, time: t)

            world.setJerrycan(
                position: WorldSets.jerrycanUnderTapPos,
                yawDeg: -14.0,
                showCap: false,
                showRedString: false, // CRITICAL: second jerrycan has NO red string!
                visible: true
            )

            // Crisp white receipt printed BIMA sliding cleanly onto counter, face-up angled toward macro lens
            world.setFreshReceipt(isBima: true, textures: textures)
            let slipOut = smootherstep(41.25, 42.35, t)
            world.freshReceiptNode.isHidden = false
            world.freshReceiptNode.position = v3(0.09, counterY + 0.014, lerp(0.08, 0.20, slipOut))
            world.freshReceiptNode.eulerAngles = v3(-Double.pi * 0.5 + 0.24, -0.08, 0.02)

            let handBack = smootherstep(41.0, 42.4, t)
            var sariPose = CharacterPose()
            sariPose.position = v3(-0.38, 0.0, -0.38)
            sariPose.yawDeg = 32.0
            sariPose.blink = sariBlink
            sariPose.smile = 0.08
            sariPose.breathPhase = t
            sariPose.showOrangePatch = true
            sariPose.showGreenApron = false
            var sariRight = ArmPose()
            sariRight.shoulderPitch = lerp(0.76, 0.24, handBack)
            sariRight.elbowBend = lerp(0.24, 0.62, handBack)
            sariRight.forearmTwist = lerp(0.55, 0.10, handBack)
            sariRight.fingerCurl = lerp(0.04, 0.30, handBack)
            sariPose.rightArm = sariRight
            sariPose.leftArm = relaxedStandingArm(side: 1.0)

            var bimaPose = CharacterPose()
            bimaPose.position = v3(0.38, 0.0, -0.38)
            bimaPose.yawDeg = -36.0
            bimaPose.blink = bimaBlink
            bimaPose.smile = 0.10
            bimaPose.mouthOpen = bimaMouth
            bimaPose.breathPhase = t
            bimaPose.showPocketEnvelope = true
            bimaPose.leftArm = relaxedStandingArm(side: 1.0)
            bimaPose.rightArm = relaxedStandingArm(side: -1.0)

            sariPose.lookTarget = WorldSets.jerrycanUnderTapPos
            bimaPose.lookTarget = WorldSets.jerrycanUnderTapPos
            sari.apply(pose: sariPose)
            bima.apply(pose: bimaPose)

            let pMacro = smootherstep(41.0, 44.2, t)
            let camPos = v3(lerp(0.18, 0.17, pMacro), lerp(1.36, 1.32, pMacro), lerp(2.38, 2.20, pMacro))
            let camTarget = v3(0.19, 1.05, 0.09)
            applyCamera(camera, spec: CameraSpec(
                position: camPos,
                target: camTarget,
                focalLengthMM: 90.0,
                focusDistance: distV3(camPos, WorldSets.jerrycanUnderTapPos),
                fStop: 2.0,
                exposureOffset: 0.20,
                vignette: 0.24,
                bloom: 0.28,
                saturation: 1.09,
                contrast: 0.08
            ))
        } else {
            // Shot 5B (44.2–51.0s, P38–39): Near kiosk departure step —
            // Sari stays left, Bima stays right; ALL props anchored directly to hand sockets!
            // Keyframe "E03_S05_DuaKarcis" at t = 47.0s!
            world.setCopperPlatePress(0.0)
            world.updateWater(flow: 0.0, time: t)

            let stageZ = 3.25
            let letterReceive = smootherstep(44.2, 45.2, t)
            let ticketOffer = smootherstep(46.6, 47.5, t)
            let sariTicketReach = smootherstep(47.3, 49.0, t)
            let ticketPass = smootherstep(47.6, 49.8, t)

            // Sari stays on FRAME LEFT — calm polite stranger holding her job letter in LEFT hand,
            // reaching gently with RIGHT hand only once Bima slips the ticket across (no awkward arm overlap at 47.0s!)
            var sariPose = CharacterPose()
            sariPose.position = v3(-0.31, 0.0, stageZ)
            sariPose.yawDeg = 34.0
            sariPose.seated = false
            sariPose.torsoPitchDeg = 2.5
            sariPose.torsoRollDeg = sin(t * 0.8) * 0.4
            sariPose.headYawDeg = lerp(6.0, 14.0, ticketOffer)
            sariPose.headPitchDeg = lerp(8.0, -3.0, ticketOffer) + sin(t * 3.1) * sariMouth * 1.6
            sariPose.blink = sariBlink
            sariPose.smile = lerp(0.24, 0.34, ticketOffer)
            sariPose.mouthOpen = sariMouth
            sariPose.browLift = lerp(0.18, 0.10, smoothstep(45.5, 47.0, t))
            sariPose.browTilt = 0.0
            sariPose.breathPhase = t
            sariPose.showOrangePatch = true
            sariPose.showGreenApron = false

            var sariLeft = ArmPose()
            sariLeft.shoulderPitch = 0.62
            sariLeft.shoulderRoll = 0.02
            sariLeft.elbowBend = 1.08
            sariLeft.fingerCurl = 0.64
            sariPose.leftArm = sariLeft

            var sariRight = ArmPose()
            sariRight.shoulderPitch = lerp(0.24, 0.72, sariTicketReach)
            sariRight.shoulderRoll = lerp(0.04, -0.06, sariTicketReach)
            sariRight.elbowBend = lerp(0.56, 0.76, sariTicketReach)
            sariRight.fingerCurl = lerp(0.28, 0.56, ticketPass)
            sariPose.rightArm = sariRight

            // Bima stays on FRAME RIGHT — holds BOTH blue punched tickets fanned clearly in his RIGHT hand
            var bimaPose = CharacterPose()
            bimaPose.position = v3(0.32, 0.0, stageZ)
            bimaPose.yawDeg = -36.0
            bimaPose.seated = false
            bimaPose.torsoPitchDeg = 3.0 + ticketOffer * 2.0
            bimaPose.torsoRollDeg = sin(t * 0.75) * 0.4
            bimaPose.headYawDeg = -14.0
            bimaPose.headPitchDeg = -3.0 + sin(t * 3.0) * bimaMouth * 1.6
            bimaPose.blink = bimaBlink
            bimaPose.smile = 0.26
            bimaPose.mouthOpen = bimaMouth
            bimaPose.browLift = 0.06
            bimaPose.browTilt = 0.14
            bimaPose.breathPhase = t
            bimaPose.showPocketEnvelope = true

            var bimaRight = ArmPose()
            bimaRight.shoulderPitch = lerp(0.64, 0.78, ticketOffer)
            bimaRight.shoulderRoll = -0.04
            bimaRight.elbowBend = lerp(0.92, 0.68, ticketOffer)
            bimaRight.forearmTwist = -0.18
            bimaRight.fingerCurl = 0.66
            bimaRight.thumbCurl = 0.62
            bimaPose.rightArm = bimaRight

            var bimaLeft = ArmPose()
            bimaLeft.shoulderPitch = 0.30
            bimaLeft.shoulderRoll = 0.06
            bimaLeft.elbowBend = 0.90
            bimaLeft.fingerCurl = 0.58
            bimaPose.leftArm = bimaLeft

            let (sariEye, bimaEye) = applyPosesAndFetchEyes(sari: sari, sariPose: &sariPose, bima: bima, bimaPose: &bimaPose)

            // Anchor jobLetterNode, blueTicket1Node, blueTicket2Node, and mechanicFolderNode directly to actual hand sockets!
            let sariL = sari.worldLeftHandPosition()
            let sariR = sari.worldRightHandPosition()
            let bimaL = bima.worldLeftHandPosition()
            let bimaR = bima.worldRightHandPosition()

            world.jobLetterNode.isHidden = false
            world.jobLetterNode.position = lerpV3(
                addV3(bimaL, v3(-0.04, 0.06, 0.02)),
                addV3(sariL, v3(0.0, 0.065, 0.020)),
                letterReceive
            )
            world.jobLetterNode.eulerAngles = v3(-0.28, lerp(-0.10, 0.20, letterReceive), 0.04)

            // EXACTLY TWO blue punched tickets fanned visibly in Bima's right hand, then ticket 1 glides cleanly into Sari's right hand!
            world.blueTicket1Node.isHidden = false
            world.blueTicket2Node.isHidden = false

            let ticket1InBima = addV3(bimaR, v3(-0.022, 0.018, 0.018))
            let ticket1InSari = addV3(sariR, v3(0.008, 0.016, 0.016))
            world.blueTicket1Node.position = lerpV3(ticket1InBima, ticket1InSari, ticketPass)
            world.blueTicket1Node.eulerAngles = v3(-0.20, lerp(-0.14, 0.16, ticketPass), lerp(0.24, 0.10, ticketPass))

            world.blueTicket2Node.position = addV3(bimaR, v3(0.020, 0.008, 0.008))
            world.blueTicket2Node.eulerAngles = v3(-0.18, -0.20, -0.22)

            // Mechanic folder tucked neatly in Bima's left hand/side
            world.mechanicFolderNode.isHidden = false
            world.mechanicFolderNode.position = addV3(bimaL, v3(0.02, -0.02, -0.02))
            world.mechanicFolderNode.eulerAngles = v3(-0.10, -0.55, 0.12)

            let checkToTicket = smoothstep(46.4, 47.4, t)
            let ticketToBima = smoothstep(47.8, 49.4, t)
            let sariGazeA = lerpV3(world.jobLetterNode.position, world.blueTicket1Node.position, checkToTicket)
            sariPose.lookTarget = lerpV3(sariGazeA, bimaEye, ticketToBima)
            bimaPose.lookTarget = sariEye
            sari.apply(pose: sariPose)
            bima.apply(pose: bimaPose)

            let avgEyeY = clamp(0.5 * (Double(sariEye.y) + Double(bimaEye.y)), 1.38, 1.66)
            let pB = smootherstep(44.2, 51.0, t)
            let camPos = v3(0.01, avgEyeY - 0.10, stageZ + lerp(5.90, 5.42, pB))
            let camTarget = v3(0.01, avgEyeY - 0.22, stageZ + 0.10)

            applyCamera(camera, spec: CameraSpec(
                position: camPos,
                target: camTarget,
                focalLengthMM: 90.0,
                focusDistance: distV3(camPos, camTarget),
                fStop: 2.0,
                exposureOffset: 0.22,
                vignette: 0.25,
                bloom: 0.26,
                saturation: 1.09,
                contrast: 0.08
            ))
        }
    }

    // MARK: - Scene 06 (51.0..<66.0) · P40–42 · 50mm · Vintage Teal Bus Interior at Sunset · Badge nil

    private func updateScene06(
        t: Double,
        world: WorldSets,
        sari: CharacterRig,
        bima: CharacterRig,
        camera: SCNNode,
        textures: TextureBank,
        overlayBadge: inout String?
    ) {
        // Vintage teal bus interior at golden sunset! Window shadows & white salt flats glide smoothly after t = 59.0s
        let busScroll = max(0.0, (t - 59.0) * 6.5)
        world.setEnvironment(busMode: true, timeOfDay: .busSunset, textures: textures, busScrollOffset: busScroll)
        overlayBadge = nil
        world.setCopperPlatePress(0.0)
        world.updateWater(flow: 0.0, time: t)

        let seatY = Double(WorldSets.busSeatY)
        let sariSeatPos = WorldSets.busSariPos
        let bimaSeatPos = WorldSets.busBimaPos

        let sariMouth = speechMouth(at: t, windows: Self.sariSpeechWindows)
        let bimaMouth = speechMouth(at: t, windows: Self.bimaSpeechWindows)
        let sariBlink = naturalBlink(at: t, seed: 11.4)
        let bimaBlink = naturalBlink(at: t, seed: 12.8)

        // Chrome stopwatch: clicked START at 51.0s (00:00), ticks upward 00:01..00:05,
        // and stops cleanly RIGHT AT 00:06 at t = 55.40s ("Baru enam detik.")!
        let stopTime = 55.40
        let rawSW = clamp((t - 51.0) * (6.0 / (stopTime - 51.0)), 0.0, 6.0)
        let swStopped = (t >= stopTime)
        let swSeconds = swStopped ? 6.0 : rawSW
        let swPressed = (t >= 51.0 && t <= 51.34) || (t >= 55.25 && t <= 55.56)
        world.updateStopwatch(seconds: swSeconds, running: !swStopped, pressed: swPressed, textures: textures)

        // Gentle organic bus motion once rolling out after t = 59.0s
        let rideFactor = smoothstep(59.0, 60.5, t)
        let rideBob = sin(t * 3.8) * 0.003 * rideFactor
        let rideSway = sin(t * 1.9) * 0.004 * rideFactor

        // Click pen peeking upright out of Bima's left chest pocket
        let pocketPenPos = v3(Double(bimaSeatPos.x) - 0.07, seatY + 0.47, 0.17)

        if t < 54.8 {
            // Beat 6A (51.0–54.8s): Bima sits by right window with travelBagNode saving left seat (-0.26, 0.48, 0.04)
            // and clicks chrome stopwatch START; Sari walks in bus aisle looking FIRST at Bima's pocket pen!
            let walkIn = smootherstep(51.0, 52.3, t)
            let bagLift = smootherstep(53.8, 54.8, t)
            let bimaWonder = smoothstep(53.4, 54.6, t)

            world.travelBagNode.isHidden = false
            world.travelBagNode.position = v3(
                lerp(-0.26, 0.18, bagLift),
                lerp(0.48, 0.62, sin(bagLift * Double.pi * 0.7)) - bagLift * 0.22,
                lerp(0.04, 0.34, bagLift)
            )
            world.travelBagNode.eulerAngles = v3(0.0, lerp(0.10, -0.25, bagLift), -bagLift * 0.14)

            world.clickPenNode.isHidden = false
            world.clickPenNode.position = pocketPenPos
            world.clickPenNode.eulerAngles = v3(0.06, 0.0, 0.14)

            world.mechanicFolderNode.isHidden = false
            world.mechanicFolderNode.position = v3(Double(bimaSeatPos.x) - 0.02, seatY + 0.13, 0.27)
            world.mechanicFolderNode.eulerAngles = v3(-1.12, -0.06, -0.02)

            let sariX = lerp(-0.84, -0.75, walkIn)
            let sariZ = lerp(0.72, 0.26, walkIn)
            let walkBob = sin(walkIn * Double.pi * 3.0) * 0.015 * (1.0 - smoothstep(52.0, 52.4, t))

            var sariPose = CharacterPose()
            sariPose.position = v3(sariX, walkBob, sariZ)
            sariPose.yawDeg = lerp(60.0, 54.0, walkIn)
            sariPose.seated = false
            sariPose.torsoPitchDeg = 3.5 + smoothstep(51.8, 53.0, t) * 2.5
            sariPose.headYawDeg = lerp(12.0, 18.0, walkIn)
            sariPose.headPitchDeg = lerp(8.0, 2.0, smoothstep(52.1, 53.2, t)) + sin(t * 3.2) * sariMouth * 1.5
            sariPose.blink = sariBlink
            sariPose.smile = 0.28
            sariPose.mouthOpen = sariMouth
            sariPose.browLift = 0.16
            sariPose.breathPhase = t
            sariPose.showOrangePatch = true
            sariPose.showGreenApron = false

            let pointPen = smootherstep(51.7, 52.8, t) * (1.0 - 0.4 * smoothstep(53.8, 54.7, t))
            var sariRight = ArmPose()
            sariRight.shoulderPitch = lerp(0.35, 0.78, pointPen)
            sariRight.shoulderRoll = -0.10
            sariRight.elbowBend = lerp(0.75, 0.42, pointPen)
            sariRight.fingerCurl = lerp(0.36, 0.55, pointPen)
            sariRight.indexRelease = pointPen * 0.85
            sariPose.rightArm = sariRight

            var sariLeft = ArmPose()
            sariLeft.shoulderPitch = 0.56
            sariLeft.shoulderRoll = -0.04
            sariLeft.elbowBend = 0.98
            sariLeft.fingerCurl = 0.62
            sariPose.leftArm = sariLeft

            var bimaPose = CharacterPose()
            bimaPose.position = bimaSeatPos
            bimaPose.yawDeg = lerp(-14.0, -28.0, smoothstep(51.8, 53.4, t))
            bimaPose.seated = true
            bimaPose.torsoPitchDeg = 3.0 + bagLift * 5.0
            bimaPose.torsoRollDeg = -bagLift * 4.5
            bimaPose.headYawDeg = lerp(-6.0, -22.0, smoothstep(51.8, 53.2, t))
            bimaPose.headPitchDeg = lerp(6.0, -8.0, smoothstep(52.0, 53.5, t)) + sin(t * 3.4) * bimaMouth * 1.8
            bimaPose.blink = bimaBlink
            bimaPose.smile = lerp(0.18, 0.72, bimaWonder)
            bimaPose.mouthOpen = bimaMouth
            bimaPose.browLift = lerp(0.0, 0.26, bimaWonder)
            bimaPose.browTilt = 0.0
            bimaPose.breathPhase = t
            bimaPose.showPocketEnvelope = false

            // Left hand cradles chrome stopwatch rim cleanly from behind/below without crossing dial digits
            var bimaLeft = ArmPose()
            bimaLeft.shoulderPitch = 0.54
            bimaLeft.shoulderRoll = -0.08
            bimaLeft.elbowBend = 1.18
            bimaLeft.forearmTwist = -0.22
            bimaLeft.wristPitch = -0.14
            bimaLeft.fingerCurl = 0.42
            bimaLeft.indexRelease = 0.14
            bimaLeft.thumbCurl = swPressed ? 0.58 : 0.34
            bimaPose.leftArm = bimaLeft

            var bimaRight = ArmPose()
            bimaRight.shoulderPitch = lerp(0.36, 0.82, bagLift)
            bimaRight.shoulderRoll = lerp(0.04, -0.24, bagLift)
            bimaRight.elbowBend = lerp(0.95, 0.48, bagLift)
            bimaRight.fingerCurl = lerp(0.34, 0.82, bagLift)
            bimaPose.rightArm = bimaRight

            let (sariEye, bimaEye) = applyPosesAndFetchEyes(sari: sari, sariPose: &sariPose, bima: bima, bimaPose: &bimaPose)

            // Anchor stopwatch ~1.8 cm forward/up along Bima's thumb/index rim so 00:06 face is 100% unobstructed!
            world.stopwatchNode.isHidden = false
            world.stopwatchNode.position = addV3(bima.worldLeftHandPosition(), v3(-0.006, 0.032, 0.032))
            world.stopwatchNode.eulerAngles = v3(-0.26, -0.14, 0.04)

            world.jobLetterNode.isHidden = false
            world.jobLetterNode.position = addV3(sari.worldLeftHandPosition(), v3(0.02, 0.05, 0.02))
            world.jobLetterNode.eulerAngles = v3(-0.26, 0.38, 0.08)

            // CRITICAL: Sari's step & glance at Bima's pocket pen begin BEFORE locking eyes with Bima!
            let sariGlanceToBima = smootherstep(52.1, 53.1, t)
            sariPose.lookTarget = lerpV3(pocketPenPos, bimaEye, sariGlanceToBima)
            bimaPose.lookTarget = lerpV3(world.stopwatchNode.position, sariEye, smoothstep(51.8, 52.8, t))
            sari.apply(pose: sariPose)
            bima.apply(pose: bimaPose)

            let pA = smootherstep(51.0, 54.8, t)
            let camPos = v3(lerp(-0.04, -0.14, pA), 1.24, 3.20)
            let camTarget = v3(lerp(-0.06, -0.16, pA), 1.00, 0.08)
            applyCamera(camera, spec: CameraSpec(
                position: camPos,
                target: camTarget,
                focalLengthMM: 34.0,
                focusDistance: distV3(camPos, camTarget),
                fStop: 2.2,
                exposureOffset: 0.35,
                vignette: 0.24,
                bloom: 0.26,
                saturation: 1.09,
                contrast: 0.08
            ))
        } else if t < 56.8 {
            // Beat 6B (54.8–56.8s): True 50mm golden-sunlit insert on Bima's left hand stopping chrome stopwatch
            // RIGHT AT 00:06 ("Baru enam detik.") while travelBagNode settles onto floor!
            world.travelBagNode.isHidden = false
            world.travelBagNode.position = v3(0.36, 0.01, 0.48)
            world.travelBagNode.eulerAngles = v3(0.0, -0.30, 0.0)

            world.mechanicFolderNode.isHidden = false
            world.mechanicFolderNode.position = v3(Double(bimaSeatPos.x) - 0.02, seatY + 0.13, 0.27)
            world.mechanicFolderNode.eulerAngles = v3(-1.12, -0.06, -0.02)

            world.clickPenNode.isHidden = false
            world.clickPenNode.position = pocketPenPos
            world.clickPenNode.eulerAngles = v3(0.06, 0.0, 0.14)

            // Sari settles cleanly into busSariPos off-frame during the stopwatch insert
            var sariPose = CharacterPose()
            sariPose.position = sariSeatPos
            sariPose.yawDeg = 16.0
            sariPose.seated = true
            sariPose.blink = sariBlink
            sariPose.smile = 0.32
            sariPose.breathPhase = t
            sariPose.showOrangePatch = true
            sariPose.showGreenApron = false
            sariPose.leftArm = seatedLapArm(inward: 0.10)
            sariPose.rightArm = seatedLapArm(inward: -0.10)

            var bimaPose = CharacterPose()
            bimaPose.position = bimaSeatPos
            bimaPose.yawDeg = -20.0
            bimaPose.seated = true
            bimaPose.torsoPitchDeg = 4.0
            bimaPose.headYawDeg = -8.0
            bimaPose.headPitchDeg = 14.0
            bimaPose.blink = bimaBlink
            bimaPose.smile = 0.74
            bimaPose.mouthOpen = bimaMouth
            bimaPose.browLift = 0.16
            bimaPose.breathPhase = t
            bimaPose.showPocketEnvelope = false

            // Left fingers gently cradle behind/around the bottom-left chrome rim — ZERO fingers crossing over 00:06 digits!
            var bimaLeft = ArmPose()
            bimaLeft.shoulderPitch = 0.58
            bimaLeft.shoulderRoll = -0.08
            bimaLeft.elbowBend = 1.20
            bimaLeft.forearmTwist = -0.24
            bimaLeft.wristPitch = -0.16
            bimaLeft.fingerCurl = 0.40
            bimaLeft.indexRelease = 0.16
            bimaLeft.thumbCurl = swPressed ? 0.60 : 0.34
            bimaPose.leftArm = bimaLeft
            bimaPose.rightArm = seatedLapArm(inward: -0.12)

            sari.apply(pose: sariPose)
            bima.apply(pose: bimaPose)

            // Shift stopwatch ~1.8 cm forward/up along Bima's thumb/index rim so 00:06 digits are completely unobstructed!
            let swPos = addV3(bima.worldLeftHandPosition(), v3(-0.006, 0.032, 0.032))
            world.stopwatchNode.isHidden = false
            world.stopwatchNode.position = swPos
            world.stopwatchNode.eulerAngles = v3(-0.22, -0.08, 0.04)

            sariPose.lookTarget = swPos
            bimaPose.lookTarget = swPos
            sari.apply(pose: sariPose)
            bima.apply(pose: bimaPose)

            let pIns = smootherstep(54.8, 56.8, t)
            let camPos = addV3(swPos, v3(lerp(-0.06, -0.04, pIns), 0.18, lerp(1.06, 0.96, pIns)))
            applyCamera(camera, spec: CameraSpec(
                position: camPos,
                target: swPos,
                focalLengthMM: 50.0,
                focusDistance: distV3(camPos, swPos),
                fStop: 2.0,
                exposureOffset: 0.35,
                vignette: 0.22,
                bloom: 0.26,
                saturation: 1.09,
                contrast: 0.09
            ))
        } else {
            // Beat 6C (56.8–66.0s): THE FINALE TWO-SHOT matching Sebangku-3D.png!
            // Keyframe "E03_S06_BusEnamDetik" at t = 63.0s!
            //  - Bima's RIGHT hand genuinely holds clickPenNode extending toward Sari's reaching RIGHT fingers!
            //  - Bima's LEFT hand holds chrome stopwatch showing 00:06!
            //  - Warm +0.35 exposure so Sari & Bima's laughing faces glow warmly in golden late-afternoon light!
            let drawPen = smootherstep(57.0, 58.6, t)
            let sariReach = smootherstep(59.2, 62.6, t)
            let penComplete = smootherstep(63.7, 65.4, t)
            let laughBuild = smootherstep(62.4, 64.2, t)
            let laughChuckle = sin(t * 7.8) * 1.3 * laughBuild

            // Travel bag rests neatly on floor beside Bima
            world.travelBagNode.isHidden = false
            world.travelBagNode.position = v3(0.36, 0.01, 0.48)
            world.travelBagNode.eulerAngles = v3(0.0, -0.30, 0.0)

            // Open job letter on Sari's lap; mechanic folder on Bima's lap (exact Sebangku-3D.png!)
            world.jobLetterNode.isHidden = false
            world.jobLetterNode.position = v3(Double(sariSeatPos.x) + 0.01, seatY + 0.14 + rideBob, 0.29)
            world.jobLetterNode.eulerAngles = v3(-1.14, 0.08, 0.03)

            world.mechanicFolderNode.isHidden = false
            world.mechanicFolderNode.position = v3(Double(bimaSeatPos.x) - 0.02, seatY + 0.13 + rideBob, 0.28)
            world.mechanicFolderNode.eulerAngles = v3(-1.14, -0.06, -0.02)

            // Sari seated on weathered teal vinyl bench (left), radiant sunlit laughter — NO magic flash!
            var sariPose = CharacterPose()
            sariPose.position = v3(Double(sariSeatPos.x), rideBob, Double(sariSeatPos.z))
            sariPose.yawDeg = lerp(16.0, 22.0, smoothstep(59.0, 63.0, t))
            sariPose.seated = true
            sariPose.torsoPitchDeg = 3.0 + sariReach * 2.0 + laughChuckle * 0.35
            sariPose.torsoRollDeg = 2.0 + sin(t * 0.9) * 0.6
            sariPose.headYawDeg = lerp(14.0, 22.0, smoothstep(59.5, 63.0, t))
            sariPose.headPitchDeg = lerp(-1.0, -5.0, laughBuild) + laughChuckle + sin(t * 3.4) * sariMouth * 1.5
            sariPose.headRollDeg = lerp(2.0, 6.0, laughBuild)
            sariPose.blink = sariBlink
            sariPose.smile = lerp(0.46, 0.94, laughBuild)
            sariPose.mouthOpen = max(sariMouth, laughBuild * (0.28 + 0.10 * sin(t * 7.8)))
            sariPose.browLift = lerp(0.22, 0.34, laughBuild)
            sariPose.browTilt = -0.05
            sariPose.breathPhase = t
            sariPose.showOrangePatch = true
            sariPose.showGreenApron = false

            // Sari's left hand rests naturally on her open job letter; right hand reaches cleanly up-center to meet clickPenNode!
            var sariLeft = ArmPose()
            sariLeft.shoulderPitch = 0.42
            sariLeft.shoulderRoll = -0.04
            sariLeft.elbowBend = 1.06
            sariLeft.fingerCurl = 0.26
            sariPose.leftArm = sariLeft

            var sariRight = ArmPose()
            sariRight.shoulderPitch = lerp(0.46, 0.86, sariReach) - penComplete * 0.12
            sariRight.shoulderRoll = lerp(-0.06, -0.18, sariReach)
            sariRight.shoulderYaw = 0.20 * sariReach
            sariRight.elbowBend = lerp(1.06, 0.86, sariReach) + penComplete * 0.18
            sariRight.forearmTwist = -0.16 * sariReach
            sariRight.fingerCurl = lerp(0.26, 0.34, sariReach) + penComplete * 0.40
            sariRight.thumbCurl = lerp(0.24, 0.40, sariReach) + penComplete * 0.38
            sariPose.rightArm = sariRight

            // Bima seated by golden sunset window, right hand passing clickPenNode across & left hand cradling 00:06 stopwatch!
            var bimaPose = CharacterPose()
            bimaPose.position = v3(Double(bimaSeatPos.x), rideBob, Double(bimaSeatPos.z))
            bimaPose.yawDeg = lerp(-18.0, -24.0, smoothstep(59.0, 63.0, t))
            bimaPose.seated = true
            bimaPose.torsoPitchDeg = 3.0 + drawPen * 2.0 + laughChuckle * 0.30
            bimaPose.torsoRollDeg = -2.0 + sin(t * 0.85) * 0.5
            bimaPose.headYawDeg = lerp(-14.0, -22.0, smoothstep(59.5, 63.0, t))
            bimaPose.headPitchDeg = lerp(-1.5, -5.0, laughBuild) + laughChuckle * 0.8 + sin(t * 3.1) * bimaMouth * 1.5
            bimaPose.headRollDeg = lerp(-2.0, -5.0, laughBuild)
            bimaPose.blink = bimaBlink
            bimaPose.smile = lerp(0.58, 0.90, laughBuild)
            bimaPose.mouthOpen = max(bimaMouth, laughBuild * (0.20 + 0.08 * sin(t * 7.2)))
            bimaPose.browLift = lerp(0.12, 0.26, laughBuild)
            bimaPose.browTilt = -0.04
            bimaPose.breathPhase = t
            bimaPose.showPocketEnvelope = false

            // Bima's left hand cradles stopped chrome stopwatch (00:06) cleanly from behind/below rim above his mechanic folder
            var bimaLeft = ArmPose()
            bimaLeft.shoulderPitch = 0.50
            bimaLeft.shoulderRoll = -0.04
            bimaLeft.elbowBend = 1.18
            bimaLeft.forearmTwist = -0.22
            bimaLeft.wristPitch = -0.14
            bimaLeft.fingerCurl = 0.42
            bimaLeft.indexRelease = 0.14
            bimaLeft.thumbCurl = 0.36
            bimaPose.leftArm = bimaLeft

            // Bima's right hand genuinely lifts clickPenNode to chest-center handover height!
            var bimaRight = ArmPose()
            bimaRight.shoulderPitch = lerp(0.76, 0.88, drawPen) - penComplete * 0.24
            bimaRight.shoulderRoll = lerp(-0.12, -0.20, drawPen) + penComplete * 0.14
            bimaRight.shoulderYaw = -0.14 * drawPen
            bimaRight.elbowBend = lerp(1.16, 0.92, drawPen) + penComplete * 0.26
            bimaRight.forearmTwist = 0.22
            bimaRight.fingerCurl = lerp(0.76, 0.72, drawPen) * (1.0 - 0.55 * penComplete)
            bimaRight.thumbCurl = lerp(0.72, 0.68, drawPen) * (1.0 - 0.55 * penComplete)
            bimaPose.rightArm = bimaRight

            let (sariEye, bimaEye) = applyPosesAndFetchEyes(sari: sari, sariPose: &sariPose, bima: bima, bimaPose: &bimaPose)

            // Anchor stopwatchNode directly to Bima's LEFT hand socket & clickPenNode directly to Bima's RIGHT -> Sari's RIGHT hand!
            let bimaL = bima.worldLeftHandPosition()
            let bimaR = bima.worldRightHandPosition()
            let sariR = sari.worldRightHandPosition()

            world.stopwatchNode.isHidden = false
            world.stopwatchNode.position = addV3(bimaL, v3(-0.006, 0.032, 0.032))
            world.stopwatchNode.eulerAngles = v3(-0.20, -0.10, 0.05)

            // Pen gripped inside Bima's right fingers extending toward Sari's reaching right fingers,
            // completing smoothly into Sari's right hand at 63.7..65.4s!
            let penInBima = addV3(bimaR, v3(-0.022, 0.010, 0.008))
            let penInSari = addV3(sariR, v3(0.012, 0.010, 0.008))
            let penStage1 = lerpV3(pocketPenPos, penInBima, drawPen)
            let penPosFinal = lerpV3(penStage1, penInSari, penComplete)
            world.clickPenNode.isHidden = false
            world.clickPenNode.position = penPosFinal
            world.clickPenNode.eulerAngles = v3(
                0.06,
                lerp(0.0, 0.10, drawPen),
                lerp(0.14, -1.26, drawPen) + penComplete * 0.28
            )

            // Sari glances briefly at the pen handover, then locks eyes with Bima for the first time in bright laughter!
            let sariEyeLock = smootherstep(61.8, 62.7, t)
            sariPose.lookTarget = lerpV3(penPosFinal, bimaEye, max(1.0 - smoothstep(58.0, 59.5, t), sariEyeLock))
            bimaPose.lookTarget = sariEye
            sari.apply(pose: sariPose)
            bima.apply(pose: bimaPose)

            // Iconic Sebangku-3D.png framing inside vintage teal bus cabin with warm +0.35 sunset exposure!
            let avgEyeY = clamp(0.5 * (Double(sariEye.y) + Double(bimaEye.y)), 0.98, 1.32)
            let pFinale = smootherstep(56.8, 66.0, t)
            let camPos = v3(
                lerp(-0.02, 0.01, pFinale) + rideSway,
                avgEyeY + 0.04 + rideBob * 0.5,
                lerp(3.28, 3.06, pFinale)
            )
            let camTarget = v3(0.03, avgEyeY - 0.13, 0.06)

            applyCamera(camera, spec: CameraSpec(
                position: camPos,
                target: camTarget,
                focalLengthMM: 46.0,
                focusDistance: distV3(camPos, camTarget),
                fStop: 2.2,
                exposureOffset: 0.35,
                vignette: 0.22,
                bloom: 0.30,
                saturation: 1.10,
                contrast: 0.08
            ))
        }
    }

    // MARK: - Private Pure-Math Animation Helpers (Zero Allocations)

    private func alignRightHand(
        of rig: CharacterRig,
        pose: inout CharacterPose,
        to desiredHandPos: SCNVector3
    ) {
        rig.apply(pose: pose)
        let actual = rig.worldRightHandPosition()
        let delta = subV3(desiredHandPos, actual)
        pose.position = addV3(pose.position, delta)
        rig.apply(pose: pose)
    }

    private func applyPosesAndFetchEyes(
        sari: CharacterRig,
        sariPose: inout CharacterPose,
        bima: CharacterRig,
        bimaPose: inout CharacterPose
    ) -> (SCNVector3, SCNVector3) {
        sari.apply(pose: sariPose)
        bima.apply(pose: bimaPose)
        return (sari.worldEyePosition(), bima.worldEyePosition())
    }

    private func speechMouth(at t: Double, windows: [(Double, Double, Double)]) -> Double {
        for (start, end, amp) in windows {
            if t >= start && t <= end {
                let envIn = smoothstep(start, start + 0.12, t)
                let envOut = 1.0 - smoothstep(end - 0.14, end, t)
                let syllables = 0.50
                    + 0.28 * sin(t * 17.5 + start * 3.1)
                    + 0.16 * sin(t * 27.3 + end * 1.7)
                    + 0.06 * cos(t * 9.8)
                return clamp01(envIn * envOut * amp * clamp01(syllables))
            }
        }
        return 0.0
    }

    private func naturalBlink(at t: Double, seed: Double) -> Double {
        let period = 3.75 + 0.25 * sin(seed)
        let phase = (t + seed).truncatingRemainder(dividingBy: period)
        let normPhase = phase < 0.0 ? phase + period : phase
        if normPhase < 0.07 {
            return smootherstep(0.0, 0.07, normPhase)
        } else if normPhase < 0.19 {
            return 1.0 - smootherstep(0.07, 0.19, normPhase)
        }
        return 0.0
    }

    private func pulse(_ t: Double, center: Double, halfWidth: Double) -> Double {
        let d = abs(t - center)
        if d >= halfWidth { return 0.0 }
        let u = 1.0 - (d / halfWidth)
        return u * u * (3.0 - 2.0 * u)
    }

    private func relaxedStandingArm(side: Double) -> ArmPose {
        var a = ArmPose()
        a.shoulderPitch = 0.10
        a.shoulderRoll = 0.06 * side
        a.elbowBend = 0.28
        a.fingerCurl = 0.24
        a.thumbCurl = 0.20
        return a
    }

    private func seatedLapArm(inward: Double) -> ArmPose {
        var a = ArmPose()
        a.shoulderPitch = 0.44
        a.shoulderRoll = inward
        a.elbowBend = 1.04
        a.fingerCurl = 0.26
        a.thumbCurl = 0.22
        return a
    }
}
