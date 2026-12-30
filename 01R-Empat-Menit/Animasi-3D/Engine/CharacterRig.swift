import Foundation
import SceneKit
import CoreGraphics
import AppKit
import Darwin

// MARK: - Character Identity

enum CharacterIdentity: Hashable {
    case sari
    case bima
}

// MARK: - Quaternion & Vector Helpers (File-Private)

@inline(__always)
private func quatAxisAngle(_ ax: Double, _ ay: Double, _ az: Double, _ rad: Double) -> SCNQuaternion {
    let half = rad * 0.5
    let s = sin(half)
    let c = cos(half)
    return SCNQuaternion(CGFloat(ax * s), CGFloat(ay * s), CGFloat(az * s), CGFloat(c))
}

@inline(__always)
private func quatMul(_ a: SCNQuaternion, _ b: SCNQuaternion) -> SCNQuaternion {
    let aw = Double(a.w), ax = Double(a.x), ay = Double(a.y), az = Double(a.z)
    let bw = Double(b.w), bx = Double(b.x), by = Double(b.y), bz = Double(b.z)
    return SCNQuaternion(
        CGFloat(aw * bx + ax * bw + ay * bz - az * by),
        CGFloat(aw * by - ax * bz + ay * bw + az * bx),
        CGFloat(aw * bz + ax * by - ay * bx + az * bw),
        CGFloat(aw * bw - ax * bx - ay * by - az * bz)
    )
}

@inline(__always)
private func quatYXZ(yaw: Double, pitch: Double, roll: Double) -> SCNQuaternion {
    let qy = quatAxisAngle(0, 1, 0, yaw)
    let qx = quatAxisAngle(1, 0, 0, pitch)
    let qz = quatAxisAngle(0, 0, 1, roll)
    return quatMul(quatMul(qy, qx), qz)
}

@inline(__always)
private func quatYZX(yaw: Double, roll: Double, pitch: Double) -> SCNQuaternion {
    let qy = quatAxisAngle(0, 1, 0, yaw)
    let qz = quatAxisAngle(0, 0, 1, roll)
    let qx = quatAxisAngle(1, 0, 0, pitch)
    return quatMul(quatMul(qy, qz), qx)
}

private struct Vec3D {
    var x: Double
    var y: Double
    var z: Double

    static let zero = Vec3D(x: 0, y: 0, z: 0)

    @inline(__always)
    static func + (a: Vec3D, b: Vec3D) -> Vec3D { Vec3D(x: a.x + b.x, y: a.y + b.y, z: a.z + b.z) }
    @inline(__always)
    static func - (a: Vec3D, b: Vec3D) -> Vec3D { Vec3D(x: a.x - b.x, y: a.y - b.y, z: a.z - b.z) }
    @inline(__always)
    static func * (a: Vec3D, s: Double) -> Vec3D { Vec3D(x: a.x * s, y: a.y * s, z: a.z * s) }
    @inline(__always)
    func dot(_ b: Vec3D) -> Double { x * b.x + y * b.y + z * b.z }
    @inline(__always)
    func cross(_ b: Vec3D) -> Vec3D {
        Vec3D(
            x: y * b.z - z * b.y,
            y: z * b.x - x * b.z,
            z: x * b.y - y * b.x
        )
    }
    @inline(__always)
    var length: Double { sqrt(x * x + y * y + z * z) }
    @inline(__always)
    func normalized() -> Vec3D {
        let len = length
        if len < 1e-9 { return Vec3D(x: 0, y: 0, z: 1) }
        return Vec3D(x: x / len, y: y / len, z: z / len)
    }
    @inline(__always)
    var scn: SCNVector3 { SCNVector3(CGFloat(x), CGFloat(y), CGFloat(z)) }
}

@inline(__always)
private func slerpUnit(_ a: Vec3D, _ b: Vec3D, _ t: Double) -> Vec3D {
    let d = clamp(a.dot(b), -1.0, 1.0)
    let omega = acos(d)
    if omega < 1e-5 {
        return (a * (1.0 - t) + b * t).normalized()
    }
    let sinO = sin(omega)
    let s0 = sin((1.0 - t) * omega) / sinO
    let s1 = sin(t * omega) / sinO
    return (a * s0 + b * s1).normalized()
}

// MARK: - Static Cached FaceMeshTemplate (Parse OBJ ONCE, Zero Repeated I/O)

private final class FaceMeshTemplate {
    struct ParsedOBJ {
        let vertices: [Vec3D]
        let uvs: [CGPoint]
        let triangles: [(Int, Int, Int)]
        let boundaryLoop: [Int]
    }

    private static var cachedPath: String? = nil
    private static var cachedOBJ: ParsedOBJ? = nil
    private static var cachedHeadGeometries: [CharacterIdentity: SCNGeometry] = [:]

    // MediaPipe canonical face eye aperture contours (0-based indices)
    private static let rightEyeLoopSet: Set<Int> = [
        33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246
    ]
    private static let leftEyeLoopSet: Set<Int> = [
        263, 249, 390, 373, 374, 380, 381, 382, 362, 398, 384, 385, 386, 387, 388, 466
    ]
    private static let innerMouthVerts: Set<Int> = [
        78, 191, 80, 81, 82, 13, 312, 311, 310, 415, 308, 324, 318, 402, 317, 14, 87, 178, 88, 95
    ]

    static func headGeometry(identity: CharacterIdentity, objPath: String) -> SCNGeometry {
        if let existing = cachedHeadGeometries[identity] {
            return existing
        }
        let parsed = loadOBJOnce(path: objPath)
        let geom: SCNGeometry
        if let parsed = parsed {
            geom = buildWatertightStylizedHead(parsed: parsed, identity: identity)
        } else {
            let fallback = SCNSphere(radius: 8.4)
            fallback.segmentCount = 32
            geom = fallback
        }
        cachedHeadGeometries[identity] = geom
        return geom
    }

    private static func loadOBJOnce(path: String) -> ParsedOBJ? {
        if let existing = cachedOBJ, cachedPath == path {
            return existing
        }
        guard let raw = try? String(contentsOfFile: path, encoding: .utf8) else {
            return nil
        }

        var rawVerts: [Vec3D] = []
        rawVerts.reserveCapacity(512)
        var rawUVs: [CGPoint] = []
        rawUVs.reserveCapacity(512)
        var rawTris: [(Int, Int, Int)] = []
        rawTris.reserveCapacity(960)
        var vToUV: [Int: Int] = [:]
        vToUV.reserveCapacity(512)

        for lineSub in raw.split(separator: "\n", omittingEmptySubsequences: true) {
            let line = lineSub.trimmingCharacters(in: .whitespaces)
            if line.isEmpty || line.hasPrefix("#") { continue }
            let parts = line.split(whereSeparator: { $0 == " " || $0 == "\t" })
            guard let head = parts.first else { continue }
            if head == "v", parts.count >= 4 {
                if let x = Double(parts[1]), let y = Double(parts[2]), let z = Double(parts[3]) {
                    rawVerts.append(Vec3D(x: x, y: y, z: z))
                }
            } else if head == "vt", parts.count >= 3 {
                if let u = Double(parts[1]), let v = Double(parts[2]) {
                    rawUVs.append(CGPoint(x: CGFloat(u), y: CGFloat(1.0 - v)))
                }
            } else if head == "f", parts.count >= 4 {
                var faceV: [Int] = []
                faceV.reserveCapacity(parts.count - 1)
                for idx in 1..<parts.count {
                    let comps = parts[idx].split(separator: "/", omittingEmptySubsequences: false)
                    guard let vRaw = Int(comps[0]) else { continue }
                    let vIdx = vRaw > 0 ? (vRaw - 1) : (rawVerts.count + vRaw)
                    if vIdx < 0 || vIdx >= rawVerts.count { continue }
                    if comps.count >= 2, !comps[1].isEmpty, let vtRaw = Int(comps[1]) {
                        let vtIdx = vtRaw > 0 ? (vtRaw - 1) : (rawUVs.count + vtRaw)
                        if vtIdx >= 0 && vtIdx < rawUVs.count {
                            vToUV[vIdx] = vtIdx
                        }
                    }
                    faceV.append(vIdx)
                }
                if faceV.count >= 3 {
                    for k in 1..<(faceV.count - 1) {
                        rawTris.append((faceV[0], faceV[k], faceV[k + 1]))
                    }
                }
            }
        }

        guard !rawVerts.isEmpty, !rawTris.isEmpty else { return nil }

        // Verify winding so front faces point outward toward +Z
        var nzSum = 0.0
        for (i0, i1, i2) in rawTris {
            let e1 = rawVerts[i1] - rawVerts[i0]
            let e2 = rawVerts[i2] - rawVerts[i0]
            nzSum += e1.cross(e2).z
        }
        var tris = rawTris
        if nzSum < 0.0 {
            tris = rawTris.map { ($0.0, $0.2, $0.1) }
        }

        // Align 1-to-1 UVs with vertex indices
        var alignedUVs: [CGPoint] = Array(repeating: CGPoint(x: 0.5, y: 0.5), count: rawVerts.count)
        for vIdx in 0..<rawVerts.count {
            if let vtIdx = vToUV[vIdx], vtIdx < rawUVs.count {
                alignedUVs[vIdx] = rawUVs[vtIdx]
            } else {
                let v = rawVerts[vIdx]
                alignedUVs[vIdx] = CGPoint(x: CGFloat((v.x / 16.0) + 0.5), y: CGFloat(0.5 - (v.y / 18.0)))
            }
        }

        // Extract single ordered closed perimeter boundary loop (reverse of original boundary edges)
        struct EdgeKey: Hashable {
            let a: Int
            let b: Int
            init(_ u: Int, _ v: Int) {
                if u < v { a = u; b = v } else { a = v; b = u }
            }
        }
        var edgeCount: [EdgeKey: Int] = [:]
        var edgeDirected: [EdgeKey: (Int, Int)] = [:]
        edgeCount.reserveCapacity(tris.count * 2)
        edgeDirected.reserveCapacity(tris.count * 2)

        for (i0, i1, i2) in tris {
            let pairs = [(i0, i1), (i1, i2), (i2, i0)]
            for (u, v) in pairs {
                let k = EdgeKey(u, v)
                edgeCount[k, default: 0] += 1
                edgeDirected[k] = (u, v)
            }
        }

        var nextMap: [Int: Int] = [:]
        for (k, c) in edgeCount where c == 1 {
            if let (u, v) = edgeDirected[k] {
                nextMap[v] = u
            }
        }

        var boundaryLoop: [Int] = []
        if let start = nextMap.keys.min() {
            boundaryLoop.append(start)
            var cur = nextMap[start]
            var guardSteps = 0
            while let c = cur, c != start, guardSteps < 200 {
                boundaryLoop.append(c)
                cur = nextMap[c]
                guardSteps += 1
            }
        }

        let parsed = ParsedOBJ(vertices: rawVerts, uvs: alignedUVs, triangles: tris, boundaryLoop: boundaryLoop)
        cachedPath = path
        cachedOBJ = parsed
        return parsed
    }

    private static func buildWatertightStylizedHead(parsed: ParsedOBJ, identity: CharacterIdentity) -> SCNGeometry {
        let isSari = (identity == .sari)
        let origCount = parsed.vertices.count

        // 1. Subtle Pixar-film facial proportion sculpt (baked ONCE per identity)
        var verts: [Vec3D] = []
        verts.reserveCapacity(origCount + parsed.boundaryLoop.count * 8 + 4)

        for i in 0..<origCount {
            var p = parsed.vertices[i]

            // Smooth Pixar eye aperture opening (wider/rounder charming almond eyes)
            let ax = abs(p.x)
            if ax > 1.35 && ax < 5.35 && p.y > 0.7 && p.y < 5.0 && p.z > 1.6 {
                let eyeCenterX = 3.16
                let eyeCenterY = 2.66
                let dx = ax - eyeCenterX
                let dy = p.y - eyeCenterY
                // Horizontal bell keeps inner/outer eye corners crisp while opening mid-lids
                let horizBell = exp(-(dx * dx) / 1.85)
                let radialFalloff = exp(-(dx * dx * 0.28 + dy * dy * 0.45))

                if dy >= 0.0 {
                    // Lift upper eyelid & lower orbital margin smoothly
                    let liftAmt = (isSari ? 0.62 : 0.48) * horizBell * exp(-(dy * dy) / 2.2)
                    p.y += liftAmt
                    p.z += (isSari ? 0.24 : 0.20) * radialFalloff
                } else {
                    // Softly lower lower eyelid to reveal glossy warm brown iris
                    let dropAmt = (isSari ? 0.34 : 0.26) * horizBell * exp(-(dy * dy) / 1.8)
                    p.y -= dropAmt
                    p.z += (isSari ? 0.16 : 0.14) * radialFalloff
                }
            }

            // Gentle mouth crease recess so sculpted 3D lips sit seamlessly without z-fighting
            if innerMouthVerts.contains(i) {
                p.z -= 0.32
            }

            // Identity-specific stylized facial charm (matching Loket-3D.png & Sebangku-3D.png)
            if isSari {
                // Soft fuller cheek apples
                let cheekDx = abs(p.x) - 3.9
                let cheekDy = p.y + 0.6
                let cheekBell = exp(-(cheekDx * cheekDx * 0.24 + cheekDy * cheekDy * 0.16))
                if p.z > 1.2 {
                    p.z += 0.32 * cheekBell
                    p.x += (p.x >= 0 ? 1.0 : -1.0) * 0.18 * cheekBell
                }
                // Delicate youthful tapered jawline & softer chin
                if p.y < -3.2 {
                    let jawT = clamp01((-p.y - 3.2) / 6.2)
                    p.x *= (1.0 - 0.065 * jawT)
                    p.y += 0.62 * jawT * jawT
                }
                // Cute soft rounded nose tip & gentle bridge
                if abs(p.x) < 1.6 && p.y > -2.4 && p.y < 2.2 && p.z > 4.6 {
                    let noseBell = exp(-(p.x * p.x * 0.7 + (p.y + 0.5) * (p.y + 0.5) * 0.55))
                    p.y += 0.22 * noseBell
                    p.z -= 0.16 * noseBell
                }
            } else {
                // Bima: slightly stronger masculine jaw, brow ridge, and nose bridge
                if p.y < -3.0 && abs(p.x) > 2.2 {
                    let jawT = smoothstep(-3.0, -7.2, p.y)
                    p.x += (p.x >= 0 ? 1.0 : -1.0) * 0.30 * jawT
                }
                if p.y > 3.6 && p.y < 6.0 && abs(p.x) < 5.4 && p.z > 2.6 {
                    let browBell = exp(-((p.y - 4.7) * (p.y - 4.7)) * 0.75) * smoothstep(5.4, 2.0, abs(p.x))
                    p.z += 0.24 * browBell
                }
                if abs(p.x) < 1.3 && p.y > -1.4 && p.y < 2.6 && p.z > 4.8 {
                    let bridgeBell = exp(-(p.x * p.x * 0.9 + (p.y - 0.4) * (p.y - 0.4) * 0.35))
                    p.z += 0.18 * bridgeBell
                }
                if p.y < -7.0 {
                    let chinT = smoothstep(-7.0, -9.4, p.y)
                    p.y += 0.30 * chinT
                }
            }

            verts.append(p)
        }

        var uvs = parsed.uvs
        uvs.reserveCapacity(origCount + parsed.boundaryLoop.count * 8 + 4)

        // 2. Loft 7 smooth cranium & under-jaw rings directly from the 36 shared boundary vertices
        let loop = parsed.boundaryLoop
        let center = Vec3D(x: 0.0, y: 0.75, z: -2.1)
        let poleDir = Vec3D(x: 0.0, y: 0.05, z: -1.0).normalized()

        func skullRadius(_ d: Vec3D) -> Double {
            let rx = isSari ? 8.05 : 8.28
            let ryUp = isSari ? 10.15 : 10.35
            let ryDown = isSari ? 7.05 : 7.35
            let ry = d.y >= 0.0 ? ryUp : ryDown
            let rz = d.z < 0.0 ? (isSari ? 9.35 : 9.65) : 8.8
            let invSq = (d.x / rx) * (d.x / rx) + (d.y / ry) * (d.y / ry) + (d.z / rz) * (d.z / rz)
            return 1.0 / sqrt(max(1e-6, invSq))
        }

        let ringTs: [Double] = [0.14, 0.28, 0.43, 0.58, 0.72, 0.85, 0.94]
        var rings: [[Int]] = []
        if loop.count >= 8 {
            rings.append(loop)
            for t in ringTs {
                let stUp = smoothstep(0.0, 0.52, t)
                let stDown = smoothstep(0.0, 0.34, t)
                var ring: [Int] = []
                ring.reserveCapacity(loop.count)
                for bi in loop {
                    let bv = verts[bi]
                    let rel = bv - center
                    let r0 = rel.length
                    let d0 = rel.normalized()
                    let dt = slerpUnit(d0, poleDir, t)
                    let blend = d0.y < -0.25 ? stDown : stUp
                    let rt = lerp(r0, skullRadius(dt), blend)
                    var pos = center + dt * rt
                    // Prevent under-chin loft from ever dipping lower than chin tip
                    let chinMinY = isSari ? -8.65 : -8.95
                    if pos.y < chinMinY {
                        pos.y = lerp(pos.y, chinMinY + 0.35, 0.75)
                    }
                    ring.append(verts.count)
                    verts.append(pos)
                    uvs.append(CGPoint(x: 0.5, y: 0.5))
                }
                rings.append(ring)
            }
        }

        let poleIdx = verts.count
        let polePos = center + poleDir * skullRadius(poleDir)
        verts.append(polePos)
        uvs.append(CGPoint(x: 0.5, y: 0.5))

        // 3. Collect face triangles (excluding the 28 flat eye-aperture triangles so eyeballs sit inside real sockets!)
        var finalTris: [(Int, Int, Int)] = []
        finalTris.reserveCapacity(parsed.triangles.count + loop.count * (ringTs.count * 2 + 1))

        for (i0, i1, i2) in parsed.triangles {
            let inRightEye = rightEyeLoopSet.contains(i0) && rightEyeLoopSet.contains(i1) && rightEyeLoopSet.contains(i2)
            let inLeftEye = leftEyeLoopSet.contains(i0) && leftEyeLoopSet.contains(i1) && leftEyeLoopSet.contains(i2)
            if inRightEye || inLeftEye { continue }
            finalTris.append((i0, i1, i2))
        }

        // Add watertight cranium loft quads & occiput cap fan with verified outward winding
        if rings.count >= 2 {
            for r in 0..<(rings.count - 1) {
                let r0 = rings[r]
                let r1 = rings[r + 1]
                let n = r0.count
                for i in 0..<n {
                    let a0 = r0[i]
                    let b0 = r0[(i + 1) % n]
                    let a1 = r1[i]
                    let b1 = r1[(i + 1) % n]
                    appendOutwardTri(&finalTris, a0, b0, b1, verts: verts, center: center)
                    appendOutwardTri(&finalTris, a0, b1, a1, verts: verts, center: center)
                }
            }
            if let lastR = rings.last {
                let n = lastR.count
                for i in 0..<n {
                    appendOutwardTri(&finalTris, lastR[i], lastR[(i + 1) % n], poleIdx, verts: verts, center: center)
                }
            }
        }

        // 4. Compute smooth area-weighted vertex normals across the entire stitched head mesh
        var accumNormals = Array(repeating: Vec3D.zero, count: verts.count)
        for (i0, i1, i2) in finalTris {
            let e1 = verts[i1] - verts[i0]
            let e2 = verts[i2] - verts[i0]
            let areaNormal = e1.cross(e2) // magnitude = 2 * triangle area
            accumNormals[i0] = accumNormals[i0] + areaNormal
            accumNormals[i1] = accumNormals[i1] + areaNormal
            accumNormals[i2] = accumNormals[i2] + areaNormal
        }

        var scnVerts: [SCNVector3] = []
        var scnNorms: [SCNVector3] = []
        scnVerts.reserveCapacity(verts.count)
        scnNorms.reserveCapacity(verts.count)
        for i in 0..<verts.count {
            scnVerts.append(verts[i].scn)
            scnNorms.append(accumNormals[i].normalized().scn)
        }

        // 5. Soft Pixar subsurface-warmth vertex colors (multiplied cleanly with skin material)
        var colorFloats: [Float] = []
        colorFloats.reserveCapacity(verts.count * 3)
        for i in 0..<verts.count {
            var r = 1.0
            var g = 1.0
            var b = 1.0
            if i < origCount {
                let p = verts[i]
                let ax = abs(p.x)

                // Soft rosy cheek blush
                let cdx = ax - 3.85
                let cdy = p.y + 0.45
                let cheekW = exp(-(cdx * cdx * 0.25 + cdy * cdy * 0.22)) * smoothstep(1.2, 3.6, p.z)
                let blushStrength = isSari ? 0.16 : 0.09
                r = lerp(r, 1.00, cheekW * blushStrength)
                g = lerp(g, 0.78, cheekW * blushStrength)
                b = lerp(b, 0.72, cheekW * blushStrength)

                // Warm sun-kissed peach nose tip & bridge
                let noseW = exp(-(p.x * p.x * 0.65 + (p.y + 0.5) * (p.y + 0.5) * 0.45)) * smoothstep(4.5, 6.8, p.z)
                let noseStrength = isSari ? 0.11 : 0.09
                g = lerp(g, 0.85, noseW * noseStrength)
                b = lerp(b, 0.78, noseW * noseStrength)

                // Delicate soft warm occlusion right around eye socket rim
                let edx = ax - 3.16
                let edy = p.y - 2.74
                let eyeRimW = exp(-(edx * edx * 0.42 + edy * edy * 0.65)) * smoothstep(2.2, 3.6, p.z)
                r = lerp(r, 0.90, eyeRimW * 0.35)
                g = lerp(g, 0.80, eyeRimW * 0.35)
                b = lerp(b, 0.75, eyeRimW * 0.35)

                // Soft natural warm lip shading
                let mdx = ax / 2.25
                let mdy = (p.y + 4.30) / 1.05
                let lipW = exp(-(mdx * mdx * 1.4 + mdy * mdy * 1.8)) * smoothstep(3.8, 5.2, p.z)
                let lipStrength = isSari ? 0.28 : 0.18
                r = lerp(r, 0.92, lipW * lipStrength)
                g = lerp(g, 0.64, lipW * lipStrength)
                b = lerp(b, 0.60, lipW * lipStrength)

                // Soft under-chin ambient shade
                let chinW = smoothstep(-6.2, -9.0, p.y) * smoothstep(4.6, 1.0, p.z)
                r = lerp(r, 0.90, chinW * 0.25)
                g = lerp(g, 0.85, chinW * 0.25)
                b = lerp(b, 0.82, chinW * 0.25)
            }
            colorFloats.append(Float(clamp01(r)))
            colorFloats.append(Float(clamp01(g)))
            colorFloats.append(Float(clamp01(b)))
        }

        // 6. Build SceneKit geometry sources & triangle element
        var indices: [UInt32] = []
        indices.reserveCapacity(finalTris.count * 3)
        for (i0, i1, i2) in finalTris {
            indices.append(UInt32(i0))
            indices.append(UInt32(i1))
            indices.append(UInt32(i2))
        }

        let vertSource = SCNGeometrySource(vertices: scnVerts)
        let normSource = SCNGeometrySource(normals: scnNorms)
        let uvSource = SCNGeometrySource(textureCoordinates: uvs)
        let colorData = colorFloats.withUnsafeBufferPointer { Data(buffer: $0) }
        let colorSource = SCNGeometrySource(
            data: colorData,
            semantic: .color,
            vectorCount: verts.count,
            usesFloatComponents: true,
            componentsPerVector: 3,
            bytesPerComponent: MemoryLayout<Float>.size,
            dataOffset: 0,
            dataStride: MemoryLayout<Float>.size * 3
        )
        let idxData = indices.withUnsafeBufferPointer { Data(buffer: $0) }
        let elem = SCNGeometryElement(
            data: idxData,
            primitiveType: .triangles,
            primitiveCount: finalTris.count,
            bytesPerIndex: MemoryLayout<UInt32>.size
        )

        return SCNGeometry(sources: [vertSource, normSource, uvSource, colorSource], elements: [elem])
    }

    private static func appendOutwardTri(
        _ out: inout [(Int, Int, Int)],
        _ a: Int,
        _ b: Int,
        _ c: Int,
        verts: [Vec3D],
        center: Vec3D
    ) {
        let p0 = verts[a], p1 = verts[b], p2 = verts[c]
        let n = (p1 - p0).cross(p2 - p0)
        let triCenter = (p0 + p1 + p2) * (1.0 / 3.0) - center
        if n.dot(triCenter) >= 0.0 {
            out.append((a, b, c))
        } else {
            out.append((a, c, b))
        }
    }
}

// MARK: - Procedural Sculpted Geometry Builders (Called ONCE at Init)

/// Spherical-cap eyelid shell concentric with eyeball (azimuth in [-azMax, +azMax], elevation in [elMin, elMax]).
private func buildSphericalShellGeometry(
    radius: Double,
    azMinDeg: Double,
    azMaxDeg: Double,
    elMinDeg: Double,
    elMaxDeg: Double,
    segsAz: Int = 18,
    segsEl: Int = 8
) -> SCNGeometry {
    var verts: [SCNVector3] = []
    var norms: [SCNVector3] = []
    var uvs: [CGPoint] = []
    let cols = segsAz + 1
    let rows = segsEl + 1
    verts.reserveCapacity(cols * rows)
    norms.reserveCapacity(cols * rows)
    uvs.reserveCapacity(cols * rows)

    for r in 0..<rows {
        let v = Double(r) / Double(segsEl)
        let el = lerp(elMinDeg, elMaxDeg, v) * Double.pi / 180.0
        let cosEl = cos(el)
        let sinEl = sin(el)
        for c in 0..<cols {
            let u = Double(c) / Double(segsAz)
            let az = lerp(azMinDeg, azMaxDeg, u) * Double.pi / 180.0
            let nx = sin(az) * cosEl
            let ny = sinEl
            let nz = cos(az) * cosEl
            verts.append(v3(nx * radius, ny * radius, nz * radius))
            norms.append(v3(nx, ny, nz))
            uvs.append(CGPoint(x: CGFloat(u), y: CGFloat(v)))
        }
    }

    var indices: [UInt32] = []
    indices.reserveCapacity(segsAz * segsEl * 6)
    for r in 0..<segsEl {
        for c in 0..<segsAz {
            let i00 = UInt32(r * cols + c)
            let i10 = UInt32(r * cols + c + 1)
            let i01 = UInt32((r + 1) * cols + c)
            let i11 = UInt32((r + 1) * cols + c + 1)
            indices.append(i00)
            indices.append(i10)
            indices.append(i11)
            indices.append(i00)
            indices.append(i11)
            indices.append(i01)
        }
    }

    let idxData = indices.withUnsafeBufferPointer { Data(buffer: $0) }
    let elem = SCNGeometryElement(
        data: idxData,
        primitiveType: .triangles,
        primitiveCount: indices.count / 3,
        bytesPerIndex: MemoryLayout<UInt32>.size
    )
    return SCNGeometry(
        sources: [
            SCNGeometrySource(vertices: verts),
            SCNGeometrySource(normals: norms),
            SCNGeometrySource(textureCoordinates: uvs)
        ],
        elements: [elem]
    )
}

/// Sculpted smooth lofted torso shirt geometry with natural waist, chest, shoulder slope, and clean UVs.
private func buildSculptedTorsoGeometry(
    rings: [(y: Double, rx: Double, rzFront: Double, rzBack: Double, zShift: Double)],
    radialSegments: Int = 28
) -> SCNGeometry {
    let cols = radialSegments + 1
    let rows = rings.count
    var verts: [Vec3D] = []
    var uvs: [CGPoint] = []
    verts.reserveCapacity(cols * rows)
    uvs.reserveCapacity(cols * rows)

    let yMin = rings.first?.y ?? 0.0
    let yMax = rings.last?.y ?? 1.0
    let ySpan = max(0.001, yMax - yMin)

    for ring in rings {
        let vCoord = (ring.y - yMin) / ySpan
        for c in 0..<cols {
            let uCoord = Double(c) / Double(radialSegments)
            let theta = uCoord * 2.0 * Double.pi
            let sx = sin(theta)
            let cz = cos(theta)
            let rz = cz >= 0.0 ? ring.rzFront : ring.rzBack
            // Subtle natural square-oval fullness so shoulders/chest look organic
            let x = sx * ring.rx
            let z = cz * rz + ring.zShift
            verts.append(Vec3D(x: x, y: ring.y, z: z))
            uvs.append(CGPoint(x: CGFloat(uCoord * 2.0), y: CGFloat(vCoord * 2.0)))
        }
    }

    var tris: [(Int, Int, Int)] = []
    tris.reserveCapacity(radialSegments * (rows - 1) * 2 + radialSegments * 2)
    for r in 0..<(rows - 1) {
        for c in 0..<radialSegments {
            let i00 = r * cols + c
            let i10 = r * cols + c + 1
            let i01 = (r + 1) * cols + c
            let i11 = (r + 1) * cols + c + 1
            tris.append((i00, i10, i11))
            tris.append((i00, i11, i01))
        }
    }

    // Close bottom and top caps cleanly
    let bottomCenterIdx = verts.count
    verts.append(Vec3D(x: 0, y: rings[0].y, z: rings[0].zShift))
    uvs.append(CGPoint(x: 0.5, y: 0.0))
    for c in 0..<radialSegments {
        tris.append((bottomCenterIdx, c + 1, c))
    }

    let topCenterIdx = verts.count
    let topRow = (rows - 1) * cols
    verts.append(Vec3D(x: 0, y: rings[rows - 1].y, z: rings[rows - 1].zShift))
    uvs.append(CGPoint(x: 0.5, y: 1.0))
    for c in 0..<radialSegments {
        tris.append((topCenterIdx, topRow + c, topRow + c + 1))
    }

    var accumN = Array(repeating: Vec3D.zero, count: verts.count)
    for (i0, i1, i2) in tris {
        let n = (verts[i1] - verts[i0]).cross(verts[i2] - verts[i0])
        accumN[i0] = accumN[i0] + n
        accumN[i1] = accumN[i1] + n
        accumN[i2] = accumN[i2] + n
    }

    // Seam normal stitch between c = 0 and c = radialSegments
    for r in 0..<rows {
        let a = r * cols
        let b = r * cols + radialSegments
        let avg = (accumN[a] + accumN[b]).normalized()
        accumN[a] = avg
        accumN[b] = avg
    }

    let scnV = verts.map { $0.scn }
    let scnN = accumN.map { $0.normalized().scn }
    var indices: [UInt32] = []
    indices.reserveCapacity(tris.count * 3)
    for (i0, i1, i2) in tris {
        indices.append(UInt32(i0))
        indices.append(UInt32(i1))
        indices.append(UInt32(i2))
    }
    let idxData = indices.withUnsafeBufferPointer { Data(buffer: $0) }
    let elem = SCNGeometryElement(
        data: idxData,
        primitiveType: .triangles,
        primitiveCount: tris.count,
        bytesPerIndex: MemoryLayout<UInt32>.size
    )
    return SCNGeometry(
        sources: [
            SCNGeometrySource(vertices: scnV),
            SCNGeometrySource(normals: scnN),
            SCNGeometrySource(textureCoordinates: uvs)
        ],
        elements: [elem]
    )
}

/// Smooth tapered 3D tube along a polyline for stylized hair locks, ponytail strands, and wispy bangs.
private func buildTaperedLockGeometry(
    points: [Vec3D],
    radii: [Double],
    flattenZ: Double = 0.65,
    radialSegments: Int = 8
) -> SCNGeometry {
    guard points.count >= 2, points.count == radii.count else {
        return SCNSphere(radius: 0.01)
    }

    let cols = radialSegments + 1
    let rows = points.count
    var verts: [Vec3D] = []
    var uvs: [CGPoint] = []
    verts.reserveCapacity(cols * rows + 2)
    uvs.reserveCapacity(cols * rows + 2)

    var prevRight = Vec3D(x: 1, y: 0, z: 0)
    for r in 0..<rows {
        let tangent: Vec3D
        if r == 0 {
            tangent = (points[1] - points[0]).normalized()
        } else if r == rows - 1 {
            tangent = (points[r] - points[r - 1]).normalized()
        } else {
            tangent = (points[r + 1] - points[r - 1]).normalized()
        }

        // Parallel transport frame to prevent twisting along curves
        var right = prevRight - tangent * prevRight.dot(tangent)
        if right.length < 1e-4 {
            let fallback = abs(tangent.y) < 0.9 ? Vec3D(x: 0, y: 1, z: 0) : Vec3D(x: 1, y: 0, z: 0)
            right = tangent.cross(fallback)
        }
        right = right.normalized()
        let up = right.cross(tangent).normalized()
        prevRight = right

        let rad = max(0.0006, radii[r])
        let vCoord = Double(r) / Double(rows - 1)
        for c in 0..<cols {
            let uCoord = Double(c) / Double(radialSegments)
            let ang = uCoord * 2.0 * Double.pi
            let offset = right * (cos(ang) * rad) + up * (sin(ang) * rad * flattenZ)
            verts.append(points[r] + offset)
            uvs.append(CGPoint(x: CGFloat(uCoord), y: CGFloat(vCoord)))
        }
    }

    var tris: [(Int, Int, Int)] = []
    tris.reserveCapacity(radialSegments * (rows - 1) * 2 + radialSegments * 2)
    for r in 0..<(rows - 1) {
        for c in 0..<radialSegments {
            let i00 = r * cols + c
            let i10 = r * cols + c + 1
            let i01 = (r + 1) * cols + c
            let i11 = (r + 1) * cols + c + 1
            tris.append((i00, i11, i10))
            tris.append((i00, i01, i11))
        }
    }

    // Cap tip cleanly
    let tipIdx = verts.count
    verts.append(points[rows - 1])
    uvs.append(CGPoint(x: 0.5, y: 1.0))
    let tipRow = (rows - 1) * cols
    for c in 0..<radialSegments {
        tris.append((tipIdx, tipRow + c + 1, tipRow + c))
    }

    var accumN = Array(repeating: Vec3D.zero, count: verts.count)
    for (i0, i1, i2) in tris {
        let n = (verts[i1] - verts[i0]).cross(verts[i2] - verts[i0])
        accumN[i0] = accumN[i0] + n
        accumN[i1] = accumN[i1] + n
        accumN[i2] = accumN[i2] + n
    }

    let scnV = verts.map { $0.scn }
    let scnN = accumN.map { $0.normalized().scn }
    var indices: [UInt32] = []
    indices.reserveCapacity(tris.count * 3)
    for (i0, i1, i2) in tris {
        indices.append(UInt32(i0))
        indices.append(UInt32(i1))
        indices.append(UInt32(i2))
    }
    let idxData = indices.withUnsafeBufferPointer { Data(buffer: $0) }
    let elem = SCNGeometryElement(
        data: idxData,
        primitiveType: .triangles,
        primitiveCount: tris.count,
        bytesPerIndex: MemoryLayout<UInt32>.size
    )
    return SCNGeometry(
        sources: [
            SCNGeometrySource(vertices: scnV),
            SCNGeometrySource(normals: scnN),
            SCNGeometrySource(textureCoordinates: uvs)
        ],
        elements: [elem]
    )
}

/// Curved cylindrical patch geometry for Sari's hand-stitched burnt-orange sleeve patch & apron bib.
private func buildCurvedSleevePatchGeometry(
    radius: Double,
    height: Double,
    arcDeg: Double,
    segsArc: Int = 12,
    segsY: Int = 4
) -> SCNGeometry {
    let cols = segsArc + 1
    let rows = segsY + 1
    var verts: [SCNVector3] = []
    var norms: [SCNVector3] = []
    var uvs: [CGPoint] = []
    verts.reserveCapacity(cols * rows)
    norms.reserveCapacity(cols * rows)
    uvs.reserveCapacity(cols * rows)

    let halfArc = (arcDeg * 0.5) * Double.pi / 180.0
    for r in 0..<rows {
        let v = Double(r) / Double(segsY)
        let y = (v - 0.5) * height
        for c in 0..<cols {
            let u = Double(c) / Double(segsArc)
            let ang = lerp(-halfArc, halfArc, u)
            let nx = -cos(ang) // centered facing outward -X (right sleeve outer surface)
            let nz = sin(ang)
            verts.append(v3(nx * radius, y, nz * radius))
            norms.append(v3(nx, 0.0, nz))
            uvs.append(CGPoint(x: CGFloat(u), y: CGFloat(v)))
        }
    }

    var indices: [UInt32] = []
    indices.reserveCapacity(segsArc * segsY * 6)
    for r in 0..<segsY {
        for c in 0..<segsArc {
            let i00 = UInt32(r * cols + c)
            let i10 = UInt32(r * cols + c + 1)
            let i01 = UInt32((r + 1) * cols + c)
            let i11 = UInt32((r + 1) * cols + c + 1)
            indices.append(i00)
            indices.append(i01)
            indices.append(i11)
            indices.append(i00)
            indices.append(i11)
            indices.append(i10)
        }
    }

    let idxData = indices.withUnsafeBufferPointer { Data(buffer: $0) }
    let elem = SCNGeometryElement(
        data: idxData,
        primitiveType: .triangles,
        primitiveCount: indices.count / 3,
        bytesPerIndex: MemoryLayout<UInt32>.size
    )
    return SCNGeometry(
        sources: [
            SCNGeometrySource(vertices: verts),
            SCNGeometrySource(normals: norms),
            SCNGeometrySource(textureCoordinates: uvs)
        ],
        elements: [elem]
    )
}

/// Curved front apron cloth panel conforming cleanly over torso silhouette (zero z-fighting).
private func buildCurvedFrontSheetGeometry(
    profiles: [(y: Double, halfWidthDeg: Double, rx: Double, rz: Double, zShift: Double)],
    segsArc: Int = 14
) -> SCNGeometry {
    let cols = segsArc + 1
    let rows = profiles.count
    var verts: [Vec3D] = []
    var uvs: [CGPoint] = []
    verts.reserveCapacity(cols * rows)
    uvs.reserveCapacity(cols * rows)

    for r in 0..<rows {
        let p = profiles[r]
        let v = Double(r) / Double(max(1, rows - 1))
        let halfRad = p.halfWidthDeg * Double.pi / 180.0
        for c in 0..<cols {
            let u = Double(c) / Double(segsArc)
            let ang = lerp(-halfRad, halfRad, u)
            let x = sin(ang) * p.rx
            let z = cos(ang) * p.rz + p.zShift
            verts.append(Vec3D(x: x, y: p.y, z: z))
            uvs.append(CGPoint(x: CGFloat(u), y: CGFloat(v)))
        }
    }

    var tris: [(Int, Int, Int)] = []
    tris.reserveCapacity(segsArc * (rows - 1) * 2)
    for r in 0..<(rows - 1) {
        for c in 0..<segsArc {
            let i00 = r * cols + c
            let i10 = r * cols + c + 1
            let i01 = (r + 1) * cols + c
            let i11 = (r + 1) * cols + c + 1
            tris.append((i00, i10, i11))
            tris.append((i00, i11, i01))
        }
    }

    var accumN = Array(repeating: Vec3D.zero, count: verts.count)
    for (i0, i1, i2) in tris {
        let n = (verts[i1] - verts[i0]).cross(verts[i2] - verts[i0])
        accumN[i0] = accumN[i0] + n
        accumN[i1] = accumN[i1] + n
        accumN[i2] = accumN[i2] + n
    }

    let scnV = verts.map { $0.scn }
    let scnN = accumN.map { $0.normalized().scn }
    var indices: [UInt32] = []
    indices.reserveCapacity(tris.count * 3)
    for (i0, i1, i2) in tris {
        indices.append(UInt32(i0))
        indices.append(UInt32(i1))
        indices.append(UInt32(i2))
    }
    let idxData = indices.withUnsafeBufferPointer { Data(buffer: $0) }
    let elem = SCNGeometryElement(
        data: idxData,
        primitiveType: .triangles,
        primitiveCount: tris.count,
        bytesPerIndex: MemoryLayout<UInt32>.size
    )
    return SCNGeometry(
        sources: [
            SCNGeometrySource(vertices: scnV),
            SCNGeometrySource(normals: scnN),
            SCNGeometrySource(textureCoordinates: uvs)
        ],
        elements: [elem]
    )
}

// MARK: - CharacterRig

final class CharacterRig {
    let identity: CharacterIdentity
    let rootNode: SCNNode
    let headNode: SCNNode
    let leftHandSocket: SCNNode
    let rightHandSocket: SCNNode
    var audioMouthOverride: Double? = nil

    // Proportions struct
    private struct Proportions {
        let faceScale: Double
        let faceOffset: Vec3D
        let hipY: Double
        let waistY: Double
        let shoulderY: Double
        let neckY: Double
        let headCenterY: Double
        let seatedDrop: Double
        let hipHalfW: Double
        let shoulderHalfW: Double
        let thighLen: Double
        let shinLen: Double
        let footHeight: Double
        let upperArmLen: Double
        let forearmLen: Double
        let palmLen: Double
        let palmWidth: Double
        let palmDepth: Double
    }

    private struct EyeRig {
        let socketNode: SCNNode
        let gazePivot: SCNNode
        let upperLidPivot: SCNNode
        let lowerLidPivot: SCNNode
    }

    private struct FingerRig {
        let proximalPivot: SCNNode
        let distalPivot: SCNNode
        let splayRad: Double
        let cascadeBias: Double
    }

    private struct ArmRig {
        let side: Double // +1.0 = Left (+X), -1.0 = Right (-X)
        let shoulderPivot: SCNNode
        let elbowPivot: SCNNode
        let forearmTwistNode: SCNNode
        let wristPivot: SCNNode
        let handSocket: SCNNode
        let thumbBasePivot: SCNNode
        let thumbDistalPivot: SCNNode
        let index: FingerRig
        let middle: FingerRig
        let ring: FingerRig
        let pinky: FingerRig
    }

    private let prop: Proportions

    // Body animation pivots
    private let bodyRoot: SCNNode
    private let torsoPivot: SCNNode
    private let chestBreathNode: SCNNode
    private let leftHipPivot: SCNNode
    private let leftKneePivot: SCNNode
    private let rightHipPivot: SCNNode
    private let rightKneePivot: SCNNode
    private let leftArmRig: ArmRig
    private let rightArmRig: ArmRig

    // Facial animation pivots
    private let eyeMidpointNode: SCNNode
    private let leftEye: EyeRig
    private let rightEye: EyeRig
    private let leftBrowPivot: SCNNode
    private let rightBrowPivot: SCNNode
    private let leftBrowBasePos: SCNVector3
    private let rightBrowBasePos: SCNVector3
    private let mouthPivot: SCNNode
    private let mouthInteriorNode: SCNNode
    private let upperTeethNode: SCNNode
    private let upperLipNode: SCNNode
    private let lowerLipNode: SCNNode
    private let leftMouthCorner: SCNNode
    private let rightMouthCorner: SCNNode
    private var ponytailPivot: SCNNode? = nil

    // Wardrobe toggle nodes
    private var orangePatchNodes: [SCNNode] = []
    private var greenApronNode: SCNNode? = nil
    private var pocketEnvelopeNode: SCNNode? = nil

    // MARK: - Initializer (All Geometry & Materials Baked ONCE)

    init(identity: CharacterIdentity, textures: TextureBank, faceOBJPath: String) {
        self.identity = identity
        let isSari = (identity == .sari)

        // Exact calibrated proportions (standing feet at y = 0.0, facing +Z)
        if isSari {
            self.prop = Proportions(
                faceScale: 0.0115,
                faceOffset: Vec3D(x: 0.0, y: -0.020, z: 0.014),
                hipY: 0.86,
                waistY: 0.98,
                shoulderY: 1.34,
                neckY: 1.41,
                headCenterY: 1.50,
                seatedDrop: 0.39,
                hipHalfW: 0.088,
                shoulderHalfW: 0.168,
                thighLen: 0.41,
                shinLen: 0.38,
                footHeight: 0.07,
                upperArmLen: 0.255,
                forearmLen: 0.235,
                palmLen: 0.072,
                palmWidth: 0.060,
                palmDepth: 0.018
            )
        } else {
            self.prop = Proportions(
                faceScale: 0.0124,
                faceOffset: Vec3D(x: 0.0, y: -0.022, z: 0.015),
                hipY: 0.92,
                waistY: 1.05,
                shoulderY: 1.43,
                neckY: 1.50,
                headCenterY: 1.60,
                seatedDrop: 0.41,
                hipHalfW: 0.095,
                shoulderHalfW: 0.198,
                thighLen: 0.44,
                shinLen: 0.40,
                footHeight: 0.08,
                upperArmLen: 0.285,
                forearmLen: 0.260,
                palmLen: 0.080,
                palmWidth: 0.068,
                palmDepth: 0.021
            )
        }

        // MARK: Materials (Physically-Based, Zero Allocation Per Frame)
        let skinMat = CharacterRig.makeSkinMaterial(isSari: isSari)
        let lidSkinMat = CharacterRig.makeEyelidSkinMaterial(isSari: isSari)
        let lipMat = CharacterRig.makeLipMaterial(isSari: isSari)
        let hairMat = CharacterRig.makeHairMaterial(isSari: isSari)
        let hairAccentMat = CharacterRig.makeHairAccentMaterial(isSari: isSari)
        let browMat = CharacterRig.makeBrowMaterial(isSari: isSari)
        let shirtMat = CharacterRig.makeShirtMaterial(isSari: isSari, textures: textures)
        let trouserMat = CharacterRig.makeTrouserMaterial(isSari: isSari)
        let shoeMat = CharacterRig.makeShoeMaterial(isSari: isSari)
        let soleMat = CharacterRig.makeMatteMaterial(color: NSColor(red: 0.14, green: 0.12, blue: 0.11, alpha: 1.0), roughness: 0.92)
        let buttonMat = CharacterRig.makeMatteMaterial(
            color: isSari ? NSColor(red: 0.20, green: 0.23, blue: 0.29, alpha: 1.0) : NSColor(red: 0.36, green: 0.21, blue: 0.14, alpha: 1.0),
            roughness: 0.48
        )

        // MARK: Root Hierarchy
        self.rootNode = SCNNode()
        self.rootNode.name = isSari ? "SariRoot" : "BimaRoot"

        self.bodyRoot = SCNNode()
        self.bodyRoot.name = "BodyRoot"
        self.rootNode.addChildNode(self.bodyRoot)

        // MARK: Pelvis & Legs
        let pelvisNode = SCNNode()
        pelvisNode.position = v3(0, prop.hipY, 0)
        self.bodyRoot.addChildNode(pelvisNode)

        let pelvisMesh = SCNSphere(radius: CGFloat(isSari ? 0.118 : 0.128))
        pelvisMesh.segmentCount = 24
        pelvisMesh.firstMaterial = trouserMat
        let pelvisGeoNode = SCNNode(geometry: pelvisMesh)
        pelvisGeoNode.scale = v3(isSari ? 1.24 : 1.18, isSari ? 0.88 : 0.86, isSari ? 0.90 : 0.88)
        pelvisGeoNode.position = v3(0, 0.02, -0.005)
        pelvisNode.addChildNode(pelvisGeoNode)

        // Waistband belt trim
        let beltGeo = SCNCylinder(radius: CGFloat(isSari ? 0.116 : 0.129), height: 0.028)
        beltGeo.radialSegmentCount = 24
        beltGeo.firstMaterial = CharacterRig.makeMatteMaterial(
            color: isSari ? NSColor(red: 0.14, green: 0.16, blue: 0.20, alpha: 1.0) : NSColor(red: 0.24, green: 0.16, blue: 0.10, alpha: 1.0),
            roughness: 0.72
        )
        let beltNode = SCNNode(geometry: beltGeo)
        beltNode.scale = v3(isSari ? 1.15 : 1.12, 1.0, 0.82)
        beltNode.position = v3(0, prop.waistY - prop.hipY - 0.02, 0)
        pelvisNode.addChildNode(beltNode)

        let (lHip, lKnee) = CharacterRig.buildLeg(
            side: 1.0,
            isSari: isSari,
            prop: prop,
            trouserMat: trouserMat,
            skinMat: skinMat,
            shoeMat: shoeMat,
            soleMat: soleMat
        )
        let (rHip, rKnee) = CharacterRig.buildLeg(
            side: -1.0,
            isSari: isSari,
            prop: prop,
            trouserMat: trouserMat,
            skinMat: skinMat,
            shoeMat: shoeMat,
            soleMat: soleMat
        )
        pelvisNode.addChildNode(lHip)
        pelvisNode.addChildNode(rHip)
        self.leftHipPivot = lHip
        self.leftKneePivot = lKnee
        self.rightHipPivot = rHip
        self.rightKneePivot = rKnee

        // MARK: Torso & Chest Breathing
        self.torsoPivot = SCNNode()
        self.torsoPivot.position = v3(0, prop.waistY, 0)
        self.bodyRoot.addChildNode(self.torsoPivot)

        self.chestBreathNode = SCNNode()
        self.torsoPivot.addChildNode(self.chestBreathNode)

        CharacterRig.buildSculptedShirtTorso(
            parent: self.chestBreathNode,
            isSari: isSari,
            prop: prop,
            shirtMat: shirtMat,
            skinMat: skinMat,
            buttonMat: buttonMat
        )

        // MARK: Wardrobe Extras (Sari Orange Patch + Green Apron / Bima Pocket + Manila Envelope)
        if isSari {
            let patchMat = SCNMaterial()
            patchMat.lightingModel = .physicallyBased
            patchMat.diffuse.contents = textures.clothOrangePatch
            patchMat.roughness.contents = 0.88
            patchMat.metalness.contents = 0.0
            patchMat.isDoubleSided = true

            // Subtle front-outer shoulder wrap companion piece (visible in front & 3/4 bus shots!)
            let frontPatchNode = CharacterRig.buildFrontShoulderPatch(
                prop: prop,
                patchMat: patchMat
            )
            self.chestBreathNode.addChildNode(frontPatchNode)
            self.orangePatchNodes.append(frontPatchNode)

            // Sage-green canvas kiosk apron with straps & shiny antique brass round pin (E03 flashback!)
            let apronNode = CharacterRig.buildGreenApron(prop: prop, textures: textures)
            apronNode.isHidden = true
            self.chestBreathNode.addChildNode(apronNode)
            self.greenApronNode = apronNode
        } else {
            let envNode = CharacterRig.buildBimaChestPocket(
                parent: self.chestBreathNode,
                prop: prop,
                shirtMat: shirtMat
            )
            self.pocketEnvelopeNode = envNode
        }

        // MARK: Slender Sculpted Neck & Head Node
        let neckRelY = prop.neckY - prop.waistY
        let neckHeight = isSari ? 0.125 : 0.130
        let neckGeo = SCNCylinder(radius: CGFloat(isSari ? 0.044 : 0.053), height: CGFloat(neckHeight))
        neckGeo.radialSegmentCount = 24
        neckGeo.firstMaterial = skinMat
        let neckNode = SCNNode(geometry: neckGeo)
        neckNode.position = v3(0, neckRelY - 0.005, -0.004)
        self.chestBreathNode.addChildNode(neckNode)

        // Subtle throat/clavicle blend sphere at neck base so collar opening looks seamless
        let throatBlend = SCNSphere(radius: CGFloat(isSari ? 0.056 : 0.066))
        throatBlend.segmentCount = 18
        throatBlend.firstMaterial = skinMat
        let throatNode = SCNNode(geometry: throatBlend)
        throatNode.scale = v3(1.25, 0.72, 0.92)
        throatNode.position = v3(0, prop.shoulderY - prop.waistY + 0.012, 0.012)
        self.chestBreathNode.addChildNode(throatNode)

        self.headNode = SCNNode()
        self.headNode.name = isSari ? "SariHead" : "BimaHead"
        self.headNode.position = v3(0, prop.headCenterY - prop.waistY, 0.0)
        self.chestBreathNode.addChildNode(self.headNode)

        // MARK: Watertight Sculpted Canonical Face + Back Cranium Mesh
        let headGeo = FaceMeshTemplate.headGeometry(identity: identity, objPath: faceOBJPath)
        headGeo.firstMaterial = skinMat
        let headMeshNode = SCNNode(geometry: headGeo)
        headMeshNode.scale = v3(prop.faceScale, prop.faceScale, prop.faceScale)
        headMeshNode.position = prop.faceOffset.scn
        self.headNode.addChildNode(headMeshNode)

        let s = prop.faceScale
        let fo = prop.faceOffset
        func pHead(_ cx: Double, _ cy: Double, _ cz: Double) -> SCNVector3 {
            return v3(cx * s + fo.x, cy * s + fo.y, cz * s + fo.z)
        }

        // Eye midpoint tracker for worldEyePosition()
        self.eyeMidpointNode = SCNNode()
        self.eyeMidpointNode.position = pHead(0.0, 2.78, 3.60)
        self.headNode.addChildNode(self.eyeMidpointNode)

        // MARK: Sculpted Ears with Inner Concha Contours
        CharacterRig.buildEar(side: 1.0, isSari: isSari, scale: s, offset: fo, skinMat: skinMat, parent: self.headNode)
        CharacterRig.buildEar(side: -1.0, isSari: isSari, scale: s, offset: fo, skinMat: skinMat, parent: self.headNode)

        // MARK: Expressive Glossy Eyes + Animated Curved Eyelids + Lashes
        self.leftEye = CharacterRig.buildEye(
            side: 1.0,
            isSari: isSari,
            scale: s,
            offset: fo,
            lidSkinMat: lidSkinMat,
            browMat: browMat,
            parent: self.headNode
        )
        self.rightEye = CharacterRig.buildEye(
            side: -1.0,
            isSari: isSari,
            scale: s,
            offset: fo,
            lidSkinMat: lidSkinMat,
            browMat: browMat,
            parent: self.headNode
        )

        // MARK: Expressive Curved Eyebrows (+ Bima's Tiny Dark Mole Near Left Brow)
        let lBrowPos = pHead(3.15, isSari ? 5.20 : 5.05, 4.72)
        let rBrowPos = pHead(-3.15, isSari ? 5.20 : 5.05, 4.72)
        self.leftBrowBasePos = lBrowPos
        self.rightBrowBasePos = rBrowPos
        self.leftBrowPivot = CharacterRig.buildEyebrow(side: 1.0, isSari: isSari, scale: s, position: lBrowPos, browMat: browMat)
        self.rightBrowPivot = CharacterRig.buildEyebrow(side: -1.0, isSari: isSari, scale: s, position: rBrowPos, browMat: browMat)
        self.headNode.addChildNode(self.leftBrowPivot)
        self.headNode.addChildNode(self.rightBrowPivot)

        if !isSari {
            // Iconic tiny dark mole right above outer-mid arch of Bima's LEFT eyebrow (+X)
            let moleGeo = SCNSphere(radius: CGFloat(0.23 * s))
            moleGeo.segmentCount = 12
            moleGeo.firstMaterial = CharacterRig.makeMatteMaterial(
                color: NSColor(red: 0.14, green: 0.08, blue: 0.05, alpha: 1.0),
                roughness: 0.65
            )
            let moleNode = SCNNode(geometry: moleGeo)
            moleNode.scale = v3(1.05, 0.95, 0.48)
            moleNode.position = pHead(4.02, 5.72, 4.38)
            self.headNode.addChildNode(moleNode)
        }

        // MARK: Expressive Sculpted Mouth / Lips / Smile / Speech
        self.mouthPivot = SCNNode()
        self.mouthPivot.position = pHead(0.0, isSari ? -4.18 : -4.26, 5.12)
        self.headNode.addChildNode(self.mouthPivot)

        let mouthParts = CharacterRig.buildMouth(isSari: isSari, scale: s, lipMat: lipMat, parent: self.mouthPivot)
        self.mouthInteriorNode = mouthParts.interior
        self.upperTeethNode = mouthParts.teeth
        self.upperLipNode = mouthParts.upperLip
        self.lowerLipNode = mouthParts.lowerLip
        self.leftMouthCorner = mouthParts.leftCorner
        self.rightMouthCorner = mouthParts.rightCorner

        // MARK: Stylized Layered 3D Hair (Sari Low Ponytail & Wisps / Bima Short Curly Hair)
        if isSari {
            self.ponytailPivot = CharacterRig.buildSariHair(
                scale: s,
                offset: fo,
                hairMat: hairMat,
                accentMat: hairAccentMat,
                parent: self.headNode
            )
        } else {
            CharacterRig.buildBimaCurlyHair(
                scale: s,
                offset: fo,
                hairMat: hairMat,
                accentMat: hairAccentMat,
                parent: self.headNode
            )
        }

        // MARK: Articulated Left & Right Arms + 5-Fingered Hands
        let (lArm, _) = CharacterRig.buildArm(
            side: 1.0,
            isSari: isSari,
            prop: prop,
            shirtMat: shirtMat,
            skinMat: skinMat,
            textures: textures
        )
        let (rArm, sleevePatchNode) = CharacterRig.buildArm(
            side: -1.0,
            isSari: isSari,
            prop: prop,
            shirtMat: shirtMat,
            skinMat: skinMat,
            textures: textures
        )
        self.chestBreathNode.addChildNode(lArm.shoulderPivot)
        self.chestBreathNode.addChildNode(rArm.shoulderPivot)
        if let sleevePatch = sleevePatchNode {
            self.orangePatchNodes.append(sleevePatch)
        }

        self.leftArmRig = lArm
        self.rightArmRig = rArm
        self.leftHandSocket = lArm.handSocket
        self.rightHandSocket = rArm.handSocket

        // Apply clean default pose immediately
        self.apply(pose: CharacterPose())
    }

    // MARK: - Public World-Space Queries

    func worldEyePosition() -> SCNVector3 {
        return eyeMidpointNode.worldPosition
    }

    func worldRightHandPosition() -> SCNVector3 {
        return rightHandSocket.worldPosition
    }

    func worldLeftHandPosition() -> SCNVector3 {
        return leftHandSocket.worldPosition
    }

    // MARK: - Frame Pose Update (ZERO Allocations Per Frame)

    func apply(pose: CharacterPose) {
        rootNode.isHidden = !pose.visible
        rootNode.position = pose.position
        rootNode.eulerAngles = SCNVector3(0, deg2rad(pose.yawDeg), 0)

        // Seated vs Standing posture
        if pose.seated {
            bodyRoot.position = v3(0, -prop.seatedDrop, 0)
            let isSari = (identity == .sari)
            let thighPitchDeg = isSari ? -87.0 : -88.0
            let kneePitchDeg = isSari ? 87.0 : 88.0
            let splayDeg = isSari ? 2.6 : 5.5
            leftHipPivot.eulerAngles = SCNVector3(deg2rad(thighPitchDeg), deg2rad(splayDeg), 0)
            rightHipPivot.eulerAngles = SCNVector3(deg2rad(thighPitchDeg), deg2rad(-splayDeg), 0)
            leftKneePivot.eulerAngles = SCNVector3(deg2rad(kneePitchDeg), 0, 0)
            rightKneePivot.eulerAngles = SCNVector3(deg2rad(kneePitchDeg), 0, 0)
        } else {
            bodyRoot.position = v3(0, 0, 0)
            leftHipPivot.eulerAngles = SCNVector3(0, deg2rad(2.0), 0)
            rightHipPivot.eulerAngles = SCNVector3(0, deg2rad(-2.0), 0)
            leftKneePivot.eulerAngles = SCNVector3(0, 0, 0)
            rightKneePivot.eulerAngles = SCNVector3(0, 0, 0)
        }

        // Torso lean, sway & gentle organic breathing rise
        torsoPivot.eulerAngles = SCNVector3(
            deg2rad(pose.torsoPitchDeg),
            0,
            deg2rad(pose.torsoRollDeg)
        )
        let bp = pose.breathPhase
        let charPhase = (identity == .sari) ? 0.0 : 1.73
        let breath = sin(bp * 1.45)
        let breathRise = breath * 0.0038
        let breathExpand = 1.0 + breath * 0.0085
        chestBreathNode.position = v3(0, breathRise, 0)
        chestBreathNode.scale = v3(breathExpand, 1.0, 1.0 + breath * 0.011)

        // Real 24fps audio-driven mouth openness when available; cleanly closes lips during silence/VO/phone audio
        let effectiveMouthOpen: Double
        if let realSpeech = audioMouthOverride {
            let clampedSpeech = clamp01(realSpeech)
            effectiveMouthOpen = (clampedSpeech <= 0.02) ? 0.0 : pow(clampedSpeech, 0.72)
        } else {
            effectiveMouthOpen = clamp01(pose.mouthOpen)
        }

        // Living micro-motion: organic conversational head-nod & micro-tilt resonance while speaking
        let speechPulse = sin(bp * 5.2 + charPhase)
        let speechSubPulse = cos(bp * 3.1 + charPhase * 0.7)
        let microHeadPitchDeg = effectiveMouthOpen * 1.4 * speechPulse
            + sin(bp * 0.95 + charPhase) * 0.32
        let microHeadRollDeg = effectiveMouthOpen * 0.9 * (0.65 * speechPulse + 0.35 * speechSubPulse)
            + cos(bp * 0.72 + charPhase) * 0.28
        let microHeadYawDeg = effectiveMouthOpen * 0.50 * sin(bp * 2.6 + charPhase)

        // Head orientation (anatomical Yaw -> Pitch -> Roll via quaternion, zero gimbal lock)
        let finalHeadPitchDeg = pose.headPitchDeg + microHeadPitchDeg
        let finalHeadRollDeg = pose.headRollDeg + microHeadRollDeg
        headNode.orientation = quatYXZ(
            yaw: (pose.headYawDeg + microHeadYawDeg) * Double.pi / 180.0,
            pitch: finalHeadPitchDeg * Double.pi / 180.0,
            roll: finalHeadRollDeg * Double.pi / 180.0
        )

        // Subtle organic gravity follow on Sari's low ponytail
        if let pony = ponytailPivot {
            let pitchLag = clamp(-finalHeadPitchDeg - pose.torsoPitchDeg * 0.65, -24.0, 28.0) * 0.45
            let rollLag = clamp(-finalHeadRollDeg - pose.torsoRollDeg * 0.5, -20.0, 20.0) * 0.55
            pony.eulerAngles = SCNVector3(deg2rad(pitchLag), 0, deg2rad(rollLag))
        }

        // Wardrobe toggles
        if identity == .sari {
            for patch in orangePatchNodes {
                patch.isHidden = !pose.showOrangePatch
            }
            greenApronNode?.isHidden = !pose.showGreenApron
        } else {
            pocketEnvelopeNode?.isHidden = !pose.showPocketEnvelope
        }

        // Expressive Pixar Eyelids + irregular natural micro-blinks when pose.blink < 0.05
        var blink = clamp01(pose.blink)
        if blink < 0.05 && bp > 0.1 {
            let basePeriod = (identity == .sari) ? 4.7 : 5.3
            let shifted = bp + charPhase * 1.9
            let cycleIdx = floor(shifted / basePeriod)
            let cycleOffset = 0.8 + 1.6 * (0.5 + 0.5 * sin(cycleIdx * 12.9898 + charPhase))
            let localT = shifted - cycleIdx * basePeriod - cycleOffset
            if localT > 0.0 && localT < 0.17 {
                let autoBlink = localT < 0.065
                    ? smootherstep(0.0, 0.065, localT)
                    : (1.0 - smootherstep(0.065, 0.17, localT))
                blink = max(blink, autoBlink * 0.96)
            }
        }
        let smile = clamp(pose.smile, -0.5, 1.0)
        let smileSquint = max(0.0, smile) * 8.0 // degrees warm Duchenne lower-lid smile lift
        let upperLidPitch = deg2rad(lerp(-34.0, 22.0, blink))
        let lowerLidPitch = deg2rad(lerp(18.0 - smileSquint, -14.0, blink))
        leftEye.upperLidPivot.eulerAngles = SCNVector3(upperLidPitch, 0, 0)
        rightEye.upperLidPivot.eulerAngles = SCNVector3(upperLidPitch, 0, 0)
        leftEye.lowerLidPivot.eulerAngles = SCNVector3(lowerLidPitch, 0, 0)
        rightEye.lowerLidPivot.eulerAngles = SCNVector3(lowerLidPitch, 0, 0)

        // Eye Gaze Tracking + subtle natural micro-eye-saccades (±1.5° gentle glance micro-drift)
        let saccadeYaw = (1.5 * Double.pi / 180.0) * (0.62 * sin(bp * 0.83 + charPhase) + 0.38 * sin(bp * 2.17 + charPhase * 1.4))
        let saccadePitch = (0.85 * Double.pi / 180.0) * (0.58 * cos(bp * 0.67 + charPhase * 0.8) + 0.42 * sin(bp * 1.85 + charPhase))
        if let worldTarget = pose.lookTarget {
            applyEyeGaze(eye: leftEye, worldTarget: worldTarget, saccadeYaw: saccadeYaw, saccadePitch: saccadePitch)
            applyEyeGaze(eye: rightEye, worldTarget: worldTarget, saccadeYaw: saccadeYaw, saccadePitch: saccadePitch)
        } else {
            leftEye.gazePivot.eulerAngles = SCNVector3(CGFloat(saccadePitch), CGFloat(saccadeYaw), 0)
            rightEye.gazePivot.eulerAngles = SCNVector3(CGFloat(saccadePitch), CGFloat(saccadeYaw), 0)
        }

        // Expressive Eyebrows
        let s = prop.faceScale
        let browLift = clamp(pose.browLift, -1.0, 1.0)
        let browTilt = clamp(pose.browTilt, -1.0, 1.0)
        let speechBrowPulse = effectiveMouthOpen * 0.10 * max(0.0, speechPulse)
        let liftY = CGFloat((browLift + speechBrowPulse) * 0.46 * s)
        let pinchX = CGFloat(max(0.0, -browLift) * 0.16 * s + max(0.0, browTilt) * 0.14 * s)
        let tiltRad = CGFloat(browTilt * 0.25)

        leftBrowPivot.position = SCNVector3(
            leftBrowBasePos.x - pinchX,
            leftBrowBasePos.y + liftY,
            leftBrowBasePos.z
        )
        rightBrowPivot.position = SCNVector3(
            rightBrowBasePos.x + pinchX,
            rightBrowBasePos.y + liftY,
            rightBrowBasePos.z
        )
        // +browTilt = worried inner-up: Left (+X) rotates -Z, Right (-X) rotates +Z
        leftBrowPivot.eulerAngles = SCNVector3(0, 0, -tiltRad)
        rightBrowPivot.eulerAngles = SCNVector3(0, 0, tiltRad)

        // Expressive Mouth / Smile / Dynamic Speech Articulation
        let open = effectiveMouthOpen
        let vowelShape = 0.5 + 0.5 * sin(bp * 7.4 + charPhase)
        let widthScale = 1.0 + smile * 0.19 - open * (0.10 + 0.06 * vowelShape)
        let cornerLiftY = (smile * 0.52 + max(0.0, smile) * 0.06 - open * 0.05) * s
        let cornerOutX = (2.05 + smile * 0.28 - open * 0.14 * vowelShape) * s
        let cornerBackZ = -0.78 * s - smile * 0.16 * s - open * 0.06 * s

        upperLipNode.position = v3(0, (0.28 + open * 0.24 + max(0.0, smile) * 0.09) * s, (0.30 + open * 0.05) * s)
        upperLipNode.scale = v3(widthScale, 1.0 + max(0.0, smile) * 0.06 + open * 0.05, 1.0)
        upperLipNode.eulerAngles = SCNVector3(CGFloat(-open * 0.20), 0, 0)

        lowerLipNode.position = v3(0, (-0.28 - open * 0.68 + min(0.0, smile) * 0.12) * s, (0.24 - open * 0.08) * s)
        lowerLipNode.scale = v3(widthScale * 0.96, 1.0 + open * 0.10, 1.0)
        lowerLipNode.eulerAngles = SCNVector3(CGFloat(open * 0.26), 0, 0)

        leftMouthCorner.position = v3(cornerOutX, cornerLiftY, cornerBackZ)
        rightMouthCorner.position = v3(-cornerOutX, cornerLiftY, cornerBackZ)
        leftMouthCorner.eulerAngles = SCNVector3(0, CGFloat(-0.34), CGFloat(smile * 0.44))
        rightMouthCorner.eulerAngles = SCNVector3(0, CGFloat(0.34), CGFloat(-smile * 0.44))

        let showInterior = (open > 0.025) || (smile > 0.50)
        mouthInteriorNode.isHidden = !showInterior
        if showInterior {
            let interiorH = max(0.10, open * 1.15 + max(0.0, smile - 0.45) * 0.35)
            mouthInteriorNode.position = v3(0, -open * 0.20 * s, -0.02 * s)
            mouthInteriorNode.scale = v3(widthScale * 0.95, interiorH, 1.0)
        }

        let showTeeth = (open > 0.10) || (smile > 0.48)
        upperTeethNode.isHidden = !showTeeth
        if showTeeth {
            upperTeethNode.position = v3(0, (0.04 + open * 0.05) * s, 0.08 * s)
            upperTeethNode.scale = v3(widthScale * 0.92, clamp(0.65 + open * 0.45, 0.65, 1.15), 1.0)
        }

        // Articulated Left & Right Arms + Individual Finger Curls
        applyArm(rig: leftArmRig, pose: pose.leftArm)
        applyArm(rig: rightArmRig, pose: pose.rightArm)
    }

    // MARK: - Eye Gaze & Arm Kinematics Helpers

    private func applyEyeGaze(eye: EyeRig, worldTarget: SCNVector3, saccadeYaw: Double, saccadePitch: Double) {
        let local = eye.socketNode.convertPosition(worldTarget, from: nil)
        let lx = Double(local.x)
        let ly = Double(local.y)
        let lz = Double(local.z)

        let rawYaw: Double
        if lz >= 0.02 {
            rawYaw = atan2(lx, lz)
        } else {
            // Target behind head: clamp gently toward the target side without flipping eyeballs backward
            rawYaw = lx >= 0.0 ? 0.44 : -0.44
        }
        let horiz = max(0.04, sqrt(lx * lx + max(0.02, lz) * max(0.02, lz)))
        let rawPitch = -atan2(ly, horiz)

        let maxYaw = 27.0 * Double.pi / 180.0
        let maxPitchUp = 19.0 * Double.pi / 180.0
        let maxPitchDown = 21.0 * Double.pi / 180.0

        let yaw = clamp(rawYaw + saccadeYaw, -maxYaw, maxYaw)
        let pitch = clamp(rawPitch + saccadePitch, -maxPitchUp, maxPitchDown)
        eye.gazePivot.eulerAngles = SCNVector3(CGFloat(pitch), CGFloat(yaw), 0)
    }

    private func applyArm(rig: ArmRig, pose: ArmPose) {
        let side = rig.side
        // Resting arm hangs along -Y; +shoulderPitch swings forward/up (-X), +shoulderRoll moves away from body (side*Z)
        let rollAbduct = side * (pose.shoulderRoll + 0.055)
        rig.shoulderPivot.orientation = quatYZX(
            yaw: pose.shoulderYaw,
            roll: rollAbduct,
            pitch: -pose.shoulderPitch
        )

        // +elbowBend bends forearm forward/inward (-X)
        let elbow = clamp(pose.elbowBend, 0.0, 2.55)
        rig.elbowPivot.eulerAngles = SCNVector3(CGFloat(-elbow), 0, 0)

        // Symmetric pronation/supination with natural relaxed semi-pronation bias:
        // forearmTwist ~ +0.34 puts palm flat downward onto copper plate/counter; negative turns palm upward to hold stopwatch
        let pronationRad = clamp(0.85 + pose.forearmTwist * 1.95, -1.55, 1.65)
        rig.forearmTwistNode.eulerAngles = SCNVector3(0, CGFloat(-side * pronationRad), 0)

        // Anatomical wrist articulation (in wrist local space palm faces -side*X, fingers -Y, thumb +Z):
        // +wristPitch = palmar flexion (cupping inward), -wristPitch = dorsiflexion (flattening palm onto table/plate)
        rig.wristPivot.eulerAngles = SCNVector3(
            CGFloat(pose.wristYaw),
            0,
            CGFloat(-side * pose.wristPitch)
        )

        // 4 fingers with independent per-finger release offsets (0 = flat open palm, 1 = tight grip)
        applyFinger(rig.index, side: side, curl: clamp01(pose.fingerCurl - pose.indexRelease))
        applyFinger(rig.middle, side: side, curl: clamp01(pose.fingerCurl - pose.middleRelease))
        applyFinger(rig.ring, side: side, curl: clamp01(pose.fingerCurl - pose.ringRelease))
        applyFinger(rig.pinky, side: side, curl: clamp01(pose.fingerCurl - pose.pinkyRelease))

        // Articulated opposing thumb (opens cleanly flat when thumbCurl == 0, opposes index/middle when curled)
        let tCurl = clamp01(pose.thumbCurl)
        let thumbSwingZ = -side * (0.14 + tCurl * 0.78)
        let thumbPitchX = -0.44 + tCurl * 0.56
        let thumbYawY = side * (0.24 + tCurl * 0.42)
        rig.thumbBasePivot.orientation = quatYXZ(yaw: thumbYawY, pitch: thumbPitchX, roll: thumbSwingZ)
        rig.thumbDistalPivot.eulerAngles = SCNVector3(0, 0, CGFloat(-side * tCurl * 0.92))
    }

    @inline(__always)
    private func applyFinger(_ finger: FingerRig, side: Double, curl: Double) {
        // Natural resting finger cascade (pinky slightly more curled than index) that eases to 0 on flat palm / full grip
        let cascadeEnv = 4.0 * curl * (1.0 - curl)
        let c = clamp01(curl + finger.cascadeBias * cascadeEnv)
        // Subtle anatomical splay around X that gently converges when gripping tightly
        let splayX = finger.splayRad * (1.0 - 0.55 * c)
        // Palm faces -side * X, straight finger extends along -Y; curling rotates around Z by -side * angle
        finger.proximalPivot.eulerAngles = SCNVector3(CGFloat(splayX), 0, CGFloat(-side * c * 1.18))
        finger.distalPivot.eulerAngles = SCNVector3(0, 0, CGFloat(-side * (c * 1.38 + 0.05 * cascadeEnv)))
    }

    // MARK: - Material Builders (Pulau Lamat Palette)

    private static func makeSkinMaterial(isSari: Bool) -> SCNMaterial {
        let m = SCNMaterial()
        m.lightingModel = .physicallyBased
        // Warm Indonesian honey-tan skin tones with subtle subsurface-like satin rim sheen
        m.diffuse.contents = isSari
            ? NSColor(red: 0.77, green: 0.56, blue: 0.42, alpha: 1.0)
            : NSColor(red: 0.70, green: 0.49, blue: 0.35, alpha: 1.0)
        m.roughness.contents = 0.62
        m.metalness.contents = 0.0
        m.specular.contents = NSColor(white: 0.24, alpha: 1.0)
        m.clearCoat.contents = 0.14
        m.clearCoatRoughness.contents = 0.55
        return m
    }

    private static func makeEyelidSkinMaterial(isSari: Bool) -> SCNMaterial {
        let m = SCNMaterial()
        m.lightingModel = .physicallyBased
        m.diffuse.contents = isSari
            ? NSColor(red: 0.71, green: 0.49, blue: 0.36, alpha: 1.0)
            : NSColor(red: 0.64, green: 0.44, blue: 0.31, alpha: 1.0)
        m.roughness.contents = 0.62
        m.metalness.contents = 0.0
        m.isDoubleSided = true
        return m
    }

    private static func makeLipMaterial(isSari: Bool) -> SCNMaterial {
        let m = SCNMaterial()
        m.lightingModel = .physicallyBased
        m.diffuse.contents = isSari
            ? NSColor(red: 0.70, green: 0.39, blue: 0.33, alpha: 1.0)
            : NSColor(red: 0.61, green: 0.37, blue: 0.30, alpha: 1.0)
        m.roughness.contents = isSari ? 0.44 : 0.56
        m.metalness.contents = 0.0
        return m
    }

    private static func makeHairMaterial(isSari: Bool) -> SCNMaterial {
        let m = SCNMaterial()
        m.lightingModel = .physicallyBased
        m.diffuse.contents = isSari
            ? NSColor(red: 0.082, green: 0.064, blue: 0.056, alpha: 1.0)
            : NSColor(red: 0.098, green: 0.072, blue: 0.055, alpha: 1.0)
        m.roughness.contents = isSari ? 0.42 : 0.52
        m.metalness.contents = isSari ? 0.05 : 0.03
        if isSari {
            m.clearCoat.contents = 0.24
            m.clearCoatRoughness.contents = 0.36
        }
        return m
    }

    private static func makeHairAccentMaterial(isSari: Bool) -> SCNMaterial {
        let m = SCNMaterial()
        m.lightingModel = .physicallyBased
        m.diffuse.contents = isSari
            ? NSColor(red: 0.110, green: 0.084, blue: 0.072, alpha: 1.0)
            : NSColor(red: 0.128, green: 0.092, blue: 0.068, alpha: 1.0)
        m.roughness.contents = isSari ? 0.45 : 0.56
        m.metalness.contents = 0.03
        return m
    }

    private static func makeBrowMaterial(isSari: Bool) -> SCNMaterial {
        let m = SCNMaterial()
        m.lightingModel = .physicallyBased
        m.diffuse.contents = isSari
            ? NSColor(red: 0.095, green: 0.068, blue: 0.054, alpha: 1.0)
            : NSColor(red: 0.090, green: 0.064, blue: 0.048, alpha: 1.0)
        m.roughness.contents = 0.72
        m.metalness.contents = 0.0
        return m
    }

    private static func makeShirtMaterial(isSari: Bool, textures: TextureBank) -> SCNMaterial {
        let m = SCNMaterial()
        m.lightingModel = .physicallyBased
        m.diffuse.contents = isSari ? textures.clothIndigo : textures.clothRust
        m.diffuse.wrapS = .repeat
        m.diffuse.wrapT = .repeat
        m.roughness.contents = isSari ? 0.84 : 0.86
        m.metalness.contents = 0.0
        return m
    }

    private static func makeTrouserMaterial(isSari: Bool) -> SCNMaterial {
        let m = SCNMaterial()
        m.lightingModel = .physicallyBased
        m.diffuse.contents = isSari
            ? NSColor(red: 0.16, green: 0.18, blue: 0.22, alpha: 1.0) // dark indigo-charcoal worn trousers
            : NSColor(red: 0.25, green: 0.22, blue: 0.17, alpha: 1.0) // earthy dark khaki-brown trousers
        m.roughness.contents = 0.88
        m.metalness.contents = 0.0
        return m
    }

    private static func makeShoeMaterial(isSari: Bool) -> SCNMaterial {
        let m = SCNMaterial()
        m.lightingModel = .physicallyBased
        m.diffuse.contents = isSari
            ? NSColor(red: 0.34, green: 0.22, blue: 0.14, alpha: 1.0) // warm leather coastal sandals
            : NSColor(red: 0.26, green: 0.20, blue: 0.15, alpha: 1.0) // worn dark brown coastal slip-on shoes
        m.roughness.contents = 0.76
        m.metalness.contents = 0.02
        return m
    }

    private static func makeMatteMaterial(color: NSColor, roughness: Double) -> SCNMaterial {
        let m = SCNMaterial()
        m.lightingModel = .physicallyBased
        m.diffuse.contents = color
        m.roughness.contents = roughness
        m.metalness.contents = 0.0
        return m
    }

    // MARK: - Facial Component Builders

    private static func buildEar(
        side: Double,
        isSari: Bool,
        scale s: Double,
        offset fo: Vec3D,
        skinMat: SCNMaterial,
        parent: SCNNode
    ) {
        let earNode = SCNNode()
        earNode.position = v3(side * 7.55 * s + fo.x, 0.22 * s + fo.y, -2.15 * s + fo.z)
        earNode.eulerAngles = SCNVector3(0, CGFloat(-side * 0.36), CGFloat(-side * 0.12))
        parent.addChildNode(earNode)

        // Outer auricle
        let earSize = isSari ? 1.85 * s : 2.02 * s
        let outerGeo = SCNSphere(radius: CGFloat(earSize))
        outerGeo.segmentCount = 18
        outerGeo.firstMaterial = skinMat
        let outerNode = SCNNode(geometry: outerGeo)
        outerNode.scale = v3(0.42, 1.32, 0.78)
        earNode.addChildNode(outerNode)

        // Soft earlobe
        let lobeGeo = SCNSphere(radius: CGFloat(earSize * 0.56))
        lobeGeo.segmentCount = 14
        lobeGeo.firstMaterial = skinMat
        let lobeNode = SCNNode(geometry: lobeGeo)
        lobeNode.scale = v3(0.48, 0.85, 0.68)
        lobeNode.position = v3(-side * 0.15 * s, -earSize * 0.88, 0.22 * s)
        earNode.addChildNode(lobeNode)

        // Inner concha hollow (warmer darker shadow recess for sculptural ear contour)
        let conchaMat = makeMatteMaterial(
            color: isSari
                ? NSColor(red: 0.56, green: 0.37, blue: 0.27, alpha: 1.0)
                : NSColor(red: 0.50, green: 0.32, blue: 0.23, alpha: 1.0),
            roughness: 0.72
        )
        let conchaGeo = SCNSphere(radius: CGFloat(earSize * 0.68))
        conchaGeo.segmentCount = 14
        conchaGeo.firstMaterial = conchaMat
        let conchaNode = SCNNode(geometry: conchaGeo)
        conchaNode.scale = v3(0.28, 1.05, 0.52)
        conchaNode.position = v3(side * 0.26 * s, -0.05 * s, 0.34 * s)
        earNode.addChildNode(conchaNode)
    }

    private static func buildEye(
        side: Double,
        isSari: Bool,
        scale s: Double,
        offset fo: Vec3D,
        lidSkinMat: SCNMaterial,
        browMat: SCNMaterial,
        parent: SCNNode
    ) -> EyeRig {
        let eyeR = (isSari ? 1.42 : 1.36) * s
        let socketNode = SCNNode()
        socketNode.position = v3(side * 3.14 * s + fo.x, 2.76 * s + fo.y, 2.82 * s + fo.z)
        parent.addChildNode(socketNode)

        // Dark warm inner eye socket backing sitting strictly BEHIND the sclera front hemisphere
        let backGeo = SCNSphere(radius: CGFloat(eyeR * 0.92))
        backGeo.segmentCount = 16
        backGeo.firstMaterial = makeMatteMaterial(
            color: NSColor(red: 0.16, green: 0.10, blue: 0.07, alpha: 1.0),
            roughness: 0.90
        )
        let backNode = SCNNode(geometry: backGeo)
        backNode.position = v3(0, 0, -0.55 * eyeR)
        socketNode.addChildNode(backNode)

        // Gaze pivot holding eyeball, iris, pupil, and bright specular catchlights
        let gazePivot = SCNNode()
        socketNode.addChildNode(gazePivot)

        // Bright glossy porcelain sclera (with gentle ambient lift so eyes stay luminous even in backlit shots)
        let scleraMat = SCNMaterial()
        scleraMat.lightingModel = .physicallyBased
        scleraMat.diffuse.contents = NSColor(red: 0.99, green: 0.98, blue: 0.96, alpha: 1.0)
        scleraMat.emission.contents = NSColor(red: 0.055, green: 0.052, blue: 0.048, alpha: 1.0)
        scleraMat.roughness.contents = 0.05
        scleraMat.metalness.contents = 0.0
        scleraMat.clearCoat.contents = 1.0
        scleraMat.clearCoatRoughness.contents = 0.03

        let scleraGeo = SCNSphere(radius: CGFloat(eyeR))
        scleraGeo.segmentCount = 28
        scleraGeo.firstMaterial = scleraMat
        let scleraNode = SCNNode(geometry: scleraGeo)
        gazePivot.addChildNode(scleraNode)

        // Rich deep warm brown iris with dark limbal ring & golden inner glow (soulful Pixar proportions)
        let irisScale = isSari ? 0.78 : 0.72

        let limbalMat = SCNMaterial()
        limbalMat.lightingModel = .physicallyBased
        limbalMat.diffuse.contents = NSColor(red: 0.07, green: 0.04, blue: 0.025, alpha: 1.0)
        limbalMat.roughness.contents = 0.06
        limbalMat.clearCoat.contents = 1.0
        limbalMat.clearCoatRoughness.contents = 0.02

        let limbalGeo = SCNSphere(radius: CGFloat(eyeR * irisScale))
        limbalGeo.segmentCount = 24
        limbalGeo.firstMaterial = limbalMat
        let limbalNode = SCNNode(geometry: limbalGeo)
        limbalNode.scale = v3(1.0, 1.0, 0.30)
        limbalNode.position = v3(0, 0, eyeR * 0.82)
        gazePivot.addChildNode(limbalNode)

        let irisMat = SCNMaterial()
        irisMat.lightingModel = .physicallyBased
        irisMat.diffuse.contents = isSari
            ? NSColor(red: 0.25, green: 0.13, blue: 0.065, alpha: 1.0)
            : NSColor(red: 0.22, green: 0.115, blue: 0.060, alpha: 1.0)
        irisMat.roughness.contents = 0.08
        irisMat.clearCoat.contents = 1.0
        irisMat.clearCoatRoughness.contents = 0.02

        let irisGeo = SCNSphere(radius: CGFloat(eyeR * irisScale * 0.90))
        irisGeo.segmentCount = 24
        irisGeo.firstMaterial = irisMat
        let irisNode = SCNNode(geometry: irisGeo)
        irisNode.scale = v3(1.0, 1.0, 0.28)
        irisNode.position = v3(0, 0, eyeR * 0.87)
        gazePivot.addChildNode(irisNode)

        // Subtle warm honey inner iris halo
        let haloMat = SCNMaterial()
        haloMat.lightingModel = .physicallyBased
        haloMat.diffuse.contents = NSColor(red: 0.42, green: 0.24, blue: 0.11, alpha: 1.0)
        haloMat.emission.contents = NSColor(red: 0.06, green: 0.032, blue: 0.012, alpha: 1.0)
        haloMat.roughness.contents = 0.08
        let haloGeo = SCNSphere(radius: CGFloat(eyeR * irisScale * 0.62))
        haloGeo.segmentCount = 18
        haloGeo.firstMaterial = haloMat
        let haloNode = SCNNode(geometry: haloGeo)
        haloNode.scale = v3(1.0, 1.0, 0.24)
        haloNode.position = v3(0, -eyeR * 0.05, eyeR * 0.92)
        gazePivot.addChildNode(haloNode)

        // Crisp black pupil
        let pupilMat = SCNMaterial()
        pupilMat.lightingModel = .physicallyBased
        pupilMat.diffuse.contents = NSColor(red: 0.015, green: 0.012, blue: 0.012, alpha: 1.0)
        pupilMat.roughness.contents = 0.02
        pupilMat.clearCoat.contents = 1.0
        pupilMat.clearCoatRoughness.contents = 0.01

        let pupilGeo = SCNSphere(radius: CGFloat(eyeR * irisScale * 0.46))
        pupilGeo.segmentCount = 18
        pupilGeo.firstMaterial = pupilMat
        let pupilNode = SCNNode(geometry: pupilGeo)
        pupilNode.scale = v3(1.0, 1.0, 0.24)
        pupilNode.position = v3(0, 0, eyeR * 0.95)
        gazePivot.addChildNode(pupilNode)

        // Twin gleaming specular catchlights (primary + subtle micro-sparkle)
        let catchMat = SCNMaterial()
        catchMat.lightingModel = .constant
        catchMat.diffuse.contents = NSColor(red: 1.0, green: 0.99, blue: 0.96, alpha: 1.0)

        let catchMain = SCNSphere(radius: CGFloat(eyeR * 0.135))
        catchMain.segmentCount = 12
        catchMain.firstMaterial = catchMat
        let catchMainNode = SCNNode(geometry: catchMain)
        catchMainNode.scale = v3(1.0, 1.0, 0.45)
        catchMainNode.position = v3(eyeR * 0.22, eyeR * 0.22, eyeR * 0.99)
        gazePivot.addChildNode(catchMainNode)

        let catchSub = SCNSphere(radius: CGFloat(eyeR * 0.065))
        catchSub.segmentCount = 10
        catchSub.firstMaterial = catchMat
        let catchSubNode = SCNNode(geometry: catchSub)
        catchSubNode.scale = v3(1.0, 1.0, 0.45)
        catchSubNode.position = v3(-eyeR * 0.19, -eyeR * 0.17, eyeR * 0.99)
        gazePivot.addChildNode(catchSubNode)

        // Animated curved upper eyelid spherical shell + lush curved upper eyelash rim
        let upperLidPivot = SCNNode()
        socketNode.addChildNode(upperLidPivot)

        let upperShell = buildSphericalShellGeometry(
            radius: eyeR * 1.055,
            azMinDeg: -72.0,
            azMaxDeg: 72.0,
            elMinDeg: 0.0,
            elMaxDeg: 72.0,
            segsAz: 18,
            segsEl: 8
        )
        upperShell.firstMaterial = lidSkinMat
        let upperShellNode = SCNNode(geometry: upperShell)
        upperLidPivot.addChildNode(upperShellNode)

        // Curved dark upper eyelash strip riding cleanly along the leading edge of the upper lid
        let lashThickness = isSari ? 0.175 * s : 0.115 * s
        var lashPts: [Vec3D] = []
        var lashRads: [Double] = []
        let lashSamples = 11
        for k in 0..<lashSamples {
            let u = Double(k) / Double(lashSamples - 1)
            let az = lerp(-56.0, 56.0, u) * Double.pi / 180.0
            // Slight outer corner wing flick on Sari's lashes
            let isOuter = (side > 0 ? u : (1.0 - u))
            let wingLift = isSari ? (pow(max(0.0, isOuter - 0.55) / 0.45, 2.0) * 0.26 * s) : 0.0
            let lr = eyeR * 1.08
            lashPts.append(Vec3D(x: sin(az) * lr, y: wingLift, z: cos(az) * lr))
            let taper = sin(u * Double.pi) * 0.65 + 0.35 + (isSari ? isOuter * 0.28 : 0.0)
            lashRads.append(lashThickness * taper)
        }
        let lashGeo = buildTaperedLockGeometry(points: lashPts, radii: lashRads, flattenZ: 0.55, radialSegments: 6)
        lashGeo.firstMaterial = browMat
        let lashNode = SCNNode(geometry: lashGeo)
        upperLidPivot.addChildNode(lashNode)

        // Animated curved lower eyelid spherical shell
        let lowerLidPivot = SCNNode()
        socketNode.addChildNode(lowerLidPivot)

        let lowerShell = buildSphericalShellGeometry(
            radius: eyeR * 1.045,
            azMinDeg: -70.0,
            azMaxDeg: 70.0,
            elMinDeg: -58.0,
            elMaxDeg: 0.0,
            segsAz: 16,
            segsEl: 6
        )
        lowerShell.firstMaterial = lidSkinMat
        let lowerShellNode = SCNNode(geometry: lowerShell)
        lowerLidPivot.addChildNode(lowerShellNode)

        return EyeRig(
            socketNode: socketNode,
            gazePivot: gazePivot,
            upperLidPivot: upperLidPivot,
            lowerLidPivot: lowerLidPivot
        )
    }

    private static func buildEyebrow(
        side: Double,
        isSari: Bool,
        scale s: Double,
        position: SCNVector3,
        browMat: SCNMaterial
    ) -> SCNNode {
        let pivot = SCNNode()
        pivot.position = position

        // Curved organic eyebrow arching naturally across the brow ridge in XZ & XY
        let baseThick = (isSari ? 0.28 : 0.40) * s
        let pts: [Vec3D] = [
            Vec3D(x: -side * 1.65 * s, y: -0.10 * s, z: 0.62 * s),                     // inner start
            Vec3D(x: -side * 0.80 * s, y: (isSari ? 0.14 : 0.10) * s, z: 0.44 * s),    // inner-mid
            Vec3D(x: side * 0.15 * s, y: (isSari ? 0.28 : 0.20) * s, z: 0.12 * s),     // arch peak
            Vec3D(x: side * 1.05 * s, y: (isSari ? 0.10 : 0.08) * s, z: -0.36 * s),    // outer descend
            Vec3D(x: side * 1.82 * s, y: (isSari ? -0.26 : -0.18) * s, z: -1.05 * s)   // outer tail
        ]
        let rads: [Double] = isSari
            ? [baseThick * 0.92, baseThick * 1.08, baseThick * 0.96, baseThick * 0.68, baseThick * 0.30]
            : [baseThick * 1.05, baseThick * 1.15, baseThick * 1.08, baseThick * 0.84, baseThick * 0.42]

        let browGeo = buildTaperedLockGeometry(points: pts, radii: rads, flattenZ: 0.58, radialSegments: 8)
        browGeo.firstMaterial = browMat
        let browNode = SCNNode(geometry: browGeo)
        pivot.addChildNode(browNode)

        return pivot
    }

    private static func buildMouth(
        isSari: Bool,
        scale s: Double,
        lipMat: SCNMaterial,
        parent: SCNNode
    ) -> (interior: SCNNode, teeth: SCNNode, upperLip: SCNNode, lowerLip: SCNNode, leftCorner: SCNNode, rightCorner: SCNNode) {
        // Warm dark plum-brown oral interior cavity
        let interiorGeo = SCNSphere(radius: CGFloat((isSari ? 1.52 : 1.62) * s))
        interiorGeo.segmentCount = 16
        interiorGeo.firstMaterial = makeMatteMaterial(
            color: NSColor(red: 0.17, green: 0.07, blue: 0.07, alpha: 1.0),
            roughness: 0.85
        )
        let interiorNode = SCNNode(geometry: interiorGeo)
        interiorNode.scale = v3(1.0, 0.42, 0.30)
        interiorNode.isHidden = true
        parent.addChildNode(interiorNode)

        // Subtle pearly ivory upper teeth curve (peeks gently during warm smiles & speech)
        let teethMat = SCNMaterial()
        teethMat.lightingModel = .physicallyBased
        teethMat.diffuse.contents = NSColor(red: 0.95, green: 0.93, blue: 0.88, alpha: 1.0)
        teethMat.roughness.contents = 0.22
        let teethGeo = SCNCapsule(capRadius: CGFloat(0.24 * s), height: CGFloat((isSari ? 2.15 : 2.30) * s))
        teethGeo.radialSegmentCount = 14
        teethGeo.firstMaterial = teethMat
        let teethNode = SCNNode(geometry: teethGeo)
        teethNode.eulerAngles = SCNVector3(0, 0, CGFloat(Double.pi * 0.5))
        teethNode.scale = v3(1.0, 1.0, 0.45)
        teethNode.isHidden = true
        parent.addChildNode(teethNode)

        // Soft curved sculpted upper lip (curved tube hugging cheek contour with Cupid's bow center)
        let lipW = isSari ? 2.10 : 2.28
        let upPts: [Vec3D] = [
            Vec3D(x: -lipW * s, y: -0.26 * s, z: -1.05 * s),
            Vec3D(x: -lipW * 0.52 * s, y: 0.02 * s, z: -0.24 * s),
            Vec3D(x: 0.0, y: 0.08 * s, z: 0.14 * s),
            Vec3D(x: lipW * 0.52 * s, y: 0.02 * s, z: -0.24 * s),
            Vec3D(x: lipW * s, y: -0.26 * s, z: -1.05 * s)
        ]
        let upThick = (isSari ? 0.34 : 0.30) * s
        let upRads = [upThick * 0.40, upThick * 0.92, upThick * 1.02, upThick * 0.92, upThick * 0.40]
        let upperLipGeo = buildTaperedLockGeometry(points: upPts, radii: upRads, flattenZ: 0.72, radialSegments: 8)
        upperLipGeo.firstMaterial = lipMat
        let upperLipNode = SCNNode(geometry: upperLipGeo)
        parent.addChildNode(upperLipNode)

        // Fuller soft curved lower lip cushion
        let loPts: [Vec3D] = [
            Vec3D(x: -lipW * 0.92 * s, y: 0.08 * s, z: -0.98 * s),
            Vec3D(x: -lipW * 0.46 * s, y: -0.14 * s, z: -0.18 * s),
            Vec3D(x: 0.0, y: -0.20 * s, z: 0.14 * s),
            Vec3D(x: lipW * 0.46 * s, y: -0.14 * s, z: -0.18 * s),
            Vec3D(x: lipW * 0.92 * s, y: 0.08 * s, z: -0.98 * s)
        ]
        let loThick = (isSari ? 0.42 : 0.36) * s
        let loRads = [loThick * 0.36, loThick * 0.94, loThick * 1.08, loThick * 0.94, loThick * 0.36]
        let lowerLipGeo = buildTaperedLockGeometry(points: loPts, radii: loRads, flattenZ: 0.76, radialSegments: 8)
        lowerLipGeo.firstMaterial = lipMat
        let lowerLipNode = SCNNode(geometry: lowerLipGeo)
        parent.addChildNode(lowerLipNode)

        // Expressive mouth corner smile wings
        let cornerGeo = SCNSphere(radius: CGFloat(0.28 * s))
        cornerGeo.segmentCount = 12
        cornerGeo.firstMaterial = lipMat
        let lCorner = SCNNode(geometry: cornerGeo)
        lCorner.scale = v3(1.35, 0.52, 0.55)
        let rCorner = SCNNode(geometry: cornerGeo)
        rCorner.scale = v3(1.35, 0.52, 0.55)
        parent.addChildNode(lCorner)
        parent.addChildNode(rCorner)

        return (interiorNode, teethNode, upperLipNode, lowerLipNode, lCorner, rCorner)
    }

    // MARK: - Stylized Layered 3D Hair Builders

    private static func buildSariHair(
        scale s: Double,
        offset fo: Vec3D,
        hairMat: SCNMaterial,
        accentMat: SCNMaterial,
        parent: SCNNode
    ) -> SCNNode {
        let hairGroup = SCNNode()
        hairGroup.name = "SariHair"
        parent.addChildNode(hairGroup)

        func pH(_ cx: Double, _ cy: Double, _ cz: Double) -> Vec3D {
            Vec3D(x: cx * s + fo.x, y: cy * s + fo.y, z: cz * s + fo.z)
        }

        // 1. Smooth parted scalp cap strictly behind facial plane (z_front <= +2.2) & above hairline (y >= +5.5)
        let crownBack = SCNSphere(radius: CGFloat(8.3 * s))
        crownBack.segmentCount = 28
        crownBack.firstMaterial = hairMat
        let crownBackNode = SCNNode(geometry: crownBack)
        crownBackNode.scale = v3(1.00, 0.96, 0.92)
        crownBackNode.position = pH(0.0, 4.0, -5.4).scn
        hairGroup.addChildNode(crownBackNode)

        // Left crown wave lobe (strictly above eyebrows y >= 5.5, slight off-center part)
        let leftLobe = SCNSphere(radius: CGFloat(4.8 * s))
        leftLobe.segmentCount = 24
        leftLobe.firstMaterial = hairMat
        let leftLobeNode = SCNNode(geometry: leftLobe)
        leftLobeNode.scale = v3(1.12, 0.65, 0.96)
        leftLobeNode.position = pH(2.4, 8.6, -1.2).scn
        leftLobeNode.eulerAngles = SCNVector3(CGFloat(0.08), 0, CGFloat(-0.18))
        hairGroup.addChildNode(leftLobeNode)

        // Right crown wave lobe (strictly above eyebrows y >= 5.5)
        let rightLobe = SCNSphere(radius: CGFloat(4.6 * s))
        rightLobe.segmentCount = 24
        rightLobe.firstMaterial = hairMat
        let rightLobeNode = SCNNode(geometry: rightLobe)
        rightLobeNode.scale = v3(1.08, 0.64, 0.95)
        rightLobeNode.position = pH(-2.5, 8.4, -1.3).scn
        rightLobeNode.eulerAngles = SCNVector3(CGFloat(0.08), 0, CGFloat(0.20))
        hairGroup.addChildNode(rightLobeNode)

        // Smooth lower nape gather volume strictly behind jaw/neck (z_front <= 0.0)
        let napeGeo = SCNSphere(radius: CGFloat(6.9 * s))
        napeGeo.segmentCount = 22
        napeGeo.firstMaterial = hairMat
        let napeNode = SCNNode(geometry: napeGeo)
        napeNode.scale = v3(0.92, 0.84, 0.92)
        napeNode.position = pH(0.0, -2.5, -6.4).scn
        hairGroup.addChildNode(napeNode)

        // 2. Layered sweeping side waves arching strictly above forehead (y >= 7.8) & outside temples (|x| >= 6.4)
        for side in [-1.0, 1.0] {
            let sweepOffset = side > 0 ? 0.35 : -0.25
            // Primary front-sweeping wave lock (cleanly frames forehead hairline without dipping near brows/eyes)
            let wave1Pts = [
                pH(-0.9, 9.5, 3.2),
                pH(side * (3.0 + sweepOffset), 9.1, 4.0),
                pH(side * 6.8, 7.2, 2.3),
                pH(side * 8.4, 3.4, -0.4),
                pH(side * 8.1, -0.8, -3.8),
                pH(side * 4.5, -3.7, -8.7),
                pH(side * 1.1, -4.5, -11.3)
            ]
            let wave1Rads = [1.15 * s, 1.45 * s, 1.55 * s, 1.50 * s, 1.50 * s, 1.35 * s, 0.90 * s]
            let wave1Geo = buildTaperedLockGeometry(points: wave1Pts, radii: wave1Rads, flattenZ: 0.54, radialSegments: 10)
            wave1Geo.firstMaterial = hairMat
            hairGroup.addChildNode(SCNNode(geometry: wave1Geo))

            // Secondary upper crown-temple volume wave
            let wave2Pts = [
                pH(side * 0.5, 10.2, 1.0),
                pH(side * 4.6, 9.2, 1.0),
                pH(side * 8.2, 5.6, -1.4),
                pH(side * 8.2, 0.9, -4.6),
                pH(side * 5.2, -3.0, -8.9),
                pH(side * 1.3, -4.3, -11.2)
            ]
            let wave2Rads = [1.45 * s, 1.85 * s, 1.90 * s, 1.80 * s, 1.60 * s, 1.00 * s]
            let wave2Geo = buildTaperedLockGeometry(points: wave2Pts, radii: wave2Rads, flattenZ: 0.58, radialSegments: 10)
            wave2Geo.firstMaterial = accentMat
            hairGroup.addChildNode(SCNNode(geometry: wave2Geo))

            // Lower temple/ear-tuck framing lock strictly outside cheeks (|x| >= 6.6)
            let wave3Pts = [
                pH(side * 6.6, 6.4, 2.0),
                pH(side * 8.1, 2.9, 0.4),
                pH(side * 8.1, -0.6, -1.8),
                pH(side * 6.4, -3.5, -6.0),
                pH(side * 1.8, -4.6, -10.8)
            ]
            let wave3Rads = [0.85 * s, 1.10 * s, 1.15 * s, 1.15 * s, 0.80 * s]
            let wave3Geo = buildTaperedLockGeometry(points: wave3Pts, radii: wave3Rads, flattenZ: 0.56, radialSegments: 8)
            wave3Geo.firstMaterial = hairMat
            hairGroup.addChildNode(SCNNode(geometry: wave3Geo))
        }

        // 3. Two delicate curved wispy loose hair strands draping gently along outer temples/cheeks (|x| >= 6.4)
        let leftWispPts = [
            pH(6.4, 6.6, 2.5),
            pH(7.4, 3.8, 2.2),
            pH(7.6, 0.8, 1.8),
            pH(6.9, -2.1, 1.8),
            pH(6.3, -4.1, 2.1)
        ]
        let leftWispRads = [0.42 * s, 0.38 * s, 0.32 * s, 0.22 * s, 0.08 * s]
        let leftWispGeo = buildTaperedLockGeometry(points: leftWispPts, radii: leftWispRads, flattenZ: 0.50, radialSegments: 7)
        leftWispGeo.firstMaterial = hairMat
        hairGroup.addChildNode(SCNNode(geometry: leftWispGeo))

        let rightWispPts = [
            pH(-6.2, 6.8, 2.7),
            pH(-7.2, 4.0, 2.3),
            pH(-7.5, 1.2, 1.9),
            pH(-6.8, -1.5, 1.9),
            pH(-6.2, -3.3, 2.2)
        ]
        let rightWispRads = [0.40 * s, 0.36 * s, 0.30 * s, 0.20 * s, 0.08 * s]
        let rightWispGeo = buildTaperedLockGeometry(points: rightWispPts, radii: rightWispRads, flattenZ: 0.50, radialSegments: 7)
        rightWispGeo.firstMaterial = accentMat
        hairGroup.addChildNode(SCNNode(geometry: rightWispGeo))

        // 4. Cute dark hair tie band at nape
        let tiePos = pH(0.0, -4.4, -11.4)
        let tieGeo = SCNTorus(ringRadius: CGFloat(1.95 * s), pipeRadius: CGFloat(0.62 * s))
        tieGeo.ringSegmentCount = 20
        tieGeo.pipeSegmentCount = 12
        tieGeo.firstMaterial = makeMatteMaterial(
            color: NSColor(red: 0.14, green: 0.16, blue: 0.21, alpha: 1.0),
            roughness: 0.84
        )
        let tieNode = SCNNode(geometry: tieGeo)
        tieNode.position = tiePos.scn
        tieNode.eulerAngles = SCNVector3(CGFloat(0.92), 0, 0)
        hairGroup.addChildNode(tieNode)

        // 5. Multi-lock softly tapering low ponytail anchored at hair tie
        let ponytailPivot = SCNNode()
        ponytailPivot.position = tiePos.scn
        hairGroup.addChildNode(ponytailPivot)

        // Core central flowing ponytail locks + 6 overlapping wavy layered outer locks
        struct PonyLockSpec {
            let ox: Double
            let oz: Double
            let spreadX: Double
            let backZ: Double
            let lengthY: Double
            let radius: Double
            let waveAmp: Double
            let useAccent: Bool
        }

        let lockSpecs: [PonyLockSpec] = [
            PonyLockSpec(ox: 0.0,  oz: 0.0,  spreadX: 0.0,  backZ: -4.2, lengthY: -17.5, radius: 2.55, waveAmp: 0.7,  useAccent: false),
            PonyLockSpec(ox: 1.1,  oz: 0.3,  spreadX: 2.6,  backZ: -3.2, lengthY: -16.0, radius: 1.85, waveAmp: 1.1,  useAccent: true),
            PonyLockSpec(ox: -1.1, oz: 0.3,  spreadX: -2.6, backZ: -3.2, lengthY: -16.2, radius: 1.85, waveAmp: -1.0, useAccent: false),
            PonyLockSpec(ox: 0.7,  oz: -0.9, spreadX: 1.7,  backZ: -5.4, lengthY: -17.0, radius: 1.75, waveAmp: -0.8, useAccent: false),
            PonyLockSpec(ox: -0.7, oz: -0.9, spreadX: -1.7, backZ: -5.4, lengthY: -16.6, radius: 1.75, waveAmp: 0.9,  useAccent: true),
            PonyLockSpec(ox: 1.4,  oz: -0.4, spreadX: 3.3,  backZ: -4.0, lengthY: -13.6, radius: 1.40, waveAmp: 1.3,  useAccent: false),
            PonyLockSpec(ox: -1.4, oz: -0.4, spreadX: -3.2, backZ: -3.8, lengthY: -14.0, radius: 1.40, waveAmp: -1.2, useAccent: true)
        ]

        for spec in lockSpecs {
            let pts: [Vec3D] = [
                Vec3D(x: spec.ox * 0.45 * s, y: 0.2 * s, z: spec.oz * 0.45 * s),
                Vec3D(x: (spec.ox + spec.spreadX * 0.55) * s, y: spec.lengthY * 0.22 * s, z: (spec.backZ * 0.65) * s),
                Vec3D(x: (spec.spreadX + spec.waveAmp * 0.65) * s, y: spec.lengthY * 0.50 * s, z: (spec.backZ * 1.05) * s),
                Vec3D(x: (spec.spreadX * 0.85 - spec.waveAmp * 0.75) * s, y: spec.lengthY * 0.78 * s, z: (spec.backZ * 0.92) * s),
                Vec3D(x: (spec.spreadX * 0.45 + spec.waveAmp * 0.35) * s, y: spec.lengthY * s, z: (spec.backZ * 0.68) * s)
            ]
            let rads: [Double] = [
                spec.radius * 0.55 * s,
                spec.radius * 1.05 * s,
                spec.radius * 0.98 * s,
                spec.radius * 0.60 * s,
                spec.radius * 0.16 * s
            ]
            let geo = buildTaperedLockGeometry(points: pts, radii: rads, flattenZ: 0.72, radialSegments: 8)
            geo.firstMaterial = spec.useAccent ? accentMat : hairMat
            ponytailPivot.addChildNode(SCNNode(geometry: geo))
        }

        return ponytailPivot
    }

    private static func buildBimaCurlyHair(
        scale s: Double,
        offset fo: Vec3D,
        hairMat: SCNMaterial,
        accentMat: SCNMaterial,
        parent: SCNNode
    ) {
        let hairGroup = SCNNode()
        hairGroup.name = "BimaCurlyHair"
        parent.addChildNode(hairGroup)

        func pH(_ cx: Double, _ cy: Double, _ cz: Double) -> Vec3D {
            Vec3D(x: cx * s + fo.x, y: cy * s + fo.y, z: cz * s + fo.z)
        }

        // 1. Smooth base short-hair scalp cap strictly behind facial plane (z_front <= +2.18)
        let baseCap = SCNSphere(radius: CGFloat(8.2 * s))
        baseCap.segmentCount = 26
        baseCap.firstMaterial = hairMat
        let baseCapNode = SCNNode(geometry: baseCap)
        baseCapNode.scale = v3(0.99, 0.96, 0.90)
        baseCapNode.position = pH(0.0, 4.3, -5.2).scn
        hairGroup.addChildNode(baseCapNode)

        // Tapered back nape base strictly behind jaw & neck
        let napeBase = SCNSphere(radius: CGFloat(6.5 * s))
        napeBase.segmentCount = 20
        napeBase.firstMaterial = hairMat
        let napeNode = SCNNode(geometry: napeBase)
        napeNode.scale = v3(0.92, 0.88, 0.86)
        napeNode.position = pH(0.0, -2.0, -6.6).scn
        hairGroup.addChildNode(napeNode)

        // Neat tapered sideburns in front of both ears
        for side in [-1.0, 1.0] {
            let sbGeo = SCNCapsule(capRadius: CGFloat(0.68 * s), height: CGFloat(4.0 * s))
            sbGeo.radialSegmentCount = 10
            sbGeo.firstMaterial = hairMat
            let sbNode = SCNNode(geometry: sbGeo)
            sbNode.scale = v3(0.55, 1.0, 1.00)
            sbNode.position = pH(side * 7.65, 2.1, -1.15).scn
            sbNode.eulerAngles = SCNVector3(CGFloat(0.18), 0, CGFloat(side * 0.08))
            hairGroup.addChildNode(sbNode)
        }

        // 2. 34 overlapping varied sculpted curl puffs creating authentic messy short Indonesian curly hair
        struct CurlSpec {
            let x: Double; let y: Double; let z: Double
            let r: Double
            let sx: Double; let sy: Double; let sz: Double
            let rx: Double; let ry: Double; let rz: Double
            let accent: Bool
        }

        let curls: [CurlSpec] = [
            // Tousled forehead fringe curls strictly ABOVE Bima's eyebrows & left-brow mole (y >= 8.3, r <= 2.05)
            CurlSpec(x: -2.8, y: 9.0,  z: 4.1,  r: 2.00, sx: 1.12, sy: 0.82, sz: 0.92, rx: 0.2,  ry: 0.3,  rz: 0.25, accent: false),
            CurlSpec(x: -0.3, y: 9.3,  z: 4.5,  r: 2.05, sx: 1.14, sy: 0.80, sz: 0.90, rx: 0.25, ry: -0.2, rz: -0.15, accent: true),
            CurlSpec(x: 2.3,  y: 9.1,  z: 4.2,  r: 2.00, sx: 1.10, sy: 0.82, sz: 0.92, rx: 0.18, ry: -0.35, rz: -0.22, accent: false),
            CurlSpec(x: 4.9,  y: 8.4,  z: 2.8,  r: 1.95, sx: 1.04, sy: 0.85, sz: 0.95, rx: 0.12, ry: -0.45, rz: -0.28, accent: true),
            CurlSpec(x: -5.0, y: 8.3,  z: 2.7,  r: 1.95, sx: 1.04, sy: 0.85, sz: 0.95, rx: 0.15, ry: 0.45,  rz: 0.28, accent: false),

            // Upper front-crown lush curly volume
            CurlSpec(x: -4.2, y: 10.4, z: 1.8,  r: 2.65, sx: 1.12, sy: 0.92, sz: 1.05, rx: 0.1,  ry: 0.4,  rz: 0.2, accent: true),
            CurlSpec(x: -1.4, y: 11.2, z: 2.2,  r: 2.85, sx: 1.18, sy: 0.90, sz: 1.05, rx: -0.1, ry: 0.2,  rz: 0.1, accent: false),
            CurlSpec(x: 1.7,  y: 11.3, z: 2.0,  r: 2.80, sx: 1.15, sy: 0.92, sz: 1.04, rx: 0.12, ry: -0.25, rz: -0.15, accent: true),
            CurlSpec(x: 4.5,  y: 10.2, z: 1.4,  r: 2.60, sx: 1.08, sy: 0.94, sz: 1.05, rx: 0.08, ry: -0.4,  rz: -0.22, accent: false),

            // Top & mid-crown curls (giving lively silhouette peaks!)
            CurlSpec(x: -5.6, y: 9.2,  z: -1.4, r: 2.70, sx: 1.05, sy: 0.98, sz: 1.12, rx: 0.2,  ry: 0.5,  rz: 0.3, accent: false),
            CurlSpec(x: -2.6, y: 11.6, z: -0.9, r: 3.05, sx: 1.16, sy: 0.94, sz: 1.14, rx: -0.15, ry: 0.3, rz: 0.12, accent: true),
            CurlSpec(x: 0.5,  y: 12.0, z: -1.2, r: 3.15, sx: 1.18, sy: 0.92, sz: 1.16, rx: 0.10, ry: -0.15, rz: -0.1, accent: false),
            CurlSpec(x: 3.4,  y: 11.3, z: -1.1, r: 2.95, sx: 1.12, sy: 0.96, sz: 1.10, rx: -0.12, ry: -0.35, rz: -0.2, accent: true),
            CurlSpec(x: 5.9,  y: 9.1,  z: -1.6, r: 2.65, sx: 1.02, sy: 0.98, sz: 1.12, rx: 0.18, ry: -0.5, rz: -0.3, accent: false),

            // Rear crown curls
            CurlSpec(x: -4.8, y: 9.6,  z: -5.2, r: 2.80, sx: 1.10, sy: 0.96, sz: 1.12, rx: -0.22, ry: 0.4, rz: 0.2, accent: true),
            CurlSpec(x: -1.8, y: 11.0, z: -5.0, r: 3.00, sx: 1.15, sy: 0.95, sz: 1.12, rx: -0.25, ry: 0.2, rz: 0.1, accent: false),
            CurlSpec(x: 1.6,  y: 11.0, z: -5.1, r: 3.05, sx: 1.14, sy: 0.94, sz: 1.15, rx: -0.20, ry: -0.2, rz: -0.12, accent: true),
            CurlSpec(x: 4.8,  y: 9.5,  z: -5.3, r: 2.75, sx: 1.08, sy: 0.96, sz: 1.10, rx: -0.22, ry: -0.4, rz: -0.22, accent: false),

            // Left & right temple/side curls wrapping cleanly above ears without crowding brows
            CurlSpec(x: 7.6,  y: 6.7,  z: -0.2, r: 2.05, sx: 0.92, sy: 1.04, sz: 1.04, rx: 0.1,  ry: -0.3, rz: -0.25, accent: true),
            CurlSpec(x: 7.8,  y: 5.8,  z: -2.8, r: 2.35, sx: 0.90, sy: 1.06, sz: 1.10, rx: -0.1, ry: -0.2, rz: -0.2, accent: false),
            CurlSpec(x: 7.2,  y: 3.2,  z: -4.6, r: 2.25, sx: 0.92, sy: 1.04, sz: 1.06, rx: -0.15, ry: -0.4, rz: -0.15, accent: true),
            CurlSpec(x: -7.6, y: 6.7,  z: -0.2, r: 2.05, sx: 0.92, sy: 1.04, sz: 1.04, rx: 0.1,  ry: 0.3,  rz: 0.25, accent: false),
            CurlSpec(x: -7.8, y: 5.8,  z: -2.8, r: 2.35, sx: 0.90, sy: 1.06, sz: 1.10, rx: -0.1, ry: 0.2,  rz: 0.2, accent: true),
            CurlSpec(x: -7.2, y: 3.2,  z: -4.6, r: 2.25, sx: 0.92, sy: 1.04, sz: 1.06, rx: -0.15, ry: 0.4, rz: 0.15, accent: false),

            // Back occiput & lower-back curly clusters
            CurlSpec(x: -5.4, y: 6.4,  z: -8.2, r: 2.65, sx: 1.08, sy: 1.02, sz: 1.04, rx: -0.3, ry: 0.35, rz: 0.15, accent: false),
            CurlSpec(x: -2.0, y: 7.6,  z: -9.2, r: 2.85, sx: 1.15, sy: 1.02, sz: 1.05, rx: -0.35, ry: 0.15, rz: 0.08, accent: true),
            CurlSpec(x: 1.9,  y: 7.5,  z: -9.3, r: 2.85, sx: 1.15, sy: 1.00, sz: 1.06, rx: -0.35, ry: -0.15, rz: -0.08, accent: false),
            CurlSpec(x: 5.3,  y: 6.3,  z: -8.2, r: 2.65, sx: 1.08, sy: 1.02, sz: 1.04, rx: -0.3, ry: -0.35, rz: -0.15, accent: true),

            CurlSpec(x: -4.2, y: 2.8,  z: -9.8, r: 2.55, sx: 1.06, sy: 1.05, sz: 0.98, rx: -0.2, ry: 0.3, rz: 0.12, accent: true),
            CurlSpec(x: -0.9, y: 3.4,  z: -10.8, r: 2.75, sx: 1.14, sy: 1.04, sz: 0.96, rx: -0.15, ry: 0.1, rz: 0.05, accent: false),
            CurlSpec(x: 2.6,  y: 3.1,  z: -10.4, r: 2.65, sx: 1.12, sy: 1.04, sz: 0.98, rx: -0.18, ry: -0.2, rz: -0.08, accent: true),
            CurlSpec(x: -3.2, y: -0.8, z: -9.4, r: 2.20, sx: 1.04, sy: 0.96, sz: 0.92, rx: 0.1, ry: 0.25, rz: 0.1, accent: false),
            CurlSpec(x: 0.1,  y: -1.1, z: -10.0, r: 2.35, sx: 1.12, sy: 0.95, sz: 0.90, rx: 0.12, ry: 0.0, rz: 0.0, accent: true),
            CurlSpec(x: 3.3,  y: -0.8, z: -9.4, r: 2.20, sx: 1.04, sy: 0.96, sz: 0.92, rx: 0.1, ry: -0.25, rz: -0.1, accent: false)
        ]

        // Share two smooth sphere geometries (zero redundant geometry allocation!)
        let curlGeoMain = SCNSphere(radius: 1.0)
        curlGeoMain.segmentCount = 16
        curlGeoMain.firstMaterial = hairMat
        let curlGeoAccent = SCNSphere(radius: 1.0)
        curlGeoAccent.segmentCount = 16
        curlGeoAccent.firstMaterial = accentMat

        for c in curls {
            let n = SCNNode(geometry: c.accent ? curlGeoAccent : curlGeoMain)
            n.position = pH(c.x, c.y, c.z).scn
            n.scale = v3(c.r * c.sx * s, c.r * c.sy * s, c.r * c.sz * s)
            n.eulerAngles = SCNVector3(CGFloat(c.rx), CGFloat(c.ry), CGFloat(c.rz))
            hairGroup.addChildNode(n)
        }

        // 3 sculpted messy curly front lock accents dancing strictly along upper hairline (y >= 8.0, zero brow/mole overlap)
        let fringeLocks: [([Vec3D], [Double], Bool)] = [
            (
                [pH(-1.4, 10.1, 3.8), pH(-0.5, 9.0, 4.9), pH(0.8, 8.2, 4.9), pH(1.7, 8.5, 4.3)],
                [0.85 * s, 0.78 * s, 0.56 * s, 0.24 * s],
                false
            ),
            (
                [pH(-3.6, 9.6, 3.2), pH(-3.1, 8.6, 4.2), pH(-2.1, 8.1, 4.5)],
                [0.80 * s, 0.68 * s, 0.26 * s],
                true
            ),
            (
                [pH(2.8, 9.7, 3.4), pH(3.6, 8.8, 4.0), pH(4.4, 8.1, 3.5)],
                [0.78 * s, 0.66 * s, 0.25 * s],
                false
            )
        ]
        for (pts, rads, useAccent) in fringeLocks {
            let lockGeo = buildTaperedLockGeometry(points: pts, radii: rads, flattenZ: 0.78, radialSegments: 7)
            lockGeo.firstMaterial = useAccent ? accentMat : hairMat
            hairGroup.addChildNode(SCNNode(geometry: lockGeo))
        }
    }

    // MARK: - Torso, Shirt, Apron, Patch & Pocket Builders

    private static func buildSculptedShirtTorso(
        parent: SCNNode,
        isSari: Bool,
        prop: Proportions,
        shirtMat: SCNMaterial,
        skinMat: SCNMaterial,
        buttonMat: SCNMaterial
    ) {
        let shRelY = prop.shoulderY - prop.waistY

        // 1. Custom sculpted shirt torso loft (soft natural Pixar silhouette)
        let rings: [(y: Double, rx: Double, rzFront: Double, rzBack: Double, zShift: Double)]
        if isSari {
            rings = [
                (y: -0.145, rx: 0.148, rzFront: 0.102, rzBack: 0.106, zShift: -0.004), // shirt hem over hips
                (y: -0.075, rx: 0.134, rzFront: 0.094, rzBack: 0.094, zShift: -0.002),
                (y:  0.000, rx: 0.118, rzFront: 0.086, rzBack: 0.084, zShift:  0.000), // tapered waist
                (y:  0.085, rx: 0.128, rzFront: 0.096, rzBack: 0.088, zShift:  0.002),
                (y:  0.175, rx: 0.146, rzFront: 0.118, rzBack: 0.094, zShift:  0.006), // softly sculpted chest
                (y:  0.245, rx: 0.156, rzFront: 0.114, rzBack: 0.094, zShift:  0.004),
                (y:  0.315, rx: 0.168, rzFront: 0.096, rzBack: 0.088, zShift:  0.000), // shoulder line
                (y:  0.362, rx: 0.142, rzFront: 0.078, rzBack: 0.076, zShift: -0.002), // trapezius slope
                (y:  0.392, rx: 0.068, rzFront: 0.062, rzBack: 0.062, zShift: -0.004)  // collar base
            ]
        } else {
            rings = [
                (y: -0.155, rx: 0.156, rzFront: 0.106, rzBack: 0.104, zShift: -0.002), // shirt hem
                (y: -0.075, rx: 0.148, rzFront: 0.102, rzBack: 0.098, zShift:  0.000),
                (y:  0.000, rx: 0.144, rzFront: 0.100, rzBack: 0.096, zShift:  0.002), // relaxed waist
                (y:  0.095, rx: 0.158, rzFront: 0.112, rzBack: 0.102, zShift:  0.004),
                (y:  0.195, rx: 0.178, rzFront: 0.124, rzBack: 0.108, zShift:  0.006), // athletic chest
                (y:  0.285, rx: 0.194, rzFront: 0.118, rzBack: 0.106, zShift:  0.004),
                (y:  0.355, rx: 0.198, rzFront: 0.102, rzBack: 0.096, zShift:  0.000), // broad shoulders
                (y:  0.395, rx: 0.162, rzFront: 0.084, rzBack: 0.082, zShift: -0.002), // trapezius slope
                (y:  0.422, rx: 0.078, rzFront: 0.070, rzBack: 0.068, zShift: -0.004)  // collar base
            ]
        }

        let torsoGeo = buildSculptedTorsoGeometry(rings: rings, radialSegments: 28)
        torsoGeo.firstMaterial = shirtMat
        let torsoNode = SCNNode(geometry: torsoGeo)
        parent.addChildNode(torsoNode)

        // 2. Open V-neck skin triangle peeking neatly between folded collar wings
        let vNeckGeo = SCNPyramid(width: CGFloat(isSari ? 0.056 : 0.068), height: CGFloat(isSari ? 0.072 : 0.078), length: 0.014)
        vNeckGeo.firstMaterial = skinMat
        let vNeckNode = SCNNode(geometry: vNeckGeo)
        vNeckNode.eulerAngles = SCNVector3(CGFloat(Double.pi), 0, 0)
        vNeckNode.position = v3(0, shRelY + 0.036, isSari ? 0.068 : 0.076)
        parent.addChildNode(vNeckNode)

        // 3. Crisp folded button-up shirt collar (back stand + left/right folded collar lapels)
        let collarStand = SCNTorus(ringRadius: CGFloat(isSari ? 0.062 : 0.073), pipeRadius: CGFloat(isSari ? 0.015 : 0.017))
        collarStand.ringSegmentCount = 24
        collarStand.pipeSegmentCount = 10
        collarStand.firstMaterial = shirtMat
        let standNode = SCNNode(geometry: collarStand)
        standNode.scale = v3(1.06, 1.35, 1.02)
        standNode.position = v3(0, shRelY + 0.038, -0.004)
        parent.addChildNode(standNode)

        for side in [-1.0, 1.0] {
            let flapGeo = SCNBox(
                width: CGFloat(isSari ? 0.054 : 0.062),
                height: CGFloat(isSari ? 0.038 : 0.042),
                length: 0.009,
                chamferRadius: 0.004
            )
            flapGeo.firstMaterial = shirtMat
            let flap = SCNNode(geometry: flapGeo)
            flap.position = v3(
                side * (isSari ? 0.044 : 0.052),
                shRelY + (isSari ? 0.022 : 0.024),
                isSari ? 0.058 : 0.068
            )
            flap.eulerAngles = SCNVector3(
                CGFloat(-0.32),
                CGFloat(side * 0.42),
                CGFloat(-side * 0.48)
            )
            parent.addChildNode(flap)
        }

        // 4. Center front button placket + 5 tiny sculpted shirt buttons
        let placketProfiles: [(y: Double, halfWidthDeg: Double, rx: Double, rz: Double, zShift: Double)] = isSari
            ? [
                (y: -0.135, halfWidthDeg: 5.5, rx: 0.151, rz: 0.105, zShift: -0.004),
                (y:  0.000, halfWidthDeg: 6.5, rx: 0.121, rz: 0.089, zShift:  0.000),
                (y:  0.175, halfWidthDeg: 5.5, rx: 0.149, rz: 0.121, zShift:  0.006),
                (y:  0.295, halfWidthDeg: 5.5, rx: 0.165, rz: 0.102, zShift:  0.002)
            ]
            : [
                (y: -0.145, halfWidthDeg: 5.2, rx: 0.159, rz: 0.109, zShift: -0.002),
                (y:  0.000, halfWidthDeg: 5.8, rx: 0.147, rz: 0.103, zShift:  0.002),
                (y:  0.195, halfWidthDeg: 5.2, rx: 0.181, rz: 0.127, zShift:  0.006),
                (y:  0.320, halfWidthDeg: 5.2, rx: 0.195, rz: 0.111, zShift:  0.002)
            ]
        let placketGeo = buildCurvedFrontSheetGeometry(profiles: placketProfiles, segsArc: 4)
        placketGeo.firstMaterial = shirtMat
        parent.addChildNode(SCNNode(geometry: placketGeo))

        let btnGeo = SCNCylinder(radius: CGFloat(isSari ? 0.0055 : 0.0062), height: 0.0045)
        btnGeo.radialSegmentCount = 12
        btnGeo.firstMaterial = buttonMat
        let btnYs: [(Double, Double)] = isSari
            ? [(-0.08, 0.098), (0.01, 0.091), (0.10, 0.107), (0.19, 0.126), (0.28, 0.111)]
            : [(-0.09, 0.105), (0.01, 0.106), (0.11, 0.120), (0.21, 0.132), (0.31, 0.117)]
        for (by, bz) in btnYs {
            let bNode = SCNNode(geometry: btnGeo)
            bNode.eulerAngles = SCNVector3(CGFloat(Double.pi * 0.5), 0, 0)
            bNode.position = v3(0, by, bz)
            parent.addChildNode(bNode)
        }
    }

    /// Subtle upper-front right-shoulder patch corner (complements the outer sleeve patch so visible in front & 3/4 angles!).
    private static func buildFrontShoulderPatch(prop: Proportions, patchMat: SCNMaterial) -> SCNNode {
        let holder = SCNNode()
        holder.name = "SariFrontShoulderPatch"
        let shY = prop.shoulderY - prop.waistY

        let patchGeo = SCNBox(width: 0.048, height: 0.056, length: 0.006, chamferRadius: 0.0025)
        patchGeo.firstMaterial = patchMat
        let patchNode = SCNNode(geometry: patchGeo)
        // Mounted cleanly on Sari's right front upper shoulder (-X) matching Sebangku-3D.png
        patchNode.position = v3(-0.114, shY - 0.044, 0.074)
        patchNode.eulerAngles = SCNVector3(CGFloat(-0.34), CGFloat(-0.56), CGFloat(-0.18))
        holder.addChildNode(patchNode)

        // Delicate pale hand-stitch border dashes around front shoulder patch
        addPatchStitches(to: patchNode, width: 0.046, height: 0.054, zOffset: 0.0036)
        return holder
    }

    private static func addPatchStitches(to parent: SCNNode, width: Double, height: Double, zOffset: Double) {
        let stitchMat = makeMatteMaterial(
            color: NSColor(red: 0.90, green: 0.78, blue: 0.62, alpha: 1.0),
            roughness: 0.90
        )
        let dashH = SCNBox(width: 0.0045, height: 0.0014, length: 0.0014, chamferRadius: 0.0004)
        dashH.firstMaterial = stitchMat
        let dashV = SCNBox(width: 0.0014, height: 0.0045, length: 0.0014, chamferRadius: 0.0004)
        dashV.firstMaterial = stitchMat

        let halfW = width * 0.45
        let halfH = height * 0.45
        for i in 0..<5 {
            let t = lerp(-halfW + 0.004, halfW - 0.004, Double(i) / 4.0)
            let topD = SCNNode(geometry: dashH)
            topD.position = v3(t, halfH, zOffset)
            parent.addChildNode(topD)
            let botD = SCNNode(geometry: dashH)
            botD.position = v3(t, -halfH, zOffset)
            parent.addChildNode(botD)
        }
        for i in 0..<6 {
            let t = lerp(-halfH + 0.004, halfH - 0.004, Double(i) / 5.0)
            let lD = SCNNode(geometry: dashV)
            lD.position = v3(-halfW, t, zOffset)
            parent.addChildNode(lD)
            let rD = SCNNode(geometry: dashV)
            rD.position = v3(halfW, t, zOffset)
            parent.addChildNode(rD)
        }
    }

    /// Sage-green canvas kiosk apron for Sari (E03 12-weeks-ago flashback, matching Foto-Piket-Lama.png!).
    private static func buildGreenApron(prop: Proportions, textures: TextureBank) -> SCNNode {
        let apronRoot = SCNNode()
        apronRoot.name = "SariGreenApron"

        let apronMat = SCNMaterial()
        apronMat.lightingModel = .physicallyBased
        apronMat.diffuse.contents = textures.clothGreenApron
        apronMat.diffuse.wrapS = .repeat
        apronMat.diffuse.wrapT = .repeat
        apronMat.roughness.contents = 0.90
        apronMat.metalness.contents = 0.0
        apronMat.isDoubleSided = true

        // Sculpted curved front bib + lower waist apron sheet conforming +0.006m outside Sari's shirt
        let bibProfiles: [(y: Double, halfWidthDeg: Double, rx: Double, rz: Double, zShift: Double)] = [
            (y: -0.220, halfWidthDeg: 78.0, rx: 0.160, rz: 0.114, zShift: -0.002),
            (y: -0.120, halfWidthDeg: 72.0, rx: 0.156, rz: 0.110, zShift: -0.002),
            (y:  0.000, halfWidthDeg: 64.0, rx: 0.128, rz: 0.095, zShift:  0.002),
            (y:  0.105, halfWidthDeg: 48.0, rx: 0.138, rz: 0.106, zShift:  0.005),
            (y:  0.195, halfWidthDeg: 42.0, rx: 0.155, rz: 0.126, zShift:  0.008),
            (y:  0.258, halfWidthDeg: 38.0, rx: 0.158, rz: 0.122, zShift:  0.006)
        ]
        let bibGeo = buildCurvedFrontSheetGeometry(profiles: bibProfiles, segsArc: 16)
        bibGeo.firstMaterial = apronMat
        apronRoot.addChildNode(SCNNode(geometry: bibGeo))

        // Two canvas shoulder straps arching smoothly over both shoulders
        let shY = prop.shoulderY - prop.waistY
        for side in [-1.0, 1.0] {
            let strapPts: [Vec3D] = [
                Vec3D(x: side * 0.088, y: 0.252, z: 0.102),
                Vec3D(x: side * 0.096, y: shY + 0.012, z: 0.072),
                Vec3D(x: side * 0.094, y: shY + 0.036, z: 0.004),
                Vec3D(x: side * 0.090, y: shY + 0.010, z: -0.074),
                Vec3D(x: side * 0.076, y: 0.140, z: -0.098),
                Vec3D(x: side * 0.068, y: 0.005, z: -0.090)
            ]
            let strapRads = [0.011, 0.011, 0.011, 0.011, 0.010, 0.009]
            let strapGeo = buildTaperedLockGeometry(points: strapPts, radii: strapRads, flattenZ: 0.28, radialSegments: 6)
            strapGeo.firstMaterial = apronMat
            apronRoot.addChildNode(SCNNode(geometry: strapGeo))
        }

        // Canvas waist tie wrap
        let tieGeo = SCNTorus(ringRadius: 0.126, pipeRadius: 0.008)
        tieGeo.ringSegmentCount = 24
        tieGeo.pipeSegmentCount = 8
        tieGeo.firstMaterial = apronMat
        let tieNode = SCNNode(geometry: tieGeo)
        tieNode.scale = v3(1.04, 1.15, 0.78)
        tieNode.position = v3(0, -0.005, 0.002)
        apronRoot.addChildNode(tieNode)

        // Small shiny antique brass round pin on right upper bib corner (-X, exact match to Foto-Piket-Lama.png!)
        let brassMat = SCNMaterial()
        brassMat.lightingModel = .physicallyBased
        brassMat.diffuse.contents = NSColor(red: 0.80, green: 0.63, blue: 0.29, alpha: 1.0)
        brassMat.metalness.contents = 0.88
        brassMat.roughness.contents = 0.24

        let pinGeo = SCNCylinder(radius: 0.0145, height: 0.0045)
        pinGeo.radialSegmentCount = 18
        pinGeo.firstMaterial = brassMat
        let pinNode = SCNNode(geometry: pinGeo)
        pinNode.position = v3(-0.076, 0.236, 0.106)
        pinNode.eulerAngles = SCNVector3(CGFloat(Double.pi * 0.5 - 0.18), CGFloat(-0.46), 0)
        apronRoot.addChildNode(pinNode)

        let pinRimGeo = SCNTorus(ringRadius: 0.014, pipeRadius: 0.0018)
        pinRimGeo.ringSegmentCount = 18
        pinRimGeo.pipeSegmentCount = 8
        pinRimGeo.firstMaterial = brassMat
        let pinRim = SCNNode(geometry: pinRimGeo)
        pinRim.position = v3(0, 0.002, 0)
        pinNode.addChildNode(pinRim)

        return apronRoot
    }

    /// Bima's left chest pocket (+X) with toggled manila envelope corner peeking out (matching Loket-3D.png!).
    private static func buildBimaChestPocket(parent: SCNNode, prop: Proportions, shirtMat: SCNMaterial) -> SCNNode {
        let pocketPivot = SCNNode()
        pocketPivot.position = v3(0.088, 0.195, 0.118)
        pocketPivot.eulerAngles = SCNVector3(CGFloat(-0.08), CGFloat(0.42), 0)
        parent.addChildNode(pocketPivot)

        // Stitched rust cotton chest pocket
        let pocketGeo = SCNBox(width: 0.074, height: 0.082, length: 0.009, chamferRadius: 0.003)
        pocketGeo.firstMaterial = shirtMat
        let pocketNode = SCNNode(geometry: pocketGeo)
        pocketPivot.addChildNode(pocketNode)

        // Subtle pocket top hem lip
        let hemGeo = SCNBox(width: 0.076, height: 0.010, length: 0.011, chamferRadius: 0.002)
        hemGeo.firstMaterial = shirtMat
        let hemNode = SCNNode(geometry: hemGeo)
        hemNode.position = v3(0, 0.036, 0.001)
        pocketPivot.addChildNode(hemNode)

        // Toggled manila envelope corner peeking crisply above the left chest pocket
        let envelopeNode = SCNNode()
        envelopeNode.name = "BimaPocketEnvelope"
        envelopeNode.position = v3(0.0, 0.044, -0.001)
        envelopeNode.eulerAngles = SCNVector3(CGFloat(-0.06), 0, CGFloat(-0.09))
        pocketPivot.addChildNode(envelopeNode)

        let manilaMat = makeMatteMaterial(
            color: NSColor(red: 0.89, green: 0.82, blue: 0.67, alpha: 1.0),
            roughness: 0.82
        )
        let manilaCreaseMat = makeMatteMaterial(
            color: NSColor(red: 0.78, green: 0.70, blue: 0.54, alpha: 1.0),
            roughness: 0.86
        )

        let envBodyGeo = SCNBox(width: 0.056, height: 0.050, length: 0.004, chamferRadius: 0.0008)
        envBodyGeo.firstMaterial = manilaMat
        let envBody = SCNNode(geometry: envBodyGeo)
        envBody.position = v3(0, 0.006, 0)
        envelopeNode.addChildNode(envBody)

        // Subtle envelope V-flap crease line peeking above pocket rim
        let flapGeo = SCNPyramid(width: 0.052, height: 0.022, length: 0.0052)
        flapGeo.firstMaterial = manilaCreaseMat
        let flapNode = SCNNode(geometry: flapGeo)
        flapNode.eulerAngles = SCNVector3(CGFloat(Double.pi), 0, 0)
        flapNode.position = v3(0, 0.030, 0.0005)
        envelopeNode.addChildNode(flapNode)

        return envelopeNode
    }

    // MARK: - Leg & Foot Builder

    private static func buildLeg(
        side: Double,
        isSari: Bool,
        prop: Proportions,
        trouserMat: SCNMaterial,
        skinMat: SCNMaterial,
        shoeMat: SCNMaterial,
        soleMat: SCNMaterial
    ) -> (SCNNode, SCNNode) {
        let hipPivot = SCNNode()
        hipPivot.position = v3(side * prop.hipHalfW, 0, 0)

        // Sculpted upper thigh trouser
        let thighR = isSari ? 0.063 : 0.070
        let thighGeo = SCNCapsule(capRadius: CGFloat(thighR), height: CGFloat(prop.thighLen + thighR * 1.5))
        thighGeo.radialSegmentCount = 20
        thighGeo.firstMaterial = trouserMat
        let thighNode = SCNNode(geometry: thighGeo)
        thighNode.position = v3(0, -prop.thighLen * 0.5, 0)
        hipPivot.addChildNode(thighNode)

        // Knee pivot
        let kneePivot = SCNNode()
        kneePivot.position = v3(0, -prop.thighLen, 0)
        hipPivot.addChildNode(kneePivot)

        // Sculpted tapered lower-leg trouser
        let shinTopR = isSari ? 0.053 : 0.058
        let shinBotR = isSari ? 0.041 : 0.047
        let shinTrouserLen = prop.shinLen * 0.92
        let shinGeo = SCNCone(
            topRadius: CGFloat(shinTopR),
            bottomRadius: CGFloat(shinBotR),
            height: CGFloat(shinTrouserLen)
        )
        shinGeo.radialSegmentCount = 20
        shinGeo.firstMaterial = trouserMat
        let shinNode = SCNNode(geometry: shinGeo)
        shinNode.position = v3(0, -shinTrouserLen * 0.5, 0)
        kneePivot.addChildNode(shinNode)

        // Knee joint blend sphere
        let kneeCap = SCNSphere(radius: CGFloat(shinTopR * 1.04))
        kneeCap.segmentCount = 16
        kneeCap.firstMaterial = trouserMat
        kneePivot.addChildNode(SCNNode(geometry: kneeCap))

        // Rolled trouser cuff trim
        let cuffGeo = SCNTorus(ringRadius: CGFloat(shinBotR * 1.02), pipeRadius: 0.008)
        cuffGeo.ringSegmentCount = 18
        cuffGeo.pipeSegmentCount = 8
        cuffGeo.firstMaterial = trouserMat
        let cuffNode = SCNNode(geometry: cuffGeo)
        cuffNode.position = v3(0, -shinTrouserLen, 0)
        kneePivot.addChildNode(cuffNode)

        // Warm skin ankle
        let ankleGeo = SCNCylinder(radius: CGFloat(isSari ? 0.031 : 0.036), height: CGFloat(prop.footHeight * 0.85))
        ankleGeo.radialSegmentCount = 16
        ankleGeo.firstMaterial = skinMat
        let ankleNode = SCNNode(geometry: ankleGeo)
        ankleNode.position = v3(0, -prop.shinLen - prop.footHeight * 0.25, 0)
        kneePivot.addChildNode(ankleNode)

        // Simple coastal sandal (Sari) or slip-on shoe (Bima) resting cleanly at y = 0.00
        let footPivot = SCNNode()
        footPivot.position = v3(0, -prop.shinLen - prop.footHeight, 0) // sole bottom sits at y = 0.000!
        kneePivot.addChildNode(footPivot)

        let footLen = isSari ? 0.205 : 0.235
        let footW = isSari ? 0.074 : 0.088
        let soleH = isSari ? 0.015 : 0.020

        // Thin sole resting flat on y = 0.0
        let soleGeo = SCNBox(width: CGFloat(footW), height: CGFloat(soleH), length: CGFloat(footLen), chamferRadius: 0.007)
        soleGeo.firstMaterial = soleMat
        let soleNode = SCNNode(geometry: soleGeo)
        soleNode.position = v3(0, soleH * 0.5, footLen * 0.22)
        footPivot.addChildNode(soleNode)

        if isSari {
            // Warm bare foot inside leather coastal sandals
            let bareFootGeo = SCNCapsule(capRadius: CGFloat(footW * 0.40), height: CGFloat(footLen * 0.84))
            bareFootGeo.radialSegmentCount = 16
            bareFootGeo.firstMaterial = skinMat
            let bareFoot = SCNNode(geometry: bareFootGeo)
            bareFoot.eulerAngles = SCNVector3(CGFloat(Double.pi * 0.5), 0, 0)
            bareFoot.scale = v3(1.0, 1.0, 0.52)
            bareFoot.position = v3(0, soleH + 0.015, footLen * 0.21)
            footPivot.addChildNode(bareFoot)

            // Criss-cross leather sandal straps
            for ang in [-0.38, 0.38] {
                let strapGeo = SCNBox(width: CGFloat(footW * 1.02), height: 0.008, length: 0.018, chamferRadius: 0.003)
                strapGeo.firstMaterial = shoeMat
                let strap = SCNNode(geometry: strapGeo)
                strap.position = v3(0, soleH + 0.027, footLen * 0.28)
                strap.eulerAngles = SCNVector3(0, CGFloat(ang), 0)
                footPivot.addChildNode(strap)
            }
        } else {
            // Bima's worn brown coastal slip-on shoe upper
            let upperGeo = SCNCapsule(capRadius: CGFloat(footW * 0.48), height: CGFloat(footLen * 0.88))
            upperGeo.radialSegmentCount = 18
            upperGeo.firstMaterial = shoeMat
            let upper = SCNNode(geometry: upperGeo)
            upper.eulerAngles = SCNVector3(CGFloat(Double.pi * 0.5), 0, 0)
            upper.scale = v3(1.0, 1.0, 0.62)
            upper.position = v3(0, soleH + 0.022, footLen * 0.21)
            footPivot.addChildNode(upper)
        }

        return (hipPivot, kneePivot)
    }

    // MARK: - Full Articulated Arm + 5-Fingered Hand Builder

    private static func buildArm(
        side: Double,
        isSari: Bool,
        prop: Proportions,
        shirtMat: SCNMaterial,
        skinMat: SCNMaterial,
        textures: TextureBank
    ) -> (ArmRig, SCNNode?) {
        let shRelY = prop.shoulderY - prop.waistY - 0.032
        let shoulderPivot = SCNNode()
        shoulderPivot.position = v3(side * prop.shoulderHalfW * 0.92, shRelY, 0.004)

        // Sleek naturally sloped shoulder cap tucked cleanly into the cotton shirt torso
        let sleeveTopR = isSari ? 0.044 : 0.052
        let sleeveBotR = isSari ? 0.038 : 0.045
        let shCapGeo = SCNSphere(radius: CGFloat(sleeveTopR * 0.92))
        shCapGeo.segmentCount = 18
        shCapGeo.firstMaterial = shirtMat
        let shCapNode = SCNNode(geometry: shCapGeo)
        shCapNode.scale = v3(0.92, 0.82, 0.92)
        shoulderPivot.addChildNode(shCapNode)

        // Upper arm sleeved section
        let upperSleeveGeo = SCNCone(
            topRadius: CGFloat(sleeveTopR),
            bottomRadius: CGFloat(sleeveBotR),
            height: CGFloat(prop.upperArmLen)
        )
        upperSleeveGeo.radialSegmentCount = 20
        upperSleeveGeo.firstMaterial = shirtMat
        let upperSleeveNode = SCNNode(geometry: upperSleeveGeo)
        upperSleeveNode.position = v3(0, -prop.upperArmLen * 0.5, 0)
        shoulderPivot.addChildNode(upperSleeveNode)

        // Sari's iconic hand-stitched burnt-orange square patch on her RIGHT upper sleeve (-X, matching Loket-3D.png!)
        var sleevePatchNode: SCNNode? = nil
        if isSari && side < 0.0 {
            let patchMat = SCNMaterial()
            patchMat.lightingModel = .physicallyBased
            patchMat.diffuse.contents = textures.clothOrangePatch
            patchMat.roughness.contents = 0.88
            patchMat.metalness.contents = 0.0
            patchMat.isDoubleSided = true

            let patchHolder = SCNNode()
            patchHolder.name = "SariSleeveOrangePatch"
            patchHolder.position = v3(0, -prop.upperArmLen * 0.34, 0)
            // Slightly angled forward (+0.26 rad) so clearly visible in both right-profile AND 3/4 front shots!
            patchHolder.eulerAngles = SCNVector3(0, CGFloat(-0.24), 0)
            shoulderPivot.addChildNode(patchHolder)

            let patchGeo = buildCurvedSleevePatchGeometry(
                radius: sleeveTopR * 1.02 + 0.0025,
                height: 0.068,
                arcDeg: 86.0,
                segsArc: 12,
                segsY: 4
            )
            patchGeo.firstMaterial = patchMat
            let curvedPatch = SCNNode(geometry: patchGeo)
            patchHolder.addChildNode(curvedPatch)

            // Tactile hand-stitch thread dashes along top, bottom, front & back borders of the curved sleeve patch
            let stitchMat = makeMatteMaterial(
                color: NSColor(red: 0.92, green: 0.79, blue: 0.62, alpha: 1.0),
                roughness: 0.90
            )
            let dashGeo = SCNBox(width: 0.0018, height: 0.0046, length: 0.0018, chamferRadius: 0.0005)
            dashGeo.firstMaterial = stitchMat
            let stitchR = sleeveTopR * 1.02 + 0.0036
            for i in 0..<6 {
                let ang = lerp(-38.0, 38.0, Double(i) / 5.0) * Double.pi / 180.0
                let sx = -cos(ang) * stitchR
                let sz = sin(ang) * stitchR
                for sy in [-0.031, 0.031] {
                    let d = SCNNode(geometry: dashGeo)
                    d.position = v3(sx, sy, sz)
                    d.eulerAngles = SCNVector3(0, CGFloat(-ang), CGFloat(Double.pi * 0.5))
                    patchHolder.addChildNode(d)
                }
            }
            for i in 0..<6 {
                let sy = lerp(-0.028, 0.028, Double(i) / 5.0)
                for angDeg in [-40.0, 40.0] {
                    let ang = angDeg * Double.pi / 180.0
                    let d = SCNNode(geometry: dashGeo)
                    d.position = v3(-cos(ang) * stitchR, sy, sin(ang) * stitchR)
                    patchHolder.addChildNode(d)
                }
            }

            sleevePatchNode = patchHolder
        }

        // Elbow pivot
        let elbowPivot = SCNNode()
        elbowPivot.position = v3(0, -prop.upperArmLen, 0)
        shoulderPivot.addChildNode(elbowPivot)

        // Elbow shirt sleeve blend
        let elbowCap = SCNSphere(radius: CGFloat(sleeveBotR * 1.04))
        elbowCap.segmentCount = 16
        elbowCap.firstMaterial = shirtMat
        elbowPivot.addChildNode(SCNNode(geometry: elbowCap))

        // Upper forearm rolled-up shirt sleeve + sculpted thick rolled cuff ring
        let upperForearmSleeveLen = prop.forearmLen * 0.30
        let foreSleeveGeo = SCNCylinder(radius: CGFloat(sleeveBotR * 0.98), height: CGFloat(upperForearmSleeveLen))
        foreSleeveGeo.radialSegmentCount = 18
        foreSleeveGeo.firstMaterial = shirtMat
        let foreSleeve = SCNNode(geometry: foreSleeveGeo)
        foreSleeve.position = v3(0, -upperForearmSleeveLen * 0.5, 0)
        elbowPivot.addChildNode(foreSleeve)

        let cuffGeo = SCNTorus(ringRadius: CGFloat(sleeveBotR * 0.96), pipeRadius: CGFloat(isSari ? 0.011 : 0.0125))
        cuffGeo.ringSegmentCount = 20
        cuffGeo.pipeSegmentCount = 10
        cuffGeo.firstMaterial = shirtMat
        let cuffNode = SCNNode(geometry: cuffGeo)
        cuffNode.scale = v3(1.0, 1.35, 1.0)
        cuffNode.position = v3(0, -upperForearmSleeveLen, 0)
        elbowPivot.addChildNode(cuffNode)

        // Forearm pronation/supination twist node + sculpted bare warm-skin forearm (clean sleeve cuff overlap, zero clipping)
        let forearmTwistNode = SCNNode()
        elbowPivot.addChildNode(forearmTwistNode)

        let bareTopR = isSari ? 0.033 : 0.040
        let bareWristR = isSari ? 0.0225 : 0.0275
        let bareLen = prop.forearmLen * 0.80
        let bareGeo = SCNCone(
            topRadius: CGFloat(bareTopR),
            bottomRadius: CGFloat(bareWristR),
            height: CGFloat(bareLen)
        )
        bareGeo.radialSegmentCount = 22
        bareGeo.firstMaterial = skinMat
        let bareNode = SCNNode(geometry: bareGeo)
        bareNode.position = v3(0, -(prop.forearmLen - bareLen * 0.5), 0)
        forearmTwistNode.addChildNode(bareNode)

        // Subtle anatomical forearm belly muscle contour just below rolled cuff
        let foreBellyGeo = SCNSphere(radius: CGFloat(bareTopR * 0.96))
        foreBellyGeo.segmentCount = 16
        foreBellyGeo.firstMaterial = skinMat
        let foreBellyNode = SCNNode(geometry: foreBellyGeo)
        foreBellyNode.scale = v3(0.92, 1.55, 0.96)
        foreBellyNode.position = v3(0, -prop.forearmLen * 0.36, 0)
        forearmTwistNode.addChildNode(foreBellyNode)

        // Wrist pivot
        let wristPivot = SCNNode()
        wristPivot.position = v3(0, -prop.forearmLen, 0)
        forearmTwistNode.addChildNode(wristPivot)

        // Smooth anatomical oval wrist condyle bridging forearm cleanly into palm (zero wrist gaps!)
        let wristCap = SCNSphere(radius: CGFloat(bareWristR * 0.98))
        wristCap.segmentCount = 18
        wristCap.firstMaterial = skinMat
        let wristCapNode = SCNNode(geometry: wristCap)
        wristCapNode.scale = v3(0.76, 1.05, 1.12)
        wristPivot.addChildNode(wristCapNode)

        // Sculpted soft rounded anatomical palm (palm faces inward -side * X, thumb toward +Z, fingers extend -Y)
        let palmGeo = SCNBox(
            width: CGFloat(prop.palmDepth),
            height: CGFloat(prop.palmLen),
            length: CGFloat(prop.palmWidth),
            chamferRadius: CGFloat(prop.palmDepth * 0.49)
        )
        palmGeo.chamferSegmentCount = 6
        palmGeo.firstMaterial = skinMat
        let palmNode = SCNNode(geometry: palmGeo)
        palmNode.position = v3(0, -prop.palmLen * 0.48, 0)
        wristPivot.addChildNode(palmNode)

        // Soft dorsal metacarpal contour dome so back of hand catches warm rim light organically
        let dorsalGeo = SCNSphere(radius: CGFloat(prop.palmWidth * 0.46))
        dorsalGeo.segmentCount = 16
        dorsalGeo.firstMaterial = skinMat
        let dorsalNode = SCNNode(geometry: dorsalGeo)
        dorsalNode.scale = v3(0.36, 1.18, 0.94)
        dorsalNode.position = v3(side * prop.palmDepth * 0.14, -prop.palmLen * 0.50, 0.0)
        wristPivot.addChildNode(dorsalNode)

        // Contoured thenar eminence (thumb-base muscle pad) + thumb web bridge on inner palm
        let thenarGeo = SCNSphere(radius: CGFloat(prop.palmDepth * 0.72))
        thenarGeo.segmentCount = 16
        thenarGeo.firstMaterial = skinMat
        let thenarNode = SCNNode(geometry: thenarGeo)
        thenarNode.scale = v3(0.74, 1.38, 0.98)
        thenarNode.position = v3(-side * prop.palmDepth * 0.30, -prop.palmLen * 0.38, prop.palmWidth * 0.25)
        wristPivot.addChildNode(thenarNode)

        // Hypothenar eminence (pinky-side heel of palm cushion) for natural human palm silhouette
        let hypothenarGeo = SCNSphere(radius: CGFloat(prop.palmDepth * 0.56))
        hypothenarGeo.segmentCount = 14
        hypothenarGeo.firstMaterial = skinMat
        let hypothenarNode = SCNNode(geometry: hypothenarGeo)
        hypothenarNode.scale = v3(0.66, 1.48, 0.74)
        hypothenarNode.position = v3(-side * prop.palmDepth * 0.22, -prop.palmLen * 0.44, -prop.palmWidth * 0.30)
        wristPivot.addChildNode(hypothenarNode)

        // Hand socket right inside cupped grip center (for attaching/positioning pen, stopwatch, jerigen, envelope)
        let handSocket = SCNNode()
        handSocket.name = side > 0 ? "LeftHandSocket" : "RightHandSocket"
        handSocket.position = v3(-side * (prop.palmDepth * 0.95), -prop.palmLen * 0.80, 0.004)
        wristPivot.addChildNode(handSocket)

        // 4 Articulated Sculpted Fingers with MCP/PIP knuckle spheres, natural splay & resting cascade
        // Note: +X rotation tilts -Y toward -Z (pinky), so negative X tilts index toward +Z (+3.5° anatomically)
        let fScale = isSari ? 1.0 : 1.10
        let indexFinger = buildFinger(
            zOffset: prop.palmWidth * 0.36,
            yOffset: -prop.palmLen * 0.93,
            proxLen: 0.036 * fScale,
            distLen: 0.030 * fScale,
            radius: 0.0072 * fScale,
            splayDeg: -3.5,
            cascadeBias: -0.05,
            skinMat: skinMat,
            parent: wristPivot
        )
        let middleFinger = buildFinger(
            zOffset: prop.palmWidth * 0.12,
            yOffset: -prop.palmLen * 0.95,
            proxLen: 0.040 * fScale,
            distLen: 0.033 * fScale,
            radius: 0.0074 * fScale,
            splayDeg: 0.0,
            cascadeBias: 0.00,
            skinMat: skinMat,
            parent: wristPivot
        )
        let ringFinger = buildFinger(
            zOffset: -prop.palmWidth * 0.12,
            yOffset: -prop.palmLen * 0.93,
            proxLen: 0.037 * fScale,
            distLen: 0.030 * fScale,
            radius: 0.0070 * fScale,
            splayDeg: 3.0,
            cascadeBias: 0.06,
            skinMat: skinMat,
            parent: wristPivot
        )
        let pinkyFinger = buildFinger(
            zOffset: -prop.palmWidth * 0.35,
            yOffset: -prop.palmLen * 0.88,
            proxLen: 0.029 * fScale,
            distLen: 0.025 * fScale,
            radius: 0.0062 * fScale,
            splayDeg: 6.5,
            cascadeBias: 0.13,
            skinMat: skinMat,
            parent: wristPivot
        )

        // Articulated Anatomical Thumb (base knuckle + tapered proximal + IP knuckle + rounded distal pad)
        let thumbBasePivot = SCNNode()
        thumbBasePivot.position = v3(-side * prop.palmDepth * 0.22, -prop.palmLen * 0.32, prop.palmWidth * 0.44)
        wristPivot.addChildNode(thumbBasePivot)

        let thumbR = 0.0084 * fScale
        let thumbProxLen = 0.029 * fScale
        let thumbDistLen = 0.024 * fScale

        let thumbBaseKnuckle = SCNSphere(radius: CGFloat(thumbR * 1.14))
        thumbBaseKnuckle.segmentCount = 14
        thumbBaseKnuckle.firstMaterial = skinMat
        let thumbBaseKnuckleNode = SCNNode(geometry: thumbBaseKnuckle)
        thumbBaseKnuckleNode.scale = v3(0.95, 1.05, 1.05)
        thumbBasePivot.addChildNode(thumbBaseKnuckleNode)

        let thumbProxGeo = SCNCapsule(capRadius: CGFloat(thumbR * 0.96), height: CGFloat(thumbProxLen + thumbR * 1.3))
        thumbProxGeo.radialSegmentCount = 14
        thumbProxGeo.capSegmentCount = 8
        thumbProxGeo.firstMaterial = skinMat
        let thumbProxNode = SCNNode(geometry: thumbProxGeo)
        thumbProxNode.scale = v3(0.94, 1.0, 1.02)
        thumbProxNode.position = v3(0, -thumbProxLen * 0.5, 0)
        thumbBasePivot.addChildNode(thumbProxNode)

        let thumbDistalPivot = SCNNode()
        thumbDistalPivot.position = v3(0, -thumbProxLen, 0)
        thumbBasePivot.addChildNode(thumbDistalPivot)

        let thumbIPKnuckle = SCNSphere(radius: CGFloat(thumbR * 0.96))
        thumbIPKnuckle.segmentCount = 14
        thumbIPKnuckle.firstMaterial = skinMat
        thumbDistalPivot.addChildNode(SCNNode(geometry: thumbIPKnuckle))

        let thumbDistGeo = SCNCapsule(capRadius: CGFloat(thumbR * 0.84), height: CGFloat(thumbDistLen + thumbR * 1.1))
        thumbDistGeo.radialSegmentCount = 14
        thumbDistGeo.capSegmentCount = 8
        thumbDistGeo.firstMaterial = skinMat
        let thumbDistNode = SCNNode(geometry: thumbDistGeo)
        thumbDistNode.scale = v3(0.88, 1.0, 1.02)
        thumbDistNode.position = v3(0, -thumbDistLen * 0.5, 0)
        thumbDistalPivot.addChildNode(thumbDistNode)

        let rig = ArmRig(
            side: side,
            shoulderPivot: shoulderPivot,
            elbowPivot: elbowPivot,
            forearmTwistNode: forearmTwistNode,
            wristPivot: wristPivot,
            handSocket: handSocket,
            thumbBasePivot: thumbBasePivot,
            thumbDistalPivot: thumbDistalPivot,
            index: indexFinger,
            middle: middleFinger,
            ring: ringFinger,
            pinky: pinkyFinger
        )
        return (rig, sleevePatchNode)
    }

    private static func buildFinger(
        zOffset: Double,
        yOffset: Double,
        proxLen: Double,
        distLen: Double,
        radius: Double,
        splayDeg: Double,
        cascadeBias: Double,
        skinMat: SCNMaterial,
        parent: SCNNode
    ) -> FingerRig {
        let proxPivot = SCNNode()
        proxPivot.position = v3(0, yOffset, zOffset)
        parent.addChildNode(proxPivot)

        // Smooth anatomical MCP knuckle sphere bridging palm into proximal phalanx (zero dark joint gaps)
        let mcpKnuckleGeo = SCNSphere(radius: CGFloat(radius * 1.12))
        mcpKnuckleGeo.segmentCount = 14
        mcpKnuckleGeo.firstMaterial = skinMat
        let mcpKnuckleNode = SCNNode(geometry: mcpKnuckleGeo)
        mcpKnuckleNode.scale = v3(0.96, 1.04, 1.06)
        proxPivot.addChildNode(mcpKnuckleNode)

        // Smoothly tapered rounded proximal phalanx capsule
        let proxGeo = SCNCapsule(capRadius: CGFloat(radius * 0.96), height: CGFloat(proxLen + radius * 1.45))
        proxGeo.radialSegmentCount = 14
        proxGeo.capSegmentCount = 8
        proxGeo.firstMaterial = skinMat
        let proxNode = SCNNode(geometry: proxGeo)
        proxNode.scale = v3(0.94, 1.0, 1.02)
        proxNode.position = v3(0, -proxLen * 0.5, 0)
        proxPivot.addChildNode(proxNode)

        let distPivot = SCNNode()
        distPivot.position = v3(0, -proxLen, 0)
        proxPivot.addChildNode(distPivot)

        // Smooth anatomical PIP knuckle sphere preventing sharp crease or gap during finger curl
        let pipKnuckleGeo = SCNSphere(radius: CGFloat(radius * 0.98))
        pipKnuckleGeo.segmentCount = 14
        pipKnuckleGeo.firstMaterial = skinMat
        let pipKnuckleNode = SCNNode(geometry: pipKnuckleGeo)
        pipKnuckleNode.scale = v3(0.95, 1.0, 1.02)
        distPivot.addChildNode(pipKnuckleNode)

        // Smoothly tapered rounded distal phalanx & soft fingertip pad
        let distGeo = SCNCapsule(capRadius: CGFloat(radius * 0.82), height: CGFloat(distLen + radius * 1.15))
        distGeo.radialSegmentCount = 14
        distGeo.capSegmentCount = 8
        distGeo.firstMaterial = skinMat
        let distNode = SCNNode(geometry: distGeo)
        distNode.scale = v3(0.88, 1.0, 0.98)
        distNode.position = v3(0, -distLen * 0.5, 0)
        distPivot.addChildNode(distNode)

        return FingerRig(
            proximalPivot: proxPivot,
            distalPivot: distPivot,
            splayRad: splayDeg * Double.pi / 180.0,
            cascadeBias: cascadeBias
        )
    }
}
