// gen_sfx.cpp — Studio Foley & Ambience Generator for 01R-Empat-Menit (E01/E02/E03)
// 100% original procedural physical-modeling DSP, zero external dependencies, deterministic, low-RAM.
// Outputs 48 kHz 16-bit stereo PCM WAVs: E01_sfx.wav (54.000s), E02_sfx.wav (56.000s), E03_sfx.wav (66.000s).

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>

static constexpr int SR = 48000;
static constexpr double PI = 3.14159265358979323846;
static constexpr double TWO_PI = 2.0 * PI;

// Deterministic fast PRNG (xoshiro256**)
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

struct PinkNoise {
    double b0 = 0, b1 = 0, b2 = 0, b3 = 0, b4 = 0, b5 = 0, b6 = 0;
    double process(Rng& rng) {
        double w = rng.white();
        b0 = 0.99886 * b0 + w * 0.0555179;
        b1 = 0.99332 * b1 + w * 0.0750759;
        b2 = 0.96900 * b2 + w * 0.1538520;
        b3 = 0.86650 * b3 + w * 0.3104856;
        b4 = 0.55000 * b4 + w * 0.5329522;
        b5 = -0.7616 * b5 - w * 0.0168980;
        double out = (b0 + b1 + b2 + b3 + b4 + b5 + b6 + w * 0.5362) * 0.11;
        b6 = w * 0.115926;
        return out;
    }
};

struct Biquad {
    double b0 = 1, b1 = 0, b2 = 0, a1 = 0, a2 = 0;
    double z1 = 0, z2 = 0;

    void reset() { z1 = z2 = 0; }

    void setLowPass(double freq, double Q = 0.7071) {
        freq = std::clamp(freq, 20.0, SR * 0.45);
        double w0 = TWO_PI * freq / SR;
        double c = std::cos(w0), s = std::sin(w0);
        double alpha = s / (2.0 * Q);
        double a0 = 1.0 + alpha;
        b0 = ((1.0 - c) * 0.5) / a0;
        b1 = (1.0 - c) / a0;
        b2 = b0;
        a1 = (-2.0 * c) / a0;
        a2 = (1.0 - alpha) / a0;
    }

    void setHighPass(double freq, double Q = 0.7071) {
        freq = std::clamp(freq, 20.0, SR * 0.45);
        double w0 = TWO_PI * freq / SR;
        double c = std::cos(w0), s = std::sin(w0);
        double alpha = s / (2.0 * Q);
        double a0 = 1.0 + alpha;
        b0 = ((1.0 + c) * 0.5) / a0;
        b1 = -(1.0 + c) / a0;
        b2 = b0;
        a1 = (-2.0 * c) / a0;
        a2 = (1.0 - alpha) / a0;
    }

    void setBandPass(double freq, double Q = 1.0) {
        freq = std::clamp(freq, 20.0, SR * 0.45);
        double w0 = TWO_PI * freq / SR;
        double c = std::cos(w0), s = std::sin(w0);
        double alpha = s / (2.0 * Q);
        double a0 = 1.0 + alpha;
        b0 = alpha / a0;
        b1 = 0.0;
        b2 = -alpha / a0;
        a1 = (-2.0 * c) / a0;
        a2 = (1.0 - alpha) / a0;
    }

    void setPeaking(double freq, double Q, double gainDb) {
        freq = std::clamp(freq, 20.0, SR * 0.45);
        double A = std::pow(10.0, gainDb / 40.0);
        double w0 = TWO_PI * freq / SR;
        double c = std::cos(w0), s = std::sin(w0);
        double alpha = s / (2.0 * Q);
        double a0 = 1.0 + alpha / A;
        b0 = (1.0 + alpha * A) / a0;
        b1 = (-2.0 * c) / a0;
        b2 = (1.0 - alpha * A) / a0;
        a1 = (-2.0 * c) / a0;
        a2 = (1.0 - alpha / A) / a0;
    }

    inline double process(double x) {
        double y = b0 * x + z1;
        z1 = b1 * x - a1 * y + z2;
        z2 = b2 * x - a2 * y;
        return y;
    }
};

struct StereoBuf {
    std::vector<float> L, R;
    explicit StereoBuf(size_t n) : L(n, 0.0f), R(n, 0.0f) {}
    size_t size() const { return L.size(); }

    void addMono(const std::vector<float>& src, double startSec, double gain, double pan = 0.0) {
        long startIdx = std::llround(startSec * SR);
        double angle = (pan + 1.0) * 0.25 * PI; // -1..+1 -> 0..pi/2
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

    // Add mono with subtle open-air kiosk stereo micro-reflections (mono-compatible)
    void addFoley(const std::vector<float>& src, double startSec, double gain, double pan = 0.0, double roomMix = 0.14) {
        addMono(src, startSec, gain, pan);
        if (roomMix > 0.0) {
            addMono(src, startSec + 0.0075, gain * roomMix * 0.55, std::clamp(pan - 0.35, -0.8, 0.8));
            addMono(src, startSec + 0.0155, gain * roomMix * 0.38, std::clamp(pan + 0.35, -0.8, 0.8));
        }
    }
};

static inline double dbToLin(double db) { return std::pow(10.0, db / 20.0); }

static void normalizePeak(std::vector<float>& buf, double targetPeak = 0.92) {
    float mx = 0.0f;
    for (float v : buf) mx = std::max(mx, std::fabs(v));
    if (mx > 1e-9f) {
        float sc = static_cast<float>(targetPeak / mx);
        for (float& v : buf) v *= sc;
    }
}

static bool writeWav16Stereo(const std::string& path, const StereoBuf& buf) {
    std::ofstream out(path, std::ios::binary);
    if (!out) return false;

    uint32_t numFrames = static_cast<uint32_t>(buf.size());
    uint16_t numChannels = 2;
    uint16_t bitsPerSample = 16;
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
    w16(1); // PCM
    w16(numChannels);
    w32(sampleRate);
    w32(byteRate);
    w16(blockAlign);
    w16(bitsPerSample);
    out.write("data", 4); w32(dataSize);

    std::vector<int16_t> chunk(8192 * 2);
    size_t idx = 0;
    while (idx < numFrames) {
        size_t n = std::min<size_t>(8192, numFrames - idx);
        for (size_t i = 0; i < n; ++i) {
            // Soft safety ceiling limiter at -0.8 dBFS to prevent any clipping
            auto lim = [](float x) {
                if (std::fabs(x) > 0.88f) x = std::copysign(0.88f + 0.09f * std::tanh((std::fabs(x) - 0.88f) / 0.09f), x);
                return static_cast<int16_t>(std::clamp(std::lrint(x * 32767.0), -32768L, 32767L));
            };
            chunk[2 * i]     = lim(buf.L[idx + i]);
            chunk[2 * i + 1] = lim(buf.R[idx + i]);
        }
        out.write(reinterpret_cast<const char*>(chunk.data()), static_cast<std::streamsize>(n * 4));
        idx += n;
    }
    return out.good();
}

// ============================================================================
// HERO CONTINUITY FOLEY SAMPLES (GENERATED ONCE, REUSED IDENTICALLY!)
// ============================================================================

// 1. IDENTICAL TWO METALLIC COPPER-PLATE CLICKS (exactly 0.180s apart!)
// Click 1: crisp upper metallic copper/brass latch click
// Click 2 (+0.180s): slightly lower hollow tin-cap / plate settle click
static std::vector<float> makeCopperTwoClicks() {
    Rng rng(0xC099E201ULL);
    size_t n = static_cast<size_t>(0.48 * SR);
    std::vector<float> out(n, 0.0f);

    // Click 1 at t = 0.000s
    const double f1[] = {840, 1420, 2190, 2860, 3940, 5120, 6480, 8150};
    const double a1[] = {0.32, 0.85, 0.72, 0.90, 0.65, 0.48, 0.34, 0.20};
    const double d1[] = {0.016, 0.032, 0.028, 0.038, 0.026, 0.020, 0.015, 0.011};
    double p1[8];
    for (int k = 0; k < 8; ++k) p1[k] = rng.uniform(0, TWO_PI);

    Biquad hp1, bp1;
    hp1.setHighPass(1700.0, 0.8);
    bp1.setBandPass(3100.0, 1.4);

    for (size_t i = 0; i < static_cast<size_t>(0.16 * SR); ++i) {
        double t = static_cast<double>(i) / SR;
        double attack = 1.0 - std::exp(-t / 0.00025);
        double modal = 0.0;
        for (int k = 0; k < 8; ++k) {
            modal += a1[k] * std::exp(-t / d1[k]) * std::sin(TWO_PI * f1[k] * t + p1[k]);
        }
        double noiseEnv = std::exp(-t / 0.0022);
        double imp = (hp1.process(rng.white()) * 0.6 + bp1.process(rng.white()) * 0.9) * noiseEnv;
        double thud = 0.45 * std::exp(-t / 0.006) * std::sin(TWO_PI * 340.0 * t);
        out[i] += static_cast<float>(attack * (modal * 0.42 + imp * 0.85 + thud));
    }

    // Click 2 at t = 0.180s (exact 0.18s apart!) — slightly lower hollow tin-cap settle
    size_t off2 = static_cast<size_t>(std::llround(0.180 * SR));
    const double f2[] = {480, 740, 1180, 1790, 2540, 3420, 4750, 6200};
    const double a2[] = {0.55, 0.95, 0.88, 0.64, 0.50, 0.36, 0.22, 0.12};
    const double d2[] = {0.030, 0.052, 0.045, 0.036, 0.025, 0.018, 0.014, 0.010};
    double p2[8];
    for (int k = 0; k < 8; ++k) p2[k] = rng.uniform(0, TWO_PI);

    Biquad bp2, hp2;
    bp2.setBandPass(1350.0, 1.3);
    hp2.setHighPass(900.0, 0.8);

    for (size_t i = 0; i < static_cast<size_t>(0.26 * SR) && off2 + i < n; ++i) {
        double t = static_cast<double>(i) / SR;
        double attack = 1.0 - std::exp(-t / 0.00035);
        double modal = 0.0;
        for (int k = 0; k < 8; ++k) {
            modal += a2[k] * std::exp(-t / d2[k]) * std::sin(TWO_PI * f2[k] * t + p2[k]);
        }
        double noiseEnv = std::exp(-t / 0.0032);
        double imp = (bp2.process(rng.white()) * 1.0 + hp2.process(rng.white()) * 0.4) * noiseEnv;
        double hollow = 0.55 * std::exp(-t / 0.018) * std::sin(TWO_PI * 255.0 * t);
        out[off2 + i] += static_cast<float>(attack * (modal * 0.40 + imp * 0.72 + hollow));
    }

    normalizePeak(out, 0.90);
    return out;
}

// 2. REJECTED PLATE SINGLE DULL THUD (E03 1.85s — muted low metallic thud, NO 2nd click, NO ring!)
static std::vector<float> makeRejectedThud() {
    Rng rng(0x5E7EC701ULL);
    size_t n = static_cast<size_t>(0.25 * SR);
    std::vector<float> out(n, 0.0f);
    Biquad lp, bp;
    lp.setLowPass(520.0, 0.9);
    bp.setBandPass(210.0, 1.8);
    for (size_t i = 0; i < n; ++i) {
        double t = static_cast<double>(i) / SR;
        double att = 1.0 - std::exp(-t / 0.0012);
        double body = 0.90 * std::exp(-t / 0.028) * std::sin(TWO_PI * (128.0 * std::exp(-t * 4.0)) * t)
                    + 0.55 * std::exp(-t / 0.020) * std::sin(TWO_PI * 218.0 * t + 0.5)
                    + 0.30 * std::exp(-t / 0.014) * std::sin(TWO_PI * 365.0 * t + 1.2);
        double slap = (lp.process(rng.white()) * 0.7 + bp.process(rng.white()) * 0.8) * std::exp(-t / 0.009);
        out[i] = static_cast<float>(att * (body + slap * 0.9));
    }
    normalizePeak(out, 0.85);
    return out;
}

// 3. CHROME MECHANICAL STOPWATCH BUTTON CLICK (reused identically across E01, E02, E03!)
static std::vector<float> makeStopwatchClick() {
    Rng rng(0x57094A7CULL);
    size_t n = static_cast<size_t>(0.09 * SR);
    std::vector<float> out(n, 0.0f);
    const double freqs[] = {1850, 2940, 4420, 6150, 8400};
    const double amps[]  = {0.45, 0.85, 0.95, 0.65, 0.40};
    const double decs[]  = {0.008, 0.011, 0.009, 0.007, 0.005};
    Biquad hp;
    hp.setHighPass(2200.0, 0.8);

    auto addMicroSnap = [&](double offsetSec, double scale, double pitchMul) {
        size_t off = static_cast<size_t>(offsetSec * SR);
        for (size_t i = 0; i < static_cast<size_t>(0.035 * SR) && off + i < n; ++i) {
            double t = static_cast<double>(i) / SR;
            double m = 0.0;
            for (int k = 0; k < 5; ++k)
                m += amps[k] * std::exp(-t / decs[k]) * std::sin(TWO_PI * freqs[k] * pitchMul * t);
            double tr = hp.process(rng.white()) * std::exp(-t / 0.0014) * 1.1;
            out[off + i] += static_cast<float>(scale * (m * 0.45 + tr));
        }
    };
    addMicroSnap(0.000, 0.25, 0.82); // plunger press
    addMicroSnap(0.005, 1.00, 1.00); // crisp spring detent click
    addMicroSnap(0.028, 0.32, 1.12); // micro spring release
    normalizePeak(out, 0.88);
    return out;
}

// 4. DRY TICKET-PUNCHER STAPLE SNAP (reused identically in E02 28.6s and E03 49.0s!)
static std::vector<float> makeTicketPuncher() {
    Rng rng(0x71C4E790ULL);
    size_t n = static_cast<size_t>(0.16 * SR);
    std::vector<float> out(n, 0.0f);
    Biquad bpCard, hpMetal;
    bpCard.setBandPass(2400.0, 1.1);
    hpMetal.setHighPass(1400.0, 0.8);

    // Shear snap at t = 0.0s
    for (size_t i = 0; i < static_cast<size_t>(0.06 * SR); ++i) {
        double t = static_cast<double>(i) / SR;
        double card = bpCard.process(rng.white()) * std::exp(-t / 0.0055);
        double jaw = (0.7 * std::sin(TWO_PI * 960 * t) * std::exp(-t / 0.011)
                    + 0.8 * std::sin(TWO_PI * 1920 * t + 0.4) * std::exp(-t / 0.013)
                    + 0.6 * std::sin(TWO_PI * 3580 * t + 1.1) * std::exp(-t / 0.009)
                    + 0.5 * std::sin(TWO_PI * 5720 * t) * std::exp(-t / 0.006)) * 0.5;
        double click = hpMetal.process(rng.white()) * std::exp(-t / 0.0020) * 1.1;
        out[i] += static_cast<float>(card * 0.9 + jaw + click);
    }
    // Spring handle recoil tick at t = 0.056s
    size_t off = static_cast<size_t>(0.056 * SR);
    for (size_t i = 0; i < static_cast<size_t>(0.04 * SR) && off + i < n; ++i) {
        double t = static_cast<double>(i) / SR;
        double rec = (0.5 * std::sin(TWO_PI * 2650 * t) + 0.4 * std::sin(TWO_PI * 4200 * t)) * std::exp(-t / 0.008);
        double ntr = hpMetal.process(rng.white()) * std::exp(-t / 0.0018) * 0.4;
        out[off + i] += static_cast<float>(0.36 * (rec + ntr));
    }
    normalizePeak(out, 0.88);
    return out;
}

// 5. WATER POURING INTO HOLLOW YELLOW PLASTIC JERRYCAN (Rising Helmholtz resonance 240 -> 520 Hz!)
static std::vector<float> makeJerrycanWater(double durationSec, uint64_t seed) {
    Rng rng(seed);
    PinkNoise pink;
    size_t n = static_cast<size_t>((durationSec + 0.35) * SR);
    std::vector<float> out(n, 0.0f);

    // Pre-generate stochastic Minnaert bubble pops
    struct Bubble { size_t start; double f0; double dur; double amp; };
    std::vector<Bubble> bubbles;
    int numBubbles = static_cast<int>(durationSec * 145.0);
    bubbles.reserve(numBubbles);
    for (int b = 0; b < numBubbles; ++b) {
        double bt = rng.uniform(0.03, durationSec - 0.05);
        double prog = bt / durationSec;
        // Bubble pitch rises subtly as water level rises
        double f0 = rng.uniform(650.0, 2100.0) * (0.90 + 0.35 * prog);
        double dur = rng.uniform(0.007, 0.022);
        double amp = rng.uniform(0.18, 0.65);
        bubbles.push_back({static_cast<size_t>(bt * SR), f0, dur, amp});
    }
    for (const auto& b : bubbles) {
        size_t len = static_cast<size_t>(b.dur * SR);
        double phase = 0.0;
        for (size_t i = 0; i < len && b.start + i < n; ++i) {
            double u = static_cast<double>(i) / len;
            double f = b.f0 * (1.0 + 0.22 * u); // classic rising bubble chirp!
            phase += TWO_PI * f / SR;
            double env = std::sin(PI * std::min(u * 4.0, 1.0)) * std::exp(-u * 4.2);
            out[b.start + i] += static_cast<float>(b.amp * env * std::sin(phase));
        }
    }

    // Add turbulent stream + rising hollow plastic Helmholtz chamber resonance
    Biquad streamBP, splashHP, helm1, helm2, wallLP;
    streamBP.setBandPass(1650.0, 0.85);
    splashHP.setHighPass(2400.0, 0.7);
    wallLP.setLowPass(320.0, 1.1);

    double lfoPh1 = 0.0, lfoPh2 = 0.0;
    for (size_t i = 0; i < n; ++i) {
        double t = static_cast<double>(i) / SR;
        double prog = std::clamp(t / durationSec, 0.0, 1.0);

        // Overall pour envelope
        double env = 1.0;
        if (t < 0.07) env = t / 0.07;
        else if (t > durationSec - 0.15) env = std::max(0.0, 1.0 - (t - (durationSec - 0.15)) / 0.38);
        env = env * env;

        // Smoothly sweep Helmholtz resonance from 240 Hz -> 520 Hz (slightly exponential near full!)
        if ((i & 31) == 0) {
            double fHelm = 240.0 + 280.0 * (0.55 * prog + 0.45 * prog * prog);
            helm1.setBandPass(fHelm, 5.2);
            helm2.setBandPass(fHelm * 1.94, 3.8);
        }

        lfoPh1 += TWO_PI * 13.7 / SR;
        lfoPh2 += TWO_PI * 21.3 / SR;
        double gurgle = 0.75 + 0.16 * std::sin(lfoPh1) + 0.09 * std::sin(lfoPh2);

        double pn = pink.process(rng);
        double wn = rng.white();
        double stream = (streamBP.process(pn) * 1.2 + splashHP.process(wn) * 0.22) * gurgle;
        double exc = stream * 0.85 + out[i] * 0.55;

        double cavity = helm1.process(exc) * 2.1 + helm2.process(exc) * 0.75;
        // Hollow plastic bottom knock audible early in pour
        double plasticThrum = wallLP.process(pn) * (1.1 - 0.65 * prog) * gurgle * 0.6;

        out[i] = static_cast<float>(env * (out[i] * 0.32 + stream * 0.34 + cavity * 0.72 + plasticThrum * 0.35));
    }

    // Add 2 gentle final drips after pour stops
    for (int d = 0; d < 2; ++d) {
        size_t off = static_cast<size_t>((durationSec + 0.07 + d * 0.11) * SR);
        double f0 = 720.0 + d * 190.0;
        double ph = 0.0;
        for (size_t i = 0; i < static_cast<size_t>(0.03 * SR) && off + i < n; ++i) {
            double u = static_cast<double>(i) / (0.03 * SR);
            ph += TWO_PI * f0 * (1.0 + 0.35 * u) / SR;
            out[off + i] += static_cast<float>(0.22 * std::exp(-u * 6.0) * std::sin(ph));
        }
    }

    normalizePeak(out, 0.85);
    return out;
}

// 6. THERMAL RECEIPT PRINTER ZIP (brief realistic stepper motor + paper tear)
static std::vector<float> makeReceiptPrinterZip(uint64_t seed) {
    Rng rng(seed);
    size_t n = static_cast<size_t>(0.44 * SR);
    std::vector<float> out(n, 0.0f);
    Biquad bpMotor, bpPaper;
    bpMotor.setBandPass(1150.0, 2.0);
    bpPaper.setBandPass(3400.0, 1.2);

    for (size_t i = 0; i < static_cast<size_t>(0.34 * SR); ++i) {
        double t = static_cast<double>(i) / SR;
        double env = std::min(1.0, t / 0.015) * std::min(1.0, (0.34 - t) / 0.025);
        double stepper = 0.5 + 0.5 * std::sin(TWO_PI * 38.0 * t);
        double buzz = (std::sin(TWO_PI * 285.0 * t) * 0.4 + std::sin(TWO_PI * 570.0 * t) * 0.5
                     + std::sin(TWO_PI * 1140.0 * t) * 0.35) * (0.55 + 0.45 * stepper);
        double feed = bpPaper.process(rng.white()) * 0.35;
        out[i] = static_cast<float>(env * (bpMotor.process(buzz) * 0.9 + feed));
    }
    // Tiny crisp tear zip at 0.35s
    size_t off = static_cast<size_t>(0.35 * SR);
    for (size_t i = 0; i < static_cast<size_t>(0.065 * SR) && off + i < n; ++i) {
        double t = static_cast<double>(i) / SR;
        double env = std::sin(PI * t / 0.065);
        out[off + i] += static_cast<float>(env * bpPaper.process(rng.white()) * 0.95);
    }
    normalizePeak(out, 0.78);
    return out;
}

// 7. UNDER-COUNTER BRASS LATCH CLICK (E01 7.75s)
static std::vector<float> makeBrassLatch() {
    Rng rng(0xB8A55001ULL);
    size_t n = static_cast<size_t>(0.14 * SR);
    std::vector<float> out(n, 0.0f);
    Biquad hp;
    hp.setHighPass(1200.0, 0.8);
    const double fs[] = {1120, 2380, 3920, 5450};
    for (size_t i = 0; i < n; ++i) {
        double t = static_cast<double>(i) / SR;
        double m = 0.0;
        for (int k = 0; k < 4; ++k)
            m += (0.8 / (k + 1)) * std::exp(-t / (0.028 - k * 0.005)) * std::sin(TWO_PI * fs[k] * t);
        double wood = 0.35 * std::exp(-t / 0.012) * std::sin(TWO_PI * 310.0 * t);
        double tr = hp.process(rng.white()) * std::exp(-t / 0.0025) * 0.7;
        out[i] = static_cast<float>(m * 0.55 + wood + tr);
    }
    normalizePeak(out, 0.82);
    return out;
}

// 8. PAPER / ENVELOPE / RECEIPT / BANANA LEAF FOLEY
static std::vector<float> makePaperRustle(double durSec, double centerFreq, double crispness, uint64_t seed) {
    Rng rng(seed);
    PinkNoise pink;
    size_t n = static_cast<size_t>(durSec * SR);
    std::vector<float> out(n, 0.0f);
    Biquad bp1, bp2, hp;
    bp1.setBandPass(centerFreq, 1.0);
    bp2.setBandPass(centerFreq * 2.1, 1.4);
    hp.setHighPass(centerFreq * 0.45, 0.7);

    // Organic crinkle bursts
    double envCur = 0.0;
    double target = 0.0;
    for (size_t i = 0; i < n; ++i) {
        double t = static_cast<double>(i) / SR;
        double win = std::sin(PI * std::clamp(t / durSec, 0.0, 1.0));
        if (i % 420 == 0) target = rng.uniform(0.15, 1.0);
        envCur += (target - envCur) * 0.008;
        double s = pink.process(rng) * (1.0 - crispness) + rng.white() * crispness;
        double f = bp1.process(s) * 0.85 + bp2.process(s) * (0.55 * crispness) + hp.process(s) * 0.25;
        // Occasional micro paper snap
        double crackle = (rng.uniform01() < 0.0012 * crispness) ? rng.white() * 1.4 : 0.0;
        out[i] = static_cast<float>(win * (f * envCur + crackle * 0.25));
    }
    normalizePeak(out, 0.75);
    return out;
}

// Crisp envelope flap fold / photo card flick
static std::vector<float> makePaperFlip(uint64_t seed) {
    Rng rng(seed);
    size_t n = static_cast<size_t>(0.22 * SR);
    std::vector<float> out(n, 0.0f);
    Biquad bp, lp;
    bp.setBandPass(2600.0, 0.9);
    lp.setLowPass(6200.0, 0.7);
    for (size_t i = 0; i < n; ++i) {
        double t = static_cast<double>(i) / SR;
        double flick = std::exp(-std::pow((t - 0.055) / 0.018, 2.0)) * 1.0
                     + std::exp(-std::pow((t - 0.115) / 0.025, 2.0)) * 0.45;
        double cardThump = 0.30 * std::exp(-std::pow((t - 0.052) / 0.006, 2.0)) * std::sin(TWO_PI * 240.0 * t);
        out[i] = static_cast<float>(lp.process(bp.process(rng.white())) * flick + cardThump);
    }
    normalizePeak(out, 0.82);
    return out;
}

// 9. WOODEN BENCH CREAK (physical stick-slip friction resonant wood model!)
static std::vector<float> makeWoodCreak(double durSec, double baseRate, uint64_t seed) {
    Rng rng(seed);
    size_t n = static_cast<size_t>(durSec * SR);
    std::vector<float> out(n, 0.0f);
    Biquad r1, r2, r3, r4;
    r1.setBandPass(185.0, 5.5);
    r2.setBandPass(345.0, 6.5);
    r3.setBandPass(620.0, 5.0);
    r4.setBandPass(1080.0, 4.0);

    double phase = 0.0;
    for (size_t i = 0; i < n; ++i) {
        double t = static_cast<double>(i) / SR;
        double u = t / durSec;
        double win = std::sin(PI * u);
        // Stick-slip rate slows down organically
        double rate = baseRate * (1.25 - 0.72 * u) * (1.0 + 0.12 * std::sin(TWO_PI * 4.5 * t));
        phase += rate / SR;
        double exc = 0.0;
        if (phase >= 1.0) {
            phase -= 1.0;
            exc = rng.uniform(0.65, 1.0);
        }
        exc += rng.white() * 0.04;
        double body = r1.process(exc) * 1.2 + r2.process(exc) * 1.4
                    + r3.process(exc) * 0.9 + r4.process(exc) * 0.5;
        out[i] = static_cast<float>(win * body);
    }
    normalizePeak(out, 0.78);
    return out;
}

// 10. CLICK-PEN DROP & DOUBLE-BOUNCE ON WOODEN BENCH (E01 52.68s & 52.94s!)
static std::vector<float> makePenDropDoubleBounce() {
    Rng rng(0x9E4D8091ULL);
    size_t n = static_cast<size_t>(0.72 * SR);
    std::vector<float> out(n, 0.0f);
    Biquad bpPlastic, lpWood;
    bpPlastic.setBandPass(2550.0, 1.6);
    lpWood.setLowPass(580.0, 0.9);

    auto addHit = [&](double offsetSec, double amp, double pitchShift) {
        size_t off = static_cast<size_t>(std::llround(offsetSec * SR));
        const double pf[] = {1380, 2320, 3680, 5420};
        const double pa[] = {0.75, 0.95, 0.62, 0.35};
        const double pd[] = {0.015, 0.013, 0.010, 0.007};
        for (size_t i = 0; i < static_cast<size_t>(0.09 * SR) && off + i < n; ++i) {
            double t = static_cast<double>(i) / SR;
            double att = 1.0 - std::exp(-t / 0.0003);
            double plastic = 0.0;
            for (int k = 0; k < 4; ++k)
                plastic += pa[k] * std::exp(-t / pd[k]) * std::sin(TWO_PI * pf[k] * pitchShift * t);
            // Hollow wooden bench resonance
            double wood = 0.78 * std::exp(-t / 0.022) * std::sin(TWO_PI * 248.0 * t)
                        + 0.42 * std::exp(-t / 0.016) * std::sin(TWO_PI * 465.0 * t + 0.6);
            double tr = (bpPlastic.process(rng.white()) * 0.9 + lpWood.process(rng.white()) * 0.5)
                        * std::exp(-t / 0.0028);
            // Subtle click-pen internal spring micro-rattle
            double rattle = 0.18 * std::exp(-t / 0.018) * std::sin(TWO_PI * 6150.0 * t);
            out[off + i] += static_cast<float>(amp * att * (plastic * 0.44 + wood * 0.48 + tr + rattle));
        }
    };

    // Primary impact at +0.000s (stamped at 52.68s)
    addHit(0.000, 1.00, 1.00);
    // Secondary bounce at +0.260s (= 52.94s!)
    addHit(0.260, 0.52, 1.06);
    // Tiny final settle micro-tap at +0.395s (= 53.075s)
    addHit(0.395, 0.20, 1.11);

    normalizePeak(out, 0.90);
    return out;
}

// 11. SOFT PHONE SCREEN TAP
static std::vector<float> makePhoneTap() {
    Rng rng(0x9404E001ULL);
    size_t n = static_cast<size_t>(0.04 * SR);
    std::vector<float> out(n, 0.0f);
    for (size_t i = 0; i < n; ++i) {
        double t = static_cast<double>(i) / SR;
        double thump = 0.8 * std::exp(-t / 0.005) * std::sin(TWO_PI * 280.0 * t);
        double glass = 0.4 * std::exp(-t / 0.0025) * std::sin(TWO_PI * 1950.0 * t);
        out[i] = static_cast<float>(thump + glass + rng.white() * 0.12 * std::exp(-t / 0.0015));
    }
    normalizePeak(out, 0.72);
    return out;
}

// 12. PNEUMATIC BUS DOOR HISS (E03 49.80s — authentic compressed-air release + rubber seal thump)
static std::vector<float> makePneumaticDoorHiss() {
    Rng rng(0xB05D0081ULL);
    size_t n = static_cast<size_t>(0.95 * SR);
    std::vector<float> out(n, 0.0f);
    Biquad bp1, bp2, hp;
    hp.setHighPass(900.0, 0.7);

    for (size_t i = 0; i < n; ++i) {
        double t = static_cast<double>(i) / SR;
        if ((i & 31) == 0) {
            double prog = std::min(t / 0.80, 1.0);
            double f1 = 4400.0 - 2400.0 * prog;
            double f2 = 2100.0 - 800.0 * prog;
            bp1.setBandPass(f1, 1.3);
            bp2.setBandPass(f2, 1.8);
        }
        // Compressed-air release envelope
        double env = (1.0 - std::exp(-t / 0.025)) * std::exp(-std::max(0.0, t - 0.08) / 0.26);
        if (t > 0.82) env *= std::max(0.0, 1.0 - (t - 0.82) / 0.10);
        double w = rng.white();
        double hiss = (bp1.process(w) * 0.9 + bp2.process(w) * 0.7 + hp.process(w) * 0.25) * env;
        // Pneumatic mechanical latch clunk at t = 0.02s & rubber door seal thump at t = 0.78s
        double clunk = 0.0;
        if (t < 0.08) clunk += 0.35 * std::exp(-t / 0.015) * std::sin(TWO_PI * 190.0 * t);
        if (t > 0.76) {
            double dt = t - 0.76;
            clunk += 0.55 * std::exp(-dt / 0.030) * std::sin(TWO_PI * 95.0 * dt)
                   + 0.25 * std::exp(-dt / 0.018) * std::sin(TWO_PI * 210.0 * dt);
        }
        out[i] = static_cast<float>(hiss * 0.75 + clunk);
    }
    normalizePeak(out, 0.84);
    return out;
}

// 13. PEN PASS / SUBTLE CLICK IN BUS (E03 61.80s)
static std::vector<float> makePenClickPass() {
    Rng rng(0x9E49A551ULL);
    size_t n = static_cast<size_t>(0.22 * SR);
    std::vector<float> out(n, 0.0f);
    Biquad bp;
    bp.setBandPass(3100.0, 1.5);
    for (size_t i = 0; i < n; ++i) {
        double t = static_cast<double>(i) / SR;
        double brush = bp.process(rng.white()) * std::exp(-std::pow((t - 0.05) / 0.03, 2.0)) * 0.35;
        double click = 0.0;
        if (t >= 0.10) {
            double dt = t - 0.10;
            click = (0.7 * std::sin(TWO_PI * 2400 * dt) + 0.5 * std::sin(TWO_PI * 4600 * dt)) * std::exp(-dt / 0.008)
                  + bp.process(rng.white()) * std::exp(-dt / 0.002) * 0.7;
        }
        out[i] = static_cast<float>(brush + click * 0.75);
    }
    normalizePeak(out, 0.75);
    return out;
}

// ============================================================================
// CONTINUOUS AMBIENCE BEDS
// ============================================================================

// Coastal Pulau Lamat Ocean Breeze + Bamboo Louver Kiosk Air
// mode: 0 = warm morning/afternoon coastal kiosk, 1 = crisp bright midday flashback air
static void addCoastalAmbience(StereoBuf& buf, double startSec, double endSec, double levelDb,
                               int mode, uint64_t seed,
                               const std::vector<std::pair<double, double>>& dipWindows = {}) {
    Rng rngL(seed), rngR(seed ^ 0xA5A55A5A12345678ULL);
    PinkNoise pL, pR, pSurf;
    Biquad surfLP, breezeHP_L, breezeHP_R, breezeLP_L, breezeLP_R, louverBP_L, louverBP_R;

    surfLP.setLowPass(mode == 1 ? 260.0 : 320.0, 0.85);
    breezeHP_L.setHighPass(mode == 1 ? 240.0 : 155.0, 0.707);
    breezeHP_R.setHighPass(mode == 1 ? 240.0 : 155.0, 0.707);
    breezeLP_L.setLowPass(mode == 1 ? 4800.0 : 3400.0, 0.707);
    breezeLP_R.setLowPass(mode == 1 ? 4800.0 : 3400.0, 0.707);
    louverBP_L.setBandPass(mode == 1 ? 1550.0 : 980.0, 1.9);
    louverBP_R.setBandPass(mode == 1 ? 1680.0 : 1040.0, 1.9);

    size_t i0 = static_cast<size_t>(std::max(0.0, startSec) * SR);
    size_t i1 = std::min(buf.size(), static_cast<size_t>(endSec * SR));
    double baseGain = dbToLin(levelDb);
    double fadeSec = (mode == 1) ? 0.08 : 0.25;

    for (size_t i = i0; i < i1; ++i) {
        double t = static_cast<double>(i) / SR;
        double env = 1.0;
        if (t - startSec < fadeSec) env = (t - startSec) / fadeSec;
        if (endSec - t < fadeSec) env = std::min(env, (endSec - t) / fadeSec);

        // Optional gentle dip during dead-silence emotional beats (-4.5 dB)
        double dip = 1.0;
        for (const auto& w : dipWindows) {
            if (t >= w.first - 0.3 && t <= w.second + 0.3) {
                double dIn = std::clamp((t - (w.first - 0.3)) / 0.3, 0.0, 1.0);
                double dOut = std::clamp(((w.second + 0.3) - t) / 0.3, 0.0, 1.0);
                double amount = std::min(dIn, dOut);
                dip = std::min(dip, 1.0 - 0.42 * amount);
            }
        }

        // Gentle surf wave swell + organic breeze gusts
        double surfMod = 0.55 + 0.30 * std::sin(TWO_PI * 0.095 * t + 0.4)
                       + 0.15 * std::sin(TWO_PI * 0.061 * t + 2.1);
        double gustL = 0.72 + 0.20 * std::sin(TWO_PI * 0.17 * t) + 0.08 * std::sin(TWO_PI * 0.43 * t + 1.1);
        double gustR = 0.72 + 0.20 * std::sin(TWO_PI * 0.17 * t + 0.65) + 0.08 * std::sin(TWO_PI * 0.39 * t + 2.4);

        double sMono = surfLP.process(pSurf.process(rngL)) * surfMod * (mode == 1 ? 0.45 : 0.90);
        double rawL = pL.process(rngL);
        double rawR = pR.process(rngR);

        // Blend 45% common center + 55% decorrelated stereo for 100% clean mono fold-down
        double mixL = 0.45 * (rawL + rawR) * 0.707 + 0.55 * rawL;
        double mixR = 0.45 * (rawL + rawR) * 0.707 + 0.55 * rawR;

        double brL = breezeLP_L.process(breezeHP_L.process(mixL)) * gustL;
        double brR = breezeLP_R.process(breezeHP_R.process(mixR)) * gustR;
        double lvL = louverBP_L.process(mixL) * gustL * (mode == 1 ? 0.18 : 0.26);
        double lvR = louverBP_R.process(mixR) * gustR * (mode == 1 ? 0.18 : 0.26);

        double g = baseGain * env * dip;
        buf.L[i] += static_cast<float>(g * (sMono + brL * 0.75 + lvL));
        buf.R[i] += static_cast<float>(g * (sMono + brR * 0.75 + lvR));
    }
}

// Room-fan pre-lap hiss for E02 Voice Memo (41.55s - 52.80s)
static void addRoomFanBed(StereoBuf& buf, double startSec, double endSec, double levelDb) {
    Rng rng(0xFA40E02ULL);
    PinkNoise pink;
    Biquad hp, lp;
    hp.setHighPass(190.0, 0.7);
    lp.setLowPass(2200.0, 0.8);

    size_t i0 = static_cast<size_t>(startSec * SR);
    size_t i1 = std::min(buf.size(), static_cast<size_t>(endSec * SR));
    double g = dbToLin(levelDb);
    for (size_t i = i0; i < i1; ++i) {
        double t = static_cast<double>(i) / SR;
        double env = 1.0;
        if (t - startSec < 0.12) env = (t - startSec) / 0.12;
        if (endSec - t < 0.18) env = std::min(env, (endSec - t) / 0.18);
        double air = lp.process(hp.process(pink.process(rng))) * (0.92 + 0.08 * std::sin(TWO_PI * 16.5 * t));
        double hum = 0.08 * std::sin(TWO_PI * 100.0 * t) + 0.04 * std::sin(TWO_PI * 200.0 * t);
        float sample = static_cast<float>(g * env * (air + hum));
        buf.L[i] += sample;
        buf.R[i] += sample;
    }
}

// Distant Bus Diesel Engine Starting & Idling Outside (E03 4.5-9.0s & 20.0-50.5s)
static void addDistantBusIdle(StereoBuf& buf, double startSec, double endSec, bool withStarterCrank, double levelDb) {
    Rng rng(0xD1E5E103ULL);
    PinkNoise pink;
    Biquad lp, hp;
    lp.setLowPass(340.0, 0.8);
    hp.setHighPass(52.0, 0.7);

    size_t i0 = static_cast<size_t>(startSec * SR);
    size_t i1 = std::min(buf.size(), static_cast<size_t>(endSec * SR));
    double g = dbToLin(levelDb);

    for (size_t i = i0; i < i1; ++i) {
        double t = static_cast<double>(i) / SR;
        double dt = t - startSec;
        double env = 1.0;
        if (dt < 0.35) env = dt / 0.35;
        if (endSec - t < 0.20) env = std::min(env, (endSec - t) / 0.20);

        double rpmMul = 1.0;
        double crankBoost = 1.0;
        if (withStarterCrank && dt < 1.1) {
            // Brief soft starter rumble & catch
            rpmMul = 0.78 + 0.35 * std::sin(PI * std::min(dt / 0.9, 1.0));
            crankBoost = 1.35 - 0.35 * (dt / 1.1);
        }

        double f0 = 58.0 * rpmMul;
        double chug = 0.78 + 0.22 * std::sin(TWO_PI * (9.5 * rpmMul) * t);
        double eng = (0.60 * std::sin(TWO_PI * f0 * t)
                    + 0.45 * std::sin(TWO_PI * f0 * 2.0 * t + 0.5)
                    + 0.22 * std::sin(TWO_PI * f0 * 3.0 * t + 1.1)) * chug;
        double noise = hp.process(lp.process(pink.process(rng))) * 1.1;
        float s = static_cast<float>(g * env * crankBoost * (eng * 0.55 + noise * 0.65));
        buf.L[i] += s * 0.95f;
        buf.R[i] += s * 1.05f;
    }
}

// Vintage Intercity Bus Cabin Ambience (E03 51.0 - 66.0s)
// Warm 62 Hz + 124 Hz diesel hum, subtle window rattle, tire-on-salt-road rolling smoothly at 59.0s!
static void addVintageBusCabin(StereoBuf& buf, double startSec, double endSec, double rollOutSec) {
    Rng rngL(0xB05CA811ULL), rngR(0xB05CA822ULL);
    PinkNoise pL, pR, pRoad;
    Biquad cabHP, cabLP, roadBP, rattleBP;
    cabHP.setHighPass(52.0, 0.75);
    cabLP.setLowPass(1450.0, 0.75);
    roadBP.setBandPass(380.0, 0.85);
    rattleBP.setBandPass(2150.0, 3.2);

    size_t i0 = static_cast<size_t>(startSec * SR);
    size_t i1 = std::min(buf.size(), static_cast<size_t>(endSec * SR));
    double ph1 = 0.0, ph2 = 0.0, ph3 = 0.0, chugPh = 0.0;

    for (size_t i = i0; i < i1; ++i) {
        double t = static_cast<double>(i) / SR;
        double env = 1.0;
        if (t - startSec < 0.22) env = (t - startSec) / 0.22;
        if (endSec - t < 0.15) env = std::min(env, (endSec - t) / 0.15);

        // Smooth acceleration & tire roll starting at 59.0s
        double roll = std::clamp((t - rollOutSec) / 3.5, 0.0, 1.0);
        double smoothRoll = roll * roll * (3.0 - 2.0 * roll);

        double fBase = 62.0 * (1.0 + 0.22 * smoothRoll); // 62 Hz -> ~75.6 Hz warm diesel rise
        ph1 += TWO_PI * fBase / SR;
        ph2 += TWO_PI * (fBase * 2.0) / SR;
        ph3 += TWO_PI * (fBase * 3.0) / SR;
        chugPh += TWO_PI * (10.5 * (1.0 + 0.30 * smoothRoll)) / SR;

        double chug = 0.82 + 0.18 * std::sin(chugPh);
        double diesel = (0.58 * std::sin(ph1) + 0.42 * std::sin(ph2 + 0.4) + 0.18 * std::sin(ph3 + 1.0)) * chug;

        // Warm cabin interior air rumble
        double cabL = cabLP.process(cabHP.process(pL.process(rngL))) * 0.45;
        double cabR = cabLP.process(cabHP.process(pR.process(rngR))) * 0.45;
        double cabMid = 0.65 * (cabL + cabR) * 0.5;

        // Subtle vintage window rattle (gentle intermittent vibration)
        double ratGate = 0.5 + 0.5 * std::sin(TWO_PI * 1.9 * t + 0.7) * std::sin(TWO_PI * 0.47 * t);
        double rattle = rattleBP.process(rngL.white()) * 0.032 * ratGate * (0.45 + 0.55 * smoothRoll);

        // Tire-on-salt-road cadence starting at 59.0s
        double road = 0.0;
        if (smoothRoll > 0.001) {
            double cadence = 0.85 + 0.15 * std::sin(TWO_PI * 1.65 * (t - rollOutSec));
            // Subtle salt-road expansion joint soft thump every ~1.45s
            double jointPh = std::fmod(std::max(0.0, t - rollOutSec), 1.45);
            double jointThump = (jointPh < 0.08) ? 0.35 * std::exp(-jointPh / 0.024) * std::sin(TWO_PI * 82.0 * jointPh) : 0.0;
            road = (roadBP.process(pRoad.process(rngR)) * 0.85 * cadence + jointThump) * smoothRoll;
        }

        double baseGain = dbToLin(-21.5) * env;
        buf.L[i] += static_cast<float>(baseGain * (diesel * 0.65 + cabMid + cabL * 0.35 + road * 0.75 + rattle));
        buf.R[i] += static_cast<float>(baseGain * (diesel * 0.65 + cabMid + cabR * 0.35 + road * 0.75 - rattle * 0.7));
    }
}

int main(int argc, char** argv) {
    std::string outDir = (argc > 1) ? argv[1] : ".";

    // Generate IDENTICAL Hero Continuity Master Samples ONCE!
    const auto heroCopperTwoClicks = makeCopperTwoClicks();
    const auto heroStopwatchClick  = makeStopwatchClick();
    const auto heroTicketPuncher   = makeTicketPuncher();
    const auto heroRejectedThud    = makeRejectedThud();
    const auto heroBrassLatch      = makeBrassLatch();
    const auto heroPenDrop         = makePenDropDoubleBounce();
    const auto heroPhoneTap        = makePhoneTap();
    const auto heroDoorHiss        = makePneumaticDoorHiss();
    const auto heroPenPass         = makePenClickPass();

    // ========================================================================
    // EPISODE 01 — REKOR (54.000s)
    // ========================================================================
    {
        StereoBuf e01(static_cast<size_t>(54.0 * SR));
        // Warm Pulau Lamat coastal breeze (-33 dBFS RMS, dipped gently during dead-silence climax)
        addCoastalAmbience(e01, 0.0, 54.0, -14.5, 0, 0xE01A1111ULL, {{24.9, 26.0}, {34.8, 53.5}});

        // 0.50s: Stopwatch playful zero-show tap
        e01.addFoley(heroStopwatchClick, 0.50, dbToLin(-11.5), -0.10);
        // 7.75s: Under-counter brass latch click
        e01.addFoley(heroBrassLatch, 7.75, dbToLin(-13.5), -0.18);
        // 9.80s: Envelope pocket brush
        e01.addFoley(makePaperRustle(0.55, 2200.0, 0.55, 0xE010980ULL), 9.80, dbToLin(-15.5), 0.16);
        // 25.15s & 25.33s: IDENTICAL Hero Two Copper-Plate Clicks (0.18s apart!)
        e01.addFoley(heroCopperTwoClicks, 25.15, dbToLin(-8.5), 0.05);
        // 25.60s–30.30s: Resonant water pouring into hollow yellow jerrycan (rising Helmholtz 240->520 Hz!)
        e01.addFoley(makeJerrycanWater(4.70, 0xE014A7E2ULL), 25.60, dbToLin(-11.5), 0.08, 0.18);
        // 25.68s: Stopwatch START click
        e01.addFoley(heroStopwatchClick, 25.68, dbToLin(-11.5), -0.12);
        // 29.60s: Thermal receipt printer zip
        e01.addFoley(makeReceiptPrinterZip(0xE012960ULL), 29.60, dbToLin(-15.5), 0.12);
        // 33.80s: Envelope pull from pocket
        e01.addFoley(makePaperRustle(0.60, 2500.0, 0.65, 0xE013380ULL), 33.80, dbToLin(-14.5), 0.14);
        // 36.80s: Photo/paper flip
        e01.addFoley(makePaperFlip(0xE013680ULL), 36.80, dbToLin(-13.5), 0.12);
        // 44.90s: Soft phone screen tap starting Bima's voice memo
        e01.addFoley(heroPhoneTap, 44.90, dbToLin(-16.0), 0.05);
        // 52.68s & 52.94s: Click-pen drop onto wooden bench with realistic double-bounce!
        e01.addFoley(heroPenDrop, 52.68, dbToLin(-9.0), -0.06, 0.22);

        std::string p = outDir + "/E01_sfx.wav";
        if (!writeWav16Stereo(p, e01)) { std::cerr << "Failed writing " << p << "\n"; return 1; }
        std::cout << "Wrote " << p << " (54.000s)\n";
    }

    // ========================================================================
    // EPISODE 02 — PULPEN (56.000s)
    // ========================================================================
    {
        StereoBuf e02(static_cast<size_t>(56.0 * SR));
        // Morning coastal breeze (-34 dBFS RMS, slightly calmer, dipped cleanly for Sari's voice memo)
        addCoastalAmbience(e02, 0.0, 56.0, -16.0, 0, 0xE02A2222ULL, {{41.5, 55.8}});

        // 1.20s & 4.20s: Fingernail smoothing old paper folds
        e02.addFoley(makePaperRustle(0.65, 3200.0, 0.78, 0xE020120ULL), 1.20, dbToLin(-15.0), 0.10);
        e02.addFoley(makePaperRustle(0.55, 3400.0, 0.80, 0xE020420ULL), 4.20, dbToLin(-15.5), 0.12);
        // 6.80s: Crisp white receipt placed atop 11 old receipts
        e02.addFoley(makePaperFlip(0xE020680ULL), 6.80, dbToLin(-14.5), -0.08);
        // 10.30s: Wooden bench creak when Bima shifts
        e02.addFoley(makeWoodCreak(0.62, 34.0, 0xE021030ULL), 10.30, dbToLin(-13.5), 0.15, 0.20);
        // 11.10s: IDENTICAL Stopwatch STOP click at 06:43
        e02.addFoley(heroStopwatchClick, 11.10, dbToLin(-11.5), -0.10);
        // 17.60s: Banana leaf rustle (waxy lower-mid organic fold)
        e02.addFoley(makePaperRustle(0.70, 1450.0, 0.42, 0xE021760ULL), 17.60, dbToLin(-14.5), 0.08);
        // 21.20s: Paper instruction card rustle (brighter dry cardstock)
        e02.addFoley(makePaperRustle(0.60, 2900.0, 0.74, 0xE022120ULL), 21.20, dbToLin(-15.0), -0.08);
        // 28.60s: IDENTICAL Dry ticket-puncher staple snap
        e02.addFoley(heroTicketPuncher, 28.60, dbToLin(-10.5), 0.06);
        // 35.90s: Soft plastic pen brush pulled to Sari's lap
        e02.addFoley(makePaperRustle(0.28, 1900.0, 0.35, 0xE023590ULL), 35.90, dbToLin(-19.0), -0.14);
        // 41.40s: Phone screen tap
        e02.addFoley(heroPhoneTap, 41.40, dbToLin(-16.0), 0.05);
        // 41.55s–52.80s: Subtle room-fan pre-lap hiss (-38 dBFS RMS, 0.25s before phone screen!)
        addRoomFanBed(e02, 41.55, 52.80, -21.0);

        std::string p = outDir + "/E02_sfx.wav";
        if (!writeWav16Stereo(p, e02)) { std::cerr << "Failed writing " << p << "\n"; return 1; }
        std::cout << "Wrote " << p << " (56.000s)\n";
    }

    // ========================================================================
    // EPISODE 03 — YANG MULAI DULUAN (66.000s)
    // ========================================================================
    {
        StereoBuf e03(static_cast<size_t>(66.0 * SR));

        // 00.0–09.0s: Warm afternoon coastal breeze (-33 dBFS RMS)
        addCoastalAmbience(e03, 0.0, 9.05, -14.5, 0, 0xE03A3001ULL);
        // 04.5–09.0s: Distant bus diesel engine starting gently around 4.5s!
        addDistantBusIdle(e03, 4.50, 9.05, true, -24.5);

        // 01.85s: REJECTED PLATE SINGLE DULL THUD (NO second click, NO water!)
        e03.addFoley(heroRejectedThud, 1.85, dbToLin(-9.5), 0.08, 0.16);

        // 09.20s: Wooden bench creak & kiosk roof timber creak into flashback
        e03.addFoley(makeWoodCreak(0.68, 30.0, 0xE030920ULL), 9.20, dbToLin(-13.5), -0.16, 0.22);
        e03.addFoley(makeWoodCreak(0.55, 22.0, 0xE030945ULL), 9.48, dbToLin(-16.0), 0.22, 0.26);

        // 09.0–20.0s: Bright crisp wind-only midday air for 12-weeks-ago flashback (NO bus engine!)
        addCoastalAmbience(e03, 9.05, 20.08, -14.5, 1, 0xE03FB001ULL);
        // Subtle pen drawing on instruction card during happy flashback
        e03.addFoley(makePaperRustle(0.85, 3600.0, 0.85, 0xE031480ULL), 14.80, dbToLin(-18.5), 0.10);

        // 20.10s: Envelope tucking shut (hard cut out of flashback!)
        e03.addFoley(makePaperFlip(0xE032010ULL), 20.10, dbToLin(-11.5), -0.05);

        // 20.0–51.0s: Warm afternoon coastal breeze + distant bus idle return
        addCoastalAmbience(e03, 20.08, 50.80, -15.0, 0, 0xE03A3002ULL, {{26.2, 31.1}, {40.2, 40.7}});
        addDistantBusIdle(e03, 20.10, 50.60, false, -26.5);

        // 40.40s & 40.58s: IDENTICAL Hero Two Copper-Plate Clicks (bit-identical to E01!)
        e03.addFoley(heroCopperTwoClicks, 40.40, dbToLin(-8.5), -0.05);
        // 40.80s–44.20s: Resonant water pouring into hollow yellow jerrycan (3.40s, rising Helmholtz!)
        e03.addFoley(makeJerrycanWater(3.40, 0xE034A7E2ULL), 40.80, dbToLin(-12.5), -0.08, 0.18);
        // 43.30s: Brief thermal receipt printer zip for BIMA receipt
        e03.addFoley(makeReceiptPrinterZip(0xE034330ULL), 43.30, dbToLin(-15.5), 0.10);

        // 49.00s: IDENTICAL Dry ticket-puncher snap (bit-identical to E02 28.60s!)
        e03.addFoley(heroTicketPuncher, 49.00, dbToLin(-10.5), 0.08);
        // 49.80s: Authentic compressed-air pneumatic bus door hiss!
        e03.addFoley(heroDoorHiss, 49.80, dbToLin(-11.5), 0.0, 0.15);

        // 51.00s–66.00s: Vintage Intercity Bus Cabin Ambience (62+124Hz diesel + window rattle + tire roll at 59.0s!)
        addVintageBusCabin(e03, 50.90, 66.00, 59.00);

        // 51.35s: IDENTICAL Bima stopwatch START click in bus
        e03.addFoley(heroStopwatchClick, 51.35, dbToLin(-11.5), 0.12);
        // 55.45s: IDENTICAL Bima stopwatch STOP click at 00:06
        e03.addFoley(heroStopwatchClick, 55.45, dbToLin(-11.0), 0.12);
        // 61.80s: Subtle pen click/pass in bus
        e03.addFoley(heroPenPass, 61.80, dbToLin(-14.0), 0.0);

        std::string p = outDir + "/E03_sfx.wav";
        if (!writeWav16Stereo(p, e03)) { std::cerr << "Failed writing " << p << "\n"; return 1; }
        std::cout << "Wrote " << p << " (66.000s)\n";
    }

    return 0;
}
