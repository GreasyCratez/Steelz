// sz_strings.h - the strings of Steelz: a physical model, no samples. Up to twelve, stopped by one bar.
//
// From our own guitar strings (gz_strings.h, Electricz): each string is a digital waveguide (Smith; Jaffe and Smith's extended
// Karplus-Strong) with two planes of vibration, a linear-phase loss filter, all-passes for the stiffness of the wire, a pluck
// written in as the corner a pick leaves, and one junction at the bridge through which the strings pull on each other.
// New for a steel guitar:
//   * the length may change at any moment (the bar slides, a pedal pulls), smoothly, sample by sample. A string that is being
//     shortened would lose energy in a plain delay line, so the loop is corrected while it moves (Pakarinen, Puputti and
//     Valimaki, "Virtual slide guitar", 2008, describe the problem; the correction here is our own derivation);
//   * the bar: heavy steel rings long and bright, bone and glass less so;
//   * the bar's own noise: on a wound string it runs over the windings, a pulse for every one of them, so the hiss has a pitch
//     that follows the speed of the hand (same paper); a resonator follows that pitch;
//   * chimes: the palm touches the string at half its length, only the even partials stay.
//
// SPDX-License-Identifier: MIT
#pragma once

#include "gz_dsp.h"

namespace sz {
using namespace gz;

struct StringSet
{
    const char* name;
    float ring;                 // seconds for the open A string to fall 60 dB
    float bright;               // seconds the 5 kHz partials take
    float stiff;                // all-pass coefficient (negative), wound strings
    float edge;                 // softens the corner of the pluck, ms
    float beat;                 // cents between the two planes
    float rough;                // how loud the bar is on its windings
};
constexpr int kStringSets = 8;
inline const StringSet& stringSet(int i)
{
    static const StringSet s[kStringSets] = {
        { "Nickel", 16.0f, 1.15f, -0.22f, 0.05f, 0.6f, 1.00f },  { "Stainless", 18.0f, 1.80f, -0.26f, 0.03f, 0.7f, 1.15f },
        { "Ground", 15.0f, 0.90f, -0.22f, 0.07f, 0.6f, 0.45f },  { "Flatwound", 11.0f, 0.46f, -0.20f, 0.14f, 0.5f, 0.15f },
        { "Bronze", 11.0f, 1.60f, -0.28f, 0.03f, 1.1f, 1.10f },  { "Silk", 7.0f, 0.62f, -0.12f, 0.16f, 0.8f, 0.60f },
        { "Gut", 3.6f, 0.34f, -0.04f, 0.40f, 1.7f, 0.25f },      { "Piano Wire", 24.0f, 2.60f, -0.52f, 0.02f, 1.5f, 1.20f },
    };
    return s[i < 0 ? 0 : i >= kStringSets ? kStringSets - 1 : i];
}
struct BarModel { const char* name; float ring, bright, noise, hz; };  // against a heavy steel bar; hz: the bar's own ring in the noise
constexpr int kBars = 6;
inline const BarModel& barModel(int i)
{
    static const BarModel b[kBars] = {
        { "Steel", 1.0f, 1.0f, 1.0f, 2300 },   { "Chrome", 1.05f, 1.18f, 0.7f, 3100 }, { "Glass", 0.80f, 0.86f, 0.45f, 3900 },
        { "Brass", 0.95f, 0.78f, 1.1f, 1700 }, { "Ceramic", 0.72f, 1.05f, 1.4f, 2700 }, { "Bone", 0.45f, 0.48f, 1.2f, 1300 },
    };
    return b[i < 0 ? 0 : i >= kBars ? kBars - 1 : i];
}

class Strings
{
public:
    static constexpr int kCount = 12;
    static constexpr int kLen = 2048;

    struct Feel                                                        // set once a block, applies from then on
    {
        int set = 0, bar = 0;
        float sustain = 0.5f, age = 0.3f, palm = 0, buzz = 0, stiff = 0, drone = 0, weight = 0.6f, noise = 0.3f;
        float couple = 0.35f;
    };

    float at[kCount] = {};                                             // where each string sounds now, as a note number: the player writes it every tick
    float fret = 0, speed = 0;                                         // the bar: where it is, and semitones a second

    void prepare(float fs)
    {
        fs_ = fs;
        for (int i = 0; i < kCount; ++i) { s_[i].clear(); at[i] = 52; wound_[i] = 0.5f; }
        any_ = 0; nEnv_ = nPhase_ = nLow_ = nBand_ = nAmp_ = 0; speed = fret = 0;
    }
    void set(const Feel& f) { feel_ = f; }
    void build(int i, float open) { wound_[i] = open > 54.5f ? 0.0f : clampf((66.0f - open) / 26.0f, 0.4f, 1.0f); }     // the plain strings are the thin ones

    // pos 0..0.5: where along the sounding string; edge: 0 soft finger .. 1 hard pick; scrape: pick noise; mute: 0 rings, 1 is a
    // dead string; chime: the palm on the middle of the string
    void pluck(int i, float vel, float pos, float edge, float scrape, float mute, float chime)
    {
        Str& s = s_[i];
        const StringSet& set = stringSet(feel_.set);
        if (!s.on) s.clear();
        s.t60 = -1; s.mute = mute; s.on = true;
        aim(s, i, true);
        const int n = std::min(kLen - 8, (int)s.dA);
        const float v = 0.12f + 0.88f * vel * vel;
        const float T = fs_ / midiHz(at[i]);
        pos = clampf(pos, 0.03f, 0.5f);
        const int wide = std::max(2, (int)(pos * T));
        const float ms = set.edge + 0.95f * (1 - edge) * (1 - edge) + 0.22f * (1 - vel) * (1 - vel);
        const int rise = std::max(1, std::min(wide, (int)(ms * 0.001f * fs_)));
        const float amp = v * 0.75f / std::sqrt(4 * pos * (1 - pos) + 0.12f) * (mute > 0.5f ? 0.7f : 1.0f);
        const float keep = 0.30f * (1 - chime);
        const float grit = scrape * (0.05f + 0.16f * vel) * (0.6f + 0.6f * wound_[i]);
        const float cA = 0.92f, cB = 0.40f + 0.12f * rng_.bi();
        float hiss = 0;
        const int half = n / 2;
        auto corner = [&](int k) {
            if (k >= n) k -= n;
            float e;
            if (k < rise) { const float u = (float)k / rise; e = u * u * (3 - 2 * u); }
            else if (k < wide) e = 1;
            else if (k < wide + rise) { const float u = 1 - (float)(k - wide) / rise; e = u * u * (3 - 2 * u); }
            else e = 0;
            return e - pos; };
        for (int k = 0; k < n; ++k)
        {
            float e = corner(k);
            if (chime > 0) e = mix(e, 0.95f * (e + corner(k + half)), chime);       // even partials only: an octave up, bell-like
            e *= amp;
            if (grit > 0)
            {
                const float w = rng_.bi(); hiss += 0.5f * (w - hiss);
                e += (w - hiss) * grit * v * (k < wide + rise ? 1.0f : 0.35f);
            }
            const int a = (s.w + 1 + k - n) & (kLen - 1);
            s.a[a] = keep * s.a[a] + cA * e;
            s.b[a] = keep * s.b[a] + cB * e;
        }
        s.level = std::max(s.level, amp);
    }
    void knock(int i, float k) { if (s_[i].on) s_[i].kick += k; }      // a small push at the bridge
    void damp(int i, float seconds) { if (s_[i].on && (s_[i].t60 < 0 || seconds < s_[i].t60)) s_[i].t60 = seconds; }
    void free(int i) { if (s_[i].on) s_[i].t60 = -1; }                 // let it ring again
    bool sounding(int i) const { return s_[i].on; }
    float level(int i) const { return s_[i].on ? s_[i].level : 0; }
    float note(int i) const { return at[i]; }
    float t60(int i) const { return s_[i].t60; }

    // once every kTick samples, after `at` was written
    void tick(int n)
    {
        any_ = 0;
        float touch = 0;
        for (int i = 0; i < kCount; ++i)
        {
            Str& s = s_[i];
            if (!s.on) continue;
            aim(s, i, false);
            s.stepA = (s.dTo - s.dA) / (float)n;
            s.comp = 1 - 0.5f * s.stepA;                               // a pass through a string that shrinks by stepA a sample
            if (s.level < 1.5e-5f && (feel_.drone <= 0 || s.t60 > 0)) { s.clear(); continue; }
            s.peak *= 0.5f;
            live_[any_++] = i;
            touch += (0.25f + 0.75f * wound_[i]) * (0.25f + std::min(0.75f, s.level * 2));
        }
        couple_ = any_ > 1 ? 0.010f * feel_.couple : 0;
        // the bar on the windings
        const BarModel& b = barModel(feel_.bar);
        const float v = std::fabs(speed) * 0.0347f * 0.60f * std::exp2(-std::max(0.0f, fret) / 12.0f);        // metres a second on a 60 cm string
        const float want = v > 0.004f && feel_.noise > 0 ? feel_.noise * b.noise * stringSet(feel_.set).rough * std::min(1.6f, std::sqrt(v) * 1.5f) * std::min(2.0f, touch * 0.5f) : 0;
        nAmp_ += 0.25f * (want - nAmp_);
        if (nAmp_ < 1e-5f) nAmp_ = 0;
        const float fc = clampf(v * 3300.0f, 90.0f, 0.2f * fs_);       // 3300 windings to the metre
        nInc_ = fc / fs_; nW_ = 2 * std::sin(kPi * std::min(0.16f, (fc + 260.0f) / fs_)); nStat_ = kTau * b.hz / fs_;
        nDecay_ = std::exp(-4.0f * nInc_);
    }
    // one sample: afterwards out(i) is the force on the bridge
    void run()
    {
        float sum = 0;
        for (int q = 0; q < any_; ++q)
        {
            Str& s = s_[live_[q]];
            s.dA += s.stepA;
            const float swing = s.a[(s.w + 2 - (int)s.dA) & (kLen - 1)];
            const float d = s.dA - s.buzz * (swing > 0 ? swing : 0.0f);
            float x = read(s.a, s.w, d), y = read(s.b, s.w, d + s.off);
            if (s.ap != 0)
                for (int k = 0; k < 3; ++k)
                {
                    const float u = x - s.ap * s.zA[k]; const float o = s.ap * u + s.zA[k]; s.zA[k] = u; x = o;
                    const float r = y - s.ap * s.zB[k]; const float p = s.ap * r + s.zB[k]; s.zB[k] = r; y = p;
                }
            const float fa = (s.h0 * s.xA1 + s.h1 * (x + s.xA2)) * s.comp; s.xA2 = s.xA1; s.xA1 = x;
            const float fb = (s.g0 * s.xB1 + s.g1 * (y + s.xB2)) * s.comp; s.xB2 = s.xB1; s.xB1 = y;
            s.dcA += dc_ * (fa - s.dcA); s.dcB += dc_ * (fb - s.dcB);
            s.fA = fa - s.dcA; s.fB = fb - s.dcB;
            sum += s.fA;
        }
        const float pull = couple_ * sum;
        for (int q = 0; q < any_; ++q)
        {
            Str& s = s_[live_[q]];
            const float f = clampf(s.fA - pull + s.kick, -6, 6);
            s.kick = 0;
            s.w = (s.w + 1) & (kLen - 1);
            s.a[s.w] = f; s.b[s.w] = s.fB;
            s.out = f + 0.55f * s.fB;
            const float r = std::fabs(s.out);
            if (r > s.peak) s.peak = r;
        }
    }
    float barNoise()                                                   // the bar's own sound, one sample
    {
        if (nAmp_ <= 0) return 0;
        nPhase_ += nInc_; if (nPhase_ >= 1) { nPhase_ -= 1; nEnv_ = 0.7f + 0.6f * rng_.uni(); }
        nEnv_ *= nDecay_;
        const float x = rng_.bi() * nEnv_;
        nLow_ += nW_ * nBand_; const float hi = x - nLow_ - 0.45f * nBand_; nBand_ += nW_ * hi;                 // follows the hand
        const float t = clampf(nBand_ * 1.6f, -1.5f, 1.5f), y = t - 0.148f * t * t * t;                         // and its harmonics
        sLow_ += nStat_ * sBand_; const float h2 = y - sLow_ - 0.9f * sBand_; sBand_ += nStat_ * h2;            // the bar rings along
        return nAmp_ * (0.030f * y + 0.045f * sBand_);
    }
    int count() const { return any_; }
    int index(int q) const { return live_[q]; }
    float out(int i) const { return s_[i].out; }
    float before(int i, float samples) const                          // what the bridge felt a moment ago
    {
        const Str& s = s_[i];
        const float p = clampf(samples, 0, (float)(kLen - 4));
        const int k = (int)p; const float t = p - (float)k;
        const float a = s.a[(s.w - k) & (kLen - 1)] + 0.55f * s.b[(s.w - k) & (kLen - 1)];
        const float b = s.a[(s.w - k - 1) & (kLen - 1)] + 0.55f * s.b[(s.w - k - 1) & (kLen - 1)];
        return a + t * (b - a);
    }
    void levels() { for (int q = 0; q < any_; ++q) { Str& s = s_[live_[q]]; s.level = std::max(s.peak, s.level * 0.96f); } }

private:
    struct Str
    {
        float a[kLen], b[kLen];
        int w = 0;
        bool on = false;
        float dA = 100, dTo = 100, stepA = 0, comp = 1, off = 0, buzz = 0, less = 0;
        float h0 = 1, h1 = 0, g0 = 1, g1 = 0, ap = 0, h0To = 1, h1To = 0, g0To = 1, g1To = 0;
        float zA[3], zB[3], xA1, xA2, xB1, xB2, dcA, dcB, fA, fB, out, kick, level, peak, t60, mute;
        float key = -1, keyNote = -99;
        void clear()
        {
            std::memset(a, 0, sizeof a); std::memset(b, 0, sizeof b);
            on = false; key = -1; keyNote = -99;
            for (int k = 0; k < 3; ++k) zA[k] = zB[k] = 0;
            xA1 = xA2 = xB1 = xB2 = dcA = dcB = fA = fB = out = kick = level = peak = 0; t60 = -1; mute = 0;
            h1 = g1 = 0; h0 = g0 = 1; comp = 1; stepA = 0;
        }
    };

    static float read(const float* b, int w, float d)                  // four-point, at the sample about to be written minus d
    {
        const float p = d - 1;
        const int k = (int)p; const float t = p - (float)k;
        const float xm = b[(w - k + 1) & (kLen - 1)], x0 = b[(w - k) & (kLen - 1)], x1 = b[(w - k - 1) & (kLen - 1)], x2 = b[(w - k - 2) & (kLen - 1)];
        const float c1 = 0.5f * (x1 - xm), c2 = xm - 2.5f * x0 + 2 * x1 - 0.5f * x2, c3 = 0.5f * (x2 - xm) + 1.5f * (x0 - x1);
        return ((c3 * t + c2) * t + c1) * t + x0;
    }
    // where the string should be: its length every tick, its losses when it has moved a quarter tone or a knob did
    void aim(Str& s, int i, bool now)
    {
        const float hz = clampf(midiHz(at[i]), fs_ / (kLen - 24), 2900.0f), T = fs_ / hz;
        const float key = s.t60 * 17 + s.mute * 977 + feel_.set * 3001.0f + feel_.bar * 311.0f + feel_.sustain * 41 + feel_.age * 53 + feel_.palm * 71
                        + feel_.stiff * 97 + feel_.buzz * 113 + feel_.weight * 37 + (fret < 0.05f ? 7.7f : 0.0f);
        if (key != s.key || std::fabs(at[i] - s.keyNote) > 0.5f)
        {
            s.key = key; s.keyNote = at[i];
            const StringSet& set = stringSet(feel_.set);
            const BarModel& bar = barModel(feel_.bar);
            const float w = kTau / T, wound = wound_[i];
            const bool open = fret < 0.05f;                            // no bar: the nut holds it
            const float br = open ? 1.0f : bar.ring * std::exp2(0.9f * (feel_.weight - 0.6f)), bb = open ? 1.1f : bar.bright * std::exp2(0.7f * (feel_.weight - 0.6f));
            float ring = set.ring * br * std::pow(12.0f, feel_.sustain - 0.5f) * (0.62f + 0.38f * wound) * std::pow(110.0f / hz, 0.36f);
            float high = set.bright * bb * std::pow(5.0f, feel_.sustain - 0.5f) * std::pow(10.0f, 0.35f - 1.15f * feel_.age) * std::pow(220.0f / hz, 0.18f);
            const float hush = std::max(feel_.palm, s.mute);
            if (hush > 0) { ring = std::exp(mix(std::log(ring), std::log(s.mute > feel_.palm ? 0.045f : 0.34f), std::sqrt(hush))); high = std::exp(mix(std::log(high), std::log(0.018f), std::sqrt(hush))); }
            if (s.t60 > 0) { ring = std::min(ring, s.t60); high = std::min(high, s.t60 * 0.5f); }
            high = std::min(high, ring);
            auto loss = [&](float r, float h, float& c0, float& c1) {
                const float g = std::exp(-6.9078f * T / (fs_ * r)), gh = std::exp(-6.9078f * T / (fs_ * h));
                const float q = 1 - std::cos(kTau * 5000 / fs_);
                c1 = clampf((g - gh) / (2 * q), 0, 0.245f * g); c0 = g - 2 * c1;
                const float a = c0 + 2 * c1 * std::cos(w), fix = std::min(g / a, (1.0f - 2e-6f) / (c0 + 2 * c1));
                c0 *= fix; c1 *= fix; };
            loss(ring, high, s.h0To, s.h1To);
            loss(ring * 0.62f, high * 0.7f, s.g0To, s.g1To);
            s.ap = clampf(set.stiff * (0.2f + 0.8f * wound) - 0.62f * feel_.stiff, -0.86f, 0);
            const float disp = s.ap == 0 ? 0 : 3 * (1 - 2 * std::atan2(s.ap * std::sin(w), 1 + s.ap * std::cos(w)) / w);
            const float hp = 1.0f;
            dc_ = kTau * hp / fs_;
            s.less = 1 + disp - 0.35f * std::atan(hp / hz) / w;        // what the filters in the loop take of the period
            s.off = T * (std::exp2(set.beat / 1200.0f) - 1) * (i & 1 ? 1.0f : -1.0f);
            const float light = open ? 0 : std::max(0.0f, 0.35f - feel_.weight) * 1.2f, z = std::min(1.0f, feel_.buzz + light * light);
            s.buzz = z * z * T * 0.030f;                               // a light bar rattles
        }
        s.dTo = clampf(T - s.less, 3.2f, (float)kLen - 8);
        if (now) { s.dA = s.dTo; s.stepA = 0; s.comp = 1; s.h0 = s.h0To; s.h1 = s.h1To; s.g0 = s.g0To; s.g1 = s.g1To; return; }
        const float k = 0.22f;
        s.h0 += k * (s.h0To - s.h0); s.h1 += k * (s.h1To - s.h1); s.g0 += k * (s.g0To - s.g0); s.g1 += k * (s.g1To - s.g1);
        if (feel_.drone > 0 && s.t60 < 0 && s.mute < 0.5f)             // an endless bow: feed the string what it lost, up to a level
        {
            const float want = 0.10f + 0.25f * feel_.drone, over = 1 - s.level / want;
            const float g = 1 + clampf(over, -0.5f, 1) * 0.0045f * feel_.drone * clampf(110.0f / hz, 0.25f, 1.6f);
            s.h0 = g - 2 * s.h1To;
            if (s.level < 0.004f) s.kick = 0.02f * rng_.bi();
        }
    }

    float fs_ = 44100, dc_ = 0.0005f, couple_ = 0, wound_[kCount] = {};
    float nAmp_ = 0, nPhase_ = 0, nInc_ = 0, nEnv_ = 0, nDecay_ = 0.9f, nW_ = 0.1f, nLow_ = 0, nBand_ = 0, nStat_ = 0.3f, sLow_ = 0, sBand_ = 0;
    int any_ = 0, live_[kCount] = {};
    Feel feel_;
    Rng rng_;
    Str s_[kCount];
};

}  // namespace sz
