// GreasyCratez Harpz: everything after the harp. SPDX-License-Identifier: MIT. Copyright (c) 2026 GreasyCratez
//
//   warmth (a valve, 2x oversampled) -> bass / treble -> chorus -> echo -> hall -> width -> volume -> soft guard
// Chorus and echo come from our own Tinez. A part whose knob is at zero costs next to nothing.
#pragma once
#include "hz_dsp.h"

namespace harp {

struct FxSet {
    float sr = 44100.0f;
    float warm = 0, bassDb = 0, trebleDb = 0;
    int cType = 0; float cHz = 0.5f, cDepth = 0.55f, cMix = 0;
    float eMix = 0, eSamples = 16000, eFb = 0.35f, eTone = 0.45f; bool eTape = false;
    float rMix = 0.12f, rSize = 0.45f, rDamp = 0.45f, air = 0.3f;
    float width = 1, volume = 0.5f;
};

struct Fx {
    Valve valve[2]; bool warmOn = false;
    float bassZ[2] = {}, trebZ[2] = {};
    static constexpr int CL = 4096;
    float ch[2][CL] = {}, cHp[2] = {}, cLp[2] = {}; int cw = 0; float cPhase = 0, cPhase2 = 0, tap[6] = {}; int cSeen = -1;
    static constexpr int EL = 131072;
    std::vector<float> eb[2]; int ew = 0; float eTime = 0, eLp[2] = {}, eHp[2] = {}, ePhase = 0; float eQuiet = 1e9f;
    Reverb room; float airZ[2] = {}, rLow = 0;
    float vol = 0, level = 0;
    long idle = 1 << 30;

    void reset(float sr)
    {
        for (int i = 0; i < 2; ++i)
        {
            valve[i].clear();
            bassZ[i] = trebZ[i] = cHp[i] = cLp[i] = eLp[i] = eHp[i] = airZ[i] = 0;
            if (eb[i].empty()) eb[i].assign(EL, 0.0f); else std::fill(eb[i].begin(), eb[i].end(), 0.0f);
        }
        std::memset(ch, 0, sizeof ch);
        cSeen = -1; eTime = 0; vol = level = rLow = 0; warmOn = false; eQuiet = 1e9f;
        room.setup(sr);
        idle = 1 << 30;
    }

    void tone(const FxSet& c, float* x[2], int n)
    {
        const float sr = c.sr;
        if (c.warm > 0.004f)
        {
            if (!warmOn) { valve[0].clear(); valve[1].clear(); warmOn = true; }
            const float d = c.warm, pre = 0.35f + 0.9f * d + 6.5f * d * d, post = (1 + 0.55f * d + 1.1f * d * d) / (pre * (1 + 0.9f * d)) * (1 + 1.1f * d * d);
            for (int m = 0; m < 2; ++m) for (int i = 0; i < n; ++i) x[m][i] = valve[m].run(x[m][i], pre, post, 0.10f + 0.22f * d);
        }
        else warmOn = false;
        const float bg = dB(c.bassDb) - 1, tr = dB(c.trebleDb) - 1, kb = onePole(260, sr), kt = onePole(2300, sr);
        for (int m = 0; m < 2; ++m)
            for (int i = 0; i < n; ++i)
            {
                const float v = x[m][i];
                bassZ[m] += kb * (v - bassZ[m]); trebZ[m] += kt * (v - trebZ[m]);
                x[m][i] = v + bg * bassZ[m] + tr * (v - trebZ[m]);
            }
    }

    // Each type is a set of taps: which line it reads, base delay and swing in ms, where its oscillator is, its place
    void chorus(const FxSet& c, float* x[2], int n)
    {
        struct Tap { int line; float base, swing, phase; int osc; float l, r; };
        struct Kind { int n; float dry, wet, low; Tap t[6]; };
        static const Kind kinds[5] = {
            // Quad: one slow triangle, upside down on the second line, each side hearing the other's line backwards. Wide, still.
            { 2, 1.0f, 0.95f, 190, { { 0, 8.2f, 3.4f, 0, 0, 1, -0.55f }, { 1, 8.2f, 3.4f, 0.5f, 0, -0.55f, 1 } } },
            // Ensemble: one line, wet right against dry left: the classic wobble
            { 2, 0.95f, 0.95f, 60, { { 0, 4.4f, 2.6f, 0, 0, 1, 0.1f }, { 1, 5.1f, 2.6f, 0.25f, 0, 0.1f, 1 } } },
            // Tri: three lines a third of a turn apart, left, middle and right
            { 3, 0.85f, 0.85f, 90, { { 0, 9.0f, 3.2f, 0, 0, 1, 0.12f }, { 1, 11.0f, 3.2f, 0.333f, 0, 0.62f, 0.62f }, { 0, 13.0f, 3.2f, 0.667f, 0, 0.12f, 1 } } },
            // Swarm: six taps on two oscillators, a slow and a quick one: the big one
            { 6, 0.70f, 0.62f, 110, { { 0, 7.0f, 3.6f, 0, 0, 1, 0 }, { 1, 9.5f, 3.6f, 0.333f, 0, 0, 1 }, { 0, 12.5f, 3.6f, 0.667f, 0, 0.7f, 0.7f },
                                      { 1, 15.0f, 0.55f, 0, 1, 0.9f, -0.3f }, { 0, 18.0f, 0.55f, 0.333f, 1, -0.3f, 0.9f }, { 1, 21.0f, 0.55f, 0.667f, 1, 0.5f, 0.5f } } },
            // Vibrato: no dry, the pitch itself
            { 2, 0.0f, 1.0f, 0, { { 0, 5.5f, 2.4f, 0, 0, 1, 0 }, { 1, 5.5f, 2.4f, 0.12f, 0, 0, 1 } } },
        };
        if (c.cMix < 0.003f && cSeen < 0) return;
        const float sr = c.sr, ms = 0.001f * sr;
        const Kind& k = kinds[c.cType];
        if (cSeen < 0) { std::memset(ch, 0, sizeof ch); }
        cPhase += c.cHz * (float)n / sr; cPhase -= std::floor(cPhase);
        cPhase2 += (c.cHz * 6.3f + 2.5f) * (float)n / sr; cPhase2 -= std::floor(cPhase2);
        const float quick = 1.0f / (1.0f + 0.35f * c.cHz);       // fast rates swing less, so the pitch does not go sour
        float to[6], st[6];
        for (int j = 0; j < k.n; ++j)
        {
            const Tap& t = k.t[j];
            float o = sinT((t.osc ? cPhase2 : cPhase) + t.phase);
            to[j] = std::max(1.5f, (t.base + t.swing * c.cDepth * 1.25f * quick * o) * ms);
            if (cSeen != c.cType) tap[j] = to[j];
            st[j] = (to[j] - tap[j]) / (float)n;
        }
        cSeen = c.cMix < 0.003f ? -1 : c.cType;
        const float hp = k.low > 0 ? onePole(k.low, sr) : 0, lp = onePole(7800, sr);
        const float mx = c.cMix, dry = lerp(1.0f, k.dry, mx), wet = k.wet * std::sqrt(mx) * (k.dry > 0 ? 0.92f : 1.0f);
        const float dv = c.cType == 4 ? 1 - mx : dry, wv = c.cType == 4 ? mx : wet;
        for (int i = 0; i < n; ++i)
        {
            cw = (cw + 1) & (CL - 1);
            ch[0][cw] = x[0][i]; ch[1][cw] = x[1][i];
            float w[2] = { 0, 0 };
            for (int j = 0; j < k.n; ++j)
            {
                tap[j] += st[j];
                const float v = hermite(ch[k.t[j].line], CL - 1, cw, tap[j]);
                w[0] += k.t[j].l * v; w[1] += k.t[j].r * v;
            }
            for (int m = 0; m < 2; ++m)
            {
                cLp[m] += lp * (w[m] - cLp[m]);
                cHp[m] += hp * (cLp[m] - cHp[m]);
                x[m][i] = dv * x[m][i] + wv * (cLp[m] - cHp[m]);
            }
        }
    }

    void echo(const FxSet& c, float* x[2], int n)
    {
        const float sr = c.sr, want = clampf(c.eSamples, 64, (float)EL - 200);
        if (eTime < 1) eTime = want;
        ePhase += 0.7f * (float)n / sr; ePhase -= std::floor(ePhase);
        const float wob = c.eTape ? 0.0011f * sr * sinT(ePhase) + 0.00012f * sr * sinT(ePhase * 7) : 0.0f;
        const float glide = timeCoef(0.12f, sr), lp = onePole(900.0f * std::exp2(3.6f * c.eTone), sr), hp = onePole(140, sr);
        const float fb = c.eFb, wet = c.eMix * c.eMix * 1.1f, send = c.eMix > 0.003f ? 1.0f : 0.0f;
        for (int i = 0; i < n; ++i)
        {
            eTime += glide * (want - eTime);
            ew = (ew + 1) & (EL - 1);
            float d[2];
            for (int m = 0; m < 2; ++m)
            {
                const float v = hermite(eb[m].data(), EL - 1, ew, eTime + 2 + (m ? wob : -wob) + 0.0011f * sr + 1);
                eLp[m] += lp * (v - eLp[m]); eHp[m] += hp * (eLp[m] - eHp[m]);
                d[m] = eLp[m] - eHp[m];
            }
            const float in = 0.5f * (x[0][i] + x[1][i]) * send;
            eb[0][(size_t)ew] = shape((in + fb * d[1]) * 0.8f) * 1.25f;               // side to side
            eb[1][(size_t)ew] = shape(fb * d[0] * 0.8f) * 1.25f;
            x[0][i] += wet * d[0]; x[1][i] += wet * d[1];
        }
    }

    void process(const FxSet& c, float* L, float* R, int n, bool playing)
    {
        float* x[2] = { L, R };
        const float sr = c.sr;
        float in = 0;
        for (int i = 0; i < n; ++i) in = std::max(in, std::max(std::fabs(L[i]), std::fabs(R[i])));
        if (idle > (long)(6 * sr)) vol = c.volume;               // still asleep: the note that wakes it starts at its full level
        if (playing || in > 1e-6f || level > 2e-6f) idle = 0; else idle += n;
        if (idle > (long)(6 * sr))                               // asleep
        {
            std::memset(L, 0, sizeof(float) * (size_t)n); std::memset(R, 0, sizeof(float) * (size_t)n);
            level = 0;
            return;
        }
        tone(c, x, n); chorus(c, x, n);
        if (c.eMix > 0.003f) eQuiet = 0; else eQuiet += (float)n;
        if (eQuiet < 12 * sr) echo(c, x, n);                      // turned off: the line empties itself, then rests
        else if (eTime > 0) { std::fill(eLp, eLp + 2, 0.0f); std::fill(eHp, eHp + 2, 0.0f); eTime = 0; }
        room.decay(0.4f + c.rSize * c.rSize * 7.0f);
        const float damp = onePole(11500.0f * std::pow(0.16f, c.rDamp), sr), wet = c.rMix * c.rMix * 1.5f, air = c.air, ak = onePole(2800, sr), gK = timeCoef(0.012f, sr);
        const float lk = onePole(150, sr);
        const int late = std::min(Reverb::PRE - 2, (int)((0.004f + air * air * 0.056f) * sr));
        float peak = 0;
        auto guard = [](float v) { const float a = std::fabs(v); if (a <= 0.75f) return v; const float o = 0.75f + 0.25f * shape((a - 0.75f) * 4.0f); return v < 0 ? -o : o; };
        for (int i = 0; i < n; ++i)
        {
            float a, b;
            const float send = (L[i] + R[i]) * 0.5f;
            rLow += lk * (send - rLow);                           // the hall gets less bass, or low strings turn to fog
            room.run(send - 0.65f * rLow, late, damp, a, b);
            airZ[0] += ak * (a - airZ[0]); airZ[1] += ak * (b - airZ[1]);
            a += 1.4f * air * (a - airZ[0]); b += 1.4f * air * (b - airZ[1]);
            const float l = L[i] + wet * a, r = R[i] + wet * b, md = 0.5f * (l + r), sd = 0.5f * (l - r) * c.width;
            vol += gK * (c.volume - vol);
            L[i] = guard((md + sd) * vol); R[i] = guard((md - sd) * vol);
            peak = std::max(peak, std::max(std::fabs(L[i]), std::fabs(R[i])));
        }
        level += (peak - level) * (peak > level ? 1.0f : std::min(1.0f, (float)n / (0.3f * sr)));
    }
};

}  // namespace harp
