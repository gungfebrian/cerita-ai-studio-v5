import Foundation
import Metal
import SceneKit
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers
import Darwin

// MARK: - 11-Shot Snappy TikTok E01 Director ("Rekor 4 Menit" — Soft-Block Vinyl Toon 3D)

final class E01TikTokDirector {
    let timeline: TimelineV2
    let lipSync: LipSyncTrack30

    init(timeline: TimelineV2, lipSync: LipSyncTrack30) {
        self.timeline = timeline
        self.lipSync = lipSync
    }

    func update(
        time t: Double,
        frame: Int,
        world: BlockWorldV2,
        sari: BlockCharacterRig,
        bima: BlockCharacterRig,
        camera: SCNNode,
        bank: V2TextureAndFXBank,
        overlay: inout OverlayState
    ) {
        let m = timeline.markers
        let ls = lipSync.sample(atFrame: frame)
        world.resetProps()
        world.setMood(dramatic: false)
        overlay = OverlayState()

        // Active kinetic TikTok subtitle chunk
        if let cap = timeline.activeCaption(at: t) {
            overlay.captionText = cap.text
            overlay.captionHighlight = cap.highlight
            overlay.captionPopAge = max(0.0, t - cap.start)
        }

        // Periodic natural 3-frame blink helper
        func autoBlink(_ phaseOffset: Double) -> Bool {
            let cyc = (t + phaseOffset).truncatingRemainder(dividingBy: 3.1)
            return cyc > 2.95 && cyc < 3.06
        }

        // Base poses
        var sp = BlockPose()
        var bp = BlockPose()
        sp.mouthOpen = ls.sariLive
        bp.mouthOpen = ls.bimaLive
        sp.blink = autoBlink(0.4)
        bp.blink = autoBlink(1.7)

        // Subtle living idle bounce & speech rhythm!
        let sariTalkBounce = ls.sariLive * 0.045 * sin(t * 22.0)
        let bimaTalkBounce = ls.bimaLive * 0.045 * sin(t * 20.0)
        sp.squashY = 1.0 + sariTalkBounce
        bp.squashY = 1.0 + bimaTalkBounce
        sp.hairBounce = sin(t * 5.0) * 0.25 + ls.sariLive * sin(t * 18.0) * 0.55
        bp.hairBounce = sin(t * 4.5 + 1.0) * 0.20 + ls.bimaLive * sin(t * 16.0) * 0.45

        // Camera defaults
        var camPos = v3(0.0, 0.92, 2.05)
        var camTarget = v3(0.0, 0.78, 0.0)
        var fovMM = 44.0
        var fStop = 3.2
        var focusDist = 1.95
        var shakeAmp = 0.0

        // BEAT 1 (0.0 .. hook_twist): INSTANT HOOK! Sari framed cleanly with full 20L rule board!
        if t < m.hook_twist {
            let u = smoothstep(0.0, m.hook_twist, t)
            let pop = bounceImpulse(age: t, decay: 6.0, freq: 13.0)
            sp.position = v3(-0.24, 0.0, 0.42)
            sp.yawDeg = 14.0
            sp.jumpY = max(0.0, pop * 0.09)
            sp.squashY += pop * 0.14
            sp.headRollDeg = -6.0 + sin(t * 5.2) * 4.5
            sp.leftArmPitchDeg = 68.0 + sin(t * 7.5) * 14.0
            sp.leftArmRollDeg = 22.0
            sp.rightArmPitchDeg = 24.0
            sp.rightArmRollDeg = 14.0
            sp.expression = .happyTease

            bp.position = v3(0.46, 0.0, -0.35)
            bp.yawDeg = -18.0
            bp.expression = .warmSoft

            world.boardRulesNode.position = v3(0.14, 1.30, 0.06)
            world.boardRulesNode.eulerAngles = v3(0, -0.06, 0.02)

            camPos = lerpV3(v3(0.02, 0.92, 2.52), v3(0.00, 0.88, 2.24), u)
            camTarget = v3(0.00, 0.78, 0.20)
            fovMM = 36.0
            focusDist = 2.05

            overlay.speedLinesAlpha = (1.0 - smoothstep(0.35, 1.0, t)) * 0.65
            overlay.sprites.append(ComicFXSprite(kind: .exclamationRed, normX: 0.88, normY: 0.13, scale: springPop(age: t), phase: t))
        }
        // BEAT 2 (hook_twist .. tease_start): Two-shot Sari & Bima!
        else if t < m.tease_start {
            let age = t - m.hook_twist
            let u = smoothstep(m.hook_twist, m.tease_start, t)
            let pop = bounceImpulse(age: age, decay: 6.5, freq: 14.0)

            sp.position = v3(-0.34, 0.0, 0.36)
            sp.yawDeg = 26.0
            sp.headYawDeg = -12.0
            sp.headRollDeg = 8.0 + sin(t * 5.0) * 3.5
            sp.squashY += pop * 0.12
            sp.leftArmPitchDeg = 52.0
            sp.leftArmRollDeg = 20.0
            sp.expression = .hopeful

            bp.position = v3(0.34, 0.0, 0.32)
            bp.yawDeg = -24.0
            bp.headRollDeg = -5.0
            bp.rightArmPitchDeg = 42.0
            bp.rightArmRollDeg = 18.0
            bp.expression = .warmSoft

            camPos = lerpV3(v3(0.0, 0.90, 2.48), v3(0.0, 0.86, 2.18), u)
            camTarget = v3(0.0, 0.72, 0.34)
            fovMM = 38.0
            focusDist = 2.00

            overlay.sprites.append(ComicFXSprite(kind: .heartsAndSparkles, normX: 0.50, normY: 0.22, scale: springPop(age: age), phase: t))
        }
        // BEAT 3 (tease_start .. tease_bima): Sari flashes chrome stopwatch cleanly beside her!
        else if t < m.tease_bima {
            let age = t - m.tease_start
            let u = smoothstep(m.tease_start, m.tease_bima, t)
            let pop = bounceImpulse(age: age, decay: 6.0, freq: 14.0)

            sp.position = v3(-0.22, 0.0, 0.40)
            sp.yawDeg = 18.0
            sp.jumpY = max(0.0, pop * 0.07)
            sp.squashY += pop * 0.12
            sp.headRollDeg = -8.0 + sin(t * 6.0) * 4.0
            sp.leftArmPitchDeg = 82.0 + sin(t * 6.0) * 6.0
            sp.leftArmRollDeg = 18.0
            sp.expression = .happyTease

            bp.position = v3(0.46, 0.0, 0.18)
            bp.yawDeg = -40.0
            bp.expression = .warmSoft

            world.updateStopwatch(seconds: 0.0, running: false, alarmRed: false, bank: bank)
            world.stopwatchNode.isHidden = false
            world.stopwatchNode.position = v3(0.14, 0.56 + sin(t * 6.0) * 0.016, 0.72)
            world.stopwatchNode.eulerAngles = v3(-0.08, -0.06, 0.05)

            camPos = lerpV3(v3(-0.04, 0.86, 2.34), v3(-0.04, 0.84, 2.08), u)
            camTarget = v3(-0.04, 0.70, 0.44)
            fovMM = 38.0
            focusDist = 1.72

            overlay.timerSeconds = 0.0
            overlay.timerScale = springPop(age: age)
        }
        // BEAT 4 (tease_bima .. stakes_start): Bima smug proud ^ ^ "Empat menit lah! Rekor tuh!"
        else if t < m.stakes_start {
            let age = t - m.tease_bima
            let pop = bounceImpulse(age: age, decay: 5.5, freq: 15.0)

            sp.position = v3(-0.48, 0.0, 0.24)
            sp.yawDeg = 46.0
            sp.expression = .happyTease

            bp.position = v3(0.12, 0.0, 0.44)
            bp.yawDeg = -14.0
            bp.jumpY = max(0.0, pop * 0.11)
            bp.squashY += pop * 0.16
            bp.headPitchDeg = -6.0
            bp.headRollDeg = 7.0
            bp.leftArmPitchDeg = 115.0
            bp.leftArmRollDeg = 22.0
            bp.rightArmPitchDeg = 35.0
            bp.rightArmRollDeg = 20.0
            bp.expression = .smugProud

            camPos = lerpV3(v3(0.10, 0.88, 2.18), v3(0.10, 0.86, 1.94), smoothstep(m.tease_bima, m.stakes_start, t))
            camTarget = v3(0.10, 0.76, 0.44)
            fovMM = 40.0
            focusDist = 1.62

            overlay.sprites.append(ComicFXSprite(kind: .sparklesGold, normX: 0.74, normY: 0.18, scale: springPop(age: age), phase: t))
        }
        // BEAT 5 (stakes_start .. banter_start): Bus board + Bima serious with pocket envelope!
        else if t < m.banter_start {
            let u = smoothstep(m.stakes_start, m.banter_start, t)
            world.setMood(dramatic: true)

            sp.position = v3(-0.34, 0.0, 0.36)
            sp.yawDeg = 34.0
            sp.headPitchDeg = 4.0
            sp.expression = .confused

            bp.position = v3(0.30, 0.0, 0.40)
            bp.yawDeg = -28.0
            bp.headPitchDeg = 5.0
            bp.headRollDeg = -4.0
            bp.rightArmPitchDeg = 54.0
            bp.rightArmRollDeg = 12.0
            bp.expression = .warmSoft

            world.boardBusNode.position = v3(0.0, 1.32, -0.02)
            world.boardBusNode.eulerAngles = v3(0, 0.0, 0.0)

            camPos = lerpV3(v3(0.0, 0.94, 2.66), v3(0.02, 0.90, 2.38), u)
            camTarget = v3(0.0, 0.82, 0.24)
            fovMM = 36.0
            focusDist = 2.15
        }
        // BEAT 6 (banter_start .. wipe_start): Warm cute banter
        else if t < m.wipe_start {
            let isBimaLine = (t >= m.banter_bima)
            let age = isBimaLine ? (t - m.banter_bima) : (t - m.banter_start)
            let pop = bounceImpulse(age: age, decay: 6.5, freq: 13.0)

            sp.position = v3(-0.30, 0.0, 0.40)
            sp.yawDeg = 42.0
            sp.headRollDeg = isBimaLine ? -4.0 : 11.0
            sp.squashY += (!isBimaLine ? pop * 0.10 : 0.0)
            sp.leftArmPitchDeg = isBimaLine ? 22.0 : 62.0
            sp.leftArmRollDeg = 18.0
            sp.expression = isBimaLine ? .warmSoft : .hopeful

            bp.position = v3(0.30, 0.0, 0.40)
            bp.yawDeg = -42.0
            bp.headRollDeg = isBimaLine ? -8.0 : 3.0
            bp.squashY += (isBimaLine ? pop * 0.10 : 0.0)
            bp.expression = .warmSoft

            if !isBimaLine {
                camPos = v3(-0.18, 0.86, 2.18)
                camTarget = v3(-0.22, 0.74, 0.40)
                overlay.sprites.append(ComicFXSprite(kind: .sweatDrop, normX: 0.24, normY: 0.26, scale: springPop(age: age), phase: t))
            } else {
                camPos = v3(0.18, 0.86, 2.18)
                camTarget = v3(0.22, 0.74, 0.40)
                overlay.sprites.append(ComicFXSprite(kind: .heartsAndSparkles, normX: 0.72, normY: 0.22, scale: springPop(age: age), phase: t))
            }
            fovMM = 40.0
            focusDist = 1.78
        }
        // BEAT 7 (wipe_start .. montage_start): MEMORY WIPE! Full 4-screw copper plate + Bima's mitten -> Full faucet + water + jerrycan!
        else if t < m.montage_start {
            let c1 = exp(-pow((t - m.click1) / 0.045, 2.0))
            let c2 = exp(-pow((t - m.click2) / 0.045, 2.0))
            let pressDepth = smoothstep(m.wipe_start, m.click1, t) * 0.008 + (c1 + c2) * 0.009
            world.setPlatePress(pressDepth)

            let waterOn = (t >= m.water_start)
            world.updateWater(active: waterOn, time: t)

            if !waterOn {
                sp.visible = false
                bp.position = v3(0.46, 0.0, 0.14)
                bp.yawDeg = -76.0
                bp.torsoPitchDeg = 4.0
                bp.rightArmPitchDeg = 72.0 - pressDepth * 350.0
                bp.rightArmRollDeg = 8.0
                bp.expression = .warmSoft

                camPos = v3(-0.04, 1.18, 1.38)
                camTarget = v3(0.06, BlockWorldV2.counterTopY + 0.04, 0.06)
                fovMM = 38.0
                focusDist = 1.32
                shakeAmp = (c1 + c2) * 0.018
            } else {
                sp.visible = false
                bp.visible = false
                world.updateStopwatch(seconds: max(0.0, t - m.water_start), running: true, alarmRed: false, bank: bank)
                world.stopwatchNode.isHidden = false
                world.stopwatchNode.position = v3(0.06, BlockWorldV2.counterTopY + 0.14, 0.16)
                world.stopwatchNode.eulerAngles = v3(-0.14, 0.12, 0.0)

                camPos = lerpV3(v3(0.24, 0.98, 1.56), v3(0.24, 0.94, 1.38), smoothstep(m.water_start, m.montage_start, t))
                camTarget = v3(0.26, 0.78, 0.04)
                fovMM = 38.0
                focusDist = 1.42

                overlay.timerSeconds = max(0.0, t - m.water_start)
                overlay.timerScale = springPop(age: t - m.water_start)
            }

            let flashAge = abs(t - m.click2)
            if flashAge < 0.09 {
                overlay.whiteFlashAlpha = (1.0 - flashAge / 0.09) * 0.85
            }
        }
        // BEAT 8 (montage_start .. twist_slam): 4-MINUTE COUNTDOWN MONTAGE!
        else if t < m.twist_slam {
            let u = smoothstep(m.montage_start, m.twist_slam, t)
            let displaySec = lerp(2.0, 239.8, pow(u, 0.82))

            sp.position = v3(-0.20, BlockWorldV2.benchTopY - 0.10, BlockWorldV2.benchCenterZ)
            sp.yawDeg = 10.0
            sp.seated = true
            sp.footSwingPhase = t
            sp.headRollDeg = sin(t * 4.2) * 8.0
            sp.leftArmPitchDeg = 54.0 + sin(t * 5.0) * 8.0
            sp.leftArmRollDeg = 14.0
            sp.expression = .happyTease

            world.clickPenNode.isHidden = false
            world.clickPenNode.position = v3(0.06, BlockWorldV2.benchTopY + 0.34 + sin(t * 5.0) * 0.02, BlockWorldV2.benchCenterZ + 0.22)
            world.clickPenNode.eulerAngles = v3(0.15, 0.3, 0.45 + sin(t * 5.0) * 0.15)

            bp.position = lerpV3(v3(0.45, 0.0, 0.45), v3(0.58, 0.0, 1.55), u)
            bp.yawDeg = -10.0
            bp.jumpY = abs(sin(t * 10.0)) * 0.035
            bp.expression = .deadpan

            camPos = lerpV3(v3(-0.08, 0.92, BlockWorldV2.benchCenterZ + 2.38), v3(-0.06, 0.88, BlockWorldV2.benchCenterZ + 2.08), u)
            camTarget = v3(-0.10, 0.68, BlockWorldV2.benchCenterZ)
            fovMM = 38.0
            focusDist = 2.15

            overlay.timerSeconds = displaySec
            overlay.timerScale = 1.0 + 0.05 * sin(t * 14.0)
            overlay.sprites.append(ComicFXSprite(kind: .heartsAndSparkles, normX: 0.22, normY: 0.26, scale: 0.85, phase: t))
        }
        // BEAT 9 (twist_slam .. hope_start): 04:01 RED ALARM + DEAD SILENCE + "Permisi… Mbak Sari, ya?"
        else if t < m.hope_start {
            let age = t - m.twist_slam
            world.setMood(dramatic: true)

            sp.position = v3(-0.46, BlockWorldV2.benchTopY - 0.10, BlockWorldV2.benchCenterZ)
            sp.yawDeg = 38.0
            sp.seated = true
            sp.expression = .hopeful

            bp.position = v3(0.36, 0.0, BlockWorldV2.benchCenterZ + 0.12)
            bp.yawDeg = -34.0
            bp.headRollDeg = -8.0
            bp.rightArmPitchDeg = 64.0
            bp.rightArmRollDeg = 12.0
            bp.leftArmPitchDeg = 52.0
            bp.leftArmRollDeg = 14.0
            bp.expression = .confused

            world.photoNode.isHidden = false
            world.photoNode.position = v3(0.10, 0.56, BlockWorldV2.benchCenterZ + 0.32)
            world.photoNode.eulerAngles = v3(-0.08, -0.22, 0.06)

            world.envelopeNode.isHidden = false
            world.envelopeNode.position = v3(0.46, 0.50, BlockWorldV2.benchCenterZ + 0.34)
            world.envelopeNode.eulerAngles = v3(-0.10, -0.35, -0.08)

            camPos = lerpV3(v3(0.16, 0.90, BlockWorldV2.benchCenterZ + 2.40), v3(0.18, 0.86, BlockWorldV2.benchCenterZ + 2.12), smoothstep(m.twist_slam, m.hope_start, t))
            camTarget = v3(0.16, 0.72, BlockWorldV2.benchCenterZ + 0.12)
            fovMM = 38.0
            focusDist = 2.10
            shakeAmp = (age < 0.25) ? (1.0 - age / 0.25) * 0.022 : 0.0

            overlay.timerSeconds = 241.0 + age
            overlay.timerAlarmRed = true
            overlay.timerScale = 1.08 + bounceImpulse(age: age, decay: 5.5, freq: 18.0) * 0.22
            overlay.sprites.append(ComicFXSprite(kind: .questionTrio, normX: 0.64, normY: 0.21, scale: springPop(age: max(0.0, t - m.mbak_start + 0.12)), phase: t))
        }
        // BEAT 10 (hope_start .. memo_start): Sari jumps eagerly with pen -> freezes as Bima extends phone!
        else if t < m.memo_start {
            let isCold = (t >= m.cold_phone_start)
            let age = isCold ? (t - m.cold_phone_start) : (t - m.hope_start)
            let pop = bounceImpulse(age: age, decay: 6.0, freq: 14.0)
            world.setMood(dramatic: isCold)

            sp.position = v3(-0.34, BlockWorldV2.benchTopY - 0.10, BlockWorldV2.benchCenterZ)
            sp.yawDeg = 38.0
            sp.seated = true
            sp.jumpY = (!isCold) ? max(0.0, pop * 0.06) : 0.0
            sp.squashY += (!isCold) ? pop * 0.12 : 0.0
            sp.leftArmPitchDeg = 76.0
            sp.leftArmRollDeg = 14.0
            sp.expression = isCold ? .confused : .hopeful

            world.clickPenNode.isHidden = false
            world.clickPenNode.position = v3(-0.04, BlockWorldV2.benchTopY + 0.36, BlockWorldV2.benchCenterZ + 0.20)
            world.clickPenNode.eulerAngles = v3(0.0, 0.20, 0.12)

            bp.position = v3(0.42, 0.0, BlockWorldV2.benchCenterZ + 0.10)
            bp.yawDeg = -46.0
            bp.rightArmPitchDeg = isCold ? 74.0 : 22.0
            bp.rightArmRollDeg = 12.0
            bp.expression = .deadpan

            if isCold {
                world.updatePhone(playing: false, energy: 0.0, time: t, bank: bank)
                world.phoneNode.isHidden = false
                world.phoneNode.position = v3(0.14, 0.60, BlockWorldV2.benchCenterZ + 0.30)
                world.phoneNode.eulerAngles = v3(-0.08, -0.18, 0.04)
            }

            camPos = isCold
                ? v3(0.08, 0.88, BlockWorldV2.benchCenterZ + 2.28)
                : v3(-0.14, 0.86, BlockWorldV2.benchCenterZ + 2.16)
            camTarget = v3(isCold ? 0.06 : -0.16, 0.70, BlockWorldV2.benchCenterZ + 0.10)
            fovMM = 38.0
            focusDist = 2.00

            if isCold {
                overlay.sprites.append(ComicFXSprite(kind: .sweatDrop, normX: 0.20, normY: 0.28, scale: springPop(age: age), phase: t))
            }
        }
        // BEAT 11 (memo_start .. punchline_start): BOMBSHELL VOICE MEMO ("Kita putus, ya.") + SHOCK!
        else if t < m.punchline_start {
            let isBreakup = (t >= m.breakup_start)
            let bAge = max(0.0, t - m.breakup_start)
            world.setMood(dramatic: true)

            bp.mouthOpen = 0.0

            sp.position = v3(-0.24, BlockWorldV2.benchTopY - 0.10, BlockWorldV2.benchCenterZ)
            sp.yawDeg = 12.0
            sp.seated = true
            sp.headPitchDeg = isBreakup ? -4.0 : 4.0
            sp.squashY += isBreakup ? bounceImpulse(age: bAge, decay: 5.5, freq: 18.0) * 0.16 : 0.0
            sp.expression = isBreakup ? (bAge < 0.75 ? .shockedOO : .heartbroken) : .confused

            bp.position = v3(0.56, 0.0, BlockWorldV2.benchCenterZ + 0.06)
            bp.yawDeg = -52.0
            bp.expression = .deadpan

            world.updatePhone(playing: true, energy: ls.phoneAudio, time: t, bank: bank)
            world.phoneNode.isHidden = false
            world.phoneNode.position = v3(0.18, BlockWorldV2.benchTopY + 0.36, BlockWorldV2.benchCenterZ + 0.44)
            world.phoneNode.eulerAngles = v3(-0.06, -0.14, 0.02)

            if !isBreakup {
                camPos = lerpV3(v3(0.04, 0.78, BlockWorldV2.benchCenterZ + 2.02), v3(0.02, 0.76, BlockWorldV2.benchCenterZ + 1.82), smoothstep(m.memo_start, m.breakup_start, t))
                camTarget = v3(0.0, 0.66, BlockWorldV2.benchCenterZ + 0.24)
                fovMM = 40.0
                focusDist = 1.55
            } else {
                camPos = lerpV3(v3(-0.18, 0.80, BlockWorldV2.benchCenterZ + 1.96), v3(-0.20, 0.78, BlockWorldV2.benchCenterZ + 1.72), smoothstep(m.breakup_start, m.punchline_start, t))
                camTarget = v3(-0.22, 0.72, BlockWorldV2.benchCenterZ + 0.06)
                fovMM = 42.0
                focusDist = 1.74
                shakeAmp = (bAge < 0.32) ? (1.0 - bAge / 0.32) * 0.028 : 0.0
                if bAge < 0.09 {
                    overlay.whiteFlashAlpha = (1.0 - bAge / 0.09) * 0.78
                }
                overlay.speedLinesAlpha = clamp01(1.0 - bAge * 0.45) * 0.88
                overlay.sprites.append(ComicFXSprite(kind: .brokenHeart, normX: 0.78, normY: 0.19, scale: springPop(age: bAge), phase: t))
            }
        }
        // BEAT 12 (punchline_start .. outro_start): "Maaf… emang kita pacaran?" + PEN DROP!
        else if t < m.outro_start {
            let isPenDrop = (t >= m.pen_drop - 0.12)
            world.setMood(dramatic: true)

            sp.position = v3(-0.34, BlockWorldV2.benchTopY - 0.10, BlockWorldV2.benchCenterZ)
            sp.yawDeg = 32.0
            sp.seated = true
            sp.headPitchDeg = 8.0
            sp.leftArmPitchDeg = 64.0
            sp.leftArmRollDeg = 14.0
            sp.expression = .heartbroken

            bp.position = v3(0.32, 0.0, BlockWorldV2.benchCenterZ + 0.12)
            bp.yawDeg = -28.0
            bp.headRollDeg = 12.0
            bp.expression = .confused

            world.clickPenNode.isHidden = false
            let yStart = BlockWorldV2.benchTopY + 0.38
            let yFloor = BlockWorldV2.benchTopY + 0.020
            let dt = max(0.0, t - m.pen_drop)
            var penY = yStart
            var penRoll = 0.08
            if dt > 0.0 {
                let tHit = sqrt(2.0 * (yStart - yFloor) / 8.5)
                if dt < tHit {
                    penY = yStart - 0.5 * 8.5 * dt * dt
                    penRoll = 0.08 + dt * 2.2
                } else if dt < tHit + 0.20 {
                    let u = (dt - tHit) / 0.20
                    penY = yFloor + sin(u * Double.pi) * 0.075
                    penRoll = 0.55 - u * 0.45
                } else {
                    penY = yFloor
                    penRoll = 0.02
                }
            }
            world.clickPenNode.position = v3(-0.04, penY, BlockWorldV2.benchCenterZ + 0.18)
            world.clickPenNode.eulerAngles = v3(0.0, 0.18, CGFloat(penRoll))

            if !isPenDrop {
                camPos = v3(0.24, 0.88, BlockWorldV2.benchCenterZ + 2.08)
                camTarget = v3(0.26, 0.76, BlockWorldV2.benchCenterZ + 0.12)
                fovMM = 40.0
                focusDist = 1.94
                overlay.sprites.append(ComicFXSprite(kind: .questionTrio, normX: 0.58, normY: 0.19, scale: springPop(age: t - m.punchline_start), phase: t))
            } else {
                camPos = v3(-0.14, 0.72, BlockWorldV2.benchCenterZ + 1.65)
                camTarget = v3(-0.14, lerp(0.56, BlockWorldV2.benchTopY + 0.14, smoothstep(m.pen_drop, m.pen_drop + 0.42, t)), BlockWorldV2.benchCenterZ + 0.14)
                fovMM = 40.0
                focusDist = 1.50
            }
        }
        // =========================================================================
        // BEAT 13 (outro_start .. end): SNAPPY @yan_animation3-STYLE OUTRO CARD!
        // =========================================================================
        else {
            let oAge = max(0.0, t - m.outro_start)
            sp.visible = false
            bp.visible = false
            overlay.captionText = nil
            overlay.outroAlpha = smoothstep(0.0, 0.16, oAge)
            overlay.outroAge = oAge
        }

        // Apply characters
        sari.apply(pose: sp, bank: bank)
        bima.apply(pose: bp, bank: bank)

        // Apply camera with micro-shake kick
        if shakeAmp > 0.0001 {
            let sx = sin(t * 78.0) * shakeAmp
            let sy = cos(t * 94.0) * shakeAmp * 0.75
            camPos = v3(Double(camPos.x) + sx, Double(camPos.y) + sy, Double(camPos.z))
            camTarget = v3(Double(camTarget.x) + sx * 0.5, Double(camTarget.y) + sy * 0.5, Double(camTarget.z))
        }
        if let cam = camera.camera {
            camera.position = camPos
            camera.look(at: camTarget, up: v3(0, 1, 0), localFront: v3(0, 0, -1))
            cam.sensorHeight = 24.0
            cam.focalLength = CGFloat(fovMM)
            cam.zNear = 0.05
            cam.zFar = 80.0
            cam.wantsHDR = true
            cam.wantsExposureAdaptation = false
            cam.exposureOffset = 0.08
            cam.wantsDepthOfField = true
            cam.focusDistance = CGFloat(max(0.2, focusDist))
            cam.fStop = CGFloat(fStop)
            cam.bloomIntensity = 0.18
            cam.bloomThreshold = 0.94
            cam.vignettingIntensity = 0.24
            cam.saturation = 1.14
            cam.contrast = 0.08
        }
    }
}

// MARK: - Zero-Leak 30 FPS Metal Renderer Entrypoint

func saveBGRAPNG(_ bytes: UnsafePointer<UInt8>, width: Int, height: Int, path: String) -> Bool {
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
struct EmpatMenitV2App {
    static func main() {
        let args = CommandLine.arguments
        var v2Root = ""
        var visualDir = ""
        var mode = "stream"
        var width = 720
        var outDir = ""

        var i = 1
        while i < args.count {
            switch args[i] {
            case "--v2-root":    if i + 1 < args.count { v2Root = args[i + 1]; i += 1 }
            case "--visual-dir": if i + 1 < args.count { visualDir = args[i + 1]; i += 1 }
            case "--mode":       if i + 1 < args.count { mode = args[i + 1]; i += 1 }
            case "--width":      if i + 1 < args.count { width = Int(args[i + 1]) ?? 720; i += 1 }
            case "--out-dir":    if i + 1 < args.count { outDir = args[i + 1]; i += 1 }
            default: break
            }
            i += 1
        }
        guard !v2Root.isEmpty else { fputs("ERROR: --v2-root required\n", stderr); exit(2) }
        let W = max(180, min(1080, (width / 18) * 18))
        let H = W * 16 / 9

        let timeline = TimelineV2.load(path: "\(v2Root)/Audio/timeline_v2.json")
        let lipSync = LipSyncTrack30.load(csvPath: "\(v2Root)/Audio/E01_v2_lipsync_30fps.csv")
        let director = E01TikTokDirector(timeline: timeline, lipSync: lipSync)

        guard let dev = MTLCreateSystemDefaultDevice(), let queue = dev.makeCommandQueue() else {
            fputs("ERROR: Metal unavailable\n", stderr); exit(3)
        }

        let bank = V2TextureAndFXBank(visualDir: visualDir)
        let scene = SCNScene()
        let world = BlockWorldV2(bank: bank)
        world.bind(scene: scene, bank: bank)
        let sari = BlockCharacterRig(isSari: true, bank: bank)
        let bima = BlockCharacterRig(isSari: false, bank: bank)
        scene.rootNode.addChildNode(sari.rootNode)
        scene.rootNode.addChildNode(bima.rootNode)

        let camNode = SCNNode()
        camNode.camera = SCNCamera()
        scene.rootNode.addChildNode(camNode)

        let renderer = SCNRenderer(device: dev, options: nil)
        renderer.scene = scene
        renderer.pointOfView = camNode
        renderer.autoenablesDefaultLighting = false
        renderer.isJitteringEnabled = false

        // Static ONE-TIME GPU targets + CPU pixel buffer (ZERO per-frame reallocation!)
        let cDesc = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: W, height: H, mipmapped: false)
        cDesc.usage = [.renderTarget, .shaderRead]; cDesc.storageMode = .shared
        let colorTex = dev.makeTexture(descriptor: cDesc)!
        let dDesc = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .depth32Float, width: W, height: H, mipmapped: false)
        dDesc.usage = [.renderTarget]; dDesc.storageMode = .private
        let depthTex = dev.makeTexture(descriptor: dDesc)!

        var bgra = [UInt8](repeating: 0, count: W * H * 4)
        let region = MTLRegionMake2D(0, 0, W, H)
        let viewport = CGRect(x: 0, y: 0, width: W, height: H)

        func renderFrame(frameIdx: Int) {
            autoreleasepool {
                let t = Double(frameIdx) / Double(timeline.fps)
                var ov = OverlayState()
                SCNTransaction.begin()
                SCNTransaction.animationDuration = 0.0
                SCNTransaction.disableActions = true
                director.update(time: t, frame: frameIdx, world: world, sari: sari, bima: bima, camera: camNode, bank: bank, overlay: &ov)
                SCNTransaction.commit()
                SCNTransaction.flush()

                renderer.update(atTime: t)

                let rpd = MTLRenderPassDescriptor()
                rpd.colorAttachments[0].texture = colorTex
                rpd.colorAttachments[0].loadAction = .clear
                rpd.colorAttachments[0].storeAction = .store
                rpd.colorAttachments[0].clearColor = MTLClearColor(red: 0.72, green: 0.88, blue: 0.96, alpha: 1.0)
                rpd.depthAttachment.texture = depthTex
                rpd.depthAttachment.loadAction = .clear
                rpd.depthAttachment.storeAction = .dontCare
                rpd.depthAttachment.clearDepth = 1.0

                guard let cb = queue.makeCommandBuffer() else { return }
                renderer.render(withViewport: viewport, commandBuffer: cb, passDescriptor: rpd)
                cb.commit()
                cb.waitUntilCompleted()

                bgra.withUnsafeMutableBytes { ptr in
                    if let base = ptr.baseAddress {
                        colorTex.getBytes(base, bytesPerRow: W * 4, from: region, mipmapLevel: 0)
                    }
                }
                bank.compositeOverlay(into: &bgra, width: W, height: H, state: ov)
            }
        }

        let t0 = CFAbsoluteTimeGetCurrent()

        if mode == "keyframes" {
            let m = timeline.markers
            let shots: [(String, Double)] = [
                ("01_Hook", 1.2),
                ("02_TeaseWatch", m.tease_start + 1.0),
                ("03_BimaSmug", m.tease_bima + 0.55),
                ("04_StakesBus", m.stakes_start + 1.2),
                ("05_CopperPlate", m.click1 + 0.02),
                ("06_WaterGush", m.water_start + 0.65),
                ("07_MontageBench", m.montage_start + 1.8),
                ("08_TwistMbak", m.mbak_start + 0.9),
                ("09_HopePen", m.hope_start + 0.8),
                ("10_BreakupShock", m.breakup_start + 0.45),
                ("11_PenDrop", m.pen_drop + 0.16),
                ("12_OutroCard", m.outro_start + 0.9),
            ]
            try? FileManager.default.createDirectory(atPath: outDir, withIntermediateDirectories: true)
            for (name, kt) in shots {
                let f = max(0, min(timeline.total_frames - 1, Int((kt * Double(timeline.fps)).rounded())))
                renderFrame(frameIdx: f)
                let p = "\(outDir)/KF_\(name).png"
                _ = bgra.withUnsafeBufferPointer { saveBGRAPNG($0.baseAddress!, width: W, height: H, path: p) }
                fputs(String(format: "KF %@ t=%.2fs rss=%.1f MiB\n", name, kt, MemoryTelemetryV2.currentRSSMiB()), stderr)
            }
            fputs(String(format: "KF_DONE count=%d elapsed=%.2fs peak=%.1f MiB\n", shots.count, CFAbsoluteTimeGetCurrent() - t0, MemoryTelemetryV2.peakRSSMiB()), stderr)
            return
        }

        // Stream 30fps raw BGRA directly to stdout!
        var warmupRSS = -1.0
        var lastRSS = -1.0
        for f in 0..<timeline.total_frames {
            renderFrame(frameIdx: f)
            let wrote = bgra.withUnsafeBytes { fwrite($0.baseAddress!, 1, $0.count, stdout) }
            if wrote != bgra.count { fputs("ERROR: broken pipe\n", stderr); exit(6) }
            if f == 0 || f == 60 || f % 150 == 0 || f == timeline.total_frames - 1 {
                let r = MemoryTelemetryV2.currentRSSMiB()
                if f == 60 { warmupRSS = r }
                lastRSS = r
                fputs(String(format: "TEL frame=%d/%d rss=%.2f peak=%.2f\n", f, timeline.total_frames, r, MemoryTelemetryV2.peakRSSMiB()), stderr)
                fflush(stderr)
            }
        }
        fflush(stdout)
        let dt = CFAbsoluteTimeGetCurrent() - t0
        fputs(String(format: "STREAM_DONE frames=%d elapsed=%.2fs fps=%.1f warmup=%.2f end=%.2f drift=%+.2f peak=%.2f\n",
                     timeline.total_frames, dt, Double(timeline.total_frames) / max(0.01, dt),
                     warmupRSS, lastRSS, lastRSS - warmupRSS, MemoryTelemetryV2.peakRSSMiB()), stderr)
    }
}
