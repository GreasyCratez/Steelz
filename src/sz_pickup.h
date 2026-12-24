// sz_pickup.h - what listens to the strings electrically. From our own Electricz (gz_pickup.h): a pickup hears how fast the string
// moves right above it, the wave going out and the wave coming back from the bridge; a humbucker listens at two places. Then coil
// and cable form a resonant low-pass, and the Tone knob loads it. A steel has one pickup close to the bridge; it stays where it is
// while the bar makes the strings shorter, so high up the neck it sits nearer to the middle of the string and sounds rounder.
//
// SPDX-License-Identifier: MIT
#pragma once

#include "sz_strings.h"

namespace sz {

struct PickupModel { const char* name; float hz, q; bool two; float level, squash; };
constexpr int kPickups = 8;
inline const PickupModel& pickupModel(int i)
{
    static const PickupModel m[kPickups] = {
        { "Horseshoe", 3500, 1.7f, false, 1.12f, 0.20f }, { "Blade", 4600, 2.3f, false, 0.95f, 0.08f },   { "Slab Coil", 4000, 2.7f, false, 1.05f, 0.12f },
        { "Soap Bar", 3200, 2.0f, false, 1.15f, 0.16f },  { "Pedal Coil", 5400, 1.9f, false, 1.05f, 0.06f }, { "Humbucker", 3100, 1.5f, true, 0.82f, 0.10f },
        { "Slim Tube", 5800, 1.8f, false, 0.95f, 0.04f }, { "Contact", 9500, 0.7f, false, 0.55f, 0.00f },
    };
    return m[i < 0 ? 0 : i >= kPickups ? kPickups - 1 : i];
}

class Pickup
{
public:
    void prepare(float fs) { fs_ = fs; coil_.clear(); pot_.clear(); key_ = -1; dc_ = 0; }
    void set(int type, float place, float tone, float level)
    {
        const PickupModel& m = pickupModel(type);
        const float key = type * 100.0f + tone * 3.7f;
        if (key != key_)
        {
            key_ = key;
            coil_.lp(mix(m.hz * 0.55f, m.hz, std::min(1.0f, tone * 1.6f)), m.q * (0.45f + 0.55f * std::min(1.0f, tone * 1.3f)), fs_);
            pot_.lp(520.0f * std::pow(27.0f, tone), 0.8f, fs_);
        }
        const float at = 0.022f * std::pow(9.0f, place);               // from the bridge, as a part of the open string: 2 % to 20 %
        n_ = m.two ? 2 : 1;
        place_[0] = at; place_[1] = at + 0.026f;
        const float loud = std::sqrt(0.062f / at) * 1.45f;             // less swing near the bridge, so it is wound hotter there
        gain_[0] = gain_[1] = loud * (m.two ? 0.6f : 1.0f);
        contact_ = type == 7; squash_ = m.squash; level_ = m.level * dbGain(-14 + 28 * level);
    }
    void open(int i, float note) { open_[i] = fs_ / midiHz(note); }
    float run(const Strings& st)
    {
        float s = 0;
        for (int q = 0; q < st.count(); ++q)
        {
            const int i = st.index(q);
            const float o = st.out(i);
            if (contact_) { s += o; continue; }
            for (int k = 0; k < n_; ++k) s += gain_[k] * (o - st.before(i, place_[k] * open_[i]));
        }
        s *= 0.55f;
        dc_ += 0.0006f * (s - dc_); s -= dc_;
        s += squash_ * s * s;                                          // the field is stronger close to the magnet
        return pot_.run(coil_.run(s)) * level_;
    }
    void flush() { coil_.flush(); pot_.flush(); }

private:
    float fs_ = 44100, key_ = -1, dc_ = 0, squash_ = 0, level_ = 1, place_[2] = {}, gain_[2] = {}, open_[12] = { 500, 400, 300, 220, 180, 130, 250, 200, 150, 110, 180, 130 };
    int n_ = 1;
    bool contact_ = false;
    Biquad coil_, pot_;
};

}  // namespace sz
