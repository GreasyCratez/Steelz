// sz_body.h - what the strings of an acoustic steel stand on: twelve bodies. The method is that of our own Acousticz (gz_body.h);
// the bodies are new, and its room is left out (Steelz has a reverb of its own).
//
// The hollow neck: a long narrow box, so its air resonance is deep and it has a row of them along its length. Resonators: the
// strings drive an aluminium cone, which rings loud, short and nasal between 400 Hz and 3 kHz; three small cones are smoother
// than one, a biscuit bridge on one cone barks, a spider spreads it wider.
//
// A body is (1) its lowest resonances - the air in the box, the top, the back - as ringing filters, so Size and Ring can
// move them while you play, and (2) everything above, where modes crowd together: a hundred and sixty of them drawn at
// random from a seed, with the density, damping and tilt of that kind of box, summed once into a short stereo impulse
// (each microphone hears every mode in its own proportion). No recordings.
//
// SPDX-License-Identifier: MIT
#pragma once

#include "gz_dsp.h"

namespace sz {
using namespace gz;

struct BodyMode { float f, q, db; };
struct BodyModel
{
    const char* name;
    BodyMode low[6];                                                   // air, top, back ... (f = 0: none)
    float curve[6][2];                                                 // Hz, dB of the crowd above them
    float q;                                                           // how long the crowd rings
    float direct;                                                      // the attack that goes straight to the microphone
    uint32_t seed;
    int count;                                                         // modes in the crowd
};
constexpr int kBodies = 12;
constexpr float kLowDb = 21;                                           // the low resonances against the crowd above them
inline const BodyModel& bodyModel(int i)
{
    static const BodyModel m[kBodies] = {
        { "Koa Long", {{88,10,7},{158,15,8},{226,18,7},{318,20,5},{421,22,3},{540,24,2}}, {{260,2},{600,3},{1500,1},{3000,1},{6000,-5},{13000,-16}}, 32, 0.30f, 2101, 170 },
        { "Koa Parlor", {{112,9,7},{214,14,9},{286,17,6},{412,19,4},{560,21,2}}, {{280,2},{650,4},{1500,2},{3000,0},{6000,-6},{13000,-18}}, 26, 0.30f, 2202, 150 },
        { "Flat Top", {{100,9,5},{192,16,10},{238,18,5},{380,22,2},{470,24,1}}, {{260,0},{600,1},{1500,1},{3200,3},{6500,-3},{13000,-14}}, 30, 0.35f, 2303, 160 },
        { "Spider", {{128,9,6},{236,15,8},{392,22,8},{640,30,8},{1010,36,8},{1580,42,6}}, {{300,-1},{700,3},{1500,6},{3000,7},{6000,0},{13000,-13}}, 46, 0.42f, 2404, 170 },
        { "Three Cones", {{118,8,6},{204,13,7},{338,24,7},{560,34,7},{905,44,7},{1450,50,7}}, {{300,0},{700,2},{1500,4},{3000,7},{6000,4},{13000,-8}}, 62, 0.40f, 2505, 180 },
        { "Biscuit", {{150,8,5},{288,16,8},{460,22,10},{735,30,10},{1180,36,9},{1900,40,6}}, {{300,-2},{700,4},{1500,8},{3000,7},{6000,-1},{13000,-14}}, 40, 0.50f, 2606, 170 },
        { "Slab", {{104,5,4},{310,8,3},{620,10,2},{1240,12,1}}, {{300,0},{700,0},{1500,0},{3000,1},{6000,-2},{13000,-10}}, 9, 0.85f, 2707, 120 },
        { "Banjo Head", {{232,7,7},{355,10,9},{548,12,8},{790,14,6},{1130,16,5}}, {{300,-2},{700,4},{1500,6},{3200,6},{6500,1},{13000,-10}}, 11, 0.75f, 2808, 150 },
        { "Tea Chest", {{70,6,11},{134,8,9},{205,9,7},{330,10,6},{505,11,4}}, {{280,2},{600,3},{1300,-1},{2600,-5},{5200,-12},{12000,-26}}, 10, 0.20f, 2909, 150 },
        { "Oil Drum", {{74,26,12},{139,44,11},{211,52,10},{327,60,9},{463,70,8},{688,80,7}}, {{300,3},{700,4},{1500,2},{3000,0},{6000,-6},{12000,-18}}, 95, 0.20f, 3010, 170 },
        { "Wine Glass", {{262,70,6},{523,100,7},{1046,130,7},{1571,150,6},{2350,170,6},{3322,180,4}}, {{300,-6},{800,-2},{1800,4},{3600,8},{7000,6},{14000,-4}}, 130, 0.25f, 3111, 150 },
        { "Icebox", {{110,20,8},{220,40,7},{331,60,6},{662,80,5},{1325,100,5},{2651,120,5}}, {{300,-3},{700,-5},{1500,-3},{3000,3},{6000,6},{14000,2}}, 160, 0.15f, 3212, 190 },
    };
    return m[i < 0 ? 0 : i >= kBodies ? kBodies - 1 : i];
}

struct BodyBank
{
    static constexpr int kTaps = 1024;
    Impulse ir[kBodies];
    float level[kBodies];
    explicit BodyBank(double fs)
    {
        for (int b = 0; b < kBodies; ++b)
        {
            const BodyModel& m = bodyModel(b);
            Rng r{ m.seed * 2654435761u + 5 };
            std::vector<double> l((size_t)kTaps, 0.0), rr((size_t)kTaps, 0.0);
            const double lo = std::log(m.curve[0][0]), hi = std::log(std::min(13500.0, 0.44 * fs));
            for (int k = 0; k < m.count; ++k)
            {
                // one mode in each slice of a scale halfway between equal steps and octaves: modes crowd with pitch
                const double u = (k + r.uni()) / m.count, f = std::exp(lo + (hi - lo) * std::pow(u, 0.72));
                double db = m.curve[5][1];
                for (int c = 0; c < 5; ++c)
                    if (f >= m.curve[c][0] && f < m.curve[c + 1][0])
                        db = mix(m.curve[c][1], m.curve[c + 1][1], (float)(std::log(f / m.curve[c][0]) / std::log((double)m.curve[c + 1][0] / m.curve[c][0])));
                const double q = m.q * (0.6 + 0.8 * r.uni()) * std::pow(f / 800.0, 0.22), w = kTau * f / fs, d = std::exp(-w / (2 * q));
                const double a = std::pow(10.0, (db + 5.0 * r.bi()) / 20) * (1 - d * d) * 1.6, sign = r.next() & 1 ? 1 : -1;
                const double pan = 0.75 * r.bi(), gl = a * sign * (1 - pan), gr = a * sign * (1 + pan);
                const double ph = 0.6 * r.bi(), c2 = 2 * d * std::cos(w), d2 = d * d;
                double y1 = std::sin(ph - w) / d, y2 = std::sin(ph - 2 * w) / d2;
                for (int n = 0; n < kTaps; ++n) { const double y = c2 * y1 - d2 * y2; y2 = y1; y1 = y; l[(size_t)n] += gl * y; rr[(size_t)n] += gr * y; }
            }
            // the two microphones as loud as each other, for a string's falling spectrum (a one-pole stands in for it)
            {
                double el = 1e-12, er = 1e-12, a1 = 0, b1 = 0;
                for (int n = 0; n < kTaps; ++n) { a1 += 0.06 * (l[(size_t)n] - a1); b1 += 0.06 * (rr[(size_t)n] - b1); el += a1 * a1 + 0.02 * l[(size_t)n] * l[(size_t)n]; er += b1 * b1 + 0.02 * rr[(size_t)n] * rr[(size_t)n]; }
                const double k = std::pow(er / el, 0.25);
                for (int n = 0; n < kTaps; ++n) { l[(size_t)n] *= k; rr[(size_t)n] /= k; }
            }
            // how loud a string sounds through all of it, so every body plays at one level
            std::vector<double> re(4096, 0.0), im(4096, 0.0);
            for (int n = 0; n < kTaps; ++n)
            {
                const double t = (double)(n - kTaps * 5 / 8) / (kTaps * 3 / 8), g = t > 0 ? 0.5 + 0.5 * std::cos(3.14159265 * t) : 1;
                l[(size_t)n] *= g; rr[(size_t)n] *= g;
                re[(size_t)n] = 0.5 * (l[(size_t)n] + rr[(size_t)n]);
            }
            re[0] += m.direct;
            for (const BodyMode& q : m.low) if (q.f > 0) { Biquad z; z.mode(q.f, q.q * (&q == m.low ? 0.7f : 1.0f), dbGain(q.db - kLowDb), fs); double x = 1; for (int n = 0; n < 4096; ++n) { re[(size_t)n] += z.run((float)x); x = 0; } }
            fft(re, im, false);
            double sum = 0;
            for (int k = 4; k < 1500; ++k) { const double f = k * fs / 4096, w = 1 / (1 + (f / 180) * (f / 180)) * (f > 1500 ? 2.5 : 1.0) * (f < 130 ? 0.3 : 1.0); sum += (re[(size_t)k] * re[(size_t)k] + im[(size_t)k] * im[(size_t)k]) * w; }
            level[b] = (float)(15.0 / std::sqrt(sum));
            ir[b].taps = kTaps;
            for (int n = 0; n < kTaps; ++n) { ir[b].l[kTaps - 1 - n] = (float)l[(size_t)n]; ir[b].r[kTaps - 1 - n] = (float)rr[(size_t)n]; }
        }
    }
};
inline const BodyBank* bodyBank(double fs)                             // constructor or prepare() only
{
    static std::mutex lock;
    static std::vector<std::pair<int, std::unique_ptr<BodyBank>>> banks;
    std::lock_guard<std::mutex> g(lock);
    const int key = (int)(fs + 0.5);
    for (auto& b : banks) if (b.first == key) return b.second.get();
    banks.emplace_back(key, std::unique_ptr<BodyBank>(new BodyBank(fs)));
    return banks.back().second.get();
}

struct BodySet
{
    int body = 0;
    float size = 0.5f, ring = 0.5f, amount = 0.8f;                     // Size: bigger is lower; Amount: 0 = the bare string
    float mic = 0.4f, low = 0, high = 0, width = 1;                    // mic: 0 at the sound hole .. 1 at the neck; dB; 0..2
};

class Body
{
public:
    void prepare(float fs, const BodyBank* bank) { fs_ = fs; bank_ = bank; reset(); }
    void reset()
    {
        hist_.clear();
        for (auto& m : low_) m.clear();
        for (auto& e : eq_) e.clear();
        body_ = -1; fade_ = 0;
    }
    void set(const BodySet& s)
    {
        const bool first = body_ < 0;
        if (first) { body_ = s.body; fade_ = 1; }
        want_ = s.body;
        const bool tune = first || swapped_ || s.size != s_.size || s.ring != s_.ring, tone = first || s.mic != s_.mic || s.low != s_.low || s.high != s_.high;
        s_ = s; swapped_ = false;
        if (tune)
        {
            const BodyModel& m = bodyModel(body_);
            const float k = std::exp2(0.9f * (0.5f - s.size)), q = std::pow(4.0f, s.ring - 0.5f) ;
            for (int i = 0; i < 6; ++i)
                if (m.low[i].f > 0) low_[i].mode(m.low[i].f * k, m.low[i].q * q * (i ? 1.0f : 0.7f), dbGain(m.low[i].db - kLowDb + 5 * (s.ring - 0.5f)), fs_);
                else { low_[i] = Biquad{}; low_[i].b0 = 0; }
        }
        if (tone)
            for (int c = 0; c < 2; ++c)
            {
                eq_[c].lowShelf(210, s.low + 4.0 - 10.0 * s.mic, fs_);
                eq_[2 + c].highShelf(3200, s.high + 3.0 + 6.0 * s.mic, fs_);
            }
    }
    void run(float x, float& l, float& r)
    {
        if (want_ != body_)
        {
            fade_ -= 1.0f / (0.008f * fs_);
            if (fade_ <= 0) { body_ = want_; fade_ = 0; swapped_ = true; for (auto& m : low_) m.clear(); set(s_); }
        }
        else if (fade_ < 1) fade_ = std::min(1.0f, fade_ + 1.0f / (0.015f * fs_));
        const BodyModel& m = bodyModel(body_);
        hist_.push(x);
        float a, b;
        hist_.stereo(bank_->ir[body_], a, b);
        float even = 0, odd = 0;
        for (int i = 0; i < 6 && m.low[i].f > 0; ++i) (i & 1 ? odd : even) += low_[i].run(x);
        const float g = s_.amount, dry = 0.9f * (1 - g) + m.direct * g;
        l = (a + even + 0.8f * odd) * g + dry * x; r = (b + 0.8f * even + odd) * g + dry * x;
        const float mid = 0.5f * (l + r), side = 0.5f * (l - r) * s_.width, lv = bank_->level[body_] * fade_;
        l = eq_[2].run(eq_[0].run(mid + side)) * lv; r = eq_[3].run(eq_[1].run(mid - side)) * lv;
    }
    void flush() { for (auto& m : low_) m.flush(); for (auto& e : eq_) e.flush(); }

private:
    float fs_ = 44100;
    const BodyBank* bank_ = nullptr;
    BodySet s_;
    int body_ = -1, want_ = 0;
    bool swapped_ = false;
    float fade_ = 0;
    FirHistory hist_;
    Biquad low_[6], eq_[4];
};

}  // namespace sz
