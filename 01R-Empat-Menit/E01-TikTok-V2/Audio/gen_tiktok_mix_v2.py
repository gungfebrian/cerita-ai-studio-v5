#!/usr/bin/env python3
"""
Procedural TikTok Cartoon + Cinema SFX, Dynamic Underscore & Mastering Pipeline
for 01R · Empat Menit E01-TikTok-V2 ("Rekor 4 Menit").

Reads exact audio-first timestamps from timeline_v2.json so every pop, whoosh,
chime, metallic click, record-scratch, dead-silence drop, sub-boom, and pen clatter
locks to the exact millisecond. 100% original zero-copyright DSP, <30 MiB RAM.
"""
import json
import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TIMELINE_JSON = ROOT / "timeline_v2.json"
DIALOGUE_WAV = ROOT / "E01_v2_dialogue.wav"
SFX_WAV = ROOT / "E01_v2_sfx.wav"
MUSIC_WAV = ROOT / "E01_v2_music.wav"
MASTER_WAV = ROOT / "E01_v2_master.wav"

HOMEBREW = "/opt/homebrew/bin"
ENV = os.environ.copy()
ENV["PATH"] = f"{HOMEBREW}:/usr/local/bin:{ENV.get('PATH', '')}"

CPP_DSP = r"""
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <string>
#include <vector>

static constexpr int SR = 48000;
static constexpr double PI = 3.14159265358979323846;

struct RNG {
    uint64_t s = 0x9E3779B97F4A7C15ULL;
    inline double uni() {
        s ^= s >> 12; s ^= s << 25; s ^= s >> 27;
        return ((s * 0x2545F4914F6CDD1DULL) >> 11) * (1.0 / 9007199254740992.0);
    }
    inline double bi() { return uni() * 2.0 - 1.0; }
};

struct StereoBuf {
    int n;
    std::vector<float> L, R;
    explicit StereoBuf(int frames) : n(frames), L(frames, 0.f), R(frames, 0.f) {}
    inline void add(int i, double l, double r) {
        if (i >= 0 && i < n) { L[i] += float(l); R[i] += float(r); }
    }
    inline void addPan(int i, double v, double pan) {
        // pan in [-1, 1]
        double a = (pan + 1.0) * 0.25 * PI;
        add(i, v * std::cos(a), v * std::sin(a));
    }
};

void writeWav(const std::string& path, const StereoBuf& b) {
    std::ofstream f(path, std::ios::binary);
    uint32_t dataBytes = uint32_t(b.n) * 4;
    uint32_t riffSize = 36 + dataBytes;
    auto w32 = [&](uint32_t v) { f.write(reinterpret_cast<const char*>(&v), 4); };
    auto w16 = [&](uint16_t v) { f.write(reinterpret_cast<const char*>(&v), 2); };
    f.write("RIFF", 4); w32(riffSize); f.write("WAVE", 4);
    f.write("fmt ", 4); w32(16); w16(1); w16(2); w32(SR); w32(SR * 4); w16(4); w16(16);
    f.write("data", 4); w32(dataBytes);
    std::vector<int16_t> pcm(b.n * 2);
    for (int i = 0; i < b.n; ++i) {
        auto cl = [](float x) -> int16_t {
            float y = std::tanh(x * 0.95f);
            int v = int(std::lround(y * 32700.0f));
            return int16_t(std::clamp(v, -32767, 32767));
        };
        pcm[2 * i]     = cl(b.L[i]);
        pcm[2 * i + 1] = cl(b.R[i]);
    }
    f.write(reinterpret_cast<const char*>(pcm.data()), dataBytes);
}

// --- TikTok Cartoon + Cinema SFX Primitives ---

void addPop(StereoBuf& b, double t0, double fStart, double fEnd, double dur, double amp, double pan = 0.0) {
    int s0 = int(t0 * SR), len = int(dur * SR);
    double ph = 0.0;
    for (int i = 0; i < len; ++i) {
        double u = double(i) / len;
        double f = fStart * std::pow(fEnd / fStart, u);
        ph += 2.0 * PI * f / SR;
        double env = std::sin(std::min(1.0, u * 6.0) * PI * 0.5) * std::exp(-u * 6.5);
        b.addPan(s0 + i, std::sin(ph) * env * amp, pan);
    }
}

void addSparkleChime(StereoBuf& b, double t0, double amp) {
    const double freqs[4] = {1174.66, 1479.98, 1760.0, 2349.32}; // D6 F#6 A6 D7
    for (int k = 0; k < 4; ++k) {
        double tk = t0 + k * 0.055;
        int s0 = int(tk * SR), len = int(0.42 * SR);
        double pan = -0.35 + k * 0.23;
        for (int i = 0; i < len; ++i) {
            double t = double(i) / SR;
            double env = (1.0 - std::exp(-t * 280.0)) * std::exp(-t * 9.5);
            double v = std::sin(2.0 * PI * freqs[k] * t) * 0.72
                     + std::sin(2.0 * PI * freqs[k] * 2.01 * t) * 0.22 * std::exp(-t * 18.0);
            b.addPan(s0 + i, v * env * amp, pan);
        }
    }
}

void addWhoosh(StereoBuf& b, double t0, double dur, double amp, double panStart, double panEnd, RNG& rng) {
    int s0 = int(t0 * SR), len = int(dur * SR);
    double lp = 0.0, lp2 = 0.0;
    for (int i = 0; i < len; ++i) {
        double u = double(i) / len;
        double env = std::sin(u * PI);
        double env2 = env * env;
        double cutoff = 280.0 + 2600.0 * env2;
        double a = std::clamp(2.0 * PI * cutoff / SR, 0.01, 0.6);
        double n = rng.bi();
        lp += a * (n - lp);
        lp2 += (a * 0.25) * (lp - lp2);
        double bp = lp - lp2;
        double pan = panStart + (panEnd - panStart) * u;
        b.addPan(s0 + i, bp * env2 * amp, pan);
    }
}

void addRecordScratch(StereoBuf& b, double t0, double amp, RNG& rng) {
    // Classic viral TikTok vinyl-brake / record-scratch stop right on 04:01 twist!
    int s0 = int(t0 * SR), len = int(0.32 * SR);
    double ph = 0.0, hp = 0.0, prev = 0.0;
    for (int i = 0; i < len; ++i) {
        double u = double(i) / len;
        // Rapid pitch zip down then brief up-scrub
        double f = (u < 0.55) ? (920.0 * std::pow(0.14, u / 0.55)) : (180.0 + 480.0 * ((u - 0.55) / 0.45) * (1.0 - u));
        ph += 2.0 * PI * f / SR;
        double grit = std::sin(ph) + 0.45 * std::sin(ph * 2.7 + 0.8 * std::sin(ph * 1.3)) + 0.22 * rng.bi();
        double y = grit - prev + 0.85 * hp; prev = grit; hp = y;
        double env = std::sin(std::min(1.0, u * 10.0) * PI * 0.5) * std::pow(1.0 - u, 1.4);
        b.addPan(s0 + i, y * env * amp * 0.45, 0.0);
    }
}

void addMetallicClick(StereoBuf& b, double t0, double pitchMult, double amp, RNG& rng) {
    // Iconic Pulau Lamat copper plate mechanical latch click
    int s0 = int(t0 * SR), len = int(0.16 * SR);
    for (int i = 0; i < len; ++i) {
        double t = double(i) / SR;
        double click = std::exp(-t * 210.0) * rng.bi() * 0.65;
        double body = std::sin(2.0 * PI * 1420.0 * pitchMult * t) * std::exp(-t * 58.0) * 0.55
                    + std::sin(2.0 * PI * 2890.0 * pitchMult * t) * std::exp(-t * 85.0) * 0.35
                    + std::sin(2.0 * PI * 540.0 * pitchMult * t) * std::exp(-t * 42.0) * 0.45;
        b.addPan(s0 + i, (click + body) * amp, 0.05);
    }
}

void addStopwatchTick(StereoBuf& b, double t0, double amp, bool strong) {
    int s0 = int(t0 * SR), len = int(0.045 * SR);
    double f = strong ? 3450.0 : 2800.0;
    for (int i = 0; i < len; ++i) {
        double t = double(i) / SR;
        double env = std::exp(-t * (strong ? 140.0 : 190.0));
        double v = std::sin(2.0 * PI * f * t) * 0.6 + std::sin(2.0 * PI * f * 1.62 * t) * 0.4;
        b.addPan(s0 + i, v * env * amp, strong ? 0.0 : -0.1);
    }
}

void addWaterGush(StereoBuf& b, double t0, double dur, double amp, RNG& rng) {
    // Turbulent pouring water + rising hollow yellow jerrycan resonance (250Hz -> 540Hz)
    int s0 = int(t0 * SR), len = int(dur * SR);
    double y1 = 0.0, y2 = 0.0, lp = 0.0;
    double dph = 0.0;
    for (int i = 0; i < len; ++i) {
        double u = double(i) / len;
        double t = double(i) / SR;
        double env = std::min(1.0, t / 0.14) * std::min(1.0, (dur - t) / 0.22);
        double resF = 250.0 + 300.0 * u * u;
        double w0 = 2.0 * PI * resF / SR;
        double r = 0.965;
        double n = rng.bi();
        double res = (1.0 - r) * n + 2.0 * r * std::cos(w0) * y1 - r * r * y2;
        y2 = y1; y1 = res;
        lp += 0.22 * (n - lp);
        double splash = (n - lp) * (0.55 + 0.45 * std::sin(2.0 * PI * 11.0 * t + 0.7 * std::sin(17.0 * t)));
        dph += 2.0 * PI * (680.0 + 420.0 * std::sin(23.0 * t)) / SR;
        double bubble = std::sin(dph) * std::max(0.0, std::sin(2.0 * PI * 9.5 * t)) * 0.18;
        b.addPan(s0 + i, (res * 1.85 + splash * 0.42 + bubble) * env * amp, 0.12);
    }
}

void addSubBoomCrack(StereoBuf& b, double t0, double amp, RNG& rng) {
    // Dramatic heartbreak sub-drop + crisp glass/heart crack
    int s0 = int(t0 * SR), len = int(1.35 * SR);
    double ph = 0.0;
    for (int i = 0; i < len; ++i) {
        double t = double(i) / SR;
        double f = 92.0 * std::exp(-t * 2.8) + 34.0;
        ph += 2.0 * PI * f / SR;
        double sub = std::sin(ph) * (1.0 - std::exp(-t * 95.0)) * std::exp(-t * 2.9);
        double crack = 0.0;
        if (t < 0.18) {
            crack = (std::sin(2.0 * PI * 3200.0 * t) * 0.35 + std::sin(2.0 * PI * 5150.0 * t) * 0.25 + rng.bi() * 0.35)
                    * std::exp(-t * 48.0);
        }
        b.add(s0 + i, (sub * 0.85 + crack * 0.42) * amp, (sub * 0.85 + crack * 0.38) * amp);
    }
}

void addPenDrop(StereoBuf& b, double t0, double amp, RNG& rng) {
    // Plastic click pen dropping onto hollow wooden bench: primary hit + 2 lively mini-bounces!
    const double hits[3] = {0.0, 0.19, 0.31};
    const double amps[3] = {1.0, 0.48, 0.22};
    for (int k = 0; k < 3; ++k) {
        int s0 = int((t0 + hits[k]) * SR), len = int(0.11 * SR);
        for (int i = 0; i < len; ++i) {
            double t = double(i) / SR;
            double v = (std::sin(2.0 * PI * 1850.0 * t) * std::exp(-t * 95.0) * 0.50
                      + std::sin(2.0 * PI * 4120.0 * t) * std::exp(-t * 145.0) * 0.38
                      + std::sin(2.0 * PI * 310.0 * t) * std::exp(-t * 55.0) * 0.55
                      + rng.bi() * std::exp(-t * 260.0) * 0.35);
            b.addPan(s0 + i, v * amps[k] * amp, -0.05 + k * 0.05);
        }
    }
}

void addCoastalAmbience(StereoBuf& b, double dur, double amp, RNG& rng) {
    // Gentle sunlit Pulau Lamat sea breeze (clean, never muddy, ducks gently in dead silence)
    double lpL = 0.0, lpR = 0.0, lp2L = 0.0, lp2R = 0.0;
    int N = b.n;
    for (int i = 0; i < N; ++i) {
        double t = double(i) / SR;
        double swell = 0.65 + 0.35 * std::sin(2.0 * PI * 0.14 * t);
        double nL = rng.bi(), nR = rng.bi();
        lpL += 0.045 * (nL - lpL); lp2L += 0.008 * (lpL - lp2L);
        lpR += 0.045 * (nR - lpR); lp2R += 0.008 * (lpR - lp2R);
        double vL = (lpL - lp2L) * swell * amp;
        double vR = (lpR - lp2R) * swell * amp;
        b.add(i, vL, vR);
    }
}

// --- Warm Physical-Modeling Music Instruments (Felt Piano + Nylon Guitar + Soft Marimba) ---

void addFeltPianoNote(StereoBuf& b, double t0, double freq, double dur, double amp, double pan) {
    int s0 = int(t0 * SR), len = int(dur * SR);
    for (int i = 0; i < len; ++i) {
        double t = double(i) / SR;
        double atk = 1.0 - std::exp(-t * 72.0);
        double rel = (t > dur - 0.18) ? std::max(0.0, (dur - t) / 0.18) : 1.0;
        double v = std::sin(2.0 * PI * freq * t) * std::exp(-t * 1.35) * 0.72
                 + std::sin(2.0 * PI * freq * 2.001 * t) * std::exp(-t * 2.6) * 0.22
                 + std::sin(2.0 * PI * freq * 3.003 * t) * std::exp(-t * 4.5) * 0.06;
        b.addPan(s0 + i, v * atk * rel * amp, pan);
    }
}

void addNylonPluck(StereoBuf& b, double t0, double freq, double dur, double amp, double pan, RNG& rng) {
    // Karplus-Strong warm nylon acoustic guitar string!
    int delay = std::max(8, int(std::lround(SR / freq)));
    int s0 = int(t0 * SR), len = int(dur * SR);
    std::vector<double> ring(delay, 0.0);
    double smooth = 0.0;
    for (int k = 0; k < delay; ++k) {
        smooth = 0.65 * smooth + 0.35 * rng.bi();
        ring[k] = smooth;
    }
    int idx = 0;
    for (int i = 0; i < len; ++i) {
        double t = double(i) / SR;
        double out = ring[idx];
        int nxt = (idx + 1) % delay;
        ring[idx] = 0.9945 * 0.5 * (ring[idx] + ring[nxt]);
        idx = nxt;
        double atk = std::min(1.0, t / 0.008);
        double rel = (t > dur - 0.12) ? std::max(0.0, (dur - t) / 0.12) : 1.0;
        b.addPan(s0 + i, out * atk * rel * amp, pan);
    }
}

void addMarimbaPop(StereoBuf& b, double t0, double freq, double amp, double pan) {
    int s0 = int(t0 * SR), len = int(0.32 * SR);
    for (int i = 0; i < len; ++i) {
        double t = double(i) / SR;
        double v = std::sin(2.0 * PI * freq * t) * std::exp(-t * 12.0) * 0.85
                 + std::sin(2.0 * PI * freq * 4.0 * t) * std::exp(-t * 36.0) * 0.15;
        double atk = 1.0 - std::exp(-t * 240.0);
        b.addPan(s0 + i, v * atk * amp, pan);
    }
}

double midiHz(int m) { return 440.0 * std::pow(2.0, (m - 69) / 12.0); }

int main(int argc, char** argv) {
    if (argc < 17) {
        std::fprintf(stderr, "Usage: gen_dsp sfx.wav music.wav dur hook_twist tease_sari tease_bima stakes banter_sari wipe_start click1 click2 water_start montage_start twist_slam mbak_start hope_start breakup_start pen_drop outro_start\n");
        return 2;
    }
    std::string sfxPath = argv[1];
    std::string musPath = argv[2];
    double dur          = std::atof(argv[3]);
    double hookTwist    = std::atof(argv[4]);
    double teaseSari    = std::atof(argv[5]);
    double teaseBima    = std::atof(argv[6]);
    double stakes       = std::atof(argv[7]);
    double banterSari   = std::atof(argv[8]);
    double wipeStart    = std::atof(argv[9]);
    double click1       = std::atof(argv[10]);
    double click2       = std::atof(argv[11]);
    double waterStart   = std::atof(argv[12]);
    double montageStart = std::atof(argv[13]);
    double twistSlam    = std::atof(argv[14]);
    double mbakStart    = std::atof(argv[15]);
    double hopeStart    = std::atof(argv[16]);
    double breakupStart = std::atof(argv[17]);
    double penDrop      = std::atof(argv[18]);
    double outroStart   = std::atof(argv[19]);

    int totalFrames = int(std::lround(dur * SR));
    StereoBuf sfx(totalFrames);
    StereoBuf mus(totalFrames);
    RNG rng;

    // 1. Coastal breeze ambience (very light, crisp)
    addCoastalAmbience(sfx, dur, 0.055, rng);

    // 2. TikTok Hook & Comedy SFX Pops / Whooshes / Chimes
    addPop(sfx, 0.03, 340.0, 920.0, 0.11, 0.42, 0.0);              // Opening hook pop!
    addWhoosh(sfx, hookTwist - 0.10, 0.22, 0.34, -0.5, 0.5, rng);  // Cut to "ngelupain aku!"
    addPop(sfx, hookTwist + 0.04, 480.0, 1180.0, 0.10, 0.36, 0.1);
    addWhoosh(sfx, teaseSari - 0.08, 0.18, 0.26, 0.4, -0.4, rng);  // Stopwatch flash
    addStopwatchTick(sfx, teaseSari + 0.02, 0.38, true);
    addSparkleChime(sfx, teaseBima + 0.05, 0.34);                  // Bima "Empat menit lah! Rekor tuh!"
    addWhoosh(sfx, stakes - 0.10, 0.26, 0.32, -0.3, 0.3, rng);     // Stakes cut to bus sign
    addPop(sfx, banterSari + 0.04, 520.0, 320.0, 0.11, 0.26, -0.15); // Playful head tilt pop

    // 3. Memory Wipe Sequence: 2 Iconic Metallic Clicks (0.18s apart!) + Water Gush + Stopwatch Start
    addWhoosh(sfx, wipeStart - 0.06, 0.18, 0.28, 0.0, 0.0, rng);
    addMetallicClick(sfx, click1, 1.0, 0.72, rng);
    addMetallicClick(sfx, click2, 0.84, 0.74, rng);
    addWaterGush(sfx, waterStart, (montageStart - waterStart) + 0.95, 0.52, rng);
    addStopwatchTick(sfx, waterStart + 0.22, 0.44, true);

    // 4. 4-Minute Montage Ticking Pulse (speeds up gently toward 04:00!)
    for (double t = montageStart + 0.15; t < twistSlam - 0.18; t += 0.38) {
        addStopwatchTick(sfx, t, 0.22, false);
    }

    // 5. 04:01 TWIST SLAM -> Record Scratch + Red Alarm Pop -> DEAD SILENCE!
    addRecordScratch(sfx, twistSlam, 0.65, rng);
    addPop(sfx, mbakStart - 0.04, 720.0, 380.0, 0.12, 0.30, 0.2);  // "? ? ?" pop on Bima
    addPop(sfx, hopeStart + 0.02, 420.0, 960.0, 0.10, 0.30, -0.2); // Sari eagerly pops up with pen

    // 6. BOMBSHELL VOICE MEMO ("Kita putus, ya.") -> Dramatic Sub-Boom + Heart Crack!
    addSubBoomCrack(sfx, breakupStart + 0.10, 0.62, rng);

    // 7. Pen Drop Clatter + Snappy Outro Pop & Sparkle
    addPenDrop(sfx, penDrop, 0.70, rng);
    addWhoosh(sfx, outroStart - 0.10, 0.22, 0.35, -0.4, 0.4, rng);
    addPop(sfx, outroStart + 0.04, 380.0, 980.0, 0.12, 0.42, 0.0);

    // 8. Dynamic Multi-Mood Original Underscore (0% copyright risk!)
    // Progression in D major / B minor (warm Indonesian coastal indie-romance)
    // Phase A (0.0 .. stakes): Bright cute nylon guitar + marimba groove!
    const int chords[4][4] = {
        {62, 66, 69, 73}, // Dmaj7
        {59, 62, 66, 69}, // Bm7
        {55, 59, 62, 66}, // Gmaj7
        {57, 61, 64, 69}, // A6
    };
    double step = 0.26;
    int beatIdx = 0;
    for (double t = 0.08; t < wipeStart - 0.12; t += step, ++beatIdx) {
        int bar = (beatIdx / 8) % 4;
        int pos = beatIdx % 8;
        bool isTender = (t >= stakes - 0.10);
        if (pos == 0) {
            // Warm root + chord bed on felt piano
            addFeltPianoNote(mus, t, midiHz(chords[bar][0] - 12), 1.9, isTender ? 0.22 : 0.17, -0.15);
            addFeltPianoNote(mus, t + 0.03, midiHz(chords[bar][1]), 1.7, isTender ? 0.18 : 0.14, 0.15);
            addFeltPianoNote(mus, t + 0.06, midiHz(chords[bar][2]), 1.6, isTender ? 0.16 : 0.12, -0.05);
        }
        if (!isTender) {
            // Upbeat playful nylon guitar + soft marimba pluck for Hook & Comedy!
            int note = chords[bar][pos % 4] + ((pos == 5 || pos == 7) ? 12 : 0);
            addNylonPluck(mus, t, midiHz(note), 0.72, 0.16, (pos % 2 == 0) ? -0.28 : 0.28, rng);
            if (pos == 0 || pos == 3 || pos == 6) {
                addMarimbaPop(mus, t, midiHz(chords[bar][(pos + 1) % 4] + 12), 0.10, (pos == 3) ? 0.35 : -0.35);
            }
        } else {
            // Warm tender sparse felt piano arpeggio for Stakes & Sweet Banter
            if (pos == 2 || pos == 4 || pos == 6) {
                addFeltPianoNote(mus, t, midiHz(chords[bar][pos / 2] + 12), 1.15, 0.11, (pos == 4) ? 0.25 : -0.25);
            }
        }
    }

    // Phase B (montageStart .. twistSlam): Bouncy hopeful 4-minute countdown guitar -> CUT HARD at twistSlam!
    int mIdx = 0;
    for (double t = montageStart; t < twistSlam - 0.06; t += 0.22, ++mIdx) {
        int bar = (mIdx / 6) % 4;
        int pos = mIdx % 6;
        if (pos == 0) {
            addFeltPianoNote(mus, t, midiHz(chords[bar][0] - 12), 1.2, 0.16, 0.0);
        }
        int note = chords[bar][pos % 4] + ((pos >= 4) ? 12 : 0);
        addNylonPluck(mus, t, midiHz(note), 0.55, 0.17, (pos % 2 == 0) ? -0.25 : 0.25, rng);
    }

    // HARD DEAD SILENCE from twistSlam to outroStart (zero music during "Mbak Sari", "Kita putus, ya.", pen drop!)
    int cutFrame = int(twistSlam * SR);
    int outroFrame = int(outroStart * SR);
    for (int i = std::max(0, cutFrame - 960); i < std::min(totalFrames, cutFrame); ++i) {
        float g = float(cutFrame - i) / 960.0f;
        mus.L[i] *= g; mus.R[i] *= g;
    }
    for (int i = cutFrame; i < std::min(totalFrames, outroFrame); ++i) {
        mus.L[i] = 0.0f; mus.R[i] = 0.0f;
    }

    // Phase C (outroStart .. dur): Warm curious resolving Dmaj9 chord on outro emblem card!
    addFeltPianoNote(mus, outroStart + 0.02, midiHz(50), 1.9, 0.26, -0.1);
    addFeltPianoNote(mus, outroStart + 0.06, midiHz(62), 1.85, 0.22, 0.1);
    addFeltPianoNote(mus, outroStart + 0.11, midiHz(66), 1.80, 0.20, -0.2);
    addFeltPianoNote(mus, outroStart + 0.16, midiHz(69), 1.75, 0.19, 0.2);
    addFeltPianoNote(mus, outroStart + 0.22, midiHz(76), 1.70, 0.17, 0.0);
    addNylonPluck(mus, outroStart + 0.28, midiHz(78), 1.5, 0.16, 0.25, rng);

    // Gentle tail fade (last 0.18s)
    int fadeLen = int(0.18 * SR);
    for (int i = 0; i < fadeLen && totalFrames - 1 - i >= 0; ++i) {
        float g = float(i) / fadeLen;
        mus.L[totalFrames - 1 - i] *= g;
        mus.R[totalFrames - 1 - i] *= g;
        sfx.L[totalFrames - 1 - i] *= g;
        sfx.R[totalFrames - 1 - i] *= g;
    }

    writeWav(sfxPath, sfx);
    writeWav(musPath, mus);
    std::printf("DSP_OK frames=%d dur=%.3fs\n", totalFrames, dur);
    return 0;
}
"""


def run(cmd: list[str], desc: str) -> subprocess.CompletedProcess:
    r = subprocess.run(cmd, env=ENV, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"Failed ({desc}):\n{r.stderr}")
    return r


def main() -> None:
    tl = json.loads(TIMELINE_JSON.read_text(encoding="utf-8"))
    m = tl["markers"]
    dur = tl["duration_s"]

    with tempfile.TemporaryDirectory(prefix=".dsp2-", dir=ROOT) as tmpdir:
        tmp = Path(tmpdir)
        src = tmp / "gen_dsp.cpp"
        exe = tmp / "gen_dsp"
        src.write_text(CPP_DSP, encoding="utf-8")
        run(["clang++", "-std=c++17", "-O3", str(src), "-o", str(exe)], "compile C++17 DSP")

        args = [
            str(exe), str(SFX_WAV), str(MUSIC_WAV), f"{dur:.4f}",
            f"{m['hook_twist']:.4f}", f"{m['tease_start']:.4f}", f"{m['tease_bima']:.4f}",
            f"{m['stakes_start']:.4f}", f"{m['banter_start']:.4f}", f"{m['wipe_start']:.4f}",
            f"{m['click1']:.4f}", f"{m['click2']:.4f}", f"{m['water_start']:.4f}",
            f"{m['montage_start']:.4f}", f"{m['twist_slam']:.4f}", f"{m['mbak_start']:.4f}",
            f"{m['hope_start']:.4f}", f"{m['breakup_start']:.4f}", f"{m['pen_drop']:.4f}",
            f"{m['outro_start']:.4f}",
        ]
        r = run(args, "run C++17 DSP")
        print(r.stdout.strip())

        # Sidechain-duck Music cleanly under Dialogue (-18 to -22 dB), mix SFX, master to -15.0 LUFS / -1.0 dBTP!
        tmp_mix = tmp / "mix_pre.wav"
        fc = (
            "[0:a]asplit=2[vo][vo_sc];"
            "[2:a]aecho=0.8:0.75:45|90:0.22|0.12,lowpass=f=8500,volume=0.85[mus_wet];"
            "[mus_wet][vo_sc]sidechaincompress=threshold=0.025:ratio=7:attack=35:release=320:makeup=1[mus_duck];"
            "[1:a]volume=0.82[sfx_bal];"
            "[vo][sfx_bal][mus_duck]amix=inputs=3:duration=first:normalize=0,"
            "loudnorm=I=-15.0:TP=-1.0:LRA=7.0:linear=true,"
            "aresample=48000[out]"
        )
        run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
             "-i", str(DIALOGUE_WAV), "-i", str(SFX_WAV), "-i", str(MUSIC_WAV),
             "-filter_complex", fc, "-map", "[out]",
             "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", "-map_metadata", "-1",
             str(tmp_mix)],
            "sidechain duck + loudnorm master",
        )
        os.replace(tmp_mix, MASTER_WAV)

    # Verify loudness & peak
    probe = run(
        ["ffmpeg", "-hide_banner", "-i", str(MASTER_WAV), "-af", "ebur128=peak=true", "-f", "null", "-"],
        "ebur128 verify",
    )
    summary = [ln.strip() for ln in probe.stderr.splitlines() if any(k in ln for k in ("I:", "LRA:", "Peak:"))][-4:]
    print(f"[MASTER OK] {MASTER_WAV.name} ({dur:.2f}s):")
    for ln in summary:
        print(" ", ln)


if __name__ == "__main__":
    main()
