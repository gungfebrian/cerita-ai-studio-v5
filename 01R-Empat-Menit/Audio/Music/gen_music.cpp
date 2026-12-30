// gen_music.cpp — Warm Minimalist Felt-Piano + Nylon Acoustic Guitar Underscore for 01R-Empat-Menit
// 100% original physical-modeling DSP (felt upright piano + Karplus-Strong nylon guitar + warm hall reverb).
// Zero external dependencies, deterministic, low-RAM (< 40 MiB), strict digital-zero dead-silence windows.
// Outputs 48 kHz 16-bit stereo PCM WAVs: E01_music.wav (54.000s), E02_music.wav (56.000s), E03_music.wav (66.000s).

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>

static constexpr int SR = 48000;
static constexpr double PI = 3.14159265358979323846;
static constexpr double TWO_PI = 2.0 * PI;

struct Rng {
    uint64_t s[4];
    explicit Rng(uint64_t seed) {
        auto splitmix = [](uint64_t& x) {
            uint64_t z = (x += 0x9e3779b97f4a7c15ULL);
            z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
            z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
            return z ^ (z >> 31);
        };
        for (int i = 0; i < 4; ++i) s[i] = splitmix(seed);
    }
    uint64_t next_u64() {
        auto rotl = [](uint64_t x, int k) { return (x << k) | (x >> (64 - k)); };
        uint64_t res = rotl(s[1] * 5, 7) * 9;
        uint64_t t = s[1] << 17;
        s[2] ^= s[0]; s[3] ^= s[1]; s[1] ^= s[2]; s[0] ^= s[3];
        s[2] ^= t;
        s[3] = rotl(s[3], 45);
        return res;
    }
    double uniform01() { return (next_u64() >> 11) * (1.0 / 9007199254740992.0); }
    double uniform(double a, double b) { return a + (b - a) * uniform01(); }
    double white() { return uniform(-1.0, 1.0); }
};

struct Biquad {
    double b0 = 1, b1 = 0, b2 = 0, a1 = 0, a2 = 0;
    double z1 = 0, z2 = 0;
    void reset() { z1 = z2 = 0; }
    void setLowPass(double freq, double Q = 0.7071) {
        freq = std::clamp(freq, 20.0, SR * 0.45);
        double w0 = TWO_PI * freq / SR, c = std::cos(w0), s = std::sin(w0);
        double alpha = s / (2.0 * Q), a0 = 1.0 + alpha;
        b0 = ((1.0 - c) * 0.5) / a0; b1 = (1.0 - c) / a0; b2 = b0;
        a1 = (-2.0 * c) / a0; a2 = (1.0 - alpha) / a0;
    }
    void setHighPass(double freq, double Q = 0.7071) {
        freq = std::clamp(freq, 20.0, SR * 0.45);
        double w0 = TWO_PI * freq / SR, c = std::cos(w0), s = std::sin(w0);
        double alpha = s / (2.0 * Q), a0 = 1.0 + alpha;
        b0 = ((1.0 + c) * 0.5) / a0; b1 = -(1.0 + c) / a0; b2 = b0;
        a1 = (-2.0 * c) / a0; a2 = (1.0 - alpha) / a0;
    }
    void setBandPass(double freq, double Q = 1.0) {
        freq = std::clamp(freq, 20.0, SR * 0.45);
        double w0 = TWO_PI * freq / SR, c = std::cos(w0), s = std::sin(w0);
        double alpha = s / (2.0 * Q), a0 = 1.0 + alpha;
        b0 = alpha / a0; b1 = 0.0; b2 = -alpha / a0;
        a1 = (-2.0 * c) / a0; a2 = (1.0 - alpha) / a0;
    }
    inline double process(double x) {
        double y = b0 * x + z1;
        z1 = b1 * x - a1 * y + z2;
        z2 = b2 * x - a2 * y;
        return y;
    }
};

static inline double midiToFreq(int midi) {
    return 440.0 * std::pow(2.0, (midi - 69) / 12.0);
}

// MIDI helpers for D Major / B Minor palette
namespace N {
    constexpr int G2 = 43, A2 = 45, B2 = 47;
    constexpr int D3 = 50, E3 = 52, Fs3 = 54, G3 = 55, A3 = 57, B3 = 59;
    constexpr int Cs4 = 61, D4 = 62, E4 = 64, Fs4 = 66, G4 = 67, A4 = 69, B4 = 71;
    constexpr int Cs5 = 73, D5 = 74, E5 = 76, Fs5 = 78;
}

struct StereoBuf {
    std::vector<float> L, R;
    explicit StereoBuf(size_t n) : L(n, 0.0f), R(n, 0.0f) {}
    size_t size() const { return L.size(); }

    void addMono(const std::vector<float>& src, double startSec, double gain, double pan = 0.0) {
        long startIdx = std::llround(startSec * SR);
        double angle = (pan + 1.0) * 0.25 * PI;
        float gL = static_cast<float>(gain * std::cos(angle) * 1.41421356);
        float gR = static_cast<float>(gain * std::sin(angle) * 1.41421356);
        for (size_t i = 0; i < src.size(); ++i) {
            long idx = startIdx + static_cast<long>(i);
            if (idx >= 0 && static_cast<size_t>(idx) < L.size()) {
                L[idx] += src[i] * gL;
                R[idx] += src[i] * gR;
            }
        }
    }
};

// ============================================================================
// PHYSICAL MODEL 1: INTIMATE FELT UPRIGHT PIANO
// ============================================================================
static std::vector<float> synthFeltPianoNote(int midi, double vel, double durSec, Rng& rng) {
    double f0 = midiToFreq(midi);
    double tailSec = std::min(5.2, durSec + 2.4 * std::pow(261.6 / std::max(f0, 65.0), 0.35));
    size_t n = static_cast<size_t>(tailSec * SR);
    std::vector<float> out(n, 0.0f);

    // 7 damped harmonics with felt-strip rolloff + realistic piano string inharmonicity
    // Dual unison strings slightly detuned (±0.65 cents) for living acoustic warmth
    static const double harmBase[7] = {1.00, 0.52, 0.22, 0.11, 0.055, 0.025, 0.012};
    double inharm = 0.00016 * std::pow(f0 / 261.6, 0.65);
    double bright = 0.55 + 0.60 * vel; // soft felt -> warmer, louder -> gently brighter

    double phA[7], phB[7], wA[7], wB[7], amp[7], dec[7];
    double detuneA = std::pow(2.0, -0.65 / 1200.0);
    double detuneB = std::pow(2.0, +0.65 / 1200.0);

    for (int k = 0; k < 7; ++k) {
        int h = k + 1;
        double fh = f0 * h * std::sqrt(1.0 + inharm * h * h);
        if (fh > SR * 0.42) { amp[k] = 0.0; wA[k] = wB[k] = 0.0; dec[k] = 0.1; phA[k] = phB[k] = 0.0; continue; }
        // Felt strip strongly damps high partials above ~1400 Hz
        double feltRoll = 1.0 / (1.0 + std::pow(fh / (1150.0 + 750.0 * bright), 2.4));
        amp[k] = harmBase[k] * feltRoll * std::pow(bright, k * 0.45);
        // Natural decay shorter for upper harmonics & higher notes
        double baseDec = (2.65 * std::pow(261.6 / std::max(f0, 80.0), 0.48)) / std::pow(h, 0.92);
        dec[k] = std::clamp(baseDec, 0.12, 4.8);
        wA[k] = TWO_PI * fh * detuneA / SR;
        wB[k] = TWO_PI * fh * detuneB / SR;
        phA[k] = rng.uniform(0, 0.25);
        phB[k] = phA[k] + rng.uniform(-0.15, 0.15);
    }

    // Soft mechanical felt-hammer & wooden keybed thump at onset
    Biquad hammerLP;
    hammerLP.setLowPass(340.0 + 200.0 * vel, 0.85);
    Biquad bodyLP;
    bodyLP.setLowPass(2600.0, 0.7);

    double attackTau = 0.009 + 0.008 * (1.0 - vel); // soft felt attack 9-17 ms
    for (size_t i = 0; i < n; ++i) {
        double t = static_cast<double>(i) / SR;
        double att = 1.0 - std::exp(-t / attackTau);
        // Gentle release damping after sustain durSec
        double rel = (t > durSec) ? std::exp(-(t - durSec) / 0.55) : 1.0;

        double s = 0.0;
        for (int k = 0; k < 7; ++k) {
            if (amp[k] <= 1e-6) continue;
            // Dual-stage natural piano decay (slight initial bloom + warm tail)
            double e = std::exp(-t / dec[k]);
            double u = 0.54 * std::sin(phA[k]) + 0.46 * std::sin(phB[k]);
            s += amp[k] * e * u;
            phA[k] += wA[k];
            phB[k] += wB[k];
        }

        // Subtle intimate felt-hammer key-bed thump (only in first 35 ms)
        double thump = 0.0;
        if (t < 0.045) {
            double hEnv = std::exp(-t / 0.011) * (1.0 - std::exp(-t / 0.0015));
            thump = hammerLP.process(rng.white() * 0.45 + std::sin(TWO_PI * 135.0 * t) * 0.35) * hEnv * 0.11;
        }

        double y = bodyLP.process(att * rel * s + thump) * vel * 0.36;
        out[i] = static_cast<float>(y);
    }
    return out;
}

// ============================================================================
// PHYSICAL MODEL 2: WARM NYLON-STRING ACOUSTIC GUITAR (Karplus-Strong Waveguide)
// ============================================================================
static std::vector<float> synthNylonGuitarNote(int midi, double vel, double durSec, Rng& rng) {
    double f0 = midiToFreq(midi);
    double totalSec = std::min(4.2, durSec + 1.4);
    size_t n = static_cast<size_t>(totalSec * SR);
    std::vector<float> out(n, 0.0f);

    // Exact fractional delay line with Thiran 1st-order allpass interpolation
    double exactPeriod = SR / f0;
    double delayTarget = exactPeriod - 0.5; // account for 0.5-sample phase lag of 1-pole loop LPF
    int D = std::max(8, static_cast<int>(std::floor(delayTarget)));
    double frac = delayTarget - D;
    if (frac < 0.15) { D -= 1; frac += 1.0; }
    double apCoeff = (1.0 - frac) / (1.0 + frac);

    std::vector<double> line(D + 2, 0.0);

    // Warm nylon fingertip pluck excitation (soft low-passed noise + pluck-position comb!)
    std::vector<double> exc(D, 0.0);
    Biquad pluckLP;
    pluckLP.setLowPass(1250.0 + 1300.0 * vel, 0.707);
    double mean = 0.0;
    for (int i = 0; i < D; ++i) {
        double env = std::sin(PI * static_cast<double>(i) / D);
        exc[i] = pluckLP.process(rng.white()) * (0.45 + 0.55 * env);
        mean += exc[i];
    }
    mean /= D;
    for (int i = 0; i < D; ++i) exc[i] -= mean;

    // Pluck-position comb filter (beta = 0.23 near soundhole for warm woody tone)
    int pickShift = std::max(1, static_cast<int>(std::round(0.23 * D)));
    for (int i = 0; i < D; ++i) {
        line[i] = exc[i] - 0.88 * exc[(i + pickShift) % D];
    }

    // Nylon string feedback loop: warm frequency-dependent damping
    double rho = 0.9968 - 0.0014 * std::clamp((midi - 48) / 36.0, 0.0, 1.0);
    double lpAlpha = std::clamp(0.46 - 0.14 * std::clamp((midi - 48) / 36.0, 0.0, 1.0), 0.24, 0.48);

    // Acoustic cedar/rosewood guitar body resonators
    Biquad body1, body2, body3, warmLP, dcHP;
    body1.setBandPass(108.0, 3.2);  // soundhole air resonance
    body2.setBandPass(218.0, 3.8);  // top-plate main resonance
    body3.setBandPass(435.0, 2.8);  // midrange wood warmth
    warmLP.setLowPass(3600.0, 0.707);
    dcHP.setHighPass(65.0, 0.707);

    int ptr = 0;
    double prevLP = 0.0;
    double apX1 = 0.0, apY1 = 0.0;

    for (size_t i = 0; i < n; ++i) {
        double t = static_cast<double>(i) / SR;
        double raw = line[ptr];

        // 1-pole loop low-pass filter (models nylon string internal damping)
        double lpf = (1.0 - lpAlpha) * raw + lpAlpha * prevLP;
        prevLP = raw;

        // 1st-order allpass fractional delay
        double apOut = apCoeff * (lpf - apY1) + apX1;
        apX1 = lpf;
        apY1 = apOut;

        // Smooth finger damping after durSec
        double damp = (t > durSec) ? 0.992 : rho;
        line[ptr] = apOut * damp;
        ptr = (ptr + 1) % D;

        // Blend direct nylon string + warm wooden body resonances
        double bRes = body1.process(raw) * 0.55 + body2.process(raw) * 0.45 + body3.process(raw) * 0.30;
        double att = 1.0 - std::exp(-t / 0.0035);
        double rel = (t > durSec + 0.35) ? std::exp(-(t - (durSec + 0.35)) / 0.25) : 1.0;
        double y = dcHP.process(warmLP.process(raw * 0.78 + bRes * 0.52)) * att * rel * vel * 0.82;
        out[i] = static_cast<float>(y);
    }
    return out;
}

// ============================================================================
// WARM INTIMATE STEREO HALL REVERB (Freeverb-inspired damped comb + allpass)
// Applied PER CUE so reverb tails NEVER bleed into dead-silence windows!
// ============================================================================
struct CombFilter {
    std::vector<float> buf;
    size_t idx = 0;
    float store = 0.0f;
    float feedback = 0.80f;
    float damp1 = 0.42f, damp2 = 0.58f;

    explicit CombFilter(size_t len, float fb, float damp) : buf(len, 0.0f), feedback(fb), damp1(damp), damp2(1.0f - damp) {}
    inline float process(float x) {
        float y = buf[idx];
        store = y * damp2 + store * damp1;
        buf[idx] = x + store * feedback;
        if (++idx >= buf.size()) idx = 0;
        return y;
    }
};

struct AllpassFilter {
    std::vector<float> buf;
    size_t idx = 0;
    float feedback = 0.5f;
    explicit AllpassFilter(size_t len) : buf(len, 0.0f) {}
    inline float process(float x) {
        float b = buf[idx];
        float y = -x + b;
        buf[idx] = x + b * feedback;
        if (++idx >= buf.size()) idx = 0;
        return y;
    }
};

static void applyWarmHallReverb(StereoBuf& cue, float wetMix = 0.34f, float roomFb = 0.81f) {
    // 48 kHz scaled prime comb & allpass lengths (slightly offset L/R for silky stereo depth)
    const size_t combL[4] = {1217, 1381, 1559, 1747};
    const size_t combR[4] = {1249, 1409, 1583, 1777};
    const size_t apL[2]   = {241, 607};
    const size_t apR[2]   = {263, 631};

    std::vector<CombFilter> cL, cR;
    for (int i = 0; i < 4; ++i) {
        cL.emplace_back(combL[i], roomFb, 0.46f);
        cR.emplace_back(combR[i], roomFb, 0.46f);
    }
    AllpassFilter aL1(apL[0]), aL2(apL[1]), aR1(apR[0]), aR2(apR[1]);

    Biquad wetHP_L, wetHP_R, wetLP_L, wetLP_R;
    wetHP_L.setHighPass(160.0, 0.707);
    wetHP_R.setHighPass(160.0, 0.707);
    wetLP_L.setLowPass(2800.0, 0.707);
    wetLP_R.setLowPass(2800.0, 0.707);

    for (size_t i = 0; i < cue.size(); ++i) {
        float inL = cue.L[i];
        float inR = cue.R[i];
        float monoIn = (inL + inR) * 0.5f;

        float wL = 0.0f, wR = 0.0f;
        for (int k = 0; k < 4; ++k) {
            wL += cL[k].process(monoIn * 0.28f + inL * 0.10f);
            wR += cR[k].process(monoIn * 0.28f + inR * 0.10f);
        }
        wL = aL2.process(aL1.process(wL));
        wR = aR2.process(aR1.process(wR));

        wL = static_cast<float>(wetLP_L.process(wetHP_L.process(wL)));
        wR = static_cast<float>(wetLP_R.process(wetHP_R.process(wR)));

        // Blend wet + dry cleanly, preserving mono compatibility
        cue.L[i] = inL * (1.0f - wetMix * 0.25f) + (wL * 0.78f + wR * 0.22f) * wetMix;
        cue.R[i] = inR * (1.0f - wetMix * 0.25f) + (wR * 0.78f + wL * 0.22f) * wetMix;
    }
}

// ============================================================================
// CUE BUILDER HELPERS
// ============================================================================
struct Cue {
    StereoBuf buf;
    double startSec;
    double durSec;
    Rng rng;

    Cue(double startS, double endS, uint64_t seed)
        : buf(static_cast<size_t>(std::llround((endS - startS) * SR))),
          startSec(startS), durSec(endS - startS), rng(seed) {}

    void piano(double relSec, int midi, double vel, double dur) {
        double pan = std::clamp((midi - 62) * 0.014, -0.26, 0.26);
        auto note = synthFeltPianoNote(midi, vel, dur, rng);
        buf.addMono(note, relSec, 1.0, pan);
    }

    void pianoChord(double relSec, const std::vector<int>& notes, double vel, double dur, double rollStep = 0.028) {
        for (size_t i = 0; i < notes.size(); ++i) {
            double jitter = rng.uniform(-0.004, 0.004);
            double v = vel * rng.uniform(0.92, 1.04) * (i == 0 ? 1.06 : 0.94);
            piano(std::max(0.0, relSec + i * rollStep + jitter), notes[i], v, dur);
        }
    }

    void guitar(double relSec, int midi, double vel, double dur, double pan = 0.14) {
        auto note = synthNylonGuitarNote(midi, vel, dur, rng);
        buf.addMono(note, relSec, 1.0, pan);
    }

    // Apply reverb + smooth fade-in / fade-out (or hard-cut with anti-click 12ms taper) and stamp into master
    void renderInto(StereoBuf& master, double fadeInSec, double fadeOutSec, float wet = 0.34f, float gain = 1.0f) {
        applyWarmHallReverb(buf, wet, 0.80f);
        size_t n = buf.size();
        size_t fi = static_cast<size_t>(std::llround(fadeInSec * SR));
        size_t fo = static_cast<size_t>(std::llround(fadeOutSec * SR));
        for (size_t i = 0; i < n; ++i) {
            double env = 1.0;
            if (fi > 0 && i < fi) {
                double u = static_cast<double>(i) / fi;
                env *= 0.5 - 0.5 * std::cos(PI * u);
            }
            if (fo > 0 && i >= n - fo) {
                double u = static_cast<double>(n - 1 - i) / fo;
                env *= 0.5 - 0.5 * std::cos(PI * u);
            }
            buf.L[i] *= static_cast<float>(env * gain);
            buf.R[i] *= static_cast<float>(env * gain);
        }
        size_t dst0 = static_cast<size_t>(std::llround(startSec * SR));
        for (size_t i = 0; i < n && dst0 + i < master.size(); ++i) {
            master.L[dst0 + i] += buf.L[i];
            master.R[dst0 + i] += buf.R[i];
        }
    }
};

static bool writeWav16Stereo(const std::string& path, const StereoBuf& buf) {
    std::ofstream out(path, std::ios::binary);
    if (!out) return false;

    uint32_t numFrames = static_cast<uint32_t>(buf.size());
    uint16_t numChannels = 2, bitsPerSample = 16;
    uint32_t sampleRate = SR;
    uint32_t byteRate = sampleRate * numChannels * bitsPerSample / 8;
    uint16_t blockAlign = numChannels * bitsPerSample / 8;
    uint32_t dataSize = numFrames * blockAlign;
    uint32_t riffSize = 36 + dataSize;

    auto w32 = [&](uint32_t v) { out.write(reinterpret_cast<const char*>(&v), 4); };
    auto w16 = [&](uint16_t v) { out.write(reinterpret_cast<const char*>(&v), 2); };

    out.write("RIFF", 4); w32(riffSize);
    out.write("WAVE", 4);
    out.write("fmt ", 4); w32(16);
    w16(1); w16(numChannels); w32(sampleRate); w32(byteRate); w16(blockAlign); w16(bitsPerSample);
    out.write("data", 4); w32(dataSize);

    std::vector<int16_t> chunk(8192 * 2);
    size_t idx = 0;
    while (idx < numFrames) {
        size_t n = std::min<size_t>(8192, numFrames - idx);
        for (size_t i = 0; i < n; ++i) {
            // Warm gentle tape saturation & ceiling at -1.0 dBFS
            auto sat = [](float x) {
                float y = std::tanh(x * 1.15f) / 1.15f;
                return static_cast<int16_t>(std::clamp(std::lrint(y * 32767.0), -32768L, 32767L));
            };
            chunk[2 * i]     = sat(buf.L[idx + i]);
            chunk[2 * i + 1] = sat(buf.R[idx + i]);
        }
        out.write(reinterpret_cast<const char*>(chunk.data()), static_cast<std::streamsize>(n * 4));
        idx += n;
    }
    return out.good();
}

int main(int argc, char** argv) {
    std::string outDir = (argc > 1) ? argv[1] : ".";
    using namespace N;

    // ========================================================================
    // EPISODE 01 — REKOR (54.000s)
    // 00.0–06.9s: NO MUSIC (digital silence)
    // 07.0–24.8s: Soft tender warm felt-piano chords (Dmaj9 -> Bm7 -> Gmaj7 -> A6)
    // 24.8–26.2s: DEAD SILENCE (digital zero for 2 metallic clicks & first water drop!)
    // 26.3–34.5s: Soft wistful nylon-guitar + felt-piano motif (4-minute ellipsis)
    // 34.5–54.0s: COMPLETE DEAD SILENCE (digital zero!)
    // ========================================================================
    {
        StereoBuf e01(static_cast<size_t>(54.0 * SR));

        // Cue 1A: 7.0s -> 24.8s (17.8s duration)
        {
            Cue c(7.0, 24.8, 0xE01C0E1ULL);
            // Bar 1 (7.0s): Dmaj9 — warm tender entry as Sari opens kiosk latch & boards appear
            c.pianoChord(0.05, {D3, A3, E4, Fs4}, 0.56, 4.1);
            c.piano(1.85, A4, 0.44, 2.2);
            c.piano(3.20, Fs4, 0.40, 1.8); // gentle bloom in pause 10.4-10.7s

            // Bar 2 (11.2s): Bm7(11) — "Mau aku yang mulai?" / "Naik bus aja, Ri."
            c.pianoChord(4.20, {B2, Fs3, A3, D4, E4}, 0.54, 4.1);
            c.piano(5.75, Fs4, 0.46, 2.1); // soft bloom 12.7-13.0s
            c.piano(7.10, E4, 0.38, 1.6);

            // Bar 3 (15.4s): Gmaj9 — warm aching lift ("Kalau aku berangkat, kamu makan sama siapa?")
            c.pianoChord(8.40, {G2, D3, Fs3, A3, B3}, 0.58, 4.2);
            c.piano(10.10, D4, 0.44, 2.0);
            c.piano(11.45, E4, 0.40, 1.8);

            // Bar 4 (19.6s): A6sus4 -> A6 — slowing tenderly before silence
            c.pianoChord(12.60, {A2, E3, Fs3, D4}, 0.50, 3.4);
            c.piano(14.10, Cs4, 0.42, 2.4);
            c.piano(15.20, Fs4, 0.36, 2.2); // lingering tender high note fading out cleanly by 24.8s

            c.renderInto(e01, 0.35, 1.35, 0.38f, 0.92f);
        }

        // Cue 1B: 26.3s -> 34.5s (8.2s duration) — Wistful nylon guitar + felt piano motif
        {
            Cue c(26.3, 34.5, 0xE01C0E2ULL);
            // Gentle fingerpicked nylon guitar (Dmaj9 -> F#m7 -> Gmaj7)
            const int g1[] = {D3, A3, Fs4, E4, A3, D4, Fs4, A4};
            for (int i = 0; i < 8; ++i) c.guitar(0.08 + i * 0.36, g1[i], 0.44 + 0.04 * (i == 2 || i == 7), 1.8, 0.16);
            c.pianoChord(0.10, {D3, A3, Fs4}, 0.44, 2.9);

            // 29.2s (rel 2.9s): F#m7 gentle bloom ("sampai dia ngajak kenalan")
            const int g2[] = {Fs3, Cs4, A4, E4, Cs4, A3};
            for (int i = 0; i < 6; ++i) c.guitar(2.96 + i * 0.36, g2[i], 0.46, 1.7, 0.14);
            c.pianoChord(3.00, {Fs3, Cs4, E4, A4}, 0.48, 2.4);
            c.piano(3.45, Fs5, 0.42, 1.8); // "Empat Menit" leitmotif echo!
            c.piano(4.25, E5, 0.38, 1.6);

            // 31.4s (rel 5.1s): Gmaj7 soft resolve fading out completely before 34.5s ("Mbak... Sari, ya?")
            const int g3[] = {G2, D3, B3, Fs4, D4, A3};
            for (int i = 0; i < 6; ++i) c.guitar(5.15 + i * 0.38, g3[i], 0.40 - i * 0.03, 1.6, 0.14);
            c.pianoChord(5.20, {G2, D3, Fs3, B3}, 0.42, 2.5);
            c.piano(5.70, D5, 0.36, 1.8);

            c.renderInto(e01, 0.30, 1.05, 0.36f, 0.90f);
        }

        // 34.5–54.0s remains exact digital 0.0!
        std::string p = outDir + "/E01_music.wav";
        if (!writeWav16Stereo(p, e01)) { std::cerr << "Failed writing " << p << "\n"; return 1; }
        std::cout << "Wrote " << p << " (54.000s)\n";
    }

    // ========================================================================
    // EPISODE 02 — PULPEN (56.000s)
    // 00.0–12.7s: NO MUSIC (digital silence)
    // 12.8–41.4s: Soft nostalgic felt-piano & delicate nylon-guitar arpeggio
    // 41.4–56.0s: COMPLETE DEAD SILENCE (digital zero!)
    // ========================================================================
    {
        StereoBuf e02(static_cast<size_t>(56.0 * SR));

        // Cue 2: 12.8s -> 41.4s (28.6s duration)
        {
            Cue c(12.8, 41.4, 0xE02C0E1ULL);

            // 12.8s (rel 0.0s): Bm7 — Sari's quiet broken smile ("Lupanya. Mutusin aku baru sekali ini.")
            c.pianoChord(0.05, {B2, Fs3, A3, D4}, 0.52, 3.8);
            c.piano(1.80, E4, 0.40, 2.0);
            c.piano(3.20, Fs4, 0.44, 2.2); // gentle pause bloom at 16.0-17.2s

            // 16.6s (rel 3.8s): Gmaj7 — salted egg & instruction card; delicate nylon guitar enters!
            c.pianoChord(3.80, {G2, D3, Fs3, B3}, 0.50, 3.8);
            const int arG[] = {G2, D3, B3, Fs4, D4, B3, A3, D4};
            for (int i = 0; i < 8; ++i) c.guitar(3.90 + i * 0.44, arG[i], 0.42, 1.9, 0.18);

            // 20.2s (rel 7.4s): Dmaj9/F# — playful warmth ("Berkemeja, Bim. Tulisanmu jelek banget.")
            c.pianoChord(7.40, {Fs3, D4, E4, A4}, 0.48, 3.8);
            const int arD[] = {D3, A3, Fs4, E4, A3, D4, E4, Fs4};
            for (int i = 0; i < 8; ++i) c.guitar(7.50 + i * 0.44, arD[i], 0.43, 1.9, 0.16);

            // 23.8s (rel 11.0s): Em9 -> A7sus4 — "Berkemeja biru. Pinjam pulpen. Ajak makan."
            c.pianoChord(11.00, {E3, B3, D4, Fs4}, 0.50, 3.6);
            const int arE[] = {E3, B3, G4, Fs4, B3, E4, Fs4, G4};
            for (int i = 0; i < 8; ++i) c.guitar(11.10 + i * 0.44, arE[i], 0.42, 1.8, 0.15);

            // 27.6s (rel 14.8s): Blue ticket reveal — warm fragile bloom!
            c.pianoChord(14.80, {A2, E3, G3, D4}, 0.54, 3.4);
            c.piano(15.50, Cs4, 0.46, 2.2);
            c.piano(16.40, A4, 0.45, 2.0);

            // 30.8s (rel 18.0s): Gmaj9 — "Jadi yang empat menit itu... kamu nyontek?"
            c.pianoChord(18.00, {G2, D3, Fs3, A3, B3}, 0.56, 4.0);
            const int arG2[] = {G2, D3, Fs4, B3, A3, D4, Fs4, A4};
            for (int i = 0; i < 8; ++i) c.guitar(18.10 + i * 0.45, arG2[i], 0.44, 2.0, 0.16);

            // 34.6s (rel 21.8s): Bm9 -> A6 — "Kayaknya saya takut Mbak keburu pulang." (warm aching bloom 35.7s)
            c.pianoChord(21.80, {B2, Fs3, A3, Cs4, D4}, 0.54, 3.8);
            c.piano(23.10, Fs4, 0.48, 2.4);
            c.piano(24.00, E4, 0.42, 2.0);

            // 37.8s (rel 25.0s): Dmaj9 thinning out softly into silence by 41.4s
            c.pianoChord(25.00, {D3, A3, E4, Fs4}, 0.44, 3.0);
            c.guitar(25.25, D3, 0.36, 2.2, 0.12);
            c.guitar(25.75, A3, 0.32, 2.0, 0.14);
            c.guitar(26.25, Fs4, 0.28, 1.8, 0.16);
            c.piano(26.70, A4, 0.32, 1.6);

            c.renderInto(e02, 0.40, 1.25, 0.38f, 0.90f);
        }

        // 41.4–56.0s remains exact digital 0.0!
        std::string p = outDir + "/E02_music.wav";
        if (!writeWav16Stereo(p, e02)) { std::cerr << "Failed writing " << p << "\n"; return 1; }
        std::cout << "Wrote " << p << " (56.000s)\n";
    }

    // ========================================================================
    // EPISODE 03 — YANG MULAI DULUAN (66.000s)
    // 00.0–12.4s: NO MUSIC (digital silence)
    // 12.5–20.0s: Warm sunlit nylon-guitar + felt-piano bloom (12-weeks-ago flashback) -> HARD CUT at 20.0s!
    // 20.2–26.2s: Ultra-soft single sustained warm felt-piano chords fading to 0 by 26.2s
    // 26.2–31.1s: COMPLETE DEAD SILENCE (digital zero for "dua tahun"!)
    // 31.2–40.3s: Gentle aching piano swell cutting cleanly to 0 before 2 clicks (40.4s)
    // 40.3–62.2s: NO MUSIC (digital zero for pure realism!)
    // 62.4–66.0s: Single warm hopeful resolving Dmaj9 acoustic guitar + felt-piano bloom on shared laugh!
    // ========================================================================
    {
        StereoBuf e03(static_cast<size_t>(66.0 * SR));

        // Cue 3A: 12.5s -> 20.0s (7.5s) — Sunlit happy 12-weeks-ago couple flashback -> HARD CUT at 20.000s!
        {
            Cue c(12.5, 20.0, 0xE03C0E1ULL);
            // Warm sunlit Dmaj9 -> Gmaj7 -> A6 fingerpicking + gentle bright felt piano
            c.pianoChord(0.05, {D3, A3, E4, Fs4, A4}, 0.56, 3.0);
            const int fb1[] = {D3, A3, Fs4, A4, E4, Fs4, D4, A3};
            for (int i = 0; i < 8; ++i) c.guitar(0.08 + i * 0.30, fb1[i], 0.50, 1.6, 0.16);

            // Rel 2.5s (15.0s): Gmaj7 joyful sunlit lift
            c.pianoChord(2.50, {G2, D3, B3, Fs4}, 0.56, 2.8);
            const int fb2[] = {G2, D3, B3, D4, Fs4, B4, A4, Fs4};
            for (int i = 0; i < 8; ++i) c.guitar(2.54 + i * 0.30, fb2[i], 0.52, 1.6, 0.18);

            // Rel 5.0s (17.5s): A6 -> Dmaj9 blooming warmly right into the hard cut at 20.000s!
            c.pianoChord(5.00, {A2, E3, Cs4, Fs4}, 0.54, 2.4);
            const int fb3[] = {A2, E3, Cs4, E4, Fs4, A4, E4, Cs4};
            for (int i = 0; i < 8; ++i) c.guitar(5.04 + i * 0.30, fb3[i], 0.50, 1.5, 0.14);
            c.piano(6.40, A4, 0.48, 1.2);

            // Crisp 12 ms anti-click taper at 20.000s = authentic hard cut when envelope shuts!
            c.renderInto(e03, 0.25, 0.012, 0.32f, 0.94f);
        }

        // Cue 3B: 20.2s -> 26.2s (6.0s) — Ultra-soft single sustained warm felt-piano chords
        {
            Cue c(20.2, 26.2, 0xE03C0E2ULL);
            c.pianoChord(0.10, {B2, Fs3, A3, D4}, 0.42, 3.0, 0.045);
            c.pianoChord(3.00, {G2, D3, Fs3, B3}, 0.38, 2.6, 0.045);
            c.renderInto(e03, 0.35, 1.20, 0.42f, 0.78f);
        }

        // 26.2–31.1s remains exact digital 0.0! ("aku masih ingat rasanya jadi pacarmu dua tahun.")

        // Cue 3C: 31.2s -> 40.3s (9.1s) — Gentle aching piano swell as Sari buys the 2nd seat
        {
            Cue c(31.2, 40.3, 0xE03C0E3ULL);
            // 31.2s (rel 0.0s): Em9 — "Aku mau beli satu kursi lagi."
            c.pianoChord(0.05, {E3, B3, D4, Fs4}, 0.48, 3.2, 0.038);
            c.piano(1.70, G4, 0.44, 1.8);
            c.piano(2.50, Fs4, 0.46, 1.8); // soft bloom 33.7-34.0s

            // 34.2s (rel 3.0s): Dmaj9/F# — "Kalau Mbak lupa, saya harus bilang apa?"
            c.pianoChord(3.00, {Fs3, D4, E4, A4}, 0.54, 3.2, 0.035);
            c.piano(4.65, B4, 0.46, 1.8);

            // 37.0s (rel 5.8s): Gmaj9 — "Jangan bilang kita pacaran. Kenalan aja, kalau mau."
            c.pianoChord(5.80, {G2, D3, Fs3, A3, B3}, 0.52, 3.0, 0.038);
            c.piano(7.10, A4, 0.38, 1.8);

            // Cuts cleanly to 0.0 by 40.300s (100ms before the 2 metallic copper clicks at 40.40s!)
            c.renderInto(e03, 0.35, 0.90, 0.40f, 0.88f);
        }

        // 40.3–62.2s remains exact digital 0.0!

        // Cue 3D: 62.4s -> 66.0s (3.6s) — Single warm hopeful resolving Dmaj9 guitar + felt-piano bloom!
        {
            Cue c(62.4, 66.0, 0xE03C0E4ULL);
            // Warm slow acoustic nylon-guitar upward arpeggiated strum on Dmaj9
            const int strum[] = {D3, A3, D4, Fs4, A4, Cs5, E5};
            for (int i = 0; i < 7; ++i) {
                c.guitar(0.08 + i * 0.065, strum[i], 0.50 + 0.03 * (i == 0 || i == 6), 3.1, 0.12 - i * 0.01);
            }
            // Lush glowing felt-piano Dmaj9 swell right underneath their shared laugh!
            c.pianoChord(0.12, {D3, A3, E4, Fs4, A4, Cs5}, 0.56, 3.1, 0.042);
            // One tender closing high F#5 shimmer at 63.6s
            c.piano(1.18, Fs5, 0.40, 2.1);

            c.renderInto(e03, 0.28, 1.10, 0.42f, 0.96f);
        }

        std::string p = outDir + "/E03_music.wav";
        if (!writeWav16Stereo(p, e03)) { std::cerr << "Failed writing " << p << "\n"; return 1; }
        std::cout << "Wrote " << p << " (66.000s)\n";
    }

    return 0;
}
