// sz_rig.h - where the bar goes: chords on a steel guitar.
//
// A steel player has one straight bar across all the strings, and (on a pedal steel) pedals and knee levers that pull single
// strings to other notes. So a chord is a fret + the pedals that are down + the strings that are picked. Rig lists every set of
// pedals two feet and two knees can hold at once and, for a chord, looks at each of them on every fret: which strings sound notes of
// it, is anything missing, how far is it from where the bar is, how many pedals does it cost. A steel without pedals often
// cannot play a whole chord; then Full bends a string or two into place (a finger behind the bar, or a slanted bar), and
// True Steel leaves the note out, as the players do.
//
// SPDX-License-Identifier: MIT
#pragma once

#include "gz_dsp.h"
#include "sz_tunings.h"

namespace sz {
using namespace gz;

constexpr int kTypes = 16;
inline const char* const* typeNames()
{
    static const char* const n[kTypes] = { "Maj", "min", "7", "Maj7", "m7", "sus2", "sus4", "add9", "m add9", "6", "9", "5", "dim", "aug", "m7b5", "7sus4" };
    return n;
}
inline uint16_t typeTones(int t)                                       // bit n = n semitones above the root
{
    auto b = [](std::initializer_list<int> l) { uint16_t m = 0; for (int x : l) m |= (uint16_t)(1u << (x % 12)); return m; };
    static const uint16_t m[kTypes] = { b({0,4,7}), b({0,3,7}), b({0,4,7,10}), b({0,4,7,11}), b({0,3,7,10}), b({0,2,7}), b({0,5,7}), b({0,2,4,7}),
                                        b({0,2,3,7}), b({0,4,7,9}), b({0,2,4,7,10}), b({0,7}), b({0,3,6}), b({0,4,8}), b({0,3,6,10}), b({0,5,7,10}) };
    return m[t < 0 || t >= kTypes ? 0 : t];
}
inline int mod12(int x) { return ((x % 12) + 12) % 12; }

enum Voicing { kWide, kGrip, kHigh, kLow, kPair, kVoicings };

struct Hold                                                            // the bar, the feet, and which strings are picked
{
    int fret = 0, n = 0;
    uint16_t buttons = 0, chord = 0, grip = 0;                         // chord: every string that fits; grip: those a stroke plays
    int8_t extra[12] = {};                                             // bent in place by hand, semitones
    int8_t row[6] = { -1, -1, -1, -1, -1, -1 };                        // the picking hand's six, low to high; the last ones may repeat
};
struct Ask { int root = 0, type = 0, low = 0, voicing = kGrip, close = 0, bass = -1; float path = 0.5f; bool full = true; };   // bass: this note at the bottom

class Rig
{
public:
    void build(int which)
    {
        t_ = &tuning(which); n_ = 0;
        const Tuning& t = *t_;
        int feet[40], nf = 0, left[4] = { 0 }, nl = 1, right[3] = { 0 }, nr = 1;
        feet[nf++] = 0;
        for (int a = 0; a < 8; ++a) if (t.has >> a & 1)
        {
            feet[nf++] = 1 << a;
            if (t.pulls) { for (int b = a + 1; b < 8; ++b) if ((t.has >> b & 1) && !clash(a, b)) feet[nf++] = 1 << a | 1 << b; }
            else if (a < 7 && (t.has >> (a + 1) & 1)) feet[nf++] = 3 << a;       // one foot rocks over two neighbours
        }
        for (int a = 8; a < 11; ++a) if (t.has >> a & 1) left[nl++] = 1 << a;
        for (int a = 11; a < 13; ++a) if (t.has >> a & 1) right[nr++] = 1 << a;
        for (int f = 0; f < nf; ++f) for (int l = 0; l < nl; ++l) for (int r = 0; r < nr; ++r)
        {
            const int b = feet[f] | left[l] | right[r], many = bits(b);
            if (many > 3 || n_ >= kMostSets) continue;
            Set& s = set_[n_++];
            s.b = (uint16_t)b; s.many = (uint8_t)many;
            std::memset(s.at, 0, sizeof s.at);
            for (int i = 0; i < t.n; ++i)
            {
                int d = 0;
                for (int k = 0; k < kButtons; ++k) if (b >> k & 1) d += t.change[k][i];
                s.d[i] = (int8_t)d;
                s.at[mod12(t.open[i] + d)] |= (uint16_t)(1u << i);
            }
        }
    }
    const Tuning& now() const { return *t_; }
    static int bits(unsigned x) { int n = 0; while (x) { x &= x - 1; ++n; } return n; }
    int offset(int string, uint16_t buttons) const { int d = 0; for (int k = 0; k < kButtons; ++k) if (buttons >> k & 1) d += t_->change[k][string]; return d; }

    Hold find(const Ask& q) const
    {
        const Tuning& t = *t_;
        const uint16_t tones = typeTones(q.type);
        int list[6], m = 0;
        for (int k = 0; k < 12; ++k) if (tones >> k & 1) list[m++] = k;
        float best = -1e9f; const Set* chosen = &set_[0]; int fret = 0;
        const int high = std::min(20, q.low + 14);
        for (int c = 0; c < n_; ++c)
        {
            const Set& s = set_[c];
            const float cost = s.many * (q.path < 0.5f ? 0.4f + 1.6f * q.path : 1.2f + 10.0f * (q.path - 0.5f));
            const float reach = 0.16f + 0.72f * (1 - q.path);
            for (int f = q.low; f <= high; ++f)
            {
                uint16_t all = 0; float v = -cost - reach * std::abs(f - q.close) - 0.12f * std::max(0, f - 12) - (f == 0 ? 1.0f : 0.0f)
                        + (f == q.close ? 1.4f * (1 - q.path) : 0.0f);        // the bar stays and the feet do it: the sound of a pedal steel
                for (int k = 0; k < m; ++k)
                {
                    const uint16_t a = s.at[mod12(q.root + list[k] - f)];
                    if (!a) v -= list[k] == 0 ? (q.full ? 8 : 12) : list[k] == 7 ? (m > 3 ? 2 : 6) : q.full ? 9 : 26;
                    all |= a;
                }
                if (!all) continue;
                if (v + 14 < best) continue;
                v += 1.5f * std::min(6, bits(all));
                // the lowest string of it: the root there is steadiest, or the note a key asked for
                int low = 999, pc = 0;
                for (int i = 0; i < t.n; ++i) if (all >> i & 1) { const int p = t.open[i] + s.d[i] + f; if (p < low) { low = p; pc = mod12(p - q.root); } }
                if (q.bass >= 0) v += (pc == 0 ? 3.0f : 0) - 0.30f * std::abs(low - q.bass);
                else v += pc == 0 ? 0.3f : 0;
                if (v > best) { best = v; chosen = &s; fret = f; }
            }
        }
        Hold h;
        h.n = t.n; h.fret = fret; h.buttons = chosen->b;
        uint16_t have = 0;
        for (int k = 0; k < m; ++k) { const uint16_t a = chosen->at[mod12(q.root + list[k] - fret)]; h.chord |= a; if (a) have |= (uint16_t)(1u << list[k]); }
        if (q.full) bend(h, *chosen, q, tones, have);
        rows(h, *chosen, q);
        return h;
    }
    // No chord: the bar stands on a fret and every string is there to be played.
    Hold free(int fret, uint16_t buttons) const
    {
        Hold h; h.fret = fret; h.n = t_->n; h.buttons = buttons;
        h.chord = h.grip = (uint16_t)((1u << t_->n) - 1);
        for (int k = 0; k < 6; ++k) h.row[k] = (int8_t)(k * (t_->n - 1) / 5);
        return h;
    }

private:
    static constexpr int kMostSets = 240;
    struct Set { uint16_t b = 0; uint8_t many = 0; int8_t d[12] = {}; uint16_t at[12] = {}; };

    bool clash(int a, int b) const { for (int i = 0; i < t_->n; ++i) if (t_->change[a][i] && t_->change[b][i]) return true; return false; }

    // Notes still missing: pull the nearest idle string (or one that doubles a note) to them, two semitones at most.
    void bend(Hold& h, const Set& s, const Ask& q, uint16_t tones, uint16_t have) const
    {
        const Tuning& t = *t_;
        static const int order[12] = { 4, 3, 10, 11, 0, 7, 2, 5, 9, 6, 8, 1 };
        for (int k : order)
        {
            if (!(tones >> k & 1) || (have >> k & 1)) continue;
            int bestI = -1, bestD = 0; float best = -1e9f;
            for (int i = 0; i < t.n; ++i)
            {
                if (h.extra[i]) continue;
                const int tone = mod12(t.open[i] + s.d[i] + h.fret - q.root);
                float v = 0;
                if (h.chord >> i & 1)                                  // only if another string has that note too
                {
                    bool twice = false;
                    for (int j = 0; j < t.n; ++j) if (j != i && (h.chord >> j & 1) && mod12(t.open[j] + s.d[j] + h.fret + h.extra[j] - q.root) == tone) twice = true;
                    if (!twice) continue;
                    v -= 1.5f;
                }
                for (int d = -3; d <= 3; ++d)
                {
                    if (!d || mod12(tone + d) != k) continue;
                    const float w = v - 2.2f * (std::abs(d) - 1) - (std::abs(d) == 3 ? 4 : 0) - (d < 0 ? 0.4f : 0) - 0.15f * std::fabs(i - 0.6f * (t.n - 1));
                    if (w > best) { best = w; bestI = i; bestD = d; }
                }
            }
            if (bestI < 0) continue;
            h.extra[bestI] = (int8_t)bestD; h.chord |= (uint16_t)(1u << bestI); have |= (uint16_t)(1u << k);
        }
    }
    void rows(Hold& h, const Set& s, const Ask& q) const
    {
        const Tuning& t = *t_;
        int list[12], n = 0, pitch[12];
        for (int i = 0; i < t.n; ++i) { pitch[i] = t.open[i] + s.d[i] + h.fret + h.extra[i]; if (h.chord >> i & 1) list[n++] = i; }
        std::sort(list, list + n, [&](int a, int b) { return pitch[a] < pitch[b]; });
        int m = 0;                                                     // two strings on one note: the picking hand takes one
        for (int k = 0; k < n; ++k) if (!m || pitch[list[k]] != pitch[list[m - 1]]) list[m++] = list[k];
        n = m;
        if (!n) return;
        if (n <= 6) for (int k = 0; k < 6; ++k) h.row[k] = (int8_t)list[std::min(n - 1, k)];
        else for (int k = 0; k < 6; ++k) h.row[k] = (int8_t)list[(k * (n - 1) + 2) / 5];
        // what a stroke plays: so many neighbours, from the part of the strings that was asked for
        int many = q.voicing == kWide ? 6 : q.voicing == kGrip ? 4 : q.voicing == kPair ? 2 : 3;
        many = std::min(many, n);
        int from = q.voicing == kLow ? 0 : q.voicing == kHigh ? n - many : 0;
        if (q.voicing == kWide) { for (int k = 0; k < 6; ++k) h.grip |= (uint16_t)(1u << h.row[k]); return; }
        if (q.voicing == kGrip || q.voicing == kPair)                  // the window with the most of the chord in it, round the middle
        {
            float best = -1e9f;
            const uint16_t tones = typeTones(q.type);
            for (int a = 0; a + many <= n; ++a)
            {
                uint16_t have = 0;
                for (int k = 0; k < many; ++k) have |= (uint16_t)(1u << mod12(pitch[list[a + k]] - q.root));
                float v = 4.0f * bits(have);
                if (have & 0x18) v += 2.5f;                            // the third
                if (have & 0xC00) v += 1.5f;                           // the seventh
                (void)tones;
                float mid = 0; for (int k = 0; k < many; ++k) mid += pitch[list[a + k]]; mid /= many;
                v -= 0.22f * std::fabs(mid - (q.voicing == kPair ? 67.0f : q.bass >= 0 ? q.bass + 5.0f : 62.0f));
                if (v > best) { best = v; from = a; }
            }
        }
        for (int k = 0; k < many; ++k) h.grip |= (uint16_t)(1u << list[from + k]);
    }

    const Tuning* t_ = &tuning(0);
    int n_ = 0;
    Set set_[kMostSets];
};

}  // namespace sz
